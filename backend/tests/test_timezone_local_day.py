"""Iteration 108 — Timezone / local-day tests.

Covers:
- POST /api/profile/timezone: valid IANA persists, invalid -> 400, guest -> ok:false no-op
- GET /api/auth/me exposes 'timezone'
- GET /api/quests/today returns date matching user's local day for that timezone
- Reroll endpoint POST /api/quests/reroll still works after timezone change
"""
import os
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
import requests

from conftest import register_and_verify, login_session

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
# Not "TestPass9!" — the weak-password gate (iter122) rejects passwords that
# share a substring with the account name, and "Test" appears in both that
# password and the "QA TZ Test" name used below.
TEST_PASSWORD = os.getenv("TEST_USER_PASSWORD", "Tr0ub4dour&Spark")


def _register():
    """Register+verify+login a throwaway QA account and return the session.
    Registration alone no longer issues a session (hard email-verify gate)."""
    email = f"qa_pgtest_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, password=TEST_PASSWORD, name="QA TZ Test")
    s = login_session(email, password=TEST_PASSWORD)
    s.email = email  # type: ignore[attr-defined]
    return s


def _guest():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/demo")
    assert r.status_code == 200, f"demo failed: {r.status_code} {r.text}"
    return s


_shared_user = None
_shared_guest = None


def _get_shared_user():
    global _shared_user
    if _shared_user is None:
        _shared_user = _register()
    return _shared_user


def _get_shared_guest():
    global _shared_guest
    if _shared_guest is None:
        _shared_guest = _guest()
    return _shared_guest


@pytest.fixture()
def user_client():
    """One shared throwaway account for the module (register is heavily rate-limited)."""
    return _get_shared_user()


@pytest.fixture()
def guest_client():
    return _get_shared_guest()


# ---- POST /profile/timezone -------------------------------------------------

class TestPostTimezone:
    def test_valid_iana_zone_persists(self, user_client):
        tz = "Pacific/Kiritimati"  # UTC+14
        r = user_client.post(f"{BASE_URL}/api/profile/timezone", json={"timezone": tz})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("ok") is True
        assert body.get("timezone") == tz

        # Verify persistence via /auth/me
        me = user_client.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 200, me.text
        assert me.json().get("timezone") == tz

    def test_invalid_zone_returns_400(self, user_client):
        r = user_client.post(
            f"{BASE_URL}/api/profile/timezone", json={"timezone": "Not/AZone"}
        )
        assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text}"

    def test_guest_cannot_set_timezone(self, guest_client):
        """Guests must NOT be able to persist a timezone. Either:
        - reach the handler's is_guest branch and get 200 {ok:false}, OR
        - be blocked by the demo-readonly middleware with 403.
        Both are acceptable — the important thing is no persisted tz change and no 500.
        Frontend syncTimezone() already gates on u.is_guest, so the .catch()
        swallows the 403 harmlessly in production."""
        r = guest_client.post(
            f"{BASE_URL}/api/profile/timezone", json={"timezone": "Pacific/Kiritimati"}
        )
        assert r.status_code in (200, 403), r.text
        if r.status_code == 200:
            assert r.json().get("ok") is False, f"guest should be no-op, got: {r.json()}"

    def test_empty_timezone_returns_422_or_400(self, user_client):
        """Pydantic min_length=1 -> 422; catch either as valid rejection."""
        r = user_client.post(f"{BASE_URL}/api/profile/timezone", json={"timezone": ""})
        assert r.status_code in (400, 422), f"expected rejection, got {r.status_code}"


# ---- GET /auth/me includes timezone -----------------------------------------

class TestAuthMeIncludesTimezone:
    def test_me_has_timezone_field(self, user_client):
        me = user_client.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 200, me.text
        # 'timezone' key MUST be present (may be None initially)
        assert "timezone" in me.json(), "auth/me missing 'timezone' key"

    def test_me_reflects_stored_timezone(self, user_client):
        user_client.post(
            f"{BASE_URL}/api/profile/timezone",
            json={"timezone": "America/New_York"},
        )
        me = user_client.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 200
        assert me.json().get("timezone") == "America/New_York"


# ---- /quests/today uses user's local day -----------------------------------

class TestQuestsTodayLocalDay:
    def _expected_date(self, tz_name):
        return datetime.now(ZoneInfo(tz_name)).strftime("%Y-%m-%d")

    def test_quests_today_matches_pacific_kiritimati(self, user_client):
        tz = "Pacific/Kiritimati"  # UTC+14 -> often ONE DAY AHEAD of UTC
        r = user_client.post(f"{BASE_URL}/api/profile/timezone", json={"timezone": tz})
        assert r.status_code == 200

        q = user_client.get(f"{BASE_URL}/api/quests/today")
        assert q.status_code == 200, q.text
        data = q.json()
        expected = self._expected_date(tz)
        assert data.get("date") == expected, (
            f"quests/today.date={data.get('date')} expected local {expected} for {tz}"
        )
        # sanity: still 2 quests (scan + route)
        cats = {q["cat"] for q in data["quests"]}
        assert cats == {"scan", "route"}, f"unexpected cats: {cats}"

    def test_quests_today_matches_pacific_honolulu(self, user_client):
        tz = "Pacific/Honolulu"  # UTC-10 -> often ONE DAY BEHIND of UTC
        r = user_client.post(f"{BASE_URL}/api/profile/timezone", json={"timezone": tz})
        assert r.status_code == 200

        q = user_client.get(f"{BASE_URL}/api/quests/today")
        assert q.status_code == 200, q.text
        data = q.json()
        expected = self._expected_date(tz)
        assert data.get("date") == expected, (
            f"quests/today.date={data.get('date')} expected local {expected} for {tz}"
        )

    def test_changing_timezone_regenerates_only_when_local_date_changes(self, user_client):
        """Setting tz to a zone with same local date as previous tz should NOT
        wipe existing quest_state (same-day)."""
        # Start in UTC
        r = user_client.post(f"{BASE_URL}/api/profile/timezone", json={"timezone": "UTC"})
        assert r.status_code == 200
        d1 = user_client.get(f"{BASE_URL}/api/quests/today").json()
        ids1 = [q["id"] for q in d1["quests"]]

        # Switch to a nearby zone
        user_client.post(
            f"{BASE_URL}/api/profile/timezone", json={"timezone": "Europe/London"}
        )
        d2 = user_client.get(f"{BASE_URL}/api/quests/today").json()
        # If local date remains the same, quest ids should be identical
        if d1["date"] == d2["date"]:
            assert [q["id"] for q in d2["quests"]] == ids1, (
                "quests regenerated on same local day"
            )


# ---- Regression: reroll still works ---------------------------------------

class TestQuestRerollRegression:
    """Uses the shared module user_client — reroll is one-per-day so order matters."""

    def test_reroll_after_timezone_change(self, user_client):
        # Set a timezone first (LA — same local date as most reasonable test envs)
        r = user_client.post(
            f"{BASE_URL}/api/profile/timezone", json={"timezone": "America/Los_Angeles"}
        )
        assert r.status_code == 200

        today = user_client.get(f"{BASE_URL}/api/quests/today").json()
        assert today["quests"], "no quests generated"
        # If reroll was already used by a prior test in this module, skip.
        scan_q = next(q for q in today["quests"] if q["cat"] == "scan")
        original_id = scan_q["id"]

        r = user_client.post(
            f"{BASE_URL}/api/quests/reroll", json={"cat": "scan"}
        )
        assert r.status_code == 200, r.text
        body = r.json()
        if body.get("error") == "used":
            pytest.skip("reroll already used earlier in module")
        # One reroll per quest per day (CHANGELOG 2026-12-13): reroll_used only turns true once every
        # unfinished quest has been rerolled, so after the scan reroll it's still false.
        new_scan = next(q for q in body["quests"] if q["cat"] == "scan")
        assert new_scan.get("rerolled") is True, f"reroll not applied: {body}"
        assert body.get("reroll_used") is False, body
        assert new_scan["id"] != original_id, "reroll returned same quest id"

    def test_reroll_only_once_per_day(self, user_client):
        """Depends on previous test having already rerolled today."""
        r2 = user_client.post(
            f"{BASE_URL}/api/quests/reroll", json={"cat": "scan"}
        )
        # Backend raises HTTPException 400 with 'already used' message
        assert r2.status_code == 400, f"expected 400 already-used, got {r2.status_code}: {r2.text}"
        assert "already" in (r2.json().get("detail") or "").lower()
        # The route quest still has its own reroll; using it marks all rerolls used.
        r3 = user_client.post(f"{BASE_URL}/api/quests/reroll", json={"cat": "route"})
        assert r3.status_code == 200, r3.text
        assert r3.json().get("reroll_used") is True, r3.text
