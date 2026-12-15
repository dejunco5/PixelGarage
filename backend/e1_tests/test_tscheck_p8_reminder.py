from conftest import tsuser, mdb
from p8_helpers import plant, set_tz, evening_tz
import datetime as dt
from zoneinfo import ZoneInfo

def _today(tz): return dt.datetime.now(ZoneInfo(tz)).date()

def test_both_at_risk_one_notification():
    tz = evening_tz(); c = tsuser(); set_tz(c, tz)
    y = (_today(tz) - dt.timedelta(days=1)).isoformat()
    mdb.users.update_one({"user_id": c.user_id}, {"$set": {"quest_streak": {"count": 4, "last_date": y}}})
    plant(c, "p8rem", tz, [1, 2, 3])
    for _ in range(3):
        r = c.get("/quests/today").json()
    assert sorted(r["at_risk"]) == ["quest", "spotting"], r["at_risk"]
    n = list(mdb.notifications.find({"user_id": c.user_id, "type": "streak_risk"}))
    assert len(n) == 1, n
    assert n[0]["title"] == "Keep your streaks alive" and "spotting" in n[0]["body"] and "quest" in n[0]["body"]

def test_only_quest_at_risk():
    tz = evening_tz(); c = tsuser(); set_tz(c, tz)
    y = (_today(tz) - dt.timedelta(days=1)).isoformat()
    mdb.users.update_one({"user_id": c.user_id}, {"$set": {"quest_streak": {"count": 2, "last_date": y}}})
    plant(c, "p8remq", tz, [0, 1])
    r = c.get("/quests/today").json()
    assert r["at_risk"] == ["quest"], r["at_risk"]
    n = list(mdb.notifications.find({"user_id": c.user_id, "type": "streak_risk"}))
    assert len(n) == 1 and "spotting" not in n[0]["body"], n
