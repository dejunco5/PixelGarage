from datetime import datetime, timezone

from core.db import db

REACTIONS = ["heart"]  # heart is the only reaction (older rock/eyes migrated to heart)
TARGET_TYPES = {"vehicle", "route", "event"}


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
            await db.reactions.delete_one({"_id": existing["_id"]})
            my = None
        else:
            await db.reactions.update_one(
                {"_id": existing["_id"]},
                {"$set": {"reaction": reaction, "updated_at": datetime.now(timezone.utc).isoformat()}},
            )
            my = reaction
    else:
        await db.reactions.insert_one({
            "target_type": target_type,
            "target_id": target_id,
            "user_id": user_id,
            "reaction": reaction,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        my = reaction
    counts = await counts_for(target_type, target_id)
    return {"counts": counts, "my_reaction": my}


async def most_loved_page(coll, query: dict, target_type: str, skip: int, limit: int, projection: dict, cap: int = 3000) -> list:
    """One page of `query` ordered by hearts (most first), newest first on ties ("Most loved" sort)."""
    light = await coll.find(query, {"_id": 0, "id": 1, "created_at": 1}).limit(cap).to_list(cap)
    ids = [d["id"] for d in light if d.get("id")]
    rows = await db.reactions.aggregate([
        {"$match": {"target_type": target_type, "target_id": {"$in": ids}, "reaction": "heart"}},
        {"$group": {"_id": "$target_id", "c": {"$sum": 1}}},
    ]).to_list(len(ids) + 1)
    hearts = {r["_id"]: r["c"] for r in rows}
    light.sort(key=lambda d: (str(d.get("created_at") or ""), d.get("id") or ""), reverse=True)
    light.sort(key=lambda d: -hearts.get(d.get("id"), 0))
    page = [d["id"] for d in light[skip:skip + limit] if d.get("id")]
    if not page:
        return []
    found = await coll.find({**query, "id": {"$in": page}}, projection).to_list(len(page))
    by_id = {d["id"]: d for d in found}
    return [by_id[i] for i in page if i in by_id]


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
