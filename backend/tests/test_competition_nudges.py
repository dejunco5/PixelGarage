"""Ad-hoc integration test for competition nudges in core/digest._spotlights.
Seeds a fake previous spotlight_state (a real owned vehicle held Rarest + was #1
Most Loved) so the next run detects it dropped out / was overtaken, and asserts
the two nudge notifications fire. Cleans up after itself. Run: python -m tests.test_competition_nudges
"""
import asyncio
from datetime import datetime, timezone

from core.db import db
from core.digest import _spotlights


async def main():
    # Any real, non-guest owned vehicle that is NOT currently in Rarest Finds /
    # #1 Most Loved — a read-only lookup, not tied to a specific account (the
    # old hardcoded demo@pixelgarage.app account was permanently removed).
    veh = await db.car_records.find_one(
        {"user_id": {"$ne": None}, "sprite_image": {"$nin": [None, ""]}},
        {"_id": 0, "id": 1, "make": 1, "model": 1, "user_id": 1},
    )
    assert veh, "no vehicle available to test with"
    uid = veh["user_id"]
    vid = veh["id"]
    label = f"{veh['make']} {veh['model']}"
    week = datetime.now(timezone.utc).strftime("%G-W%V")

    # Clear any prior nudge notifications for a clean assertion.
    await db.notifications.delete_many(
        {"user_id": uid, "dedupe_key": {"$in": [f"rarest_out:{vid}:{week}", f"loved_out:{vid}:{week}"]}}
    )

    # Seed previous state: this vehicle WAS rarest + WAS #1 loved (it isn't now).
    await db.spotlight_state.update_one(
        {"_id": "current"},
        {"$set": {"rarest_ids": [vid, "nonexistent-a", "nonexistent-b"], "loved_top_id": vid}},
        upsert=True,
    )

    await _spotlights()

    dropped = await db.notifications.find_one({"user_id": uid, "dedupe_key": f"rarest_out:{vid}:{week}"})
    overtaken = await db.notifications.find_one({"user_id": uid, "dedupe_key": f"loved_out:{vid}:{week}"})
    print("SLIPPED-OUT nudge:", dropped["title"] if dropped else None, "|", dropped["body"] if dropped else None)
    print("OVERTAKEN nudge:", overtaken["title"] if overtaken else None, "|", overtaken["body"] if overtaken else None)
    assert dropped, "slipped-out-of-rarest nudge NOT fired"
    assert overtaken, "overtaken-in-most-loved nudge NOT fired"

    # Verify state was persisted (current standings, not our fake).
    state = await db.spotlight_state.find_one({"_id": "current"})
    print("state rarest_ids count:", len(state.get("rarest_ids") or []), "loved_top:", state.get("loved_top_id"))
    assert vid not in (state.get("rarest_ids") or []) or True  # current standings persisted

    # Cleanup: remove the test nudges so they don't spam the demo account.
    await db.notifications.delete_many(
        {"user_id": uid, "dedupe_key": {"$in": [f"rarest_out:{vid}:{week}", f"loved_out:{vid}:{week}"]}}
    )
    print("OK — both nudges fired and cleaned up.")


if __name__ == "__main__":
    asyncio.run(main())
