from datetime import datetime, timezone, timedelta

from core.db import db
from core.config import PRO_DAYS
from services.notifications import notify_pro


async def grant_pro(user_id: str):
    """Extend the user's Pro window by PRO_DAYS from now (or from current expiry)."""
    user = await db.users.find_one({"user_id": user_id})
    if not user:
        return
    now = datetime.now(timezone.utc)
    base = now
    cur = user.get("pro_until")
    if cur:
        if isinstance(cur, str):
            try:
                cur = datetime.fromisoformat(cur)
            except Exception:
                cur = None
        if cur:
            if cur.tzinfo is None:
                cur = cur.replace(tzinfo=timezone.utc)
            if cur > now:
                base = cur
    new_until = (base + timedelta(days=PRO_DAYS)).isoformat()
    await db.users.update_one({"user_id": user_id}, {"$set": {"pro_until": new_until}})


async def process_paid_session(session_id: str):
    """Idempotently mark a transaction paid and grant Pro exactly once."""
    txn = await db.payment_transactions.find_one({"session_id": session_id})
    if not txn or txn.get("payment_status") == "paid":
        return
    await db.payment_transactions.update_one(
        {"session_id": session_id}, {"$set": {"payment_status": "paid", "status": "complete"}}
    )
    if txn.get("user_id"):
        await grant_pro(txn["user_id"])
        await notify_pro(txn["user_id"], "welcome", dedupe_key=f"pro_welcome:{session_id}")
