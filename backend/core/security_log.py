"""Lightweight security-event audit trail. Best-effort: never raises into the
request path. Events go to the 'security' logger AND a capped-by-TTL
`security_events` collection so an admin can review recent activity."""
import logging
from datetime import datetime, timezone

from core.db import db
from core.ratelimit import client_ip

logger = logging.getLogger("security")


async def log_security_event(event: str, request=None, **fields):
    ip = None
    ua = None
    if request is not None:
        try:
            ip = client_ip(request)
            ua = (request.headers.get("user-agent") or "")[:300]
        except Exception:
            pass
    doc = {
        "event": event,
        "ts": datetime.now(timezone.utc).isoformat(),
        "ip": ip,
        "ua": ua,
        **{k: v for k, v in fields.items() if v is not None},
    }
    logger.info("security_event %s", {k: v for k, v in doc.items() if k != "ua"})
    try:
        await db.security_events.insert_one({**doc, "created_at": datetime.now(timezone.utc)})
    except Exception as e:
        logger.debug("security_events insert failed: %s", e)
