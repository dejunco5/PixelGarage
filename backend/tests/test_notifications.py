"""Notification Center tests: server-side persistent notifications for badges,
quests, streaks, spotlights + list/count/read/read-all/clear endpoints, dedupe,
spotlight re-verify, and guest gating."""
import os
import uuid
import asyncio
import pytest
import requests

from conftest import MONGO_URL, DB_NAME

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


@pytest.fixture(autouse=True)
def _reset_register_throttle():
    # This file registers a fresh user (fresh_user_client) per test — well
    # over REGISTER_MAX_PER_IP (10/hour) across the whole file. Wipe before
    # every test rather than just once, so the count never accumulates.
    async def _wipe():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].register_attempts.delete_many({})
        finally:
            c.close()
    asyncio.run(_wipe())
    yield


# ---------------- helpers ---------------------------------------------------

def _reset_notifications(client):
    r = client.delete(f"{BASE_URL}/api/notifications")
    assert r.status_code == 200, r.text


def _list(client):
    r = client.get(f"{BASE_URL}/api/notifications")
    assert r.status_code == 200, r.text
    return r.json()


def _count(client):
    r = client.get(f"{BASE_URL}/api/notifications/count")
    assert r.status_code == 200, r.text
    return r.json()["unread"]


# Quest kinds that depend on real-world date/time (weekday, local hour) and
# can't be deterministically satisfied by any route payload — see
# services/quests.py::_check_route. Mirrors test_daily_quests.py.
UNSATISFIABLE_ROUTE_KINDS = {"route_weekend", "route_dawn"}


def _make_10km_route():
    """Craft a route payload whose computed distance is comfortably >=10km so
    the dist_10 badge unlocks on a fresh user's first route."""
    # Diagonal ~0.02 deg per step ~= ~2.5km — 8 steps gives ~20km, safely >10.
    return {
        "name": f"TEST_dist10_{uuid.uuid4().hex[:6]}",
        "description": "route created by notifications test",
        "points": [{"lat": 40.0 + i * 0.02, "lng": -73.0 + i * 0.02} for i in range(20)],
        "duration_sec": 900,
        "source": "manual",
        "visibility": "unlisted",
        "tags": [],
    }


# ---------------- basic list/count -----------------------------------------

class TestListAndCount:
    def test_list_shape(self, fresh_user_client):
        data = _list(fresh_user_client)
        assert "items" in data and "unread" in data
        assert isinstance(data["items"], list)
        assert isinstance(data["unread"], int)
        # brand new user starts with zero notifications
        assert data["unread"] == 0
        assert data["items"] == []

    def test_count_endpoint(self, fresh_user_client):
        assert _count(fresh_user_client) == 0

    def test_no_mongo_id_leak(self, fresh_user_client):
        # trigger a badge notification via a 10km+ route
        r = fresh_user_client.post(f"{BASE_URL}/api/routes", json=_make_10km_route())
        assert r.status_code == 200, r.text
        data = _list(fresh_user_client)
        assert data["items"], "expected at least one notification after 10km route"
        for it in data["items"]:
            assert "_id" not in it, "notification exposes mongo _id"
            assert "dedupe_key" not in it, "notification exposes dedupe_key"
            # public shape
            for k in ("id", "type", "title", "body", "icon", "read", "created_at"):
                assert k in it, f"missing key {k}"


# ---------------- badge notifications + dedupe -----------------------------

class TestBadgeNotifications:
    def test_10km_route_creates_badge_notifications_and_deduped(self, fresh_user_client):
        # First route completes route-quest AND unlocks dist_10 + day_tripper badges.
        r1 = fresh_user_client.post(f"{BASE_URL}/api/routes", json=_make_10km_route())
        assert r1.status_code == 200
        b1 = r1.json()
        assert b1.get("new_badges"), "expected new badges on first 10km+ route"

        data = _list(fresh_user_client)
        badge_items = [it for it in data["items"] if it["type"] == "badge"]
        assert badge_items, "expected type=badge notifications"
        # All badge notifs deep-link to /profile (now with a ?badge=<id> param
        # so the profile page can focus the specific badge in the vault).
        for it in badge_items:
            link = it.get("link") or ""
            assert link.startswith("/profile"), f"badge notif link should start with /profile, got {link}"
        # Expect dist_10 by title/body (title format: 'Badge unlocked: <name>').
        titles = " | ".join(it["title"].lower() for it in badge_items)
        assert "warmed up" in titles or "dist" in titles or "10" in titles, \
            f"expected dist_10 badge in notifications, got titles: {titles}"

        prev_titles = [it["title"] for it in badge_items]
        # Second identical 10km+ route: any *previously-unlocked* badge must NOT
        # produce a second notification (dedupe on badge:<id>). New cumulative
        # milestones (e.g. Ignition at 100km) may still be added — that's expected.
        r2 = fresh_user_client.post(f"{BASE_URL}/api/routes", json=_make_10km_route())
        assert r2.status_code == 200
        data2 = _list(fresh_user_client)
        badge_items2 = [it for it in data2["items"] if it["type"] == "badge"]
        titles2 = [it["title"] for it in badge_items2]
        # Every previously-seen badge title must appear exactly once (not duplicated).
        for t in prev_titles:
            assert titles2.count(t) == 1, \
                f"badge notif '{t}' duplicated after repeat action: {titles2}"


# ---------------- quest notification (real route quest today) --------------

class TestQuestNotifications:
    def test_route_quest_completion_creates_quest_notification(self, fresh_user_client):
        # Learn today's route quest and craft a matching payload.
        today = fresh_user_client.get(f"{BASE_URL}/api/quests/today").json()
        route_q = next((q for q in today["quests"] if q["cat"] == "route"), None)
        assert route_q, "no route quest today"
        if route_q["id"] == "route_vehicle":
            pytest.skip("route_vehicle needs an owned vehicle; fresh user has none")
        if route_q["id"] in UNSATISFIABLE_ROUTE_KINDS:
            pytest.skip(f"{route_q['id']} is date/time-gated; can't be satisfied deterministically")

        payload = _make_10km_route()  # base is 20km+, satisfies route_distance
        kind, _, param = route_q["id"].partition(":")
        if kind == "route_tag":
            payload["tags"] = [param]
        elif kind == "route_source":
            payload["source"] = param
        elif kind == "route_loop":
            # Round trip: first and last point within 0.5km (_check_route).
            payload["points"] = [{"lat": 40.0, "lng": -73.0}, {"lat": 40.05, "lng": -73.0}, {"lat": 40.001, "lng": -73.001}]
        elif kind == "route_duration":
            payload["duration_sec"] = 1900  # needs >= 1800

        r = fresh_user_client.post(f"{BASE_URL}/api/routes", json=payload)
        assert r.status_code == 200
        assert r.json().get("completed_quests"), "expected quest completion"

        data = _list(fresh_user_client)
        quest_items = [it for it in data["items"] if it["type"] == "quest"]
        assert quest_items, "expected type=quest notification after quest completion"
        # link should be /routes for route-cat quest
        assert any(it.get("link") == "/routes" for it in quest_items), \
            f"expected /routes link on route-quest notif, got {[i.get('link') for i in quest_items]}"

        # First-ever quest also unlocks quest_1 badge -> Quest Novice type=badge notif.
        badge_items = [it for it in data["items"] if it["type"] == "badge"]
        assert any("quest" in it["title"].lower() or "novice" in it["title"].lower()
                   for it in badge_items), \
            f"expected Quest Novice badge notif, got {[i['title'] for i in badge_items]}"

    def test_newest_first_ordering(self, fresh_user_client):
        # After triggering badges/quests, items should be sorted by created_at desc.
        r = fresh_user_client.post(f"{BASE_URL}/api/routes", json=_make_10km_route())
        assert r.status_code == 200
        data = _list(fresh_user_client)
        stamps = [it["created_at"] for it in data["items"]]
        assert stamps == sorted(stamps, reverse=True), \
            f"notifications not sorted newest-first: {stamps}"


# ---------------- mark read / read-all / clear -----------------------------

class TestReadWorkflow:
    def test_mark_single_read_decrements_unread(self, fresh_user_client):
        # Create some notifs
        fresh_user_client.post(f"{BASE_URL}/api/routes", json=_make_10km_route())
        before = _list(fresh_user_client)
        assert before["unread"] > 0, "need at least 1 unread"
        target = next(it for it in before["items"] if not it["read"])

        r = fresh_user_client.post(f"{BASE_URL}/api/notifications/{target['id']}/read")
        assert r.status_code == 200, r.text

        after = _list(fresh_user_client)
        assert after["unread"] == before["unread"] - 1
        # target now read
        assert any(it["id"] == target["id"] and it["read"] for it in after["items"])

    def test_mark_read_unknown_id_returns_404(self, fresh_user_client):
        r = fresh_user_client.post(f"{BASE_URL}/api/notifications/does-not-exist/read")
        assert r.status_code == 404

    def test_read_all_zeros_unread(self, fresh_user_client):
        fresh_user_client.post(f"{BASE_URL}/api/routes", json=_make_10km_route())
        before = _list(fresh_user_client)
        assert before["unread"] > 0

        r = fresh_user_client.post(f"{BASE_URL}/api/notifications/read-all")
        assert r.status_code == 200
        after = _list(fresh_user_client)
        assert after["unread"] == 0
        for it in after["items"]:
            assert it["read"] is True

    def test_clear_all_empties(self, fresh_user_client):
        fresh_user_client.post(f"{BASE_URL}/api/routes", json=_make_10km_route())
        before = _list(fresh_user_client)
        assert before["items"], "need notifications to clear"

        r = fresh_user_client.delete(f"{BASE_URL}/api/notifications")
        assert r.status_code == 200
        after = _list(fresh_user_client)
        assert after["items"] == []
        assert after["unread"] == 0
        assert _count(fresh_user_client) == 0


# ---------------- spotlight endpoint --------------------------------------

class TestSpotlightNotification:
    def test_unknown_vehicle_id_returns_404(self, demo_client):
        r = demo_client.post(
            f"{BASE_URL}/api/notifications/spotlight",
            json={"id": "no-such-vehicle-xyz", "kind": "rarest"},
        )
        assert r.status_code == 404

    def test_invalid_kind_returns_400(self, demo_client):
        # Need a real vehicle id for the user to get past the vehicle check.
        gr = demo_client.get(f"{BASE_URL}/api/garage?limit=1").json()
        if not gr:
            pytest.skip("demo has no garage")
        r = demo_client.post(
            f"{BASE_URL}/api/notifications/spotlight",
            json={"id": gr[0]["id"], "kind": "bogus"},
        )
        assert r.status_code == 400

    def test_valid_vehicle_but_not_spotlighted_returns_ok_false(self, demo_client):
        # Reset notifications so we can assert no spotlight notif was created.
        _reset_notifications(demo_client)
        gr = demo_client.get(f"{BASE_URL}/api/garage?limit=50").json()
        if not gr:
            pytest.skip("demo has no garage")

        # Determine current rarest set to pick a vehicle NOT in it.
        rar = demo_client.get(f"{BASE_URL}/api/community/rarest").json()
        rar_ids = {r["id"] for r in (rar if isinstance(rar, list) else rar.get("items", []))}
        picked = next((v for v in gr if v["id"] not in rar_ids), None)
        if not picked:
            pytest.skip("all demo vehicles are in rarest set; nothing to test not-spotlighted")

        r = demo_client.post(
            f"{BASE_URL}/api/notifications/spotlight",
            json={"id": picked["id"], "kind": "rarest"},
        )
        assert r.status_code == 200, r.text
        assert r.json() == {"ok": False}
        # No spotlight notification should have been created.
        items = _list(demo_client)["items"]
        assert not [it for it in items if it["type"] == "spotlight"], \
            "should not create spotlight notif when vehicle is not spotlighted"


# ---------------- guest / demo mode gating --------------------------------

class TestGuestGating:
    @pytest.fixture()
    def guest_client(self, base_url):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        r = s.post(f"{base_url}/api/auth/demo")
        assert r.status_code == 200, r.text
        return s

    def test_guest_get_notifications_no_crash(self, guest_client):
        r = guest_client.get(f"{BASE_URL}/api/notifications")
        # Guests are authenticated (guest user) so GET may return 200 with []
        # OR be gated 403 by demo middleware — either is fine, must not crash.
        assert r.status_code in (200, 401, 403), r.text

    def test_guest_post_notification_endpoints_blocked(self, guest_client):
        # POST/DELETE should be blocked (demo_readonly).
        r1 = guest_client.post(f"{BASE_URL}/api/notifications/read-all")
        assert r1.status_code in (401, 403), f"guest POST read-all should be blocked, got {r1.status_code}"

        r2 = guest_client.delete(f"{BASE_URL}/api/notifications")
        assert r2.status_code in (401, 403), f"guest DELETE clear should be blocked, got {r2.status_code}"

        r3 = guest_client.post(
            f"{BASE_URL}/api/notifications/spotlight",
            json={"id": "x", "kind": "rarest"},
        )
        assert r3.status_code in (401, 403), f"guest POST spotlight should be blocked, got {r3.status_code}"


# ---------------- streak-risk (code-check only) ---------------------------

class TestStreakRiskTimeGating:
    """Streak-risk notification is time-gated (>=18 UTC AND both quests undone).
    We verify the endpoint behavior indirectly: calling /quests/today should
    NOT crash and NOT create a streak_risk notification when it's < 18 UTC."""

    def test_quests_today_no_streak_risk_before_18utc(self, fresh_user_client):
        from datetime import datetime, timezone

        _reset_notifications(fresh_user_client)
        r = fresh_user_client.get(f"{BASE_URL}/api/quests/today")
        assert r.status_code == 200
        hour = datetime.now(timezone.utc).hour
        items = _list(fresh_user_client)["items"]
        risk = [it for it in items if it["type"] == "streak_risk"]
        if hour < 18:
            assert not risk, f"streak_risk notification should not be created before 18 UTC (hour={hour})"
        # If hour >= 18 AND both undone, one should exist — but for a brand-new
        # user with no quests done, this is expected.
