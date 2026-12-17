"""Backend tests for Demo Mode.

New model (2026-07-20): guest/demo sessions are a READ-ONLY view of the live
app. Guests hold NO data of their own (no cloning, no personas) and browse the
same real community data every signed-in user sees. Any write attempt returns
403 code=demo_readonly.
"""
import os
import uuid
import pytest
import requests

from conftest import register_and_verify, login_session, _run, _cleanup_user, post_recognize

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"


def _guest_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/demo", timeout=30)
    assert r.status_code == 200, r.text
    return s, r.json()


@pytest.fixture(scope="module")
def real_client():
    # Self-seeded throwaway account — the old demo@pixelgarage.app account was
    # permanently removed. Only used by the two "real (non-guest) user"
    # regression tests below; every other test in this file is guest-only.
    email = f"demomode_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Demo Mode")
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


class TestDemoAuth:
    def test_demo_login_returns_is_guest(self):
        s, u = _guest_session()
        assert u.get("is_guest") == True
        assert u.get("user_id", "").startswith("guest_")

        r = s.get(f"{API}/auth/me")
        assert r.status_code == 200
        assert r.json().get("is_guest") == True

    def test_two_demo_sessions_are_isolated(self):
        s1, u1 = _guest_session()
        s2, u2 = _guest_session()
        assert u1["user_id"] != u2["user_id"]


class TestGuestHasNoOwnData:
    """Guests no longer get cloned cars/routes — their own garage is empty."""

    def test_guest_garage_is_empty(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/garage")
        assert r.status_code == 200
        assert r.json() == []

    def test_guest_routes_are_empty(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/routes")
        assert r.status_code == 200
        assert r.json() == []


class TestGuestCanReadLiveCommunity:
    """Guests can browse every community-facing page (read-only, 200 OK)."""

    @pytest.mark.parametrize("path", [
        "/feed", "/routes/feed", "/map/view?w=-180&s=-85&e=180&n=85&zoom=3",
        "/community/stats", "/community/leaderboards", "/events",
    ])
    def test_guest_read_endpoints_ok(self, path):
        s, _ = _guest_session()
        r = s.get(f"{API}{path}")
        assert r.status_code == 200, f"{path} -> {r.status_code} {r.text[:200]}"


class TestReadOnlyEnforcement:
    """Any write attempt by a guest returns 403 code=demo_readonly. The middleware
    blocks before the handler, so a placeholder id is sufficient."""

    def test_guest_cannot_delete_garage_item(self):
        s, _ = _guest_session()
        r = s.delete(f"{API}/garage/any-id")
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_put_notes_on_vehicle(self):
        s, _ = _guest_session()
        r = s.put(f"{API}/garage/any-id/notes", json={"notes": "hack"})
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_recognize_scan(self):
        s, _ = _guest_session()
        pixel = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
        r = post_recognize(s, pixel, BASE_URL)
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_create_route(self):
        s, _ = _guest_session()
        r = s.post(f"{API}/routes", json={
            "name": "HackRoute", "source": "manual",
            "points": [{"lat": 40.0, "lng": -74.0}, {"lat": 40.01, "lng": -74.01}],
        })
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_react(self):
        s, _ = _guest_session()
        r = s.post(f"{API}/community/react", json={
            "target_type": "vehicle", "target_id": "any-id", "reaction": "heart",
        })
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_create_event(self):
        s, _ = _guest_session()
        r = s.post(f"{API}/events", json={
            "title": "Hack Meet", "type": "Meet",
            "location": {"name": "x", "lat": 1.0, "lng": 1.0},
            "start_at": "2099-01-01T10:00:00Z",
        })
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_write_endpoints_still_allow_auth_ops(self):
        """POST /auth/logout must NOT be blocked for guest."""
        s, _ = _guest_session()
        r = s.post(f"{API}/auth/logout")
        assert r.status_code == 200


class TestDummyScanPreserved:
    """The static dummy scan is available to guests (no AI, no write)."""

    def test_guest_demo_recognize(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/demo/recognize")
        assert r.status_code == 200
        car = r.json()
        assert car.get("make") and car.get("model")


class TestNoLeakedDemoData:
    """No persona/guest 'DemoDriver' data should ever appear in the live feed."""

    def test_no_demodriver_in_feed(self, real_client):
        _guest_session()  # ensure a guest exists
        r = real_client.get(f"{API}/feed", params={"limit": 200})
        assert r.status_code == 200
        payload = r.json()
        entries = payload if isinstance(payload, list) else payload.get("items", [])
        leaked = [e for e in entries if (e.get("user_name") or "").lower() == "demodriver"]
        assert not leaked, f"Feed leaked demo guest data: {len(leaked)} entries"


class TestRealUserRegression:
    """Real login must remain unaffected: writes are NOT blocked."""

    def test_real_user_write_not_blocked(self, real_client):
        # Empty body -> 422 validation (proves the write reached the handler and
        # was NOT intercepted by the demo_readonly middleware).
        r = real_client.post(f"{API}/events", json={})
        assert r.status_code != 403
        assert r.json().get("code") != "demo_readonly"

    def test_real_user_auth_me_not_guest(self, real_client):
        me = real_client.get(f"{API}/auth/me").json()
        assert not me.get("is_guest"), "real demo should not be marked guest"
