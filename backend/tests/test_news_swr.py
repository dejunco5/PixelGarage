"""Regression tests for the serve-stale-while-revalidate (SWR) news feed.

Covers the production bug fix (iteration_14): GET /api/news must never block
on an in-request 34-feed + LLM-dedup build. It returns the fresh cache if
present, otherwise the stale copy immediately, and only ever rebuilds via the
background warmer / fire-and-forget refresh.

Hits the live backend via HTTP (as test_admin_news.py does) PLUS directly
exercises services/news.py (cache keys, _refresh_guarded, dedup bounding)
in-process so we can assert what's written to the cache after a rebuild.

IMPORTANT: Per the review request, do NOT leave the news caches cleared at
the end — every test that nukes the cache either restores it or triggers
(and awaits) a rebuild before yielding.
"""
import asyncio
import json
import os
import sys
import time
import uuid
from unittest.mock import AsyncMock, patch

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import register_and_verify, login_session, _run, _cleanup_user  # noqa: E402
from core import cache as cache_mod  # noqa: E402
from services import news  # noqa: E402

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

_FRESH = "news:feed"
_STALE = "news:feed:stale"
_GATE = "news:refreshing"


# ---------- cache helpers (match services/news.py's key names exactly) ----------
async def _snapshot_cache():
    return (
        await cache_mod.cache_get(_FRESH),
        await cache_mod.cache_get(_STALE),
    )


async def _restore_cache(fresh, stale):
    if fresh is not None:
        await cache_mod.cache_set(_FRESH, news.CACHE_TTL, fresh)
    if stale is not None:
        await cache_mod.cache_set(_STALE, news.STALE_TTL, stale)


async def _clear_all():
    await cache_mod.cache_del(_FRESH)
    await cache_mod.cache_del(_STALE)
    await cache_mod.cache_del(_GATE)
    cache_mod.invalidate(_FRESH)
    cache_mod.invalidate(_STALE)
    cache_mod.invalidate(_GATE)


def _reset_redis_client_for_fresh_loop():
    """core/cache.py lazily caches the async Redis client at module level,
    binding it to the event loop of first use. pytest's asyncio.run() creates
    a brand-new loop per test and tears it down afterward, so the second
    `asyncio.run()` in the same worker hits "Event loop is closed" on any
    further Redis op. Null the cached client so _get_redis() rebuilds one
    bound to the current loop — same trick as test_news.py's _clear_news_cache
    comment calls out."""
    cache_mod._redis = None
    cache_mod._redis_failed = False


# Module-scoped autouse teardown: in-process tests below mock _fetch_and_merge
# and write stripped-down payloads to the SHARED Redis cache (same instance the
# live backend reads). After the module finishes we must repopulate the real
# cache so the live /api/news keeps serving properly shaped articles — the
# review request is explicit: "Do not leave the caches cleared at the end."
@pytest.fixture(scope="module", autouse=True)
def _repopulate_real_cache_after_module():
    yield
    async def _force_real_rebuild():
        _reset_redis_client_for_fresh_loop()
        # Clear anything the mocking tests wrote, then force a real rebuild.
        await cache_mod.cache_del(_FRESH)
        await cache_mod.cache_del(_STALE)
        await cache_mod.cache_del(_GATE)
        try:
            await news._refresh_guarded(force=True)
        except Exception:
            pass  # warmer loop will eventually cover it anyway
    try:
        _run(_force_real_rebuild())
    except Exception:
        pass


# -------------------- HTTP endpoint smoke (RUNS FIRST to see the real cache) --------------------

class TestAALiveEndpointShape:
    """Prefix-named so it runs BEFORE the in-process mocking tests that
    temporarily pollute the shared Redis cache."""

    def test_api_news_responds_fast_with_correct_shape(self):
        # The point of the SWR fix is that /api/news NEVER blocks on a build.
        t0 = time.monotonic()
        r = requests.get(f"{BASE_URL}/api/news", timeout=15)
        elapsed = time.monotonic() - t0
        assert r.status_code == 200, r.text
        assert elapsed < 5.0, f"/api/news took {elapsed:.2f}s — must never block on in-request rebuild"
        body = r.json()
        assert isinstance(body.get("articles"), list)
        if body["articles"]:
            a = body["articles"][0]
            for field in ("id", "title", "link", "source", "published_at", "vehicle_type"):
                assert field in a, f"missing required field {field!r} in article shape"

    def test_api_news_vehicle_type_filter(self):
        r = requests.get(f"{BASE_URL}/api/news", params={"vehicle_type": "Car"}, timeout=15)
        assert r.status_code == 200, r.text
        assert all(a["vehicle_type"] == "Car" for a in r.json()["articles"])

    def test_health_fast_on_pod_local(self):
        t0 = time.monotonic()
        r = requests.get("http://localhost:8001/health", timeout=5)
        elapsed = time.monotonic() - t0
        assert r.status_code == 200
        assert elapsed < 1.0, f"/health took {elapsed:.2f}s pod-local — should be well under a second"


# -------------------- in-process SWR behavior (direct unit) --------------------

class TestGetNewsFeedSWR:
    """Pure in-process tests of get_news_feed() — fast, no network."""

    def test_cold_cache_returns_empty_immediately_and_spawns_refresh(self):
        async def scenario():
            _reset_redis_client_for_fresh_loop()
            snap = await _snapshot_cache()
            try:
                await _clear_all()
                fake = AsyncMock(return_value=[{"id": "x", "title": "fresh", "published_at": None, "vehicle_type": "Car"}])
                with patch("services.news._fetch_and_merge", fake):
                    t0 = time.monotonic()
                    result = await news.get_news_feed()
                    elapsed = time.monotonic() - t0
                    assert result == [], "cold cache must return [] immediately, not block on a rebuild"
                    assert elapsed < 1.0, f"get_news_feed() took {elapsed:.2f}s on a cold cache — must be non-blocking"
                    # Let the fire-and-forget refresh task resolve.
                    for _ in range(20):
                        await asyncio.sleep(0.05)
                        if await cache_mod.cache_get(_FRESH) is not None:
                            break
                    assert fake.await_count >= 1, "background rebuild must have been invoked"
                    fresh = await cache_mod.cache_get(_FRESH)
                    stale = await cache_mod.cache_get(_STALE)
                    assert fresh and fresh[0]["title"] == "fresh"
                    assert stale and stale[0]["title"] == "fresh", "stale key must be written alongside fresh"
            finally:
                await _restore_cache(*snap)
        _run(scenario())

    def test_stale_served_instantly_when_fresh_missing(self):
        async def scenario():
            _reset_redis_client_for_fresh_loop()
            snap = await _snapshot_cache()
            try:
                await _clear_all()
                stale_payload = [{"id": "s1", "title": "last-good", "published_at": None, "vehicle_type": "Car"}]
                await cache_mod.cache_set(_STALE, news.STALE_TTL, stale_payload)
                slow = AsyncMock(side_effect=lambda: asyncio.sleep(3600))  # must never block the caller
                with patch("services.news._fetch_and_merge", slow):
                    t0 = time.monotonic()
                    result = await news.get_news_feed()
                    elapsed = time.monotonic() - t0
                assert result == stale_payload, "must serve the stale copy immediately"
                assert elapsed < 0.5, f"stale serve took {elapsed:.2f}s — must be instant"
            finally:
                await _clear_all()
                await _restore_cache(*snap)
        _run(scenario())

    def test_fresh_hit_skips_background_refresh(self):
        async def scenario():
            _reset_redis_client_for_fresh_loop()
            snap = await _snapshot_cache()
            try:
                await _clear_all()
                fresh_payload = [{"id": "f1", "title": "warm", "published_at": None, "vehicle_type": "Car"}]
                await cache_mod.cache_set(_FRESH, news.CACHE_TTL, fresh_payload)
                fake = AsyncMock(return_value=[])
                with patch("services.news._fetch_and_merge", fake):
                    result = await news.get_news_feed()
                    await asyncio.sleep(0.1)
                assert result == fresh_payload
                fake.assert_not_awaited()
            finally:
                await _clear_all()
                await _restore_cache(*snap)
        _run(scenario())


class TestInvalidateCache:
    def test_invalidate_clears_fresh_and_gate_but_keeps_stale(self):
        async def scenario():
            _reset_redis_client_for_fresh_loop()
            snap = await _snapshot_cache()
            try:
                fresh_payload = [{"id": "f1", "title": "warm"}]
                stale_payload = [{"id": "s1", "title": "last-good"}]
                await cache_mod.cache_set(_FRESH, news.CACHE_TTL, fresh_payload)
                await cache_mod.cache_set(_STALE, news.STALE_TTL, stale_payload)
                await cache_mod.cache_set(_GATE, news.REFRESH_GATE_TTL, "1")

                # Mock out the fetch so invalidate() doesn't kick off a real 35s rebuild.
                with patch("services.news._fetch_and_merge", AsyncMock(return_value=stale_payload)):
                    await news.invalidate_news_cache()
                    # Right after invalidate(): fresh + gate gone, stale still present.
                    assert await cache_mod.cache_get(_FRESH) is None
                    assert await cache_mod.cache_get(_GATE) is None
                    assert await cache_mod.cache_get(_STALE) == stale_payload
                    # Let the spawned background refresh resolve, then confirm it re-wrote fresh.
                    for _ in range(20):
                        await asyncio.sleep(0.05)
                        if await cache_mod.cache_get(_FRESH) is not None:
                            break
                    assert await cache_mod.cache_get(_FRESH) == stale_payload
            finally:
                await _restore_cache(*snap)
        _run(scenario())


class TestRefreshGateSingleFlight:
    def test_second_concurrent_rebuild_is_short_circuited_by_gate(self):
        async def scenario():
            _reset_redis_client_for_fresh_loop()
            snap = await _snapshot_cache()
            try:
                await _clear_all()
                calls = {"n": 0}

                async def slow_build():
                    calls["n"] += 1
                    await asyncio.sleep(0.2)
                    return [{"id": "x", "title": "t"}]

                with patch("services.news._fetch_and_merge", slow_build):
                    # Two concurrent non-force refreshes = the real-world
                    # "two cold requests hit the server at once" scenario.
                    # The rate gate must let exactly one through.
                    await asyncio.gather(
                        news._refresh_guarded(),
                        news._refresh_guarded(),
                    )
                assert calls["n"] == 1, f"gate failed: {calls['n']} rebuilds instead of 1"
                assert await cache_mod.cache_get(_FRESH) is not None
            finally:
                await _clear_all()
                await _restore_cache(*snap)
        _run(scenario())


# -------------------- dedup bounding (unit) --------------------

class TestDedupBounded:
    def test_dedup_caps_titles_sent_to_classifier_and_passes_tail_through(self):
        articles = [
            {"id": str(i), "title": f"t{i}", "link": f"https://x/{i}", "image": None,
             "source": "S", "source_id": "s",
             "published_at": f"2026-08-01T{(i % 24):02d}:00:00+00:00",
             "vehicle_type": "Car"}
            for i in range(news.MAX_DEDUP_TITLES + 25)
        ]

        async def scenario():
            with patch("services.news.MAX_DEDUP_TITLES", 10):
                captured = {}

                async def fake_classify(head):
                    captured["len"] = len(head)
                    return []  # no merges

                with patch("services.news._classify_duplicate_groups", fake_classify):
                    merged = await news._dedup(articles)
            assert captured["len"] == 10, "classifier must only see MAX_DEDUP_TITLES titles"
            assert len(merged) == len(articles), "tail must pass through un-merged (no articles dropped)"
            assert all("also_covered_by" in a for a in merged)

        _run(scenario())

    def test_dedup_timeout_falls_back_to_no_merge(self):
        articles = [
            {"id": "a", "title": "A", "link": "https://x/a", "image": None,
             "source": "S", "source_id": "s", "published_at": "2026-08-01T00:00:00+00:00",
             "vehicle_type": "Car"},
            {"id": "b", "title": "B", "link": "https://x/b", "image": None,
             "source": "S", "source_id": "s", "published_at": "2026-08-01T01:00:00+00:00",
             "vehicle_type": "Car"},
        ]

        async def scenario():
            async def hang():
                await asyncio.sleep(60)
                return []
            # Patch the timeout to something small so the test finishes quickly.
            with patch("services.news.DEDUP_TIMEOUT", 0.2), \
                    patch("services.news._classify_duplicate_groups", lambda _: hang()):
                merged = await news._dedup(articles)
            assert len(merged) == 2, "timeout must fall back to no-merge (returns all articles)"
            assert all(a["also_covered_by"] == [] for a in merged)

        _run(scenario())


# -------------------- admin toggle still populates after refresh --------------------

ADMIN_PASSWORD = "Tr0ub4dour&Spark"


@pytest.fixture(scope="module")
def admin_session():
    email = f"qa_swr_admin_{uuid.uuid4().hex[:8]}@example.com"
    register_and_verify(email, password=ADMIN_PASSWORD, name="QA SWR Admin")

    async def _promote():
        from motor.motor_asyncio import AsyncIOMotorClient
        from conftest import MONGO_URL, DB_NAME
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].users.update_one({"email": email}, {"$set": {"is_admin": True}})
        finally:
            c.close()
    _run(_promote())

    s = login_session(email, password=ADMIN_PASSWORD)
    yield s
    _run(_cleanup_user(email))


class TestAdminToggleStillWorksWithSWR:
    def test_admin_can_edit_a_source_and_cache_invalidation_flows(self, admin_session):
        """Create a throwaway source, flip enabled off then on via the admin
        update endpoint. Each mutation calls invalidate_news_cache() which
        clears the fresh key + gate and schedules a background refresh — we
        don't block on the ~35s rebuild, we just verify the admin flow still
        responds 200 and leaves the stale copy serving the feed meanwhile."""
        name = f"QA SWR Source {uuid.uuid4().hex[:6]}"
        created = admin_session.post(
            f"{BASE_URL}/api/admin/news-sources",
            json={"name": name, "url": "https://qa-swr-source.example/feed", "vehicle_type": "Car"},
            timeout=15,
        )
        assert created.status_code == 200, created.text
        src = created.json()
        try:
            # Disable
            r = admin_session.post(
                f"{BASE_URL}/api/admin/news-sources/{src['id']}",
                json={"enabled": False}, timeout=15,
            )
            assert r.status_code == 200, r.text
            assert r.json()["enabled"] is False

            # Feed still responds fast (stale-served) immediately after invalidate
            t0 = time.monotonic()
            feed = requests.get(f"{BASE_URL}/api/news", timeout=10)
            elapsed = time.monotonic() - t0
            assert feed.status_code == 200
            assert elapsed < 5.0, f"/api/news blocked after invalidation ({elapsed:.2f}s)"

            # Re-enable
            r = admin_session.post(
                f"{BASE_URL}/api/admin/news-sources/{src['id']}",
                json={"enabled": True}, timeout=15,
            )
            assert r.status_code == 200
            assert r.json()["enabled"] is True
        finally:
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{src['id']}/delete", timeout=15)
