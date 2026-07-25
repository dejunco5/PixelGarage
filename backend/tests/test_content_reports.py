"""Unified content reporting tests (vehicles, routes, events).

Covers:
- POST /api/report for vehicle/route/event by a non-owner
- Own-content report is blocked (400)
- Dedupe: same reporter + same content updates instead of creating a second row
- Admin: GET /api/admin/reports groups by content and returns count/reasons
- Admin: POST /api/admin/reports/clear archives the group
- Non-admin: GET /api/admin/reports returns 403
- Admin can delete reported content via /garage|/routes|/events/{id}
- Old /api/events/{id}/report is gone (404)
"""

import os
import uuid
import time
import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

TESTER_EMAIL = "tester@pixelgarage.app"
TESTER_PASSWORD = os.getenv("TEST_USER_PASSWORD") or ("Qa" + uuid.uuid4().hex[:12] + "!7")
TESTER_UID = "user_aab51ff54de6"
TESTER_VEHICLE_ID = "car_6dc0e6721e1d"

FOUNDER_UID = "user_f8004ab93c98"
FOUNDER_VEHICLE_ID = "575e794f-9a9d-4ab1-bbe1-afeef6b2edf6"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")


# ---------- helpers ----------

def _mk_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _register(session, email, name, password="TestPass9!"):
    r = session.post(f"{API}/auth/register", json={"email": email, "password": password, "name": name})
    return r


def _login(session, email, password):
    r = session.post(f"{API}/auth/login", json={"email": email, "password": password})
    return r


async def _db():
    c = AsyncIOMotorClient(MONGO_URL)
    return c[DB_NAME]


async def _grant_admin(email):
    db = await _db()
    await db.users.update_one({"email": email}, {"$set": {"is_admin": True}})


async def _delete_user_and_data(email):
    db = await _db()
    u = await db.users.find_one({"email": email}, {"_id": 0, "user_id": 1})
    if not u:
        return
    uid = u["user_id"]
    await db.car_records.delete_many({"user_id": uid})
    await db.routes.delete_many({"user_id": uid})
    await db.events.delete_many({"creator_id": uid})
    await db.content_reports.delete_many({"reporter_id": uid})
    await db.user_sessions.delete_many({"user_id": uid})
    await db.users.delete_one({"user_id": uid})


async def _clear_reports_for(target_type, target_id):
    db = await _db()
    await db.content_reports.delete_many({"target_type": target_type, "target_id": target_id})


# ---------- session-scoped fixtures ----------

@pytest.fixture(scope="module")
def rand():
    return uuid.uuid4().hex[:8]


@pytest.fixture(scope="module")
def owner(rand):
    """Throwaway user that owns a route + event to be reported."""
    email = f"qa_owner_{rand}@example.com"
    s = _mk_session()
    r = _register(s, email, "QA Owner")
    assert r.status_code in (200, 201), f"register owner failed: {r.status_code} {r.text}"
    # Some deployments auto-login on register — normalize by logging in.
    _login(s, email, "TestPass9!")

    # Create a public route
    pts = [{"lat": 37.77, "lng": -122.42}, {"lat": 37.78, "lng": -122.41}]
    rr = s.post(f"{API}/routes", json={
        "name": "QA Test Route",
        "description": "qa route for report tests",
        "points": pts,
        "visibility": "public",
        "source": "manual",
    })
    assert rr.status_code == 200, f"create route failed: {rr.status_code} {rr.text}"
    route_id = rr.json().get("id")

    # Create an event ~3 days out
    from datetime import datetime, timezone, timedelta
    start = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    er = s.post(f"{API}/events", json={
        "title": "QA Test Meet",
        "description": "qa event for report tests",
        "type": "Meet",
        "location": {"name": "QA Park", "lat": 37.77, "lng": -122.42, "precision": "exact"},
        "start_at": start,
    })
    assert er.status_code == 200, f"create event failed: {er.status_code} {er.text}"
    event_id = er.json().get("id")

    data = {"email": email, "session": s, "route_id": route_id, "event_id": event_id}
    yield data
    # teardown
    asyncio.run(_delete_user_and_data(email))


@pytest.fixture(scope="module")
def admin_user(rand):
    """Throwaway admin used for admin endpoint tests."""
    email = f"qa_admin_{rand}@example.com"
    s = _mk_session()
    r = _register(s, email, "QA Admin")
    assert r.status_code in (200, 201), f"register admin failed: {r.status_code} {r.text}"
    _login(s, email, "TestPass9!")
    asyncio.run(_grant_admin(email))
    # Re-login to refresh session claims (admin flag is derived server-side per request anyway)
    _login(s, email, "TestPass9!")
    yield {"email": email, "session": s}
    asyncio.run(_delete_user_and_data(email))


@pytest.fixture(scope="module")
def tester_session():
    s = _mk_session()
    r = _login(s, TESTER_EMAIL, TESTER_PASSWORD)
    if r.status_code != 200:
        pytest.skip(f"tester login failed: {r.status_code} {r.text}")
    return s


@pytest.fixture(scope="module", autouse=True)
def _clear_state():
    # Purge any leftover reports on the well-known targets before we begin.
    asyncio.run(_clear_reports_for("vehicle", FOUNDER_VEHICLE_ID))
    asyncio.run(_clear_reports_for("vehicle", TESTER_VEHICLE_ID))
    yield
    asyncio.run(_clear_reports_for("vehicle", FOUNDER_VEHICLE_ID))
    asyncio.run(_clear_reports_for("vehicle", TESTER_VEHICLE_ID))


# ---------- tests ----------

class TestReportSubmission:
    def test_report_vehicle_success(self, tester_session):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": FOUNDER_VEHICLE_ID, "reason": "Spam"
        })
        assert r.status_code == 200, r.text
        assert r.json() == {"reported": True}

    def test_report_route_success(self, tester_session, owner):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "route", "target_id": owner["route_id"], "reason": "Inappropriate"
        })
        assert r.status_code == 200, r.text
        assert r.json().get("reported") is True

    def test_report_event_success(self, tester_session, owner):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "event", "target_id": owner["event_id"], "reason": "Offensive"
        })
        assert r.status_code == 200, r.text
        assert r.json().get("reported") is True

    def test_report_missing_content_404(self, tester_session):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": "does_not_exist_xyz", "reason": "Spam"
        })
        assert r.status_code == 404, r.text

    def test_report_unauthenticated_denied(self):
        s = _mk_session()  # no cookies
        r = s.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": FOUNDER_VEHICLE_ID, "reason": "Spam"
        })
        assert r.status_code in (401, 403), r.text


class TestOwnContentBlocked:
    def test_cannot_report_own_vehicle(self, tester_session):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": TESTER_VEHICLE_ID, "reason": "Spam"
        })
        assert r.status_code == 400, r.text
        detail = r.json().get("detail", "")
        assert "own" in detail.lower(), detail

    def test_cannot_report_own_route(self, tester_session):
        # tester owns "Coastal Sunset Cruise"
        route = asyncio.run(_get_tester_route())
        assert route, "tester route missing"
        r = tester_session.post(f"{API}/report", json={
            "target_type": "route", "target_id": route, "reason": "Spam"
        })
        assert r.status_code == 400, r.text

    def test_cannot_report_own_event(self, tester_session):
        event = asyncio.run(_get_tester_event())
        assert event, "tester event missing"
        r = tester_session.post(f"{API}/report", json={
            "target_type": "event", "target_id": event, "reason": "Spam"
        })
        assert r.status_code == 400, r.text


async def _get_tester_route():
    db = await _db()
    d = await db.routes.find_one({"user_id": TESTER_UID}, {"_id": 0, "id": 1})
    return d["id"] if d else None


async def _get_tester_event():
    db = await _db()
    d = await db.events.find_one({"creator_id": TESTER_UID}, {"_id": 0, "id": 1})
    return d["id"] if d else None


class TestDedupe:
    def test_same_reporter_same_target_single_row(self, tester_session):
        # Ensure clean state for this target
        asyncio.run(_clear_reports_for("vehicle", FOUNDER_VEHICLE_ID))
        # First report
        r1 = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": FOUNDER_VEHICLE_ID, "reason": "Spam"
        })
        assert r1.status_code == 200
        # Second report (different reason)
        r2 = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": FOUNDER_VEHICLE_ID, "reason": "Offensive"
        })
        assert r2.status_code == 200

        count, reason = asyncio.run(_count_and_reason(TESTER_UID, "vehicle", FOUNDER_VEHICLE_ID))
        assert count == 1, f"expected dedupe -> 1 row, got {count}"
        assert reason == "Offensive", f"expected reason updated, got {reason}"


async def _count_and_reason(reporter_id, target_type, target_id):
    db = await _db()
    docs = await db.content_reports.find(
        {"reporter_id": reporter_id, "target_type": target_type, "target_id": target_id},
        {"_id": 0, "reason": 1},
    ).to_list(100)
    latest = docs[-1]["reason"] if docs else None
    return len(docs), latest


class TestAdminReportsAccess:
    def test_non_admin_forbidden(self, tester_session):
        r = tester_session.get(f"{API}/admin/reports")
        assert r.status_code == 403, r.text

    def test_unauthenticated_forbidden(self):
        s = _mk_session()
        r = s.get(f"{API}/admin/reports")
        assert r.status_code in (401, 403)

    def test_admin_can_list_reports(self, admin_user, tester_session, owner):
        # Ensure at least one report exists across all three types
        for tt, tid, reason in [
            ("vehicle", FOUNDER_VEHICLE_ID, "Spam"),
            ("route", owner["route_id"], "Inappropriate"),
            ("event", owner["event_id"], "Offensive"),
        ]:
            tester_session.post(f"{API}/report", json={"target_type": tt, "target_id": tid, "reason": reason})

        r = admin_user["session"].get(f"{API}/admin/reports")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "reports" in data
        groups = data["reports"]
        # Should have entries for all 3 content types.
        types_seen = {g["target_type"] for g in groups}
        assert {"vehicle", "route", "event"}.issubset(types_seen), f"missing types: {types_seen}"

        # Vehicle group should have count>=1 and content summary attached.
        v = next(g for g in groups if g["target_type"] == "vehicle" and g["target_id"] == FOUNDER_VEHICLE_ID)
        assert v["count"] >= 1
        assert v["content"] is not None
        assert "title" in v["content"]
        assert "owner_id" in v["content"]
        assert v["content"]["owner_id"] == FOUNDER_UID


class TestAdminClear:
    def test_clear_reports_removes_group(self, admin_user, tester_session):
        asyncio.run(_clear_reports_for("vehicle", FOUNDER_VEHICLE_ID))
        # create a report
        tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": FOUNDER_VEHICLE_ID, "reason": "Spam"
        })
        r = admin_user["session"].post(f"{API}/admin/reports/clear", json={
            "target_type": "vehicle", "target_id": FOUNDER_VEHICLE_ID
        })
        assert r.status_code == 200, r.text
        cleared = r.json().get("cleared", 0)
        assert cleared >= 1

        # After clearing, open reports list shouldn't include this target
        r2 = admin_user["session"].get(f"{API}/admin/reports")
        ids = [(g["target_type"], g["target_id"]) for g in r2.json()["reports"]]
        assert ("vehicle", FOUNDER_VEHICLE_ID) not in ids


class TestAdminDeleteReportedContent:
    def test_admin_delete_route(self, admin_user, owner, tester_session):
        # Create a fresh throwaway route by the owner user
        pts = [{"lat": 37.77, "lng": -122.42}, {"lat": 37.79, "lng": -122.40}]
        rr = owner["session"].post(f"{API}/routes", json={
            "name": "QA Delete Route", "points": pts, "visibility": "public", "source": "manual"
        })
        assert rr.status_code == 200
        rid = rr.json()["id"]

        # Report it as tester
        tester_session.post(f"{API}/report", json={"target_type": "route", "target_id": rid, "reason": "Spam"})

        # Admin delete
        dr = admin_user["session"].delete(f"{API}/routes/{rid}")
        assert dr.status_code in (200, 204), dr.text

        # Confirm the route is gone
        import asyncio as _a
        async def _gone():
            db = await _db()
            return await db.routes.find_one({"id": rid})
        assert _a.run(_gone()) is None


class TestLegacyEventReportRemoved:
    def test_events_report_endpoint_gone(self, tester_session, owner):
        # Old /events/{id}/report path should no longer exist.
        r = tester_session.post(f"{API}/events/{owner['event_id']}/report", json={"reason": "Spam"})
        assert r.status_code in (404, 405), f"expected legacy report endpoint to be removed, got {r.status_code}"
