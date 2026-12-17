"""One-time startup migrations behind a version flag (Phase 21, REQ-244): each runs once, recorded in the
`migrations` collection, in the background under a lease so boot never waits and replicas never run it twice."""
import logging
from datetime import datetime, timezone

from core.db import db
from core.leases import acquire, release

logger = logging.getLogger("migrations")


async def run_once(name: str, fn) -> bool:
    if await db.migrations.find_one({"_id": name}, {"_id": 1}):
        return False
    t0 = datetime.now(timezone.utc)
    await fn()
    await db.migrations.update_one({"_id": name}, {"$set": {"done_at": datetime.now(timezone.utc),
                                                            "took_ms": int((datetime.now(timezone.utc) - t0).total_seconds() * 1000)}},
                                   upsert=True)
    logger.info("migration %s done", name)
    return True


async def run_all(migrations):
    """`migrations` = [(name, async fn)], in order. Skipped entirely when another process holds the lease."""
    if not await acquire("startup_migrations", 600):
        return
    try:
        for name, fn in migrations:
            try:
                await run_once(name, fn)
            except Exception as e:  # one failure doesn't block the rest; it retries on the next boot
                logger.error("migration %s failed: %s", name, e)
    finally:
        await release("startup_migrations")


async def search_words_fields():
    """Phase 21 word-prefix search arrays: car_records.sw, routes.name_words, users.name_words."""
    from core.filters import DERIVED_SET, search_words
    await db.car_records.update_many({}, [DERIVED_SET])
    for coll in (db.routes, db.users):
        async for d in coll.find({}, {"_id": 1, "name": 1, "name_words": 1}):
            w = search_words(d.get("name"))
            if d.get("name_words") != w:
                await coll.update_one({"_id": d["_id"]}, {"$set": {"name_words": w}})


async def events_derived():
    from routes.events import derived, _LIST_PROJ
    async for d in db.events.find({}, _LIST_PROJ):
        der = derived(d)
        await db.events.update_one({"id": d["id"]}, {"$set": {k: v for k, v in der.items() if v is not None}})


async def routes_path():
    """Phase 21: store each route's downsampled `path` so lists and the map never read full points."""
    from routes.trips import _downsample
    async for d in db.routes.find({"path": {"$exists": False}}, {"_id": 0, "id": 1, "points": 1}):
        await db.routes.update_one({"id": d["id"]}, {"$set": {"path": _downsample(d.get("points") or [])}})


async def phase19_fields():
    """Phase 19 idempotent field backfills: heart_count, make_lc + mm_key, routes `start` point."""
    from core.filters import DERIVED_SET, make_lc
    from routes.trips import start_point
    from services.reactions import backfill_heart_counts
    out = {"heart_count": await backfill_heart_counts(), "make_lc": 0, "start": 0}
    async for d in db.car_records.find({}, {"_id": 0, "id": 1, "make": 1, "make_lc": 1}):
        if d.get("make_lc") != make_lc(d.get("make")):
            await db.car_records.update_one({"id": d["id"]}, {"$set": {"make_lc": make_lc(d.get("make"))}})
            out["make_lc"] += 1
    await db.car_records.update_many({}, [DERIVED_SET])
    async for d in db.routes.find({}, {"_id": 0, "id": 1, "points": {"$slice": 1}, "start": 1}):
        sp = start_point(d.get("points"))
        if sp != d.get("start"):
            await db.routes.update_one({"id": d["id"]}, {"$set": {"start": sp}} if sp else {"$unset": {"start": ""}})
            out["start"] += 1
    return out
