from datetime import datetime, timezone

from core.db import db


def user_is_pro(user: dict) -> bool:
    pu = user.get("pro_until")
    if not pu:
        return False
    if isinstance(pu, str):
        try:
            pu = datetime.fromisoformat(pu)
        except Exception:
            return False
    if pu.tzinfo is None:
        pu = pu.replace(tzinfo=timezone.utc)
    return pu > datetime.now(timezone.utc)


def month_start() -> str:
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


async def scans_this_month(user_id: str) -> int:
    return await db.scan_events.count_documents(
        {"user_id": user_id, "created_at": {"$gte": month_start()}}
    )


def public_user(user: dict) -> dict:
    return {
        "user_id": user.get("user_id"),
        "email": user.get("email"),
        "name": user.get("name"),
        "picture": user.get("picture"),
        "auth_provider": user.get("auth_provider"),
        "is_pro": user_is_pro(user),
        "pro_until": user.get("pro_until"),
        "bio": user.get("bio"),
        "dream_car": user.get("dream_car"),
        "home_location": user.get("home_location"),
        "preferences": user.get("preferences") or {},
        "is_guest": bool(user.get("is_guest")),
    }
