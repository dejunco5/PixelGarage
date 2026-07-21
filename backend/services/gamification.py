"""Shared badge recomputation over a user's collected records and routes."""
from core.db import db
from badges import BADGES, evaluate_badges
from services.notifications import notify_badges
from services.rarity import compute_rarity

_REC_FIELDS = {
    "_id": 0, "make": 1, "model": 1, "vehicle_type": 1, "year_range": 1,
    "color": 1, "livery": 1, "traits": 1, "owned": 1, "lat": 1, "lng": 1, "created_at": 1,
}
_ROUTE_FIELDS = {
    "_id": 0, "distance_km": 1, "source": 1, "vehicle": 1, "weather": 1,
}


async def apply_badges(user: dict):
    """Recompute badges for a user, persist, and return (earned_set, new_badges)."""
    user_id = user["user_id"]
    fresh = await db.users.find_one(
        {"user_id": user_id}, {"_id": 0, "earned_badges": 1, "total_quests_completed": 1}
    ) or {}
    records = await db.car_records.find(
        {"user_id": user_id, "collected": {"$ne": False}}, _REC_FIELDS
    ).to_list(2000)
    routes = await db.routes.find({"user_id": user_id}, _ROUTE_FIELDS).to_list(2000)

    events_created = await db.events.count_documents(
        {"creator_id": user_id, "status": {"$ne": "hidden"}}
    )
    checkins = await db.event_checkins.count_documents({"user_id": user_id})

    rarities = await _record_rarities(records)

    earned = evaluate_badges(
        records, routes, int(fresh.get("total_quests_completed") or 0),
        events_created, checkins, rarities,
    )
    previous = set(fresh.get("earned_badges", []))
    new_ids = earned - previous
    if earned != previous:
        await db.users.update_one(
            {"user_id": user_id}, {"$set": {"earned_badges": sorted(earned)}}
        )
    new_badges = [b for b in BADGES if b["id"] in new_ids]
    if new_badges:
        await notify_badges(user_id, new_badges)
    return earned, new_badges


async def _record_rarities(records):
    """Compute a rarity dict per record from community make+model counts."""
    makes = list({r.get("make") for r in records if r.get("make")})
    counts = {}
    if makes:
        rows = await db.car_records.aggregate([
            {"$match": {"make": {"$in": makes}, "sprite_image": {"$ne": None},
                        "collected": {"$ne": False}, "guest": {"$ne": True}}},
            {"$group": {"_id": {"mk": "$make", "md": "$model"}, "count": {"$sum": 1}}},
        ]).to_list(3000)
        counts = {(r["_id"]["mk"], r["_id"]["md"]): r["count"] for r in rows}
    return [
        compute_rarity(
            counts.get((r.get("make"), r.get("model")), 1),
            r.get("make"), r.get("vehicle_type"), r.get("livery"),
        )
        for r in records
    ]
