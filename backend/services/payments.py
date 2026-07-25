from datetime import datetime, timezone, timedelta

from core.db import db
from core.config import PRO_DAYS, SUPPORTER_DAYS
from services.notifications import notify_pro


def _extend_window(user: dict, field: str, days: int) -> str:
    """Return an ISO expiry that extends `field` by `days` from now or current expiry."""
    now = datetime.now(timezone.utc)
    base = now
    cur = user.get(field)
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
    return (base + timedelta(days=days)).isoformat()


async def grant_pro(user_id: str):
    """Extend the user's Pro window by PRO_DAYS from now (or from current expiry)."""
    user = await db.users.find_one({"user_id": user_id})
    if not user:
        return
    new_until = _extend_window(user, "pro_until", PRO_DAYS)
    await db.users.update_one({"user_id": user_id}, {"$set": {"pro_until": new_until}})


async def grant_supporter(user_id: str):
    """Extend the user's Supporter window by SUPPORTER_DAYS and re-enable renewal."""
    user = await db.users.find_one({"user_id": user_id})
    if not user:
        return
    new_until = _extend_window(user, "supporter_until", SUPPORTER_DAYS)
    await db.users.update_one(
        {"user_id": user_id},
        {"$set": {"supporter_until": new_until, "supporter_renew": True}},
    )


async def process_paid_session(session_id: str):
    """Idempotently mark a transaction paid and grant the purchased tier exactly once."""
    txn = await db.payment_transactions.find_one({"session_id": session_id})
    if not txn or txn.get("payment_status") == "paid":
        return
    # Atomic compare-and-swap: only the first caller to flip the status "wins" and
    # grants the tier. Prevents the webhook + status-poll race from double-granting
    # (which would stack _extend_window and give 2x the purchased days).
    res = await db.payment_transactions.update_one(
        {"session_id": session_id, "payment_status": {"$ne": "paid"}},
        {"$set": {"payment_status": "paid", "status": "complete"}},
    )
    if res.modified_count != 1:
        return
    uid = txn.get("user_id")
    if not uid:
        return
    purpose = (txn.get("metadata") or {}).get("purpose") or "pro_upgrade"
    if purpose == "supporter":
        await grant_supporter(uid)
        await notify_pro(uid, "supporter_welcome", dedupe_key=f"supporter_welcome:{session_id}")
    else:
        await grant_pro(uid)
        await notify_pro(uid, "welcome", dedupe_key=f"pro_welcome:{session_id}")


def _reduce_window(user: dict, field: str, days: int):
    """Return an ISO expiry reduced by `days` (undoing a prior grant), floored at
    'now' so a refunded pass ends immediately if it was the only one active."""
    cur = user.get(field)
    if not cur:
        return None
    if isinstance(cur, str):
        try:
            cur = datetime.fromisoformat(cur)
        except Exception:
            return None
    if cur.tzinfo is None:
        cur = cur.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    new = cur - timedelta(days=days)
    if new < now:
        new = now
    return new.isoformat()


async def revoke_grant(user_id: str, purpose: str):
    """Reverse the entitlement a single purchase granted (used on refund/chargeback)."""
    user = await db.users.find_one({"user_id": user_id})
    if not user:
        return
    if purpose == "supporter":
        new_until = _reduce_window(user, "supporter_until", SUPPORTER_DAYS)
        if new_until is not None:
            await db.users.update_one({"user_id": user_id}, {"$set": {"supporter_until": new_until}})
    else:
        new_until = _reduce_window(user, "pro_until", PRO_DAYS)
        if new_until is not None:
            await db.users.update_one({"user_id": user_id}, {"$set": {"pro_until": new_until}})


async def process_refunded_transaction(paddle_transaction_id: str, reason: str = "refund"):
    """Idempotently mark a transaction refunded/charged-back and revoke its grant once."""
    txn = await db.payment_transactions.find_one({"paddle_transaction_id": paddle_transaction_id})
    if not txn:
        return
    res = await db.payment_transactions.update_one(
        {"paddle_transaction_id": paddle_transaction_id, "refunded": {"$ne": True}},
        {"$set": {"refunded": True, "status": "refunded", "refund_reason": reason}},
    )
    if res.modified_count != 1:
        return
    # Only revoke if the purchase had actually been granted.
    if txn.get("payment_status") != "paid":
        return
    uid = txn.get("user_id")
    if not uid:
        return
    purpose = (txn.get("metadata") or {}).get("purpose") or "pro_upgrade"
    await revoke_grant(uid, purpose)
