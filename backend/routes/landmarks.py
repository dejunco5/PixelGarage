"""Phase 25 landmarks (REQ-292–314): list/sort for the Community tab, info page, GPS check-in (once ever, no undo,
server-side range check), check-in photos (object storage, moderated) and the member's Passport."""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from core.db import db
from core.deps import current_user, optional_user
from services.landmarks import CATEGORIES, is_private, range_check
from services.users import user_is_admin

router = APIRouter()

MAX_PHOTOS_PER_MEMBER = 5
PEOPLE_ROW = 8
_CARD = {"_id": 0, "id": 1, "name": 1, "category": 1, "city": 1, "country": 1, "photo": 1, "lat": 1, "lng": 1,
         "heart_count": 1, "checkin_count": 1, "last_checkin_at": 1}
_SORTS = {"loved": "heart_count", "visited": "checkin_count", "recent": "last_checkin_at"}


class CheckinRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    accuracy: float | None = Field(default=None, ge=0, le=100000)


def _cat_query(category: str) -> dict:
    cats = [c for c in category.split(",") if c in CATEGORIES] if category else []
    return {"category": {"$in": cats}} if cats else {}


def _member_ok(user: dict):
    if not user.get("user_id") or user.get("is_guest"):
        raise HTTPException(status_code=403, detail="Sign in to check in.")


@router.get("/landmarks")
async def list_landmarks(category: str = "", sort: str = Query("loved", pattern="^(loved|visited|recent|nearest)$"),
                         lat: float | None = Query(None, ge=-90, le=90), lng: float | None = Query(None, ge=-180, le=180),
                         skip: int = Query(0, ge=0, le=10000), limit: int = Query(24, ge=1, le=48),
                         user: dict = Depends(optional_user)):
    """One page of landmarks, index-backed: stored counters for the sorts, $geoNear for Nearest."""
    q = _cat_query(category)
    if sort == "nearest":
        if lat is None or lng is None:
            raise HTTPException(status_code=400, detail="Nearest needs your location.")
        items = await db.landmarks.aggregate([
            {"$geoNear": {"near": {"type": "Point", "coordinates": [lng, lat]}, "key": "geo", "distanceField": "_d",
                          "query": q, "spherical": True}},
            {"$skip": skip}, {"$limit": limit}, {"$project": {**_CARD, "_d": 1}}]).to_list(limit)
        for it in items:
            it["distance_km"] = round(it.pop("_d") / 1000, 1)
    else:
        field = _SORTS[sort]
        items = await db.landmarks.find(q, _CARD).sort([(field, -1), ("id", 1)]).skip(skip).limit(limit).to_list(limit)
    from services.reactions import attach
    await attach("landmark", items, user.get("user_id"))
    return {"items": items, "has_more": len(items) == limit}


@router.get("/landmarks/counts")
async def landmark_counts():
    from core.cache import cached

    async def build():
        rows = await db.landmarks.aggregate([{"$group": {"_id": "$category", "n": {"$sum": 1}}}]).to_list(50)
        return {r["_id"]: r["n"] for r in rows}
    return await cached("landmarks:counts", 300, build)


@router.get("/landmarks/passport")
async def passport(user: dict = Depends(current_user)):
    """The member's stamps, newest first, with the header totals."""
    rows = await db.landmark_checkins.find({"user_id": user["user_id"]}, {
        "_id": 0, "landmark_id": 1, "name": 1, "category": 1, "country": 1, "continent": 1, "checked_in_at": 1}) \
        .sort("checked_in_at", -1).limit(5000).to_list(5000)
    extra = {d["id"]: d async for d in db.landmarks.find({"id": {"$in": [r["landmark_id"] for r in rows]}},
                                                          {"_id": 0, "id": 1, "city": 1, "photo.thumb": 1})}
    for r in rows:
        d = extra.get(r["landmark_id"]) or {}
        r["city"], r["thumb"] = d.get("city"), (d.get("photo") or {}).get("thumb")
    return {"stamps": rows, "totals": {"stamps": len(rows), "countries": len({r.get("country") for r in rows if r.get("country")}),
                                       "continents": len({r.get("continent") for r in rows if r.get("continent")})}}


async def _landmark(landmark_id: str) -> dict:
    lm = await db.landmarks.find_one({"id": landmark_id}, {"_id": 0, "geo": 0})
    if not lm:
        raise HTTPException(status_code=404, detail="Landmark not found.")
    return lm


async def _people(landmark_id: str) -> list:
    """Newest check-ins for the people row; private members are counted but never named."""
    return await db.landmark_checkins.find(
        {"landmark_id": landmark_id, "user_private": {"$ne": True}},
        {"_id": 0, "user_id": 1, "user_name": 1, "user_picture": 1, "user_avatar_frame": 1}) \
        .sort("checked_in_at", -1).limit(PEOPLE_ROW).to_list(PEOPLE_ROW)


@router.get("/landmarks/{landmark_id}")
async def get_landmark(landmark_id: str, user: dict = Depends(optional_user)):
    lm = await _landmark(landmark_id)
    uid = user.get("user_id") if not user.get("is_guest") else None
    mine = await db.landmark_checkins.find_one({"landmark_id": landmark_id, "user_id": uid}, {"_id": 0, "checked_in_at": 1}) if uid else None
    from services.reactions import attach
    await attach("landmark", [lm], user.get("user_id"))
    lm["checkin"] = {k: lm["checkin"][k] for k in ("mode", "radius_m")}
    lm["category_name"] = CATEGORIES.get(lm["category"])
    lm["checkins"] = await _people(landmark_id)
    lm["is_checked_in"] = bool(mine)
    lm["my_checkin_at"] = (mine or {}).get("checked_in_at")
    lm["is_admin"] = user_is_admin(user)
    return lm


@router.post("/landmarks/{landmark_id}/checkin")
async def checkin(landmark_id: str, req: CheckinRequest, request: Request, user: dict = Depends(current_user)):
    """GPS check-in, once ever per member per landmark, no undo. The server checks the range."""
    _member_ok(user)
    from core.ratelimit import enforce_checkin_rate
    await enforce_checkin_rate(user["user_id"], request)
    lm = await db.landmarks.find_one({"id": landmark_id}, {"_id": 0})
    if not lm:
        raise HTTPException(status_code=404, detail="Landmark not found.")
    if await db.landmark_checkins.find_one({"landmark_id": landmark_id, "user_id": user["user_id"]}, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Already in your passport")
    ok, dist = range_check(lm, req.lat, req.lng, req.accuracy)
    if not ok:
        raise HTTPException(status_code=403, detail=f"You need to be at {lm['name']} to check in")
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": f"lmci_{uuid.uuid4().hex[:12]}", "landmark_id": landmark_id, "user_id": user["user_id"],
           "user_name": user.get("name") or "A member", "user_picture": user.get("picture"),
           "user_avatar_frame": user.get("avatar_frame"), "user_private": is_private(user),
           "name": lm["name"], "category": lm["category"], "country": lm.get("country"), "continent": lm.get("continent"),
           "lat": req.lat, "lng": req.lng, "accuracy": req.accuracy, "distance_m": round(dist), "checked_in_at": now}
    try:
        await db.landmark_checkins.insert_one(dict(doc))
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Already in your passport")
    upd = await db.landmarks.find_one_and_update({"id": landmark_id}, {"$inc": {"checkin_count": 1}, "$set": {"last_checkin_at": now}},
                                                 projection={"_id": 0, "checkin_count": 1}, return_document=True)
    return {"is_checked_in": True, "checked_in_at": now, "checkin_count": (upd or {}).get("checkin_count", 0),
            "checkins": await _people(landmark_id),
            "stamp": {"name": lm["name"], "category": lm["category"], "checked_in_at": now}}


def _photo_out(p: dict, uid) -> dict:
    out = {k: p.get(k) for k in ("id", "landmark_id", "image", "created_at")}
    out["mine"] = bool(uid) and p.get("user_id") == uid
    if not p.get("user_private"):
        out.update({k: p.get(k) for k in ("user_id", "user_name", "user_picture", "user_avatar_frame")})
    return out


@router.get("/landmarks/{landmark_id}/photos")
async def list_photos(landmark_id: str, skip: int = Query(0, ge=0, le=10000), limit: int = Query(24, ge=1, le=48),
                      user: dict = Depends(optional_user)):
    await _landmark(landmark_id)
    uid = user.get("user_id") if not user.get("is_guest") else None
    photos = await db.landmark_photos.find({"landmark_id": landmark_id}, {"_id": 0}) \
        .sort([("created_at", -1), ("id", -1)]).skip(skip).limit(limit).to_list(limit)
    can_add = bool(uid) and await db.landmark_checkins.find_one({"landmark_id": landmark_id, "user_id": uid}, {"_id": 1}) is not None
    mine = await db.landmark_photos.count_documents({"landmark_id": landmark_id, "user_id": uid}) if can_add else 0
    return {"photos": [_photo_out(p, uid) for p in photos], "can_add": can_add,
            "remaining": max(0, MAX_PHOTOS_PER_MEMBER - mine) if can_add else 0, "has_more": len(photos) == limit}


@router.post("/landmarks/{landmark_id}/photos")
async def add_photo(landmark_id: str, request: Request, image: UploadFile = File(...), user: dict = Depends(current_user)):
    """A check-in photo: only members who checked in here, up to 5 each; validated, moderated, object storage."""
    _member_ok(user)
    await _landmark(landmark_id)
    if not await db.landmark_checkins.find_one({"landmark_id": landmark_id, "user_id": user["user_id"]}, {"_id": 1}):
        raise HTTPException(status_code=403, detail="Check in here first to add a photo.")
    if await db.landmark_photos.count_documents({"landmark_id": landmark_id, "user_id": user["user_id"]}) >= MAX_PHOTOS_PER_MEMBER:
        raise HTTPException(status_code=400, detail=f"You've added the maximum of {MAX_PHOTOS_PER_MEMBER} photos here.")
    from core.ratelimit import enforce_checkin_rate
    await enforce_checkin_rate(user["user_id"], request)
    from services.images import intake_upload
    from services.ai import moderate_image_or_raise
    from services.storage import store_value
    value = await intake_upload(image, "photo")
    await moderate_image_or_raise(value, "photo")
    doc = {"id": f"lmp_{uuid.uuid4().hex[:12]}", "landmark_id": landmark_id, "user_id": user["user_id"],
           "user_name": user.get("name") or "A member", "user_picture": user.get("picture"),
           "user_avatar_frame": user.get("avatar_frame"), "user_private": is_private(user),
           "image": await store_value(f"landmarks/{user['user_id']}", value),
           "created_at": datetime.now(timezone.utc).isoformat()}
    await db.landmark_photos.insert_one(dict(doc))
    return _photo_out(doc, user["user_id"])


@router.delete("/landmark-photos/{photo_id}")
async def delete_photo(photo_id: str, user: dict = Depends(current_user)):
    p = await db.landmark_photos.find_one({"id": photo_id}, {"_id": 0})
    if not p:
        raise HTTPException(status_code=404, detail="Photo not found.")
    if p["user_id"] != user["user_id"] and not user_is_admin(user):
        raise HTTPException(status_code=403, detail="You can't remove this photo.")
    await db.landmark_photos.delete_one({"id": photo_id})
    from services.storage import delete_values
    await delete_values([p.get("image")])
    return {"deleted": True}
