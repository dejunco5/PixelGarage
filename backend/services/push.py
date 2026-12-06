"""Web Push delivery layer. Mirrors the server-side notification store to the
browser Push API so users get notified even when the tab is closed."""
import asyncio
import json
import logging

from pywebpush import webpush, WebPushException

from core.db import db
from core.config import VAPID_PRIVATE_KEY, VAPID_SUBJECT
from services.emergent_push import fire_native_push

logger = logging.getLogger(__name__)


def _send_one(sub, payload_json):
    webpush(
        subscription_info={"endpoint": sub["endpoint"], "keys": sub["keys"]},
        data=payload_json,
        vapid_private_key=VAPID_PRIVATE_KEY,
        vapid_claims={"sub": VAPID_SUBJECT},
        ttl=86400,
    )


async def send_push_to_user(user_id, title, body, link=None, tag=None):
    """Send a web push to every device the user has subscribed. Cleans up
    expired/invalid subscriptions (404/410)."""
    if not (user_id and VAPID_PRIVATE_KEY):
        return
    subs = await db.push_subscriptions.find({"user_id": user_id}).to_list(20)
    if not subs:
        return
    payload_json = json.dumps({
        "title": title,
        "body": body or "",
        "url": link or "/",
        "tag": tag or "",
        "icon": "/icon-192.png",
        "badge": "/icon-192.png",
    })
    loop = asyncio.get_event_loop()
    for sub in subs:
        try:
            await loop.run_in_executor(None, _send_one, sub, payload_json)
        except WebPushException as ex:
            code = getattr(getattr(ex, "response", None), "status_code", None)
            if code in (404, 410):
                await db.push_subscriptions.delete_one({"_id": sub["_id"]})
            else:
                logger.warning("web push failed (%s): %s", code, ex)
        except Exception as ex:  # noqa: BLE001
            logger.warning("web push error: %s", ex)


async def _guarded(user_id, title, body, link, tag):
    try:
        await send_push_to_user(user_id, title, body, link, tag)
    except Exception as ex:  # noqa: BLE001
        logger.warning("push task error: %s", ex)


def fire_push(user_id, title, body, link=None, tag=None):
    """Fire-and-forget web push — safe to call from async notify paths without
    delaying the caller's response."""
    try:
        asyncio.create_task(_guarded(user_id, title, body, link, tag))
    except RuntimeError:
        pass
    # Also relay to native iOS/Android devices via the Emergent push service.
    fire_native_push(user_id, title, body, link)
