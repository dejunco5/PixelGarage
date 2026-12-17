from datetime import datetime, timezone

from core.db import db

REACTIONS = ["heart"]  # heart is the only reaction (older rock/eyes migrated to heart)
TARGET_TYPES = {"vehicle", "route", "event", "landmark"}
# Phase 19: each target stores a denormalised `heart_count` (kept in step atomically here).
COLL = {"vehicle": "car_records", "route": "routes", "event": "events", "landmark": "landmarks"}


async def _bump(target_type: str, target_id: str, n: int):
    if n and target_type in COLL:
        await db[COLL[target_type]].update_one({"id": target_id}, {"$inc": {"heart_count": n}})


async def recount(pairs) -> None:
    """Set heart_count exactly for these (target_type, target_id) pairs (after bulk reaction deletes)."""
    for tt, tid in set(pairs):
        if tt in COLL:
            n = await db.reactions.count_documents({"target_type": tt, "target_id": tid, "reaction": "heart"})
            await db[COLL[tt]].update_one({"id": tid}, {"$set": {"heart_count": n}})


async def drop_user_reactions(user_id: str) -> int:
    """Delete a user's reactions and fix heart_count on everything they had hearted."""
    pairs = [(r["target_type"], r["target_id"]) async for r in db.reactions.find({"user_id": user_id}, {"_id": 0, "target_type": 1, "target_id": 1})]
    n = (await db.reactions.delete_many({"user_id": user_id})).deleted_count
    await recount(pairs)
    return n


async def backfill_heart_counts() -> dict:
    """Idempotent: heart_count = number of heart reactions, for every vehicle, route and event."""
    out = {}
    for tt, coll in COLL.items():
        counts = {r["_id"]: r["c"] async for r in db.reactions.aggregate([
            {"$match": {"target_type": tt, "reaction": "heart"}}, {"$group": {"_id": "$target_id", "c": {"$sum": 1}}}])}
        await db[coll].update_many({"id": {"$nin": list(counts)}, "heart_count": {"$ne": 0}}, {"$set": {"heart_count": 0}})
        for tid, c in counts.items():
            await db[coll].update_one({"id": tid}, {"$set": {"heart_count": c}})
        out[coll] = len(counts)
    return out


def _empty_counts() -> dict:
    return {r: 0 for r in REACTIONS}


async def counts_for(target_type: str, target_id: str) -> dict:
    rows = await db.reactions.aggregate([
        {"$match": {"target_type": target_type, "target_id": target_id}},
        {"$group": {"_id": "$reaction", "c": {"$sum": 1}}},
    ]).to_list(10)
    counts = _empty_counts()
    for row in rows:
        if row["_id"] in counts:
            counts[row["_id"]] = row["c"]
    return counts


async def summarize(target_type: str, ids: list, user_id: str) -> dict:
    """Return {id: {counts:{...}, my_reaction: str|None}} for a batch of targets."""
    out = {i: {"counts": _empty_counts(), "my_reaction": None} for i in ids}
    if not ids:
        return out
    rows = await db.reactions.aggregate([
        {"$match": {"target_type": target_type, "target_id": {"$in": ids}}},
        {"$group": {"_id": {"id": "$target_id", "r": "$reaction"}, "c": {"$sum": 1}}},
    ]).to_list(len(ids) * len(REACTIONS) + 10)
    for row in rows:
        tid = row["_id"]["id"]
        r = row["_id"]["r"]
        if tid in out and r in out[tid]["counts"]:
            out[tid]["counts"][r] = row["c"]
    if user_id:
        mine = await db.reactions.find(
            {"target_type": target_type, "target_id": {"$in": ids}, "user_id": user_id},
            {"_id": 0, "target_id": 1, "reaction": 1},
        ).to_list(len(ids))
        for m in mine:
            if m["target_id"] in out:
                out[m["target_id"]]["my_reaction"] = m["reaction"]
    return out


async def toggle(target_type: str, target_id: str, user_id: str, reaction: str) -> dict:
    """Single reaction per user per target: same -> remove, different -> replace."""
    existing = await db.reactions.find_one(
        {"target_type": target_type, "target_id": target_id, "user_id": user_id}
    )
    if existing:
        if existing.get("reaction") == reaction:
            if (await db.reactions.delete_one({"_id": existing["_id"]})).deleted_count:
                await _bump(target_type, target_id, -1 if reaction == "heart" else 0)
            my = None
        else:
            await db.reactions.update_one(
                {"_id": existing["_id"]},
                {"$set": {"reaction": reaction, "updated_at": datetime.now(timezone.utc).isoformat()}},
            )
            await _bump(target_type, target_id, (reaction == "heart") - (existing.get("reaction") == "heart"))
            my = reaction
    else:
        await db.reactions.insert_one({
            "target_type": target_type,
            "target_id": target_id,
            "user_id": user_id,
            "reaction": reaction,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        await _bump(target_type, target_id, 1 if reaction == "heart" else 0)
        my = reaction
    counts = await counts_for(target_type, target_id)
    return {"counts": counts, "my_reaction": my}


async def most_loved_page(coll, query: dict, target_type: str, skip: int, limit: int, projection: dict) -> list:
    """One page of `query` ordered by hearts (most first), newest first on ties ("Most loved" sort).
    Index-backed on the stored heart_count (Phase 19); `id` breaks exact ties like the old in-memory sort."""
    return await coll.find(query, projection).sort([("heart_count", -1), ("created_at", -1), ("id", -1)]).skip(skip).limit(limit).to_list(limit)


async def attach(target_type: str, docs: list, user_id: str) -> list:
    """Mutate a list of dict docs, adding `reactions` counts + `my_reaction`."""
    ids = [d["id"] for d in docs if d.get("id")]
    summary = await summarize(target_type, ids, user_id)
    for d in docs:
        s = summary.get(d.get("id"), {"counts": _empty_counts(), "my_reaction": None})
        d["reactions"] = s["counts"]
        d["my_reaction"] = s["my_reaction"]
    from services.comments import attach_counts
    await attach_counts(target_type, docs)
    return docs
