"""Backend tests for the admin news-source management CRUD (routes/admin_news.py).

Hits the live running server via `requests` (like test_admin_system_panel.py)
rather than driving services/news.py in-process — db.news_sources is shared
global state, and CRUD/reorder here should exercise the real HTTP + cache-
invalidation path end to end, not just the Mongo write.
"""
import os
import time
import uuid

import pytest
import requests

from conftest import register_and_verify, login_session, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
ADMIN_PASSWORD = "Tr0ub4dour&Spark"


@pytest.fixture(scope="module")
def admin_email():
    return f"qa_news_admin_{uuid.uuid4().hex[:8]}@example.com"


@pytest.fixture(scope="module")
def admin_session(admin_email):
    register_and_verify(admin_email, password=ADMIN_PASSWORD, name="QA News Admin")

    async def _promote():
        from motor.motor_asyncio import AsyncIOMotorClient
        from conftest import MONGO_URL, DB_NAME
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].users.update_one({"email": admin_email}, {"$set": {"is_admin": True}})
        finally:
            c.close()
    _run(_promote())

    s = login_session(admin_email, password=ADMIN_PASSWORD)
    yield s
    _run(_cleanup_user(admin_email))


@pytest.fixture(scope="module")
def anon_session():
    return requests.Session()


@pytest.fixture()
def test_source(admin_session):
    """A throwaway source, created via the real API and always deleted after —
    keeps CRUD/reorder tests from permanently mutating the shared, admin-
    seeded default source list."""
    name = f"QA Test Source {uuid.uuid4().hex[:6]}"
    r = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                            json={"name": name, "url": "https://qa-test-source.example/feed"}, timeout=15)
    assert r.status_code == 200, r.text
    doc = r.json()
    yield doc
    admin_session.post(f"{BASE_URL}/api/admin/news-sources/{doc['id']}/delete", timeout=15)


class TestAdminNewsSourcesProtection:
    def test_list_requires_auth(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/admin/news-sources", timeout=10)
        assert r.status_code in (401, 403)

    def test_create_requires_admin(self, anon_session):
        r = anon_session.post(f"{BASE_URL}/api/admin/news-sources",
                               json={"name": "X", "url": "https://x.example/feed"}, timeout=10)
        assert r.status_code in (401, 403)


class TestAdminNewsSourcesCrud:
    def test_list_includes_seeded_defaults(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/admin/news-sources", timeout=15)
        assert r.status_code == 200, r.text
        ids = {s["id"] for s in r.json()}
        assert {"motor1", "thedrive", "caranddriver", "insideevs", "carscoops"} <= ids

    def test_create_assigns_slug_id_and_next_sort_order(self, admin_session):
        existing = admin_session.get(f"{BASE_URL}/api/admin/news-sources", timeout=15).json()
        max_order = max((s["sort_order"] for s in existing), default=-1)

        r = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                                json={"name": "QA Weird Name!!", "url": "https://qa-weird.example/feed"},
                                timeout=15)
        assert r.status_code == 200, r.text
        doc = r.json()
        try:
            assert doc["id"] == "qa-weird-name"
            assert doc["sort_order"] == max_order + 1
            assert doc["enabled"] is True
        finally:
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{doc['id']}/delete", timeout=15)

    def test_create_generates_unique_id_on_name_collision(self, admin_session):
        r1 = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                                 json={"name": "QA Dup", "url": "https://qa-dup-1.example/feed"}, timeout=15)
        r2 = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                                 json={"name": "QA Dup", "url": "https://qa-dup-2.example/feed"}, timeout=15)
        assert r1.status_code == 200 and r2.status_code == 200
        id1, id2 = r1.json()["id"], r2.json()["id"]
        try:
            assert id1 != id2
        finally:
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{id1}/delete", timeout=15)
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{id2}/delete", timeout=15)

    def test_create_rejects_javascript_url(self, admin_session):
        r = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                                json={"name": "QA Bad URL", "url": "javascript:alert(1)"}, timeout=15)
        assert r.status_code == 422, r.text

    def test_create_rejects_unrecognized_vehicle_type(self, admin_session):
        r = admin_session.post(
            f"{BASE_URL}/api/admin/news-sources",
            json={"name": "QA Bad Type", "url": "https://qa-bad-type.example/feed", "vehicle_type": "Spaceship"},
            timeout=15,
        )
        assert r.status_code == 422, r.text

    def test_create_defaults_vehicle_type_to_car(self, admin_session):
        r = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                                json={"name": "QA Default Type", "url": "https://qa-default-type.example/feed"},
                                timeout=15)
        assert r.status_code == 200, r.text
        doc = r.json()
        try:
            assert doc["vehicle_type"] == "Car"
        finally:
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{doc['id']}/delete", timeout=15)

    def test_create_accepts_explicit_vehicle_type(self, admin_session):
        r = admin_session.post(
            f"{BASE_URL}/api/admin/news-sources",
            json={"name": "QA Moto Type", "url": "https://qa-moto-type.example/feed", "vehicle_type": "Motorcycle"},
            timeout=15,
        )
        assert r.status_code == 200, r.text
        doc = r.json()
        try:
            assert doc["vehicle_type"] == "Motorcycle"
        finally:
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{doc['id']}/delete", timeout=15)

    def test_update_changes_name_and_url(self, admin_session, test_source):
        r = admin_session.post(f"{BASE_URL}/api/admin/news-sources/{test_source['id']}",
                                json={"name": "Renamed", "url": "https://renamed.example/feed"}, timeout=15)
        assert r.status_code == 200, r.text
        doc = r.json()
        assert doc["name"] == "Renamed"
        assert doc["url"] == "https://renamed.example/feed"

    def test_update_unknown_source_404s(self, admin_session):
        r = admin_session.post(f"{BASE_URL}/api/admin/news-sources/does-not-exist",
                                json={"name": "XX"}, timeout=15)
        assert r.status_code == 404

    def test_delete_removes_source(self, admin_session):
        name = f"QA Delete Me {uuid.uuid4().hex[:6]}"
        created = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                                      json={"name": name, "url": "https://qa-delete.example/feed"},
                                      timeout=15).json()

        r = admin_session.post(f"{BASE_URL}/api/admin/news-sources/{created['id']}/delete", timeout=15)
        assert r.status_code == 200, r.text

        listing = admin_session.get(f"{BASE_URL}/api/admin/news-sources", timeout=15).json()
        assert created["id"] not in {s["id"] for s in listing}

    def test_delete_unknown_source_404s(self, admin_session):
        r = admin_session.post(f"{BASE_URL}/api/admin/news-sources/does-not-exist/delete", timeout=15)
        assert r.status_code == 404

    def test_reorder_persists_new_sort_order(self, admin_session):
        a = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                                json={"name": f"QA Reorder A {uuid.uuid4().hex[:6]}",
                                      "url": "https://qa-reorder-a.example/feed"}, timeout=15).json()
        b = admin_session.post(f"{BASE_URL}/api/admin/news-sources",
                                json={"name": f"QA Reorder B {uuid.uuid4().hex[:6]}",
                                      "url": "https://qa-reorder-b.example/feed"}, timeout=15).json()
        try:
            r = admin_session.post(f"{BASE_URL}/api/admin/news-sources/reorder",
                                    json={"order": [b["id"], a["id"]]}, timeout=15)
            assert r.status_code == 200, r.text

            listing = {s["id"]: s["sort_order"] for s in
                       admin_session.get(f"{BASE_URL}/api/admin/news-sources", timeout=15).json()}
            assert listing[b["id"]] < listing[a["id"]]
        finally:
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{a['id']}/delete", timeout=15)
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{b['id']}/delete", timeout=15)


class TestAdminNewsSourcesCacheInvalidation:
    def test_new_source_articles_appear_without_waiting_for_ttl(self, admin_session):
        """The single most important check: an admin mutation must invalidate
        the 30-min news:feed cache immediately, not leave the feed stale.

        Uses a distinct real feed URL (not one of the configured sources) —
        pointing this at a URL already used by another source would make the
        LLM dedup step correctly fold its articles into that other source's
        canonical entry (verified directly: same feed content, same/near
        timestamps, so it loses the earliest-published_at tie-break), which
        would make a "top-level source_id only" assertion falsely fail. Check
        both placements so this test verifies cache invalidation specifically,
        not dedup behavior.

        Tagged vehicle_type="Recreation" (a real type, just not what this
        particular feed's content is actually about — harmless for a
        throwaway source deleted at the end of the test) rather than left to
        default to "Car": Car alone has 11 configured sources producing
        ~95-100 articles even after MAX_ARTICLES_PER_TYPE was raised from 60
        to 150, so a 12th Car-tagged source's freshness has to win a real
        content-competition race against that whole pool — which flaked in
        the test runner (confirmed root cause: motorauthority.com's feed proxies through
        Feedburner serving pubDates over a year stale, guaranteeing it lost
        that race) and, it turned out, still flaked locally afterward even
        pointed at a fresh, non-redirected feed (Autoweek) purely from
        Car's now-saturated cap. Recreation has only 2 configured sources
        (comfortably under any cap), so a 3rd source's content is
        deterministically included regardless of exact publish timing —
        this test verifies cache invalidation, not a source's ability to
        out-rank 11 competitors."""
        name = f"QA Live Source {uuid.uuid4().hex[:6]}"
        created = admin_session.post(
            f"{BASE_URL}/api/admin/news-sources",
            # Reserved .example host: the test backend serves it a canned feed (no live network).
            json={"name": name, "url": "https://qa-live-source.example/rss", "vehicle_type": "Recreation"},
            timeout=15,
        ).json()
        try:
            # Under serve-stale-while-revalidate, an admin mutation clears the
            # FRESH cache and kicks off a BACKGROUND rebuild (it no longer blocks
            # a request on the full build). The stale copy keeps serving meanwhile,
            # so the new source appears once the async rebuild finishes (~35-45s:
            # 34 feeds + LLM dedup) rather than on the very next request. Poll for it.
            deadline = time.time() + 120
            appeared = False
            while time.time() < deadline:
                r = requests.get(f"{BASE_URL}/api/news", timeout=30)
                assert r.status_code == 200, r.text
                articles = r.json()["articles"]
                top_level = {a["source_id"] for a in articles}
                also_covered = {x["source_id"] for a in articles for x in a.get("also_covered_by", [])}
                if created["id"] in top_level or created["id"] in also_covered:
                    appeared = True
                    break
                time.sleep(5)
            assert appeared, (
                "newly-added source's articles should appear after the background "
                "refresh completes (well before the 30-minute cache TTL), without "
                "waiting for the TTL to expire"
            )
        finally:
            admin_session.post(f"{BASE_URL}/api/admin/news-sources/{created['id']}/delete", timeout=15)
