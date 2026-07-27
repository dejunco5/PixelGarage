from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, EmailStr
import re

from core.db import db
from core.config import BOOTSTRAP_ADMIN_EMAIL
from core.deps import require_admin
from core.ratelimit import client_ip
from core.ip_blocklist import block_ip, unblock_ip, list_blocked_ips, normalize_ip, get_security_settings, update_security_settings
from services.users import user_is_admin, user_is_pro, user_is_founder, user_is_supporter
from models.schemas import ReportClear
from holidays import holiday_calendar, coverage_status, active_holiday

router = APIRouter()


@router.get("/admin/system-health")
async def system_health(_: dict = Depends(require_admin)):
    """Operational snapshot for the admin System panel: Redis, DB pool/ping,
    email-outbox backlog, render cache size, and recent operational events."""
    import os
    import time as _time
    from core.cache import _get_redis
    from core.db import client

    redis_info = {"configured": bool(os.environ.get("REDIS_URL")), "ok": False, "latency_ms": None}
    r = _get_redis()
    if r is not None:
        try:
            t0 = _time.perf_counter()
            await r.ping()
            redis_info["ok"] = True
            redis_info["latency_ms"] = round((_time.perf_counter() - t0) * 1000, 1)
        except Exception:
            pass

    db_info = {"max_pool_size": None, "ping_ms": None, "connections": None}
    try:
        db_info["max_pool_size"] = client.options.pool_options.max_pool_size
    except Exception:
        pass
    try:
        t0 = _time.perf_counter()
        await db.command("ping")
        db_info["ping_ms"] = round((_time.perf_counter() - t0) * 1000, 1)
    except Exception:
        pass
    try:
        ss = await db.command("serverStatus")
        conns = ss.get("connections") or {}
        db_info["connections"] = {"current": conns.get("current"), "available": conns.get("available")}
    except Exception:
        pass  # managed DB may not permit serverStatus — fine

    outbox = {}
    for st in ("queued", "sending", "sent", "failed"):
        outbox[st] = await db.email_outbox.count_documents({"status": st})
    oldest = await db.email_outbox.find_one({"status": "queued"}, sort=[("next_attempt_ts", 1)])
    outbox["oldest_queued_at"] = (
        oldest["created_at"].isoformat() if oldest and hasattr(oldest.get("created_at"), "isoformat") else None
    )

    render_count = await db.render_cache.count_documents({})

    ops = []
    async for e in db.ops_events.find({}).sort("created_at", -1).limit(20):
        ops.append({
            "subject": e.get("subject"),
            "detail": e.get("detail"),
            "severity": e.get("severity", "info"),
            "created_at": e["created_at"].isoformat() if hasattr(e.get("created_at"), "isoformat") else None,
        })

    return {"redis": redis_info, "db": db_info, "email_outbox": outbox,
            "render_cache_count": render_count, "ops_events": ops}


@router.get("/admin/integrations-health")
async def integrations_health(_: dict = Depends(require_admin)):
    """Live health of every external integration PixelGarage depends on. Runs
    light, bounded probes concurrently (cost-free live pings where possible,
    config-only where a live call would cost money) so an admin can see which
    providers are up / degraded / misconfigured at a glance."""
    import asyncio as _asyncio
    import time as _time
    import httpx
    from datetime import datetime, timezone
    from core import config as cfg

    now = datetime.now(timezone.utc)

    async def check_mongo():
        await db.command("ping")
        return {"status": "ok", "detail": "ping succeeded"}

    async def check_redis():
        import os
        if not os.environ.get("REDIS_URL"):
            return {"status": "not_configured", "detail": "REDIS_URL not set — using per-process in-memory fallback"}
        from core.cache import _get_redis
        r = _get_redis()
        if r is None:
            return {"status": "down", "detail": "client not initialised"}
        await r.ping()
        return {"status": "ok", "detail": "PONG"}

    async def check_storage():
        from services.storage import init_storage, EMERGENT_KEY
        if not EMERGENT_KEY:
            return {"status": "not_configured", "detail": "EMERGENT_LLM_KEY not set"}
        from core.executors import run_io
        await run_io(init_storage)
        return {"status": "ok", "detail": "object store session initialised"}

    async def check_openai():
        if not cfg.OPENAI_API_KEY:
            return {"status": "not_configured", "detail": "OPENAI_API_KEY not set — image/text moderation DISABLED"}
        async with httpx.AsyncClient(timeout=6) as c:
            r = await c.post(
                "https://api.openai.com/v1/moderations",
                headers={"Authorization": f"Bearer {cfg.OPENAI_API_KEY}"},
                json={"model": "omni-moderation-latest", "input": "ok"},
            )
            r.raise_for_status()
        return {"status": "ok", "detail": "omni-moderation reachable (safety checks live)"}

    async def check_ai_provider():
        if cfg.AI_PROVIDER == "google":
            if not cfg.GEMINI_API_KEY:
                return {"status": "not_configured", "detail": "GEMINI_API_KEY not set"}
            return {"status": "configured", "detail": "Gemini key set (not live-tested — vision calls are billable)"}
        if not cfg.EMERGENT_LLM_KEY:
            return {"status": "not_configured", "detail": "EMERGENT_LLM_KEY not set"}
        return {"status": "configured", "detail": "Emergent LLM key set (not live-tested — calls are billable)"}

    async def check_paddle():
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

    async def check_resend():
        if not cfg.RESEND_API_KEY:
            return {"status": "not_configured", "detail": "RESEND_API_KEY not set — emails won't send"}
        # Send-only Resend keys 401 on management endpoints, so derive health from
        # the actual delivery outbox instead of a live management call.
        sent = await db.email_outbox.count_documents({"status": "sent"})
        failed = await db.email_outbox.count_documents({"status": "failed"})
        queued = await db.email_outbox.count_documents({"status": {"$in": ["queued", "sending"]}})
        detail = f"key set · from {cfg.RESEND_FROM} · {sent} sent · {failed} failed · {queued} pending"
        if failed > 0 and sent == 0:
            return {"status": "down", "detail": detail}
        if failed > 0:
            return {"status": "degraded", "detail": detail}
        return {"status": "ok" if sent > 0 else "configured", "detail": detail}

    async def check_vapid():
        if cfg.VAPID_PUBLIC_KEY and cfg.VAPID_PRIVATE_KEY:
            return {"status": "configured", "detail": "web push keys set"}
        return {"status": "not_configured", "detail": "VAPID keys not set — push disabled"}

    async def run_check(name, category, coro):
        t0 = _time.perf_counter()
        try:
            res = await _asyncio.wait_for(coro, timeout=8)
        except Exception as e:
            res = {"status": "down", "detail": str(e)[:180] or type(e).__name__}
        res.setdefault("latency_ms", round((_time.perf_counter() - t0) * 1000, 1))
        return {"name": name, "category": category, **res}

    results = await _asyncio.gather(
        run_check("MongoDB", "Core", check_mongo()),
        run_check("Redis", "Core", check_redis()),
        run_check("Object storage", "Core", check_storage()),
        run_check("OpenAI moderation", "AI & safety", check_openai()),
        run_check("AI provider", "AI & safety", check_ai_provider()),
        run_check("Paddle billing", "Payments", check_paddle()),
        run_check("Resend email", "Comms", check_resend()),
        run_check("Web push (VAPID)", "Comms", check_vapid()),
    )
    order = {"down": 0, "degraded": 1, "not_configured": 2, "configured": 3, "ok": 4}
    results.sort(key=lambda x: order.get(x["status"], 9))
    return {"integrations": results, "checked_at": now.isoformat()}


# --- Launch readiness checklist (admin System panel) -------------------------
# Canonical, server-owned go-live steps. Done-state is persisted per item in
# `launch_checklist`; the item list itself lives here so it can't be tampered
# with from the client.
LAUNCH_CHECKLIST = [
    {"id": "paddle_domain", "group": "Payments", "label": "Paddle website/domain approved for pixelgarage.net"},
    {"id": "paddle_kyc", "group": "Payments", "label": "Paddle business / KYC verification complete"},
    {"id": "paddle_payment_link", "group": "Payments", "label": "Live default payment link configured in Paddle dashboard"},
    {"id": "paddle_webhook", "group": "Payments", "label": "Webhook endpoint points at /api/webhook/paddle with matching signing secret"},
    {"id": "paddle_live_test", "group": "Payments", "label": "Real end-to-end paid subscription + cancel/refund tested in production"},
    {"id": "env_secret_key", "group": "Config & env", "label": "SECRET_KEY set (strong, stable)"},
    {"id": "env_cors", "group": "Config & env", "label": "CORS_ORIGINS set to the real domain(s), no localhost"},
    {"id": "env_app_url", "group": "Config & env", "label": "APP_URL set to https://pixelgarage.net"},
    {"id": "env_redis", "group": "Config & env", "label": "REDIS_URL set (shared cache, AI limiter, rate limiting)"},
    {"id": "env_vapid", "group": "Config & env", "label": "VAPID keys set and kept stable (changing invalidates push subs)"},
    {"id": "env_bootstrap_admin", "group": "Config & env", "label": "BOOTSTRAP_ADMIN_EMAIL set so you retain admin access"},
    {"id": "env_frontend_paddle", "group": "Config & env", "label": "Frontend REACT_APP_PADDLE_* + AdSense vars set at build time"},
    {"id": "sec_proxy_hops", "group": "Security & infra", "label": "TRUSTED_PROXY_HOPS validated post-deploy (Security panel shows real client IP)"},
    {"id": "sec_media_cdn", "group": "Security & infra", "label": "/api/media confirmed edge-cached in production (immutable headers honored)"},
    {"id": "sec_resend_domain", "group": "Security & infra", "label": "Resend sending domain verified (SPF/DKIM) — emails land in inbox"},
    {"id": "ops_webhook_monitor", "group": "Ops & legal", "label": "Monitoring in place for webhook fail-open, payment failures, refunds"},
    {"id": "legal_terms", "group": "Ops & legal", "label": "Legal review of recurring-billing Terms / Privacy / Refund policy"},
    {"id": "smoke_test", "group": "Ops & legal", "label": "Post-deploy smoke test passed (register → verify → scan → subscribe)"},
]

_LAUNCH_IDS = {it["id"] for it in LAUNCH_CHECKLIST}


class LaunchToggle(BaseModel):
    item_id: str
    done: bool


@router.get("/admin/launch-checklist")
async def get_launch_checklist(_: dict = Depends(require_admin)):
    state = {}
    async for r in db.launch_checklist.find({}):
        state[r.get("item_id")] = r
    items = []
    for it in LAUNCH_CHECKLIST:
        s = state.get(it["id"]) or {}
        items.append({
            **it,
            "done": bool(s.get("done", False)),
            "updated_at": s["updated_at"].isoformat() if hasattr(s.get("updated_at"), "isoformat") else None,
            "updated_by": s.get("updated_by"),
        })
    done_count = sum(1 for i in items if i["done"])
    return {"items": items, "total": len(items), "done": done_count}


@router.post("/admin/launch-checklist/toggle")
async def toggle_launch_checklist(body: LaunchToggle, admin: dict = Depends(require_admin)):
    if body.item_id not in _LAUNCH_IDS:
        raise HTTPException(status_code=400, detail="Unknown checklist item.")
    from datetime import datetime, timezone
    await db.launch_checklist.update_one(
        {"item_id": body.item_id},
        {"$set": {"done": body.done, "updated_at": datetime.now(timezone.utc),
                  "updated_by": admin.get("email")}},
        upsert=True,
    )
    return {"ok": True}


def _outbox_row(d: dict) -> dict:
    def _iso(v):
        return v.isoformat() if hasattr(v, "isoformat") else None
    return {
        "id": str(d.get("_id")),
        "to": d.get("to"),
        "subject": d.get("subject"),
        "status": d.get("status"),
        "attempts": d.get("attempts", 0),
        "created_at": _iso(d.get("created_at")),
        "next_attempt_ts": _iso(d.get("next_attempt_ts")),
        "sent_at": _iso(d.get("sent_at")),
        "last_error_at": _iso(d.get("last_error_at")),
    }


@router.get("/admin/email-outbox")
async def email_outbox_list(status: str = "", limit: int = 50, _: dict = Depends(require_admin)):
    q = {}
    if status in ("queued", "sending", "sent", "failed"):
        q["status"] = status
    items = []
    async for d in db.email_outbox.find(q).sort("created_at", -1).limit(min(max(limit, 1), 200)):
        items.append(_outbox_row(d))
    counts = {}
    for st in ("queued", "sending", "sent", "failed"):
        counts[st] = await db.email_outbox.count_documents({"status": st})
    return {"items": items, "counts": counts}


class OutboxRetryRequest(BaseModel):
    id: str | None = None
    all_failed: bool = False


@router.post("/admin/email-outbox/retry")
async def email_outbox_retry(req: OutboxRetryRequest, _: dict = Depends(require_admin)):
    from datetime import datetime, timezone
    from bson import ObjectId
    now = datetime.now(timezone.utc)
    reset = {"$set": {"status": "queued", "attempts": 0, "next_attempt_ts": now},
             "$unset": {"purge_at": "", "failed_at": ""}}
    if req.all_failed:
        res = await db.email_outbox.update_many({"status": "failed"}, reset)
        return {"requeued": res.modified_count}
    if req.id:
        try:
            oid = ObjectId(req.id)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid id")
        res = await db.email_outbox.update_one({"_id": oid}, reset)
        return {"requeued": res.modified_count}
    raise HTTPException(status_code=400, detail="Provide id or all_failed")


@router.get("/admin/holiday-calendar")
async def admin_holiday_calendar(year: int | None = None, _: dict = Depends(require_admin)):
    """The full holiday calendar for a year (defaults to the current year).
    Variable-holiday dates resolve from per-year tables, so this refreshes
    automatically each year; `coverage` flags when the tables need extending."""
    rows = holiday_calendar(year)
    active = active_holiday()
    return {
        "year": year,
        "holidays": rows,
        "active_id": active["id"] if active else None,
        "coverage": coverage_status(),
    }



class AdminEmailRequest(BaseModel):
    email: EmailStr


def _user_row(u: dict) -> dict:
    return {
        "user_id": u.get("user_id"),
        "email": u.get("email"),
        "name": u.get("name"),
        "picture": u.get("picture"),
        "auth_provider": u.get("auth_provider"),
        "is_admin": user_is_admin(u),
        "is_founder": user_is_founder(u),
        "is_pro": user_is_pro(u),
        "pro_until": u.get("pro_until"),
        "supporter_until": u.get("supporter_until"),
        "is_supporter": user_is_supporter(u),
        "is_guest": bool(u.get("is_guest")),
        "is_locked": bool(u.get("is_locked")),
        "is_bootstrap": (u.get("email") or "").lower().strip() == BOOTSTRAP_ADMIN_EMAIL,
        "created_at": u.get("created_at"),
    }


@router.get("/admin/users")
async def list_users(search: str = "", segment: str = "all", limit: int = 50, _: dict = Depends(require_admin)):
    q = {"is_guest": {"$ne": True}}
    s = (search or "").strip()[:80]
    if s:
        # Escape the input so it's matched literally — prevents regex injection / ReDoS.
        esc = re.escape(s)
        q["$or"] = [
            {"email": {"$regex": esc, "$options": "i"}},
            {"name": {"$regex": esc, "$options": "i"}},
        ]
    seg = (segment or "all").strip().lower()
    # When a role segment is active, fetch the full set so post-computed
    # filtering (admin/pro/supporter are derived) returns complete results.
    fetch = 200 if seg in {"admins", "pro", "supporters"} else max(1, min(limit, 200))
    docs = await db.users.find(q, {"_id": 0, "password_hash": 0}).sort("created_at", -1).limit(fetch).to_list(fetch)
    rows = [_user_row(u) for u in docs]
    if seg == "admins":
        rows = [r for r in rows if r["is_admin"]]
    elif seg == "pro":
        rows = [r for r in rows if r["is_pro"]]
    elif seg == "supporters":
        rows = [r for r in rows if r["is_supporter"]]
    return {"users": rows}


@router.get("/admin/user-stats")
async def user_stats(_: dict = Depends(require_admin)):
    """Summary metrics for the Users tab. 'Active' = signed in within the window
    (a session created in the last N days; sessions live for SESSION_DAYS)."""
    from datetime import datetime, timezone, timedelta

    now = datetime.now(timezone.utc)
    d7 = (now - timedelta(days=7)).isoformat()
    d30 = (now - timedelta(days=30)).isoformat()
    real = {"is_guest": {"$ne": True}}

    total = await db.users.count_documents(real)
    new_7d = await db.users.count_documents({**real, "created_at": {"$gte": d7}})
    new_30d = await db.users.count_documents({**real, "created_at": {"$gte": d30}})
    admins = await db.users.count_documents({**real, "is_admin": True})
    pro = await db.users.count_documents({
        **real,
        "$or": [{"is_admin": True}, {"pro_until": {"$gt": now.isoformat()}}],
    })
    guests_online = await db.users.count_documents({"is_guest": True})
    supporters = await db.users.count_documents({**real, "supporter_until": {"$gt": now.isoformat()}})

    def _real_ids(ids):
        return {i for i in ids if i and not str(i).startswith("guest_")}

    # "Active" must count only users who still exist (ignore orphaned sessions
    # left behind by deleted accounts).
    existing = set(await db.users.distinct("user_id", real))
    sess_7d = _real_ids(await db.user_sessions.distinct("user_id", {"created_at": {"$gte": d7}}))
    sess_30d = _real_ids(await db.user_sessions.distinct("user_id", {"created_at": {"$gte": d30}}))
    active_7d = len(existing & sess_7d)
    active_30d = len(existing & sess_30d)

    # 14-day daily trend for sparklines: new signups/day, distinct active users/day,
    # and cumulative registered/day.
    span = 14
    days = [(now - timedelta(days=span - 1 - i)).strftime("%Y-%m-%d") for i in range(span)]
    day_idx = {d: i for i, d in enumerate(days)}
    start = days[0]

    signups = [0] * span
    reg_users = await db.users.find(real, {"_id": 0, "created_at": 1}).to_list(100000)
    created_before_window = 0
    for u in reg_users:
        ca = (u.get("created_at") or "")[:10]
        if ca in day_idx:
            signups[day_idx[ca]] += 1
        elif ca and ca < start:
            created_before_window += 1

    # cumulative registered total at the end of each day in the window
    registered = []
    running = created_before_window
    for i in range(span):
        running += signups[i]
        registered.append(running)

    # distinct real active users per day (by session creation date)
    per_day = {d: set() for d in days}
    sess = await db.user_sessions.find(
        {"created_at": {"$gte": start}}, {"_id": 0, "user_id": 1, "created_at": 1}
    ).to_list(200000)
    for s in sess:
        uid = s.get("user_id")
        if not uid or uid not in existing:
            continue
        d = (s.get("created_at") or "")[:10]
        if d in per_day:
            per_day[d].add(uid)
    active = [len(per_day[d]) for d in days]

    return {
        "total_users": total,
        "active_7d": active_7d,
        "active_30d": active_30d,
        "new_7d": new_7d,
        "new_30d": new_30d,
        "admins": admins,
        "pro": pro,
        "supporters": supporters,
        "guests_online": guests_online,
        "trend": {
            "days": days,
            "signups": signups,
            "active": active,
            "registered": registered,
        },
    }


@router.get("/admin/scan-usage")
async def scan_usage(_: dict = Depends(require_admin)):
    """Scans-per-user for the current calendar month, so an admin can spot abuse
    or a user approaching the SCAN_MONTHLY_CEILING cost backstop at a glance."""
    from core.config import SCAN_MONTHLY_CEILING
    from services.users import month_start

    ms = month_start()
    pipeline = [
        {"$match": {"created_at": {"$gte": ms}}},
        {"$group": {"_id": "$user_id", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 2000},
    ]
    rows = await db.scan_events.aggregate(pipeline).to_list(2000)

    total_scans = sum(r["count"] for r in rows)
    scanners = len(rows)
    near = sum(1 for r in rows if r["count"] >= 0.8 * SCAN_MONTHLY_CEILING and r["count"] < SCAN_MONTHLY_CEILING)
    at_ceiling = sum(1 for r in rows if r["count"] >= SCAN_MONTHLY_CEILING)

    top_rows = rows[:15]
    ids = [r["_id"] for r in top_rows]
    users = await db.users.find(
        {"user_id": {"$in": ids}}, {"_id": 0, "user_id": 1, "email": 1, "name": 1}
    ).to_list(len(ids)) if ids else []
    umap = {u["user_id"]: u for u in users}
    top = [
        {
            "user_id": r["_id"],
            "email": (umap.get(r["_id"]) or {}).get("email") or "(deleted user)",
            "name": (umap.get(r["_id"]) or {}).get("name") or "",
            "count": r["count"],
        }
        for r in top_rows
    ]
    return {
        "ceiling": SCAN_MONTHLY_CEILING,
        "total_scans": total_scans,
        "scanners": scanners,
        "near_ceiling": near,
        "at_ceiling": at_ceiling,
        "top": top,
    }


@router.post("/admin/users/grant")
async def grant_admin(req: AdminEmailRequest, _: dict = Depends(require_admin)):
    email = str(req.email).lower().strip()
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")
    if user.get("is_guest"):
        raise HTTPException(status_code=400, detail="Cannot grant admin to a demo/guest account.")
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"is_admin": True}})
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return _user_row(fresh)


@router.post("/admin/users/revoke")
async def revoke_admin(req: AdminEmailRequest, _: dict = Depends(require_admin)):
    email = str(req.email).lower().strip()
    if BOOTSTRAP_ADMIN_EMAIL and email == BOOTSTRAP_ADMIN_EMAIL:
        raise HTTPException(status_code=400, detail="The bootstrap admin cannot be revoked.")
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")
    # Revoke admin AND the auto-granted Pro. A genuine paid subscription (pro_until)
    # is preserved because is_pro falls back to pro_until once is_admin is false.
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"is_admin": False}})
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return _user_row(fresh)


class ItemUpdate(BaseModel):
    id: str
    read: bool | None = None
    archived: bool | None = None


@router.post("/admin/users/lock")
async def lock_user(req: AdminEmailRequest, _: dict = Depends(require_admin)):
    email = str(req.email).lower().strip()
    if BOOTSTRAP_ADMIN_EMAIL and email == BOOTSTRAP_ADMIN_EMAIL:
        raise HTTPException(status_code=400, detail="The founder account can't be locked.")
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")
    uid = user["user_id"]
    await db.users.update_one({"user_id": uid}, {"$set": {"is_locked": True}})
    # Kill active sessions immediately and hide their content from the community.
    await db.user_sessions.delete_many({"user_id": uid})
    await db.car_records.update_many({"user_id": uid}, {"$set": {"owner_locked": True}})
    await db.routes.update_many({"user_id": uid}, {"$set": {"owner_locked": True}})
    await db.events.update_many({"creator_id": uid}, {"$set": {"owner_locked": True}})
    fresh = await db.users.find_one({"user_id": uid}, {"_id": 0, "password_hash": 0})
    return _user_row(fresh)


@router.post("/admin/users/unlock")
async def unlock_user(req: AdminEmailRequest, _: dict = Depends(require_admin)):
    email = str(req.email).lower().strip()
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")
    uid = user["user_id"]
    await db.users.update_one({"user_id": uid}, {"$set": {"is_locked": False}})
    await db.car_records.update_many({"user_id": uid}, {"$unset": {"owner_locked": ""}})
    await db.routes.update_many({"user_id": uid}, {"$unset": {"owner_locked": ""}})
    await db.events.update_many({"creator_id": uid}, {"$unset": {"owner_locked": ""}})
    fresh = await db.users.find_one({"user_id": uid}, {"_id": 0, "password_hash": 0})
    return _user_row(fresh)


@router.post("/admin/users/grant-pro")
async def grant_pro(req: AdminEmailRequest, _: dict = Depends(require_admin)):
    """Grant a 30-day Pro pass. Extends from the user's current expiry when they
    already have active Pro, so a paid subscription is never shortened."""
    from datetime import datetime, timezone, timedelta

    email = str(req.email).lower().strip()
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")
    if user.get("is_guest"):
        raise HTTPException(status_code=400, detail="Cannot grant Pro to a demo/guest account.")
    now = datetime.now(timezone.utc)
    base = now
    cur = user.get("pro_until")
    if cur:
        try:
            cur_dt = datetime.fromisoformat(cur)
            if cur_dt.tzinfo is None:
                cur_dt = cur_dt.replace(tzinfo=timezone.utc)
            if cur_dt > now:
                base = cur_dt
        except Exception:
            pass
    new_until = (base + timedelta(days=30)).isoformat()
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"pro_until": new_until}})
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return _user_row(fresh)


@router.post("/admin/users/delete")
async def delete_user(req: AdminEmailRequest, admin: dict = Depends(require_admin)):
    """Permanently delete a user and every trace of their content."""
    email = str(req.email).lower().strip()
    if BOOTSTRAP_ADMIN_EMAIL and email == BOOTSTRAP_ADMIN_EMAIL:
        raise HTTPException(status_code=400, detail="The founder account can't be deleted.")
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")
    uid = user["user_id"]
    if uid == admin.get("user_id"):
        raise HTTPException(status_code=400, detail="You can't delete your own account here.")

    # Ids of this user's content, so we can also purge things that point AT it.
    car_ids = await db.car_records.distinct("id", {"user_id": uid})
    route_ids = await db.routes.distinct("id", {"user_id": uid})
    event_ids = await db.events.distinct("id", {"creator_id": uid})
    content_ids = car_ids + route_ids + event_ids

    existing = set(await db.list_collection_names())

    # Everything keyed by the user themselves.
    for coll in _CLEANUP_USER_ID_COLLECTIONS:
        if coll in existing:
            await db[coll].delete_many({"user_id": uid})
    await db.events.delete_many({"creator_id": uid})
    if "follows" in existing:
        await db.follows.delete_many({"$or": [{"follower_id": uid}, {"following_id": uid}]})
    if "login_attempts" in existing and email:
        await db.login_attempts.delete_many({"identifier": {"$regex": f":{re.escape(email)}$"}})

    # Everything pointing at the user's now-deleted content.
    if content_ids:
        if "reactions" in existing:
            await db.reactions.delete_many({"target_id": {"$in": content_ids}})
        if "content_reports" in existing:
            await db.content_reports.delete_many({"target_id": {"$in": content_ids}})
    if event_ids:
        for coll in ("event_checkins", "event_interest", "event_reports"):
            if coll in existing:
                await db[coll].delete_many({"event_id": {"$in": event_ids}})
    # Reports this user filed on others' content.
    if "content_reports" in existing:
        await db.content_reports.delete_many({"reporter_id": uid})

    await db.users.delete_one({"user_id": uid})
    return {"deleted": True, "email": email, "vehicles": len(car_ids), "routes": len(route_ids), "events": len(event_ids)}


# --- Maintenance: purge guest accounts + orphaned data ---
# Safe: never removes the founder or any real (non-guest) user. Removes all guest
# accounts and their data, plus data whose owning user or target content no longer
# exists. Runnable from the admin UI (dry-run first) with no shell/DB access.
_CLEANUP_DEMO_EMAILS = {"demo@pixelgarage.app"}
_CLEANUP_USER_ID_COLLECTIONS = [
    "notifications", "car_records", "user_sessions", "reactions",
    "scan_jobs", "payment_transactions", "routes", "scan_events",
    "push_subscriptions", "event_checkins", "event_interest",
    "event_reports", "support_requests", "bug_reports",
]


@router.post("/admin/cleanup-demo-accounts")
async def cleanup_demo_accounts(dry_run: bool = False, _: dict = Depends(require_admin)):
    founder = (BOOTSTRAP_ADMIN_EMAIL or "").lower().strip()
    existing = set(await db.list_collection_names())
    result = {"dry_run": dry_run, "accounts": [], "account_count": 0, "deleted": {}}

    # 1) Guest (and legacy demo) accounts + their data.
    query = {"$or": [{"is_guest": True}, {"email": {"$in": list(_CLEANUP_DEMO_EMAILS)}}]}
    if founder:
        query = {"$and": [query, {"email": {"$ne": founder}}]}
    targets = await db.users.find(query, {"_id": 0, "user_id": 1, "email": 1}).to_list(None)
    target_ids = [t["user_id"] for t in targets]
    result["accounts"] = [t.get("email") for t in targets]
    result["account_count"] = len(target_ids)

    if target_ids:
        for coll in _CLEANUP_USER_ID_COLLECTIONS:
            if coll not in existing:
                continue
            q = {"user_id": {"$in": target_ids}}
            n = await db[coll].count_documents(q) if dry_run else (await db[coll].delete_many(q)).deleted_count
            if n:
                result["deleted"][coll] = n
        if "follows" in existing:
            fq = {"$or": [{"follower_id": {"$in": target_ids}}, {"following_id": {"$in": target_ids}}]}
            n = await db.follows.count_documents(fq) if dry_run else (await db.follows.delete_many(fq)).deleted_count
            if n:
                result["deleted"]["follows"] = n
        result["deleted"]["users"] = (
            len(target_ids) if dry_run
            else (await db.users.delete_many({"user_id": {"$in": target_ids}})).deleted_count
        )

    # 2) Orphaned data — owning user gone, or target content gone.
    # (In dry-run, guests aren't deleted yet so they still count as valid owners;
    #  their data is already reported in section 1.)
    valid_users = set(await db.users.distinct("user_id"))

    async def _purge(coll, field, valid_set, key):
        if coll not in existing:
            return
        vals = set(await db[coll].distinct(field))
        orphans = [v for v in vals if v is not None and v not in valid_set]
        if not orphans:
            return
        q = {field: {"$in": orphans}}
        n = await db[coll].count_documents(q) if dry_run else (await db[coll].delete_many(q)).deleted_count
        if n:
            result["deleted"][key] = result["deleted"].get(key, 0) + n

    for coll in _CLEANUP_USER_ID_COLLECTIONS:
        await _purge(coll, "user_id", valid_users, f"orphan_{coll}")
    await _purge("events", "creator_id", valid_users, "orphan_events")

    # Reactions / event child docs pointing at content that no longer exists.
    valid_targets = (
        set(await db.car_records.distinct("id"))
        | set(await db.routes.distinct("id"))
        | set(await db.events.distinct("id"))
    )
    await _purge("reactions", "target_id", valid_targets, "orphan_reactions_targets")
    valid_events = set(await db.events.distinct("id"))
    for coll in ("event_checkins", "event_interest", "event_reports"):
        await _purge(coll, "event_id", valid_events, f"orphan_{coll}")

    result["remaining_users"] = await db.users.count_documents({})
    return result


_COLLECTIONS = {
    "dmca": lambda: db.dmca_requests,
    "contact": lambda: db.support_requests,
    "bug": lambda: db.bug_reports,
}


@router.get("/admin/counts")
async def admin_counts(_: dict = Depends(require_admin)):
    unread = {"read": False, "archived": {"$ne": True}}
    dmca = await db.dmca_requests.count_documents(unread)
    contact = await db.support_requests.count_documents(unread)
    bug = await db.bug_reports.count_documents(unread)
    # Content reports: count distinct flagged items still open (grouped by content).
    open_targets = await db.content_reports.aggregate([
        {"$match": {"archived": {"$ne": True}}},
        {"$group": {"_id": {"t": "$target_type", "id": "$target_id"}}},
        {"$count": "n"},
    ]).to_list(1)
    reports = open_targets[0]["n"] if open_targets else 0
    return {
        "dmca": dmca, "contact": contact, "bug": bug, "reports": reports,
        "total": dmca + contact + bug + reports,
    }


@router.get("/admin/security-events")
async def list_security_events(event: str = "", limit: int = 100, _: dict = Depends(require_admin)):
    """Recent entries from the 90-day-TTL security audit trail (logins, lockouts, revokes, password changes)."""
    q = {}
    if event:
        q["event"] = event
    limit = max(1, min(limit, 500))
    events = await db.security_events.find(
        q, {"_id": 0, "created_at": 0}
    ).sort("ts", -1).limit(limit).to_list(limit)
    summary_rows = await db.security_events.aggregate([
        {"$group": {"_id": "$event", "n": {"$sum": 1}}},
        {"$sort": {"n": -1}},
    ]).to_list(50)
    # Group failed logins / lockouts by source IP so repeat offenders stand out.
    top_ip_rows = await db.security_events.aggregate([
        {"$match": {"event": {"$in": ["login_failed", "login_lockout"]}, "ip": {"$nin": [None, ""]}}},
        {"$group": {
            "_id": "$ip",
            "failed": {"$sum": {"$cond": [{"$eq": ["$event", "login_failed"]}, 1, 0]}},
            "lockouts": {"$sum": {"$cond": [{"$eq": ["$event", "login_lockout"]}, 1, 0]}},
            "emails": {"$addToSet": "$email"},
            "last": {"$max": "$ts"},
        }},
        {"$sort": {"failed": -1, "lockouts": -1, "last": -1}},
        {"$limit": 8},
    ]).to_list(8)
    top_ips = [{
        "ip": r["_id"],
        "failed": r["failed"],
        "lockouts": r["lockouts"],
        "targets": len([e for e in r.get("emails", []) if e]),
        "last": r["last"],
    } for r in top_ip_rows]
    return {
        "events": events,
        "summary": {r["_id"]: r["n"] for r in summary_rows if r["_id"]},
        "total": sum(r["n"] for r in summary_rows if r["_id"]),
        "top_ips": top_ips,
    }


class BlockIpRequest(BaseModel):
    ip: str
    hours: int = 24
    reason: str | None = None
    confirm_self_lockout: bool = False


@router.get("/admin/security/blocked-ips")
async def admin_list_blocked_ips(_: dict = Depends(require_admin)):
    return {"blocked": await list_blocked_ips()}


@router.post("/admin/security/block-ip")
async def admin_block_ip(req: BlockIpRequest, request: Request, admin: dict = Depends(require_admin)):
    ip = normalize_ip(req.ip)
    if not ip:
        raise HTTPException(status_code=400, detail="Invalid IP address.")
    hours = max(1, min(int(req.hours or 24), 168))
    admin_ip = normalize_ip(client_ip(request))
    # Safety: don't let an admin lock themselves out without a deliberate confirm.
    if not req.confirm_self_lockout and admin_ip and admin_ip == ip:
        raise HTTPException(status_code=400, detail={
            "code": "self_lockout",
            "message": "That's your current IP — blocking it will lock you out of login from this network.",
        })
    doc = await block_ip(ip, hours, admin.get("user_id"), admin.get("email"), req.reason)
    return {"ok": True, "ip": ip, "expires_at": doc["expires_at"].isoformat()}


@router.post("/admin/security/unblock-ip")
async def admin_unblock_ip(req: BlockIpRequest, _: dict = Depends(require_admin)):
    ip = normalize_ip(req.ip)
    if not ip:
        raise HTTPException(status_code=400, detail="Invalid IP address.")
    await unblock_ip(ip)
    return {"ok": True, "ip": ip}


class SecuritySettingsRequest(BaseModel):
    auto_block_enabled: bool | None = None
    auto_block_threshold: int | None = None
    auto_block_window_min: int | None = None
    auto_block_hours: int | None = None


@router.get("/admin/security/settings")
async def admin_get_security_settings(_: dict = Depends(require_admin)):
    return await get_security_settings()


@router.post("/admin/security/settings")
async def admin_update_security_settings(req: SecuritySettingsRequest, _: dict = Depends(require_admin)):
    return await update_security_settings(req.model_dump())


@router.get("/admin/bug")
async def list_bug(archived: bool = False, _: dict = Depends(require_admin)):
    q = {"archived": True} if archived else {"archived": {"$ne": True}}
    docs = await db.bug_reports.find(q, {"_id": 0}).sort("created_at", -1).limit(200).to_list(200)
    return {"reports": docs}


@router.post("/admin/bug/update")
async def update_bug(req: ItemUpdate, _: dict = Depends(require_admin)):
    return await _update_item("bug", req)


@router.post("/admin/bug/read-all")
async def read_all_bug(_: dict = Depends(require_admin)):
    r = await db.bug_reports.update_many({"read": False, "archived": {"$ne": True}}, {"$set": {"read": True}})
    return {"updated": r.modified_count}


@router.get("/admin/dmca")
async def list_dmca(archived: bool = False, _: dict = Depends(require_admin)):
    q = {"archived": True} if archived else {"archived": {"$ne": True}}
    docs = await db.dmca_requests.find(q, {"_id": 0}).sort("created_at", -1).limit(200).to_list(200)
    return {"requests": docs}


@router.get("/admin/contact")
async def list_contact(archived: bool = False, _: dict = Depends(require_admin)):
    q = {"archived": True} if archived else {"archived": {"$ne": True}}
    docs = await db.support_requests.find(q, {"_id": 0}).sort("created_at", -1).limit(200).to_list(200)
    return {"messages": docs}


async def _update_item(kind: str, req: ItemUpdate):
    coll = _COLLECTIONS.get(kind)
    if not coll:
        raise HTTPException(status_code=404, detail="Unknown item type.")
    changes = {}
    if req.read is not None:
        changes["read"] = req.read
    if req.archived is not None:
        changes["archived"] = req.archived
        # Archiving an item also marks it read so it leaves the unread count.
        if req.archived:
            changes["read"] = True
    if not changes:
        raise HTTPException(status_code=400, detail="Nothing to update.")
    r = await coll().update_one({"id": req.id}, {"$set": changes})
    if r.matched_count == 0:
        raise HTTPException(status_code=404, detail="Item not found.")
    doc = await coll().find_one({"id": req.id}, {"_id": 0})
    return doc


@router.post("/admin/dmca/update")
async def update_dmca(req: ItemUpdate, _: dict = Depends(require_admin)):
    return await _update_item("dmca", req)


@router.post("/admin/contact/update")
async def update_contact(req: ItemUpdate, _: dict = Depends(require_admin)):
    return await _update_item("contact", req)


@router.post("/admin/dmca/read-all")
async def read_all_dmca(_: dict = Depends(require_admin)):
    r = await db.dmca_requests.update_many({"read": False, "archived": {"$ne": True}}, {"$set": {"read": True}})
    return {"updated": r.modified_count}


@router.post("/admin/contact/read-all")
async def read_all_contact(_: dict = Depends(require_admin)):
    r = await db.support_requests.update_many({"read": False, "archived": {"$ne": True}}, {"$set": {"read": True}})
    return {"updated": r.modified_count}


# ---- Unified content reports (vehicles / routes / events) ----

_RPT_COLL = {"vehicle": "car_records", "route": "routes", "event": "events"}


async def _report_content_summary(target_type: str, target_id: str):
    if target_type == "vehicle":
        d = await db.car_records.find_one({"id": target_id}, {"_id": 0, "user_id": 1, "user_name": 1, "make": 1, "model": 1, "year": 1, "sprite_image": 1})
        if not d:
            return None
        return {"title": " ".join(str(x) for x in [d.get("year"), d.get("make"), d.get("model")] if x) or "Vehicle",
                "owner_id": d.get("user_id"), "owner_name": d.get("user_name"), "thumb": d.get("sprite_image")}
    if target_type == "route":
        d = await db.routes.find_one({"id": target_id}, {"_id": 0, "user_id": 1, "user_name": 1, "name": 1, "visibility": 1})
        if not d:
            return None
        return {"title": d.get("name") or "Route", "owner_id": d.get("user_id"), "owner_name": d.get("user_name"), "status": d.get("visibility")}
    d = await db.events.find_one({"id": target_id}, {"_id": 0, "creator_id": 1, "creator_name": 1, "title": 1, "status": 1})
    if not d:
        return None
    return {"title": d.get("title") or "Event", "owner_id": d.get("creator_id"), "owner_name": d.get("creator_name"), "status": d.get("status")}


@router.get("/admin/reports")
async def admin_list_reports(archived: bool = False, _: dict = Depends(require_admin)):
    docs = await db.content_reports.find({"archived": archived}, {"_id": 0}).sort("created_at", -1).limit(500).to_list(500)
    groups = {}
    for r in docs:
        key = (r["target_type"], r["target_id"])
        g = groups.get(key)
        if not g:
            g = {"target_type": r["target_type"], "target_id": r["target_id"], "count": 0, "reasons": [], "last_reported": r["created_at"], "content": None}
            groups[key] = g
        g["count"] += 1
        if r.get("reason"):
            g["reasons"].append({"reason": r["reason"], "at": r["created_at"]})
        if r["created_at"] > g["last_reported"]:
            g["last_reported"] = r["created_at"]
    out = []
    for g in groups.values():
        g["content"] = await _report_content_summary(g["target_type"], g["target_id"])
        out.append(g)
    out.sort(key=lambda x: x["last_reported"], reverse=True)
    return {"reports": out}


@router.post("/admin/reports/clear")
async def admin_clear_reports(req: ReportClear, _: dict = Depends(require_admin)):
    r = await db.content_reports.update_many(
        {"target_type": req.target_type, "target_id": req.target_id, "archived": {"$ne": True}},
        {"$set": {"archived": True}},
    )
    return {"cleared": r.modified_count}


@router.post("/admin/reports/reopen")
async def admin_reopen_reports(req: ReportClear, _: dict = Depends(require_admin)):
    r = await db.content_reports.update_many(
        {"target_type": req.target_type, "target_id": req.target_id, "archived": True},
        {"$set": {"archived": False}},
    )
    return {"reopened": r.modified_count}
