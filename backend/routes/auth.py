import uuid
import secrets
import asyncio
import re
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, HTTPException, Request, Response, Depends
from pydantic import BaseModel, EmailStr, Field
from pymongo import ReturnDocument

import auth as auth_mod
from core.db import db
from core.deps import current_user, optional_user
from core.config import MAX_FAILED, LOCKOUT_MIN, FREE_SCAN_LIMIT, TRUSTED_PROXY_HOPS, REGISTER_MAX_PER_IP, REGISTER_WINDOW_MIN, APP_URL, EMAIL_VERIFY_HOURS
from models.schemas import RegisterRequest, LoginRequest, GoogleSessionRequest
from services.users import public_user, scans_this_month
from services.gamification import apply_badges
from services.email import send_verification_email, send_password_reset_email, send_welcome_email
from core.ratelimit import enforce_forgot_password_rate

router = APIRouter()

RESET_TOKEN_TTL_SEC = 3600  # 1 hour — reset tokens are shorter-lived than verify tokens.


class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


async def _send_verification(user_id: str, email: str, name: str, base_url: str):
    """Create a single-use, 24h verification token (stored hashed) and email the
    magic link. Throttled to at most one send per 90s per user to prevent abuse."""
    now = datetime.now(timezone.utc)
    recent = await db.email_verifications.find_one(
        {"user_id": user_id, "created_at": {"$gte": (now - timedelta(seconds=90)).isoformat()}}
    )
    if recent:
        return
    raw = secrets.token_urlsafe(32)
    expires = now + timedelta(hours=EMAIL_VERIFY_HOURS)
    await db.email_verifications.insert_one({
        "user_id": user_id,
        "email": email,
        "token_hash": auth_mod.hash_token(raw),
        "created_at": now.isoformat(),
        "expires_at": expires.isoformat(),
        "expires_at_ts": expires,
    })
    url = f"{base_url.rstrip('/')}/verify-email?token={raw}"
    await send_verification_email(email, name, url)


async def _send_password_reset(user_id: str, email: str, name: str, base_url: str):
    """Create a single-use 1h reset token (stored hashed) and email the link.
    Invalidates any outstanding reset tokens for the user first."""
    now = datetime.now(timezone.utc)
    # Per-email cooldown: at most one reset email per 90s per account, mirroring
    # the verification-email cooldown. Blocks bombing a single known address.
    recent = await db.password_resets.find_one(
        {"user_id": user_id, "created_at": {"$gte": (now - timedelta(seconds=90)).isoformat()}}
    )
    if recent:
        return
    await db.password_resets.delete_many({"user_id": user_id})
    raw = secrets.token_urlsafe(32)
    expires = now + timedelta(seconds=RESET_TOKEN_TTL_SEC)
    await db.password_resets.insert_one({
        "user_id": user_id,
        "email": email,
        "token_hash": auth_mod.hash_token(raw),
        "created_at": now.isoformat(),
        "expires_at_ts": expires,
        "consumed_at": None,
    })
    url = f"{base_url.rstrip('/')}/reset-password?token={raw}"
    await send_password_reset_email(email, name, url)


def _client_ip(request: Request) -> str:
    """Trustworthy client IP behind the k8s ingress. We read the entry
    TRUSTED_PROXY_HOPS from the RIGHT of X-Forwarded-For (the value our trusted
    proxy appended), so a client-supplied leftmost XFF can't spoof the lockout."""
    xff = request.headers.get("x-forwarded-for", "")
    parts = [p.strip() for p in xff.split(",") if p.strip()]
    if parts:
        idx = max(0, len(parts) - TRUSTED_PROXY_HOPS)
        return parts[idx]
    return request.client.host if request.client else "unknown"


async def _cleanup_guests():
    """Prune guest accounts (and their data) older than a day to keep the DB tidy."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    old = await db.users.find(
        {"is_guest": True, "created_at": {"$lt": cutoff}}, {"user_id": 1, "_id": 0}
    ).to_list(1000)
    ids = [u["user_id"] for u in old]
    if not ids:
        return
    q = {"user_id": {"$in": ids}}
    await db.users.delete_many(q)
    await db.car_records.delete_many(q)
    await db.routes.delete_many(q)
    await db.user_sessions.delete_many(q)
    await db.scan_events.delete_many(q)


@router.post("/auth/demo")
async def demo_login(response: Response):
    await _cleanup_guests()
    guest_id = f"guest_{uuid.uuid4().hex[:12]}"
    doc = {
        "user_id": guest_id,
        "email": f"{guest_id}@demo.pixelgarage.app",
        "name": "DemoDriver",
        "picture": None,
        "password_hash": None,
        "auth_provider": "demo",
        "is_guest": True,
        "earned_badges": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(doc)
    await apply_badges(doc)
    token = await auth_mod.create_session(db, guest_id)
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token())
    fresh = await db.users.find_one({"user_id": guest_id}, {"_id": 0, "password_hash": 0})
    return public_user(fresh)


@router.post("/auth/register")
async def register(req: RegisterRequest, request: Request, response: Response):
    # Per-IP registration throttle: mitigates scripted mass sign-ups (each new
    # account otherwise gets its own free AI allowance). Reservation-first (insert
    # then count) so concurrent requests from one IP can't slip past the window.
    ip = _client_ip(request)
    now = datetime.now(timezone.utc)
    await db.register_attempts.insert_one({"ip": ip, "created_at": now.isoformat(), "ts": now})
    window_start = (now - timedelta(minutes=REGISTER_WINDOW_MIN)).isoformat()
    recent = await db.register_attempts.count_documents(
        {"ip": ip, "created_at": {"$gte": window_start}}
    )
    if recent > REGISTER_MAX_PER_IP:
        raise HTTPException(
            status_code=429,
            detail="Too many sign-ups from this network. Please try again later.",
        )

    email = req.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    reg_name = req.name.strip()
    if reg_name:
        from services.ai import moderate_user_text
        allowed, reason = await moderate_user_text(
            reg_name, "That display name isn't allowed. Please choose another."
        )
        if not allowed:
            raise HTTPException(status_code=400, detail=reason)
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    doc = {
        "user_id": user_id,
        "email": email,
        "name": reg_name,
        "picture": None,
        "password_hash": auth_mod.hash_password(req.password),
        "auth_provider": "email",
        "email_verified": False,
        "earned_badges": [],
        "onboarded": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(doc)
    # Hard gate: no session/cookies until the email is verified. Send the link.
    base = request.headers.get("origin") or APP_URL
    await _send_verification(user_id, email, reg_name, base)
    return {"status": "verification_sent", "email": email}


@router.post("/auth/login")
async def login(req: LoginRequest, request: Request, response: Response):
    email = req.email.lower().strip()
    # Real client IP behind the ingress (see _client_ip) keeps the lockout
    # counter consistent and resistant to X-Forwarded-For spoofing.
    ip = _client_ip(request)
    identifier = f"{ip}:{email}"
    attempt = await db.login_attempts.find_one({"identifier": identifier})
    if attempt and attempt.get("count", 0) >= MAX_FAILED:
        last = attempt.get("last")
        if isinstance(last, str):
            last = datetime.fromisoformat(last)
        if last and last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        if last and (datetime.now(timezone.utc) - last).total_seconds() < LOCKOUT_MIN * 60:
            raise HTTPException(status_code=429, detail="Too many failed attempts. Try again in 15 minutes.")

    user = await db.users.find_one({"email": email})
    if not user or not user.get("password_hash") or not auth_mod.verify_password(req.password, user["password_hash"]):
        await db.login_attempts.update_one(
            {"identifier": identifier},
            {"$inc": {"count": 1}, "$set": {"last": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if user.get("is_locked"):
        raise HTTPException(status_code=403, detail="Your account has been locked. Please contact support.")

    # Hard gate: email accounts must verify before they can sign in.
    if user.get("auth_provider") == "email" and not user.get("email_verified", False):
        base = request.headers.get("origin") or APP_URL
        await _send_verification(user["user_id"], email, user.get("name") or "", base)
        raise HTTPException(
            status_code=403,
            detail={
                "code": "email_unverified",
                "message": "Please verify your email first — we just sent you a fresh link. Check your inbox.",
            },
        )

    await db.login_attempts.delete_one({"identifier": identifier})
    token = await auth_mod.create_session(db, user["user_id"])
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token())
    return public_user(user)


@router.post("/auth/google-session")
async def google_session(req: GoogleSessionRequest, response: Response):
    data = await auth_mod.fetch_emergent_user(req.session_id)
    email = data["email"].lower().strip()
    existing = await db.users.find_one({"email": email})
    if existing:
        if existing.get("is_locked"):
            raise HTTPException(status_code=403, detail="Your account has been locked. Please contact support.")
        user_id = existing["user_id"]
        updates = {"name": data.get("name"), "picture": data.get("picture")}
        if not existing.get("email_verified", False):
            # Google proves ownership of this email. If a prior (unverified)
            # password account pre-claimed it, take ownership and neutralize
            # that local password (SEC-001: no merging into unverified accounts).
            updates["email_verified"] = True
            updates["password_hash"] = None
            updates["auth_provider"] = "google"
        await db.users.update_one({"user_id": user_id}, {"$set": updates})
    else:
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        await db.users.insert_one({
            "user_id": user_id,
            "email": email,
            "name": data.get("name"),
            "picture": data.get("picture"),
            "password_hash": None,
            "auth_provider": "google",
            "email_verified": True,
            "earned_badges": [],
            "onboarded": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        asyncio.create_task(send_welcome_email(email, data.get("name") or ""))
    token = await auth_mod.create_session(db, user_id, token=data.get("session_token"))
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token())
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    return public_user(user)


@router.post("/auth/verify-email")
async def verify_email(req: VerifyEmailRequest, response: Response):
    rec = await db.email_verifications.find_one({"token_hash": auth_mod.hash_token(req.token)})
    if not rec:
        raise HTTPException(status_code=400, detail="This verification link is invalid or has already been used.")
    exp = rec.get("expires_at")
    if isinstance(exp, str):
        exp = datetime.fromisoformat(exp)
    if exp and exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp and exp < datetime.now(timezone.utc):
        await db.email_verifications.delete_many({"user_id": rec["user_id"]})
        raise HTTPException(status_code=400, detail="This verification link has expired. Please request a new one.")
    await db.users.update_one({"user_id": rec["user_id"]}, {"$set": {"email_verified": True}})
    await db.email_verifications.delete_many({"user_id": rec["user_id"]})
    user = await db.users.find_one({"user_id": rec["user_id"]}, {"_id": 0, "password_hash": 0})
    if not user or user.get("is_locked"):
        raise HTTPException(status_code=403, detail="This account is unavailable.")
    # Verified — log them in and send a friendly welcome/first-scan email.
    token = await auth_mod.create_session(db, user["user_id"])
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token())
    asyncio.create_task(send_welcome_email(user.get("email"), user.get("name") or ""))
    return public_user(user)


@router.post("/auth/forgot-password")
async def forgot_password(req: ForgotPasswordRequest, request: Request):
    # Per-IP throttle first (applied to every request, existing-account or not,
    # so it never reveals whether an account exists). Stops email-bombing.
    await enforce_forgot_password_rate(request)
    email = req.email.lower().strip()
    user = await db.users.find_one({"email": email})
    # Only email/password accounts get a reset link. Google-only accounts and
    # unknown emails fall through to the same generic response (no enumeration).
    if user and user.get("auth_provider") == "email" and user.get("password_hash"):
        base = request.headers.get("origin") or APP_URL
        await _send_password_reset(user["user_id"], email, user.get("name") or "", base)
    return {"ok": True}


@router.post("/auth/reset-password")
async def reset_password(req: ResetPasswordRequest):
    now = datetime.now(timezone.utc)
    # Atomically consume the token (single-use) if valid and unexpired.
    rec = await db.password_resets.find_one_and_update(
        {"token_hash": auth_mod.hash_token(req.token), "consumed_at": None, "expires_at_ts": {"$gt": now}},
        {"$set": {"consumed_at": now}},
        return_document=ReturnDocument.BEFORE,
    )
    if not rec:
        raise HTTPException(status_code=400, detail="This reset link is invalid or has expired. Please request a new one.")
    user = await db.users.find_one({"user_id": rec["user_id"]})
    if not user:
        raise HTTPException(status_code=400, detail="This reset link is invalid or has expired.")
    # Set the new password. Completing a reset proves email ownership, so we also
    # clear the email-verification gate (prevents a 'reset but still locked out' trap).
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"password_hash": auth_mod.hash_password(req.new_password),
                  "email_verified": True,
                  "password_changed_at": now.isoformat()}},
    )
    # Security-critical: invalidate ALL existing sessions and clear any lockout.
    await db.user_sessions.delete_many({"user_id": user["user_id"]})
    await db.login_attempts.delete_many({"identifier": {"$regex": ":" + re.escape(user["email"]) + "$"}})
    await db.password_resets.delete_many({"user_id": user["user_id"]})
    return {"ok": True}


@router.post("/auth/resend-verification")
async def resend_verification(req: ResendVerificationRequest, request: Request):
    email = req.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if user and user.get("auth_provider") == "email" and not user.get("email_verified", False):
        base = request.headers.get("origin") or APP_URL
        await _send_verification(user["user_id"], email, user.get("name") or "", base)
    # Generic response — never leak whether an account exists.
    return {"ok": True}


@router.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get(auth_mod.COOKIE_NAME)
    if token:
        await db.user_sessions.delete_one({"session_token": auth_mod.hash_token(token)})
    auth_mod.clear_session_cookie(response)
    return {"ok": True}


@router.post("/auth/onboarded")
async def mark_onboarded(user: dict = Depends(current_user)):
    if not user.get("is_guest"):
        await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"onboarded": True}})
    return {"ok": True}


@router.get("/auth/me")
async def me(user: dict = Depends(current_user)):
    data = public_user(user)
    used = await scans_this_month(user["user_id"])
    data["scans_used"] = used
    # Scanning is unlimited for everyone now (Pro only removes ads).
    data["scan_limit"] = None
    return data


@router.get("/auth/session")
async def session(user: dict = Depends(optional_user)):
    """Anon-safe session probe: always 200. Lets the no-login-wall homepage
    detect logged-out visitors without emitting a noisy 401 from /auth/me."""
    if user.get("is_anonymous"):
        return {"authenticated": False, "user": None}
    data = public_user(user)
    data["scans_used"] = await scans_this_month(user["user_id"])
    data["scan_limit"] = None
    return {"authenticated": True, "user": data}
