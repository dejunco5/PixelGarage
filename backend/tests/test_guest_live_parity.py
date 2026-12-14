"""Backend tests: guest/demo mode is a READ-ONLY view of LIVE community data.

This suite proves:
  1. A guest session and the real signed-in demo user see the SAME public
     route and event (no persona-gating, no cloned personas).
  2. Guests are NOT persona-gated on /events, /events/map, /feed, /map/points,
     /routes/feed, /map/routes.
  3. The dummy scan endpoint /demo/recognize still works for guests.
  4. Read-only enforcement: guest writes return 403 {code:"demo_readonly"} for
     the specific endpoints called out in the request.
  5. Real-user regression: real user writes are NOT intercepted.

The test creates ONE route and ONE event as the real demo user, verifies guest
parity, then DELETES both so the live app is left untouched.
"""
import os
import uuid
from datetime import datetime, timezone, timedelta

import pytest
import requests

from conftest import register_and_verify, login_session, _run, _cleanup_user

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"


# ---------- session helpers ----------
def _guest_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/demo", timeout=30)
    assert r.status_code == 200, f"guest auth failed: {r.status_code} {r.text[:300]}"
    return s, r.json()


def _real_session():
    # Self-seeded throwaway account — the old demo@pixelgarage.app account was
    # permanently removed.
    email = f"guestparity_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Guest Parity")
    s = login_session(email)
    return s, {"email": email, "user_id": s.user_id}


# ---------- shared fixture: create route+event as real user, delete after ----------
@pytest.fixture(scope="module")
def seeded_live_data():
    """Create a PUBLIC route and an upcoming event as the real demo user; yield
    ids + real/guest sessions; cleanup at teardown."""
    real, real_me = _real_session()
    guest, guest_me = _guest_session()

    start_at = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()

    route_payload = {
        "name": "TEST_GuestParity Route",
        "source": "manual",
        "visibility": "public",
        "points": [
            {"lat": 40.0, "lng": -74.0},
            {"lat": 40.01, "lng": -74.01},
            {"lat": 40.02, "lng": -74.005},
        ],
        "tags": ["scenic"],
    }
    rr = real.post(f"{API}/routes", json=route_payload, timeout=30)
    assert rr.status_code == 200, f"route create failed: {rr.status_code} {rr.text[:400]}"
    route_id = rr.json()["id"]

    event_payload = {
        "title": "TEST_GuestParity Meet",
        "type": "Meet",
        "location": {"name": "TEST Meet Spot", "lat": 40.0, "lng": -74.0, "address": "1 Test Street, Testville"},
        "start_at": start_at,
    }
    er = real.post(f"{API}/events", json=event_payload, timeout=30)
    assert er.status_code == 200, f"event create failed: {er.status_code} {er.text[:400]}"
    event_id = er.json()["id"]

    yield {
        "real": real,
        "real_me": real_me,
        "guest": guest,
        "guest_me": guest_me,
        "route_id": route_id,
        "event_id": event_id,
    }

    # ---- cleanup ----
    try:
        real.delete(f"{API}/routes/{route_id}", timeout=20)
    except Exception as e:
        print(f"route cleanup error: {e}")
    try:
        real.delete(f"{API}/events/{event_id}", timeout=20)
    except Exception as e:
        print(f"event cleanup error: {e}")
    _run(_cleanup_user(real_me["email"]))


# ---------- 1. Auth sanity ----------
class TestSessionsSanity:
    def test_guest_marked_is_guest(self, seeded_live_data):
        me = seeded_live_data["guest"].get(f"{API}/auth/me").json()
        assert me.get("is_guest") is True
        assert me.get("user_id", "").startswith("guest_")

    def test_real_not_guest(self, seeded_live_data):
        me = seeded_live_data["real"].get(f"{API}/auth/me").json()
        assert me.get("is_guest") is not True
        assert (me.get("email") or "").lower() == seeded_live_data["real_me"]["email"]


# ---------- 2. Route parity ----------
class TestGuestRouteParity:
    def _ids(self, resp):
        data = resp.json()
        if isinstance(data, dict) and "items" in data:
            data = data["items"]
        return {(d.get("id") or d.get("route_id")) for d in data if isinstance(d, dict)}

    def test_routes_feed_shows_created_route_for_both(self, seeded_live_data):
        route_id = seeded_live_data["route_id"]

        rg = seeded_live_data["guest"].get(f"{API}/routes/feed", params={"limit": 50})
        rr = seeded_live_data["real"].get(f"{API}/routes/feed", params={"limit": 50})
        assert rg.status_code == 200, rg.text[:300]
        assert rr.status_code == 200, rr.text[:300]

        guest_ids = self._ids(rg)
        real_ids = self._ids(rr)
        assert route_id in guest_ids, f"guest /routes/feed missing route {route_id}: {list(guest_ids)[:5]}"
        assert route_id in real_ids, f"real /routes/feed missing route {route_id}"

    def test_map_routes_shows_created_route_for_both(self, seeded_live_data):
        route_id = seeded_live_data["route_id"]
        rg = seeded_live_data["guest"].get(f"{API}/map/routes")
        rr = seeded_live_data["real"].get(f"{API}/map/routes")
        assert rg.status_code == 200, rg.text[:300]
        assert rr.status_code == 200, rr.text[:300]
        guest_ids = {d["id"] for d in rg.json() if isinstance(d, dict) and d.get("id")}
        real_ids = {d["id"] for d in rr.json() if isinstance(d, dict) and d.get("id")}
        assert route_id in guest_ids, f"guest /map/routes missing route (persona-gated?): got {len(guest_ids)} items"
        assert route_id in real_ids
        # And guest should see AT LEAST every route the real user sees (identical
        # live data — guest may see the same or a superset in edge cases, never less).
        missing = real_ids - guest_ids
        assert not missing, f"guest missing routes real user sees: {missing}"


# ---------- 3. Event parity ----------
class TestGuestEventParity:
    def _event_ids(self, resp):
        d = resp.json()
        items = d["events"] if isinstance(d, dict) and "events" in d else d
        return {e.get("id") for e in items if isinstance(e, dict)}

    def test_events_list_shows_created_event_for_both(self, seeded_live_data):
        event_id = seeded_live_data["event_id"]
        rg = seeded_live_data["guest"].get(f"{API}/events", params={"scope": "upcoming", "limit": 100})
        rr = seeded_live_data["real"].get(f"{API}/events", params={"scope": "upcoming", "limit": 100})
        assert rg.status_code == 200, rg.text[:300]
        assert rr.status_code == 200, rr.text[:300]
        assert event_id in self._event_ids(rg), "guest /events missing created event"
        assert event_id in self._event_ids(rr), "real /events missing created event"

    def test_events_map_shows_created_event_for_both(self, seeded_live_data):
        event_id = seeded_live_data["event_id"]
        rg = seeded_live_data["guest"].get(f"{API}/events/map")
        rr = seeded_live_data["real"].get(f"{API}/events/map")
        assert rg.status_code == 200, rg.text[:300]
        assert rr.status_code == 200, rr.text[:300]
        guest_ids = {p.get("id") for p in rg.json() if isinstance(p, dict)}
        real_ids = {p.get("id") for p in rr.json() if isinstance(p, dict)}
        assert event_id in guest_ids, "guest /events/map missing created event"
        assert event_id in real_ids

    def test_get_event_visible_to_guest(self, seeded_live_data):
        event_id = seeded_live_data["event_id"]
        r = seeded_live_data["guest"].get(f"{API}/events/{event_id}")
        assert r.status_code == 200, r.text[:300]
        assert r.json().get("id") == event_id


# ---------- 4. Scans / vehicles parity ----------
class TestGuestScansParity:
    def _entries(self, resp):
        d = resp.json()
        if isinstance(d, list):
            return d
        return d.get("items") or d.get("points") or []

    def test_feed_status_and_parity(self, seeded_live_data):
        rg = seeded_live_data["guest"].get(f"{API}/feed", params={"limit": 100})
        rr = seeded_live_data["real"].get(f"{API}/feed", params={"limit": 100})
        assert rg.status_code == 200, f"guest /feed {rg.status_code} {rg.text[:200]}"
        assert rr.status_code == 200, f"real /feed {rr.status_code} {rr.text[:200]}"

        # No persona/guest data should leak into guest OR real feed.
        for label, resp in (("guest", rg), ("real", rr)):
            for e in self._entries(resp):
                assert (e.get("user_name") or "").lower() != "demodriver", (
                    f"{label} /feed leaked DemoDriver: {e}"
                )
                assert not e.get("persona"), f"{label} /feed leaked persona: {e}"

        # Parity: guest sees the same set of vehicle ids the real user sees.
        gids = {e.get("id") for e in self._entries(rg) if isinstance(e, dict)}
        rids = {e.get("id") for e in self._entries(rr) if isinstance(e, dict)}
        missing = rids - gids
        assert not missing, f"guest /feed missing entries real user sees: {missing}"

    def test_map_points_status_and_parity(self, seeded_live_data):
        rg = seeded_live_data["guest"].get(f"{API}/map/points")
        rr = seeded_live_data["real"].get(f"{API}/map/points")
        assert rg.status_code == 200, f"guest /map/points {rg.status_code} {rg.text[:200]}"
        assert rr.status_code == 200, f"real  /map/points {rr.status_code} {rr.text[:200]}"

        gpoints = rg.json() if isinstance(rg.json(), list) else rg.json().get("points", [])
        rpoints = rr.json() if isinstance(rr.json(), list) else rr.json().get("points", [])
        gids = {p.get("id") for p in gpoints if isinstance(p, dict)}
        rids = {p.get("id") for p in rpoints if isinstance(p, dict)}
        missing = rids - gids
        assert not missing, f"guest /map/points missing points real user sees: {missing}"


# ---------- 5. Dummy scan preserved ----------
class TestDummyScan:
    def test_guest_demo_recognize(self, seeded_live_data):
        r = seeded_live_data["guest"].get(f"{API}/demo/recognize")
        assert r.status_code == 200, r.text[:300]
        car = r.json()
        assert car.get("make"), f"missing make: {car}"
        assert car.get("model"), f"missing model: {car}"


# ---------- 6. Read-only enforcement ----------
class TestReadOnlyEnforcement:
    def _assert_demo_readonly(self, resp):
        assert resp.status_code == 403, f"expected 403, got {resp.status_code}: {resp.text[:200]}"
        try:
            assert resp.json().get("code") == "demo_readonly", resp.json()
        except ValueError:
            pytest.fail(f"non-JSON body: {resp.text[:200]}")

    def test_guest_react_blocked(self, seeded_live_data):
        r = seeded_live_data["guest"].post(
            f"{API}/community/react",
            json={"target_type": "vehicle", "target_id": "any-id", "reaction": "heart"},
        )
        self._assert_demo_readonly(r)

    def test_guest_post_events_blocked(self, seeded_live_data):
        r = seeded_live_data["guest"].post(
            f"{API}/events",
            json={
                "title": "X",
                "type": "Meet",
                "location": {"name": "x", "lat": 1.0, "lng": 1.0},
                "start_at": "2099-01-01T10:00:00Z",
            },
        )
        self._assert_demo_readonly(r)

    def test_guest_post_routes_blocked(self, seeded_live_data):
        r = seeded_live_data["guest"].post(
            f"{API}/routes",
            json={
                "name": "X",
                "source": "manual",
                "points": [{"lat": 40, "lng": -74}, {"lat": 40.01, "lng": -74.01}],
            },
        )
        self._assert_demo_readonly(r)

    def test_guest_delete_garage_blocked(self, seeded_live_data):
        r = seeded_live_data["guest"].delete(f"{API}/garage/any-id")
        self._assert_demo_readonly(r)


# ---------- 7. Real user regression ----------
class TestRealUserRegression:
    def test_real_events_empty_body_not_403(self, seeded_live_data):
        r = seeded_live_data["real"].post(f"{API}/events", json={})
        assert r.status_code != 403, f"real user got 403 (middleware wrongly triggered): {r.text[:200]}"
        try:
            body = r.json()
            assert body.get("code") != "demo_readonly"
        except ValueError:
            pass
        assert r.status_code == 422, f"expected 422 validation, got {r.status_code}"
