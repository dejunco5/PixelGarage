from datetime import datetime, timezone, timedelta

from core.db import db
from core.config import PRO_DAYS, SUPPORTER_DAYS, PADDLE_PRICE_TO_TIER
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
    # Subscription grants store the tier directly; legacy one-time rows use metadata.purpose.
    if txn.get("tier"):
        field = "supporter_until" if txn["tier"] == "supporter" else "pro_until"
        now_iso = datetime.now(timezone.utc).isoformat()
        await db.users.update_one(
            {"user_id": uid},
            {"$set": {field: now_iso, "subscription_status": "refunded"}},
        )
        return
    purpose = (txn.get("metadata") or {}).get("purpose") or "pro_upgrade"
    await revoke_grant(uid, purpose)


# --- Recurring subscription grant/renew (Paddle Billing) ----------------------
async def process_subscription_transaction(txn_data: dict):
    """Grant/renew access from a completed subscription transaction. The entitlement
    window is set to the current billing period end, so renewals auto-extend and a
    lapse/cancellation ends access naturally. Idempotent per Paddle transaction id."""
    paddle_txn_id = txn_data.get("id")
    if not paddle_txn_id:
        return
    cd = txn_data.get("custom_data") or {}
    uid = cd.get("user_id")
    # SECURITY: the granted tier is derived SERVER-SIDE from the price actually
    # paid (items[].price.id -> PADDLE_PRICE_TO_TIER). We deliberately IGNORE any
    # client-supplied custom_data.tier, since the browser controls it and could
    # otherwise pay the cheaper Pro price while claiming the Supporter tier.
    tier = None
    interval = None
    for item in (txn_data.get("items") or []):
        price = item.get("price") or {}
        pid = price.get("id")
        mapped = PADDLE_PRICE_TO_TIER.get(pid)
        if mapped:
            tier = mapped
            interval = (price.get("billing_cycle") or {}).get("interval")
            break
    if not uid or tier not in ("pro", "supporter"):
        return
    period = txn_data.get("billing_period") or {}
    until = period.get("ends_at") or (datetime.now(timezone.utc) + timedelta(days=31)).isoformat()
    sub_id = txn_data.get("subscription_id")

    # Idempotency: record this transaction once (welcome email only on first insert).
    res = await db.payment_transactions.update_one(
        {"paddle_transaction_id": paddle_txn_id},
        {
            "$setOnInsert": {
                "paddle_transaction_id": paddle_txn_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            "$set": {
                "user_id": uid, "tier": tier, "subscription_id": sub_id,
                "payment_status": "paid", "status": "complete", "provider": "paddle",
                "metadata": {"purpose": "supporter" if tier == "supporter" else "pro_upgrade"},
            },
        },
        upsert=True,
    )
    field = "supporter_until" if tier == "supporter" else "pro_until"
    updates = {
        field: until,
        "paddle_subscription_id": sub_id,
        "subscription_status": "active",
        "subscription_tier": tier,
    }
    if interval in ("month", "year"):
        updates["subscription_interval"] = interval
    # Store the Paddle customer id so the frontend can pass pwCustomer (Retain).
    cust_id = txn_data.get("customer_id")
    if cust_id:
        updates["paddle_customer_id"] = cust_id
    if tier == "supporter":
        updates["supporter_renew"] = True
    await db.users.update_one({"user_id": uid}, {"$set": updates})

    if res.upserted_id is not None:
        await notify_pro(
            uid,
            "supporter_welcome" if tier == "supporter" else "welcome",
            dedupe_key=f"sub_welcome:{paddle_txn_id}",
        )


async def process_subscription_canceled(sub_data: dict):
    """Mark the subscription canceled. Access continues until the period end already
    stored on the user (window is not shortened here)."""
    sub_id = sub_data.get("id")
    if not sub_id:
        return
    await db.users.update_one(
        {"paddle_subscription_id": sub_id},
        {"$set": {"subscription_status": "canceled", "supporter_renew": False}},
    )
