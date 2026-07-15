import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, Response, Depends

import auth as auth_mod
from core.db import db
from core.deps import current_user
from core.config import MAX_FAILED, LOCKOUT_MIN, FREE_SCAN_LIMIT
from models.schemas import RegisterRequest, LoginRequest, GoogleSessionRequest
from services.users import public_user, scans_this_month

router = APIRouter()


@router.post("/auth/register")
async def register(req: RegisterRequest, response: Response):
    email = req.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    doc = {
        "user_id": user_id,
        "email": email,
        "name": req.name.strip(),
        "picture": None,
        "password_hash": auth_mod.hash_password(req.password),
        "auth_provider": "email",
        "earned_badges": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(doc)
    token = await auth_mod.create_session(db, user_id)
    auth_mod.set_session_cookie(response, token)
    return public_user(doc)


@router.post("/auth/login")
async def login(req: LoginRequest, request: Request, response: Response):
    email = req.email.lower().strip()
    # Real client IP: behind k8s ingress request.client.host is the pod IP, so
    # prefer the first hop of X-Forwarded-For to keep the lockout counter consistent.
    xff = request.headers.get("x-forwarded-for", "")
    ip = xff.split(",")[0].strip() if xff else (request.client.host if request.client else "unknown")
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

    await db.login_attempts.delete_one({"identifier": identifier})
    token = await auth_mod.create_session(db, user["user_id"])
    auth_mod.set_session_cookie(response, token)
    return public_user(user)


@router.post("/auth/google-session")
async def google_session(req: GoogleSessionRequest, response: Response):
    data = await auth_mod.fetch_emergent_user(req.session_id)
    email = data["email"].lower().strip()
    existing = await db.users.find_one({"email": email})
    if existing:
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
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    token = await auth_mod.create_session(db, user_id, token=data.get("session_token"))
    auth_mod.set_session_cookie(response, token)
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    return public_user(user)


@router.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get(auth_mod.COOKIE_NAME)
    if token:
        await db.user_sessions.delete_one({"session_token": token})
    auth_mod.clear_session_cookie(response)
    return {"ok": True}


@router.get("/auth/me")
async def me(user: dict = Depends(current_user)):
    data = public_user(user)
    used = await scans_this_month(user["user_id"])
    data["scans_used"] = used
    data["scan_limit"] = None if data["is_pro"] else FREE_SCAN_LIMIT
    return data
