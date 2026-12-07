"""Unit tests for the car-news feed (services/news.py) — pure unit tests
against the module's functions directly (no live backend/DB required),
following the mocking pattern in test_ssrf_remote_image_fetch.py.

Plus one live smoke test against the running backend's /api/news endpoint,
matching how other tests (e.g. test_iter111_google_gemini_scan.py) exercise
real third-party network calls rather than mocking everything end-to-end.
"""
import asyncio
import json
import os
import sys
from unittest.mock import AsyncMock, patch

import requests
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import MONGO_URL, DB_NAME  # noqa: E402
from core import cache as cache_mod  # noqa: E402
from services import news  # noqa: E402

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


def _run(coro):
    return asyncio.run(coro)


def _mk_article(source_id, source_name="Source", title="Title", published_at=None, link=None, vehicle_type="Car"):
    return {
        "id": f"{source_id}-{abs(hash((source_id, title))) % 100000}",
        "title": title,
        "link": link or f"https://{source_id}.example/a",
        "image": None,
        "source": source_name,
        "source_id": source_id,
        "published_at": published_at,
        "vehicle_type": vehicle_type,
    }


async def _seed_news_sources(sources: list):
    """Direct-Mongo seed for db.news_sources, mirroring conftest.py's
    _seed_car_record-style helpers — a fresh short-lived client per call, safe
    to invoke once per asyncio.run() (no event-loop-binding issues like the
    lazily-cached async Redis client in core/cache.py)."""
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        d = c[DB_NAME]
        await d.news_sources.delete_many({})
        await d.news_sources.insert_many([{**s, "enabled": True} for s in sources])
    finally:
        c.close()


TEST_SOURCES = [
    {"id": "motor1", "name": "Motor1", "url": "https://motor1.example/feed", "sort_order": 0, "vehicle_type": "Car"},
    {"id": "thedrive", "name": "The Drive", "url": "https://thedrive.example/feed", "sort_order": 1, "vehicle_type": "Car"},
    {"id": "caranddriver", "name": "Car and Driver", "url": "https://caranddriver.example/feed", "sort_order": 2, "vehicle_type": "Car"},
]


class TestNormalize:
    def test_extracts_media_content_image(self):
        entry = {"media_content": [{"url": "https://example.com/a.jpg"}]}
        assert news._extract_image(entry) == "https://example.com/a.jpg"

    def test_falls_back_to_media_thumbnail(self):
        entry = {"media_thumbnail": [{"url": "https://example.com/thumb.jpg"}]}
        assert news._extract_image(entry) == "https://example.com/thumb.jpg"

    def test_falls_back_to_image_enclosure(self):
        entry = {"enclosures": [{"type": "image/jpeg", "href": "https://example.com/enc.jpg"}]}
        assert news._extract_image(entry) == "https://example.com/enc.jpg"

    def test_non_image_enclosure_ignored(self):
        entry = {"enclosures": [{"type": "audio/mpeg", "href": "https://example.com/a.mp3"}]}
        assert news._extract_image(entry) is None

    def test_no_image_present_returns_none(self):
        assert news._extract_image({}) is None

    def test_falls_back_to_img_tag_embedded_in_summary_html(self):
        # WordPress-based feeds (e.g. Carscoops) embed the lead image as a
        # plain <img> in the HTML summary rather than media:content/
        # media:thumbnail/enclosure.
        entry = {"summary": '<div><img alt="" src="https://example.com/embedded.jpg" width="1024" /></div>Some caption text'}
        assert news._extract_image(entry) == "https://example.com/embedded.jpg"

    def test_falls_back_to_img_tag_embedded_in_content_html(self):
        entry = {"content": [{"value": '<p><img src=\'https://example.com/from-content.jpg\'></p>'}]}
        assert news._extract_image(entry) == "https://example.com/from-content.jpg"

    def test_media_content_takes_priority_over_embedded_img(self):
        entry = {
            "media_content": [{"url": "https://example.com/media.jpg"}],
            "summary": '<img src="https://example.com/embedded.jpg">',
        }
        assert news._extract_image(entry) == "https://example.com/media.jpg"

    def test_published_parsed_converted_to_iso(self):
        entry = {"published_parsed": (2026, 8, 1, 12, 30, 0, 0, 0, 0)}
        assert news._extract_published_at(entry) == "2026-08-01T12:30:00+00:00"

    def test_missing_dates_return_none(self):
        assert news._extract_published_at({}) is None

    def test_normalize_produces_stable_id_from_link(self):
        entry = {"title": " Concept car unveiled ", "link": "https://example.com/x"}
        src = {"id": "motor1", "name": "Motor1", "vehicle_type": "Car"}
        article = news._normalize(entry, src)
        assert article["title"] == "Concept car unveiled"
        assert article["source"] == "Motor1"
        assert article["source_id"] == "motor1"
        assert article["vehicle_type"] == "Car"
        assert article["id"] == news._normalize(entry, src)["id"]


class TestFetchAndMergeResilience:
    """Sources now come from db.news_sources (admin-manageable), not a module
    constant. These tests mock _get_sources() itself rather than seeding real
    Mongo: core.db.db is a module-level Motor client shared by the whole test
    process, and Motor's async client binds to the event loop of first use —
    a second, separately-created asyncio.run() loop (as every test here uses)
    would hit "Event loop is closed" on any further real query against it
    (this bit test_admin_news.py-style DB seeding here directly; confirmed by
    reproducing it). Real DB-backed reads of news_sources are still exercised
    end-to-end by TestNewsEndpointSmoke (hits the live server's own long-lived
    loop) and test_admin_news.py's cache-invalidation test. The dedup
    classifier is mocked out here too (return_value=[]) so these stay focused
    on fetch resilience, not dedup — see TestDedup for that."""

    def test_one_bad_feed_does_not_break_the_others(self):
        broken_id = TEST_SOURCES[0]["id"]

        async def fake_fetch_one(client, src):
            if src["id"] == broken_id:
                raise TimeoutError("feed unreachable")
            return [_mk_article(src["id"], src["name"], f"{src['name']} story", "2026-08-01T00:00:00+00:00",
                                 link=f"https://{src['id']}.example/1")]

        with patch("services.news._get_sources", AsyncMock(return_value=TEST_SOURCES)), \
                patch("services.news._fetch_one", side_effect=fake_fetch_one), \
                patch("services.news._classify_duplicate_groups", AsyncMock(return_value=[])):
            articles = _run(news._fetch_and_merge())

        source_ids = {a["source_id"] for a in articles}
        assert broken_id not in source_ids
        assert source_ids == {s["id"] for s in TEST_SOURCES if s["id"] != broken_id}

    def test_all_feeds_failing_returns_empty_list_not_an_exception(self):
        with patch("services.news._get_sources", AsyncMock(return_value=TEST_SOURCES)), \
                patch("services.news._fetch_one", AsyncMock(side_effect=RuntimeError("down"))):
            articles = _run(news._fetch_and_merge())
        assert articles == []

    def test_results_sorted_newest_first(self):
        async def fake_fetch_one(client, src):
            dates = {"motor1": "2026-08-01T00:00:00+00:00",
                     "thedrive": "2026-08-05T00:00:00+00:00",
                     "caranddriver": "2026-07-20T00:00:00+00:00"}
            return [_mk_article(src["id"], src["name"], src["id"], dates.get(src["id"]),
                                 link=f"https://{src['id']}")]

        with patch("services.news._get_sources", AsyncMock(return_value=TEST_SOURCES)), \
                patch("services.news._fetch_one", side_effect=fake_fetch_one), \
                patch("services.news._classify_duplicate_groups", AsyncMock(return_value=[])):
            articles = _run(news._fetch_and_merge())

        assert [a["source_id"] for a in articles] == ["thedrive", "motor1", "caranddriver"]


class TestCapPerType:
    def test_each_vehicle_type_capped_independently(self):
        # 3 Car + 3 Motorcycle articles, cap patched down to 2 — each type
        # should keep its own newest 2, not have one type starve the other.
        articles = [
            _mk_article("s", title=f"car-{i}", published_at=f"2026-08-{10+i:02d}T00:00:00+00:00", vehicle_type="Car")
            for i in range(3)
        ] + [
            _mk_article("s", title=f"moto-{i}", published_at=f"2026-08-{10+i:02d}T00:00:00+00:00", vehicle_type="Motorcycle")
            for i in range(3)
        ]
        with patch("services.news.MAX_ARTICLES_PER_TYPE", 2):
            capped = news._cap_per_type(articles)

        by_type = {}
        for a in capped:
            by_type.setdefault(a["vehicle_type"], []).append(a)
        assert len(by_type["Car"]) == 2
        assert len(by_type["Motorcycle"]) == 2
        # Newest-dated ones (car-2, car-1) survive, not the oldest (car-0).
        assert {a["title"] for a in by_type["Car"]} == {"car-1", "car-2"}

    def test_no_articles_returns_empty(self):
        assert news._cap_per_type([]) == []


class TestDedup:
    def test_merges_when_classifier_groups_indices(self):
        articles = [
            _mk_article("motor1", "Motor1", "Aston Martin's Latest Special Supercar Is A V12 Villain",
                        "2026-08-14T16:00:00+00:00"),
            _mk_article("caranddriver", "Car and Driver", "Aston Martin Valen Is a Louder, Lighter Vanquish",
                        "2026-08-14T12:00:00+00:00"),
        ]
        with patch("services.news._classify_duplicate_groups", AsyncMock(return_value=[[0, 1]])):
            merged = _run(news._dedup(articles))

        assert len(merged) == 1
        assert merged[0]["source_id"] == "caranddriver"  # earlier published_at wins
        assert merged[0]["also_covered_by"] == [
            {"source": "Motor1", "source_id": "motor1", "link": articles[0]["link"]}
        ]

    def test_no_merge_when_classifier_returns_no_groups(self):
        articles = [
            _mk_article("motor1", "Motor1", "Some story", "2026-08-14T16:00:00+00:00"),
            _mk_article("thedrive", "The Drive", "Unrelated story", "2026-08-14T12:00:00+00:00"),
        ]
        with patch("services.news._classify_duplicate_groups", AsyncMock(return_value=[])):
            merged = _run(news._dedup(articles))

        assert len(merged) == 2
        assert all(a["also_covered_by"] == [] for a in merged)

    def test_falls_back_gracefully_when_classifier_raises(self):
        articles = [
            _mk_article("motor1", "Motor1", "A", "2026-08-14T16:00:00+00:00"),
            _mk_article("thedrive", "The Drive", "B", "2026-08-14T12:00:00+00:00"),
        ]
        with patch("services.news._classify_duplicate_groups", AsyncMock(side_effect=RuntimeError("quota exceeded"))):
            merged = _run(news._dedup(articles))

        assert len(merged) == 2
        assert all(a["also_covered_by"] == [] for a in merged)

    def test_single_article_skips_classifier_call(self):
        classifier = AsyncMock(return_value=[])
        articles = [_mk_article("motor1", "Motor1", "Solo story", "2026-08-14T16:00:00+00:00")]

        with patch("services.news._classify_duplicate_groups", classifier):
            merged = _run(news._dedup(articles))

        classifier.assert_not_called()
        assert merged[0]["also_covered_by"] == []

    def test_canonical_prefers_earliest_dated_article_in_group(self):
        articles = [
            _mk_article("motor1", "Motor1", "A", "2026-08-14T18:00:00+00:00"),
            _mk_article("thedrive", "The Drive", "A", "2026-08-14T09:00:00+00:00"),
            _mk_article("caranddriver", "Car and Driver", "A", "2026-08-14T12:00:00+00:00"),
        ]
        with patch("services.news._classify_duplicate_groups", AsyncMock(return_value=[[0, 1, 2]])):
            merged = _run(news._dedup(articles))

        assert len(merged) == 1
        assert merged[0]["source_id"] == "thedrive"
        assert {o["source_id"] for o in merged[0]["also_covered_by"]} == {"motor1", "caranddriver"}


class TestClassifyDuplicateGroupsParsing:
    """Direct tests of the classifier's response-parsing robustness, mocking
    services.news.generate_text (not the classifier itself) so malformed/
    adversarial model output can't corrupt the merge step downstream."""

    def test_parses_valid_groups(self):
        articles = [_mk_article("s", title=str(i)) for i in range(4)]
        fake = AsyncMock(return_value=json.dumps({"groups": [[0, 2]]}))
        with patch("services.news.generate_text", fake):
            groups = _run(news._classify_duplicate_groups(articles))
        assert groups == [[0, 2]]

    def test_drops_singleton_groups(self):
        articles = [_mk_article("s", title=str(i)) for i in range(3)]
        fake = AsyncMock(return_value=json.dumps({"groups": [[0], [1, 2]]}))
        with patch("services.news.generate_text", fake):
            groups = _run(news._classify_duplicate_groups(articles))
        assert groups == [[1, 2]]

    def test_drops_out_of_range_indices(self):
        articles = [_mk_article("s", title=str(i)) for i in range(2)]
        fake = AsyncMock(return_value=json.dumps({"groups": [[0, 1, 5]]}))
        with patch("services.news.generate_text", fake):
            groups = _run(news._classify_duplicate_groups(articles))
        assert groups == [[0, 1]]

    def test_drops_indices_reused_across_groups(self):
        articles = [_mk_article("s", title=str(i)) for i in range(3)]
        fake = AsyncMock(return_value=json.dumps({"groups": [[0, 1], [1, 2]]}))
        with patch("services.news.generate_text", fake):
            groups = _run(news._classify_duplicate_groups(articles))
        assert groups == [[0, 1]]

    def test_empty_groups_response(self):
        articles = [_mk_article("s", title=str(i)) for i in range(2)]
        fake = AsyncMock(return_value=json.dumps({"groups": []}))
        with patch("services.news.generate_text", fake):
            groups = _run(news._classify_duplicate_groups(articles))
        assert groups == []


async def _clear_news_cache():
    # cache_mod.invalidate() only clears the in-process fallback store — when
    # REDIS_URL is set (as in this dev env) a real cached value from an earlier
    # request would otherwise make get_news_feed() return before the mocked
    # factory is ever invoked. Also keeps both calls on the SAME event loop
    # (a fresh asyncio.run() per call breaks the lazily-cached async Redis
    # client, which is bound to the loop that first created it).
    # Each test method runs under its own asyncio.run() (a fresh event loop); the
    # module-level async Redis client is bound to whichever loop first created it,
    # so drop it FIRST to force a rebuild on the current loop and avoid an
    # "Event loop is closed" error when a later test reuses the stale client.
    cache_mod._redis = None
    cache_mod._redis_failed = False
    r = cache_mod._get_redis()
    if r is not None:
        await r.delete("news:feed")
        await r.delete("news:feed:stale")
        await r.delete("news:refreshing")
    cache_mod.invalidate("news:feed")
    cache_mod.invalidate("news:feed:stale")
    cache_mod.invalidate("news:refreshing")


class TestCaching:
    def test_fresh_cache_hit_returns_without_rebuilding(self):
        # Under serve-stale-while-revalidate, get_news_feed() never builds in
        # request: a FRESH cache hit is returned directly and does NOT trigger a
        # background rebuild (the old model that called _fetch_and_merge in-request
        # was removed because that cold build could exceed the edge timeout).
        async def scenario():
            await _clear_news_cache()
            await cache_mod.cache_set("news:feed", news.CACHE_TTL, [{"id": "x", "title": "t"}])
            fake_merge = AsyncMock(return_value=[{"id": "y", "title": "other"}])
            with patch("services.news._fetch_and_merge", fake_merge):
                result = await news.get_news_feed()
            assert result == [{"id": "x", "title": "t"}]  # served from the fresh cache
            fake_merge.assert_not_called()                 # no rebuild on a fresh hit
            await _clear_news_cache()

        _run(scenario())


class TestNewsEndpointSmoke:
    def test_news_endpoint_returns_articles_list(self):
        r = requests.get(f"{BASE_URL}/api/news", timeout=30)
        assert r.status_code == 200, r.text
        body = r.json()
        assert isinstance(body.get("articles"), list)
        if body["articles"]:
            article = body["articles"][0]
            for field in ("id", "title", "link", "source", "source_id", "published_at", "vehicle_type"):
                assert field in article

    def test_vehicle_type_filter(self):
        r = requests.get(f"{BASE_URL}/api/news", params={"vehicle_type": "Car"}, timeout=30)
        assert r.status_code == 200, r.text
        articles = r.json()["articles"]
        assert all(a["vehicle_type"] == "Car" for a in articles)
