"""Emergent managed push relay (SuprSend) for the native mobile app.

The backend is the ONLY caller of the Emergent push service; device tokens are
registered here and resolved server-side by user_id at send time. Native push
works only on real iOS/Android builds after the app is published —
EMERGENT_PUSH_KEY is a placeholder in preview and is swapped to a real key by
the deploy pipeline.
"""
import asyncio
import logging
import os

import httpx

logger = logging.getLogger(__name__)

PUSH_BASE_URL = "https://integrations.emergentagent.com"
PUSH_KEY = os.environ.get("EMERGENT_PUSH_KEY", "placeholder")

_client = httpx.AsyncClient(
    base_url=PUSH_BASE_URL,
    headers={"X-Push-Key": PUSH_KEY},
    timeout=10.0,
)


async def register_device(user_id: str, platform: str, device_token: str) -> None:
    """Register (upsert) a device's native push token with the relay."""
    resp = await _client.post(
        "/api/v1/push/users/register",
        json={"user_id": user_id, "platform": platform, "device_token": device_token},
    )
    resp.raise_for_status()


async def send_emergent_push(recipients, data, idempotency_key=None, _attempt=0):
    """Trigger a native push to the given user IDs via the relay. Exact paths and
    body shape are required by the Emergent push service — do not change them."""
    if not recipients:
        return
    if len(recipients) > 100:
        raise ValueError("max 100 recipients per /trigger call; chunk before sending")
    if "title" not in data or "message" not in data:
        raise ValueError("data must include title and message")
    payload = {"recipients": recipients, "data": data}
    if idempotency_key:
        payload["$idempotency_key"] = idempotency_key
    resp = await _client.post("/api/v1/push/trigger", json=payload)
    if resp.status_code == 401:
        logger.warning("EMERGENT_PUSH_KEY missing or invalid")
        return
    ct = resp.headers.get("content-type", "")
    code = resp.json().get("code", "") if ct.startswith("application/json") else ""
    if code == "idempotency_key_in_progress" and idempotency_key and _attempt < 3:
        await asyncio.sleep(3)
        return await send_emergent_push(
            recipients, data, idempotency_key=idempotency_key, _attempt=_attempt + 1
        )
    if code in ("insufficient_credits", "integration_disabled", "daily_limit_reached"):
        # Billing state on the app owner's account; not transient — log and stop.
        logger.warning(
            "Push paused: %s (%s): %s", code, resp.status_code,
            resp.json().get("message", ""),
        )
        return
    resp.raise_for_status()


async def _guarded_native(user_id, title, body, link):
    try:
        data = {"title": title, "message": body or ""}
        if link:
            data["action_url"] = link
        await send_emergent_push([user_id], data)
    except Exception as ex:  # noqa: BLE001
        logger.warning("native push error: %s", ex)


def fire_native_push(user_id, title, body, link=None):
    """Fire-and-forget native push relay — never blocks the notify path."""
    if not user_id:
        return
    try:
        asyncio.create_task(_guarded_native(user_id, title, body, link))
    except RuntimeError:
        pass
