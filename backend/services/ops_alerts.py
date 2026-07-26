"""Operational alerting: email the admin inbox about critical infra/payment
events (webhook failures, Paddle IP allowlist outages, refunds/chargebacks).

Throttled per alert key (shared across workers when Redis is on) so a recurring
failure can't flood the inbox. Best-effort — never raises into the caller.
"""
import logging

from core.cache import rate_gate

logger = logging.getLogger("ops")


async def alert(subject: str, detail: dict, throttle_key: str = None, throttle_sec: int = 900, severity: str = "warning"):
    try:
        key = f"opsalert:{throttle_key or subject}"
        if not await rate_gate(key, throttle_sec):
            return
        logger.warning("OPS ALERT [%s]: %s | %s", severity, subject, detail)
        # Persist for the admin System panel (best-effort; TTL-purged).
        try:
            from core.db import db
            from datetime import datetime, timezone
            await db.ops_events.insert_one({
                "subject": subject, "detail": detail, "severity": severity,
                "created_at": datetime.now(timezone.utc),
            })
        except Exception:
            pass
        from core.config import ADMIN_INBOX
        from services.email import fire_email, _shell, _rows
        body = (
            "<p style='font-size:14px;color:#555;'>An operational event was flagged on "
            "PixelGarage:</p>" + _rows(list(detail.items()))
        )
        fire_email(ADMIN_INBOX, f"[PixelGarage OPS] {subject}", _shell(subject, body))
    except Exception as e:
        logger.error("ops alert failed: %s", e)
