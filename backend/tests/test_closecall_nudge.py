"""Ad-hoc test for the 'close call' Most Loved nudge. Temporarily adds heart
reactions to a real owned vehicle so it sits within 2 hearts of #1, runs
_spotlights, asserts the close-call nudge fires, then removes the added
reactions + notification. Run: python -m tests.test_closecall_nudge
"""
import asyncio
from datetime import datetime, timezone

from core.db import db
from core.digest import _spotlights
from routes.community import _top_hearts_items

FAKE_PREFIX = "closecalltest_"


async def main():
    # Any real, non-guest owned vehicle — a read-only lookup, not tied to a
    # specific account (the old hardcoded demo@pixelgarage.app account was
    # permanently removed).
    veh = await db.car_records.find_one(
        {"user_id": {"$ne": None}, "sprite_image": {"$nin": [None, ""]}},
        {"_id": 0, "id": 1, "make": 1, "model": 1, "user_id": 1},
    )
    assert veh, "no vehicle available to test with"
    uid = veh["user_id"]
    vid = veh["id"]
    week = datetime.now(timezone.utc).strftime("%G-W%V")

    # Determine current #1 heart count.
    items = await _top_hearts_items(6, {"is_guest": False})
    top = next((i for i in items if i["kind"] == "vehicle"), None)
    top_hearts = top["hearts"] if top else 0
    my_hearts = next((i["hearts"] for i in items if i["kind"] == "vehicle" and i["id"] == vid), 0)
    # Add enough hearts so this vehicle is #2 with gap 1 (top - 1), i.e. just behind #1.
    target = max(top_hearts - 1, my_hearts + 1)
    need = target - my_hearts
    print(f"top={top_hearts} mine={my_hearts} adding={need}")
    for n in range(max(need, 3)):
        await db.reactions.insert_one({
            "user_id": f"{FAKE_PREFIX}{n}", "target_type": "vehicle", "target_id": vid,
            "reaction": "heart", "created_at": datetime.now(timezone.utc).isoformat(),
        })

    await db.notifications.delete_many({"user_id": uid, "dedupe_key": f"loved_close:{vid}:{week}"})
    await db.spotlight_state.delete_one({"_id": "current"})

    await _spotlights()

    close = await db.notifications.find_one({"user_id": uid, "dedupe_key": f"loved_close:{vid}:{week}"})
    print("CLOSE-CALL nudge:", (close["title"], close["body"]) if close else None)

    # Cleanup FIRST (so failures don't leave junk), then assert.
    await db.reactions.delete_many({"user_id": {"$regex": f"^{FAKE_PREFIX}"}})
    await db.notifications.delete_many({"user_id": uid, "dedupe_key": f"loved_close:{vid}:{week}"})
    await db.spotlight_state.delete_one({"_id": "current"})

    assert close, "close-call nudge NOT fired"
    print("OK — close-call nudge fired and cleaned up.")


if __name__ == "__main__":
    asyncio.run(main())
