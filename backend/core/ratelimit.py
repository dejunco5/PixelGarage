import os
from datetime import datetime, timezone, timedelta

from fastapi import HTTPException, Request

from core.db import db
from core.config import TRUSTED_PROXY_HOPS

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
    """Record an AI call and reject (429) if the user or their IP has exceeded
    the rolling-window burst cap. Events auto-expire via the ai_rate_events TTL
    index created at startup."""
    now = datetime.now(timezone.utc)
    window = now - timedelta(minutes=AI_WINDOW_MIN)
    ip = client_ip(request)
    user_calls = await db.ai_rate_events.count_documents({"user_id": user_id, "ts": {"$gte": window}})
    if user_calls >= AI_MAX_PER_USER:
        raise HTTPException(status_code=429, detail="You're doing that a bit too fast — please wait a moment and try again.")
    if ip and ip != "unknown":
        ip_calls = await db.ai_rate_events.count_documents({"ip": ip, "ts": {"$gte": window}})
        if ip_calls >= AI_MAX_PER_IP:
            raise HTTPException(status_code=429, detail="You're doing that a bit too fast — please wait a moment and try again.")
    await db.ai_rate_events.insert_one({"user_id": user_id, "ip": ip, "ts": now})


# Anti-spam throttle for the public (unauthenticated) support endpoints
# (bug / DMCA / contact). Generous per-IP cap that normal use never hits.
SUPPORT_WINDOW_MIN = 60
SUPPORT_MAX_PER_IP = 10


async def enforce_support_rate(request: Request):
    now = datetime.now(timezone.utc)
    window = now - timedelta(minutes=SUPPORT_WINDOW_MIN)
    ip = client_ip(request)
    if ip and ip != "unknown":
        count = await db.support_rate_events.count_documents({"ip": ip, "ts": {"$gte": window}})
        if count >= SUPPORT_MAX_PER_IP:
            raise HTTPException(
                status_code=429,
                detail="Too many submissions from this network. Please try again later.",
            )
    await db.support_rate_events.insert_one({"ip": ip, "ts": now})


# Anti-abuse throttle for the public forgot-password endpoint. Stops an attacker
# from email-bombing a known address (Resend cost + sender reputation). Applied
# per-IP on EVERY submission regardless of whether the email maps to a real
# account, so it can't be used to enumerate accounts.
FORGOT_PW_WINDOW_MIN = 60
FORGOT_PW_MAX_PER_IP = int(os.environ.get('FORGOT_PW_MAX_PER_IP', '8'))


async def enforce_forgot_password_rate(request: Request):
    now = datetime.now(timezone.utc)
    window = now - timedelta(minutes=FORGOT_PW_WINDOW_MIN)
    ip = client_ip(request)
    if ip and ip != "unknown":
        count = await db.forgot_pw_rate_events.count_documents({"ip": ip, "ts": {"$gte": window}})
        if count >= FORGOT_PW_MAX_PER_IP:
            raise HTTPException(
                status_code=429,
                detail="Too many password reset requests. Please try again in a little while.",
            )
    await db.forgot_pw_rate_events.insert_one({"ip": ip, "ts": now})


# Anti-abuse throttle for the public resend-verification endpoint (SEC-001).
# Stops an attacker from email-bombing known unverified addresses (Resend cost +
# sender reputation). Applied per-IP on EVERY submission at the very start of the
# handler, BEFORE any account lookup, so it can't be used to enumerate accounts
# and the response stays generic.
RESEND_VERIFY_WINDOW_MIN = 60
RESEND_VERIFY_MAX_PER_IP = 8


async def enforce_resend_verification_rate(request: Request):
    now = datetime.now(timezone.utc)
    window = now - timedelta(minutes=RESEND_VERIFY_WINDOW_MIN)
    ip = client_ip(request)
    if ip and ip != "unknown":
        count = await db.resend_verify_rate_events.count_documents({"ip": ip, "ts": {"$gte": window}})
        if count >= RESEND_VERIFY_MAX_PER_IP:
            raise HTTPException(
                status_code=429,
                detail="Too many verification email requests. Please try again in a little while.",
            )
    await db.resend_verify_rate_events.insert_one({"ip": ip, "ts": now})


# Anti-abuse throttle for the public geocoding proxy. Only uncached lookups that
# actually reach OpenStreetMap count, so normal typing/browsing never hits it.
GEO_WINDOW_MIN = 10
GEO_MAX_PER_IP = 60


async def enforce_geo_rate(request: Request):
    now = datetime.now(timezone.utc)
    window = now - timedelta(minutes=GEO_WINDOW_MIN)
    ip = client_ip(request)
    if ip and ip != "unknown":
        count = await db.geo_rate_events.count_documents({"ip": ip, "ts": {"$gte": window}})
        if count >= GEO_MAX_PER_IP:
            raise HTTPException(status_code=429, detail="Too many location lookups. Please wait a moment and try again.")
    await db.geo_rate_events.insert_one({"ip": ip, "ts": now})
