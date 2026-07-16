from fastapi import APIRouter, HTTPException, Depends

from core.db import db
from core.deps import current_user
from services.search import suggest_terms

router = APIRouter()

# Any collected record that produced a sprite is a recognized vehicle.
KNOWN_FILTER = {"sprite_image": {"$ne": None}, "collected": {"$ne": False}}


def _feed_search(q: str):
    q = (q or "").strip().replace('"', "")
    if not q:
        return None
    return {"$text": {"$search": f'"{q}"'}}  # quoted => phrase match (avoids OR tokenization)


_FEED_SORTS = {
    "newest": ("created_at", -1),
    "oldest": ("created_at", 1),
    "make": ("make", 1),
}


def _feed_type_cond(type: str):
    if not type or type == "all":
        return None
    if type == "Car":
        # Legacy records predate vehicle_type; treat missing/null as Car.
        return {"$or": [
            {"vehicle_type": "Car"},
            {"vehicle_type": None},
            {"vehicle_type": {"$exists": False}},
        ]}
    return {"vehicle_type": type}


@router.get("/feed")
async def get_feed(
    limit: int = 30,
    skip: int = 0,
    q: str = "",
    type: str = "all",
    sort: str = "newest",
    _: dict = Depends(current_user),
):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    query = dict(KNOWN_FILTER)
    sf = _feed_search(q)
    if sf:
        query.update(sf)  # $text at top level (uses the record_text index)
    tc = _feed_type_cond(type)
    if tc:
        query["$and"] = [tc]
    field, direction = _FEED_SORTS.get(sort, _FEED_SORTS["newest"])
    cursor = db.car_records.find(query, {"_id": 0})
    if sort == "make":
        cursor = cursor.collation({"locale": "en", "strength": 2})  # case-insensitive A–Z
    docs = await cursor.sort(field, direction).skip(skip).limit(limit).to_list(limit)
    # Normalize legacy records that predate the location/user_name fields.
    for d in docs:
        d.setdefault("user_name", None)
        d.setdefault("vehicle_type", "Car")
        d.setdefault("lat", None)
        d.setdefault("lng", None)
        d.setdefault("location_precision", None)
    return docs


@router.get("/feed/type-counts")
async def feed_type_counts(q: str = "", _: dict = Depends(current_user)):
    """Per-vehicle-type counts across the public feed (respects search)."""
    match = dict(KNOWN_FILTER)
    sf = _feed_search(q)
    if sf:
        match.update(sf)
    pipeline = [
        {"$match": match},
        {"$group": {"_id": {"$ifNull": ["$vehicle_type", "Car"]}, "count": {"$sum": 1}}},
    ]
    rows = await db.car_records.aggregate(pipeline).to_list(100)
    counts = {}
    total = 0
    for r in rows:
        key = r["_id"] or "Car"
        counts[key] = counts.get(key, 0) + r["count"]
        total += r["count"]
    return {"total": total, "counts": counts}


@router.get("/feed/suggest")
async def feed_suggest(q: str = "", _: dict = Depends(current_user)):
    return await suggest_terms(q, dict(KNOWN_FILTER))


@router.get("/map/points")
async def map_points(_: dict = Depends(current_user)):
    query = {**KNOWN_FILTER, "lat": {"$ne": None}, "lng": {"$ne": None}}
    docs = await db.car_records.find(
        query, {"_id": 0, "original_image": 0, "sprite_image": 0}
    ).sort("created_at", -1).limit(1000).to_list(1000)
    for d in docs:
        d.setdefault("vehicle_type", "Car")  # legacy records predate vehicle_type
    return docs


@router.get("/public/scan/{record_id}")
async def public_scan(record_id: str, _: dict = Depends(current_user)):
    doc = await db.car_records.find_one({"id": record_id, "collected": {"$ne": False}}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Scan not found")
    return doc
