"""Spotting streak (collected vehicles, same rule as the streak_3/7/30 badges) + quest streak status."""
from core.db import db
from badges import spotting_streak
from services.quests import _today_for, _yesterday

_FIELDS = {"_id": 0, "make": 1, "vehicle_type": 1, "created_at": 1}


async def spotting_streak_for(user: dict) -> dict:
    records = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}}, _FIELDS).to_list(20000)
    return spotting_streak(records, user.get("timezone"))


def quest_streak_current(user: dict) -> int:
    """Stored count only while still alive (last completed today or yesterday, local day)."""
    s = user.get("quest_streak") or {}
    today = _today_for(user)
    return int(s.get("count") or 0) if s.get("last_date") in (today, _yesterday(today)) else 0


def streaks_at_risk(spot: dict, quest_current: int, quests_done: bool) -> list[str]:
    risk = []
    if spot["current"] > 0 and not spot["today_done"]:
        risk.append("spotting")
    if quest_current > 0 and not quests_done:
        risk.append("quest")
    return risk
