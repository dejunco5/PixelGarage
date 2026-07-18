"""
Trending-route + owner-notification tests (iter53).

Covers:
- GET /api/routes/trending viewer-aware isolation:
    * Guest/demo   -> persona-owned routes only
    * Real user    -> real (non-persona) routes only (or empty)
- NEW top-3 shape: response is {routes:[...up to 3, sorted by reactions desc], route: <first|null>}
- Response schema per row: id, name, distance_km, user_name, lat, lng, path, reactions, this_week
- Notifications regression: GET /api/notifications, count, mark-all-read, type filter, clear-all
- NEW owner-notification top-3 fires for EACH real owner in the top 3 with dedupe_key
  'trending:{route_id}:{ISO-week}' and does NOT duplicate on re-hit.
"""
import os
import uuid
import asyncio
import pytest
import requests
from datetime import datetime, timezone

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
DEMO_EMAIL = "demo@pixelgarage.app"
DEMO_PASSWORD = "Demo1234!"


# ------------------- sessions -------------------
@pytest.fixture(scope="module")
def demo_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert r.status_code == 200, f"demo login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def guest_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/demo")
    assert r.status_code == 200, f"demo/guest login failed: {r.status_code} {r.text}"
    return s


# ------------------- trending endpoint - top-3 shape -------------------
class TestTrendingRouteTop3:
    def test_guest_receives_only_persona_routes(self, guest_session):
        r = guest_session.get(f"{BASE_URL}/api/routes/trending")
        assert r.status_code == 200
        data = r.json()
        assert "routes" in data, "response must have 'routes' list"
        assert "route" in data, "response must retain 'route' (first or null) for backwards-compat"
        routes = data["routes"]
        assert isinstance(routes, list)
        assert len(routes) <= 3, f"top-3 should have <=3 rows, got {len(routes)}"
        assert len(routes) > 0, "guest expected at least one persona-owned trending route"
        # backwards-compat: 'route' is first row
        assert data["route"] == routes[0]

        # All rows persona-owned
        for row in routes:
            uid = str(row.get("user_id", ""))
            assert uid.startswith("persona_"), \
                f"guest must receive only persona-owned routes, got user_id={uid!r}"

        # Sorted by reactions desc
        reactions = [row["reactions"] for row in routes]
        assert reactions == sorted(reactions, reverse=True), \
            f"routes not sorted by reactions desc: {reactions}"

        # Schema per row
        for row in routes:
            for key in ("id", "name", "distance_km", "user_name",
                        "lat", "lng", "path", "reactions", "this_week"):
                assert key in row, f"missing key {key!r} in trending route payload"
            assert isinstance(row["path"], list) and len(row["path"]) > 0
            assert isinstance(row["reactions"], int)
            assert isinstance(row["this_week"], bool)

    def test_real_user_never_receives_persona_route(self, demo_session):
        r = demo_session.get(f"{BASE_URL}/api/routes/trending")
        assert r.status_code == 200
        data = r.json()
        assert "routes" in data and "route" in data
        routes = data["routes"]
        assert isinstance(routes, list)
        assert len(routes) <= 3

        # real user may get 0..3 rows, but NEVER persona or guest
        for row in routes:
            uid = str(row.get("user_id", ""))
            assert not uid.startswith("persona_"), \
                f"real user leaked persona data: user_id={uid!r}"
            assert not uid.startswith("guest_"), \
                f"real user leaked guest data: user_id={uid!r}"

        # backwards compat
        if routes:
            assert data["route"] == routes[0]
        else:
            assert data["route"] is None

        # sort order
        reactions = [row["reactions"] for row in routes]
        assert reactions == sorted(reactions, reverse=True)


# ------------------- owner notification for top-3 -------------------
class TestOwnerNotificationTop3:
    """Verify GET /routes/trending creates a `trending` notification for EACH
    real (non-persona, non-guest) owner in the top 3, with dedupe."""

    @pytest.fixture(autouse=True)
    def _clean_before(self, demo_session):
        # Fetch the current top-3 to identify owners we'll clean.
        r = demo_session.get(f"{BASE_URL}/api/routes/trending")
        assert r.status_code == 200
        self.routes = r.json().get("routes", [])
        yield

    def _get_mongo(self):
        from motor.motor_asyncio import AsyncIOMotorClient
        mongo_url = os.environ["MONGO_URL"]
        db_name = os.environ["DB_NAME"]
        client = AsyncIOMotorClient(mongo_url)
        return client[db_name]

    def test_notification_fires_for_each_top_owner(self, demo_session):
        if not self.routes:
            pytest.skip("no real trending routes to notify against")

        db = self._get_mongo()

        async def _run():
            # figure out the ISO-week bucket used by the endpoint
            week = datetime.now(timezone.utc).strftime("%G-W%V")

            # collect distinct real owner_ids from the top-3
            owners = []
            for row in self.routes:
                uid = row.get("user_id")
                if uid and not str(uid).startswith(("persona_", "guest_")):
                    if uid not in owners:
                        owners.append((uid, row["id"]))

            if not owners:
                pytest.skip("no real (non-persona) owners in top-3")

            # delete any existing trending notifications for those owners+routes
            for uid, rid in owners:
                await db.notifications.delete_many({
                    "user_id": uid, "type": "trending",
                    "dedupe_key": f"trending:{rid}:{week}",
                })

            # trigger the endpoint (should re-notify)
            r = demo_session.get(f"{BASE_URL}/api/routes/trending")
            assert r.status_code == 200

            # verify each real owner has exactly one notification for that route
            for uid, rid in owners:
                n = await db.notifications.count_documents({
                    "user_id": uid, "type": "trending",
                    "dedupe_key": f"trending:{rid}:{week}",
                })
                assert n == 1, \
                    f"expected 1 trending notification for user={uid} route={rid}, got {n}"

            # re-hit endpoint: no duplicates
            r2 = demo_session.get(f"{BASE_URL}/api/routes/trending")
            assert r2.status_code == 200
            for uid, rid in owners:
                n = await db.notifications.count_documents({
                    "user_id": uid, "type": "trending",
                    "dedupe_key": f"trending:{rid}:{week}",
                })
                assert n == 1, \
                    f"dedupe failed: user={uid} route={rid} has {n} trending notifications"

            return owners

        owners = asyncio.get_event_loop().run_until_complete(_run())
        assert len(owners) >= 1


# ------------------- notifications regression -------------------
class TestNotificationsRegression:
    def test_list_notifications(self, demo_session):
        r = demo_session.get(f"{BASE_URL}/api/notifications", params={"limit": 20})
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        assert "unread" in data
        assert "total" in data
        assert isinstance(data["items"], list)
        assert isinstance(data["unread"], int)
        assert isinstance(data["total"], int)

    def test_count(self, demo_session):
        r = demo_session.get(f"{BASE_URL}/api/notifications/count")
        assert r.status_code == 200
        data = r.json()
        assert "unread" in data
        assert isinstance(data["unread"], int)
        assert "by_type" in data
        assert isinstance(data["by_type"], dict)

    def test_mark_all_read_and_verify(self, demo_session):
        r = demo_session.post(f"{BASE_URL}/api/notifications/read-all")
        assert r.status_code == 200
        cnt = demo_session.get(f"{BASE_URL}/api/notifications/count").json()
        assert cnt["unread"] == 0

    def test_notification_type_filter_trending(self, demo_session):
        r = demo_session.get(f"{BASE_URL}/api/notifications",
                             params={"limit": 20, "type": "trending"})
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        for it in data["items"]:
            assert it.get("type") == "trending"

    def test_clear_all_isolated_user(self):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        email = f"test_iter53_{uuid.uuid4().hex[:10]}@pixelgarage.io"
        reg = s.post(f"{BASE_URL}/api/auth/register",
                     json={"email": email, "password": "Test1234!",
                           "name": "TEST iter53"})
        assert reg.status_code == 200
        r = s.delete(f"{BASE_URL}/api/notifications")
        assert r.status_code == 200
        data = s.get(f"{BASE_URL}/api/notifications").json()
        assert data["total"] == 0
        assert data["unread"] == 0
