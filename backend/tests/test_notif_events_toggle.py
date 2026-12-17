"""Events notification toggle: notifPrefs.events=False suppresses every event-type
notification (in-app + push go through the same gate); default/True still delivers."""
import asyncio
import os
import sys
import uuid

import pytest
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import run_app_coro  # noqa: E402

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]


@pytest.fixture()
def seeded():
    tag = uuid.uuid4().hex[:10]
    host, on_uid, off_uid, default_uid = (f"TEST_evtog_{n}_{tag}" for n in ("host", "on", "off", "def"))
    ev_id = f"TEST_evtog_ev_{tag}"
    users = [
        (host, {"events": True}), (on_uid, {"events": True}),
        (off_uid, {"events": False}), (default_uid, None),
    ]

    async def _setup():
        c = AsyncIOMotorClient(MONGO_URL)
        d = c[DB_NAME]
        for uid, prefs in users:
            doc = {"user_id": uid, "email": f"{uid.lower()}@example.com", "name": "TEST Evtog", "auth_provider": "email"}
            if prefs is not None:
                doc["preferences"] = {"notifPrefs": prefs}
            await d.users.insert_one(doc)
        await d.events.insert_one({"id": ev_id, "creator_id": host, "title": "TEST Toggle Meet", "status": "active"})
        await d.event_interest.insert_many([{"event_id": ev_id, "user_id": u} for u in (on_uid, off_uid, default_uid)])
        c.close()

    async def _teardown():
        c = AsyncIOMotorClient(MONGO_URL)
        d = c[DB_NAME]
        ids = [u for u, _ in users]
        await d.users.delete_many({"user_id": {"$in": ids}})
        await d.notifications.delete_many({"user_id": {"$in": ids}})
        await d.notification_log.delete_many({"user_id": {"$in": ids}})
        await d.events.delete_many({"id": ev_id})
        await d.event_interest.delete_many({"event_id": ev_id})
        c.close()

    asyncio.run(_setup())
    yield {"host": host, "on": on_uid, "off": off_uid, "default": default_uid, "ev": ev_id}
    asyncio.run(_teardown())


def _titles(uid):
    async def _q():
        c = AsyncIOMotorClient(MONGO_URL)
        rows = await c[DB_NAME].notifications.find({"user_id": uid}, {"_id": 0, "title": 1, "type": 1}).to_list(50)
        c.close()
        return rows
    return asyncio.run(_q())


def _set_host_events(uid, value):
    async def _u():
        c = AsyncIOMotorClient(MONGO_URL)
        await c[DB_NAME].users.update_one({"user_id": uid}, {"$set": {"preferences.notifPrefs.events": value}})
        c.close()
    asyncio.run(_u())


def test_events_toggle_gates_reminders_and_event_updates(seeded):
    from services import notifications as n
    ev = {"id": seeded["ev"], "creator_id": seeded["host"], "title": "TEST Toggle Meet"}

    async def _fire():
        for uid in (seeded["on"], seeded["off"], seeded["default"]):
            await n.notify_event_reminder(uid, ev["id"], ev["title"], dedupe_key=f"event_reminder:{ev['id']}:{uid}")
            await n.notify_event_starting(uid, ev["id"], ev["title"], dedupe_key=f"event_checkin:{ev['id']}:{uid}")
        await n.notify_host_update(ev, f"c_{uuid.uuid4().hex[:6]}", "Gates open at nine.")
        await n.notify_event_recap(ev)
        await n.notify_event_interest(ev["id"], seeded["on"])
    run_app_coro(_fire)

    expected = {"Event coming up!", "Starting soon", "Host update:", "Recap:"}
    for key in ("on", "default"):
        got = [r["title"] for r in _titles(seeded[key])]
        assert all(any(t.startswith(p) for t in got) for p in expected), f"{key} missed event alerts: {got}"
    assert _titles(seeded["off"]) == [], "events=False must suppress every event notification"
    assert [r["title"] for r in _titles(seeded["host"])] == ["New interest in your event!"]


def test_events_toggle_gates_host_rollups(seeded):
    from services import notifications as n
    _set_host_events(seeded["host"], False)
    run_app_coro(lambda: n.notify_event_interest(seeded["ev"], seeded["on"]))
    assert _titles(seeded["host"]) == [], "host with events=False must not get interest roll-ups"


def test_settings_schema_accepts_events_key():
    from models.schemas import SettingsUpdate
    assert SettingsUpdate(notifPrefs={"events": False}).notifPrefs == {"events": False}
