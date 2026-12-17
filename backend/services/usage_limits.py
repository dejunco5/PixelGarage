"""Usage-limit readings captured passively from provider responses we already get (no extra calls).

OpenAI moderation: x-ratelimit-{limit,remaining,reset}-{requests,tokens}. Resend: x-resend-monthly-quota /
x-resend-daily-quota ("used" counts; limits come from RESEND_MONTHLY_LIMIT / RESEND_DAILY_LIMIT).
Readings are per environment (preview vs production share credentials) and kept 30 days.
"""
from core.leases import run_leased
import asyncio
import logging
import os
import re
from datetime import datetime, timedelta, timezone

from core.config import IS_LOCAL_DEV

logger = logging.getLogger("usage_limits")

ENV = "preview" if IS_LOCAL_DEV else "production"
RETENTION = timedelta(days=30)
LONG_WINDOW_S = 3600
WARN_PCT, CRIT_PCT = 80, 95
STORAGE_WARN_PCT, STORAGE_CRIT_PCT = 80, 90
FIX_HINTS = {
    "openai": "Add credit or raise the limit in OpenAI → Settings → Billing / Limits.",
    "resend": "Upgrade the plan or wait for the reset in Resend → Settings → Billing.",
    "database": "Free space or raise the database plan (DB_QUOTA_MB).",
    "object_storage": "Free space or raise the storage plan (OBJSTORE_QUOTA_MB).",
}
_DUR = re.compile(r"(\d+(?:\.\d+)?)(ms|h|m|s)")
_UNIT = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}
_tasks = set()
_indexed = False


def parse_duration(value) -> float | None:
    """'720h3m50s' / '8h17m' / '6m0s' / '1.5s' / '20ms' -> seconds (None if unparseable)."""
    s = str(value or "").strip().lower()
    if not s:
        return None
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        return float(s)
    parts = _DUR.findall(s)
    if not parts or "".join(n + u for n, u in parts) != s:
        return None
    return sum(float(n) * _UNIT[u] for n, u in parts)


def _int(v):
    try:  # tolerate "50,000" / "50_000" / " 50000 " in env values
        return int(float(str(v).strip().replace(",", "").replace("_", "").replace(" ", "")))
    except (TypeError, ValueError):
        return None


def _lower(headers) -> dict:
    return {str(k).lower(): v for k, v in dict(headers or {}).items()}


def openai_windows(headers) -> list[dict]:
    h = _lower(headers)
    out = []
    for kind in ("requests", "tokens"):
        limit, remaining = _int(h.get(f"x-ratelimit-limit-{kind}")), _int(h.get(f"x-ratelimit-remaining-{kind}"))
        if limit is None or remaining is None:
            continue
        out.append({"window": kind, "limit": limit, "used": max(0, limit - remaining),
                    "reset_seconds": parse_duration(h.get(f"x-ratelimit-reset-{kind}"))})
    return out


def _next_month(now):
    return (now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) + timedelta(days=32)).replace(day=1)


def resend_windows(headers, now=None) -> list[dict]:
    h, now = _lower(headers), now or datetime.now(timezone.utc)
    out = []
    monthly, daily = _int(h.get("x-resend-monthly-quota")), _int(h.get("x-resend-daily-quota"))
    if monthly is not None:
        out.append({"window": "monthly", "used": monthly, "limit": _int(os.environ.get("RESEND_MONTHLY_LIMIT")),
                    "reset_seconds": (_next_month(now) - now).total_seconds()})
    if daily is not None:
        tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        out.append({"window": "daily", "used": daily, "limit": _int(os.environ.get("RESEND_DAILY_LIMIT")),
                    "reset_seconds": (tomorrow - now).total_seconds()})
    return out


async def _ensure_indexes(db):
    global _indexed
    if _indexed:
        return
    for col in ("usage_readings", "usage_events"):
        await db[col].create_index("expire_at", expireAfterSeconds=0)
    await db.usage_readings.create_index([("env", 1), ("provider", 1), ("window", 1)], unique=True)
    _indexed = True


async def save_windows(provider: str, windows: list[dict], now=None):
    from core.db import db
    await _ensure_indexes(db)
    now = now or datetime.now(timezone.utc)
    for w in windows:
        reset_at = now + timedelta(seconds=w["reset_seconds"]) if w.get("reset_seconds") is not None else None
        await db.usage_readings.update_one(
            {"env": ENV, "provider": provider, "window": w["window"]},
            {"$set": {"limit": w.get("limit"), "used": w["used"], "reset_seconds": w.get("reset_seconds"),
                      "reset_at": reset_at, "updated_at": now, "expire_at": now + RETENTION, **(w.get("extra") or {})}},
            upsert=True)


async def save_429(provider: str, kind: str, now=None):
    from core.db import db
    await _ensure_indexes(db)
    now = now or datetime.now(timezone.utc)
    await db.usage_events.insert_one({"env": ENV, "provider": provider, "type": kind or "rate_limited",
                                      "at": now, "expire_at": now + RETENTION})


def _spawn(coro):
    async def _safe():
        try:
            await coro
        except Exception as e:  # never let bookkeeping break a moderation call or an email send
            logger.warning("usage reading not saved: %s", e)
    try:
        t = asyncio.get_running_loop().create_task(_safe())
        _tasks.add(t)
        t.add_done_callback(_tasks.discard)
    except RuntimeError:
        coro.close()


def note_openai(resp):
    """Call with the httpx response of any OpenAI moderation request (no extra calls)."""
    wins = openai_windows(resp.headers)
    if wins:
        _spawn(save_windows("openai", wins))
    if resp.status_code == 429:
        try:
            kind = (resp.json().get("error") or {}).get("code") or "rate_limit_exceeded"
        except Exception:
            kind = "rate_limit_exceeded"
        _spawn(save_429("openai", kind))


def note_resend(headers=None, status=None, kind=None):
    """Call with Resend response headers (http_headers) or an error's code/headers."""
    wins = resend_windows(headers) if headers else []
    if wins:
        _spawn(save_windows("resend", wins))
    if _int(status) == 429:
        _spawn(save_429("resend", kind or "rate_limit_exceeded"))


# --- OpenAI organization usage (admin key, read-only; does not use moderation quota) ---------------
OPENAI_USAGE_URL = "https://api.openai.com/v1/organization/usage/moderations"
USAGE_REFRESH = timedelta(hours=1)
SPIKE_FACTOR, SPIKE_MIN_TOKENS = 5, 2000
_usage_lock = asyncio.Lock()
_usage_task = None


def _day_start(now):
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def summarize_openai_usage(buckets: list[dict], now) -> dict:
    """Month-to-date tokens/requests + today vs the previous 7 days' average (UTC day buckets)."""
    month_start, today = _day_start(now).replace(day=1), _day_start(now)
    per_day = {}
    for b in buckets:
        day = datetime.fromtimestamp(int(b["start_time"]), timezone.utc)
        res = b.get("results") or []
        per_day[day] = (sum(int(r.get("input_tokens") or 0) for r in res),
                        sum(int(r.get("num_model_requests") or 0) for r in res))
    month = [v for d, v in per_day.items() if d >= month_start]
    prev7 = [per_day.get(today - timedelta(days=i), (0, 0))[0] for i in range(1, 8)]
    return {"used": sum(t for t, _ in month), "requests": sum(n for _, n in month),
            "today_tokens": per_day.get(today, (0, 0))[0], "avg7": round(sum(prev7) / 7, 1)}


def is_spike(today_tokens, avg7) -> bool:
    return (today_tokens or 0) >= SPIKE_MIN_TOKENS and (today_tokens or 0) > SPIKE_FACTOR * (avg7 or 0)


async def fetch_openai_usage(now=None, client=None) -> dict:
    """{'status': ok|missing|invalid|error, ...summary}. Uses OPENAI_ADMIN_KEY only for this read."""
    import httpx
    key = os.environ.get("OPENAI_ADMIN_KEY")
    if not key:
        return {"status": "missing"}
    now = now or datetime.now(timezone.utc)
    start = min(_day_start(now).replace(day=1), _day_start(now) - timedelta(days=7))
    params = {"start_time": int(start.timestamp()), "bucket_width": "1d", "limit": 31}
    buckets = []
    own = client is None
    client = client or httpx.AsyncClient(timeout=15)
    try:
        for _ in range(10):
            r = await client.get(OPENAI_USAGE_URL, params=params, headers={"Authorization": f"Bearer {key}"})
            if r.status_code in (401, 403):
                return {"status": "invalid"}
            r.raise_for_status()
            body = r.json()
            buckets += body.get("data") or []
            if not body.get("has_more") or not body.get("next_page"):
                break
            params = {**params, "page": body["next_page"]}
    except Exception as e:
        logger.warning("openai usage read failed: %s", type(e).__name__)
        return {"status": "error"}
    finally:
        if own:
            await client.aclose()
    return {"status": "ok", **summarize_openai_usage(buckets, now)}


async def refresh_openai_usage(force=False, now=None, client=None) -> str:
    """Read usage at most once per USAGE_REFRESH (shared across replicas via the stored check time)."""
    from core.db import db
    async with _usage_lock:
        now = now or datetime.now(timezone.utc)
        prev = await db.usage_readings.find_one({"env": ENV, "provider": "openai_admin", "window": "status"})
        checked = (prev or {}).get("updated_at")
        if checked is not None and checked.tzinfo is None:
            checked = checked.replace(tzinfo=timezone.utc)
        if not force and checked and now - checked < USAGE_REFRESH and os.environ.get("OPENAI_ADMIN_KEY"):
            return prev.get("status")
        res = await fetch_openai_usage(now, client)
        await _ensure_indexes(db)
        await db.usage_readings.update_one(
            {"env": ENV, "provider": "openai_admin", "window": "status"},
            {"$set": {"status": res["status"], "used": 0, "updated_at": now, "expire_at": now + RETENTION}},
            upsert=True)
        if res["status"] == "ok":
            budget = _int(os.environ.get("OPENAI_MODERATION_MONTHLY_BUDGET")) or 100000
            await save_windows("openai", [{
                "window": "month", "limit": budget, "used": res["used"],
                "reset_seconds": (_next_month(now) - now).total_seconds(),
                "extra": {"requests": res["requests"], "today_tokens": res["today_tokens"], "avg7": res["avg7"]}}], now)
        return res["status"]


async def _usage_loop():
    while True:
        try:
            await run_leased("openai_usage", USAGE_REFRESH.total_seconds(), refresh_openai_usage)
        except Exception as e:
            logger.warning("openai usage loop error: %s", type(e).__name__)
        await asyncio.sleep(USAGE_REFRESH.total_seconds())


def start_openai_usage_poller():
    """Production only; preview reads on demand from Admin → System (cached 1 h)."""
    global _usage_task
    if IS_LOCAL_DEV or (_usage_task and not _usage_task.done()):
        return
    _usage_task = asyncio.get_running_loop().create_task(_usage_loop())


def _level(pct, warn, crit):
    if pct is None:
        return "ok"
    return "critical" if pct >= crit else "warning" if pct >= warn else "ok"


async def usage_status(storage: dict | None = None, now=None) -> dict:
    """Rows for the admin card + active warnings (auto-clear: computed fresh from the latest readings)."""
    from core.db import db
    now = now or datetime.now(timezone.utc)
    names = {"openai": "OpenAI moderation", "resend": "Resend email"}
    rows, warnings = [], []
    readings = await db.usage_readings.find({"env": ENV}, {"_id": 0}).to_list(50)
    recent_429 = await db.usage_events.find(
        {"env": ENV, "at": {"$gte": now - timedelta(hours=1)}}, {"_id": 0}).sort("at", -1).to_list(20)
    admin = next((r for r in readings if r["provider"] == "openai_admin"), None)
    admin_status = admin["status"] if admin else ("missing" if not os.environ.get("OPENAI_ADMIN_KEY") else "pending")
    for provider in ("openai", "resend"):
        mine = sorted((r for r in readings if r["provider"] == provider
                       and not (r["window"] == "month" and admin_status != "ok")), key=lambda r: r["window"])
        hit = next((e for e in recent_429 if e["provider"] == provider), None)
        extra = {"admin_key": admin_status} if provider == "openai" else {}
        if not mine and not hit:
            rows.append({"provider": provider, "name": names[provider], "windows": [], "no_data": True, **extra})
            continue
        wins = []
        for r in mine:
            reset_at = r.get("reset_at")
            if reset_at is not None and reset_at.tzinfo is None:
                reset_at = reset_at.replace(tzinfo=timezone.utc)
            reset_passed = reset_at is not None and reset_at <= now
            if provider == "openai" and r["window"] == "month":  # budget env applies without a new usage read
                r["limit"] = _int(os.environ.get("OPENAI_MODERATION_MONTHLY_BUDGET")) or 100000
            elif provider == "resend" and r["window"] in ("monthly", "daily"):  # same for the Resend plan limits
                r["limit"] = _int(os.environ.get(f"RESEND_{r['window'].upper()}_LIMIT")) or r.get("limit")
            pct = None if not r.get("limit") else (0.0 if reset_passed else round(r["used"] / r["limit"] * 100, 1))
            long_window = (r.get("reset_seconds") or 0) >= LONG_WINDOW_S
            level = _level(pct, WARN_PCT, CRIT_PCT) if long_window else "ok"
            wins.append({"window": r["window"], "used": r["used"], "limit": r.get("limit"), "percent": pct,
                         "reset_at": reset_at.isoformat() if reset_at else None, "long_window": long_window,
                         "level": level, "updated_at": r["updated_at"].replace(tzinfo=timezone.utc).isoformat()
                         if r["updated_at"].tzinfo is None else r["updated_at"].isoformat()})
            if r["window"] == "month" and provider == "openai":
                wins[-1].update({"requests": r.get("requests"), "today_tokens": r.get("today_tokens"),
                                 "avg7": r.get("avg7"), "spike": is_spike(r.get("today_tokens"), r.get("avg7"))})
        worst = max(wins, key=lambda w: (["ok", "warning", "critical"].index(w["level"]), w["percent"] or 0),
                    default=None)
        level = "critical" if hit else (worst["level"] if worst else "ok")
        spike = next((w for w in wins if w.get("spike")), None)
        spike_only = bool(spike) and level == "ok"
        if spike_only:
            level = "warning"
        row = {"provider": provider, "name": names[provider], "windows": wins, "level": level,
               "last_429": {"type": hit["type"], "at": hit["at"].replace(tzinfo=timezone.utc).isoformat()}
               if hit else None, **extra}
        rows.append(row)
        if level != "ok":
            w = worst if worst and worst["level"] != "ok" else (spike if spike_only else None)
            reason = (f"{hit['type']} (429) in the last hour" if hit else
                      f"{spike['today_tokens']:,} tokens today vs ~{spike['avg7']:,.0f}/day over the last 7 days"
                      if spike_only else None)
            warnings.append({"provider": provider, "name": names[provider], "level": level,
                             "kind": "spike" if spike_only else "limit",
                             "percent": w["percent"] if w else None, "window": w["window"] if w else None,
                             "reset_at": w["reset_at"] if w else None,
                             "reason": reason,
                             "hint": FIX_HINTS[provider] if level == "critical" else None})
    storage = storage or {}
    for provider, name, pct in (("database", "Database storage", storage.get("percent")),
                                ("object_storage", "Object storage", (storage.get("object_storage") or {}).get("percent"))):
        level = _level(pct, STORAGE_WARN_PCT, STORAGE_CRIT_PCT)
        rows.append({"provider": provider, "name": name, "percent": pct, "level": level, "no_data": pct is None,
                     "windows": []})
        if level != "ok":
            warnings.append({"provider": provider, "name": name, "level": level, "percent": pct, "window": None,
                             "reset_at": None, "reason": None, "hint": FIX_HINTS[provider] if level == "critical" else None})
    return {"env": ENV, "rows": rows, "warnings": warnings, "generated_at": now.isoformat()}
