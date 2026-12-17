"""Precomputed community results (Phase 21, REQ-239): stats, style trends, leaderboards and seasonal boards are
computed by one leased refresher and served from Mongo. Boards keep only their top rows in `precomputed`; every
member's rank lives in `lb_ranks` (one small indexed doc per member and board), so there is no ranking cap."""
import asyncio
import logging
import time

from pymongo import DeleteMany, UpdateOne

from core.db import db
from core.leases import acquire, lease_ttl

logger = logging.getLogger("precompute")
REFRESH = 60  # seconds: same freshness as the previous 60s caches
TOP = 5
_jobs: dict = {}  # key -> async fn returning the value to store
_cold: dict = {}


def register(key: str, fn):
    _jobs[key] = fn


async def get(key: str):
    """Stored value; stale entries trigger one leased background refresh, a cold key computes once inline."""
    doc = await db.precomputed.find_one({"_id": key}, {"value": 1, "at": 1})
    if doc is None:
        async with _cold.setdefault(key, asyncio.Lock()):  # one cold compute per process, others wait for it
            doc = await db.precomputed.find_one({"_id": key}, {"value": 1, "at": 1})
            if doc is None:
                return await refresh(key)
    if time.time() - doc.get("at", 0) > REFRESH and await acquire(f"pre:{key}", lease_ttl(REFRESH)):
        asyncio.create_task(_safe_refresh(key))
    return doc["value"]


async def refresh(key: str):
    value = await _jobs[key]()
    await db.precomputed.update_one({"_id": key}, {"$set": {"value": value, "at": time.time()}}, upsert=True)
    return value


async def _safe_refresh(key):
    try:
        await refresh(key)
    except Exception as e:
        logger.error("precompute %s failed: %s", key, e)


async def refresh_all(only_requested=False):
    """Refresh every job; the background loop only refreshes keys someone has asked for (first use computes
    inline, like a cache miss), so a fresh database never serves boards built before its data arrived."""
    keys = list(_jobs)
    if only_requested:
        have = {d["_id"] async for d in db.precomputed.find({"_id": {"$in": keys}}, {"_id": 1})}
        keys = [k for k in keys if k in have]
    for key in keys:
        await _safe_refresh(key)


async def precompute_loop():
    while True:
        try:
            if await acquire("precompute_all", lease_ttl(REFRESH)):
                await refresh_all(only_requested=True)
        except Exception as e:
            logger.error("precompute loop failed: %s", e)
        await asyncio.sleep(REFRESH)


def fmt_row(row, rounding=False):
    return {
        "user_id": row["_id"],
        "name": row.get("name") or "Anon",
        "picture": row.get("picture"),
        "avatar_frame": row.get("avatar_frame"),
        "value": round(row.get("value") or 0, 1) if rounding else (row.get("value") or 0),
    }


async def store_board(board: str, rows, rounding=False):
    """Write every positive row's rank to `lb_ranks` (only changed docs), return the formatted top rows."""
    ranked = [r for r in rows if (r.get("value") or 0) > 0]
    new = {f"{board}:{r['_id']}": (i + 1, fmt_row(r, rounding)["value"], r["_id"]) for i, r in enumerate(ranked)}
    old = {d["_id"]: (d["rank"], d["value"]) async for d in db.lb_ranks.find({"board": board}, {"rank": 1, "value": 1})}
    ops = [UpdateOne({"_id": k}, {"$set": {"board": board, "user_id": uid, "rank": rank, "value": val}}, upsert=True)
           for k, (rank, val, uid) in new.items() if old.get(k) != (rank, val)]
    gone = [k for k in old if k not in new]
    if gone:
        ops.append(DeleteMany({"_id": {"$in": gone}}))
    for i in range(0, len(ops), 1000):
        await db.lb_ranks.bulk_write(ops[i:i + 1000], ordered=False)
    return [fmt_row(r, rounding) for r in ranked[:TOP]]


async def ranks_for(user_id, boards):
    """{board: {rank, value} | None} for one member."""
    out = {b: None for b in boards}
    if user_id:
        async for d in db.lb_ranks.find({"_id": {"$in": [f"{b}:{user_id}" for b in boards]}}):
            out[d["board"]] = {"rank": d["rank"], "value": d["value"]}
    return out
