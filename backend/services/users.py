from datetime import datetime, timezone
from typing import Optional

from core.db import db
from core.config import BOOTSTRAP_ADMIN_EMAIL


def _is_verified_bootstrap(user: dict) -> bool:
    # The owner email only grants rights once that address is confirmed, so an
    # unverified account (or an email change) can never claim it.
    email = (user.get("email") or "").lower().strip()
    return bool(BOOTSTRAP_ADMIN_EMAIL) and email == BOOTSTRAP_ADMIN_EMAIL and bool(user.get("email_verified"))


def user_is_admin(user: dict) -> bool:
    if bool(user.get("is_admin")):
        return True
    return _is_verified_bootstrap(user)


def user_is_owner(user: dict) -> bool:
    # Owner status is reserved for the app owner (bootstrap admin) only.
    # Owners always have admin capabilities too (user_is_admin also checks
    # the bootstrap email), so being an Owner implies being an admin.
    return _is_verified_bootstrap(user)


def user_is_supporter(user: dict) -> bool:
    # Supporter is a thank-you badge granted by an admin (no payments).
    return bool(user.get("supporter_badge"))


def month_start() -> str:
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


async def scans_this_month(user_id: str) -> int:
    return await db.scan_events.count_documents(
        {"user_id": user_id, "created_at": {"$gte": month_start()}, "refunded": {"$ne": True}}
    )


def has_gemini_key(user: dict) -> bool:
    return bool(user.get("gemini_api_key_enc"))


SPRITE_RECHECK_HOURS = 24


def sprites_need_billing(user: dict) -> bool:
    """True while we recently saw the user's own key refuse image generation
    (no billing). Re-tried automatically after SPRITE_RECHECK_HOURS."""
    if not user.get("sprites_billing_off"):
        return False
    try:
        checked = datetime.fromisoformat(user.get("sprites_checked_at") or "")
    except ValueError:
        return False
    return (datetime.now(timezone.utc) - checked).total_seconds() < SPRITE_RECHECK_HOURS * 3600


def scan_limit_for(user: dict) -> Optional[int]:
    """None = can scan (has their own Gemini key). 0 = can't scan. Everyone,
    the Owner included, brings their own key; only background jobs use the app key."""
    if has_gemini_key(user):
        return None
    return 0


def public_user(user: dict) -> dict:
    is_guest = bool(user.get("is_guest"))
    return {
        "user_id": user.get("user_id"),
        "email": "demo@demo.pixelgarage.net" if is_guest else user.get("email"),
        "name": user.get("name"),
        "picture": user.get("picture"),
        "auth_provider": user.get("auth_provider"),
        "is_admin": user_is_admin(user),
        "is_owner": user_is_owner(user),
        "is_supporter": user_is_supporter(user),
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
        "pending_email": user.get("pending_email"),
        "sprites_need_billing": has_gemini_key(user) and sprites_need_billing(user),
        "scan_limit": scan_limit_for(user),
    }
