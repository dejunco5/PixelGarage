"""Spotlight Spotter retirement (owner, 2026-12): the badge leaves the catalogue, holders lose it and its badge XP
(level recomputed, no level-down notice), its unlock notifications go, the 30-per-hit spotlight XP stays, re-run = no-op."""
import os
import sys
import uuid

from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import register_and_verify, run_app_coro  # noqa: E402

import badges  # noqa: E402
from services.leveling import TIER_XP, level_from_xp  # noqa: E402

DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
BID = "spotlight_spotter"


def _retire():
    async def go():
        from services.gamification import remove_retired_badge
        return await remove_retired_badge(BID)
    return run_app_coro(go)


def _apply(uid):
    async def go():
        from services.gamification import apply_badges
        from core.db import db
        return await apply_badges(await db.users.find_one({"user_id": uid}, {"_id": 0}))
    return run_app_coro(go)


def test_badge_not_in_catalogue_or_evaluation():
    assert BID not in {b["id"] for b in badges.BADGES}
    assert BID not in badges.evaluate_badges([], spotlight_hits=3)


def test_holder_loses_badge_and_its_xp_but_keeps_hit_xp():
    email = f"sps-{uuid.uuid4().hex[:8]}@example.com"
    register_and_verify(email)
    uid = DB.users.find_one({"email": email})["user_id"]
    DB.users.update_one({"user_id": uid}, {"$set": {"spotlight_hits": 2}})
    _apply(uid)
    base = DB.users.find_one({"user_id": uid})["xp"]
    assert base >= 60, "30 XP per spotlight hit is kept"
    gold = TIER_XP["gold"]
    DB.users.update_one({"user_id": uid}, {"$addToSet": {"earned_badges": BID}, "$set": {
        "xp": base + gold, "level": level_from_xp(base + gold), f"badge_earned_at.{BID}": "2026-01-01T00:00:00+00:00",
        f"badge_source.{BID}": {"kind": "vehicle"}}})
    DB.notifications.insert_one({"id": f"n-{uuid.uuid4().hex[:8]}", "user_id": uid, "type": "badge",
                                 "title": "Badge unlocked: Spotlight Spotter", "link": f"/profile?badge={BID}",
                                 "dedupe_key": f"badge:{BID}"})
    before_levels = DB.notifications.count_documents({"user_id": uid, "type": "level"})
    out = _retire()
    row = next(m for m in out["members"] if m["user_id"] == uid)
    assert row["xp_before"] - row["xp_after"] == gold
    u = DB.users.find_one({"user_id": uid})
    assert BID not in u.get("earned_badges", []) and BID not in (u.get("badge_earned_at") or {})
    assert BID not in (u.get("badge_source") or {})
    assert u["xp"] == base and u["level"] == level_from_xp(base)
    assert DB.notifications.count_documents({"user_id": uid, "link": f"/profile?badge={BID}"}) == 0
    assert DB.notifications.count_documents({"user_id": uid, "type": "level"}) == before_levels, "no level-down notice"
    again = _retire()
    assert again["holders"] == 0 and again["notifications_removed"] == 0
    assert DB.users.find_one({"user_id": uid})["xp"] == base
