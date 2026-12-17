from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from datetime import datetime, timedelta, timezone
from pymongo.errors import DuplicateKeyError
import uuid

from core.db import db
from core.deps import current_user, optional_user
from core.feeds import known_filter, route_filter, user_filter, distance_km
from core.filters import make_cond, KIND_COUNTS_GROUP, apply_vehicle_filters, facet_match, facet_key, body_cond, body_counts
from core.cache import cached
from holidays import active_window_range, SEASONAL_METRIC
from services import precompute
from services.search import fresh_vocab, suggest_from_vocab, vocab
from services.reactions import REACTIONS, TARGET_TYPES, toggle, attach
from services.rarity import TIER_EXPR, rarity_from_record
from services.vehicle_types import REAL_ONLY
from services.frames import attach_live_frames
from models.schemas import ReportCreate
from services.notifications import (
    notify_reaction, notify_most_loved_top, notify_rarest_find,
    notify_most_loved_overtaken, notify_most_loved_reclaimed,
    notify_scene_of_week,
)

from routes.sprite_drafts import DRAFT_FIELDS
_DRAFT_HIDE = {f: 0 for f in DRAFT_FIELDS}

router = APIRouter()

_REPORT_COLLECTIONS = {"vehicle": "car_records", "route": "routes", "event": "events", "event_photo": "event_photos", "comment": "comments"}
_REPORT_OWNER_FIELD = {"vehicle": "user_id", "route": "user_id", "event": "creator_id", "event_photo": "user_id", "comment": "user_id"}
_REPORT_WINDOW_MIN = 60
_REPORT_MAX_PER_WINDOW = 30


@router.post("/report")
async def create_report(req: ReportCreate, user: dict = Depends(current_user)):
    # Reporting is a write action: demo/guest accounts can't flag content.
    if user.get("is_guest"):
        raise HTTPException(status_code=403, detail="Sign in to report content.")
    coll = _REPORT_COLLECTIONS[req.target_type]
    owner_field = _REPORT_OWNER_FIELD[req.target_type]
    target = await db[coll].find_one({"id": req.target_id}, {"_id": 0, owner_field: 1})
    if not target:
        raise HTTPException(status_code=404, detail="That content no longer exists.")
    if target.get(owner_field) == user["user_id"]:
        raise HTTPException(status_code=400, detail="You can't report your own content.")
    now = datetime.now(timezone.utc)
    # Per-reporter throttle: dedupe already caps one report per item, but this
    # stops a single account from spamming reports across many different items.
    window_start = (now - timedelta(minutes=_REPORT_WINDOW_MIN)).isoformat()
    recent = await db.content_reports.count_documents(
        {"reporter_id": user["user_id"], "created_at": {"$gte": window_start}}
    )
    if recent >= _REPORT_MAX_PER_WINDOW:
        raise HTTPException(status_code=429, detail="You're reporting too quickly. Please try again later.")
    now_iso = now.isoformat()
    # Dedupe: one report per reporter per item. Re-reporting refreshes/resurfaces it.
    # The (target_type,target_id,reporter_id) unique index makes this race-safe;
    # a concurrent first-time insert that loses the race is treated as success.
    already = await db.content_reports.find_one(
        {"target_type": req.target_type, "target_id": req.target_id, "reporter_id": user["user_id"], "archived": {"$ne": True}}, {"_id": 1})
    if already:
        return {"reported": True, "already_reported": True}
    try:
        await db.content_reports.update_one(
            {"target_type": req.target_type, "target_id": req.target_id, "reporter_id": user["user_id"]},
            {
                "$set": {"reason": (req.reason or "").strip() or None, "read": False, "archived": False, "created_at": now_iso},
                "$setOnInsert": {"id": f"rep_{uuid.uuid4().hex[:12]}"},
            },
            upsert=True,
        )
    except DuplicateKeyError:
        pass
    from services.email import admin_forward
    await admin_forward("content report", [
        ("Type", req.target_type),
        ("Target ID", req.target_id),
        ("Reason", (req.reason or "").strip() or "(none given)"),
        ("Reporter", user.get("user_id")),
    ])
    return {"reported": True}

# Any collected record that produced a sprite is a recognized vehicle.
# guest clones are excluded so they never leak into community feeds/stats.
KNOWN_FILTER = {"vehicle_type": {"$nin": ["None", None]}, "collected": {"$ne": False}, "guest": {"$ne": True}}


def _feed_search(q: str):
    q = (q or "").strip().replace('"', "")
    if not q:
        return None
    # Each word quoted => every word must match (AND), across make, model, etc. ("Dodge Viper").
    return {"$text": {"$search": " ".join(f'"{w}"' for w in q.split()[:6])}}


_FEED_SORTS = {
    "newest": ("created_at", -1),
    "oldest": ("created_at", 1),
    "spotted_newest": ("spot_sort_at", -1),
    "spotted_oldest": ("spot_sort_at", 1),
    "make": ("make", 1),
}


async def _flag_encyclopedia(docs):
    """has_encyclopedia: an encyclopedia entry exists for the card's make + model."""
    keys = list({f"{d.get('make')}|{d.get('model')}".lower() for d in docs})
    have = set(await db.vehicle_info.distinct("make_model_key", {"make_model_key": {"$in": keys}})) if keys else set()
    for d in docs:
        d["has_encyclopedia"] = f"{d.get('make')}|{d.get('model')}".lower() in have


@router.get("/feed")
async def get_feed(
    limit: int = 30,
    skip: int = 0,
    q: str = "",
    type: str = "all",
    sort: str = "newest",
    trait: str = "",
    livery: str = "",
    color: str = "",
    trim: str = "",
    style: str = "", rarity: str = "", kind: str = "", body: str = "",
    make: str = "",
    following: bool = False,
    scene: bool = False,
    lat: float = None,
    lng: float = None,
    before: str = None,
    before_id: str = None,
    user: dict = Depends(optional_user),
):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    query = known_filter(user)
    if make.strip():  # exact make, any case (Discover's "Trending Make" opens the feed with it)
        query.setdefault("$and", []).append(make_cond(make))
    if scene:
        query["bg_mode"] = "scene"
    if following:
        ids = await db.follows.distinct("following_id", {"follower_id": user.get("user_id")})
        if not ids:
            return []
        query["user_id"] = {"$in": ids}
        query.pop("owner_private", None)  # followers still see a private member's vehicles
    sf = _feed_search(q)
    if sf:
        query.update(sf)  # $text at top level (uses the record_text index)
    and_conds = []
    apply_vehicle_filters(query, and_conds, type=type, trait=trait, livery=livery,
                          color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    bc = await body_cond(body)
    if bc:
        and_conds.append(bc)
    if and_conds:
        query["$and"] = and_conds
    if sort == "nearest" and lat is not None and lng is not None:
        if sf:
            # $text search can't share a pipeline with $geoNear (both must be the
            # first stage), so this rare combo keeps the bounded light-scan path.
            light = await db.car_records.find(
                query, {"_id": 0, "id": 1, "lat": 1, "lng": 1}
            ).limit(3000).to_list(3000)
            light.sort(key=lambda d: distance_km(lat, lng, d.get("lat"), d.get("lng")))
            page_ids = [d["id"] for d in light[skip:skip + limit] if d.get("id")]
            if not page_ids:
                return []
            found = await db.car_records.find(
                {**query, "id": {"$in": page_ids}}, {"_id": 0, "geo": 0, **_DRAFT_HIDE}
            ).to_list(len(page_ids))
            by_id = {d["id"]: d for d in found}
            docs = [by_id[i] for i in page_ids if i in by_id]
        else:
            # Indexed geo sort: $geoNear uses the 2dsphere index (car_geo) and only
            # returns the requested page. Records without a location are excluded.
            docs = await db.car_records.aggregate([
                {"$geoNear": {
                    "near": {"type": "Point", "coordinates": [lng, lat]},
                    "distanceField": "_dist",
                    "query": {**query, "geo": {"$exists": True}},
                    "spherical": True,
                }},
                {"$skip": skip},
                {"$limit": limit},
                {"$project": {"_id": 0, "geo": 0, "_dist": 0, **_DRAFT_HIDE}},
            ]).to_list(limit)
    elif sort == "hearted":
        from services.reactions import most_loved_page
        docs = await most_loved_page(db.car_records, query, "vehicle", skip, limit, {"_id": 0, "geo": 0, **_DRAFT_HIDE})
    else:
        field, direction = _FEED_SORTS.get(sort, _FEED_SORTS["newest"])
        if sort == "newest" and before:
            # Keyset pagination: page by (created_at, id) instead of skip so deep
            # scrolls stay O(page) as the feed grows. Frontend sends the last
            # loaded item's created_at + id as the cursor.
            keyset = {"$or": [
                {"created_at": {"$lt": before}},
                {"created_at": before, "id": {"$lt": before_id or ""}},
            ]}
            docs = await db.car_records.find(
                {"$and": [query, keyset]}, {"_id": 0, "geo": 0, **_DRAFT_HIDE}
            ).sort([("created_at", -1), ("id", -1)]).limit(limit).to_list(limit)
        else:
            cursor = db.car_records.find(query, {"_id": 0, "geo": 0, **_DRAFT_HIDE})
            if sort == "make":
                cursor = cursor.collation({"locale": "en", "strength": 2})  # case-insensitive A–Z
            if sort == "newest":
                cursor = cursor.sort([("created_at", -1), ("id", -1)])
            elif sort.startswith("spotted_"):
                cursor = cursor.sort([(field, direction), ("id", direction)])
            else:
                cursor = cursor.sort(field, direction)
            docs = await cursor.skip(skip).limit(limit).to_list(limit)
    # Normalize legacy records that predate the location/user_name fields.
    for d in docs:
        d.setdefault("user_name", None)
        d.setdefault("vehicle_type", "Car")
        d.setdefault("lat", None)
        d.setdefault("lng", None)
        d.setdefault("location_precision", None)
        d.setdefault("place_name", None)
    await attach("vehicle", docs, user.get("user_id"))
    await _flag_encyclopedia(docs)
    await attach_live_frames(docs)
    return docs


@router.get("/feed/type-counts")
async def feed_type_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                           color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                           user: dict = Depends(optional_user)):
    """Per-vehicle-type counts across the public feed (respects search + other filters)."""
    async def _compute():
        match = facet_match(known_filter(user), skip="type", type=type, trait=trait,
                            livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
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

    key = facet_key("type", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:type-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/feed/suggest")
async def feed_suggest(q: str = "", user: dict = Depends(optional_user)):
    if not (q or "").strip():
        return []
    return suggest_from_vocab(await fresh_vocab(await precompute.get("feed:vocab"), known_filter(user)), q)


@router.get("/feed/trait-counts")
async def feed_trait_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                            color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                            user: dict = Depends(optional_user)):
    """Per-trait counts across the public feed (respects search + other filters)."""
    async def _compute():
        base = {**known_filter(user), "traits": {"$exists": True, "$ne": []}}
        match = facet_match(base, skip="trait", type=type, trait=trait, livery=livery,
                            color=color, trim=trim, style=style, rarity=rarity, kind=kind)
        sf = _feed_search(q)
        if sf:
            match.update(sf)
        rows = await db.car_records.aggregate([
            {"$match": match},
            {"$unwind": "$traits"},
            {"$group": {"_id": "$traits", "count": {"$sum": 1}}},
        ]).to_list(500)
        counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
        total = await db.car_records.count_documents(match)
        return {"total": total, "counts": counts}

    key = facet_key("trait", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:trait-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/feed/livery-counts")
async def feed_livery_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                             color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                             user: dict = Depends(optional_user)):
    async def _compute():
        base = {**known_filter(user), "livery": {"$nin": [None, ""]}}
        match = facet_match(base, skip="paint", type=type, trait=trait, livery=livery,
                            color=color, trim=trim, style=style, rarity=rarity, kind=kind)
        sf = _feed_search(q)
        if sf:
            match.update(sf)
        rows = await db.car_records.aggregate([
            {"$match": match},
            {"$group": {"_id": "$livery", "count": {"$sum": 1}}},
        ]).to_list(500)
        counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
        return {"total": sum(counts.values()), "counts": counts}

    key = facet_key("paint", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:livery-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/feed/color-counts")
async def feed_color_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                            color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                            user: dict = Depends(optional_user)):
    async def _compute():
        base = {**known_filter(user), "color": {"$nin": [None, "", "Unknown", "unknown", "N/A", "n/a"]}}
        match = facet_match(base, skip="paint", type=type, trait=trait, livery=livery,
                            color=color, trim=trim, style=style, rarity=rarity, kind=kind)
        sf = _feed_search(q)
        if sf:
            match.update(sf)
        rows = await db.car_records.aggregate([
            {"$match": match},
            {"$group": {"_id": "$color", "count": {"$sum": 1}}},
        ]).to_list(500)
        counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
        return {"total": sum(counts.values()), "counts": counts}

    key = facet_key("paint", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:color-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/feed/trim-counts")
async def feed_trim_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                           color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                           user: dict = Depends(optional_user)):
    """Per-trim counts across the public feed (respects search + other filters)."""
    async def _compute():
        base = {**known_filter(user), "trim": {"$nin": [None, "", "Unknown", "unknown", "N/A", "n/a"]}}
        match = facet_match(base, skip="trim", type=type, trait=trait, livery=livery,
                            color=color, trim=trim, style=style, rarity=rarity, kind=kind)
        sf = _feed_search(q)
        if sf:
            match.update(sf)
        rows = await db.car_records.aggregate([
            {"$match": match},
            {"$group": {"_id": "$trim", "count": {"$sum": 1}}},
        ]).to_list(500)
        counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
        return {"total": sum(counts.values()), "counts": counts}

    key = facet_key("trim", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:trim-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/feed/style-counts")
async def feed_style_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                            color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                            user: dict = Depends(optional_user)):
    """Per-art-style counts across the public feed's artwork (respects search + other filters)."""
    async def _compute():
        base = {**known_filter(user), "sprite_image": {"$nin": [None, ""]}}
        match = facet_match(base, skip="style", type=type, trait=trait, livery=livery,
                            color=color, trim=trim, style=style, rarity=rarity, kind=kind)
        sf = _feed_search(q)
        if sf:
            match.update(sf)
        rows = await db.car_records.aggregate([
            {"$match": match},
            {"$group": {"_id": {"$ifNull": ["$art_style", "pixel_art"]}, "count": {"$sum": 1}}},
        ]).to_list(100)
        counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
        no_art = {**match, "sprite_image": {"$in": [None, ""]}}
        no_art.pop("art_style", None)
        return {"total": sum(counts.values()), "counts": counts, "no_artwork": await db.car_records.count_documents(no_art)}

    key = facet_key("style", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:style-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/feed/rarity-counts")
async def feed_rarity_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                             color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                             user: dict = Depends(optional_user)):
    """Per-rarity-tier counts across the public feed's AI-rated vehicles."""
    async def _compute():
        base = {**known_filter(user), "rarity_score": {"$ne": None}}
        match = facet_match(base, skip="rarity", type=type, trait=trait, livery=livery,
                            color=color, trim=trim, style=style, rarity=rarity, kind=kind)
        sf = _feed_search(q)
        if sf:
            match.update(sf)
        rows = await db.car_records.aggregate([
            {"$match": match},
            {"$group": {"_id": TIER_EXPR, "count": {"$sum": 1}}},
        ]).to_list(10)
        counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
        return {"total": sum(counts.values()), "counts": counts}

    key = facet_key("rarity", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:rarity-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/feed/kind-counts")
async def feed_kind_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                           color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                           user: dict = Depends(optional_user)):
    """Real / Toy / Fictional counts across the public feed."""
    async def _compute():
        match = facet_match(known_filter(user), skip="kind", type=type, trait=trait, livery=livery,
                            color=color, trim=trim, style=style, rarity=rarity, kind=kind)
        sf = _feed_search(q)
        if sf:
            match.update(sf)
        rows = await db.car_records.aggregate([{"$match": match}, KIND_COUNTS_GROUP]).to_list(1)
        counts = {k: v for k, v in (rows[0] if rows else {}).items() if k != "_id" and v}
        return {"counts": counts}

    key = facet_key("kind", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:kind-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/feed/body-counts")
async def feed_body_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                           color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "",
                           user: dict = Depends(optional_user)):
    """Body style counts across the public feed, from each make + model's encyclopedia entry."""
    async def _compute():
        match = facet_match(known_filter(user), skip="body", type=type, trait=trait, livery=livery,
                            color=color, trim=trim, style=style, rarity=rarity, kind=kind)
        sf = _feed_search(q)
        if sf:
            match.update(sf)
        return {"counts": await body_counts(match)}

    key = facet_key("body", q=q, type=type, trait=trait, livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind)
    return await cached(f"feed:body-counts:{key}", 30, _compute)  # plain TTL: one value per window (SWR flipped values)


@router.get("/community/rarest")
async def community_rarest(limit: int = 5, user: dict = Depends(optional_user)):
    """Spotlight the rarest finds: the top vehicles by AI real-world rarity score,
    ties broken by most recent."""
    return await _rarest_rows(limit, user)


async def _rarest_rows(limit: int = 5, user=None):
    limit = max(1, min(limit, 12))

    async def _compute():
        rows = await db.car_records.find(
            # Rank by the AI real-world rarity score (ties → most recent). Diecast
            # and never-rated vehicles are excluded (they have no real-vehicle score).
            {**known_filter(user), "sprite_image": {"$nin": [None, ""]},
             "vehicle_type": {"$nin": ["None", None]}, **REAL_ONLY, "rarity_score": {"$ne": None}},
            {"_id": 0, "id": 1, "make": 1, "model": 1, "year": 1, "sprite_image": 1,
             "vehicle_type": 1, "rarity_score": 1, "rarity_reason": 1},
        ).sort([("rarity_score", -1), ("created_at", -1), ("id", -1)]).to_list(limit)
        out = []
        for r in rows:
            rar = rarity_from_record(r)
            if not rar:
                continue
            out.append({"id": r["id"], "make": r.get("make"), "model": r.get("model"),
                        "year": r.get("year"), "sprite_image": r.get("sprite_image"),
                        "rarity": rar})
        return out

    return await cached(f"community:rarest:v2:{limit}", 60, _compute)


@router.get("/public/scan/{record_id}")
async def public_scan(record_id: str, user: dict = Depends(optional_user)):
    doc = await db.car_records.find_one({"id": record_id, "collected": {"$ne": False}}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    is_owner = doc.get("user_id") == user.get("user_id")
    # Hide content from locked/guest owners from everyone but the owner
    # themselves, matching the feed/map exclusions.
    if not is_owner and (doc.get("owner_locked") or doc.get("guest")):
        raise HTTPException(status_code=404, detail="Vehicle not found")
    for f in DRAFT_FIELDS:
        doc.pop(f, None)
    await attach("vehicle", [doc], user.get("user_id"))
    await _flag_encyclopedia([doc])
    await attach_live_frames([doc])
    return doc



_UNKNOWN = ["", "Unknown", "unknown", None]
_NO_COLOR = _UNKNOWN + ["N/A", "n/a", "None", "none", "null"]


def _trending_color_pipeline(match: dict, week: str) -> list:
    """Most-spotted colour among vehicles added in the last 7 days; ties broken A–Z so it stays put."""
    return [
        {"$match": {**match, "created_at": {"$gte": week}, "color": {"$nin": _NO_COLOR}}},
        {"$group": {"_id": "$color", "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}}, {"$limit": 1},
    ]


@router.get("/community/stats")
async def community_stats(user: dict = Depends(optional_user)):
    return await precompute.get("community:stats")


async def _compute_community_stats(user):
    week = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    known = known_filter(user)
    rfilter = route_filter(user)

    async def one(pipeline):
        rows = await db.car_records.aggregate(pipeline).to_list(1)
        return rows[0] if rows else None

    trend = await one([
        {"$match": {**known, "created_at": {"$gte": week}, "make": {"$nin": _UNKNOWN}}},
        {"$group": {"_id": "$make", "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}}, {"$limit": 1},
    ])
    style = await one([
        {"$match": known},
        {"$group": {"_id": {"$ifNull": ["$vehicle_type", "Car"]}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}}, {"$limit": 1},
    ])
    model = await one([
        {"$match": {**known, "make": {"$nin": _UNKNOWN}}},
        {"$group": {"_id": {"make": "$make", "model": "$model"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}}, {"$limit": 1},
    ])
    rare = await one([
        # Toys and fictional vehicles excluded from the rarest spotlight — they have
        # their own badge tracks, not the real-vehicle rarity economy.
        {"$match": {**known, "make": {"$nin": _UNKNOWN}, **REAL_ONLY}},
        {"$group": {"_id": {"make": "$make", "model": "$model"}, "count": {"$sum": 1}}},
        {"$match": {"count": 1}},
        {"$sort": {"_id.make": 1, "_id.model": 1}}, {"$limit": 1},  # deterministic (was $sample)
    ])
    top_color = await one([
        {"$match": {**known, "color": {"$nin": _NO_COLOR}}},
        {"$group": {"_id": "$color", "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}}, {"$limit": 1},
    ])
    places = await one([
        {"$match": {**known, "lat": {"$ne": None}, "lng": {"$ne": None}}},
        {"$group": {"_id": {"lat": {"$round": ["$lat", 1]}, "lng": {"$round": ["$lng", 1]}}}},
        {"$count": "n"},
    ])
    total_scans = await db.car_records.count_documents(known)
    new_week = await db.car_records.count_documents({**known, "created_at": {"$gte": week}})
    trend_color = await one(_trending_color_pipeline(known, week))
    dist = await db.routes.aggregate([{"$match": rfilter}, {"$group": {"_id": None, "km": {"$sum": "$distance_km"}}}]).to_list(1)
    longest = await db.routes.find(
        {**rfilter, "visibility": "public"}, {"_id": 0, "name": 1, "distance_km": 1, "user_name": 1}
    ).sort([("distance_km", -1), ("id", 1)]).limit(1).to_list(1)
    drivers = await db.users.count_documents(user_filter(user))

    # Trending vibe tags on routes — this week, falling back to all-time.
    async def _vibes(match):
        return await db.routes.aggregate([
            {"$match": {**match, **rfilter, "tags": {"$exists": True, "$ne": []}}},
            {"$unwind": "$tags"},
            {"$group": {"_id": "$tags", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}}, {"$limit": 5},
        ]).to_list(5)

    vibes = await _vibes({"created_at": {"$gte": week}})
    if not vibes:
        vibes = await _vibes({})

    # Trending vehicle traits — this week, falling back to all-time.
    async def _traits(match):
        return await db.car_records.aggregate([
            {"$match": {**known, **match, "traits": {"$exists": True, "$ne": []}}},
            {"$unwind": "$traits"},
            {"$group": {"_id": "$traits", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}}, {"$limit": 5},
        ]).to_list(5)

    traits_trend = await _traits({"created_at": {"$gte": week}})
    if not traits_trend:
        traits_trend = await _traits({})

    return {
        "trending_brand": {"label": trend["_id"], "count": trend["count"]} if trend else None,
        "top_style": {"label": style["_id"], "count": style["count"]} if style else None,
        "top_model": {"label": f'{model["_id"]["make"]} {model["_id"]["model"]}', "count": model["count"]} if model else None,
        "total_scans": total_scans,
        "total_distance_km": round(dist[0]["km"], 1) if dist and dist[0].get("km") else 0,
        "rarest": {"label": f'{rare["_id"]["make"]} {rare["_id"]["model"]}'} if rare else None,
        "top_color": {"label": top_color["_id"], "count": top_color["count"]} if top_color else None,
        "trending_color": {"label": trend_color["_id"], "count": trend_color["count"]} if trend_color else None,
        "places": places["n"] if places else 0,
        "new_this_week": new_week,
        "longest_route": {
            "label": longest[0].get("name"),
            "distance_km": round(longest[0].get("distance_km") or 0, 1),
            "by": longest[0].get("user_name"),
        } if longest else None,
        "drivers": drivers,
        "trending_vibes": [{"tag": v["_id"], "count": v["count"]} for v in vibes],
        "trending_traits": [{"trait": t["_id"], "count": t["count"]} for t in traits_trend],
    }


@router.get("/community/style-trends")
async def community_style_trends(user: dict = Depends(optional_user)):
    """Which art styles are most popular across the community this week.
    Falls back to all-time when no artwork was rendered in the last 7 days."""
    return await precompute.get("community:style-trends")


async def _compute_style_trends(user):
    known = known_filter(user)
    week = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()

    async def _agg(extra):
        rows = await db.car_records.aggregate([
            {"$match": {**known, "sprite_image": {"$nin": [None, ""]}, **extra}},
            {"$group": {"_id": {"$ifNull": ["$art_style", "pixel_art"]}, "count": {"$sum": 1}}},
        ]).to_list(100)
        return {r["_id"]: r["count"] for r in rows if r["_id"]}

    counts = await _agg({"created_at": {"$gte": week}})
    window = "week"
    if not counts:
        counts = await _agg({})
        window = "all"
    styles = sorted(
        ({"id": sid, "count": c} for sid, c in counts.items()),
        key=lambda x: (-x["count"], x["id"]),
    )
    return {"window": window, "total": sum(counts.values()), "styles": styles}


async def _compute_leaderboard_rows(user):
    """The 5 community leaderboard aggregations as sorted (rows, rounding) pairs.
    Shared by the leaderboards endpoint and per-user standings."""
    known = known_filter(user)
    collectors = await db.car_records.aggregate([
        {"$match": {**known, "user_id": {"$ne": None}}},
        {"$group": {"_id": "$user_id", "value": {"$sum": 1},
                    "name": {"$first": "$user_name"}, "picture": {"$first": "$user_picture"}, "avatar_frame": {"$first": "$user_avatar_frame"}}},
        {"$sort": {"value": -1, "_id": 1}},
    ]).to_list(None)

    explorers = await db.routes.aggregate([
        {"$match": {**route_filter(user), "user_id": {"$ne": None}}},
        {"$group": {"_id": "$user_id", "value": {"$sum": "$distance_km"},
                    "name": {"$first": "$user_name"}, "picture": {"$first": "$user_picture"}, "avatar_frame": {"$first": "$user_avatar_frame"}}},
        {"$sort": {"value": -1, "_id": 1}},
    ]).to_list(None)

    diverse = await db.car_records.aggregate([
        {"$match": {**known, **REAL_ONLY, "user_id": {"$ne": None}, "make": {"$nin": _UNKNOWN}}},
        {"$group": {"_id": "$user_id", "makes": {"$addToSet": "$make"},
                    "name": {"$first": "$user_name"}, "picture": {"$first": "$user_picture"}, "avatar_frame": {"$first": "$user_avatar_frame"}}},
        {"$project": {"value": {"$size": "$makes"}, "name": 1, "picture": 1, "avatar_frame": 1}},
        {"$sort": {"value": -1, "_id": 1}},
    ]).to_list(None)

    async def _user_board(value_expr):  # every member, ranked in the database (ties: member id)
        return await db.users.aggregate([
            {"$match": {**user_filter(user, {"preferences.profileVisibility": {"$ne": "private"}}), "user_id": {"$ne": None}}},
            {"$project": {"_id": "$user_id", "name": 1, "picture": 1, "avatar_frame": 1, "value": value_expr}},
            {"$match": {"value": {"$gt": 0}}},
            {"$sort": {"value": -1, "_id": 1}},
        ]).to_list(None)

    # Phase 27 Explorers (landmarks; the route-distance board "explorers" is labelled Road Warriors): stamps, then countries, then member id (stable). Private members are left out.
    stampers = await db.landmark_checkins.aggregate([
        {"$match": {"user_private": {"$ne": True}, "user_id": {"$ne": None}}},
        {"$group": {"_id": "$user_id", "value": {"$sum": 1}, "countries": {"$addToSet": "$country"},
                    "name": {"$last": "$user_name"}, "picture": {"$last": "$user_picture"}, "avatar_frame": {"$last": "$user_avatar_frame"}}},
        {"$project": {"value": 1, "name": 1, "picture": 1, "avatar_frame": 1, "n_countries": {"$size": "$countries"}}},
        {"$sort": {"value": -1, "n_countries": -1, "_id": 1}},
    ]).to_list(None)
    champs = await _user_board({"$size": {"$ifNull": ["$earned_badges", []]}})
    questers = await _user_board({"$toInt": {"$ifNull": ["$total_quests_completed", 0]}})
    return {
        "collectors": (collectors, False), "explorers": (explorers, True),
        "diverse": (diverse, False),
        "badges": (champs, False), "quests": (questers, False), "landmarks": (stampers, False),
    }


_LB_KEYS = ("collectors", "explorers", "diverse", "badges", "quests", "landmarks")


async def _compute_boards():
    rows = await _compute_leaderboard_rows(None)
    return {k: await precompute.store_board(k, *rows[k]) for k in _LB_KEYS}


@router.get("/community/leaderboards")
async def community_leaderboards(user: dict = Depends(optional_user)):
    tops = await precompute.get("community:boards")
    return {**{k: tops[k] for k in _LB_KEYS}, "me": await precompute.ranks_for(user.get("user_id"), _LB_KEYS)}


@router.get("/community/seasonal-leaderboard")
async def seasonal_leaderboard(user: dict = Depends(optional_user)):
    """A short-lived board scoped to the active holiday window (ephemeral — it
    only ever queries the current window, so it 'resets' automatically). Returns
    {active: null} between holidays."""
    rng = active_window_range()
    if not rng:
        return {"active": None}
    data = await precompute.get("community:seasonal")
    if not data or data.get("id") != rng["id"]:  # a new window started since the last refresh
        data = await precompute.refresh("community:seasonal")
    me = (await precompute.ranks_for(user.get("user_id"), [data["board_key"]]))[data["board_key"]]
    return {"active": {k: data[k] for k in ("id", "label", "metric", "ends_at", "board")} | {"me": me}}


async def _compute_seasonal():
    rng = active_window_range()
    if not rng:
        return None
    metric = SEASONAL_METRIC.get(rng["id"], "hauls")
    start_iso, end_iso = rng["start"].isoformat(), rng["end"].isoformat()
    if metric == "miles":
        rows = await db.routes.aggregate([
            {"$match": {**route_filter(None), "user_id": {"$ne": None},
                        "created_at": {"$gte": start_iso, "$lte": end_iso}}},
            {"$group": {"_id": "$user_id", "value": {"$sum": "$distance_km"},
                        "name": {"$first": "$user_name"}, "picture": {"$first": "$user_picture"}, "avatar_frame": {"$first": "$user_avatar_frame"}}},
            {"$sort": {"value": -1, "_id": 1}},
        ]).to_list(None)
        rounding, suffix = True, "Miles"
    else:
        rows = await db.car_records.aggregate([
            {"$match": {**known_filter(None), "user_id": {"$ne": None},
                        "created_at": {"$gte": start_iso, "$lte": end_iso}}},
            {"$group": {"_id": "$user_id", "value": {"$sum": 1},
                        "name": {"$first": "$user_name"}, "picture": {"$first": "$user_picture"}, "avatar_frame": {"$first": "$user_avatar_frame"}}},
            {"$sort": {"value": -1, "_id": 1}},
        ]).to_list(None)
        rounding, suffix = False, "Hauls"
    board_key = f"seasonal:{rng['id']}"
    return {"id": rng["id"], "label": f"{rng['label']} {suffix}", "metric": metric, "ends_at": end_iso,
            "board_key": board_key, "board": await precompute.store_board(board_key, rows, rounding)}


async def _spotlights_for(target_id, viewer):
    """The target user's own vehicles currently in Rarest Finds / Most Loved,
    computed within `viewer`'s community scope."""
    mine = set(await db.car_records.distinct(
        "id", {"user_id": target_id, "collected": {"$ne": False}}
    ))
    if not mine:
        return {"rarest": [], "loved": []}
    rare = await _rarest_rows(5, viewer)
    rank_of = {r["id"]: idx + 1 for idx, r in enumerate(rare)}
    rarest = [
        {"id": r["id"],
         "label": (f"{r.get('make', '')} {r.get('model', '')}".strip()) or "Vehicle",
         "sprite_image": r.get("sprite_image"), "rarity": r.get("rarity"),
         "rank": rank_of.get(r["id"])}
        for r in rare if r["id"] in mine
    ]
    items = await _top_hearts_items(6, viewer)
    loved = [
        {"id": it["id"], "label": it.get("label") or "Vehicle",
         "sprite_image": it.get("sprite_image"), "hearts": it.get("hearts"), "rank": idx + 1}
        for idx, it in enumerate(items)
        if it["kind"] == "vehicle" and it["id"] in mine
    ]
    return {"rarest": rarest, "loved": loved}


@router.get("/community/standings/{target_id}")
async def user_standings(target_id: str, user: dict = Depends(optional_user)):
    """Spotlights + leaderboard ranks for a given user (own or public profile)."""
    if user.get("is_guest"):
        return {"spotlights": {"rarest": [], "loved": []},
                "ranks": {k: None for k in _LB_KEYS}}
    spotlights = await _spotlights_for(target_id, user)
    await precompute.get("community:boards")  # cold start: builds the boards and lb_ranks once
    ranks = await precompute.ranks_for(target_id, _LB_KEYS)
    return {"spotlights": spotlights, "ranks": ranks}



class ReactRequest(BaseModel):
    target_type: str
    target_id: str
    reaction: str


@router.post("/community/react")
async def react(req: ReactRequest, user: dict = Depends(current_user)):
    if req.target_type not in TARGET_TYPES:
        raise HTTPException(status_code=400, detail="Invalid target type.")
    if req.reaction not in REACTIONS:
        raise HTTPException(status_code=400, detail="Invalid reaction.")
    if user.get("is_guest"):
        raise HTTPException(status_code=403, detail="Sign in to react.")
    # Confirm the target exists and is viewable (Private vehicles are link-visible, and
    # followers see private-profile members' vehicles, so both can be reacted to).
    if req.target_type == "vehicle":
        exists = await db.car_records.find_one({**known_filter(user, listed=False), "id": req.target_id},
                                               {"_id": 1, "user_id": 1})
    elif req.target_type == "event":
        # Events are link-visible (private = hidden from lists); hidden / locked ones aren't.
        ev = await db.events.find_one({"id": req.target_id, "status": {"$ne": "hidden"}, "owner_locked": {"$ne": True}},
                                      {"_id": 1, "creator_id": 1})
        exists = ev and {"_id": ev["_id"], "user_id": ev.get("creator_id")}
    elif req.target_type == "landmark":  # no creator: anyone signed in may heart it
        exists = await db.landmarks.find_one({"id": req.target_id, "hidden": {"$ne": True}}, {"_id": 1})
    else:
        exists = await db.routes.find_one(
            {**route_filter(user, {"visibility": "public"}), "id": req.target_id}, {"_id": 1, "user_id": 1}
        )
    if not exists:
        raise HTTPException(status_code=404, detail="Not found.")
    if exists.get("user_id") == user.get("user_id"):
        raise HTTPException(status_code=403, detail="You can't react to your own posts.")
    result = await toggle(req.target_type, req.target_id, user.get("user_id"), req.reaction)
    if req.target_type == "landmark":  # the check-ins feed sorts by the landmark's hearts (Phase 28)
        from services.landmarks import sync_checkins
        await sync_checkins(req.target_id)
    # Notify the owner only when a reaction is added/changed (not on removal).
    if result.get("my_reaction") and req.target_type != "landmark":
        await notify_reaction(req.target_type, req.target_id, user.get("user_id"))
        if req.target_type == "vehicle" and req.reaction == "heart":
            await _maybe_notify_most_loved(req.target_id)
    return result


async def _maybe_notify_most_loved(vehicle_id):
    """Authority for Most Loved crown transitions. When `vehicle_id` is the
    current #1: re-celebrates a stable #1 weekly, or — if the crown just changed
    hands — nudges the new holder ("reclaimed" if it held the crown before, else
    first-time #1) and the overtaken previous holder. Crown state (loved_top_id +
    crown history) lives in `spotlight_state`. Persona/guest owners get no
    notification but still update the state so a later real reclaim is detected."""
    items = await _top_hearts_items(6, {"is_guest": False})
    top = items[0] if items and items[0]["kind"] == "vehicle" else None
    if not top or top["id"] != vehicle_id:
        return
    week = datetime.now(timezone.utc).strftime("%G-W%V")
    state = await db.spotlight_state.find_one({"_id": "current"}) or {}
    prev_top = state.get("loved_top_id")
    history = set(state.get("loved_crown_history") or [])
    owner_id, label = await _resolve_spotlight_owner(vehicle_id)

    if prev_top == vehicle_id:
        # Still #1 — weekly re-celebration only, no state change.
        if owner_id:
            await notify_most_loved_top(
                owner_id, label, vehicle_id, dedupe_key=f"mostloved1:{vehicle_id}:{week}"
            )
        return

    # Crown just changed hands to this vehicle.
    if owner_id:
        if vehicle_id in history:
            await notify_most_loved_reclaimed(
                owner_id, label, vehicle_id, dedupe_key=f"loved_back:{vehicle_id}:{week}"
            )
        else:
            await notify_most_loved_top(
                owner_id, label, vehicle_id, dedupe_key=f"mostloved1:{vehicle_id}:{week}"
            )
    if prev_top and prev_top != vehicle_id:
        prev_owner, prev_label = await _resolve_spotlight_owner(prev_top)
        if prev_owner:
            await notify_most_loved_overtaken(
                prev_owner, prev_label, prev_top, dedupe_key=f"loved_out:{prev_top}:{week}"
            )
    history.add(vehicle_id)
    await db.spotlight_state.update_one(
        {"_id": "current"},
        {"$set": {"loved_top_id": vehicle_id, "loved_crown_history": list(history)[-100:]}},
        upsert=True,
    )


async def maybe_notify_rarest(vehicle_id):
    """If this vehicle is currently in the community's Rarest Finds, tell its
    owner (once per vehicle). Skips guest-owned vehicles."""
    doc = await db.car_records.find_one(
        {"id": vehicle_id},
        {"_id": 0, "user_id": 1, "make": 1, "model": 1, "guest": 1},
    )
    if not doc or doc.get("guest"):
        return
    owner_id = doc.get("user_id")
    if not owner_id:
        return
    owner = await db.users.find_one({"user_id": owner_id}, {"_id": 0, "is_guest": 1})
    if owner is None or owner.get("is_guest"):
        return
    rare = await _rarest_rows(6, {"is_guest": False})
    if any(r["id"] == vehicle_id for r in rare):
        label = (f"{doc.get('make', '')} {doc.get('model', '')}".strip()) or "ride"
        week = datetime.now(timezone.utc).strftime("%G-W%V")
        await notify_rarest_find(owner_id, label, vehicle_id, dedupe_key=f"rarest1:{vehicle_id}:{week}")


async def _resolve_spotlight_owner(vehicle_id):
    """Resolve a real (non-guest) owner + display label for a vehicle,
    or (None, None) if the vehicle shouldn't receive spotlight nudges."""
    doc = await db.car_records.find_one(
        {"id": vehicle_id},
        {"_id": 0, "user_id": 1, "make": 1, "model": 1, "guest": 1},
    )
    if not doc or doc.get("guest"):
        return None, None
    owner_id = doc.get("user_id")
    if not owner_id:
        return None, None
    owner = await db.users.find_one({"user_id": owner_id}, {"_id": 0, "is_guest": 1})
    if owner is None or owner.get("is_guest"):
        return None, None
    label = (f"{doc.get('make', '')} {doc.get('model', '')}".strip()) or "ride"
    return owner_id, label


def _downsample(points, n=40):
    if not points or len(points) <= n:
        return points or []
    step = (len(points) - 1) / (n - 1)
    return [points[round(i * step)] for i in range(n)]


@router.get("/community/top-hearts")
async def top_hearts(limit: int = 6, events: bool = False, user: dict = Depends(optional_user)):
    return await _top_hearts_items(limit, user, events)


_SCENE_PROJ = {
    "_id": 0, "id": 1, "make": 1, "model": 1, "year": 1, "color": 1,
    "sprite_image": 1, "user_id": 1, "user_name": 1, "user_picture": 1, "user_avatar_frame": 1,
    "vehicle_type": 1, "created_at": 1, "bg_mode": 1, "scanned": 1,
}


@router.get("/community/scene-of-week")
async def scene_of_week(user: dict = Depends(optional_user)):
    """Scenes of the Week: the top 3 AI-scene sprites ranked by reactions in the
    last 7 days (ties broken by newest), falling back to the newest scenes when
    there aren't enough reacted ones. Also nudges the #1 driver once per week."""
    base = {**known_filter(user), "bg_mode": "scene", "sprite_image": {"$ne": None}}
    total = await db.car_records.count_documents(base)
    if total == 0:
        return {"scenes": [], "total": 0}

    scene_ids = await db.car_records.distinct("id", base)
    since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    counts = {}
    if scene_ids:
        rows = await db.reactions.aggregate([
            {"$match": {"target_type": "vehicle", "target_id": {"$in": scene_ids}, "created_at": {"$gte": since}}},
            {"$group": {"_id": "$target_id", "c": {"$sum": 1}}},
        ]).to_list(1000)
        counts = {r["_id"]: r["c"] for r in rows}

    chosen = []
    if counts:
        reacted = await db.car_records.find(
            {**base, "id": {"$in": list(counts.keys())}}, _SCENE_PROJ
        ).to_list(1000)
        reacted.sort(key=lambda d: (counts.get(d["id"], 0), d.get("created_at") or "", d["id"]), reverse=True)
        chosen = reacted[:3]

    seen = {d["id"] for d in chosen}
    if len(chosen) < 3:
        fill = await db.car_records.find(
            {**base, "id": {"$nin": list(seen)}}, _SCENE_PROJ
        ).sort("created_at", -1).limit(3 - len(chosen)).to_list(3)
        chosen.extend(fill)

    await attach("vehicle", chosen, user.get("user_id"))
    await attach_live_frames(chosen)
    if chosen:
        await _maybe_notify_scene_winner(chosen[0])
    return {"scenes": chosen, "total": total}


async def _maybe_notify_scene_winner(doc):
    """Nudge the #1 Scene of the Week driver, deduped once per ISO week. Skips
    guest/persona-owned scenes."""
    owner_id, label = await _resolve_spotlight_owner(doc["id"])
    if not owner_id:
        return
    week = datetime.now(timezone.utc).strftime("%G-W%V")
    await notify_scene_of_week(
        owner_id, label, doc["id"], dedupe_key=f"scene_week:{doc['id']}:{week}"
    )



async def _top_hearts_items(limit: int = 6, user=None, events: bool = False):
    """Most-hearted items. Vehicles + public routes; `events=True` (Discover's Hall of fame only)
    also ranks public events and visible landmarks in (Phase 28), so the spotlight/crown callers keep their
    vehicle-and-route list."""
    limit = max(1, min(limit, 12))

    async def _compute():
        return await _top_hearts_items_uncached(limit, user, events)

    return await cached(f"community:loved:{limit}:{int(events)}", 60, _compute)


_PUBLIC_EVENT = {"status": "active", "owner_locked": {"$ne": True}, "visibility": {"$nin": ["unlisted", "private"]}}


async def _top_hearts_items_uncached(limit: int = 6, user=None, events: bool = False):
    limit = max(1, min(limit, 12))
    kinds = ["vehicle", "route"] + (["event", "landmark"] if events else [])
    # Index-backed on the stored heart_count (Phase 19): top hearts per kind (a few extra for ties), merged by
    # hearts; equal hearts keep the old ranking's order (routes, then events, then vehicles; newest first within).
    sources = {"vehicle": (db.car_records, known_filter(user)),
               "route": (db.routes, route_filter(user, {"visibility": "public"})),
               "event": (db.events, dict(_PUBLIC_EVENT)), "landmark": (db.landmarks, {"hidden": {"$ne": True}})}
    cands = []
    for tt in kinds:
        coll, f = sources[tt]
        order = [("heart_count", -1), ("id", 1)] if tt == "landmark" else [("heart_count", -1), ("created_at", -1), ("id", -1)]
        async for d in coll.find({**f, "heart_count": {"$gt": 0}}, {"_id": 0, "id": 1, "heart_count": 1, "created_at": 1}).sort(
                order).limit(limit + 10):
            cands.append((d["heart_count"], d.get("created_at") or "", d["id"], tt))
    kind_rank = {"route": 0, "event": 1, "vehicle": 2, "landmark": 3}
    cands.sort(key=lambda c: (-c[0], kind_rank[c[3]], [-ord(ch) for ch in c[1]]))
    rows = [{"_id": {"t": tt, "id": tid}, "c": c} for c, _, tid, tt in cands]

    items = []
    for r in rows:
        tt, tid, hearts = r["_id"]["t"], r["_id"]["id"], r["c"]
        if tt == "vehicle":
            doc = await db.car_records.find_one(
                {**known_filter(user), "id": tid},
                {"_id": 0, "id": 1, "make": 1, "model": 1, "sprite_image": 1, "original_image": 1},
            )
            if doc:
                items.append({
                    "kind": "vehicle", "id": tid, "hearts": hearts,
                    "label": doc.get("model") or doc.get("make") or "Vehicle",
                    "make": doc.get("make"), "model": doc.get("model"),
                    "sprite_image": doc.get("sprite_image"),
                    "original_image": None if doc.get("sprite_image") else doc.get("original_image"),
                })
        elif tt == "route":
            doc = await db.routes.find_one(
                {**route_filter(user, {"visibility": "public"}), "id": tid},
                {"_id": 0, "id": 1, "name": 1, "points": 1},
            )
            if doc:
                items.append({
                    "kind": "route", "id": tid, "hearts": hearts,
                    "label": doc.get("name") or "Route",
                    "path": _downsample(doc.get("points") or []),
                })
        elif tt == "event":
            doc = await db.events.find_one(
                {**_PUBLIC_EVENT, "id": tid},
                {"_id": 0, "id": 1, "title": 1, "cover_image": 1, "start_at": 1, "end_at": 1, "event_tz": 1},
            )
            if doc:
                items.append({
                    "kind": "event", "id": tid, "hearts": hearts, "label": doc.get("title") or "Event",
                    "cover_image": doc.get("cover_image"), "start_at": doc.get("start_at"),
                    "end_at": doc.get("end_at"), "event_tz": doc.get("event_tz"),
                })
        elif tt == "landmark":
            doc = await db.landmarks.find_one({"id": tid, "hidden": {"$ne": True}},
                                              {"_id": 0, "id": 1, "name": 1, "category": 1, "photo.thumb": 1})
            if doc:
                items.append({"kind": "landmark", "id": tid, "hearts": hearts, "label": doc.get("name") or "Landmark",
                              "category": doc.get("category"), "thumb": (doc.get("photo") or {}).get("thumb")})
        if len(items) >= limit:
            break
    return items


@router.get("/community/spotlight-flags")
async def spotlight_flags(ids: str = "", user: dict = Depends(optional_user)):
    """For a batch of vehicle ids, report if each is in the current Rarest Finds
    (top-5 by AI rarity score) or Most Loved (top hearts) spotlights, plus the
    rarest rank and loved rank. Also returns a per-vehicle AI rarity tier."""
    id_list = [i for i in (ids or "").split(",") if i][:100]
    if not id_list:
        return {}
    rare_rows = await _rarest_rows(5, user)
    rare_rank = {r["id"]: idx + 1 for idx, r in enumerate(rare_rows)}
    hearts_items = await _top_hearts_items(6, user)
    loved_map = {
        it["id"]: {"rank": idx + 1, "hearts": it.get("hearts")}
        for idx, it in enumerate(hearts_items)
        if it["kind"] == "vehicle"
    }
    # Rarity per vehicle — the AI real-world rating stored at recognition time.
    visible = [known_filter(user)] + ([{"user_id": user["user_id"]}] if user else [])
    docs = await db.car_records.find(
        {"id": {"$in": id_list}, "$or": visible},
        {"_id": 0, "id": 1, "vehicle_type": 1, "is_toy": 1, "is_fictional": 1, "rarity_score": 1, "rarity_reason": 1},
    ).to_list(len(id_list))
    rarity_by_id = {d["id"]: rarity_from_record(d) for d in docs}
    return {
        i: {
            "rarest": i in rare_rank,
            "rarest_rank": rare_rank.get(i),
            "top_liked": i in loved_map,
            "loved_rank": loved_map.get(i, {}).get("rank"),
            "hearts": loved_map.get(i, {}).get("hearts"),
            "rarity": rarity_by_id.get(i),
        }
        for i in id_list
    }


@router.get("/community/rarity-lookup")
async def rarity_lookup(
    make: str = "", model: str = "", vehicle_type: str = "", livery: str = "",
    user: dict = Depends(optional_user),
):
    """Deprecated: per-vehicle rarity is now assessed by AI at recognition time and
    returned with the scan result, so there is nothing to look up by identity."""
    return {"rarity": None}


@router.get("/community/challenge")
async def community_challenge(user: dict = Depends(optional_user)):
    """The current week's shared community challenge, with progress and top
    contributors."""
    from services.challenge import challenge_progress

    return await challenge_progress(user)


@router.get("/community/challenge/look")
async def community_challenge_look():
    """Public: this week's featured look when a style week is active (else null); no DB work."""
    from services.challenge import featured_look

    return {"style": featured_look()}


precompute.register("community:stats", lambda: _compute_community_stats(None))
precompute.register("community:style-trends", lambda: _compute_style_trends(None))
precompute.register("community:boards", _compute_boards)
precompute.register("community:seasonal", _compute_seasonal)
precompute.register("feed:vocab", lambda: vocab(known_filter(None)))
