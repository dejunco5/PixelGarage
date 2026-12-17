"""Phase 25 landmarks (REQ-292–314): list/sort for the Community tab, info page, GPS check-in (once ever, no undo,
server-side range check), check-in photos (object storage, moderated) and the member's Passport."""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from core.db import db
from core.deps import current_user, optional_user, require_admin
from core.filters import prefix_match, search_words
from services.landmarks import CATEGORIES, LANDMARK_VISIBLE, checkin_copy, haversine_m, is_private, range_check, sync_checkins
from services.users import user_is_admin

router = APIRouter()

MAX_PHOTOS_PER_MEMBER = 5
PEOPLE_ROW = 8
_CARD = {"_id": 0, "id": 1, "name": 1, "category": 1, "city": 1, "country": 1, "photo": 1, "lat": 1, "lng": 1,
         "heart_count": 1, "checkin_count": 1, "last_checkin_at": 1}
_SORTS = {"loved": "heart_count", "visited": "checkin_count", "recent": "last_checkin_at"}
_COUNTRY_MAX = 80


def _country_query(country: str) -> dict:
    vals = [c.strip()[:_COUNTRY_MAX] for c in country.split("|") if c.strip()][:20] if country else []
    return {"country": {"$in": vals}} if vals else {}


def _filters(q: str, category: str, country: str, words_field: str = "name_words") -> dict:
    """Name search (start-of-word prefixes, as everywhere else), category and country, ANDed."""
    conds = [c for c in (_cat_query(category), _country_query(country), prefix_match(words_field, q)) if c]
    return {"$and": conds} if len(conds) > 1 else (conds[0] if conds else {})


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
async def list_landmarks(category: str = "", sort: str = Query("loved", pattern="^(loved|visited|recent|nearest|name)$"),
                         q: str = Query("", max_length=80), country: str = Query("", max_length=400),
                         lat: float | None = Query(None, ge=-90, le=90), lng: float | None = Query(None, ge=-180, le=180),
                         skip: int = Query(0, ge=0, le=10000), limit: int = Query(24, ge=1, le=48),
                         user: dict = Depends(optional_user)):
    """One page of visible landmarks (Encyclopedia library), index-backed: stored counters or name for the sorts,
    $geoNear for Nearest; name search, category and country filters combine."""
    q = {**LANDMARK_VISIBLE, **_filters(q, category, country)}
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
        order = [("name", 1), ("id", 1)] if sort == "name" else [(_SORTS[sort], -1), ("id", 1)]
        items = await db.landmarks.find(q, _CARD).sort(order).skip(skip).limit(limit).to_list(limit)
    from services.reactions import attach
    await attach("landmark", items, user.get("user_id"))
    return {"items": items, "has_more": len(items) == limit}


@router.get("/landmarks/counts")
async def landmark_counts():
    """Visible landmarks per category (the Phase 25 shape) and per country (`?facets` callers read `countries`)."""
    from core.cache import cached

    async def build():
        rows = await db.landmarks.aggregate([{"$match": LANDMARK_VISIBLE},
                                             {"$group": {"_id": "$category", "n": {"$sum": 1}}}]).to_list(50)
        return {r["_id"]: r["n"] for r in rows}
    return await cached("landmarks:counts", 300, build)


@router.get("/landmarks/countries")
async def landmark_countries(scope: str = Query("library", pattern="^(library|checkins)$")):
    """Country filter options: visible landmarks (Encyclopedia) or countries with visible check-ins (Community)."""
    from core.cache import cached

    async def build():
        coll = db.landmarks if scope == "library" else db.landmark_checkins
        rows = await coll.aggregate([{"$match": {**LANDMARK_VISIBLE, "country": {"$nin": [None, ""]}}},
                                     {"$group": {"_id": "$country", "n": {"$sum": 1}}}, {"$sort": {"_id": 1}}]).to_list(400)
        return {"countries": [{"name": r["_id"], "count": r["n"]} for r in rows]}
    return await cached(f"landmarks:countries:{scope}", 120 if scope == "checkins" else 300, build)


_FEED_SORTS = {"newest": [("checked_in_at", -1), ("id", 1)], "oldest": [("checked_in_at", 1), ("id", 1)],
               "name": [("name", 1), ("checked_in_at", -1)], "loved": [("lm_hearts", -1), ("checked_in_at", -1)],
               "visited": [("lm_checkins", -1), ("checked_in_at", -1)]}
_FEED_PROJ = {"_id": 0, "id": 1, "landmark_id": 1, "user_id": 1, "user_name": 1, "user_picture": 1, "user_avatar_frame": 1,
              "user_private": 1, "name": 1, "category": 1, "country": 1, "lm_city": 1, "lm_hearts": 1, "lm_checkins": 1,
              "checked_in_at": 1, "hidden": 1}


async def _checkin_page(base: dict, sort: str, lat, lng, skip: int, limit: int) -> list:
    if sort == "nearest":
        if lat is None or lng is None:
            raise HTTPException(status_code=400, detail="Nearest needs your location.")
        rows = await db.landmark_checkins.aggregate([
            {"$geoNear": {"near": {"type": "Point", "coordinates": [lng, lat]}, "key": "lm_geo", "distanceField": "_d",
                          "query": base, "spherical": True}},
            {"$sort": {"_d": 1, "checked_in_at": -1}}, {"$skip": skip}, {"$limit": limit}, {"$project": {**_FEED_PROJ, "_d": 1}}]).to_list(limit)
        for r in rows:
            r["distance_km"] = round(r.pop("_d") / 1000, 1)
        return rows
    return await db.landmark_checkins.find(base, _FEED_PROJ).sort(_FEED_SORTS[sort]).skip(skip).limit(limit).to_list(limit)


async def _attach_photos_and_thumbs(rows: list):
    """Each check-in's own photo there (the member's newest) and the landmark's thumbnail as the fallback."""
    lids = list({r["landmark_id"] for r in rows})
    uids = list({r["user_id"] for r in rows})
    photos = {}
    async for p in db.landmark_photos.find({"landmark_id": {"$in": lids}, "user_id": {"$in": uids}},
                                           {"_id": 0, "landmark_id": 1, "user_id": 1, "image": 1}).sort("created_at", 1).limit(500):
        photos[(p["landmark_id"], p["user_id"])] = p["image"]
    thumbs = {d["id"]: (d.get("photo") or {}).get("thumb")
              async for d in db.landmarks.find({"id": {"$in": lids}}, {"_id": 0, "id": 1, "photo.thumb": 1})}
    for r in rows:
        r["photo"] = photos.get((r["landmark_id"], r["user_id"]))
        r["thumb"] = thumbs.get(r["landmark_id"])


@router.get("/landmarks/checkins")
async def checkins_feed(q: str = Query("", max_length=80), category: str = "", country: str = Query("", max_length=400),
                        sort: str = Query("newest", pattern="^(newest|oldest|name|nearest|loved|visited)$"),
                        lat: float | None = Query(None, ge=-90, le=90), lng: float | None = Query(None, ge=-180, le=180),
                        skip: int = Query(0, ge=0, le=10000), limit: int = Query(24, ge=1, le=48),
                        user: dict = Depends(optional_user)):
    """Community → Landmarks (REQ-347): members' check-ins at visible landmarks. Most loved / Most visited use the
    landmark's counts and Nearest the landmark's position (copied onto each check-in, so every sort is indexed).
    Private members are shown as "A private member", never named."""
    base = {**LANDMARK_VISIBLE, **_filters(q, category, country)}
    rows = await _checkin_page(base, sort, lat, lng, skip, limit)
    await _attach_photos_and_thumbs(rows)
    for r in rows:
        r.pop("hidden", None)
        r["city"] = r.pop("lm_city", None)
        r["heart_count"], r["checkin_count"] = r.pop("lm_hearts", 0), r.pop("lm_checkins", 0)
        if r.pop("user_private", False):
            for k in ("user_id", "user_name", "user_picture", "user_avatar_frame"):
                r.pop(k, None)
            r["user_private"] = True
            r["photo"] = None
    return {"items": rows, "has_more": len(rows) == limit}


async def passport_summary(user_id: str, latest: int = 3) -> dict:
    stamps = await db.landmark_checkins.find({"user_id": user_id}, {"_id": 0, "landmark_id": 1, "name": 1, "category": 1,
                                                                     "country": 1, "continent": 1, "checked_in_at": 1, "hidden": 1}) \
        .sort("checked_in_at", -1).limit(20000).to_list(20000)
    for st in stamps:
        st["removed"] = bool(st.pop("hidden", False))
    return {"stamps": len(stamps), "countries": len({s.get("country") for s in stamps if s.get("country")}),
            "continents": len({s.get("continent") for s in stamps if s.get("continent")}), "latest": stamps[:latest]}


_PASSPORT_SORTS = {"newest": [("checked_in_at", -1)], "oldest": [("checked_in_at", 1)], "name": [("name", 1)]}


@router.get("/landmarks/passport")
async def passport(q: str = Query("", max_length=80), category: str = "", country: str = Query("", max_length=400),
                   sort: str = Query("newest", pattern="^(newest|oldest|name|nearest)$"),
                   lat: float | None = Query(None, ge=-90, le=90), lng: float | None = Query(None, ge=-180, le=180),
                   user: dict = Depends(current_user)):
    """The member's stamps (search, filters and sorts server-side) with the header totals over the whole passport.
    Hidden landmarks stay as "Removed landmark" stamps (REQ-353); only admins can still open them."""
    uid = user["user_id"]
    base = {"user_id": uid, **_filters(q, category, country)}
    proj = {"_id": 0, "landmark_id": 1, "name": 1, "category": 1, "country": 1, "continent": 1, "checked_in_at": 1,
            "hidden": 1, "lm_city": 1}
    if sort == "nearest":
        if lat is None or lng is None:
            raise HTTPException(status_code=400, detail="Nearest needs your location.")
        rows = await db.landmark_checkins.aggregate([
            {"$geoNear": {"near": {"type": "Point", "coordinates": [lng, lat]}, "key": "lm_geo", "distanceField": "_d",
                          "query": base, "spherical": True}}, {"$limit": 5000}, {"$project": {**proj, "_d": 1}}]).to_list(5000)
        for r in rows:
            r["distance_km"] = round(r.pop("_d") / 1000, 1)
    else:
        rows = await db.landmark_checkins.find(base, proj).sort(_PASSPORT_SORTS[sort]).limit(5000).to_list(5000)
    thumbs = {d["id"]: (d.get("photo") or {}).get("thumb")
              async for d in db.landmarks.find({"id": {"$in": [r["landmark_id"] for r in rows]}}, {"_id": 0, "id": 1, "photo.thumb": 1})}
    admin = user_is_admin(user)
    for r in rows:
        r["city"], r["thumb"] = r.pop("lm_city", None), thumbs.get(r["landmark_id"])
        r["removed"] = bool(r.pop("hidden", False))
        r["can_open"] = admin or not r["removed"]
    every = {"user_id": uid}
    countries = sorted(c for c in await db.landmark_checkins.distinct("country", every) if c)
    return {"stamps": rows, "countries": countries,
            "totals": {"stamps": await db.landmark_checkins.count_documents(every), "countries": len(countries),
                       "continents": len([c for c in await db.landmark_checkins.distinct("continent", every) if c])}}


async def _landmark(landmark_id: str, user: dict | None = None) -> dict:
    """The landmark, or 404; hidden landmarks are only visible to admins."""
    lm = await db.landmarks.find_one({"id": landmark_id}, {"_id": 0, "geo": 0, "name_words": 0})
    if not lm or (lm.get("hidden") and not user_is_admin(user or {})):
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
    lm = await _landmark(landmark_id, user)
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
    lm["hidden"] = bool(lm.get("hidden"))
    for k in ("hidden_by", "hidden_at"):
        lm.pop(k, None)
    lm["suggested_by"] = _suggested_by(lm)
    lm["can_share"] = lm["is_admin"] or bool(lm.get("source") == "member" and uid and lm.get("creator_id") == uid)
    if lm.get("creator_private"):
        lm.pop("creator_id", None)
    for k in ("creator_name", "creator_picture", "creator_private", "suggestion_id"):
        lm.pop(k, None)
    return lm


def _suggested_by(lm: dict):
    """The "Suggested by" credit for member landmarks: private members are counted, never named."""
    if lm.get("source") != "member":
        return None
    if lm.get("creator_deleted"):
        return {"deleted": True}
    if lm.get("creator_private"):
        return {"private": True}
    return {"user_id": lm.get("creator_id"), "name": lm.get("creator_name"), "picture": lm.get("creator_picture")}


@router.post("/landmarks/{landmark_id}/checkin")
async def checkin(landmark_id: str, req: CheckinRequest, request: Request, user: dict = Depends(current_user)):
    """GPS check-in, once ever per member per landmark, no undo. The server checks the range."""
    _member_ok(user)
    from core.ratelimit import enforce_checkin_rate
    await enforce_checkin_rate(user["user_id"], request)
    lm = await db.landmarks.find_one({"id": landmark_id}, {"_id": 0})
    if not lm:
        raise HTTPException(status_code=404, detail="Landmark not found.")
    if lm.get("hidden"):  # REQ-355
        raise HTTPException(status_code=403, detail="This landmark isn't taking check-ins.")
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
           "lat": req.lat, "lng": req.lng, "accuracy": req.accuracy, "distance_m": round(dist), "checked_in_at": now,
           "name_words": search_words(lm["name"]), **checkin_copy(lm)}
    try:
        await db.landmark_checkins.insert_one(dict(doc))
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Already in your passport")
    # Phase 27: +25 XP once per landmark (durable record) and the landmark badges.
    await db.users.update_one({"user_id": user["user_id"]}, {"$addToSet": {"landmark_stamps": landmark_id}})
    from services.gamification import apply_badges
    thumb = (lm.get("photo") or {}).get("thumb")
    _, new_badges, level_up = await apply_badges(user, trigger={"kind": "landmark", "id": landmark_id, "label": lm["name"], "image": thumb})
    upd = await db.landmarks.find_one_and_update({"id": landmark_id}, {"$inc": {"checkin_count": 1}, "$set": {"last_checkin_at": now}},
                                                 projection={"_id": 0, "checkin_count": 1}, return_document=True)
    await sync_checkins(landmark_id)
    return {"is_checked_in": True, "checked_in_at": now, "checkin_count": (upd or {}).get("checkin_count", 0),
            "checkins": await _people(landmark_id),
            "stamp": {"name": lm["name"], "category": lm["category"], "checked_in_at": now},
            "xp_gained": 25, "new_badges": new_badges, "level_up": level_up}


def _photo_out(p: dict, uid) -> dict:
    out = {k: p.get(k) for k in ("id", "landmark_id", "image", "created_at")}
    out["mine"] = bool(uid) and p.get("user_id") == uid
    if not p.get("user_private"):
        out.update({k: p.get(k) for k in ("user_id", "user_name", "user_picture", "user_avatar_frame")})
    return out


@router.get("/landmarks/{landmark_id}/photos")
async def list_photos(landmark_id: str, skip: int = Query(0, ge=0, le=10000), limit: int = Query(24, ge=1, le=48),
                      user: dict = Depends(optional_user)):
    await _landmark(landmark_id, user)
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
    await _landmark(landmark_id, user)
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


# ---------- "Spotted at" (Phase 27, REQ-342–344) ----------

_SPOT_PROJ = {"_id": 0, "id": 1, "name": 1, "category": 1, "lat": 1, "lng": 1, "checkin": 1}
_MAX_REACH_M = 3100  # the largest check-in radius (airports, 3 km) plus a margin


async def _landmark_version() -> str:
    """New, hidden or restored landmarks refresh the cached links."""
    return f"{await db.landmarks.estimated_document_count()}h{await db.landmarks.count_documents({'hidden': True})}"


def _sample_path(points, step_m=150, cap=3000):
    """Every ~150 m along the stored path (dense enough for 200 m+ radii), at most 3,000 samples."""
    out = []
    for p in points or []:
        lat, lng = (p.get("lat"), p.get("lng")) if isinstance(p, dict) else (p[0], p[1])
        if lat is None or lng is None:
            continue
        if not out or haversine_m(out[-1][0], out[-1][1], lat, lng) >= step_m:
            out.append((lat, lng))
    if len(out) > cap:
        out = out[:: len(out) // cap + 1]
    return out


async def spotted_for_points(points, max_n=3) -> list:
    """Landmarks whose check-in range the points enter, in the order first reached (indexed geo query)."""
    if not points:
        return []
    pad = _MAX_REACH_M / 111_000
    lats, lngs = [p[0] for p in points], [p[1] for p in points]
    s, n = max(min(lats) - pad, -89.9), min(max(lats) + pad, 89.9)
    w, e = max(min(lngs) - pad * 2, -179.9), min(max(lngs) + pad * 2, 179.9)
    box = {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}
    cands = await db.landmarks.find({**LANDMARK_VISIBLE, "geo": {"$geoWithin": {"$geometry": box}}}, _SPOT_PROJ).limit(3000).to_list(3000)
    cell = 0.03  # ~3 km buckets so each landmark only checks nearby samples
    buckets = {}
    for i, (lat, lng) in enumerate(points):
        buckets.setdefault((int(lat // cell), int(lng // cell)), []).append((i, lat, lng))
    hits = []
    for lm in cands:
        r = (lm.get("checkin") or {}).get("radius_m") or 0
        cx, cy = int(lm["lat"] // cell), int(lm["lng"] // cell)
        first = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i, lat, lng in buckets.get((cx + dx, cy + dy), ()):
                    if (first is None or i < first) and haversine_m(lat, lng, lm["lat"], lm["lng"]) <= r:
                        first = i
        if first is not None:
            hits.append((first, haversine_m(points[first][0], points[first][1], lm["lat"], lm["lng"]), lm))
    hits.sort(key=lambda h: (h[0], h[1]))
    return [{"id": lm["id"], "name": lm["name"], "category": lm["category"]} for _, _, lm in hits[:max_n]]


async def _cached_spotted(coll, doc, key, compute):
    cached = doc.get("spotted_landmarks") or {}
    if cached.get("key") == key:
        return cached.get("items") or []
    items = await compute()
    await coll.update_one({"id": doc["id"]}, {"$set": {"spotted_landmarks": {"key": key, "items": items}}})
    return items


@router.get("/spotted/vehicle/{record_id}")
async def spotted_vehicle(record_id: str, user: dict = Depends(optional_user)):
    """A vehicle with an exact location inside a landmark's range; approximate (obscured) locations never link."""
    doc = await db.car_records.find_one({"id": record_id, "collected": {"$ne": False}},
                                        {"_id": 0, "id": 1, "user_id": 1, "lat": 1, "lng": 1, "location_precision": 1,
                                         "owner_locked": 1, "guest": 1, "spotted_landmarks": 1})
    if not doc or (doc.get("user_id") != user.get("user_id") and (doc.get("owner_locked") or doc.get("guest"))):
        raise HTTPException(status_code=404, detail="Vehicle not found")
    if doc.get("lat") is None or doc.get("lng") is None or (doc.get("location_precision") or "exact") != "exact":
        return {"items": []}
    key = f"{doc['lat']}:{doc['lng']}:{await _landmark_version()}"
    return {"items": await _cached_spotted(db.car_records, doc, key, lambda: spotted_for_points([(doc["lat"], doc["lng"])], 3))}


@router.get("/spotted/route/{route_id}")
async def spotted_route(route_id: str, user: dict = Depends(optional_user)):
    """Up to 3 landmarks the route's stored path passed within range, in the order passed."""
    doc = await db.routes.find_one({"id": route_id}, {"_id": 0, "id": 1, "user_id": 1, "visibility": 1, "location_precision": 1,
                                                      "spotted_landmarks": 1, "created_at": 1, "updated_at": 1, "path": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Route not found")
    if doc.get("visibility", "public") != "public" and doc.get("user_id") != user.get("user_id"):
        return {"items": []}
    if (doc.get("location_precision") or "exact") != "exact":
        return {"items": []}
    key = f"{doc.get('updated_at') or doc.get('created_at')}:{len(doc.get('path') or [])}:{await _landmark_version()}"

    async def compute():
        full = await db.routes.find_one({"id": route_id}, {"_id": 0, "points": 1})
        return await spotted_for_points(_sample_path((full or {}).get("points") or doc.get("path")), 3)
    return {"items": await _cached_spotted(db.routes, doc, key, compute)}


# ---------- Admin hide / restore (Phase 28, REQ-352–355) ----------

async def _clear_landmark_caches():
    from core.cache import cache_del, invalidate
    for prefix in ("landmarks:", "community:loved:"):
        invalidate(prefix)
    for key in ("landmarks:counts", "landmarks:countries:library", "landmarks:countries:checkins", "landmarks:hidden",
                *(f"community:loved:{n}:{e}" for n in range(1, 13) for e in (0, 1))):
        await cache_del(key)
    await db.precomputed.delete_one({"_id": "map:cells"})  # the low-zoom map pyramid rebuilds without / with it


async def _set_hidden(landmark_id: str, hidden: bool, admin: dict) -> dict:
    lm = await db.landmarks.find_one({"id": landmark_id}, {"_id": 0, "id": 1, "name": 1})
    if not lm:
        raise HTTPException(status_code=404, detail="Landmark not found.")
    upd = {"$set": {"hidden": True, "hidden_at": datetime.now(timezone.utc).isoformat(), "hidden_by": admin["user_id"]}} \
        if hidden else {"$unset": {"hidden": "", "hidden_at": "", "hidden_by": ""}}
    await db.landmarks.update_one({"id": landmark_id}, upd)
    await db.landmark_checkins.update_many({"landmark_id": landmark_id}, {"$set": {"hidden": hidden}})
    await _clear_landmark_caches()
    return {"id": landmark_id, "hidden": hidden}


@router.post("/admin/landmarks/{landmark_id}/hide")
async def hide_landmark(landmark_id: str, admin: dict = Depends(require_admin)):
    """Soft-hide: gone from every public listing, the map and search; check-ins, photos, comments and rewards stay."""
    return await _set_hidden(landmark_id, True, admin)


@router.post("/admin/landmarks/{landmark_id}/restore")
async def restore_landmark(landmark_id: str, admin: dict = Depends(require_admin)):
    return await _set_hidden(landmark_id, False, admin)


@router.get("/admin/landmarks/hidden")
async def hidden_landmarks(skip: int = Query(0, ge=0, le=10000), limit: int = Query(50, ge=1, le=100),
                           admin: dict = Depends(require_admin)):
    items = await db.landmarks.find({"hidden": True}, {"_id": 0, "id": 1, "name": 1, "category": 1, "city": 1, "country": 1,
                                                       "checkin_count": 1, "hidden_at": 1}) \
        .sort([("hidden_at", -1), ("id", 1)]).skip(skip).limit(limit).to_list(limit)
    return {"items": items, "has_more": len(items) == limit}
