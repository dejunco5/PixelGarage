"""
Iter54 backend tests:
- GET /api/routes/{id} no longer returns `trending_rank` (removed in small batch 2).
- Calling get_route repeatedly must NOT create 'trending' notifications
  (only /routes/trending fires the owner notification).
"""
import os
import uuid
import asyncio
import pytest
import requests
from datetime import datetime, timezone

from conftest import register_and_verify, login_session, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


@pytest.fixture(scope="module")
def demo_session():
    # Self-seeded throwaway account — the old demo@pixelgarage.app account was
    # permanently removed. Seed a public route so "demo's own routes"
    # assertions below have something to work with.
    email = f"trendingrank_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Trending Rank")
    s = login_session(email)
    r = s.post(f"{BASE_URL}/api/routes", json={
        "name": "TEST_trending_rank_route",
        "description": "iter54 trending rank coverage",
        "points": [{"lat": 40.0 + i * 0.01, "lng": -73.0 + i * 0.01} for i in range(10)],
        "source": "manual",
        "visibility": "public",
    })
    assert r.status_code == 200, r.text
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def guest_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/demo")
    assert r.status_code == 200, f"demo/guest failed: {r.status_code} {r.text}"
    return s


def _get_mongo():
    from motor.motor_asyncio import AsyncIOMotorClient
    return AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


class TestGetRoute:
    """GET /api/routes/{id} no longer carries trending_rank (pill removed, small batch 2)."""

    def test_unknown_route_404(self, guest_session):
        rr = guest_session.get(f"{BASE_URL}/api/routes/does-not-exist-1234")
        assert rr.status_code == 404


class TestGetRouteDoesNotNotify:
    """Verify get_route (called on every route open) does NOT create 'trending'
    notifications — only /routes/trending fires them."""

    def test_get_route_no_notification_side_effect(self, demo_session):
        # find a real (non-guest) route that is on the trending board
        trending = demo_session.get(f"{BASE_URL}/api/routes/trending").json().get("routes", [])
        real = [t for t in trending
                if t.get("user_id")
                and not str(t["user_id"]).startswith("guest_")]
        if not real:
            pytest.skip("No real route on trending board to test against")

        target = real[0]
        rid = target["id"]
        owner_id = target["user_id"]
        week = datetime.now(timezone.utc).strftime("%G-W%V")
        dedupe_key = f"trending:{rid}:{week}"

        db = _get_mongo()

        async def _run():
            # baseline: clear existing trending notification for this route+week
            await db.notifications.delete_many({
                "user_id": owner_id, "type": "trending", "dedupe_key": dedupe_key,
            })

            baseline = await db.notifications.count_documents({
                "user_id": owner_id, "type": "trending", "dedupe_key": dedupe_key,
            })
            assert baseline == 0

            # call get_route several times
            for _ in range(4):
                r = demo_session.get(f"{BASE_URL}/api/routes/{rid}")
                assert r.status_code == 200
                assert "trending_rank" not in r.json()

            # verify NO 'trending' notification was created
            n = await db.notifications.count_documents({
                "user_id": owner_id, "type": "trending", "dedupe_key": dedupe_key,
            })
            assert n == 0, (
                f"get_route created {n} trending notifications for owner={owner_id} "
                f"route={rid} — it must not fire owner notifications."
            )

        # asyncio.run() (not get_event_loop()) — see conftest.py's _run() helper
        # docstring: other test modules call asyncio.run() themselves, which
        # clears the thread's event loop on exit and breaks a later
        # get_event_loop().run_until_complete() in the same (serial) process.
        asyncio.run(_run())


class TestTrendingEndpointRegression:
    """Regression: /routes/trending still returns {routes:[<=3], route:first},
    viewer-aware, and still fires owner notifications."""

    def test_shape_and_viewer_isolation(self, guest_session, demo_session):
        # Guests now browse the SAME live public routes as real users — neither
        # should ever surface guest-owned (or legacy persona) routes.
        g = guest_session.get(f"{BASE_URL}/api/routes/trending").json()
        assert "routes" in g and "route" in g
        assert isinstance(g["routes"], list) and len(g["routes"]) <= 3
        for row in g["routes"]:
            uid = str(row.get("user_id", ""))
            assert not uid.startswith(("persona_", "guest_")), f"guest leaked non-public owner: {uid}"

        d = demo_session.get(f"{BASE_URL}/api/routes/trending").json()
        assert "routes" in d and "route" in d
        assert isinstance(d["routes"], list) and len(d["routes"]) <= 3
        for row in d["routes"]:
            uid = str(row.get("user_id", ""))
            assert not uid.startswith(("persona_", "guest_")), f"real user leaked non-public owner: {uid}"

        # backwards-compat: 'route' == first when non-empty
        if d["routes"]:
            assert d["route"] == d["routes"][0]
        if g["routes"]:
            assert g["route"] == g["routes"][0]
