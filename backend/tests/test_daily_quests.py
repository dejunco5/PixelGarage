"""Daily Quests feature tests: /quests/today, /quests/leaderboard, quest completion via routes/collect,
badges (quest_1), streak (only both done), community leaderboard 'quests' board, profile stats,
guest no-op behavior."""
import os
import uuid
import asyncio
import pytest
import requests

from conftest import MONGO_URL, DB_NAME

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


@pytest.fixture(autouse=True)
def _reset_register_throttle():
    # Heavy fresh_user_client usage in this file — well over
    # REGISTER_MAX_PER_IP (10/hour). Wipe before every test.
    async def _wipe():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].register_attempts.delete_many({})
        finally:
            c.close()
    asyncio.run(_wipe())
    yield


# ---------- helpers ----------------------------------------------------------

def _today_endpoint(client):
    r = client.get(f"{BASE_URL}/api/quests/today")
    assert r.status_code == 200, f"quests/today failed: {r.status_code} {r.text}"
    return r.json()


# Quest kinds that depend on real-world date/time (weekday, local hour) and
# can't be deterministically satisfied by any route payload — see
# services/quests.py::_check_route. Callers must skip when today's assigned
# quest is one of these, the same way they already skip route_vehicle when a
# fresh user has no garage to attach.
UNSATISFIABLE_ROUTE_KINDS = {"route_weekend", "route_dawn"}


def _make_route_matching(quest_id: str, existing_vehicle_id: str = None):
    """Craft a route payload that will complete the given daily route quest.

    Falls back to a generic route so route_any/route_source:live still fits.
    Callers must check UNSATISFIABLE_ROUTE_KINDS first — this doesn't handle
    date/time-gated kinds at all.
    """
    base = {
        "name": f"TEST_quest_{uuid.uuid4().hex[:6]}",
        "description": "route created by daily-quest test",  # also satisfies route_notes
        "points": [{"lat": 40.0 + i * 0.01, "lng": -73.0 + i * 0.01} for i in range(30)],
        "duration_sec": 900,
        "source": "manual",
        "visibility": "private",
        "tags": [],
    }
    kind, _, param = quest_id.partition(":")

    if kind == "route_distance":
        # Roughly 1 point per ~1.1km along a diagonal; add enough points to exceed distance.
        need = int(float(param))
        # Use larger delta to ensure comfortably above target.
        base["points"] = [{"lat": 40.0 + i * 0.02, "lng": -73.0 + i * 0.02} for i in range(need + 10)]
    elif kind == "route_tag":
        base["tags"] = [param]
    elif kind == "route_source":
        base["source"] = param
    elif kind == "route_vehicle":
        if existing_vehicle_id:
            base["vehicle_id"] = existing_vehicle_id
    elif kind == "route_loop":
        # Round trip: first and last point within 0.5km (_check_route).
        base["points"] = [{"lat": 40.0, "lng": -73.0}, {"lat": 40.05, "lng": -73.0}, {"lat": 40.001, "lng": -73.001}]
    elif kind == "route_duration":
        base["duration_sec"] = 1900  # needs >= 1800
    # route_any, route_notes (description already set above), and everything
    # else -> base is fine as-is.
    return base


def _matching_garage_record(client, quest_id: str):
    """Find an existing garage record that satisfies today's scan quest."""
    kind, _, param = quest_id.partition(":")
    r = client.get(f"{BASE_URL}/api/garage?limit=50")
    assert r.status_code == 200, r.text
    records = r.json()

    def _norm(v):
        return (v or "").strip().lower() if isinstance(v, str) else v

    for rec in records:
        vt = _norm(rec.get("vehicle_type"))
        if kind == "scan_any":
            if vt not in ("", "none", "unknown", "n/a", None):
                return rec
        elif kind == "scan_type":
            if vt == param:
                return rec
        elif kind == "scan_color":
            if param and param in (_norm(rec.get("color")) or ""):
                return rec
        elif kind == "scan_marque":
            from services.quests import _MARQUE_SETS  # runtime import (backend module in same repo)
            if _norm(rec.get("make")) in _MARQUE_SETS.get(param, set()):
                return rec
        elif kind == "scan_owned":
            if rec.get("owned"):
                return rec
    return None


# ---------- /quests/today ----------------------------------------------------

class TestQuestsToday:
    def test_returns_two_quests_scan_and_route(self, demo_client):
        data = _today_endpoint(demo_client)
        assert "date" in data and "quests" in data
        assert "total_completed" in data and isinstance(data["total_completed"], int)
        assert "streak" in data and "count" in data["streak"]
        quests = data["quests"]
        assert isinstance(quests, list) and len(quests) == 2
        cats = {q["cat"] for q in quests}
        assert cats == {"scan", "route"}, f"unexpected quest cats: {cats}"
        for q in quests:
            assert q.get("id") and q.get("text") and q.get("cat")
            assert q.get("done") in (True, False)

    def test_stable_across_calls_same_day(self, demo_client):
        d1 = _today_endpoint(demo_client)
        d2 = _today_endpoint(demo_client)
        assert d1["date"] == d2["date"]
        assert [q["id"] for q in d1["quests"]] == [q["id"] for q in d2["quests"]]


# ---------- route quest completion + first badge ----------------------------

class TestRouteQuestCompletion:
    def test_complete_route_quest_returns_completed_quests_and_updates_total(self, demo_client, demo_garage):
        today = _today_endpoint(demo_client)
        route_q = next((q for q in today["quests"] if q["cat"] == "route"), None)
        assert route_q, "no route quest for demo user today"
        if route_q["id"] in UNSATISFIABLE_ROUTE_KINDS or route_q.get("done"):
            # Today's quest is random per user/day; pin an open, satisfiable one so the test always runs.
            from pymongo import MongoClient
            from conftest import DB_NAME, MONGO_URL
            MongoClient(MONGO_URL)[DB_NAME].users.update_one(
                {"user_id": demo_client.user_id, "quest_state.quests.cat": "route"},
                {"$set": {"quest_state.quests.$": {"id": "route_any", "cat": "route", "done": False}}})
            today = _today_endpoint(demo_client)
            route_q = next(q for q in today["quests"] if q["cat"] == "route")

        # If already done (previous curl by main agent), we still expect endpoint to work
        # but the create-route response's completed_quests will be []. Adjust expectations.
        was_done = bool(route_q.get("done"))
        prev_total = today["total_completed"]

        # Try to attach an existing vehicle if quest needs it
        veh_id = None
        if route_q["id"] == "route_vehicle":
            gr = demo_client.get(f"{BASE_URL}/api/garage?limit=1").json()
            if gr:
                veh_id = gr[0]["id"]

        payload = _make_route_matching(route_q["id"], existing_vehicle_id=veh_id)
        r = demo_client.post(f"{BASE_URL}/api/routes", json=payload)
        assert r.status_code == 200, f"POST /routes failed: {r.status_code} {r.text}"
        body = r.json()
        assert "completed_quests" in body, "route response missing completed_quests"
        assert isinstance(body["completed_quests"], list)
        assert "new_badges" in body
        route_id = body["id"]

        # Cleanup the route we just created (best-effort so we don't inflate totals unbounded).
        try:
            demo_client.delete(f"{BASE_URL}/api/routes/{route_id}")
        except Exception:
            pass

        if not was_done:
            ids_done = [q["id"] for q in body["completed_quests"]]
            assert route_q["id"] in ids_done, \
                f"expected route quest {route_q['id']} in completed_quests, got {ids_done}"
            # GET /quests/today reflects done:true and total increments
            after = _today_endpoint(demo_client)
            r_now = next(q for q in after["quests"] if q["cat"] == "route")
            assert r_now["done"] is True, "route quest not marked done after completion"
            assert after["total_completed"] >= prev_total + 1
        else:
            # Already done previously — completing again should NOT re-award or increment.
            assert body["completed_quests"] == []
            after = _today_endpoint(demo_client)
            assert after["total_completed"] == prev_total


# ---------- scan quest completion via collect endpoint ----------------------

class TestScanQuestCompletion:
    @staticmethod
    @pytest.fixture(scope="class")
    def demo_client(base_url):
        """Overrides conftest's empty demo_client with one seeded with a
        Porsche (Car) and a motorcycle so at least scan_any / scan_type /
        scan_color quests have a matching record to find; anything more
        specific (marque/body/age/EV) still falls through to the file's own
        existing pytest.skip."""
        from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user
        email = f"scanquests_{uuid.uuid4().hex[:10]}@example.com"
        register_and_verify(email, name="TEST Scan Quests")
        s = login_session(email)
        seed_car_record(s.user_id, make="Porsche", model="911", vehicle_type="Car", color="Red")
        seed_car_record(s.user_id, make="Honda", model="CBR", vehicle_type="Motorcycle", color="Black")
        yield s
        _run(_cleanup_user(email))

    def test_collect_response_has_completed_quests_array(self, demo_client):
        gr = demo_client.get(f"{BASE_URL}/api/garage?limit=1").json()
        assert gr, "demo user has no garage records"
        rid = gr[0]["id"]
        r = demo_client.post(f"{BASE_URL}/api/garage/{rid}/collect", json={})
        assert r.status_code == 200, r.text
        body = r.json()
        assert "completed_quests" in body, "collect response missing completed_quests key"
        assert isinstance(body["completed_quests"], list)

    def test_matching_collect_completes_scan_quest_when_not_done(self, demo_client):
        today = _today_endpoint(demo_client)
        scan_q = next((q for q in today["quests"] if q["cat"] == "scan"), None)
        assert scan_q
        rec = _matching_garage_record(demo_client, scan_q["id"])
        if scan_q.get("done") or not rec:
            # Today's quests are random per user/day and an earlier test may already have completed it:
            # pin today's scan quest to an open "scan_any" (its own Mongo state) and seed a matching record.
            from pymongo import MongoClient
            from conftest import DB_NAME, MONGO_URL, seed_car_record
            db = MongoClient(MONGO_URL)[DB_NAME]
            uid = demo_client.get(f"{BASE_URL}/api/auth/me").json()["user_id"]
            db.users.update_one({"user_id": uid, "quest_state.quests.cat": "scan"},
                                {"$set": {"quest_state.quests.$": {"id": "scan_any", "cat": "scan", "done": False}}})
            rec = seed_car_record(uid, make="Subaru", model="BRZ", vehicle_type="Car", collected=False)
            scan_q = {"id": "scan_any"}
        r = demo_client.post(f"{BASE_URL}/api/garage/{rec['id']}/collect", json={})
        assert r.status_code == 200, r.text
        body = r.json()
        ids_done = [q["id"] for q in body["completed_quests"]]
        assert scan_q["id"] in ids_done, \
            f"expected scan quest {scan_q['id']} in completed_quests, got {ids_done}"


# ---------- streak semantics ------------------------------------------------

class TestStreakSemantics:
    def test_fresh_user_streak_is_zero_when_only_one_done(self, fresh_user_client):
        """A brand-new user with 0 quests completed has streak 0. After completing
        just the ROUTE quest (no scan), streak should remain 0."""
        base = _today_endpoint(fresh_user_client)
        assert base["total_completed"] == 0
        assert base["streak"]["count"] == 0

        route_q = next(q for q in base["quests"] if q["cat"] == "route")
        veh_id = None
        if route_q["id"] == "route_vehicle" or route_q["id"] in UNSATISFIABLE_ROUTE_KINDS:
            # Random per user/day: pin an open quest a fresh garage-less user can finish.
            from pymongo import MongoClient
            from conftest import DB_NAME, MONGO_URL
            MongoClient(MONGO_URL)[DB_NAME].users.update_one(
                {"user_id": fresh_user_client.user_id, "quest_state.quests.cat": "route"},
                {"$set": {"quest_state.quests.$": {"id": "route_any", "cat": "route", "done": False}}})
            route_q = {"id": "route_any", "cat": "route"}
        payload = _make_route_matching(route_q["id"], existing_vehicle_id=veh_id)
        r = fresh_user_client.post(f"{BASE_URL}/api/routes", json=payload)
        assert r.status_code == 200, r.text
        assert r.json().get("completed_quests"), "route quest should have completed for fresh user"

        after = _today_endpoint(fresh_user_client)
        assert after["total_completed"] == 1
        # Only route done -> streak stays 0
        assert after["streak"]["count"] == 0, f"streak incremented on partial completion: {after['streak']}"

    def test_first_quest_awards_quest_1_badge(self, fresh_user_client):
        """Completing the first ever quest should award badge 'quest_1'."""
        base = _today_endpoint(fresh_user_client)
        route_q = next(q for q in base["quests"] if q["cat"] == "route")
        if route_q["id"] == "route_vehicle":
            pytest.skip("route_vehicle needs an owned vehicle; fresh user has none")
        if route_q["id"] in UNSATISFIABLE_ROUTE_KINDS:
            pytest.skip(f"{route_q['id']} depends on real date/time, not deterministically satisfiable")
        payload = _make_route_matching(route_q["id"])
        r = fresh_user_client.post(f"{BASE_URL}/api/routes", json=payload)
        assert r.status_code == 200, r.text
        body = r.json()
        badges = body.get("new_badges") or []
        badge_ids = {b.get("id") for b in badges} if badges and isinstance(badges[0], dict) else set(badges)
        assert "quest_1" in badge_ids, f"quest_1 badge not awarded on first quest completion: {badges}"


# ---------- /quests/leaderboard --------------------------------------------

class TestQuestsLeaderboard:
    def test_leaderboard_shape_and_me(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/quests/leaderboard")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "quests" in data and isinstance(data["quests"], list)
        assert len(data["quests"]) <= 5
        for row in data["quests"]:
            assert "user_id" in row and "name" in row and "value" in row
            assert isinstance(row["value"], int)
        # 'me' is null OR contains rank+value
        me = data.get("me")
        if me is not None:
            assert "rank" in me and "value" in me


# ---------- /community/leaderboards includes 'quests' -----------------------

class TestCommunityLeaderboardsQuests:
    def test_quests_board_present(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/community/leaderboards")
        assert r.status_code == 200, r.text
        data = r.json()
        for key in ("collectors", "explorers", "diverse", "badges", "spotters", "quests"):
            assert key in data, f"missing board: {key}"
        assert isinstance(data["quests"], list)
        assert len(data["quests"]) <= 5
        assert "me" in data and "quests" in data["me"]


# ---------- /profile stats include quests_completed + quest_streak ---------

class TestProfileQuestStats:
    def test_profile_has_quest_fields(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/profile")
        assert r.status_code == 200, r.text
        stats = r.json()["stats"]
        assert "quests_completed" in stats and isinstance(stats["quests_completed"], int)
        assert "quest_streak" in stats and isinstance(stats["quest_streak"], int)


# ---------- Guest / demo mode safety ---------------------------------------

class TestGuestQuestsSafety:
    @pytest.fixture()
    def guest_client(self, base_url):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        r = s.post(f"{base_url}/api/auth/demo")
        assert r.status_code == 200, f"demo mode failed: {r.status_code} {r.text}"
        return s

    def test_guest_quests_today_no_crash(self, guest_client):
        # Guests may either get a normal quests payload or an error. As long as no 500 crash.
        r = guest_client.get(f"{BASE_URL}/api/quests/today")
        assert r.status_code in (200, 401, 403), f"unexpected status {r.status_code}: {r.text}"

    def test_guest_write_blocked_no_crash(self, guest_client):
        # Guests are blocked at middleware for POST — should be 403, not 500.
        r = guest_client.post(f"{BASE_URL}/api/routes", json={
            "name": "guest_should_fail",
            "points": [{"lat": 1.0, "lng": 1.0}, {"lat": 1.1, "lng": 1.1}],
            "duration_sec": 60, "source": "manual", "visibility": "private", "tags": [],
        })
        assert r.status_code in (401, 403), f"guest write should be blocked, got {r.status_code}"
