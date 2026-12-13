import time
import asyncio
import base64
import secrets
import hashlib
import hmac
from datetime import datetime, timezone, timedelta

import bcrypt
from fastapi import HTTPException, Request

from core.config import SIGNING_SECRET as _SIGNING_SECRET
from core.config import COOKIE_SECURE, CSRF_COOKIE_DOMAIN, CSRF_CROSS_SITE

SESSION_DAYS = 7
COOKIE_NAME = "session_token"
# CSRF double-submit cookie/header (defense-in-depth on top of SameSite=Lax).
CSRF_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"

# Long-lived, HMAC-signed "remembered device" cookie used for new-device login
# alerts (NOT for auth — it only decides whether to send the heads-up email).
DEVICE_COOKIE_NAME = "pg_device"
DEVICE_DAYS = 365
# Signing secret for the device cookie + one-time security-action tokens
# ("that wasn't me"). Sourced from core.config (dedicated SECRET_KEY, which
# fails fast if unset) — never a hardcoded/guessable fallback.
_SIGN_SECRET = _SIGNING_SECRET.encode("utf-8")


def _b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _b64ud(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def sign_value(payload: str) -> str:
    """`<b64(payload)>.<b64(hmac-sha256)>` — tamper-evident, not encrypted."""
    sig = hmac.new(_SIGN_SECRET, payload.encode("utf-8"), hashlib.sha256).digest()
    return f"{_b64u(payload.encode('utf-8'))}.{_b64u(sig)}"


def verify_value(token: str):
    """Return the original payload string if the signature is valid, else None."""
    try:
        body_b64, sig_b64 = token.split(".", 1)
        payload = _b64ud(body_b64).decode("utf-8")
        expected = _b64u(hmac.new(_SIGN_SECRET, payload.encode("utf-8"), hashlib.sha256).digest())
        return payload if hmac.compare_digest(sig_b64, expected) else None
    except Exception:
        return None


def issue_device_cookie(user_id: str, device_id: str) -> str:
    return sign_value(f"device|{user_id}|{device_id}")


def verify_device_cookie(user_id: str, token: str):
    payload = verify_value(token)
    if not payload:
        return None
    try:
        kind, uid, device_id = payload.split("|", 2)
    except ValueError:
        return None
    return device_id if kind == "device" and uid == user_id else None


def set_device_cookie(response, value: str):
    response.set_cookie(
        key=DEVICE_COOKIE_NAME, value=value, httponly=True, secure=COOKIE_SECURE,
        samesite="lax", max_age=DEVICE_DAYS * 24 * 3600, path="/",
    )


def issue_action_token(user_id: str, purpose: str, ttl_seconds: int):
    """Signed, single-use (via a stored nonce) security-action token."""
    nonce = secrets.token_urlsafe(16)
    exp = int(time.time()) + ttl_seconds
    token = sign_value(f"action|{purpose}|{user_id}|{exp}|{nonce}")
    return token, nonce, exp


def verify_action_token(token: str, purpose: str):
    """Return (user_id, nonce) if the signed token is valid, unexpired and for
    the expected purpose, else None. Replay protection is enforced separately by
    consuming the nonce in the DB."""
    payload = verify_value(token)
    if not payload:
        return None
    try:
        kind, prp, user_id, exp, nonce = payload.split("|", 4)
    except ValueError:
        return None
    if kind != "action" or prp != purpose:
        return None
    if int(exp) < int(time.time()):
        return None
    return user_id, nonce


def _hash_password_sync(password: str) -> str:
    # bcrypt hashes at most 72 bytes; truncate explicitly (bcrypt 5.0 raises on
    # longer input instead of the old silent truncation). Matches prior behavior.
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")


async def hash_password(password: str) -> str:
    # bcrypt is CPU-bound (~50-100ms); offload so it never blocks the event loop.
    return await asyncio.to_thread(_hash_password_sync, password)


def _verify_password_sync(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8")[:72], hashed.encode("utf-8"))
    except Exception:
        return False


async def verify_password(plain: str, hashed: str) -> bool:
    return await asyncio.to_thread(_verify_password_sync, plain, hashed)


# Precomputed once at import: a bcrypt hash of a random, never-known secret. Used
# ONLY to equalize login/registration response timing when an account is missing
# or has no password, so bcrypt work happens on every attempt regardless of
# whether the email exists (defeats timing-based user enumeration). It can never
# authenticate anyone — the caller still requires a real user row and stored hash.
DUMMY_PASSWORD_HASH = _hash_password_sync(secrets.token_urlsafe(32))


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
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=SESSION_DAYS * 24 * 3600,
        path="/",
    )


def _csrf_domain_for(request) -> "str | None":
    """Share the CSRF cookie across artgarage.app + www only when served from that domain
    (the default .emergent.host address keeps a host-only cookie)."""
    if not CSRF_COOKIE_DOMAIN or request is None:
        return None
    host = (request.headers.get("host") or "").split(":", 1)[0].lower()
    return CSRF_COOKIE_DOMAIN if host == CSRF_COOKIE_DOMAIN or host.endswith("." + CSRF_COOKIE_DOMAIN) else None


def _append_cross_site_csrf(response, token: str, max_age: int):
    # Preview only: matches the proxy's session cookie (Secure; SameSite=None; Partitioned).
    # Expire any leftover unpartitioned csrf_token first; a duplicate makes the header and cookie disagree.
    response.headers.append("set-cookie", f"{CSRF_COOKIE_NAME}=; Max-Age=0; Path=/; Secure; SameSite=Lax")
    response.headers.append(
        "set-cookie",
        f"{CSRF_COOKIE_NAME}={token}; Max-Age={max_age}; Path=/; Secure; SameSite=None; Partitioned",
    )


def set_csrf_cookie(response, token: str, request=None):
    # Readable by JS (NOT httponly) so the SPA can echo it back in the header.
    if CSRF_CROSS_SITE:
        _append_cross_site_csrf(response, token, SESSION_DAYS * 24 * 3600)
    else:
        response.set_cookie(
            key=CSRF_COOKIE_NAME,
            value=token,
            httponly=False,
            secure=COOKIE_SECURE,
            samesite="lax",
            max_age=SESSION_DAYS * 24 * 3600,
            path="/",
            domain=_csrf_domain_for(request),
        )
    # Also hand it over in a header for a SPA on another (CORS-allowed) host that can't read the cookie.
    response.headers[CSRF_HEADER_NAME] = token


def clear_session_cookie(response, request=None):
    response.delete_cookie(COOKIE_NAME, path="/")
    if CSRF_CROSS_SITE:
        _append_cross_site_csrf(response, "", 0)
    else:
        response.delete_cookie(CSRF_COOKIE_NAME, path="/")
    domain = _csrf_domain_for(request)
    if domain:
        response.delete_cookie(CSRF_COOKIE_NAME, path="/", domain=domain)


def _token_from_request(request: Request):
    return request.cookies.get(COOKIE_NAME)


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
