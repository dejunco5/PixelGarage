import uuid
import secrets
import asyncio
import html as _html
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, HTTPException, Request, Response, Depends
from pydantic import BaseModel, EmailStr, Field
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

import auth as auth_mod
from core.filters import search_words
from core.db import db
from core.deps import current_user, optional_user, require_admin
from core.config import MAX_FAILED, LOCKOUT_MIN, ACCOUNT_MAX_FAILED, ACCOUNT_LOCKOUT_MIN, TRUSTED_PROXY_HOPS, REGISTER_MAX_PER_IP, REGISTER_WINDOW_MIN, APP_URL, EMAIL_VERIFY_HOURS, COOKIE_SECURE
from models.schemas import RegisterRequest, LoginRequest
from services.users import public_user, scans_this_month
from services.gamification import apply_badges
from services.email import send_verification_email, send_password_reset_email, send_welcome_email, send_account_exists_email
from core.ratelimit import enforce_forgot_password_rate, enforce_resend_verification_rate
from core.passwords import enforce_password_strength
from core.security_log import log_security_event
from services.security_alerts import maybe_alert_new_device

router = APIRouter()

EMAIL_UNAVAILABLE_MSG = (
    "We can't send emails right now, so sign-up confirmation and password reset "
    "links can't go out. Please try again later or contact info@artgarage.app."
)


def email_available() -> bool:
    from core.config import RESEND_API_KEY
    return bool(RESEND_API_KEY)


def _require_email_delivery():
    # Config-level check only (same answer for every address) — no account enumeration.
    if not email_available():
        raise HTTPException(status_code=503, detail={"code": "email_unavailable", "message": EMAIL_UNAVAILABLE_MSG})


@router.get("/auth/email-status")
async def email_status():
    return {"available": email_available()}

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
        return True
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
    return await send_password_reset_email(email, name, url)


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
async def demo_login(response: Response, request: Request):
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
    doc["name_words"] = search_words(doc.get("name"))
    await db.users.insert_one(doc)
    await apply_badges(doc)
    token = await auth_mod.create_session(db, guest_id)
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token(), request)
    fresh = await db.users.find_one({"user_id": guest_id}, {"_id": 0, "password_hash": 0})
    return public_user(fresh)


@router.post("/auth/register")
async def register(req: RegisterRequest, request: Request, response: Response):
    _require_email_delivery()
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
    reg_name = req.name.strip()
    # Moderate the display name for everyone up-front. This is independent of
    # whether the email exists, so it never leaks account existence.
    if reg_name:
        from services.ai import moderate_user_text, moderation_error
        allowed, reason = await moderate_user_text(
            reg_name, "That display name isn't allowed. Please choose another."
        )
        if not allowed:
            raise moderation_error("name", reason)

    # Server-authoritative weak-password gate (the frontend meter is UX only).
    enforce_password_strength(req.password, email=email, display_name=reg_name)

    # Require + record explicit agreement to the Terms of Service + Privacy Policy.
    if not req.accepted_terms:
        raise HTTPException(status_code=400, detail="You must confirm you're 18 or older and agree to the Terms of Service and Privacy Policy to create an account.")
    accepted_at = datetime.now(timezone.utc).isoformat()

    # Anti-enumeration: NEVER reveal whether the email is already registered.
    # Existing account → email the owner "you already have an account" and return
    # the SAME generic response as a fresh sign-up (no 409, no account mutation).
    existing = await db.users.find_one({"email": email})
    if existing:
        # Match the bcrypt cost of the new-account path below so response timing
        # doesn't reveal that this email is already registered.
        await auth_mod.verify_password(req.password, auth_mod.DUMMY_PASSWORD_HASH)
        is_google = existing.get("auth_provider") == "google" and not existing.get("password_hash")
        fire_email_kwargs = (email, existing.get("name") or "", is_google)
        asyncio.create_task(send_account_exists_email(*fire_email_kwargs))
        return {"status": "verification_sent", "email": email}

    user_id = f"user_{uuid.uuid4().hex[:12]}"
    pw_hash = await auth_mod.hash_password(req.password)
    doc = {
        "user_id": user_id,
        "email": email,
        "name": reg_name,
        "picture": None,
        "password_hash": pw_hash,
        "auth_provider": "email",
        "email_verified": False,
        "earned_badges": [],
        "onboarded": False,
        "terms_accepted_at": accepted_at,
        "terms_version": "2026-07-25",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        doc["name_words"] = search_words(doc.get("name"))
        await db.users.insert_one(doc)
    except DuplicateKeyError:
        # Race: another request registered this email first. Stay generic —
        # notify the owner and return the same response, never a duplicate/leak.
        asyncio.create_task(send_account_exists_email(email, "", False))
        return {"status": "verification_sent", "email": email}
    # Hard gate: no session/cookies until the email is verified. Send the link.
    # Security links are built ONLY from trusted server config (APP_URL), never
    # from the client-controlled Origin header, so a forged Origin can't point a
    # genuine reset/verify email at an attacker site (account-takeover vector).
    await _send_verification(user_id, email, reg_name, APP_URL)
    return {"status": "verification_sent", "email": email}


# Shared failed-attempt bookkeeping on top of db.login_attempts. Used for the
# normal (ip,email)/account login lockout below, and reused for MFA-adjacent
# password/code re-verification (mfa/setup, mfa/disable, mfa/verify) so those
# paths honor the same throttling instead of being unrateLimited side doors.
def _locked(attempt, threshold, window_min):
    if not attempt or attempt.get("count", 0) < threshold:
        return False
    last = attempt.get("last")
    if isinstance(last, str):
        last = datetime.fromisoformat(last)
    if last and last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    return bool(last and (datetime.now(timezone.utc) - last).total_seconds() < window_min * 60)


async def _is_locked(identifier: str, threshold: int, window_min: int) -> bool:
    attempt = await db.login_attempts.find_one({"identifier": identifier})
    return _locked(attempt, threshold, window_min)


async def _record_failure(identifier: str, email: str = None, window_min: int = None) -> int:
    """Count one failure and return the new total. A counter whose lock window has
    passed starts over, so one typo after an expired lockout doesn't re-lock."""
    now = datetime.now(timezone.utc)
    window = window_min or ACCOUNT_LOCKOUT_MIN
    await db.login_attempts.update_one(
        {"identifier": identifier, "last": {"$lt": (now - timedelta(minutes=window)).isoformat()}},
        {"$set": {"count": 0}},
    )
    fields = {"last": now.isoformat(), "last_at": now}
    if email:
        fields["email"] = email
    doc = await db.login_attempts.find_one_and_update(
        {"identifier": identifier}, {"$inc": {"count": 1}, "$set": fields},
        upsert=True, return_document=ReturnDocument.AFTER,
    )
    return int((doc or {}).get("count", 1))


async def _reserve_attempt(identifier: str, threshold: int) -> bool:
    """Atomically take one guess from the budget BEFORE checking a code, so parallel
    guesses can't all pass a stale 'under the limit' check. False = over the limit."""
    return await _record_failure(identifier) <= threshold


async def _refund_attempt(identifier: str):
    await db.login_attempts.update_one({"identifier": identifier, "count": {"$gt": 0}}, {"$inc": {"count": -1}})


async def _clear_failures(identifiers):
    await db.login_attempts.delete_many({"identifier": {"$in": list(identifiers)}})


@router.post("/auth/login")
async def login(req: LoginRequest, request: Request, response: Response):
    email = req.email.lower().strip()
    # Real client IP behind the ingress (see _client_ip) keeps the lockout
    # counter consistent and resistant to X-Forwarded-For spoofing.
    ip = _client_ip(request)
    identifier = f"{ip}:{email}"
    # Per-account key (across ALL IPs) — blunts distributed brute force that the
    # per-(ip,email) lock alone would miss.
    acct_identifier = f"acct:{email}"

    # Admin-imposed temporary IP block: reject before any credential work.
    from core.ip_blocklist import is_ip_blocked
    if await is_ip_blocked(ip):
        await log_security_event("login_ip_blocked", request, email=email)
        raise HTTPException(status_code=403, detail="Login is temporarily blocked from your network. Please try again later.")

    attempt = await db.login_attempts.find_one({"identifier": identifier})
    acct_attempt = await db.login_attempts.find_one({"identifier": acct_identifier})
    if _locked(attempt, MAX_FAILED, LOCKOUT_MIN) or _locked(acct_attempt, ACCOUNT_MAX_FAILED, ACCOUNT_LOCKOUT_MIN):
        scope = "account" if _locked(acct_attempt, ACCOUNT_MAX_FAILED, ACCOUNT_LOCKOUT_MIN) else "ip"
        await log_security_event("login_lockout", request, email=email, scope=scope)
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again in 15 minutes.")

    user = await db.users.find_one({"email": email})
    # Always run bcrypt — even for a missing account or a password-less (Google)
    # account — so response timing never reveals whether the email is registered.
    # The dummy hash can't authenticate: we still require a real user + stored hash.
    stored_hash = user.get("password_hash") if user else None
    password_ok = await auth_mod.verify_password(req.password, stored_hash or auth_mod.DUMMY_PASSWORD_HASH)
    if not user or not stored_hash or not password_ok:
        for key in (identifier, acct_identifier):
            await _record_failure(key, email)
        await log_security_event("login_failed", request, email=email)
        # Auto-block this IP if it just crossed the admin-configured threshold.
        from core.ip_blocklist import maybe_auto_block
        try:
            if await maybe_auto_block(ip):
                await log_security_event("login_ip_blocked", request, email=email, scope="auto")
        except Exception:
            pass
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if user.get("is_locked"):
        raise HTTPException(status_code=403, detail="Your account has been locked. Please contact support.")

    # Hard gate: email accounts must verify before they can sign in.
    if user.get("auth_provider") == "email" and not user.get("email_verified", False):
        if not email_available():
            raise HTTPException(status_code=403, detail={
                "code": "email_unavailable",
                "message": "Your email isn't verified yet, and we can't send a new link right now. "
                           "Please try again later or contact info@artgarage.app.",
            })
        await _send_verification(user["user_id"], email, user.get("name") or "", APP_URL)
        raise HTTPException(
            status_code=403,
            detail={
                "code": "email_unverified",
                "message": "Please verify your email first — we just sent you a fresh link. Check your inbox.",
            },
        )

    await db.login_attempts.delete_many({"identifier": {"$in": [identifier, acct_identifier]}})

    challenge = await _mfa_challenge_or_none(user, request, response)
    if challenge is not None:
        return challenge

    return await _issue_login_session(response, request, user)


async def _mfa_challenge_or_none(user: dict, request: Request, response: Response):
    """Admin MFA gate, shared by EVERY session-issuing path (password login,
    Google OAuth) — a control like this is only as strong as its weakest
    session-issuing path, so it must not live inside just one of them. If this
    admin has TOTP enabled, mint/reuse a short-lived MFA challenge (HttpOnly
    cookie) and return the {'mfa_required': True} payload the caller should
    return immediately instead of issuing a session. Returns None when the
    caller should proceed to a normal session.
    """
    from services.mfa import mfa as _mfa
    # Any account with MFA enabled must pass it (incl. the bootstrap owner, whose admin
    # role comes from the verified owner email rather than the stored is_admin flag).
    if not _mfa:
        return None
    # Re-read: MFA may have been switched on after this login loaded the user.
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "mfa_enabled": 1})
    if not (fresh or {}).get("mfa_enabled"):
        return None
    email = (user.get("email") or "").lower().strip()
    # A correct password/OAuth proof alone must not grant a fresh 5-guess budget
    # against the live TOTP: (a) an account-level counter across ALL challenges
    # blocks further attempts after repeated MFA failures, same thresholds as
    # the password lockout; (b) a still-valid challenge is reused rather than
    # replaced, so repeatedly calling the login endpoint can't reset the
    # per-challenge attempt cap either.
    mfa_identifier = f"mfa:{user['user_id']}"  # per account, not per (changeable) email
    if await _is_locked(mfa_identifier, MAX_FAILED, ACCOUNT_LOCKOUT_MIN):
        await log_security_event("login_mfa_lockout", request, email=email)
        raise HTTPException(status_code=429, detail="Too many failed authenticator attempts. Try again in 15 minutes.")

    # Stamp the challenge with the password version it was earned with; a later reset changes it.
    pw_stamp = user.get("password_changed_at")
    existing = await db.mfa_challenges.find_one({"user_id": user["user_id"], "kind": "login"})
    if existing and not _expired(existing["expires_at"]) and existing.get("pw_stamp") == pw_stamp:
        challenge_id = existing["_id"]
    else:
        challenge_id = secrets.token_urlsafe(32)
        await db.mfa_challenges.delete_many({"user_id": user["user_id"], "kind": "login"})
        await db.mfa_challenges.insert_one({
            "_id": challenge_id,
            "user_id": user["user_id"],
            "kind": "login",
            "attempts": 0,
            "pw_stamp": pw_stamp,
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5),
        })
    response.set_cookie(
        "mfa_pending", challenge_id, httponly=True, secure=COOKIE_SECURE,
        samesite="lax", max_age=300, path="/api/auth/mfa",
    )
    await log_security_event("login_mfa_required", request, email=email)
    return {"mfa_required": True}


async def _issue_login_session(response: Response, request: Request, user: dict):
    """Shared login tail: mint the session + CSRF cookies and emit a new-device
    alert. Used by both a normal login and a completed MFA challenge."""
    token = await auth_mod.create_session(db, user["user_id"])
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token(), request)
    await maybe_alert_new_device(request, response, user)
    return public_user(user)


# --- Admin MFA (TOTP) --------------------------------------------------------
class MfaPasswordReq(BaseModel):
    password: str = Field(min_length=1, max_length=512)


class MfaCodeReq(BaseModel):
    code: str = Field(min_length=1, max_length=64)


class MfaDisableReq(BaseModel):
    password: str = Field(min_length=1, max_length=512)
    code: str = Field(min_length=1, max_length=64)


def _mfa_or_503():
    from services.mfa import mfa as _mfa
    if not _mfa:
        raise HTTPException(status_code=503, detail="MFA is not configured on this server.")
    return _mfa


def _expired(dt) -> bool:
    """motor returns naive UTC datetimes; coerce before comparing tz-aware."""
    if dt is None:
        return True
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt < datetime.now(timezone.utc)


@router.get("/auth/mfa/status")
async def mfa_status(user: dict = Depends(require_admin)):
    from services.mfa import mfa as _mfa
    return {"available": bool(_mfa), "enabled": bool(user.get("mfa_enabled"))}


@router.post("/auth/mfa/setup")
async def mfa_setup(req: MfaPasswordReq, request: Request, user: dict = Depends(require_admin)):
    """Begin enrollment: verify password, mint a PENDING secret + recovery codes,
    and return the QR/otpauth URI. Nothing is enforced until /mfa/activate."""
    _mfa = _mfa_or_503()
    full = await db.users.find_one({"user_id": user["user_id"]})
    email = (full or user).get("email", "")
    # Same account-level lockout /auth/login uses — a live session must not be a
    # side door for unlimited password guesses against this admin's account.
    acct_identifier = f"acct:{email}"
    if await _is_locked(acct_identifier, ACCOUNT_MAX_FAILED, ACCOUNT_LOCKOUT_MIN):
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again in 15 minutes.")
    if not full or not full.get("password_hash") or not await auth_mod.verify_password(req.password, full["password_hash"]):
        await _record_failure(acct_identifier, email)
        await log_security_event("login_failed", request, email=email)
        raise HTTPException(status_code=401, detail="Password is incorrect.")
    await _clear_failures([acct_identifier])
    secret = _mfa.new_secret()
    codes, code_hashes = _mfa.new_recovery_codes()
    # One pending setup per admin: replace any prior pending challenge.
    await db.mfa_challenges.delete_many({"user_id": user["user_id"], "kind": "setup"})
    await db.mfa_challenges.insert_one({
        "_id": secrets.token_urlsafe(32),
        "user_id": user["user_id"],
        "kind": "setup",
        "secret_enc": _mfa.encrypt_secret(secret),
        "recovery_hashes": code_hashes,
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10),
    })
    uri = _mfa.otpauth_uri(full["email"], secret)
    # recovery_codes are shown ONCE here; only their hashes are ever stored.
    return {"otpauth_uri": uri, "qr_data_url": _mfa.qr_data_url(uri), "recovery_codes": codes}


@router.post("/auth/mfa/activate")
async def mfa_activate(req: MfaCodeReq, request: Request, user: dict = Depends(require_admin)):
    _mfa = _mfa_or_503()
    ch = await db.mfa_challenges.find_one({"user_id": user["user_id"], "kind": "setup"})
    if not ch or _expired(ch["expires_at"]):
        raise HTTPException(status_code=400, detail="Setup expired — please start again.")
    secret = _mfa.decrypt_secret(ch["secret_enc"])
    enrolled_step = _mfa.matched_step(secret, req.code)
    if enrolled_step is None:
        raise HTTPException(status_code=401, detail="That code didn't match. Check your authenticator and try again.")
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {
        "mfa_enabled": True,
        "mfa_secret_enc": ch["secret_enc"],
        "mfa_recovery_hashes": ch["recovery_hashes"],
        "mfa_last_step": enrolled_step,  # the enrollment code can't be replayed to log in
    }})
    await db.mfa_challenges.delete_many({"user_id": user["user_id"], "kind": "setup"})
    await log_security_event("mfa_enabled", request, email=user.get("email"))
    return {"ok": True, "enabled": True}


async def _claim_mfa_code(user: dict, secret: str, code: str, _mfa):
    """Consume a TOTP (by its own time-step) or a recovery code atomically.
    Returns (ok, step) — step is set when the code is a valid but already-used TOTP."""
    step = _mfa.matched_step(secret, code)
    if step is not None:
        claimed = await db.users.find_one_and_update(
            {"user_id": user["user_id"], "$or": [{"mfa_last_step": {"$lt": step}}, {"mfa_last_step": {"$exists": False}}]},
            {"$set": {"mfa_last_step": step}},
        )
        return claimed is not None, step
    h = _mfa.recovery_hash(code)
    claimed = await db.users.find_one_and_update(
        {"user_id": user["user_id"], "mfa_recovery_hashes": h},
        {"$pull": {"mfa_recovery_hashes": h}, "$addToSet": {"mfa_used_recovery_hashes": h}},
    )
    if claimed is not None:
        return True, None
    used = await db.users.find_one({"user_id": user["user_id"], "mfa_used_recovery_hashes": h}, {"_id": 1})
    return False, ("used" if used else None)


@router.post("/auth/mfa/verify")
async def mfa_verify(req: MfaCodeReq, request: Request, response: Response):
    """Second login step: authenticated by the HttpOnly mfa_pending cookie, not a
    session (there is none yet). Verifies a TOTP (single-use per time-step) or a
    one-time recovery code, then issues the real session."""
    _mfa = _mfa_or_503()
    challenge_id = request.cookies.get("mfa_pending")
    if not challenge_id:
        raise HTTPException(status_code=401, detail="No pending sign-in. Please log in again.")
    ch = await db.mfa_challenges.find_one({"_id": challenge_id, "kind": "login"})
    if not ch or _expired(ch["expires_at"]):
        raise HTTPException(status_code=401, detail="Your sign-in timed out. Please log in again.")
    if ch.get("attempts", 0) >= 5:
        await db.mfa_challenges.delete_one({"_id": challenge_id})
        response.delete_cookie("mfa_pending", path="/api/auth/mfa")
        raise HTTPException(status_code=429, detail="Too many attempts. Please log in again.")

    user = await db.users.find_one({"user_id": ch["user_id"]})
    if not user or not user.get("mfa_enabled") or not user.get("mfa_secret_enc"):
        raise HTTPException(status_code=401, detail="MFA is not active. Please log in again.")
    if ch.get("pw_stamp") != user.get("password_changed_at"):
        # Password was reset after this sign-in started: the old password no longer counts.
        await db.mfa_challenges.delete_one({"_id": challenge_id})
        response.delete_cookie("mfa_pending", path="/api/auth/mfa")
        raise HTTPException(status_code=401, detail="Your sign-in timed out. Please log in again.")

    # Account-level counter across ALL challenges (see login()) — bounds total
    # guesses even across many separately-issued/expired challenges.
    mfa_identifier = f"mfa:{user['user_id']}"
    if not await _reserve_attempt(mfa_identifier, MAX_FAILED):
        await db.mfa_challenges.delete_one({"_id": challenge_id})
        response.delete_cookie("mfa_pending", path="/api/auth/mfa")
        raise HTTPException(status_code=429, detail="Too many failed authenticator attempts. Please log in again later.")

    secret = _mfa.decrypt_secret(user["mfa_secret_enc"])
    code = (req.code or "").strip()
    ok, step = await _claim_mfa_code(user, secret, code, _mfa)
    if not ok:
        # A correct-but-already-used code isn't a guess: don't count it toward lockout.
        if step is not None:
            await _refund_attempt(mfa_identifier)
            if step == "used":
                raise HTTPException(status_code=401, detail="That recovery code has already been used — try another one.")
            raise HTTPException(status_code=401, detail="That code was just used — wait for your authenticator to show the next one.")
        await db.mfa_challenges.update_one({"_id": challenge_id}, {"$inc": {"attempts": 1}})
        await log_security_event("login_mfa_failed", request, email=user.get("email"))
        raise HTTPException(status_code=401, detail="Invalid code. Please try again.")

    # Final check right before issuing: consume the challenge and confirm no reset landed meanwhile.
    gone = await db.mfa_challenges.delete_one({"_id": challenge_id})
    response.delete_cookie("mfa_pending", path="/api/auth/mfa")
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_changed_at": 1})
    if not gone.deleted_count or (fresh or {}).get("password_changed_at") != ch.get("pw_stamp"):
        raise HTTPException(status_code=401, detail="Your sign-in timed out. Please log in again.")
    await _clear_failures([mfa_identifier])
    await log_security_event("login_mfa_success", request, email=user.get("email"))
    return await _issue_login_session(response, request, user)


@router.post("/auth/mfa/disable")
async def mfa_disable(req: MfaDisableReq, request: Request, user: dict = Depends(require_admin)):
    _mfa = _mfa_or_503()
    full = await db.users.find_one({"user_id": user["user_id"]})
    email = (full or user).get("email", "")
    acct_identifier = f"acct:{email}"
    # Wrong codes go on the MFA counter, which a correct password sign-in never resets.
    mfa_identifier = f"mfa:{user['user_id']}"
    if (await _is_locked(acct_identifier, ACCOUNT_MAX_FAILED, ACCOUNT_LOCKOUT_MIN)
            or await _is_locked(mfa_identifier, MAX_FAILED, ACCOUNT_LOCKOUT_MIN)):
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again in 15 minutes.")
    if not full or not await auth_mod.verify_password(req.password, full.get("password_hash") or ""):
        await _record_failure(acct_identifier, email)
        await log_security_event("login_failed", request, email=email)
        raise HTTPException(status_code=401, detail="Password is incorrect.")
    if not full.get("mfa_enabled"):
        await _clear_failures([acct_identifier])
        return {"ok": True, "enabled": False}
    secret = _mfa.decrypt_secret(full["mfa_secret_enc"])
    code = (req.code or "").strip()
    if not await _reserve_attempt(mfa_identifier, MAX_FAILED):
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again in 15 minutes.")
    ok, step = await _claim_mfa_code(full, secret, code, _mfa)
    if not ok:
        if step is not None:
            await _refund_attempt(mfa_identifier)
            raise HTTPException(status_code=401, detail="That code was already used — use a new one.")
        raise HTTPException(status_code=401, detail="That code didn't match.")
    await _clear_failures([acct_identifier, mfa_identifier])
    await db.users.update_one({"user_id": user["user_id"]}, {
        "$set": {"mfa_enabled": False},
        "$unset": {"mfa_secret_enc": "", "mfa_last_step": "", "mfa_recovery_hashes": ""},
    })
    await log_security_event("mfa_disabled", request, email=user.get("email"))
    return {"ok": True, "enabled": False}


class EmailChangeToken(BaseModel):
    token: str


@router.post("/auth/confirm-email-change")
async def confirm_email_change_route(req: EmailChangeToken):
    from services.email_change import confirm_email_change
    return await confirm_email_change(req.token)


@router.post("/auth/cancel-email-change")
async def cancel_email_change_route(req: EmailChangeToken):
    from services.email_change import cancel_by_token
    await cancel_by_token(req.token)
    return {"ok": True}


@router.post("/auth/verify-email")
async def verify_email(req: VerifyEmailRequest, request: Request, response: Response):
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
    if user.get("mfa_enabled"):
        # A verification link must never bypass two-factor: confirm, then send them to sign in.
        return {"verified": True, "login_required": True}
    # Verified — log them in and send a friendly welcome/first-scan email.
    token = await auth_mod.create_session(db, user["user_id"])
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token(), request)
    await maybe_alert_new_device(request, response, user)
    asyncio.create_task(send_welcome_email(user.get("email"), user.get("name") or ""))
    return public_user(user)


@router.post("/auth/forgot-password")
async def forgot_password(req: ForgotPasswordRequest, request: Request):
    # Per-IP throttle first (applied to every request, existing-account or not,
    # so it never reveals whether an account exists). Stops email-bombing.
    await enforce_forgot_password_rate(request)
    _require_email_delivery()
    email = req.email.lower().strip()
    user = await db.users.find_one({"email": email})
    # Only email/password accounts get a reset link. Google-only accounts and
    # unknown emails fall through to the same generic response (no enumeration).
    # Accounts provisioned via the now-removed Google sign-in have no password —
    # let them through too, so reset-password gives them a way to set one instead
    # of being permanently locked out.
    if user and (user.get("password_hash") or user.get("auth_provider") == "google"):
        await _send_password_reset(user["user_id"], email, user.get("name") or "", APP_URL)
    return {"ok": True}


@router.post("/auth/reset-password")
async def reset_password(req: ResetPasswordRequest):
    now = datetime.now(timezone.utc)
    # Peek the (still-valid) token first so a weak-password rejection doesn't
    # burn the single-use link — the user can retry with the same email.
    peek = await db.password_resets.find_one(
        {"token_hash": auth_mod.hash_token(req.token), "consumed_at": None, "expires_at_ts": {"$gt": now}}
    )
    if not peek:
        raise HTTPException(status_code=400, detail="This reset link is invalid or has expired. Please request a new one.")
    enforce_password_strength(req.new_password, email=peek.get("email"))
    # Now atomically consume the token (single-use) if still valid and unexpired.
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
    # auth_provider is normalized to "email" here too, since this is also how a
    # legacy Google-provisioned account (no password) gets one and becomes a
    # regular password account.
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"password_hash": await auth_mod.hash_password(req.new_password),
                  "email_verified": True,
                  "auth_provider": "email",
                  "password_changed_at": now.isoformat()}},
    )
    # Security-critical: invalidate ALL existing sessions and clear any lockout.
    await db.user_sessions.delete_many({"user_id": user["user_id"]})
    # Cancel two-factor sign-ins already in progress with the old password, and any
    # outstanding sign-up verification links (they would otherwise sign someone in).
    await db.mfa_challenges.delete_many({"user_id": user["user_id"], "kind": "login"})
    await db.email_verifications.delete_many({"user_id": user["user_id"]})
    # Clear password/IP lockouts, but keep the two-factor counter (a reset doesn't prove the second factor).
    await db.login_attempts.delete_many({"email": user["email"]})
    await db.password_resets.delete_many({"user_id": user["user_id"]})
    return {"ok": True}


@router.post("/auth/resend-verification")
async def resend_verification(req: ResendVerificationRequest, request: Request):
    # Per-IP throttle FIRST, before any account lookup, so it can't enumerate
    # accounts and can't be used to email-bomb known unverified addresses (SEC-001).
    await enforce_resend_verification_rate(request)
    _require_email_delivery()
    email = req.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if user and user.get("auth_provider") == "email" and not user.get("email_verified", False):
        await _send_verification(user["user_id"], email, user.get("name") or "", APP_URL)
    # Generic response — never leak whether an account exists.
    return {"ok": True}


def _security_page(heading: str, msg: str, action_html: str, ok: bool = True):
    from fastapi.responses import HTMLResponse
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{heading} — Art Garage</title></head>
<body style="margin:0;font-family:Nunito,Segoe UI,Arial,sans-serif;background:#f5f3ef;color:#2b2b2b;">
<div style="max-width:460px;margin:12vh auto;background:#fff;border:2px solid #e6e2da;border-radius:16px;overflow:hidden;text-align:center;">
  <div style="background:#ff7a45;padding:16px;"><span style="font-family:Fredoka,Arial,sans-serif;font-size:22px;font-weight:700;color:#fff;">Art Garage</span></div>
  <div style="padding:32px 28px;">
    <h1 style="font-family:Fredoka,Arial,sans-serif;font-size:24px;margin:0 0 10px;">{heading}</h1>
    <p style="font-size:15px;line-height:1.6;color:#555;margin:0 0 24px;">{msg}</p>
    {action_html}
  </div>
</div></body></html>"""
    return HTMLResponse(page, status_code=200 if ok else 400)


@router.get("/auth/security/not-me")
async def not_me_page(token: str):
    """Login-free 'that wasn't me' CONFIRMATION page. GET NEVER mutates (email
    scanners/prefetchers can't auto-trigger). The button POSTs to confirm."""
    settings_btn = f'<a href="{APP_URL}/settings" style="display:inline-block;background:#ff7a45;color:#fff;text-decoration:none;font-family:Fredoka,Arial,sans-serif;font-weight:700;padding:12px 24px;border-radius:10px;">Open Settings</a>'
    res = auth_mod.verify_action_token(token, "revoke-all")
    if not res:
        return _security_page("Link expired", "This security link is invalid or has expired. If you're worried about your account, change your password from Settings.", settings_btn, ok=False)
    safe = _html.escape(token)
    action = (
        f'<form method="post" action="{APP_URL}/api/auth/security/not-me?token={safe}" style="margin:0;">'
        f'<button type="submit" style="display:inline-block;background:#ff7a45;color:#fff;border:0;cursor:pointer;font-family:Fredoka,Arial,sans-serif;font-size:15px;font-weight:700;padding:12px 24px;border-radius:10px;">Yes, secure my account</button>'
        f'</form>'
    )
    return _security_page(
        "Secure your account?",
        "This will sign you out of all devices and email you a link to set a new password. Confirm below if you didn't make this sign-in.",
        action,
    )


@router.post("/auth/security/not-me")
async def not_me_confirm(token: str, request: Request):
    """Consume the one-time token, revoke every session + remembered device, and
    email a fresh password-reset link. Authorised by the signed token only."""
    settings_btn = f'<a href="{APP_URL}/settings" style="display:inline-block;background:#ff7a45;color:#fff;text-decoration:none;font-family:Fredoka,Arial,sans-serif;font-weight:700;padding:12px 24px;border-radius:10px;">Open Settings</a>'
    res = auth_mod.verify_action_token(token, "revoke-all")
    if not res:
        return _security_page("Link expired", "This security link is invalid or has expired.", settings_btn, ok=False)
    user_id, nonce = res
    now = datetime.now(timezone.utc)
    row = await db.alert_tokens.find_one_and_update(
        {"nonce": nonce, "user_id": user_id, "purpose": "revoke-all", "consumed_at": None},
        {"$set": {"consumed_at": now.isoformat()}},
    )
    if not row:
        return _security_page("Already handled", "Your account was already secured from this link. Nothing more to do.", settings_btn)
    await db.user_sessions.delete_many({"user_id": user_id})
    await db.known_devices.delete_many({"user_id": user_id})
    await log_security_event("security_revoke_all", request, user_id=user_id)
    user = await db.users.find_one({"user_id": user_id})
    has_password = bool(user and user.get("auth_provider") == "email" and user.get("password_hash"))
    if not has_password:
        return _security_page(
            "Your account is secured",
            "We've signed out every device. Sign in again to get back in.",
            settings_btn,
        )
    sent = email_available() and await _send_password_reset(user_id, user["email"], user.get("name") or "", APP_URL)
    if not sent:
        reset_btn = f'<a href="{APP_URL}/login?forgot=1" style="display:inline-block;background:#ff7a45;color:#fff;text-decoration:none;font-family:Fredoka,Arial,sans-serif;font-weight:700;padding:12px 24px;border-radius:10px;">Reset my password</a>'
        return _security_page(
            "Devices signed out, reset email not sent",
            "We've signed out every device, but we couldn't send a password-reset email right now. "
            "Please use Forgot password on the sign-in page in a little while, or contact info@artgarage.app for help.",
            reset_btn,
        )
    return _security_page(
        "Your account is secured",
        "We've signed out every device. Check your inbox for a link to set a new password.",
        settings_btn,
    )




@router.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get(auth_mod.COOKIE_NAME)
    if token:
        await db.user_sessions.delete_one({"session_token": auth_mod.hash_token(token)})
    auth_mod.clear_session_cookie(response, request)
    return {"ok": True}


@router.post("/auth/onboarded")
async def mark_onboarded(user: dict = Depends(current_user)):
    if not user.get("is_guest"):
        await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"onboarded": True}})
    return {"ok": True}


FIRST_USE_TIPS = {"scan", "scan_result", "render", "route", "map", "vehicle_info", "meetup"}


@router.post("/auth/tips/{tip_id}/seen")
async def mark_tip_seen(tip_id: str, user: dict = Depends(current_user)):
    if tip_id not in FIRST_USE_TIPS:
        raise HTTPException(status_code=404, detail="Unknown tip")
    if not user.get("is_guest"):
        await db.users.update_one({"user_id": user["user_id"]}, {"$addToSet": {"tips_seen": tip_id}})
    return {"ok": True}


@router.get("/auth/me")
async def me(request: Request, response: Response, user: dict = Depends(current_user)):
    _echo_csrf(request, response)
    data = public_user(user)
    data["scans_used"] = await scans_this_month(user["user_id"])
    return data


def _echo_csrf(request: Request, response: Response):
    csrf = request.cookies.get(auth_mod.CSRF_COOKIE_NAME)
    if csrf:
        response.headers[auth_mod.CSRF_HEADER_NAME] = csrf


@router.get("/auth/session")
async def session(request: Request, response: Response, user: dict = Depends(optional_user)):
    """Anon-safe session probe: always 200. Lets the no-login-wall homepage
    detect logged-out visitors without emitting a noisy 401 from /auth/me."""
    if user.get("is_anonymous"):
        return {"authenticated": False, "user": None}
    _echo_csrf(request, response)
    data = public_user(user)
    data["scans_used"] = await scans_this_month(user["user_id"])
    return {"authenticated": True, "user": data}
