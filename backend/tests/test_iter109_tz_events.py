"""Iter 109 - Timezone in profile (manual/auto/reset) + Event-local timezones.

Covers:
  * POST /api/profile/timezone semantics (manual, auto-sync no-override, reset, invalid, guest)
  * /api/auth/me exposes timezone + timezone_manual
  * Event create stores event_tz for LA & London coords, event_tz update on location change
  * Event toggle interested (was corrupted, verify)
  * Basic events list/get + daily quests + reroll regression
"""
import os
import random
import string
import time
import pytest
import requests

from conftest import register_and_verify, login_session

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"


def _rand(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


@pytest.fixture(scope="module")
def user_session():
    # Registration alone no longer issues a session (hard email-verify gate) —
    # must verify + log in separately.
    email = f"qa_pgtest_{_rand()}@example.com"
    register_and_verify(email, name=f"QA {_rand(4)}")
    s = login_session(email)
    s.email = email
    yield s
    # Cleanup: delete account (also removes user + sessions)
    try:
        s.delete(f"{API}/account")
    except Exception:
        pass


@pytest.fixture(scope="module")
def guest_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{API}/auth/demo")
    assert r.status_code in (200, 201), f"demo failed: {r.status_code} {r.text[:400]}"
    yield s


# ---------- Timezone endpoint semantics ----------
class TestTimezoneEndpoint:
    def test_auth_me_exposes_timezone_fields(self, user_session):
        r = user_session.get(f"{API}/auth/me")
        assert r.status_code == 200
        data = r.json()
        assert "timezone" in data, "auth/me missing 'timezone'"
        assert "timezone_manual" in data, "auth/me missing 'timezone_manual'"

    def test_set_manual_tokyo(self, user_session):
        r = user_session.post(f"{API}/profile/timezone",
                              json={"timezone": "Asia/Tokyo", "manual": True})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("timezone") == "Asia/Tokyo"
        assert data.get("manual") is True
        # Verify persistence
        me = user_session.get(f"{API}/auth/me").json()
        assert me["timezone"] == "Asia/Tokyo"
        assert me["timezone_manual"] is True

    def test_auto_sync_does_not_override_manual(self, user_session):
        # Simulate the frontend auto-sync (no manual, no reset flags)
        r = user_session.post(f"{API}/profile/timezone",
                              json={"timezone": "Europe/London"})
        assert r.status_code == 200, r.text
        data = r.json()
        # Should have kept Asia/Tokyo (or at least not switched away)
        assert data.get("timezone") == "Asia/Tokyo"
        assert data.get("manual") is True
        # Verify persistence
        me = user_session.get(f"{API}/auth/me").json()
        assert me["timezone"] == "Asia/Tokyo"
        assert me["timezone_manual"] is True

    def test_reset_switches_and_clears_manual(self, user_session):
        r = user_session.post(f"{API}/profile/timezone",
                              json={"timezone": "Europe/London", "reset": True})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("timezone") == "Europe/London"
        assert data.get("manual") is False
        me = user_session.get(f"{API}/auth/me").json()
        assert me["timezone"] == "Europe/London"
        assert me["timezone_manual"] is False

    def test_invalid_zone_returns_400(self, user_session):
        r = user_session.post(f"{API}/profile/timezone",
                              json={"timezone": "Not/AZone", "manual": True})
        assert r.status_code == 400, r.text

    def test_guest_is_blocked(self, guest_session):
        r = guest_session.post(f"{API}/profile/timezone",
                               json={"timezone": "Asia/Tokyo", "manual": True})
        # Either 200 {ok:false} (route no-op) or 403 (demo-readonly middleware) is acceptable
        assert r.status_code in (200, 403), r.text
        if r.status_code == 200:
            data = r.json()
            assert data.get("ok") is False
        # Verify guest tz was NOT persisted
        me = guest_session.get(f"{API}/auth/me").json()
        assert me.get("timezone") != "Asia/Tokyo" or me.get("timezone_manual") is False


# ---------- Event timezone from coordinates ----------
class TestEventTimezone:
    _la_event_id = None
    _london_event_id = None

    def _future_iso(self, hours_ahead=48):
        from datetime import datetime, timezone, timedelta
        return (datetime.now(timezone.utc) + timedelta(hours=hours_ahead)).isoformat()

    def test_create_la_event_stores_la_tz(self, user_session):
        payload = {
            "title": f"TEST_LA Meet {_rand(4)}",
            "description": "Test LA event",
            "type": "Meet",
            "location": {"name": "DTLA", "lat": 34.05, "lng": -118.24, "precision": "exact", "address": "1 Test Street, Testville"},
            "start_at": self._future_iso(48),
            "end_at": self._future_iso(50),
        }
        r = user_session.post(f"{API}/events", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("event_tz") == "America/Los_Angeles", f"got {data.get('event_tz')}"
        TestEventTimezone._la_event_id = data["id"]

    def test_create_london_event_stores_london_tz(self, user_session):
        payload = {
            "title": f"TEST_London Meet {_rand(4)}",
            "description": "Test London event",
            "type": "Meet",
            "location": {"name": "London", "lat": 51.50, "lng": -0.12, "precision": "exact", "address": "1 Test Street, Testville"},
            "start_at": self._future_iso(72),
            "end_at": self._future_iso(74),
        }
        r = user_session.post(f"{API}/events", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("event_tz") == "Europe/London", f"got {data.get('event_tz')}"
        TestEventTimezone._london_event_id = data["id"]

    def test_update_event_location_recomputes_tz(self, user_session):
        eid = TestEventTimezone._la_event_id
        assert eid
        # Move it to Tokyo coords
        r = user_session.put(f"{API}/events/{eid}", json={
            "location": {"name": "Tokyo", "lat": 35.68, "lng": 139.76, "precision": "exact", "address": "1 Test Street, Testville"},
        })
        assert r.status_code == 200, r.text
        assert r.json().get("event_tz") == "Asia/Tokyo"

    def test_get_event_returns_event_tz(self, user_session):
        eid = TestEventTimezone._london_event_id
        r = user_session.get(f"{API}/events/{eid}")
        assert r.status_code == 200
        assert r.json().get("event_tz") == "Europe/London"

    def test_list_events_includes_event_tz(self, user_session):
        r = user_session.get(f"{API}/events?scope=mine")
        assert r.status_code == 200
        events = r.json().get("events", [])
        # All my events should have event_tz set
        for e in events:
            assert "event_tz" in e, f"event_tz missing: {e}"

    def test_toggle_interested_works(self, user_session):
        eid = TestEventTimezone._london_event_id
        r = user_session.post(f"{API}/events/{eid}/interested")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "is_interested" in data
        assert "interested_count" in data
        first = data["is_interested"]
        # Toggle again
        r = user_session.post(f"{API}/events/{eid}/interested")
        assert r.status_code == 200, r.text
        assert r.json()["is_interested"] == (not first)

    def test_cleanup_events(self, user_session):
        for eid in (TestEventTimezone._la_event_id, TestEventTimezone._london_event_id):
            if eid:
                user_session.delete(f"{API}/events/{eid}")


# ---------- Daily quests regression ----------
class TestQuestsRegression:
    def test_quests_today_generates(self, user_session):
        r = user_session.get(f"{API}/quests/today")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "date" in data
        assert "quests" in data and len(data["quests"]) == 2
        assert "streak" in data
        assert "reroll_used" in data

    def test_reroll_scan_quest(self, user_session):
        r = user_session.post(f"{API}/quests/reroll", json={"cat": "scan"})
        # Reroll should succeed (fresh user, no reroll used yet). Might already be used if run twice
        assert r.status_code in (200, 400), r.text
        if r.status_code == 200:
            assert r.json().get("reroll_used") is False

    def test_reroll_twice_blocked(self, user_session):
        # Same quest a second time is blocked (one reroll per quest per day)
        r = user_session.post(f"{API}/quests/reroll", json={"cat": "scan"})
        assert r.status_code == 400
