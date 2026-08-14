from datetime import datetime, timezone
from typing import Optional

from core.db import db
from core.config import BOOTSTRAP_ADMIN_EMAIL, FREE_SCAN_LIMIT, PRO_SCAN_LIMIT, SUPPORTER_SCAN_LIMIT


def user_is_admin(user: dict) -> bool:
    if bool(user.get("is_admin")):
        return True
    email = (user.get("email") or "").lower().strip()
    return bool(BOOTSTRAP_ADMIN_EMAIL) and email == BOOTSTRAP_ADMIN_EMAIL


def user_is_owner(user: dict) -> bool:
    # Owner status is reserved for the app owner (bootstrap admin) only.
    # Owners always have admin capabilities too (user_is_admin also checks
    # the bootstrap email), so being an Owner implies being an admin.
    email = (user.get("email") or "").lower().strip()
    return bool(BOOTSTRAP_ADMIN_EMAIL) and email == BOOTSTRAP_ADMIN_EMAIL


def user_is_supporter(user: dict) -> bool:
    su = user.get("supporter_until")
    if not su:
        return False
    if isinstance(su, str):
        try:
            su = datetime.fromisoformat(su)
        except Exception:
            return False
    if su.tzinfo is None:
        su = su.replace(tzinfo=timezone.utc)
    return su > datetime.now(timezone.utc)


def user_is_pro(user: dict) -> bool:
    if user_is_admin(user):
        return True
    if user_is_supporter(user):
        return True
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


def has_gemini_key(user: dict) -> bool:
    return bool(user.get("gemini_api_key_enc"))


def scan_limit_for(user: dict) -> Optional[int]:
    """Monthly scan ceiling for this user. None means unlimited.

    Priority: Owner > BYOK (own Gemini key) > Admin/Supporter > Pro > Free.
    user_is_pro() is a superset check (true for admin/supporter too), so it
    must be checked LAST among the paid tiers or it would wrongly assign
    admin/supporter accounts the lower Pro number.
    """
    if user_is_owner(user):
        return None
    if has_gemini_key(user):
        return None
    if user_is_admin(user) or user_is_supporter(user):
        return SUPPORTER_SCAN_LIMIT
    if user_is_pro(user):
        return PRO_SCAN_LIMIT
    return FREE_SCAN_LIMIT


def public_user(user: dict) -> dict:
    is_guest = bool(user.get("is_guest"))
    return {
        "user_id": user.get("user_id"),
        "email": "demo@demo.pixelgarage.net" if is_guest else user.get("email"),
        "name": user.get("name"),
        "picture": user.get("picture"),
        "auth_provider": user.get("auth_provider"),
        "is_pro": user_is_pro(user),
        "is_admin": user_is_admin(user),
        "is_owner": user_is_owner(user),
        "is_supporter": user_is_supporter(user),
        "pro_until": user.get("pro_until"),
        "supporter_until": user.get("supporter_until"),
        "supporter_renew": bool(user.get("supporter_renew", True)),
        "paddle_customer_id": user.get("paddle_customer_id"),
        "paddle_subscription_id": user.get("paddle_subscription_id"),
        "subscription_status": user.get("subscription_status"),
        "subscription_interval": user.get("subscription_interval"),
        "created_at": user.get("created_at"),
        "timezone": user.get("timezone"),
        "timezone_manual": bool(user.get("timezone_manual")),
        "bio": user.get("bio"),
        "dream_car": user.get("dream_car"),
        "dream_ride": user.get("dream_ride"),
        "home_location": user.get("home_location"),
        "preferences": user.get("preferences") or {},
        "is_guest": is_guest,
        "onboarded": bool(user.get("onboarded", True)),
        "has_gemini_key": has_gemini_key(user),
        "scan_limit": scan_limit_for(user),
    }
