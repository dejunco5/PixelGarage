import uuid
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, HTTPException, Request, Response, Depends

import auth as auth_mod
from core.db import db
from core.deps import current_user
from core.config import MAX_FAILED, LOCKOUT_MIN, FREE_SCAN_LIMIT
from models.schemas import RegisterRequest, LoginRequest, GoogleSessionRequest
from services.users import public_user, scans_this_month
from services.gamification import apply_badges

router = APIRouter()

DEMO_SOURCE_EMAIL = "demo@pixelgarage.app"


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


async def _seed_guest(guest_id: str):
    """Clone a small curated set of the demo account's cars + routes into the guest,
    reusing already-generated sprites so no AI calls are made. Marked guest=True so
    the data stays out of community feeds/leaderboards."""
    demo = await db.users.find_one({"email": DEMO_SOURCE_EMAIL}, {"user_id": 1})
    if not demo:
        return
    demo_id = demo["user_id"]
    now = datetime.now(timezone.utc)

    recs = await db.car_records.find(
        {"user_id": demo_id, "sprite_image": {"$ne": None}, "collected": {"$ne": False}},
        {"_id": 0},
    ).sort("created_at", -1).limit(8).to_list(8)
    clones = []
    for i, r in enumerate(recs):
        r = dict(r)
        r["id"] = str(uuid.uuid4())
        r["user_id"] = guest_id
        r["user_name"] = "DemoDriver"
        r["user_picture"] = None
        r["guest"] = True
        r.pop("notes", None)
        r["created_at"] = (now - timedelta(days=i)).isoformat()
        r["collected"] = True
        clones.append(r)
    if clones:
        await db.car_records.insert_many(clones)

    routes = await db.routes.find({"user_id": demo_id}, {"_id": 0}).sort("created_at", -1).limit(3).to_list(3)
    rclones = []
    for i, rt in enumerate(routes):
        rt = dict(rt)
        rt["id"] = str(uuid.uuid4())
        rt["user_id"] = guest_id
        rt["user_name"] = "DemoDriver"
        rt["user_picture"] = None
        rt["guest"] = True
        rt["created_at"] = (now - timedelta(days=i)).isoformat()
        rclones.append(rt)
    if rclones:
        await db.routes.insert_many(rclones)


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
    await _seed_guest(guest_id)
    await apply_badges(doc)
    token = await auth_mod.create_session(db, guest_id)
    auth_mod.set_session_cookie(response, token)
    fresh = await db.users.find_one({"user_id": guest_id}, {"_id": 0, "password_hash": 0})
    return public_user(fresh)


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
        "onboarded": False,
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
            "onboarded": False,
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
    data["scan_limit"] = None if data["is_pro"] else FREE_SCAN_LIMIT
    return data
