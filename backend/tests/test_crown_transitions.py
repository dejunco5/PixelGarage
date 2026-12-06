"""Tests for Most Loved crown transitions owned by community._maybe_notify_most_loved:
first-time #1, reclaimed (#1 -> lost -> #1 again), and overtaken (previous #1 nudged).
Self-cleaning against the live DB. Run: python -m tests.test_crown_transitions
"""
import asyncio
from datetime import datetime, timezone

from core.db import db
from routes.community import _maybe_notify_most_loved, _top_hearts_items, _resolve_spotlight_owner

WEEK = datetime.now(timezone.utc).strftime("%G-W%V")


async def snapshot_state():
    return await db.spotlight_state.find_one({"_id": "current"})


async def restore_state(snap):
    await db.spotlight_state.delete_one({"_id": "current"})
    if snap:
        snap.pop("_id", None)
        await db.spotlight_state.insert_one({"_id": "current", **snap})


async def main():
    snap = await snapshot_state()

    # Identify the current #1 Most Loved vehicle + its (real) owner.
    items = await _top_hearts_items(6, {"is_guest": False})
    top = next((i for i in items if i["kind"] == "vehicle"), None)
    assert top, "no vehicle in Most Loved"
    top_id = top["id"]
    owner_id, label = await _resolve_spotlight_owner(top_id)
    assert owner_id, f"current #1 {top_id} has no real owner; cannot test"
    print(f"current #1 = {label} ({top_id}), owner {owner_id}")

    dedupes = [f"mostloved1:{top_id}:{WEEK}", f"loved_back:{top_id}:{WEEK}"]

    try:
        # ---- A) FIRST-TIME #1 ----
        await db.spotlight_state.delete_one({"_id": "current"})
        await db.notifications.delete_many({"user_id": owner_id, "dedupe_key": {"$in": dedupes}})
        await _maybe_notify_most_loved(top_id)
        first = await db.notifications.find_one({"user_id": owner_id, "dedupe_key": f"mostloved1:{top_id}:{WEEK}"})
        reclaim = await db.notifications.find_one({"user_id": owner_id, "dedupe_key": f"loved_back:{top_id}:{WEEK}"})
        print("A first-time:", first["title"] if first else None, "| reclaim fired?", bool(reclaim))
        assert first and not reclaim, "first-time should fire mostloved1 only"

        # ---- B) RECLAIM (held before, lost, now #1 again) ----
        await db.spotlight_state.delete_one({"_id": "current"})
        await db.spotlight_state.insert_one({
            "_id": "current", "loved_top_id": "someone-else-id", "loved_crown_history": [top_id],
        })
        await db.notifications.delete_many({"user_id": owner_id, "dedupe_key": {"$in": dedupes}})
        await _maybe_notify_most_loved(top_id)
        reclaim = await db.notifications.find_one({"user_id": owner_id, "dedupe_key": f"loved_back:{top_id}:{WEEK}"})
        first = await db.notifications.find_one({"user_id": owner_id, "dedupe_key": f"mostloved1:{top_id}:{WEEK}"})
        print("B reclaim:", reclaim["title"] if reclaim else None, "|", reclaim["body"] if reclaim else None,
              "| first-time fired?", bool(first))
        assert reclaim and not first, "reclaim should fire loved_back only"

        # ---- C) OVERTAKEN (previous #1 gets nudged) ----
        # Seed some other real, non-guest owner's vehicle as the previous #1,
        # then top_id takes over. Any real owner works — this is a read-only
        # lookup, not tied to a specific account (the old hardcoded
        # demo@pixelgarage.app account was permanently removed).
        prev_vid_doc = await db.car_records.find_one(
            {"user_id": {"$ne": None}, "sprite_image": {"$nin": [None, ""]}, "id": {"$ne": top_id}},
            {"_id": 0, "id": 1, "user_id": 1},
        )
        assert prev_vid_doc, "no other real vehicle available to seed as previous #1; cannot test"
        prev_vid = prev_vid_doc["id"]
        prev_owner_id = prev_vid_doc["user_id"]
        await db.spotlight_state.delete_one({"_id": "current"})
        await db.spotlight_state.insert_one({
            "_id": "current", "loved_top_id": prev_vid, "loved_crown_history": [],
        })
        await db.notifications.delete_many({"user_id": prev_owner_id, "dedupe_key": f"loved_out:{prev_vid}:{WEEK}"})
        await _maybe_notify_most_loved(top_id)
        overtaken = await db.notifications.find_one(
            {"user_id": prev_owner_id, "dedupe_key": f"loved_out:{prev_vid}:{WEEK}"}
        )
        print("C overtaken:", overtaken["title"] if overtaken else None, "|", overtaken["body"] if overtaken else None)
        assert overtaken, "overtaken nudge should fire for the previous #1 owner"

        # cleanup C notification
        await db.notifications.delete_many({"user_id": prev_owner_id, "dedupe_key": f"loved_out:{prev_vid}:{WEEK}"})
        print("OK — first-time, reclaim, and overtaken all verified.")
    finally:
        # Remove all test notifications for the #1 owner + restore original state.
        await db.notifications.delete_many({"user_id": owner_id, "dedupe_key": {"$in": dedupes}})
        await restore_state(snap)


if __name__ == "__main__":
    asyncio.run(main())
