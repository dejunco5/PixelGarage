"""New-device login alerts. Best-effort: never raises into the login path.

On a successful sign-in we recognise the device via a long-lived, HMAC-signed
cookie. If it's a new device on an already-established account, we email a
heads-up with a login-free 'that wasn't me' link. The very first device on a
new account is trusted silently (it's the account's baseline)."""
import asyncio
import logging
import secrets
from datetime import datetime, timezone

import httpx

import auth as auth_mod
from core.db import db
from core.config import APP_URL
from core.ratelimit import client_ip
from services.email import send_new_device_alert

logger = logging.getLogger("security_alerts")

ALERT_TOKEN_TTL = 24 * 3600  # "that wasn't me" links are valid for 24h.


def _parse_ua(ua: str) -> str:
    ua = ua or ""
    if "Edg" in ua:
        browser = "Edge"
    elif "OPR" in ua or "Opera" in ua:
        browser = "Opera"
    elif "Firefox" in ua:
        browser = "Firefox"
    elif "Chrome" in ua or "CriOS" in ua:
        browser = "Chrome"
    elif "Safari" in ua:
        browser = "Safari"
    else:
        browser = "a browser"
    if "iPhone" in ua:
        os_name = "iPhone"
    elif "iPad" in ua:
        os_name = "iPad"
    elif "Android" in ua:
        os_name = "Android"
    elif "Windows" in ua:
        os_name = "Windows"
    elif "Mac OS" in ua or "Macintosh" in ua:
        os_name = "Mac"
    elif "Linux" in ua:
        os_name = "Linux"
    else:
        os_name = "an unknown device"
    return f"{browser} on {os_name}"


async def _geo(ip: str):
    """Best-effort coarse location (City, Country) from a keyless geo-IP lookup."""
    if not ip or ip in ("unknown", "127.0.0.1", "::1"):
        return None
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            r = await c.get(f"https://ipwho.is/{ip}")
        d = r.json()
        if d.get("success"):
            parts = [p for p in (d.get("city"), d.get("region"), d.get("country")) if p]
            # City + country is plenty; region only if no city.
            if d.get("city"):
                parts = [p for p in (d.get("city"), d.get("country")) if p]
            return ", ".join(parts) or None
    except Exception as e:
        logger.info("geo lookup failed for %s: %s", ip, e)
    return None


async def _alert_task(user_id: str, email: str, name: str, ip: str, ua: str):
    try:
        now = datetime.now(timezone.utc)
        location = await _geo(ip)
        token, nonce, exp = auth_mod.issue_action_token(user_id, "revoke-all", ALERT_TOKEN_TTL)
        await db.alert_tokens.insert_one({
            "nonce": nonce,
            "user_id": user_id,
            "purpose": "revoke-all",
            "consumed_at": None,
            "created_at": now.isoformat(),
            "expires_at_ts": datetime.fromtimestamp(exp, tz=timezone.utc),
        })
        action_url = f"{APP_URL}/api/auth/security/not-me?token={token}"
        when = now.strftime("%b %d, %Y at %H:%M UTC")
        await send_new_device_alert(email, name, when, ip, location, _parse_ua(ua), action_url)
    except Exception as e:
        logger.warning("new-device alert failed for %s: %s", user_id, e)


async def maybe_alert_new_device(request, response, user: dict):
    """Recognise the signing-in device; record + set the cookie if new, and
    schedule an alert email (background) for a new device on an established
    account. Fast path (cookie set, DB upsert) runs inline; the slow bits
    (geo lookup + email) are fire-and-forget so login stays snappy."""
    if not user or user.get("is_guest"):
        return
    user_id = user.get("user_id")
    email = user.get("email")
    if not user_id or not email:
        return
    cookie = request.cookies.get(auth_mod.DEVICE_COOKIE_NAME)
    device_id = None
    known = False
    if cookie:
        device_id = auth_mod.verify_device_cookie(user_id, cookie)
        if device_id:
            known = await db.known_devices.find_one(
                {"user_id": user_id, "device_id": device_id}, {"_id": 1}
            ) is not None
    now = datetime.now(timezone.utc)
    if known:
        await db.known_devices.update_one(
            {"user_id": user_id, "device_id": device_id},
            {"$set": {"last_seen_at": now.isoformat()}},
        )
        return
    first_device = await db.known_devices.count_documents({"user_id": user_id}) == 0
    device_id = device_id or secrets.token_urlsafe(18)
    await db.known_devices.update_one(
        {"user_id": user_id, "device_id": device_id},
        {"$setOnInsert": {"user_id": user_id, "device_id": device_id, "first_seen_at": now.isoformat()},
         "$set": {"last_seen_at": now.isoformat()}},
        upsert=True,
    )
    auth_mod.set_device_cookie(response, auth_mod.issue_device_cookie(user_id, device_id))
    if first_device:
        return
    ip = client_ip(request)
    ua = request.headers.get("user-agent", "")
    asyncio.create_task(_alert_task(user_id, email, user.get("name") or "", ip, ua))
