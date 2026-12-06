import logging
from datetime import datetime, timezone

from pydantic import BaseModel
from fastapi import APIRouter, Depends, Query

from core.db import db
from core.deps import current_user
from core.config import VAPID_PUBLIC_KEY
from services.push import send_push_to_user
from services.emergent_push import register_device

logger = logging.getLogger(__name__)

router = APIRouter()


class SubKeys(BaseModel):
    p256dh: str
    auth: str


class PushSub(BaseModel):
    endpoint: str
    keys: SubKeys


@router.get("/push/vapid-public-key")
async def vapid_public_key():
    return {"publicKey": VAPID_PUBLIC_KEY}


@router.post("/push/subscribe")
async def subscribe(sub: PushSub, user: dict = Depends(current_user)):
    uid = user["user_id"]
    now = datetime.now(timezone.utc).isoformat()
    # A browser endpoint belongs to whoever subscribed last on that device.
    await db.push_subscriptions.delete_many({"endpoint": sub.endpoint, "user_id": {"$ne": uid}})
    await db.push_subscriptions.update_one(
        {"user_id": uid, "endpoint": sub.endpoint},
        {
            "$set": {
                "user_id": uid,
                "endpoint": sub.endpoint,
                "keys": {"p256dh": sub.keys.p256dh, "auth": sub.keys.auth},
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )
    return {"ok": True}


@router.post("/push/unsubscribe")
async def unsubscribe(endpoint: str = Query(...), user: dict = Depends(current_user)):
    await db.push_subscriptions.delete_one(
        {"user_id": user["user_id"], "endpoint": endpoint}
    )
    return {"ok": True}


@router.get("/push/status")
async def status(user: dict = Depends(current_user)):
    count = await db.push_subscriptions.count_documents({"user_id": user["user_id"]})
    return {"subscribed": count > 0, "enabled": bool(VAPID_PUBLIC_KEY)}


@router.post("/push/test")
async def test_push(user: dict = Depends(current_user)):
    await send_push_to_user(
        user["user_id"], "PixelGarage",
        "Push notifications are working — see you on the road!",
        link="/scan", tag="push-test",
    )
    return {"ok": True}


class MobilePushRegistration(BaseModel):
    platform: str          # "ios" | "android"
    device_token: str      # native APNs/FCM token from getDevicePushTokenAsync()
    user_id: str | None = None


@router.post("/register-push", status_code=201)
async def register_push(
    body: MobilePushRegistration, user: dict = Depends(current_user)
):
    """Register a native device token for the signed-in user. The push key is a
    placeholder in preview, so delivery only works on a published build; we never
    hard-fail here so the mobile app flow is unaffected."""
    try:
        await register_device(user["user_id"], body.platform, body.device_token)
    except Exception as ex:  # noqa: BLE001
        logger.warning("push registration deferred: %s", ex)
    return {"status": "registered"}
