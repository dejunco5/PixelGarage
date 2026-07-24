import uuid
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, HTTPException, Request, Response, Depends

import auth as auth_mod
from core.db import db
from core.deps import current_user, optional_user
from core.config import MAX_FAILED, LOCKOUT_MIN, FREE_SCAN_LIMIT, TRUSTED_PROXY_HOPS, REGISTER_MAX_PER_IP, REGISTER_WINDOW_MIN
from models.schemas import RegisterRequest, LoginRequest, GoogleSessionRequest
from services.users import public_user, scans_this_month
from services.gamification import apply_badges

router = APIRouter()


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
        "earned_badges": [],
        "onboarded": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(doc)
    token = await auth_mod.create_session(db, user_id)
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token())
    return public_user(doc)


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
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {"name": data.get("name"), "picture": data.get("picture")}},
        )
    else:
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        await db.users.insert_one({
            "user_id": user_id,
            "email": email,
            "name": data.get("name"),
            "picture": data.get("picture"),
            "password_hash": None,
            "auth_provider": "google",
            "earned_badges": [],
            "onboarded": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    token = await auth_mod.create_session(db, user_id, token=data.get("session_token"))
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token())
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    return public_user(user)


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
