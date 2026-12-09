"""One-time backfill: stamp each user's current avatar_frame onto their existing
denormalized records (car_records, routes, event_checkins -> user_avatar_frame;
events -> creator_avatar_frame). Records created before the frame-snapshot code
shipped have no frame field, so their community cards show no glow until the
owner next saves their profile. This backfill closes that gap.

Safe + idempotent: only $set per user, scoped by user_id/creator_id, no deletes.
Run against the preview DB: `python -m scripts.backfill_avatar_frames` from /app/backend.
"""
import asyncio
from core.db import db


async def main():
    users = await db.users.find({}, {"_id": 0, "user_id": 1, "avatar_frame": 1}).to_list(1_000_000)
    cr = rt = ck = ev = 0
    for u in users:
        uid = u["user_id"]
        frame = u.get("avatar_frame") or None
        r1 = await db.car_records.update_many({"user_id": uid}, {"$set": {"user_avatar_frame": frame}})
        r2 = await db.routes.update_many({"user_id": uid}, {"$set": {"user_avatar_frame": frame}})
        r3 = await db.event_checkins.update_many({"user_id": uid}, {"$set": {"user_avatar_frame": frame}})
        r4 = await db.events.update_many({"creator_id": uid}, {"$set": {"creator_avatar_frame": frame}})
        cr += r1.modified_count
        rt += r2.modified_count
        ck += r3.modified_count
        ev += r4.modified_count
    print(f"backfilled users={len(users)} car_records={cr} routes={rt} checkins={ck} events={ev}")


if __name__ == "__main__":
    asyncio.run(main())
