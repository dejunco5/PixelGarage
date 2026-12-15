"""Phase 7 usage-limit warnings (REQ-76..85). No real OpenAI/Resend calls: headers are synthetic."""
import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import requests

from conftest import register_and_verify, login_session, MONGO_URL, DB_NAME, _run, _cleanup_user
from services import usage_limits as ul

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


@pytest.mark.parametrize("raw,secs", [
    ("720h3m50s", 720 * 3600 + 3 * 60 + 50), ("8h17m", 8 * 3600 + 17 * 60), ("6m0s", 360),
    ("1s", 1), ("1.5s", 1.5), ("20ms", 0.02), ("59m59s", 3599), ("1h", 3600), ("42", 42),
])
def test_parse_duration(raw, secs):
    assert ul.parse_duration(raw) == pytest.approx(secs)


@pytest.mark.parametrize("raw", ["", None, "soon", "5x", "h3m"])
def test_parse_duration_rejects_garbage(raw):
    assert ul.parse_duration(raw) is None


def test_openai_windows_from_headers():
    wins = ul.openai_windows({
        "X-RateLimit-Limit-Requests": "500", "x-ratelimit-remaining-requests": "499", "x-ratelimit-reset-requests": "120ms",
        "x-ratelimit-limit-tokens": "1000000", "x-ratelimit-remaining-tokens": "150000", "x-ratelimit-reset-tokens": "720h3m50s",
    })
    by = {w["window"]: w for w in wins}
    assert by["requests"]["used"] == 1 and by["requests"]["reset_seconds"] == pytest.approx(0.12)
    assert by["tokens"]["used"] == 850000 and by["tokens"]["limit"] == 1000000
    assert ul.openai_windows({"content-type": "application/json"}) == []


def test_resend_windows_use_env_limits(monkeypatch):
    monkeypatch.setenv("RESEND_MONTHLY_LIMIT", "3000")
    monkeypatch.delenv("RESEND_DAILY_LIMIT", raising=False)
    now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
    by = {w["window"]: w for w in ul.resend_windows({"x-resend-monthly-quota": "2460", "x-resend-daily-quota": "40"}, now)}
    assert by["monthly"] == {"window": "monthly", "used": 2460, "limit": 3000,
                             "reset_seconds": (datetime(2027, 1, 1, tzinfo=timezone.utc) - now).total_seconds()}
    assert by["daily"]["limit"] is None and by["daily"]["reset_seconds"] == 12 * 3600


# --- status computation against a throwaway collection namespace ---------------

def _with_db(monkeypatch, env, coro_fn):
    async def go():
        from motor.motor_asyncio import AsyncIOMotorClient
        import core.db
        c = AsyncIOMotorClient(MONGO_URL)
        monkeypatch.setattr(core.db, "db", c[DB_NAME])
        monkeypatch.setattr(ul, "_indexed", False)
        monkeypatch.setattr(ul, "ENV", env)
        try:
            return await coro_fn()
        finally:
            await c[DB_NAME].usage_readings.delete_many({"env": env})
            await c[DB_NAME].usage_events.delete_many({"env": env})
            c.close()
    return _run(go())


def _env():
    return f"test-{uuid.uuid4().hex[:8]}"


def _warn(status, provider):
    return next((w for w in status["warnings"] if w["provider"] == provider), None)


def test_thresholds_yellow_red_and_short_window_ignored(monkeypatch):
    async def go():
        await ul.save_windows("openai", [{"window": "tokens", "limit": 100, "used": 85, "reset_seconds": 8 * 3600},
                                         {"window": "requests", "limit": 100, "used": 99, "reset_seconds": 59}])
        s = await ul.usage_status()
        w = _warn(s, "openai")
        assert w["level"] == "warning" and w["percent"] == 85 and w["window"] == "tokens" and w["reset_at"]
        assert w["hint"] is None
        row = next(r for r in s["rows"] if r["provider"] == "openai")
        req = next(x for x in row["windows"] if x["window"] == "requests")
        assert req["percent"] == 99 and req["long_window"] is False and req["level"] == "ok"
        await ul.save_windows("openai", [{"window": "tokens", "limit": 100, "used": 96, "reset_seconds": 8 * 3600}])
        w = _warn(await ul.usage_status(), "openai")
        assert w["level"] == "critical" and "Billing" in w["hint"]
        await ul.save_windows("openai", [{"window": "tokens", "limit": 100, "used": 10, "reset_seconds": 8 * 3600}])
        assert _warn(await ul.usage_status(), "openai") is None  # auto-clear
    _with_db(monkeypatch, _env(), go)


def test_short_window_only_at_99_gives_no_warning(monkeypatch):
    async def go():
        await ul.save_windows("openai", [{"window": "requests", "limit": 100, "used": 99, "reset_seconds": 1800}])
        assert _warn(await ul.usage_status(), "openai") is None
    _with_db(monkeypatch, _env(), go)


def test_429_turns_red_then_clears_after_an_hour(monkeypatch):
    async def go():
        now = datetime.now(timezone.utc)
        await ul.save_429("openai", "insufficient_quota", now=now - timedelta(minutes=10))
        w = _warn(await ul.usage_status(), "openai")
        assert w["level"] == "critical" and "insufficient_quota" in w["reason"] and w["hint"]
        assert _warn(await ul.usage_status(now=now + timedelta(minutes=55)), "openai") is None
    _with_db(monkeypatch, _env(), go)


def test_window_past_reset_clears(monkeypatch):
    async def go():
        past = datetime.now(timezone.utc) - timedelta(hours=10)
        await ul.save_windows("openai", [{"window": "tokens", "limit": 100, "used": 99, "reset_seconds": 3 * 3600}], now=past)
        assert _warn(await ul.usage_status(), "openai") is None
    _with_db(monkeypatch, _env(), go)


def test_resend_82_percent_yellow_and_used_only_without_limit(monkeypatch):
    async def go():
        monkeypatch.setenv("RESEND_MONTHLY_LIMIT", "3000")
        await ul.save_windows("resend", ul.resend_windows({"x-resend-monthly-quota": "2460"}))
        w = _warn(await ul.usage_status(), "resend")
        assert w["level"] == "warning" and w["percent"] == 82
        monkeypatch.delenv("RESEND_MONTHLY_LIMIT")
        await ul.save_windows("resend", ul.resend_windows({"x-resend-monthly-quota": "2999"}))
        s = await ul.usage_status()
        assert _warn(s, "resend") is None
        win = next(r for r in s["rows"] if r["provider"] == "resend")["windows"][0]
        assert win["percent"] is None and win["used"] == 2999
    _with_db(monkeypatch, _env(), go)


def test_storage_rows_reuse_gauges_80_90(monkeypatch):
    async def go():
        s = await ul.usage_status({"percent": 84.0, "object_storage": {"percent": 91.2}})
        assert _warn(s, "database")["level"] == "warning"
        assert _warn(s, "object_storage")["level"] == "critical"
        s = await ul.usage_status({"percent": 50.0, "object_storage": {}})
        assert _warn(s, "database") is None and _warn(s, "object_storage") is None
        assert next(r for r in s["rows"] if r["provider"] == "object_storage")["no_data"] is True
        assert [r for r in s["rows"] if r["provider"] == "openai"][0]["no_data"] is True
    _with_db(monkeypatch, _env(), go)


def test_per_env_separation(monkeypatch):
    a, b = _env(), _env()

    async def go():
        await ul.save_windows("openai", [{"window": "tokens", "limit": 100, "used": 97, "reset_seconds": 8 * 3600}])
        assert _warn(await ul.usage_status(), "openai")
        monkeypatch.setattr(ul, "ENV", b)
        assert _warn(await ul.usage_status(), "openai") is None
    _with_db(monkeypatch, a, go)


def test_note_openai_captures_headers_and_429(monkeypatch):
    async def go():
        resp = httpx.Response(429, headers={"x-ratelimit-limit-tokens": "1000", "x-ratelimit-remaining-tokens": "0",
                                            "x-ratelimit-reset-tokens": "8h17m"},
                              json={"error": {"code": "insufficient_quota"}})
        ul.note_openai(resp)
        await asyncio.gather(*list(ul._tasks))
        import core.db
        doc = await core.db.db.usage_readings.find_one({"env": ul.ENV, "provider": "openai", "window": "tokens"})
        assert doc["used"] == 1000 and doc["reset_seconds"] == 8 * 3600 + 17 * 60
        ev = await core.db.db.usage_events.find_one({"env": ul.ENV})
        assert ev["provider"] == "openai" and ev["type"] == "insufficient_quota" and ev["expire_at"] > ev["at"]
        ul.note_resend({"x-resend-monthly-quota": "5"}, status=429, kind="daily_quota_exceeded")
        await asyncio.gather(*list(ul._tasks))
        assert await core.db.db.usage_events.count_documents({"env": ul.ENV, "provider": "resend"}) == 1
    _with_db(monkeypatch, _env(), go)


# --- endpoint ------------------------------------------------------------------

@pytest.fixture(scope="module")
def admin_client():
    email = f"admintest_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Admin")
    s = login_session(email)

    async def _promote():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].users.update_one({"email": email}, {"$set": {"is_admin": True}})
        finally:
            c.close()
    _run(_promote())
    yield s
    _run(_cleanup_user(email))


def test_endpoint_auth(fresh_user_client):
    assert requests.get(f"{BASE_URL}/api/admin/usage-limits").status_code == 401
    assert fresh_user_client.get(f"{BASE_URL}/api/admin/usage-limits").status_code == 403


def test_endpoint_lists_providers_and_planted_warning(admin_client):
    r = admin_client.get(f"{BASE_URL}/api/admin/usage-limits")
    assert r.status_code == 200, r.text
    data = r.json()
    assert [x["provider"] for x in data["rows"]] == ["openai", "resend", "database", "object_storage"]
    env = data["env"]

    async def plant(used):
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        now = datetime.now(timezone.utc)
        try:
            await c[DB_NAME].usage_readings.update_one(
                {"env": env, "provider": "openai", "window": "tokens"},
                {"$set": {"limit": 100, "used": used, "reset_seconds": 8 * 3600, "reset_at": now + timedelta(hours=8),
                          "updated_at": now, "expire_at": now + timedelta(days=30)}}, upsert=True)
        finally:
            c.close()

    async def cleanup():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        await c[DB_NAME].usage_readings.delete_many({"env": env, "provider": "openai"})
        c.close()
    try:
        _run(plant(85))
        w = [x for x in admin_client.get(f"{BASE_URL}/api/admin/usage-limits").json()["warnings"] if x["provider"] == "openai"]
        assert w and w[0]["level"] == "warning" and w[0]["percent"] == 85
        _run(plant(10))
        w = [x for x in admin_client.get(f"{BASE_URL}/api/admin/usage-limits").json()["warnings"] if x["provider"] == "openai"]
        assert not w
    finally:
        _run(cleanup())


# --- Phase 7b: OpenAI organization usage (mocked HTTP only) ----------------------

def _bucket(day, tokens, reqs=1):
    return {"object": "bucket", "start_time": int(day.timestamp()), "end_time": int((day + timedelta(days=1)).timestamp()),
            "results": [{"object": "organization.usage.moderations.result", "input_tokens": tokens,
                         "num_model_requests": reqs}] if tokens else []}


def _mock_client(pages, status=200, seen=None):
    def handler(req):
        if seen is not None:
            seen.append(req)
        if status != 200:
            return httpx.Response(status, json={"error": {"message": "bad key"}})
        i = int(req.url.params.get("page") or 0)
        return httpx.Response(200, json={"object": "page", "data": pages[i], "has_more": i + 1 < len(pages),
                                         "next_page": str(i + 1) if i + 1 < len(pages) else None})
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


NOW7B = datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)
DAY = NOW7B.replace(hour=0)


def test_summarize_month_and_spike_math():
    buckets = [_bucket(datetime(2026, 11, 30, tzinfo=timezone.utc), 9999)]  # before month: avg only if within 7d
    buckets += [_bucket(DAY - timedelta(days=i), 1000) for i in range(1, 8)] + [_bucket(DAY, 6000, 3)]
    s = ul.summarize_openai_usage(buckets, NOW7B)
    assert s["used"] == 7 * 1000 + 6000 and s["today_tokens"] == 6000 and s["avg7"] == 1000.0
    assert ul.is_spike(6000, 1000) and not ul.is_spike(5000, 1000)
    assert not ul.is_spike(1999, 0) and ul.is_spike(2000, 0)


def test_fetch_paginates_and_uses_admin_key(monkeypatch):
    monkeypatch.setenv("OPENAI_ADMIN_KEY", "sk-admin-test-dummy")
    seen = []
    pages = [[_bucket(DAY - timedelta(days=2), 500)], [_bucket(DAY, 700)]]

    async def go():
        async with _mock_client(pages, seen=seen) as c:
            return await ul.fetch_openai_usage(NOW7B, c)
    res = _run(go())
    assert res["status"] == "ok" and res["used"] == 1200 and res["requests"] == 2
    assert len(seen) == 2 and seen[0].url.path == "/v1/organization/usage/moderations"
    assert seen[0].headers["authorization"] == "Bearer sk-admin-test-dummy"
    assert seen[0].url.params["bucket_width"] == "1d" and seen[1].url.params["page"] == "1"
    assert int(seen[0].url.params["start_time"]) == int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp())


def test_fetch_early_month_reaches_back_7_days(monkeypatch):
    monkeypatch.setenv("OPENAI_ADMIN_KEY", "sk-admin-test-dummy")
    seen = []

    async def go():
        async with _mock_client([[]], seen=seen) as c:
            return await ul.fetch_openai_usage(datetime(2026, 12, 2, 9, tzinfo=timezone.utc), c)
    _run(go())
    assert int(seen[0].url.params["start_time"]) == int(datetime(2026, 11, 25, tzinfo=timezone.utc).timestamp())


def test_fetch_missing_and_invalid_key(monkeypatch):
    monkeypatch.delenv("OPENAI_ADMIN_KEY", raising=False)
    assert _run(ul.fetch_openai_usage(NOW7B)) == {"status": "missing"}
    monkeypatch.setenv("OPENAI_ADMIN_KEY", "sk-admin-wrong")

    async def go():
        async with _mock_client([[]], status=401) as c:
            return await ul.fetch_openai_usage(NOW7B, c)
    assert _run(go()) == {"status": "invalid"}


def test_refresh_month_window_thresholds_spike_and_cache(monkeypatch):
    monkeypatch.setenv("OPENAI_ADMIN_KEY", "sk-admin-test-dummy")
    monkeypatch.setenv("OPENAI_MODERATION_MONTHLY_BUDGET", "10000")
    now = datetime.now(timezone.utc)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    async def go():
        seen = []
        async with _mock_client([[_bucket(today - timedelta(days=i), 1200) for i in range(1, 8)]
                                 + [_bucket(today, 300)]], seen=seen) as c:
            assert await ul.refresh_openai_usage(client=c) == "ok"
            assert await ul.refresh_openai_usage(client=c) == "ok"  # cached: no second call within the hour
            assert len(seen) == 1
        s = await ul.usage_status()
        row = next(r for r in s["rows"] if r["provider"] == "openai")
        month = next(w for w in row["windows"] if w["window"] == "month")
        used = 300 + 1200 * sum(1 for i in range(1, 8) if (today - timedelta(days=i)).month == today.month)
        assert row["admin_key"] == "ok" and month["used"] == used and month["limit"] == 10000
        assert month["reset_at"].startswith(ul._next_month(now).date().isoformat())
        # spike: today 7000 vs 1000/day avg -> yellow "spike" when under 80 %
        async with _mock_client([[_bucket(today - timedelta(days=i), 100) for i in range(1, 8)]
                                 + [_bucket(today, 2500)]]) as c:
            await ul.refresh_openai_usage(force=True, client=c)
        w = _warn(await ul.usage_status(), "openai")
        assert w["level"] == "warning" and w["kind"] == "spike" and "2,500 tokens today" in w["reason"]
        async with _mock_client([[_bucket(today, 9600)]]) as c:  # 96 % of budget -> red
            await ul.refresh_openai_usage(force=True, client=c)
        w = _warn(await ul.usage_status(), "openai")
        assert w["level"] == "critical" and w["kind"] == "limit" and w["window"] == "month" and w["hint"]
        async with _mock_client([[]], status=401) as c:  # key revoked -> month hidden, 429-only
            await ul.refresh_openai_usage(force=True, client=c)
        s = await ul.usage_status()
        row = next(r for r in s["rows"] if r["provider"] == "openai")
        assert row["admin_key"] == "invalid" and row.get("no_data") and _warn(s, "openai") is None
    _with_db(monkeypatch, _env(), go)


def test_missing_key_row_and_no_call(monkeypatch):
    monkeypatch.delenv("OPENAI_ADMIN_KEY", raising=False)

    async def go():
        assert await ul.refresh_openai_usage() == "missing"
        row = next(r for r in (await ul.usage_status())["rows"] if r["provider"] == "openai")
        assert row["admin_key"] == "missing" and row["no_data"]
    _with_db(monkeypatch, _env(), go)


def test_poller_not_started_in_preview(monkeypatch):
    monkeypatch.setattr(ul, "IS_LOCAL_DEV", True)
    monkeypatch.setattr(ul, "_usage_task", None)
    ul.start_openai_usage_poller()
    assert ul._usage_task is None


@pytest.mark.parametrize("raw,val", [("50,000", 50000), ("2_000_000", 2000000), (" 100000 ", 100000), ("x", None), (None, None)])
def test_env_limit_parsing_tolerates_separators(raw, val):
    assert ul._int(raw) == val
