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

All accounts here are self-seeded throwaways — no dependency on any specific
pre-existing account or vehicle (the old hardcoded tester@pixelgarage.app and
the real owner's vehicle id have both been removed/rotated since this file
was written, and reporting content against the real owner's account is
avoided on principle even though it's non-destructive).
"""

import os
import uuid
import asyncio
import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")


# ---------- helpers ----------

async def _db():
    c = AsyncIOMotorClient(MONGO_URL)
    return c[DB_NAME]


async def _grant_admin(email):
    db = await _db()
    await db.users.update_one({"email": email}, {"$set": {"is_admin": True}})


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
    register_and_verify(email, name="QA Owner")
    s = login_session(email)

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
        "location": {"name": "QA Park", "lat": 37.77, "lng": -122.42, "precision": "exact", "address": "1 Test Street, Testville"},
        "start_at": start,
    })
    assert er.status_code == 200, f"create event failed: {er.status_code} {er.text}"
    event_id = er.json().get("id")

    data = {"email": email, "session": s, "route_id": route_id, "event_id": event_id}
    yield data
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def admin_user(rand):
    """Throwaway admin used for admin endpoint tests."""
    email = f"qa_admin_{rand}@example.com"
    register_and_verify(email, name="QA Admin")
    s = login_session(email)
    _run(_grant_admin(email))
    # Re-login to refresh session claims (admin flag is derived server-side per request anyway)
    s = login_session(email)
    yield {"email": email, "session": s}
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def tester(rand):
    """Throwaway 'reporter' user — also owns a vehicle/route/event of its own,
    used for the own-content-blocked tests."""
    email = f"qa_tester_{rand}@example.com"
    register_and_verify(email, name="QA Tester")
    s = login_session(email)
    vehicle = seed_car_record(s.user_id, make="Toyota", model="Corolla")

    pts = [{"lat": 40.0, "lng": -74.0}, {"lat": 40.01, "lng": -74.01}]
    rr = s.post(f"{API}/routes", json={
        "name": "Tester Own Route", "points": pts, "visibility": "public", "source": "manual",
    })
    assert rr.status_code == 200, rr.text
    route_id = rr.json()["id"]

    from datetime import datetime, timezone, timedelta
    start = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    er = s.post(f"{API}/events", json={
        "title": "Tester Own Meet", "type": "Meet",
        "location": {"name": "Tester Spot", "lat": 40.0, "lng": -74.0, "precision": "exact", "address": "1 Test Street, Testville"},
        "start_at": start,
    })
    assert er.status_code == 200, er.text
    event_id = er.json()["id"]

    data = {
        "email": email, "session": s, "vehicle_id": vehicle["id"],
        "route_id": route_id, "event_id": event_id,
    }
    yield data
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def tester_session(tester):
    return tester["session"]


@pytest.fixture(scope="module")
def target(rand):
    """Throwaway 'victim' user whose vehicle gets reported by tester — a
    stand-in for what used to be a specific real owner-owned vehicle."""
    email = f"qa_target_{rand}@example.com"
    register_and_verify(email, name="QA Target")
    s = login_session(email)
    vehicle = seed_car_record(s.user_id, make="Ferrari", model="488")
    data = {"email": email, "session": s, "user_id": s.user_id, "vehicle_id": vehicle["id"]}
    yield data
    _run(_cleanup_user(email))


@pytest.fixture(scope="module", autouse=True)
def _clear_state(tester, target):
    # Purge any leftover reports on these targets before we begin.
    _run(_clear_reports_for("vehicle", target["vehicle_id"]))
    _run(_clear_reports_for("vehicle", tester["vehicle_id"]))
    yield
    _run(_clear_reports_for("vehicle", target["vehicle_id"]))
    _run(_clear_reports_for("vehicle", tester["vehicle_id"]))


# ---------- tests ----------

class TestReportSubmission:
    def test_report_vehicle_success(self, tester_session, target):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": target["vehicle_id"], "reason": "Spam"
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
        s = requests.Session()  # no cookies
        r = s.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": "any-id", "reason": "Spam"
        })
        assert r.status_code in (401, 403), r.text


class TestOwnContentBlocked:
    def test_cannot_report_own_vehicle(self, tester_session, tester):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": tester["vehicle_id"], "reason": "Spam"
        })
        assert r.status_code == 400, r.text
        detail = r.json().get("detail", "")
        assert "own" in detail.lower(), detail

    def test_cannot_report_own_route(self, tester_session, tester):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "route", "target_id": tester["route_id"], "reason": "Spam"
        })
        assert r.status_code == 400, r.text

    def test_cannot_report_own_event(self, tester_session, tester):
        r = tester_session.post(f"{API}/report", json={
            "target_type": "event", "target_id": tester["event_id"], "reason": "Spam"
        })
        assert r.status_code == 400, r.text


class TestDedupe:
    def test_same_reporter_same_target_single_row(self, tester_session, tester, target):
        # Ensure clean state for this target
        _run(_clear_reports_for("vehicle", target["vehicle_id"]))
        # First report
        r1 = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": target["vehicle_id"], "reason": "Spam"
        })
        assert r1.status_code == 200
        # Second report (different reason)
        r2 = tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": target["vehicle_id"], "reason": "Offensive"
        })
        assert r2.status_code == 200
        # Repeat reports are acknowledged as "already reported" and keep the first reason
        # (CHANGELOG 2026-12-13 "repeat reports say 'already reported'").
        assert r2.json().get("already_reported") is True, r2.text

        count, reason = _run(_count_and_reason(tester["session"].user_id, "vehicle", target["vehicle_id"]))
        assert count == 1, f"expected dedupe -> 1 row, got {count}"
        assert reason == "Spam", f"expected first reason kept, got {reason}"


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
        s = requests.Session()
        r = s.get(f"{API}/admin/reports")
        assert r.status_code in (401, 403)

    def test_admin_can_list_reports(self, admin_user, tester_session, owner, target):
        # Ensure at least one report exists across all three types
        for tt, tid, reason in [
            ("vehicle", target["vehicle_id"], "Spam"),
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
        v = next(g for g in groups if g["target_type"] == "vehicle" and g["target_id"] == target["vehicle_id"])
        assert v["count"] >= 1
        assert v["content"] is not None
        assert "title" in v["content"]
        assert "owner_id" in v["content"]
        assert v["content"]["owner_id"] == target["user_id"]


class TestAdminClear:
    def test_clear_reports_removes_group(self, admin_user, tester_session, target):
        _run(_clear_reports_for("vehicle", target["vehicle_id"]))
        # create a report
        tester_session.post(f"{API}/report", json={
            "target_type": "vehicle", "target_id": target["vehicle_id"], "reason": "Spam"
        })
        r = admin_user["session"].post(f"{API}/admin/reports/clear", json={
            "target_type": "vehicle", "target_id": target["vehicle_id"]
        })
        assert r.status_code == 200, r.text
        cleared = r.json().get("cleared", 0)
        assert cleared >= 1

        # After clearing, open reports list shouldn't include this target
        r2 = admin_user["session"].get(f"{API}/admin/reports")
        ids = [(g["target_type"], g["target_id"]) for g in r2.json()["reports"]]
        assert ("vehicle", target["vehicle_id"]) not in ids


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
        async def _gone():
            db = await _db()
            return await db.routes.find_one({"id": rid})
        assert _run(_gone()) is None


class TestLegacyEventReportRemoved:
    def test_events_report_endpoint_gone(self, tester_session, owner):
        # Old /events/{id}/report path should no longer exist.
        r = tester_session.post(f"{API}/events/{owner['event_id']}/report", json={"reason": "Spam"})
        assert r.status_code in (404, 405), f"expected legacy report endpoint to be removed, got {r.status_code}"
