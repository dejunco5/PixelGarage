"""Regression test for the production bug:

The 'Daily quests waiting' / "Don't lose your streak!" (type=streak_risk)
notification repopulated every time the user navigated to Home — even after
they cleared/deleted it.

Root cause: GET /api/quests/today unconditionally called notify_streak_risk()
when local_hour >= 18 and today's quests were not all done. notify() dedupes
by checking whether a notification row with dedupe_key='streak_risk:<date>'
STILL EXISTS; once the user cleared the notification that row was gone, so the
next /quests/today call re-created it.

Fix: guard the nudge with a per-day `quest_state.risk_nudged` flag, set to
True the first time the nudge is fired for the day. Clearing the notification
no longer causes recreation on repeated /quests/today calls within the same
local day. quest_state regenerates on a new local day, so the nudge still
fires once per new day.

The time-gate (local_hour >= 18) is satisfied deterministically by writing a
user `timezone` in Mongo whose current local hour is in [18, 23]. 'quests not
all done' is satisfied by the fact that a brand-new user has no scans/routes.
"""
import asyncio
import os
import uuid

import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient
from zoneinfo import ZoneInfo
from datetime import datetime, timezone

from conftest import MONGO_URL, DB_NAME

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


# ---------------- helpers ---------------------------------------------------

def _pick_evening_timezone() -> str:
    """Return an IANA timezone where the CURRENT local hour is in [18, 23].

    Walks a handful of common zones across the globe so the test is wall-clock
    independent. Fails loudly (not silently skips) if none match — that would
    be a timezone-math bug worth investigating."""
    candidates = [
        "Pacific/Kiritimati",      # UTC+14
        "Pacific/Auckland",        # UTC+12/13
        "Pacific/Fiji",            # UTC+12/13
        "Asia/Tokyo",              # UTC+9
        "Asia/Shanghai",           # UTC+8
        "Asia/Kolkata",            # UTC+5:30
        "Europe/Moscow",           # UTC+3
        "Europe/Berlin",           # UTC+1/2
        "UTC",
        "America/Sao_Paulo",       # UTC-3
        "America/New_York",        # UTC-5/4
        "America/Chicago",         # UTC-6/5
        "America/Denver",          # UTC-7/6
        "America/Los_Angeles",     # UTC-8/7
        "America/Anchorage",       # UTC-9/8
        "Pacific/Honolulu",        # UTC-10
    ]
    for tz in candidates:
        if 18 <= datetime.now(ZoneInfo(tz)).hour <= 23:
            return tz
    raise RuntimeError("No candidate timezone currently has local hour in [18, 23]")


async def _set_user_tz_and_clear_quest_state(user_id: str, tzname: str):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        await c[DB_NAME].users.update_one(
            {"user_id": user_id},
            {"$set": {"timezone": tzname}, "$unset": {"quest_state": ""}},
        )
    finally:
        c.close()


async def _get_user_fields(user_id: str, fields: dict):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        return await c[DB_NAME].users.find_one({"user_id": user_id}, {"_id": 0, **fields})
    finally:
        c.close()


async def _force_prev_day(user_id: str, tzname: str):
    """Simulate a new local day having rolled over: set quest_state.date to
    yesterday (in the user's tz) WITHOUT touching anything else. ensure_today
    will see a stale date and regenerate state, dropping risk_nudged."""
    yesterday = (datetime.now(ZoneInfo(tzname))).date().toordinal() - 1
    from datetime import date as _date
    yday = _date.fromordinal(yesterday).strftime("%Y-%m-%d")
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        await c[DB_NAME].users.update_one(
            {"user_id": user_id},
            {"$set": {"quest_state.date": yday}},
        )
        # Only quest_state's date is faked, so the regenerated state still carries today's date and
        # its dedupe key; the permanent notification_log would (correctly) block that key. Drop it
        # to stand in for the next real day's distinct key.
        await c[DB_NAME].notification_log.delete_many({"user_id": user_id, "dedupe_key": {"$regex": "^streak_risk:"}})
    finally:
        c.close()


def _streak_risk_items(client) -> list:
    r = client.get(f"{BASE_URL}/api/notifications")
    assert r.status_code == 200, r.text
    return [it for it in r.json()["items"] if it["type"] == "streak_risk"]


def _call_quests_today(client):
    r = client.get(f"{BASE_URL}/api/quests/today")
    assert r.status_code == 200, r.text
    return r.json()


def _clear_all(client):
    r = client.delete(f"{BASE_URL}/api/notifications")
    assert r.status_code == 200, r.text


# ---------------- test class -----------------------------------------------

class TestStreakRiskNoRepopulate:
    def test_streak_risk_does_not_repopulate_after_clear_same_day(self, fresh_user_client):
        tzname = _pick_evening_timezone()
        uid = fresh_user_client.user_id  # type: ignore[attr-defined]
        asyncio.run(_set_user_tz_and_clear_quest_state(uid, tzname))

        # 1st call: fires nudge
        _call_quests_today(fresh_user_client)
        risk_after_first = _streak_risk_items(fresh_user_client)
        assert len(risk_after_first) == 1, (
            f"Expected exactly 1 streak_risk notification after first /quests/today, "
            f"got {len(risk_after_first)}: {risk_after_first}"
        )
        assert risk_after_first[0]["title"] in (
            "Daily quests waiting",
            "Don't lose your streak!",
        )

        # Verify server-side flag was persisted
        user_doc = asyncio.run(_get_user_fields(uid, {"quest_state": 1}))
        assert (user_doc.get("quest_state") or {}).get("risk_nudged") is True, (
            f"Expected quest_state.risk_nudged=True, got: {user_doc.get('quest_state')}"
        )

        # Clear all notifications (simulating the user swiping away the nudge)
        _clear_all(fresh_user_client)
        assert _streak_risk_items(fresh_user_client) == []

        # 2nd and 3rd /quests/today calls — must NOT recreate the nudge
        _call_quests_today(fresh_user_client)
        risk_after_second = _streak_risk_items(fresh_user_client)
        assert risk_after_second == [], (
            f"BUG: streak_risk notification repopulated after clear. Got: {risk_after_second}"
        )

        _call_quests_today(fresh_user_client)
        risk_after_third = _streak_risk_items(fresh_user_client)
        assert risk_after_third == [], (
            f"BUG: streak_risk notification repopulated on repeated /quests/today. "
            f"Got: {risk_after_third}"
        )

    def test_streak_risk_fires_again_on_new_local_day(self, fresh_user_client):
        """quest_state regenerates on a new local day, so the per-day flag
        resets and the nudge fires once on the new day."""
        tzname = _pick_evening_timezone()
        uid = fresh_user_client.user_id  # type: ignore[attr-defined]
        asyncio.run(_set_user_tz_and_clear_quest_state(uid, tzname))

        # Day 1: fire nudge
        _call_quests_today(fresh_user_client)
        assert len(_streak_risk_items(fresh_user_client)) == 1
        _clear_all(fresh_user_client)

        # Verify repeated same-day calls don't repopulate
        _call_quests_today(fresh_user_client)
        assert _streak_risk_items(fresh_user_client) == []

        # Simulate a new local day: back-date quest_state.date to yesterday.
        # ensure_today will see date mismatch and rebuild quest_state (no
        # risk_nudged flag in the new state) — so the nudge is allowed again.
        asyncio.run(_force_prev_day(uid, tzname))

        # Also delete the stale 'streak_risk:<yesterday>' dedupe row so a new
        # day's row can be inserted (the dedupe key includes the date, so this
        # is just hygiene for the test, not strictly required).
        _clear_all(fresh_user_client)

        _call_quests_today(fresh_user_client)
        risk_new_day = _streak_risk_items(fresh_user_client)
        assert len(risk_new_day) == 1, (
            f"Expected 1 streak_risk on new local day, got {len(risk_new_day)}: {risk_new_day}"
        )

        # Verify risk_nudged is set again for the new day
        user_doc = asyncio.run(_get_user_fields(uid, {"quest_state": 1}))
        assert (user_doc.get("quest_state") or {}).get("risk_nudged") is True

    def test_streak_risk_no_recreation_in_rapid_succession(self, fresh_user_client):
        """Rapidly hammer /quests/today (like the SPA re-mounting Home) and
        assert still only 1 streak_risk — even without an intervening clear."""
        tzname = _pick_evening_timezone()
        uid = fresh_user_client.user_id  # type: ignore[attr-defined]
        asyncio.run(_set_user_tz_and_clear_quest_state(uid, tzname))

        for _ in range(5):
            _call_quests_today(fresh_user_client)

        risk = _streak_risk_items(fresh_user_client)
        assert len(risk) == 1, f"Expected exactly 1 streak_risk after 5 calls, got {len(risk)}"
