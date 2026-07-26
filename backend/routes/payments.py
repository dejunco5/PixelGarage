import logging
import json
import hmac
import hashlib
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, HTTPException, Request, Depends

from core.db import db
from core.deps import current_user
from core.ratelimit import client_ip
from core.paddle_ips import is_allowed_ip
from core.config import (
    PADDLE_API_BASE, PADDLE_API_KEY, PADDLE_WEBHOOK_SECRET,
    PADDLE_PRO_PRODUCT_ID, PADDLE_SUPPORTER_PRODUCT_ID,
    PRO_PACKAGES, SUPPORTER_MIN_AMOUNT, PADDLE_ENFORCE_IP_ALLOWLIST,
)
from models.schemas import CheckoutRequest, MembershipRenewal
from services.users import user_is_pro, user_is_supporter
from services.payments import process_paid_session, process_refunded_transaction, process_subscription_transaction, process_subscription_canceled

router = APIRouter()
logger = logging.getLogger(__name__)


async def _create_paddle_transaction(product_id: str, amount_cents: int, description: str, custom_data: dict) -> dict:
    """Create a Paddle transaction with an inline (non-catalog) price so the
    amount is fixed server-side. Returns the Paddle transaction object."""
    payload = {
        "items": [{
            "quantity": 1,
            "price": {
                "product_id": product_id,
                "description": description,
                "unit_price": {"amount": str(amount_cents), "currency_code": "USD"},
            },
        }],
        "custom_data": custom_data,
        "collection_mode": "automatic",
    }
    headers = {
        "Authorization": f"Bearer {PADDLE_API_KEY}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(f"{PADDLE_API_BASE}/transactions", headers=headers, json=payload)
    if resp.status_code >= 300:
        logger.error("Paddle transaction create failed: %s %s", resp.status_code, resp.text[:500])
        raise HTTPException(status_code=502, detail="Could not start checkout. Please try again.")
    return resp.json()["data"]


@router.post("/payments/checkout")
async def create_checkout(req: CheckoutRequest, user: dict = Depends(current_user)):
    # Two tiers: fixed-price Pro pass, and a custom-amount Supporter pass.
    if req.package_id == "supporter_monthly":
        amount = round(float(req.amount or 0), 2)
        if amount < SUPPORTER_MIN_AMOUNT:
            raise HTTPException(
                status_code=400,
                detail=f"Supporter amount must be at least ${SUPPORTER_MIN_AMOUNT:.2f}",
            )
        purpose = "supporter"
        product_id = PADDLE_SUPPORTER_PRODUCT_ID
        description = "PixelGarage Supporter — 30 days"
    elif req.package_id in PRO_PACKAGES:
        amount = float(PRO_PACKAGES[req.package_id])
        purpose = "pro_upgrade"
        product_id = PADDLE_PRO_PRODUCT_ID
        description = "PixelGarage Pro — 30 days"
    else:
        raise HTTPException(status_code=400, detail="Invalid package")

    amount_cents = int(round(amount * 100))
    session_id = f"pg_{uuid.uuid4().hex}"
    custom_data = {"user_id": user["user_id"], "session_id": session_id, "purpose": purpose}

    txn = await _create_paddle_transaction(product_id, amount_cents, description, custom_data)

    await db.payment_transactions.insert_one({
        "session_id": session_id,
        "paddle_transaction_id": txn["id"],
        "user_id": user["user_id"],
        "email": user.get("email"),
        "package_id": req.package_id,
        "amount": amount,
        "currency": "usd",
        "metadata": {"user_id": user["user_id"], "package_id": req.package_id, "purpose": purpose},
        "status": "initiated",
        "payment_status": "pending",
        "provider": "paddle",
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"transaction_id": txn["id"], "session_id": session_id}


@router.get("/payments/status/{session_id}")
async def checkout_status(session_id: str, user: dict = Depends(current_user)):
    # Only let a user poll a checkout session they actually started (bound to
    # their user_id at create_checkout time). Entitlement is granted only by the
    # verified webhook; this endpoint just reports the current state.
    txn = await db.payment_transactions.find_one(
        {"session_id": session_id, "user_id": user["user_id"]},
        {"_id": 0, "status": 1, "payment_status": 1},
    )
    if not txn:
        raise HTTPException(status_code=404, detail="Checkout session not found.")
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return {
        "status": txn.get("status", "initiated"),
        "payment_status": txn.get("payment_status", "pending"),
        "is_pro": user_is_pro(fresh) if fresh else False,
        "is_supporter": user_is_supporter(fresh) if fresh else False,
        "pro_until": fresh.get("pro_until") if fresh else None,
        "supporter_until": fresh.get("supporter_until") if fresh else None,
    }


@router.post("/membership/renewal")
async def set_membership_renewal(req: MembershipRenewal, user: dict = Depends(current_user)):
    """Toggle the Supporter renewal preference. Passes are prepaid and never
    auto-charge; turning renewal off simply stops renewal reminders and lets the
    current Supporter period lapse naturally (perks stay active until expiry)."""
    await db.users.update_one(
        {"user_id": user["user_id"]}, {"$set": {"supporter_renew": bool(req.renew)}}
    )
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return {
        "supporter_renew": bool(fresh.get("supporter_renew", True)),
        "is_supporter": user_is_supporter(fresh),
        "supporter_until": fresh.get("supporter_until"),
    }


@router.post("/payments/portal")
async def customer_portal(user: dict = Depends(current_user)):
    """Create a Paddle customer-portal session so the user can manage, update
    payment, or cancel their subscription. Requires a stored Paddle customer id
    (captured from the first subscription webhook)."""
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0})
    cust_id = (fresh or {}).get("paddle_customer_id")
    if not cust_id:
        raise HTTPException(status_code=404, detail="No active subscription to manage yet.")
    headers = {"Authorization": f"Bearer {PADDLE_API_KEY}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            f"{PADDLE_API_BASE}/customers/{cust_id}/portal-sessions",
            headers=headers, json={},
        )
    if resp.status_code not in (200, 201):
        logger.error("Paddle portal session failed: %s %s", resp.status_code, resp.text[:300])
        raise HTTPException(status_code=502, detail="Couldn't open the billing portal. Please try again.")
    urls = (resp.json().get("data") or {}).get("urls") or {}
    overview = (urls.get("general") or {}).get("overview")
    if not overview:
        raise HTTPException(status_code=502, detail="Billing portal is unavailable right now.")
    return {"url": overview}


def _verify_paddle_signature(raw_body: bytes, sig_header: str, secret: str) -> bool:
    """Paddle-Signature header format: 'ts=...;h1=...'. HMAC-SHA256 is computed
    over 'timestamp:raw_body' with the destination secret."""
    if not secret or not sig_header:
        return False
    parts = {}
    for part in sig_header.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            parts[k.strip()] = v.strip()
    ts, h1 = parts.get("ts"), parts.get("h1")
    if not ts or not h1:
        return False
    signed = f"{ts}:{raw_body.decode('utf-8')}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, h1)


@router.post("/webhook/paddle")
async def paddle_webhook(request: Request):
    raw = await request.body()
    sig = request.headers.get("Paddle-Signature", "")
    if not _verify_paddle_signature(raw, sig, PADDLE_WEBHOOK_SECRET):
        raise HTTPException(status_code=401, detail="Invalid signature")

    # Defense-in-depth: only accept deliveries from Paddle's published IPs.
    # Fails open if the allowlist can't be fetched (signature already verified).
    if PADDLE_ENFORCE_IP_ALLOWLIST:
        ip = client_ip(request)
        allowed = is_allowed_ip(ip)
        if allowed is False:
            logger.warning("Rejected Paddle webhook from non-allowlisted IP %s", ip)
            raise HTTPException(status_code=403, detail="Source IP not allowed")

    try:
        event = json.loads(raw)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid payload")

    etype = event.get("event_type")
    data = event.get("data") or {}

    # Subscription payment completed (initial + auto-renewals) → grant/extend the tier.
    # Legacy one-time transactions carry a custom_data.session_id and use the old path.
    if etype == "transaction.completed":
        session_id = (data.get("custom_data") or {}).get("session_id")
        if session_id:
            await process_paid_session(session_id)
        else:
            await process_subscription_transaction(data)

    # Subscription cancelled → stop renewals (access lasts until the paid period ends).
    elif etype == "subscription.canceled":
        await process_subscription_canceled(data)

    # Refund / chargeback (adjustment) → auto-revoke access.
    elif etype in ("adjustment.created", "adjustment.updated"):
        if data.get("action") in ("refund", "chargeback"):
            paddle_txn_id = data.get("transaction_id")
            if paddle_txn_id:
                await process_refunded_transaction(paddle_txn_id, reason=data.get("action"))

    return {"received": True}


@router.get("/geo/country")
async def geo_country(request: Request):
    """Best-effort ISO country from the edge/proxy headers. Returns null when unknown
    so the client omits it and lets Paddle.PricePreview() auto-detect from IP."""
    for h in ("CF-IPCountry", "X-Vercel-IP-Country", "X-Geo-Country", "X-Country"):
        v = request.headers.get(h)
        if v and len(v) == 2 and v.isalpha() and v.upper() not in ("XX", "T1"):
            return {"country": v.upper()}
    return {"country": None}
