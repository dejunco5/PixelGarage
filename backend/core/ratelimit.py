import os
from datetime import datetime, timezone, timedelta

from fastapi import HTTPException, Request

from core.db import db
from core.config import TRUSTED_PROXY_HOPS
from core.cache import _get_redis, _ns

_RL_PREFIX = "rl:"


async def _over(coll: str, field: str, value: str, window_min: int, limit: int, now: datetime) -> bool:
    """Count one hit for `value` and say whether it is over `limit` in the window (Phase 21, REQ-245).
    Redis INCR on a per-window counter when Redis is up; the Mongo rolling count is the fallback."""
    r = _get_redis()
    if r is not None:
        try:
            win = window_min * 60
            key = _ns(f"{_RL_PREFIX}{coll}:{field}:{value}:{int(now.timestamp()) // win}")
            pipe = r.pipeline()
            pipe.incr(key)
            pipe.expire(key, win + 5)
            n, _ = await pipe.execute()
            return int(n) > limit
        except Exception:
            pass
    count = await db[coll].count_documents({field: value, "ts": {"$gte": now - timedelta(minutes=window_min)}})
    if count >= limit:
        return True
    await db[coll].insert_one({field: value, "ts": now})
    return False


async def reset_rate(coll: str):
    """Clear one limiter's counters (tests / admin)."""
    r = _get_redis()
    if r is not None:
        try:
            async for k in r.scan_iter(match=_ns(f"{_RL_PREFIX}{coll}:*")):
                await r.delete(k)
        except Exception:
            pass
    await db[coll].delete_many({})

# Anti-abuse throttle for expensive AI endpoints (recognize, vehicle-info,
# blurb, sprite regen). This is NOT a product quota — the caps are generous
# enough that normal use never hits them; it only stops a single account/IP
# from looping the paid AI calls and running up cost / starving the shared queue.
AI_WINDOW_MIN = 10
AI_MAX_PER_USER = 20
AI_MAX_PER_IP = 40


def client_ip(request: Request) -> str:
    """Client IP behind the ingress. Reads TRUSTED_PROXY_HOPS from the RIGHT of
    X-Forwarded-For so a client-supplied leftmost value can't spoof it."""
    if request is None:
        return "unknown"
    xff = request.headers.get("x-forwarded-for", "")
    parts = [p.strip() for p in xff.split(",") if p.strip()]
    if parts:
        idx = max(0, len(parts) - TRUSTED_PROXY_HOPS)
        return parts[idx]
    return request.client.host if request.client else "unknown"


async def enforce_ai_rate(user_id: str, request: Request):
    """Record an AI call and reject (429) if the user or their IP is over the burst cap."""
    now = datetime.now(timezone.utc)
    ip = client_ip(request)
    msg = "You're doing that a bit too fast — please wait a moment and try again."
    if await _over("ai_rate_events", "user_id", user_id, AI_WINDOW_MIN, AI_MAX_PER_USER, now):
        raise HTTPException(status_code=429, detail=msg)
    if ip and ip != "unknown" and await _over("ai_rate_events", "ip", ip, AI_WINDOW_MIN, AI_MAX_PER_IP, now):
        raise HTTPException(status_code=429, detail=msg)


# Anti-spam throttle for the public (unauthenticated) support endpoints
# (bug / DMCA / contact). Generous per-IP cap that normal use never hits.
SUPPORT_WINDOW_MIN = 60
SUPPORT_MAX_PER_IP = 10


async def enforce_support_rate(request: Request):
    now = datetime.now(timezone.utc)
    ip = client_ip(request)
    if ip and ip != "unknown" and await _over("support_rate_events", "ip", ip, SUPPORT_WINDOW_MIN, SUPPORT_MAX_PER_IP, now):
        raise HTTPException(
            status_code=429,
            detail="Too many submissions from this network. Please try again later.",
        )


# Anti-abuse throttle for the public forgot-password endpoint. Stops an attacker
# from email-bombing a known address (Resend cost + sender reputation). Applied
# per-IP on EVERY submission regardless of whether the email maps to a real
# account, so it can't be used to enumerate accounts.
FORGOT_PW_WINDOW_MIN = 60
FORGOT_PW_MAX_PER_IP = int(os.environ.get('FORGOT_PW_MAX_PER_IP', '8'))


async def enforce_forgot_password_rate(request: Request):
    now = datetime.now(timezone.utc)
    ip = client_ip(request)
    if ip and ip != "unknown" and await _over("forgot_pw_rate_events", "ip", ip, FORGOT_PW_WINDOW_MIN, FORGOT_PW_MAX_PER_IP, now):
        raise HTTPException(
            status_code=429,
            detail="Too many password reset requests. Please try again in a little while.",
        )


# Anti-abuse throttle for the public resend-verification endpoint (SEC-001).
# Stops an attacker from email-bombing known unverified addresses (Resend cost +
# sender reputation). Applied per-IP on EVERY submission at the very start of the
# handler, BEFORE any account lookup, so it can't be used to enumerate accounts
# and the response stays generic.
RESEND_VERIFY_WINDOW_MIN = 60
RESEND_VERIFY_MAX_PER_IP = 8


async def enforce_resend_verification_rate(request: Request):
    now = datetime.now(timezone.utc)
    ip = client_ip(request)
    if ip and ip != "unknown" and await _over("resend_verify_rate_events", "ip", ip, RESEND_VERIFY_WINDOW_MIN, RESEND_VERIFY_MAX_PER_IP, now):
        raise HTTPException(
            status_code=429,
            detail="Too many verification email requests. Please try again in a little while.",
        )


# Anti-abuse throttle for the public geocoding proxy. Only uncached lookups that
# actually reach OpenStreetMap count, so normal typing/browsing never hits it.
GEO_WINDOW_MIN = 10
GEO_MAX_PER_IP = 60


async def enforce_geo_rate(request: Request):
    now = datetime.now(timezone.utc)
    ip = client_ip(request)
    if ip and ip != "unknown" and await _over("geo_rate_events", "ip", ip, GEO_WINDOW_MIN, GEO_MAX_PER_IP, now):
        raise HTTPException(status_code=429, detail="Too many location lookups. Please wait a moment and try again.")


CHECKIN_WINDOW_MIN = 10
CHECKIN_MAX_PER_USER = 20


async def enforce_checkin_rate(user_id: str, request: Request):
    """Landmark check-in attempts and check-in photos (Phase 25)."""
    now = datetime.now(timezone.utc)
    if await _over("landmark_rate_events", "user", user_id, CHECKIN_WINDOW_MIN, CHECKIN_MAX_PER_USER, now):
        raise HTTPException(status_code=429, detail="Too many check-in attempts. Please wait a few minutes and try again.")
