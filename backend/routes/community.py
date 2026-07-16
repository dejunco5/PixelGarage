import re

from fastapi import APIRouter, HTTPException, Depends

from core.db import db
from core.deps import current_user

router = APIRouter()

# Any collected record that produced a sprite is a recognized vehicle.
KNOWN_FILTER = {"sprite_image": {"$ne": None}, "collected": {"$ne": False}}


def _feed_search(q: str):
    q = (q or "").strip()
    if not q:
        return None
    rx = {"$regex": re.escape(q), "$options": "i"}
    return {"$or": [
        {"make": rx}, {"model": rx}, {"year": rx}, {"color": rx}, {"user_name": rx},
    ]}


@router.get("/feed")
async def get_feed(limit: int = 30, skip: int = 0, q: str = "", _: dict = Depends(current_user)):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    query = dict(KNOWN_FILTER)
    sf = _feed_search(q)
    if sf:
        query["$and"] = [sf]
    docs = await db.car_records.find(query, {"_id": 0}).sort(
        "created_at", -1
    ).skip(skip).limit(limit).to_list(limit)
    # Normalize legacy records that predate the location/user_name fields.
    for d in docs:
        d.setdefault("user_name", None)
        d.setdefault("vehicle_type", "Car")
        d.setdefault("lat", None)
        d.setdefault("lng", None)
        d.setdefault("location_precision", None)
    return docs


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
