"""Admin-controlled temporary IP blocklist. Pure Mongo + TTL, consistent with
the other throttle patterns. A blocked IP is rejected at the top of login
BEFORE any password work. TTL auto-expires rows, but callers still check
`expires_at > now` because TTL cleanup lags up to ~60s."""
from datetime import datetime, timezone, timedelta
from ipaddress import ip_address

from core.db import db


def normalize_ip(raw) -> str | None:
    if not raw:
        return None
    try:
        return str(ip_address(str(raw).strip()))
    except ValueError:
        return None


async def is_ip_blocked(ip) -> bool:
    ip = normalize_ip(ip)
    if not ip:
        return False
    now = datetime.now(timezone.utc)
    doc = await db.blocked_ips.find_one({"ip": ip, "expires_at": {"$gt": now}}, {"_id": 1})
    return doc is not None


async def block_ip(ip: str, hours: int, admin_id: str, admin_email: str = None, reason: str = None) -> dict:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=hours)
    await db.blocked_ips.update_one(
        {"ip": ip},
        {"$set": {
            "ip": ip,
            "reason": reason,
            "blocked_at": now,
            "expires_at": expires_at,
            "blocked_by": admin_id,
            "blocked_by_email": admin_email,
        }},
        upsert=True,
    )
    return {"ip": ip, "expires_at": expires_at}


async def unblock_ip(ip) -> None:
    ip = normalize_ip(ip)
    if ip:
        await db.blocked_ips.delete_one({"ip": ip})


async def list_blocked_ips() -> list:
    now = datetime.now(timezone.utc)
    return await db.blocked_ips.find(
        {"expires_at": {"$gt": now}}, {"_id": 0}
    ).sort("expires_at", 1).to_list(100)
