"""Phase 8: spotting streak + shared streak-risk reminder (REQ-86..96, Q-17, Q-18)."""
import asyncio
import os
import random
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from motor.motor_asyncio import AsyncIOMotorClient

from badges import spotting_streak, evaluate_badges
from conftest import MONGO_URL, DB_NAME, seed_car_record
from services.streaks import streaks_at_risk

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
NOW = datetime(2026, 12, 15, 20, 0, tzinfo=timezone.utc)


def _rec(dt, **kw):
    return {"make": "Porsche", "vehicle_type": "Car", "created_at": dt.isoformat(), **kw}


def _days_ago(n, now=NOW, hour=12):
    return (now - timedelta(days=n)).replace(hour=hour, minute=0)


def test_four_days_including_today():
    s = spotting_streak([_rec(_days_ago(i)) for i in range(4)], None, NOW)
    assert s == {"current": 4, "best": 4, "today_done": True}


def test_alive_from_yesterday_not_today():
    s = spotting_streak([_rec(_days_ago(i)) for i in (1, 2, 3)], None, NOW)
    assert s == {"current": 3, "best": 3, "today_done": False}
    assert streaks_at_risk(s, 0, True) == ["spotting"]


def test_broken_two_days_ago_keeps_best():
    s = spotting_streak([_rec(_days_ago(i)) for i in (2, 3, 4)], None, NOW)
    assert s["current"] == 0 and s["best"] == 3
    assert streaks_at_risk(s, 0, False) == []


def test_unidentified_records_do_not_count():
    s = spotting_streak([_rec(_days_ago(0), make="unknown", vehicle_type="")], None, NOW)
    assert s["current"] == 0


def test_timezone_utc_minus_8_late_evening():
    tz = "Etc/GMT+8"  # fixed UTC-8
    local_2330 = datetime(2026, 12, 14, 23, 30, tzinfo=ZoneInfo(tz))  # = 07:30 UTC on the 15th
    now = datetime(2026, 12, 15, 4, 0, tzinfo=ZoneInfo(tz))
    recs = [_rec(local_2330.astimezone(timezone.utc)), _rec(datetime(2026, 12, 13, 20, 0, tzinfo=timezone.utc))]
    s = spotting_streak(recs, tz, now)
    assert s == {"current": 2, "best": 2, "today_done": False}  # Dec 13 + Dec 14 local; Dec 15 not yet
    assert spotting_streak(recs, None, now)["today_done"] is True  # UTC would wrongly put it on the 15th


def test_quest_and_both_at_risk():
    spot = {"current": 3, "best": 5, "today_done": False}
    assert streaks_at_risk(spot, 4, False) == ["spotting", "quest"]
    assert streaks_at_risk({**spot, "today_done": True}, 4, False) == ["quest"]
    assert streaks_at_risk(spot, 4, True) == ["spotting"]


@pytest.mark.parametrize("tz", [None, "Etc/GMT+8", "Asia/Tokyo"])
def test_q17_best_agrees_with_badges(tz):
    rng = random.Random(f"q17-{tz}")
    for _ in range(150):
        start = NOW - timedelta(days=rng.randint(0, 60))
        recs = [_rec(start - timedelta(days=d, hours=rng.randint(0, 23), minutes=rng.randint(0, 59)))
                for d in range(80) if rng.random() < rng.choice((0.5, 0.8, 0.95))]
        best = spotting_streak(recs, tz, NOW)["best"]
        earned = evaluate_badges(recs, tz=tz)
        for t in (3, 7, 30):
            assert (f"streak_{t}" in earned) == (best >= t), (tz, best, t)


# --- API: profile + quests/today on a fresh account -----------------------------

def _db(fn):
    async def go():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            return await fn(c[DB_NAME])
        finally:
            c.close()
    return asyncio.run(go())


def _evening_tz():
    for tz in ("Pacific/Kiritimati", "Pacific/Auckland", "Asia/Tokyo", "Asia/Kolkata", "Europe/Berlin", "UTC",
               "America/Sao_Paulo", "America/New_York", "America/Denver", "America/Los_Angeles", "Pacific/Honolulu"):
        if 18 <= datetime.now(ZoneInfo(tz)).hour <= 23:
            return tz
    raise RuntimeError("no evening timezone")


def _seed_days(uid, tz, days, **kw):
    now_local = datetime.now(ZoneInfo(tz))
    out = []
    for d in days:
        local = (now_local - timedelta(days=d)).replace(hour=1 if d == 0 else 12, minute=0)
        out.append(seed_car_record(uid, created_at=local.astimezone(timezone.utc).isoformat(), **kw))
    return out


def _risk_items(client):
    r = client.get(f"{BASE_URL}/api/notifications")
    assert r.status_code == 200, r.text
    return [it for it in r.json()["items"] if it["type"] == "streak_risk"]


def test_q18_both_at_risk_one_notification(fresh_user_client):
    uid, tz = fresh_user_client.user_id, _evening_tz()
    yday = (datetime.now(ZoneInfo(tz)) - timedelta(days=1)).strftime("%Y-%m-%d")
    _db(lambda db: db.users.update_one({"user_id": uid}, {"$set": {
        "timezone": tz, "quest_streak": {"count": 2, "last_date": yday}, "quest_streak_best": 2},
        "$unset": {"quest_state": ""}}))
    _seed_days(uid, tz, (1, 2, 3))
    for _ in range(4):
        r = fresh_user_client.get(f"{BASE_URL}/api/quests/today")
        assert r.status_code == 200
    data = r.json()
    assert data["at_risk"] == ["spotting", "quest"]
    assert data["spotting_streak"]["current"] == 3 and data["quest_streak_current"] == 2
    items = _risk_items(fresh_user_client)
    assert len(items) == 1, items
    assert items[0]["title"] == "Keep your streaks alive"
    assert "spotting streak" in items[0]["body"] and "quest streak" in items[0]["body"]


def test_only_quest_at_risk_and_photo_only_excluded(fresh_user_client):
    uid, tz = fresh_user_client.user_id, _evening_tz()
    yday = (datetime.now(ZoneInfo(tz)) - timedelta(days=1)).strftime("%Y-%m-%d")
    _db(lambda db: db.users.update_one({"user_id": uid}, {"$set": {
        "timezone": tz, "quest_streak": {"count": 5, "last_date": yday}}, "$unset": {"quest_state": ""}}))
    _seed_days(uid, tz, (1, 2))
    _seed_days(uid, tz, (0,), collected=False)  # photo-only today: must not count
    st = fresh_user_client.get(f"{BASE_URL}/api/profile").json()["stats"]  # profile never notifies
    assert (st["spotting_streak"], st["spotting_streak_best"], st["spotting_today_done"]) == (2, 2, False)
    _seed_days(uid, tz, (0,))  # now collect one today
    r = fresh_user_client.get(f"{BASE_URL}/api/quests/today").json()
    assert r["spotting_streak"]["current"] == 3 and r["at_risk"] == ["quest"]
    items = _risk_items(fresh_user_client)
    assert len(items) == 1 and "quest streak" in items[0]["body"] and "spotting" not in items[0]["body"]


def test_stale_quest_streak_reads_zero(fresh_user_client):
    uid = fresh_user_client.user_id
    _db(lambda db: db.users.update_one({"user_id": uid}, {"$set": {
        "quest_streak": {"count": 9, "last_date": "2026-01-01"}, "quest_streak_best": 9}}))
    stats = fresh_user_client.get(f"{BASE_URL}/api/profile").json()["stats"]
    assert stats["quest_streak"] == 0 and stats["quest_streak_best"] == 9
    assert stats["spotting_streak"] == 0 and stats["spotting_streak_best"] == 0


def test_delete_middle_day_recomputes_and_badges_agree(fresh_user_client):
    uid = fresh_user_client.user_id
    _db(lambda db: db.users.update_one({"user_id": uid}, {"$set": {"timezone": "UTC"}}))
    recs = _seed_days(uid, "UTC", range(7))
    # Earn the badges via the normal recompute: deleting a same-day duplicate runs it.
    dup = seed_car_record(uid, created_at=recs[6]["created_at"])
    r = fresh_user_client.delete(f"{BASE_URL}/api/garage/{dup['id']}")
    assert r.status_code == 200, r.text
    prof = fresh_user_client.get(f"{BASE_URL}/api/profile").json()
    assert prof["stats"]["spotting_streak"] == 7 and prof["stats"]["spotting_streak_best"] == 7
    earned = {b["id"] for b in prof["badges"] if b["earned"]}
    assert {"streak_3", "streak_7"} <= earned
    r = fresh_user_client.delete(f"{BASE_URL}/api/garage/{recs[3]['id']}")
    assert r.status_code == 200, r.text
    prof = fresh_user_client.get(f"{BASE_URL}/api/profile").json()
    st = prof["stats"]
    assert st["spotting_streak"] == 3 and st["spotting_streak_best"] == 3
    earned = {b["id"] for b in prof["badges"] if b["earned"]}
    assert "streak_3" in earned and "streak_7" not in earned
    prog = {b["id"]: b["progress"] for b in prof["badges"]}
    assert prog["streak_7"]["current"] == st["spotting_streak_best"]
