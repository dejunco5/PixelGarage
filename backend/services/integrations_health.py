"""Live health of every external integration PixelGarage depends on.

`check_all()` runs light, bounded probes concurrently (cost-free live pings where
possible, config-only where a live call would cost money). Shared by the admin
panel endpoint AND a background heartbeat that auto-raises a critical/warning ops
alert the moment any provider goes down/degraded — so an outage pages you instead
of only surfacing when a user hits it.
"""
import asyncio
import time as _time
import logging
from datetime import datetime, timezone, timedelta

import httpx

from core.db import db
from core import config as cfg

logger = logging.getLogger("integrations")

HEARTBEAT_INTERVAL_SEC = 300  # probe every 5 minutes


async def _check_mongo():
    await db.command("ping")
    return {"status": "ok", "detail": "ping succeeded"}


async def _check_redis():
    import os
    if not os.environ.get("REDIS_URL"):
        return {"status": "not_configured", "detail": "REDIS_URL not set — using per-process in-memory fallback"}
    from core.cache import _get_redis
    r = _get_redis()
    if r is None:
        return {"status": "down", "detail": "client not initialised"}
    await r.ping()
    return {"status": "ok", "detail": "PONG"}


async def _check_storage():
    from services.storage import init_storage, EMERGENT_KEY
    if not EMERGENT_KEY:
        return {"status": "not_configured", "detail": "EMERGENT_LLM_KEY not set"}
    from core.executors import run_io
    await run_io(init_storage)
    return {"status": "ok", "detail": "object store session initialised"}


async def _check_openai():
    if not cfg.OPENAI_API_KEY:
        return {"status": "not_configured", "detail": "OPENAI_API_KEY not set — image/text moderation DISABLED"}
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(
            "https://api.openai.com/v1/moderations",
            headers={"Authorization": f"Bearer {cfg.OPENAI_API_KEY}"},
            json={"model": "omni-moderation-latest", "input": "ok"},
        )
        r.raise_for_status()
    return {"status": "ok", "detail": "omni-moderation reachable (safety checks live)"}


async def _check_ai_provider():
    if cfg.AI_PROVIDER == "google":
        if not cfg.GEMINI_API_KEY:
            return {"status": "not_configured", "detail": "GEMINI_API_KEY not set"}
        return {"status": "configured", "detail": "Gemini key set (not live-tested — vision calls are billable)"}
    if not cfg.EMERGENT_LLM_KEY:
        return {"status": "not_configured", "detail": "EMERGENT_LLM_KEY not set"}
    return {"status": "configured", "detail": "Emergent LLM key set (not live-tested — calls are billable)"}


async def _check_paddle():
    required = {
        "PADDLE_API_KEY": cfg.PADDLE_API_KEY,
        "PADDLE_WEBHOOK_SECRET": cfg.PADDLE_WEBHOOK_SECRET,
        "PADDLE_PRO_MONTH_PRICE_ID": cfg.PADDLE_PRICE_TIERS["pro"]["month"],
        "PADDLE_PRO_YEAR_PRICE_ID": cfg.PADDLE_PRICE_TIERS["pro"]["year"],
    }
    missing = [k for k, v in required.items() if not v]
    if missing:
        return {"status": "not_configured", "detail": f"missing: {', '.join(missing)}"}
    async with httpx.AsyncClient(timeout=6) as c:
        r = await c.get(
            f"{cfg.PADDLE_API_BASE}/event-types",
            headers={"Authorization": f"Bearer {cfg.PADDLE_API_KEY}"},
        )
        r.raise_for_status()
    return {"status": "ok", "detail": f"{cfg.PADDLE_ENV} API reachable + keys set"}


async def _check_resend():
    if not cfg.RESEND_API_KEY:
        return {"status": "not_configured", "detail": "RESEND_API_KEY not set — emails won't send"}
    # Send-only Resend keys 401 on management endpoints, so derive health from the
    # delivery outbox. Only RECENT failures (6h) count as degraded/down so stale
    # historical failures don't keep the provider perpetually "degraded".
    recent = datetime.now(timezone.utc) - timedelta(hours=6)
    sent_total = await db.email_outbox.count_documents({"status": "sent"})
    failed_recent = await db.email_outbox.count_documents({"status": "failed", "created_at": {"$gte": recent}})
    sent_recent = await db.email_outbox.count_documents({"status": "sent", "created_at": {"$gte": recent}})
    queued = await db.email_outbox.count_documents({"status": {"$in": ["queued", "sending"]}})
    detail = f"from {cfg.RESEND_FROM} · {sent_recent} sent/6h · {failed_recent} failed/6h · {queued} pending"
    if failed_recent > 0 and sent_recent == 0:
        return {"status": "down", "detail": detail}
    if failed_recent > 0:
        return {"status": "degraded", "detail": detail}
    return {"status": "ok" if sent_total > 0 else "configured", "detail": detail}


async def _check_vapid():
    if cfg.VAPID_PUBLIC_KEY and cfg.VAPID_PRIVATE_KEY:
        return {"status": "configured", "detail": "web push keys set"}
    return {"status": "not_configured", "detail": "VAPID keys not set — push disabled"}


_CHECKS = [
    ("MongoDB", "Core", _check_mongo),
    ("Redis", "Core", _check_redis),
    ("Object storage", "Core", _check_storage),
    ("OpenAI moderation", "AI & safety", _check_openai),
    ("AI provider", "AI & safety", _check_ai_provider),
    ("Paddle billing", "Payments", _check_paddle),
    ("Resend email", "Comms", _check_resend),
    ("Web push (VAPID)", "Comms", _check_vapid),
]

_STATUS_ORDER = {"down": 0, "degraded": 1, "not_configured": 2, "configured": 3, "ok": 4}


async def _run_one(name, category, fn):
    t0 = _time.perf_counter()
    try:
        # 13s cap accommodates the slowest probe's own 10s HTTP timeout without
        # cutting it short (a premature cap would masquerade as a real outage).
        res = await asyncio.wait_for(fn(), timeout=13)
    except Exception as e:
        res = {"status": "down", "detail": str(e)[:180] or type(e).__name__}
    res.setdefault("latency_ms", round((_time.perf_counter() - t0) * 1000, 1))
    return {"name": name, "category": category, **res}


_CHECK_MAP = {name: (cat, fn) for name, cat, fn in _CHECKS}


async def check_all() -> list:
    results = await asyncio.gather(*[_run_one(n, c, f) for n, c, f in _CHECKS])
    results = list(results)
    results.sort(key=lambda x: _STATUS_ORDER.get(x["status"], 9))
    return results


# --- background heartbeat ----------------------------------------------------
_last_status: dict = {}
_hydrated = False
_STATE_ID = "integration_last_status"


async def _hydrate_last_status():
    """Load the last-seen integration statuses persisted by a previous process so
    a restart doesn't lose the memory of a prior outage — this way the recovery
    ("back up") note still fires when a provider that was down before the restart
    comes back. Best-effort: a read failure just leaves us with empty memory."""
    global _hydrated
    if _hydrated:
        return
    try:
        doc = await db.integration_health_state.find_one({"_id": _STATE_ID})
        if doc and isinstance(doc.get("statuses"), dict):
            for k, v in doc["statuses"].items():
                _last_status.setdefault(k, v)
    except Exception as e:
        logger.error("hydrate last_status failed: %s", e)
    _hydrated = True


async def _persist_last_status():
    """Best-effort upsert of the current status map. A write failure never breaks
    the heartbeat (alert throttling already dedupes across replicas)."""
    try:
        await db.integration_health_state.update_one(
            {"_id": _STATE_ID},
            {"$set": {"statuses": dict(_last_status),
                      "updated_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )
    except Exception as e:
        logger.error("persist last_status failed: %s", e)
_task = None


async def _confirm_status(item, attempts: int = 2, delay: float = 2.0):
    """Re-probe a down/degraded integration a few times before trusting the
    failure. A single transient error (e.g. a ConnectTimeout during a deploy or
    restart) shouldn't page anyone — only a failure that persists across retries
    is real. The admin panel's on-demand check_all() stays retry-free (fast)."""
    name = item["name"]
    entry = _CHECK_MAP.get(name)
    if not entry:
        return item
    cat, fn = entry
    for _ in range(attempts):
        await asyncio.sleep(delay)
        retry = await _run_one(name, cat, fn)
        if retry["status"] not in ("down", "degraded"):
            return retry  # recovered on retry — the first hit was transient
        item = retry  # keep the freshest failure detail for the alert
    return item


async def _evaluate_and_alert(results: list):
    """Compare each probe result against the last seen status and raise a
    throttled ops alert on down/degraded (and a recovery note when it clears).
    Down/degraded results are re-verified (retried) first so a single transient
    blip never fires a critical page."""
    from services.ops_alerts import alert
    await _hydrate_last_status()
    for it in results:
        if it["status"] in ("down", "degraded"):
            it.update(await _confirm_status(it))
        name, status = it["name"], it["status"]
        prev = _last_status.get(name)
        if status in ("down", "degraded"):
            await alert(
                f"Integration {status.upper()}: {name}",
                {"integration": name, "status": status, "detail": it.get("detail", "")},
                throttle_key=f"integration_{name}",
                throttle_sec=900,
                severity="critical" if status == "down" else "warning",
            )
        elif status == "not_configured" and prev in ("ok", "configured"):
            # A previously-working integration just lost its config (dropped/
            # rotated key, env var typo on redeploy) rather than a fresh deploy
            # that was simply never configured. For a security control like
            # OpenAI moderation, "not_configured" means moderation silently goes
            # from fail-CLOSED to disabled — that regression must page like a
            # degraded state, not sit as a passive admin-panel line no one is
            # watching.
            await alert(
                f"Integration lost configuration: {name}",
                {"integration": name, "status": status, "detail": it.get("detail", "")},
                throttle_key=f"integration_{name}",
                throttle_sec=900,
                severity="warning",
            )
        elif status in ("ok", "configured") and prev in ("down", "degraded", "not_configured"):
            # Recovery note (short throttle so it isn't suppressed by the failure key).
            await alert(
                f"Integration recovered: {name}",
                {"integration": name, "status": status, "detail": it.get("detail", "")},
                throttle_key=f"integration_{name}_recover",
                throttle_sec=60,
                severity="info",
            )
        _last_status[name] = status
    # Persist the refreshed map so a restart remembers prior down/degraded state
    # and still emits the recovery note when a provider comes back.
    await _persist_last_status()


_storage_last_level = None  # None | "ok" | "warning" | "critical"


async def check_storage_pressure():
    """Alert on DB/volume storage pressure: warning >=80%, critical >=90%, with a
    recovery note when it drops back under 80%. Uses the same figures as the admin
    Database card (filesystem, or DB_QUOTA_MB plan quota)."""
    global _storage_last_level
    import os
    from core.db import db as _db
    try:
        stats = await _db.command("dbStats")
    except Exception:
        return
    used = stats.get("totalSize") or ((stats.get("storageSize") or 0) + (stats.get("indexSize") or 0))
    fs_total, fs_used = stats.get("fsTotalSize"), stats.get("fsUsedSize")
    quota_mb = os.environ.get("DB_QUOTA_MB")
    if fs_total:
        total, used = fs_total, (fs_used or used)
    elif quota_mb:
        total = int(float(quota_mb) * 1024 * 1024)
    else:
        return  # no capacity reference — nothing to alert against
    if not total:
        return
    pct = round(used / total * 100, 1)
    level = "critical" if pct >= 90 else "warning" if pct >= 80 else "ok"

    from services.ops_alerts import alert

    def _gb(n):
        return f"{n / (1024**3):.1f} GB"

    if level in ("warning", "critical"):
        await alert(
            f"Database storage {level.upper()}: {pct}% used ({_gb(used)} / {_gb(total)})",
            {"percent": pct, "used_bytes": used, "total_bytes": total},
            throttle_key="db_storage_pressure",
            throttle_sec=3600,
            severity=level,
        )
    elif level == "ok" and _storage_last_level in ("warning", "critical"):
        await alert(
            f"Database storage recovered: {pct}% used",
            {"percent": pct},
            throttle_key="db_storage_pressure_recover",
            throttle_sec=60,
            severity="info",
        )
    _storage_last_level = level


async def _heartbeat_loop():
    # Small initial delay so first-boot transients settle before the first probe.
    await asyncio.sleep(30)
    while True:
        try:
            results = await check_all()
            await _evaluate_and_alert(results)
            await check_storage_pressure()
        except Exception as e:
            logger.error("integrations heartbeat error: %s", e)
        await asyncio.sleep(HEARTBEAT_INTERVAL_SEC)


def start_integrations_heartbeat():
    global _task
    if _task is None or _task.done():
        _task = asyncio.create_task(_heartbeat_loop())
        logger.info("integrations heartbeat started")


def stop_integrations_heartbeat():
    global _task
    if _task is not None and not _task.done():
        _task.cancel()
        _task = None

