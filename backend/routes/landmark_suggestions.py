"""Phase 26 (REQ-315–330): member landmark suggestions and the admin review queue. Pending suggestions are visible
only to their author and admins; approval turns one into an ordinary landmark with source "member"."""
import re
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from core.db import db
from core.filters import search_words
from core.deps import current_user, require_admin
from services.landmarks import CATEGORIES, haversine_m, is_private
from services.leveling import level_from_xp

router = APIRouter()

MIN_LEVEL = 5
MAX_PENDING = 3
MAX_PER_DAY = 5
REASON_MIN, REASON_MAX = 20, 280
NEAR_M, NAME_M = 300, 2000
REJECT_REASONS = ("Not a landmark", "Already listed", "Wrong location", "Not appropriate", "Other")
# The category's default check-in radius (Phase 24 approved ranges), single point.
DEFAULT_RADIUS = {"race_tracks": 1500, "roads_passes": 500, "car_culture": 250, "garages": 200, "transport_museums": 300,
                  "airports": 3000, "marinas_harbours": 1000, "heritage_rail": 300, "space": 1000, "cycling": 300,
                  "offroad": 1000}
_OUT = {"_id": 0, "geo": 0}
_STOP = {"the", "of", "and", "a", "an", "de", "la", "le", "du", "der", "die", "das"}


def _tokens(name: str) -> set:
    return {t for t in re.findall(r"[a-z0-9]+", (name or "").lower()) if len(t) > 1 and t not in _STOP}


def similar_name(a: str, b: str) -> bool:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return False
    return len(ta & tb) / min(len(ta), len(tb)) >= 0.6


async def find_duplicates(lat: float, lng: float, name: str = "", exclude_id: str | None = None) -> list:
    """Landmarks and pending suggestions within 300 m, or with a similar name within 2 km (indexed $geoWithin)."""
    near = {"geo": {"$geoWithin": {"$centerSphere": [[lng, lat], NAME_M / 6378100]}}}
    out = []
    for kind, coll, extra in (("landmark", db.landmarks, {}), ("suggestion", db.landmark_suggestions, {"status": "pending"})):
        async for d in coll.find({**near, **extra}, {"_id": 0, "id": 1, "name": 1, "category": 1, "lat": 1, "lng": 1}).limit(200):
            if d["id"] == exclude_id:
                continue
            dist = haversine_m(lat, lng, d["lat"], d["lng"])
            if dist <= NEAR_M or similar_name(name, d["name"]):
                out.append({**d, "kind": kind, "distance_m": round(dist)})
    return sorted(out, key=lambda d: d["distance_m"])[:10]


async def _member_level(user_id: str) -> int:
    u = await db.users.find_one({"user_id": user_id}, {"_id": 0, "xp": 1})
    return level_from_xp((u or {}).get("xp") or 0)


def _require_member(user: dict):
    if not user.get("user_id") or user.get("is_guest"):
        raise HTTPException(status_code=403, detail="Sign in to suggest a landmark.")


@router.get("/landmark-suggestions/eligibility")
async def eligibility(user: dict = Depends(current_user)):
    _require_member(user)
    level = await _member_level(user["user_id"])
    pending = await db.landmark_suggestions.count_documents({"user_id": user["user_id"], "status": "pending"})
    return {"level": level, "min_level": MIN_LEVEL, "eligible": level >= MIN_LEVEL, "pending": pending,
            "max_pending": MAX_PENDING, "categories": [{"id": k, "label": v} for k, v in CATEGORIES.items()]}


@router.get("/landmark-suggestions/duplicates")
async def duplicates(lat: float = Query(..., ge=-90, le=90), lng: float = Query(..., ge=-180, le=180),
                     name: str = Query("", max_length=120), user: dict = Depends(current_user)):
    """Before submitting: possible duplicates. Pending ones are named only for admins or their own author."""
    _require_member(user)
    from services.users import user_is_admin
    admin = user_is_admin(user)
    own = set(await db.landmark_suggestions.distinct("id", {"user_id": user["user_id"], "status": "pending"}))
    found = await find_duplicates(lat, lng, name)
    return {"items": [d if d["kind"] == "landmark" or admin or d["id"] in own
                      else {"kind": "suggestion", "id": None, "name": "A suggestion waiting for review", "category": d["category"],
                            "distance_m": d["distance_m"]} for d in found]}


@router.post("/landmark-suggestions")
async def submit(name: str = Form(""), category: str = Form(""), reason: str = Form(""),
                 lat: float | None = Form(None), lng: float | None = Form(None), image: UploadFile | None = File(None),
                 user: dict = Depends(current_user)):
    _require_member(user)
    if await _member_level(user["user_id"]) < MIN_LEVEL:
        raise HTTPException(status_code=403, detail=f"Suggesting landmarks unlocks at level {MIN_LEVEL}.")
    name, reason = " ".join(name.split()), " ".join(reason.split())
    missing = [label for ok, label in ((2 <= len(name) <= 120, "a name"), (category in CATEGORIES, "a category"),
                                       (lat is not None and lng is not None and -90 <= lat <= 90 and -180 <= lng <= 180, "a location"),
                                       (REASON_MIN <= len(reason) <= REASON_MAX, f"why it's special ({REASON_MIN}–{REASON_MAX} characters)"))
               if not ok]
    if missing:
        raise HTTPException(status_code=422, detail="Please add " + ", ".join(missing) + ".")
    uid = user["user_id"]
    if await db.landmark_suggestions.count_documents({"user_id": uid, "status": "pending"}) >= MAX_PENDING:
        raise HTTPException(status_code=429, detail=f"You already have {MAX_PENDING} suggestions waiting for review. "
                                                    "Please wait for those, or withdraw one.")
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    if await db.landmark_suggestions.count_documents({"user_id": uid, "created_at": {"$gte": today}}) >= MAX_PER_DAY:
        raise HTTPException(status_code=429, detail=f"You've made {MAX_PER_DAY} suggestions today. Please try again tomorrow.")
    from services.ai import moderate_user_text, moderation_error
    for field, text in (("name", name), ("reason", reason)):
        allowed, why = await moderate_user_text(text, "That text isn't allowed. Please reword it.")
        if not allowed:
            raise moderation_error(field, why)
    photo = None
    if image is not None and image.filename:
        from services.images import intake_upload
        from services.ai import moderate_image_or_raise
        from services.storage import store_value
        value = await intake_upload(image, "photo")
        await moderate_image_or_raise(value, "photo")
        photo = await store_value(f"landmark-suggestions/{uid}", value)
    import routes.geo as geo
    city, country = await geo.place_parts(lat, lng)  # module attribute: the test server swaps in a fake
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": f"lms_{uuid.uuid4().hex[:12]}", "user_id": uid, "user_name": user.get("name") or "A member",
           "user_picture": user.get("picture"), "user_private": is_private(user),
           "name": name, "category": category, "reason": reason, "lat": lat, "lng": lng,
           "geo": {"type": "Point", "coordinates": [lng, lat]}, "city": city, "country": country, "photo": photo,
           "status": "pending", "created_at": now}
    await db.landmark_suggestions.insert_one(dict(doc))
    doc.pop("geo")
    return doc


@router.get("/landmark-suggestions/mine")
async def mine(user: dict = Depends(current_user)):
    _require_member(user)
    items = await db.landmark_suggestions.find({"user_id": user["user_id"], "status": {"$ne": "withdrawn"}}, _OUT) \
        .sort("created_at", -1).limit(200).to_list(200)
    return {"items": items}


@router.delete("/landmark-suggestions/{sid}")
async def withdraw(sid: str, user: dict = Depends(current_user)):
    s = await db.landmark_suggestions.find_one({"id": sid, "user_id": user.get("user_id")}, {"_id": 0})
    if not s:
        raise HTTPException(status_code=404, detail="Suggestion not found.")
    if s["status"] != "pending":
        raise HTTPException(status_code=400, detail="Only a pending suggestion can be withdrawn.")
    await db.landmark_suggestions.update_one({"id": sid}, {"$set": {"status": "withdrawn", "withdrawn_at": datetime.now(timezone.utc).isoformat()}})
    if s.get("photo"):
        from services.storage import delete_values
        await delete_values([s["photo"]])
    return {"withdrawn": True}


# ---------- admin review ----------

class ApproveRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    radius_m: int | None = Field(default=None, ge=50, le=10000)


class RejectRequest(BaseModel):
    reason: str
    note: str | None = Field(default=None, max_length=280)


@router.get("/admin/landmark-suggestions")
async def admin_queue(_: dict = Depends(require_admin)):
    """Pending suggestions, oldest first, with possible duplicates and the suggester's level and history."""
    items = await db.landmark_suggestions.find({"status": "pending"}, _OUT).sort("created_at", 1).limit(100).to_list(100)
    for s in items:
        s["duplicates"] = await find_duplicates(s["lat"], s["lng"], s["name"], exclude_id=s["id"])
        s["default_radius_m"] = DEFAULT_RADIUS[s["category"]]
        hist = await db.landmark_suggestions.aggregate([{"$match": {"user_id": s["user_id"]}},
                                                        {"$group": {"_id": "$status", "n": {"$sum": 1}}}]).to_list(10)
        s["suggester"] = {"level": await _member_level(s["user_id"]), "history": {h["_id"]: h["n"] for h in hist}}
    return {"items": items}


async def _pending(sid: str) -> dict:
    s = await db.landmark_suggestions.find_one({"id": sid}, {"_id": 0})
    if not s:
        raise HTTPException(status_code=404, detail="Suggestion not found.")
    if s["status"] != "pending":
        raise HTTPException(status_code=409, detail="This suggestion has already been reviewed or withdrawn.")
    return s


@router.post("/admin/landmark-suggestions/{sid}/approve")
async def approve(sid: str, req: ApproveRequest, admin: dict = Depends(require_admin)):
    s = await _pending(sid)
    category = req.category or s["category"]
    if category not in CATEGORIES:
        raise HTTPException(status_code=422, detail="Unknown category.")
    lat, lng = (req.lat, req.lng) if req.lat is not None and req.lng is not None else (s["lat"], s["lng"])
    name = " ".join((req.name or s["name"]).split())
    now = datetime.now(timezone.utc).isoformat()
    continent = (await db.landmarks.find_one({"country": s.get("country"), "continent": {"$ne": None}}, {"_id": 0, "continent": 1}) or {}).get("continent") if s.get("country") else None
    lm = {"id": f"lm_s{uuid.uuid4().hex[:12]}", "source": "member", "suggestion_id": sid, "qid": None, "name": name,
          "name_words": search_words(name), "about_source": "reason", "facts": [], "category": category, "categories": [category], "class": None, "lat": lat, "lng": lng,
          "geo": {"type": "Point", "coordinates": [lng, lat]}, "city": s.get("city"), "country": s.get("country"),
          "continent": continent, "heritage": False, "enwiki": None, "about": s["reason"],
          "photo": {"thumb": s["photo"], "page": None, "artist": None, "licence": None} if s.get("photo") else None,
          "checkin": {"mode": "point", "radius_m": req.radius_m or DEFAULT_RADIUS[category], "accuracy_cap_m": 100, "waypoints": []},
          "creator_id": s["user_id"], "creator_name": s.get("user_name"), "creator_picture": s.get("user_picture"),
          "creator_private": bool(s.get("user_private")), "heart_count": 0, "checkin_count": 0, "last_checkin_at": None,
          "created_at": now}
    claimed = await db.landmark_suggestions.update_one({"id": sid, "status": "pending"}, {"$set": {
        "status": "approved", "landmark_id": lm["id"], "reviewed_at": now, "reviewed_by": admin.get("user_id")}})
    if not claimed.modified_count:
        raise HTTPException(status_code=409, detail="This suggestion has already been reviewed or withdrawn.")
    await db.landmarks.insert_one(dict(lm))
    await db.precomputed.delete_one({"_id": "map:cells"})  # the new pin shows on the low-zoom map at once
    from core.cache import invalidate
    invalidate("landmarks:")
    # +50 XP once per approved landmark: a durable per-member record that recompute reads (like challenge_weeks).
    await db.users.update_one({"user_id": s["user_id"]}, {"$addToSet": {"landmark_approvals": lm["id"]}})
    member = await db.users.find_one({"user_id": s["user_id"]}, {"_id": 0})
    if member:
        from services.gamification import apply_badges
        await apply_badges(member)
    from services.notifications import notify
    await notify(s["user_id"], "landmark_review", "Landmark approved!", f"{name} is now on the map. You earned 50 XP.",
                 "Sparkles", link=f"/landmarks/{lm['id']}", dedupe_key=f"lmsug_{sid}")
    lm.pop("geo")
    return lm


@router.post("/admin/landmark-suggestions/{sid}/reject")
async def reject(sid: str, req: RejectRequest, admin: dict = Depends(require_admin)):
    if req.reason not in REJECT_REASONS:
        raise HTTPException(status_code=422, detail="Choose a reason.")
    s = await _pending(sid)
    note = " ".join((req.note or "").split()) or None
    await db.landmark_suggestions.update_one({"id": sid}, {"$set": {
        "status": "rejected", "reject_reason": req.reason, "reject_note": note,
        "reviewed_at": datetime.now(timezone.utc).isoformat(), "reviewed_by": admin.get("user_id")}})
    from services.notifications import notify
    body = f"{s['name']} wasn't approved: {req.reason}." + (f" {note}" if note else "")
    await notify(s["user_id"], "landmark_review", "Landmark suggestion reviewed", body, "Bell",
                 link="/garage?tab=landmarks", dedupe_key=f"lmsug_{sid}")
    return {"rejected": True}


async def erase_member_suggestions(uid: str):
    """Account deletion: drop the member's suggestions (and unused photos); approved landmarks stay, credited to a
    deleted member."""
    docs = await db.landmark_suggestions.find({"user_id": uid}, {"_id": 0, "status": 1, "photo": 1}).to_list(5000)
    unused = [d["photo"] for d in docs if d.get("photo") and d["status"] != "approved"]
    await db.landmark_suggestions.delete_many({"user_id": uid})
    if unused:
        from services.storage import delete_values
        await delete_values(unused)
    await db.landmarks.update_many({"creator_id": uid}, {"$set": {"creator_id": None, "creator_deleted": True,
                                                                  "creator_name": None, "creator_picture": None}})
