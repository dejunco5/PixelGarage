import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends

from core.db import db
from core.deps import current_user
from models.schemas import RouteCreate
from services.geo import path_distance_km, fetch_weather

router = APIRouter()


def _public(doc: dict) -> dict:
    doc.pop("_id", None)
    return doc


@router.get("/weather")
async def weather(lat: float, lng: float, _: dict = Depends(current_user)):
    w = await fetch_weather(lat, lng)
    if w is None:
        raise HTTPException(status_code=502, detail="Weather unavailable")
    return w


@router.post("/routes")
async def create_route(req: RouteCreate, user: dict = Depends(current_user)):
    points = [{"lat": p.lat, "lng": p.lng} for p in req.points]
    distance_km = path_distance_km(points)

    visibility = "public" if req.visibility == "public" else "unlisted"
    source = req.source if req.source in ("live", "manual", "gpx") else "live"

    # Optional vehicle attachment (must be the user's own collected vehicle).
    vehicle = None
    if req.vehicle_id:
        v = await db.car_records.find_one(
            {"id": req.vehicle_id, "user_id": user["user_id"], "collected": {"$ne": False}},
            {"_id": 0, "id": 1, "make": 1, "model": 1, "vehicle_type": 1,
             "color": 1, "sprite_image": 1},
        )
        if v:
            vehicle = v

    # Weather at the start point (best-effort).
    weather_info = await fetch_weather(points[0]["lat"], points[0]["lng"])

    driven_at = req.driven_at or datetime.now(timezone.utc).isoformat()

    doc = {
        "id": str(uuid.uuid4()),
        "user_id": user["user_id"],
        "user_name": user.get("name") or user.get("email"),
        "user_picture": user.get("picture"),
        "name": req.name.strip(),
        "description": (req.description or "").strip() or None,
        "points": points,
        "distance_km": distance_km,
        "duration_sec": req.duration_sec,
        "source": source,
        "vehicle": vehicle,
        "weather": weather_info,
        "visibility": visibility,
        "driven_at": driven_at,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.routes.insert_one(doc)
    return _public(doc)


@router.get("/routes")
async def my_routes(user: dict = Depends(current_user)):
    docs = await db.routes.find(
        {"user_id": user["user_id"]}, {"_id": 0, "points": 0}
    ).sort("created_at", -1).to_list(500)
    return docs


@router.get("/routes/feed")
async def routes_feed(limit: int = 30, skip: int = 0, _: dict = Depends(current_user)):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    docs = await db.routes.find(
        {"visibility": "public"}, {"_id": 0, "points": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    return docs


@router.get("/routes/{route_id}")
async def get_route(route_id: str, _: dict = Depends(current_user)):
    doc = await db.routes.find_one({"id": route_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Route not found")
    return doc


@router.delete("/routes/{route_id}")
async def delete_route(route_id: str, user: dict = Depends(current_user)):
    res = await db.routes.delete_one({"id": route_id, "user_id": user["user_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Route not found")
    return {"deleted": True}
