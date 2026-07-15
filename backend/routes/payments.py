import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, Depends

from emergentintegrations.payments.stripe.checkout import (
    StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest,
)

from core.db import db
from core.deps import current_user
from core.config import STRIPE_API_KEY, PRO_PACKAGES
from models.schemas import CheckoutRequest
from services.users import user_is_pro
from services.payments import process_paid_session

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/payments/checkout")
async def create_checkout(req: CheckoutRequest, http_request: Request, user: dict = Depends(current_user)):
    if req.package_id not in PRO_PACKAGES:
        raise HTTPException(status_code=400, detail="Invalid package")
    amount = float(PRO_PACKAGES[req.package_id])

    host_url = str(http_request.base_url)
    webhook_url = f"{host_url}api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)

    origin = req.origin_url.rstrip("/")
    success_url = f"{origin}/pro?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/pro"
    metadata = {"user_id": user["user_id"], "package_id": req.package_id, "purpose": "pro_upgrade"}

    checkout_req = CheckoutSessionRequest(
        amount=amount, currency="usd", success_url=success_url, cancel_url=cancel_url, metadata=metadata
    )
    session: CheckoutSessionResponse = await stripe_checkout.create_checkout_session(checkout_req)

    await db.payment_transactions.insert_one({
        "session_id": session.session_id,
        "user_id": user["user_id"],
        "email": user.get("email"),
        "package_id": req.package_id,
        "amount": amount,
        "currency": "usd",
        "metadata": metadata,
        "status": "initiated",
        "payment_status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"url": session.url, "session_id": session.session_id}


@router.get("/payments/status/{session_id}")
async def checkout_status(session_id: str, user: dict = Depends(current_user)):
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
    status: CheckoutStatusResponse = await stripe_checkout.get_checkout_status(session_id)
    if status.payment_status == "paid":
        await process_paid_session(session_id)
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return {
        "status": status.status,
        "payment_status": status.payment_status,
        "is_pro": user_is_pro(fresh) if fresh else False,
        "pro_until": fresh.get("pro_until") if fresh else None,
    }


@router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
    try:
        result = await stripe_checkout.handle_webhook(body, request.headers.get("Stripe-Signature"))
    except Exception as e:
        logger.error(f"Stripe webhook error: {e}")
        raise HTTPException(status_code=400, detail="Invalid webhook")
    if getattr(result, "payment_status", None) == "paid" and getattr(result, "session_id", None):
        await process_paid_session(result.session_id)
    return {"received": True}
