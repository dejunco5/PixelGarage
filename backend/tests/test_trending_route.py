"""
Trending-route + owner-notification tests (iter52).

Covers:
- GET /api/routes/trending viewer-aware isolation:
    * Guest/demo   -> persona-owned route only
    * Real user    -> real (non-persona) route (or null)
- Response schema: id, name, distance_km, user_name, lat, lng, path, reactions, this_week
- Notifications regression: GET /api/notifications, mark-all-read, clear-all, count
"""
import os
import uuid
import pytest
import requests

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


# ------------------- trending endpoint -------------------
class TestTrendingRoute:
    def test_guest_receives_persona_route(self, guest_session):
        r = guest_session.get(f"{BASE_URL}/api/routes/trending")
        assert r.status_code == 200
        route = r.json().get("route")
        assert route is not None, "guest expected at least one persona-owned trending route"
        # persona routes are seeded with user_id starting with 'persona_'
        assert str(route.get("user_id", "")).startswith("persona_"), \
            f"guest must receive a persona-owned route, got user_id={route.get('user_id')!r}"
        # schema
        for key in ("id", "name", "distance_km", "user_name",
                    "lat", "lng", "path", "reactions", "this_week"):
            assert key in route, f"missing key {key!r} in trending route payload"
        assert isinstance(route["path"], list) and len(route["path"]) > 0
        assert isinstance(route["reactions"], int)
        assert isinstance(route["this_week"], bool)

    def test_real_user_never_receives_persona_route(self, demo_session):
        r = demo_session.get(f"{BASE_URL}/api/routes/trending")
        assert r.status_code == 200
        route = r.json().get("route")
        # real users may legitimately get null if there is no public real route
        # but they must NEVER get a persona-owned route
        if route is not None:
            uid = str(route.get("user_id", ""))
            assert not uid.startswith("persona_"), \
                f"real user leaked persona data via /routes/trending: user_id={uid!r}"
            assert not uid.startswith("guest_"), \
                f"real user leaked guest data via /routes/trending: user_id={uid!r}"
            for key in ("id", "name", "distance_km", "user_name",
                        "lat", "lng", "path", "reactions", "this_week"):
                assert key in route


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
        # seed at least one unread notification for the demo user so mark-all
        # has something to act on (idempotent via dedupe_key).
        seed_id = f"pytest_iter52_{uuid.uuid4().hex[:8]}"
        # Insert via a supported channel: we can't POST directly to notifications,
        # so we rely on whatever notifications the user already has. Endpoint must
        # still respond 200 even if the inbox is empty.
        r = demo_session.post(f"{BASE_URL}/api/notifications/read-all")
        assert r.status_code == 200
        cnt = demo_session.get(f"{BASE_URL}/api/notifications/count").json()
        assert cnt["unread"] == 0

    def test_notification_type_filter_trending(self, demo_session):
        # Regression: type filter should accept 'trending' and return a valid shape.
        r = demo_session.get(f"{BASE_URL}/api/notifications",
                             params={"limit": 20, "type": "trending"})
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        # every returned item, if any, must be of type 'trending'
        for it in data["items"]:
            assert it.get("type") == "trending"

    def test_clear_all_isolated_user(self, base_url):
        """Register a fresh user, then verify clear-all works."""
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        email = f"test_iter52_{uuid.uuid4().hex[:10]}@pixelgarage.io"
        reg = s.post(f"{base_url}/api/auth/register",
                     json={"email": email, "password": "Test1234!", "name": "TEST iter52"})
        assert reg.status_code == 200
        r = s.delete(f"{base_url}/api/notifications")
        assert r.status_code == 200
        data = s.get(f"{base_url}/api/notifications").json()
        assert data["total"] == 0
        assert data["unread"] == 0


# Explicit base_url fixture (conftest also provides one; keep local for clarity).
@pytest.fixture(scope="module")
def base_url():
    return BASE_URL
