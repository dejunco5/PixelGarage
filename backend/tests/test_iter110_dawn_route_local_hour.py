"""Iter 110 - Dawn-drive quest uses driven_local_hour (not UTC).

Covers:
  * POST /api/routes accepts + stores driven_local_hour (0-23)
  * route_dawn quest completes for driven_local_hour=7, NOT for =14
  * Old route without driven_local_hour field doesn't crash quest eval
  * /api/quests/today still returns a valid quest set
"""
import os
import random
import string
import asyncio
import pytest
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"


def _rand(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def _register():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"qa_pgtest+{_rand()}@example.com"
    r = s.post(f"{API}/auth/register", json={
        "email": email, "password": "TestPass9!", "name": f"QA {_rand(4)}",
    })
    assert r.status_code in (200, 201), f"register failed: {r.status_code} {r.text[:400]}"
    s.email = email
    me = s.get(f"{API}/auth/me").json()
    s.user_id = me["user_id"]
    return s


async def _force_route_dawn_quest(user_id: str):
    """Directly seed the user's quest_state so route_dawn is active."""
    from motor.motor_asyncio import AsyncIOMotorClient
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo
    c = AsyncIOMotorClient(os.environ["MONGO_URL"])
    db = c[os.environ["DB_NAME"]]
    # Determine today's date in user's tz (or UTC fallback)
    u = await db.users.find_one({"user_id": user_id}, {"_id": 0, "timezone": 1})
    tz = timezone.utc
    if u and u.get("timezone"):
        try:
            tz = ZoneInfo(u["timezone"])
        except Exception:
            pass
    today = datetime.now(tz).strftime("%Y-%m-%d")
    state = {
        "date": today,
        "quests": [
            {"id": "scan_any", "text": "Scan & collect any vehicle",
             "icon": "ImagePlus", "cat": "scan", "done": False},
            {"id": "route_dawn", "text": "Log a route started before 9am",
             "icon": "Milestone", "cat": "route", "done": False},
        ],
        "reroll_used": False,
    }
    await db.users.update_one({"user_id": user_id}, {"$set": {"quest_state": state}})
    return today


def _route_payload(driven_local_hour=None, include_hour_field=True):
    p = {
        "name": f"TEST_route {_rand(4)}",
        "description": None,
        "points": [
            {"lat": 34.05, "lng": -118.24},
            {"lat": 34.06, "lng": -118.25},
            {"lat": 34.07, "lng": -118.26},
        ],
        "duration_sec": 600,
        "source": "manual",
        "visibility": "private",
        "driven_at": "2026-01-15T12:00:00Z",
        "tags": ["chill"],
    }
    if include_hour_field:
        p["driven_local_hour"] = driven_local_hour
    return p


@pytest.fixture(scope="module")
def sess():
    s = _register()
    yield s
    try:
        s.delete(f"{API}/account")
    except Exception:
        pass


class TestDrivenLocalHourStorage:
    def test_create_route_stores_hour_7(self, sess):
        r = sess.post(f"{API}/routes", json=_route_payload(driven_local_hour=7))
        assert r.status_code == 200, r.text
        data = r.json()
        assert "id" in data
        rid = data["id"]
        # Fetch via GET and confirm persistence
        g = sess.get(f"{API}/routes/{rid}")
        assert g.status_code == 200, g.text
        assert g.json().get("driven_local_hour") == 7
        # Cleanup this route to keep isolation
        sess.delete(f"{API}/routes/{rid}")

    def test_create_route_stores_hour_14(self, sess):
        r = sess.post(f"{API}/routes", json=_route_payload(driven_local_hour=14))
        assert r.status_code == 200, r.text
        rid = r.json()["id"]
        g = sess.get(f"{API}/routes/{rid}")
        assert g.status_code == 200
        assert g.json().get("driven_local_hour") == 14
        sess.delete(f"{API}/routes/{rid}")

    def test_create_route_without_hour_field(self, sess):
        payload = _route_payload(include_hour_field=False)
        r = sess.post(f"{API}/routes", json=payload)
        assert r.status_code == 200, r.text
        rid = r.json()["id"]
        g = sess.get(f"{API}/routes/{rid}")
        assert g.status_code == 200
        # None / missing is acceptable
        assert g.json().get("driven_local_hour") in (None,)
        sess.delete(f"{API}/routes/{rid}")

    def test_invalid_hour_rejected(self, sess):
        # Out of range should be rejected by pydantic
        r = sess.post(f"{API}/routes", json=_route_payload(driven_local_hour=25))
        assert r.status_code in (400, 422), r.text


class TestDawnQuestLocalHour:
    def test_hour_7_completes_route_dawn(self, sess):
        # Seed route_dawn as user's active daily route quest
        today = asyncio.run(_force_route_dawn_quest(sess.user_id))
        r = sess.post(f"{API}/routes", json=_route_payload(driven_local_hour=7))
        assert r.status_code == 200, r.text
        data = r.json()
        completed_ids = [q.get("id") for q in (data.get("completed_quests") or [])]
        assert "route_dawn" in completed_ids, (
            f"route_dawn should be completed for hour=7. Got: {completed_ids}"
        )
        # Confirm via /quests/today that it's marked done
        tq = sess.get(f"{API}/quests/today").json()
        route_q = next((q for q in tq["quests"] if q["cat"] == "route"), None)
        assert route_q and route_q.get("id") == "route_dawn"
        assert route_q.get("done") is True
        # Cleanup route
        sess.delete(f"{API}/routes/{data['id']}")

    def test_hour_14_does_not_complete_route_dawn(self, sess):
        # Re-seed a fresh route_dawn quest (undo previous done)
        asyncio.run(_force_route_dawn_quest(sess.user_id))
        r = sess.post(f"{API}/routes", json=_route_payload(driven_local_hour=14))
        assert r.status_code == 200, r.text
        data = r.json()
        completed_ids = [q.get("id") for q in (data.get("completed_quests") or [])]
        assert "route_dawn" not in completed_ids, (
            f"route_dawn should NOT complete for hour=14. Got: {completed_ids}"
        )
        # Confirm /quests/today still has it not-done
        tq = sess.get(f"{API}/quests/today").json()
        route_q = next((q for q in tq["quests"] if q["cat"] == "route"), None)
        assert route_q and route_q.get("id") == "route_dawn"
        assert route_q.get("done") is False
        sess.delete(f"{API}/routes/{data['id']}")

    def test_old_route_without_hour_field_safe(self, sess):
        """Route lacking driven_local_hour must not crash quest evaluation.
        The safe fallback is: derive hour from driven_at (UTC) or return False,
        without any 500. Here driven_at UTC hour=12 -> route_dawn should NOT complete."""
        asyncio.run(_force_route_dawn_quest(sess.user_id))
        payload = _route_payload(include_hour_field=False)
        # driven_at 2026-01-15T12:00:00Z -> UTC hour 12, > 9 => not dawn
        r = sess.post(f"{API}/routes", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        completed_ids = [q.get("id") for q in (data.get("completed_quests") or [])]
        assert "route_dawn" not in completed_ids
        sess.delete(f"{API}/routes/{data['id']}")


class TestQuestsTodayRegression:
    def test_quests_today_returns_valid_structure(self, sess):
        r = sess.get(f"{API}/quests/today")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "date" in data
        assert "quests" in data and len(data["quests"]) == 2
        assert "streak" in data
        assert "reroll_used" in data
