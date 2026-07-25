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


# --- Auto-block threshold (admin-configurable) --------------------------------
DEFAULT_SECURITY_SETTINGS = {
    "auto_block_enabled": False,
    "auto_block_threshold": 10,   # failed logins from one IP...
    "auto_block_window_min": 15,  # ...within this many minutes...
    "auto_block_hours": 24,       # ...triggers a block of this length.
}


async def get_security_settings() -> dict:
    doc = await db.security_settings.find_one({"_id": "singleton"}) or {}
    return {k: doc.get(k, v) for k, v in DEFAULT_SECURITY_SETTINGS.items()}


async def update_security_settings(patch: dict) -> dict:
    clean = {}
    if "auto_block_enabled" in patch and patch["auto_block_enabled"] is not None:
        clean["auto_block_enabled"] = bool(patch["auto_block_enabled"])
    for key, lo, hi in (("auto_block_threshold", 2, 1000),
                        ("auto_block_window_min", 1, 1440),
                        ("auto_block_hours", 1, 168)):
        if patch.get(key) is not None:
            clean[key] = max(lo, min(int(patch[key]), hi))
    if clean:
        await db.security_settings.update_one({"_id": "singleton"}, {"$set": clean}, upsert=True)
    return await get_security_settings()


async def maybe_auto_block(ip) -> bool:
    """Called right after a failed login is logged. If auto-block is enabled and
    this IP has crossed the configured failed-login threshold within the window,
    block it automatically. Returns True if a block was applied."""
    ip = normalize_ip(ip)
    if not ip:
        return False
    cfg = await get_security_settings()
    if not cfg["auto_block_enabled"]:
        return False
    window = datetime.now(timezone.utc) - timedelta(minutes=cfg["auto_block_window_min"])
    count = await db.security_events.count_documents(
        {"event": "login_failed", "ip": ip, "created_at": {"$gte": window}}
    )
    if count >= cfg["auto_block_threshold"]:
        await block_ip(ip, cfg["auto_block_hours"], "system", "auto",
                       f"Auto-blocked: {count} failed logins in {cfg['auto_block_window_min']}m")
        return True
    return False
