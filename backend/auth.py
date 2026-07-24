import secrets
import hashlib
import hmac
from datetime import datetime, timezone, timedelta

import bcrypt
import httpx
from fastapi import HTTPException, Request

SESSION_DAYS = 7
COOKIE_NAME = "session_token"
# CSRF double-submit cookie/header (defense-in-depth on top of SameSite=Lax).
CSRF_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"
EMERGENT_SESSION_URL = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def hash_token(raw: str) -> str:
    """SHA-256 of a session token, stored at rest so a DB read alone can't reuse
    sessions. Fast hash is correct here: the token is already high-entropy random."""
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def constant_time_equals(a, b) -> bool:
    if not a or not b:
        return False
    return hmac.compare_digest(str(a), str(b))


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


async def create_session(db, user_id: str, token: str = None):
    token = token or secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)
    await db.user_sessions.insert_one({
        "user_id": user_id,
        # Store only the hash; the raw token lives in the cookie, never in the DB.
        "session_token": hash_token(token),
        "expires_at": expires.isoformat(),
        # BSON Date mirror of expires_at, used by the MongoDB TTL index for
        # background cleanup of stale sessions (app still enforces expiry lazily).
        "expires_at_ts": expires,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return token


def set_session_cookie(response, token: str):
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=SESSION_DAYS * 24 * 3600,
        path="/",
    )


def set_csrf_cookie(response, token: str):
    # Readable by JS (NOT httponly) so the SPA can echo it back in the header.
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=token,
        httponly=False,
        secure=True,
        samesite="lax",
        max_age=SESSION_DAYS * 24 * 3600,
        path="/",
    )


def clear_session_cookie(response):
    response.delete_cookie(COOKIE_NAME, path="/")
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")


def _token_from_request(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            token = auth[7:]
    return token


async def get_current_user(request: Request, db) -> dict:
    token = _token_from_request(request)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    session = await db.user_sessions.find_one({"session_token": hash_token(token)}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=401, detail="Invalid session")
    exp = session["expires_at"]
    if isinstance(exp, str):
        exp = datetime.fromisoformat(exp)
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        await db.user_sessions.delete_one({"session_token": hash_token(token)})
        raise HTTPException(status_code=401, detail="Session expired")
    user = await db.users.find_one({"user_id": session["user_id"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if user.get("is_locked"):
        # Locked accounts are logged out immediately and can't use lingering sessions.
        await db.user_sessions.delete_one({"session_token": hash_token(token)})
        raise HTTPException(status_code=401, detail="Your account has been locked. Please contact support.")
    return user


async def fetch_emergent_user(session_id: str) -> dict:
    async with httpx.AsyncClient() as c:
        r = await c.get(EMERGENT_SESSION_URL, headers={"X-Session-ID": session_id}, timeout=30)
    if r.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid or expired Google session")
    return r.json()
