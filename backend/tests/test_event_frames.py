"""Iter38 - Event avatar frame propagation.

Covers:
- POST /api/events stores creator_avatar_frame from the admin's equipped frame.
- GET /api/events/{id} exposes creator_avatar_frame.
- POST /api/events/{id}/checkin stores user_avatar_frame.
- GET /api/events/{id} returns checkins[] each with user_avatar_frame.
- PUT /api/profile with a changed avatar_frame propagates
  creator_avatar_frame onto the creator's existing events AND
  user_avatar_frame onto the user's event_checkins.
"""
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
assert BASE_URL, "REACT_APP_BACKEND_URL must be set"

ADMIN_EMAIL = "mobileadmin@example.com"
ADMIN_PASS = "Admin1234!"


# ---- Fixtures --------------------------------------------------------------

@pytest.fixture(scope="module")
def admin_session():
    """Authenticated requests.Session for the admin (prism frame user).

    Web auth uses HttpOnly session cookie + csrf_token double-submit header.
    """
    s = requests.Session()
    r = s.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASS},
        timeout=20,
    )
    if r.status_code != 200:
        pytest.skip(f"admin login failed: {r.status_code} {r.text[:200]}")
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    return s


@pytest.fixture(scope="module")
def created_event_ids():
    return []


@pytest.fixture(scope="module", autouse=True)
def _cleanup(created_event_ids):
    yield
    s = requests.Session()
    r = s.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASS},
        timeout=20,
    )
    if r.status_code == 200:
        csrf = s.cookies.get("csrf_token")
        if csrf:
            s.headers.update({"X-CSRF-Token": csrf})
        for eid in created_event_ids:
            s.delete(f"{BASE_URL}/api/events/{eid}", timeout=20)


def _ensure_frame(session, frame):
    """PUT the admin's avatar_frame and assert it round-trips."""
    r = session.put(f"{BASE_URL}/api/profile", json={"avatar_frame": frame}, timeout=20)
    assert r.status_code == 200, r.text
    assert r.json().get("avatar_frame") == frame
    return r.json()


def _make_event_payload(title):
    """Checkin-eligible: starts a few minutes ago, ends in 2h."""
    now = datetime.now(timezone.utc)
    start = (now - timedelta(minutes=2)).replace(microsecond=0).isoformat()
    end = (now + timedelta(hours=2)).replace(microsecond=0).isoformat()
    return {
        "title": title,
        "description": "TEST_ event used by iter38 frame tests. Safe to delete.",
        "type": "Cars & Coffee",
        "location": {
            "name": "TEST_ venue",
            "lat": 40.7128,
            "lng": -74.0060,
            "address": "TEST_ 123 Main St",
            "precision": "exact",
        },
        "start_at": start,
        "end_at": end,
    }


# ---- Tests -----------------------------------------------------------------

class TestEventCreatorFrame:
    """Create event -> creator_avatar_frame is stored and returned."""

    def test_create_event_stores_creator_frame(self, admin_session, created_event_ids):
        _ensure_frame(admin_session, "prism")

        payload = _make_event_payload(f"TEST_ frame event {uuid.uuid4().hex[:6]}")
        r = admin_session.post(f"{BASE_URL}/api/events", json=payload, timeout=30)
        assert r.status_code == 200, r.text
        doc = r.json()
        assert "id" in doc
        created_event_ids.append(doc["id"])

        assert doc.get("creator_avatar_frame") == "prism", doc

        # And read back via GET to verify persistence.
        g = admin_session.get(f"{BASE_URL}/api/events/{doc['id']}", timeout=20)
        assert g.status_code == 200
        assert g.json().get("creator_avatar_frame") == "prism"


class TestCheckinFrame:
    """POST /checkin stores user_avatar_frame; GET event exposes it on checkins[]."""

    def test_checkin_stores_user_frame(self, admin_session, created_event_ids):
        _ensure_frame(admin_session, "prism")

        payload = _make_event_payload(f"TEST_ checkin event {uuid.uuid4().hex[:6]}")
        r = admin_session.post(f"{BASE_URL}/api/events", json=payload, timeout=30)
        assert r.status_code == 200, r.text
        ev = r.json()
        created_event_ids.append(ev["id"])
        assert ev.get("can_checkin") is True, f"Event not checkin-eligible: {ev}"

        # Check in (no coords -> unverified is fine).
        c = admin_session.post(
            f"{BASE_URL}/api/events/{ev['id']}/checkin",
            json={"lat": 40.7128, "lng": -74.0060},
            timeout=20,
        )
        assert c.status_code == 200, c.text
        assert c.json().get("is_checked_in") is True

        # Fetch fresh event and confirm checkins[] contains our frame.
        g = admin_session.get(f"{BASE_URL}/api/events/{ev['id']}", timeout=20)
        assert g.status_code == 200
        data = g.json()
        assert data.get("checkin_count", 0) >= 1
        frames = [c.get("user_avatar_frame") for c in (data.get("checkins") or [])]
        assert "prism" in frames, f"user_avatar_frame missing in checkins: {data.get('checkins')}"


class TestFramePropagation:
    """Changing avatar_frame propagates to the user's events + event_checkins."""

    def test_frame_change_propagates_to_events_and_checkins(self, admin_session, created_event_ids):
        _ensure_frame(admin_session, "prism")

        payload = _make_event_payload(f"TEST_ propagation event {uuid.uuid4().hex[:6]}")
        r = admin_session.post(f"{BASE_URL}/api/events", json=payload, timeout=30)
        assert r.status_code == 200, r.text
        ev = r.json()
        created_event_ids.append(ev["id"])
        assert ev.get("creator_avatar_frame") == "prism"

        # Check in to this one so there's a checkin record to update.
        c = admin_session.post(
            f"{BASE_URL}/api/events/{ev['id']}/checkin",
            json={"lat": 40.7128, "lng": -74.0060},
            timeout=20,
        )
        assert c.status_code == 200
        g0 = admin_session.get(f"{BASE_URL}/api/events/{ev['id']}", timeout=20).json()
        assert "prism" in [x.get("user_avatar_frame") for x in (g0.get("checkins") or [])]

        try:
            # Flip the frame.
            _ensure_frame(admin_session, "monster")

            g1 = admin_session.get(f"{BASE_URL}/api/events/{ev['id']}", timeout=20).json()
            assert g1.get("creator_avatar_frame") == "monster", \
                f"creator_avatar_frame didn't propagate: {g1.get('creator_avatar_frame')}"
            frames = [x.get("user_avatar_frame") for x in (g1.get("checkins") or [])]
            assert "monster" in frames, \
                f"user_avatar_frame didn't propagate to checkins: {frames}"
        finally:
            # Restore the admin's equipped frame so other tests/UI see 'prism'.
            _ensure_frame(admin_session, "prism")

        g2 = admin_session.get(f"{BASE_URL}/api/events/{ev['id']}", timeout=20).json()
        assert g2.get("creator_avatar_frame") == "prism"
        frames2 = [x.get("user_avatar_frame") for x in (g2.get("checkins") or [])]
        assert "prism" in frames2
