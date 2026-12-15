import re
import uuid
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, HTTPException, Depends

from core.db import db
from core.deps import current_user, optional_user
from core.feeds import route_filter, distance_km
from core.filters import split_multi
from models.schemas import RouteCreate, RouteNotesUpdate, RouteVisibilityUpdate
from services.frames import attach_live_frames
from services.geo import path_distance_km, fetch_weather
from services.gamification import apply_badges, route_trigger
from services.quests import evaluate_quests
from services.reactions import attach
from services.notifications import notify_trending_route

router = APIRouter()

ALLOWED_TAGS = {
    "scenic", "twisty", "coastal", "city", "highway",
    "offroad", "sunset", "chill", "traffic", "epic",
}
MAX_TAGS = 5


def _clean_tags(tags):
    out = []
    for t in (tags or []):
        t = (t or "").strip().lower()
        if t in ALLOWED_TAGS and t not in out:
            out.append(t)
        if len(out) >= MAX_TAGS:
            break
    return out


def _public(doc: dict) -> dict:
    doc.pop("_id", None)
    return doc


def _hide_private_vehicle(doc: dict, user: dict) -> dict:
    """Strip an attached vehicle the owner has since made Private (owner still sees it)."""
    if doc.get("vehicle_private") and doc.get("user_id") != (user or {}).get("user_id"):
        doc["vehicle"] = None
        doc["vehicle_unavailable"] = True
    return doc


def _downsample(points, n=50):
    """Reduce a point list to at most ~n points for lightweight previews/maps."""
    if not points:
        return []
    if len(points) <= n:
        return points
    step = (len(points) - 1) / (n - 1)
    return [points[round(i * step)] for i in range(n)]


def _with_path(doc: dict) -> dict:
    """Replace the full points array with a downsampled 'path' for list/map use."""
    pts = doc.pop("points", None) or []
    doc["path"] = _downsample(pts)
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

    # Moderate user-authored free text before persisting.
    route_name = req.name.strip()
    route_desc = (req.description or "").strip() or None
    from services.ai import moderate_user_text, moderation_error
    allowed, reason = await moderate_user_text(
        route_name, "That route name isn't allowed. Please edit it and try again."
    )
    if not allowed:
        raise moderation_error("name", reason)
    if route_desc:
        allowed, reason = await moderate_user_text(
            route_desc, "Those route notes aren't allowed. Please edit them and try again."
        )
        if not allowed:
            raise moderation_error("description", reason)

    # Optional vehicle attachment (must be the user's own collected vehicle).
    vehicle = None
    if req.vehicle_id:
        v = await db.car_records.find_one(
            {"id": req.vehicle_id, "user_id": user["user_id"], "collected": {"$ne": False}},
            {"_id": 0, "id": 1, "make": 1, "model": 1, "vehicle_type": 1, "visibility": 1,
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
        "user_avatar_frame": user.get("avatar_frame"),
        "name": route_name,
        "description": route_desc,
        "points": points,
        "distance_km": distance_km,
        "duration_sec": req.duration_sec,
        "source": req.source,
        "vehicle": vehicle,
        "vehicle_private": bool(vehicle) and vehicle.pop("visibility", None) == "private",
        "weather": weather_info,
        "visibility": req.visibility,
        "owner_private": (user.get("preferences") or {}).get("profileVisibility") == "private",
        "driven_at": driven_at,
        "driven_local_hour": req.driven_local_hour,
        "tags": _clean_tags(req.tags),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.routes.insert_one(doc)
    result = _public(doc)
    quest_res = await evaluate_quests(user, "route", doc)
    _, new_badges, level_up = await apply_badges(user, trigger=route_trigger(doc))
    result["new_badges"] = new_badges
    result["completed_quests"] = quest_res["completed"]
    result["quest_streak_milestone"] = quest_res["streak_milestone"]
    result["level_up"] = level_up
    return result


_ROUTE_SORTS = {
    "newest": ("created_at", -1),
    "oldest": ("created_at", 1),
    "longest": ("distance_km", -1),
    "shortest": ("distance_km", 1),
}


def _route_source_cond(query: dict, source: str) -> dict:
    srcs = split_multi(source)
    if srcs:
        query["source"] = srcs[0] if len(srcs) == 1 else {"$in": srcs}
    return query


def _route_tag_cond(query: dict, tag: str) -> dict:
    tags = split_multi(tag)
    if tags:
        query["tags"] = tags[0] if len(tags) == 1 else {"$in": tags}
    return query


def _route_name_q(query: dict, q: str) -> dict:
    q = (q or "").strip()
    if q:
        query["name"] = {"$regex": re.escape(q), "$options": "i"}
    return query


async def _route_suggest(base: dict, q: str):
    q = (q or "").strip()
    if not q:
        return []
    base = dict(base)
    base["name"] = {"$regex": re.escape(q), "$options": "i"}
    docs = await db.routes.find(base, {"_id": 0, "name": 1}).limit(50).to_list(50)
    out = []
    for d in docs:
        n = d.get("name")
        if n and n not in out:
            out.append(n)
        if len(out) >= 8:
            break
    return out


@router.get("/routes")
async def my_routes(
    limit: int = 30,
    skip: int = 0,
    sort: str = "newest",
    source: str = "all",
    tag: str = "all",
    q: str = "",
    user: dict = Depends(current_user),
):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    query = _route_name_q(_route_source_cond({"user_id": user["user_id"]}, source), q)
    _route_tag_cond(query, tag)
    if sort == "hearted":
        from services.reactions import most_loved_page
        docs = await most_loved_page(db.routes, query, "route", skip, limit, {"_id": 0})
    else:
        field, direction = _ROUTE_SORTS.get(sort, _ROUTE_SORTS["newest"])
        docs = await db.routes.find(
            query, {"_id": 0}
        ).sort(field, direction).skip(skip).limit(limit).to_list(limit)
    from services.comments import attach_counts
    await attach_counts("route", docs)
    return [_with_path(d) for d in docs]


@router.get("/routes/suggest")
async def routes_suggest(q: str = "", user: dict = Depends(current_user)):
    return await _route_suggest({"user_id": user["user_id"]}, q)


@router.get("/routes/feed")
async def routes_feed(
    limit: int = 30,
    skip: int = 0,
    sort: str = "newest",
    source: str = "all",
    tag: str = "all",
    q: str = "",
    following: bool = False,
    lat: float = None,
    lng: float = None,
    user: dict = Depends(optional_user),
):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    query = _route_name_q(_route_source_cond(route_filter(user, {"visibility": "public"}), source), q)
    _route_tag_cond(query, tag)
    if following:
        ids = await db.follows.distinct("following_id", {"follower_id": user.get("user_id")})
        if not ids:
            return []
        query["user_id"] = {"$in": ids}
    if sort == "nearest" and lat is not None and lng is not None:
        rows = await db.routes.find(query, {"_id": 0}).limit(2000).to_list(2000)

        def _rdist(d):
            pts = d.get("points") or []
            if not pts:
                return float("inf")
            return distance_km(lat, lng, pts[0].get("lat"), pts[0].get("lng"))

        rows.sort(key=_rdist)
        docs = [_with_path(_hide_private_vehicle(d, user)) for d in rows[skip:skip + limit]]
    elif sort == "hearted":
        from services.reactions import most_loved_page
        docs = await most_loved_page(db.routes, query, "route", skip, limit, {"_id": 0})
        docs = [_with_path(_hide_private_vehicle(d, user)) for d in docs]
    else:
        field, direction = _ROUTE_SORTS.get(sort, _ROUTE_SORTS["newest"])
        docs = await db.routes.find(
            query, {"_id": 0}
        ).sort(field, direction).skip(skip).limit(limit).to_list(limit)
        docs = [_with_path(_hide_private_vehicle(d, user)) for d in docs]
    await attach("route", docs, user.get("user_id"))
    await attach_live_frames(docs)
    # Same leaderboard rank (1-3) the route info page shows, so cards can show "#N trending".
    rows, _by_id, this_week = await _trending_ranked(user)
    rank = {row["_id"]: i + 1 for i, row in enumerate(rows)}
    for d in docs:
        d["trending_rank"] = rank.get(d["id"])
        d["trending_this_week"] = this_week if d["id"] in rank else False
    return docs


@router.get("/routes/feed/suggest")
async def routes_feed_suggest(q: str = "", user: dict = Depends(optional_user)):
    return await _route_suggest(route_filter(user, {"visibility": "public"}), q)


@router.get("/routes/count")
async def routes_count(user: dict = Depends(current_user)):
    n = await db.routes.count_documents({"user_id": user["user_id"]})
    return {"count": n}


@router.get("/routes/feed/count")
async def routes_feed_count(user: dict = Depends(current_user)):
    n = await db.routes.count_documents(route_filter(user, {"visibility": "public"}))
    return {"count": n}


@router.get("/routes/for-vehicle/{vehicle_id}")
async def routes_for_vehicle(vehicle_id: str, user: dict = Depends(optional_user)):
    v = await db.car_records.find_one({"id": vehicle_id}, {"_id": 0, "user_id": 1})
    if not v:
        return []
    # The owner sees all their drives in this vehicle; everyone else only its public routes.
    query = {"user_id": v["user_id"], "vehicle.id": vehicle_id}
    if v["user_id"] != user.get("user_id"):
        query = route_filter(user, {**query, "visibility": "public"})
    docs = await db.routes.find(query).sort("driven_at", -1).to_list(200)
    return [_with_path(_public(d)) for d in docs]



async def _trending_ranked(user: dict):
    """Viewer-aware top-3 most-reacted PUBLIC routes (this week, else all-time).
    Returns (rows, by_id, this_week). No side effects — safe to call anywhere."""
    query = route_filter(user, {"visibility": "public"})
    docs = await db.routes.find(query, {"_id": 0}).limit(1000).to_list(1000)
    docs = [d for d in docs if d.get("points")]
    if not docs:
        return [], {}, False
    by_id = {d["id"]: d for d in docs}
    ids = list(by_id.keys())

    async def _top(match_extra):
        return await db.reactions.aggregate([
            {"$match": {"target_type": "route", "target_id": {"$in": ids}, **match_extra}},
            {"$group": {"_id": "$target_id", "c": {"$sum": 1}}},
            {"$sort": {"c": -1}},
            {"$limit": 3},
        ]).to_list(3)

    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    rows = await _top({"updated_at": {"$gte": week_ago}})
    this_week = len(rows) > 0
    if not rows:
        rows = await _top({})
    return rows, by_id, this_week


@router.get("/routes/trending")
async def trending_route(user: dict = Depends(optional_user)):
    """The community's top 3 most-reacted PUBLIC routes this week (viewer-aware).
    Falls back to the all-time most-reacted routes. Notifies each owner once/week
    that their route reached the trending leaderboard."""
    rows, by_id, this_week = await _trending_ranked(user)
    if not rows:
        return {"routes": [], "route": None}

    week = datetime.now(timezone.utc).strftime("%G-W%V")
    out = []
    for row in rows:
        d = by_id[row["_id"]]
        pts = d["points"]
        # Notify the owner (once per week) that they made the trending board,
        # unless the owner is a guest.
        owner_id = d.get("user_id")
        if owner_id:
            owner = await db.users.find_one({"user_id": owner_id}, {"_id": 0, "is_guest": 1})
            if owner is not None and not owner.get("is_guest"):
                await notify_trending_route(
                    owner_id, d.get("name") or "route", d["id"],
                    dedupe_key=f"trending:{d['id']}:{week}",
                )
        out.append({
            "id": d["id"],
            "name": d.get("name"),
            "distance_km": d.get("distance_km"),
            "duration_sec": d.get("duration_sec"),
            "user_id": d.get("user_id"),
            "user_name": d.get("user_name"),
            "user_picture": d.get("user_picture"),
            "user_avatar_frame": d.get("user_avatar_frame"),
            "lat": pts[0]["lat"],
            "lng": pts[0]["lng"],
            "path": _downsample(pts),
            "reactions": row["c"],
            "this_week": this_week,
        })
    await attach_live_frames(out)

    return {"routes": out, "route": out[0]}


@router.get("/map/routes")
async def map_routes(focus: str = "", user: dict = Depends(optional_user)):
    """Public routes for the map: a start-point pin + a downsampled path preview.
    Guests browse the same live public routes as everyone else (read-only)."""
    query = route_filter(user, {"visibility": "public"})
    docs = await db.routes.find(
        query, {"_id": 0}
    ).sort("created_at", -1).limit(500).to_list(500)
    # The owner opening their own private route on the map ("Map" button) gets it included.
    if focus and user.get("user_id") and not any(d["id"] == focus for d in docs):
        own = await db.routes.find_one({"id": focus, "user_id": user["user_id"]}, {"_id": 0})
        if own:
            docs.append(own)
    out = []
    for d in docs:
        pts = d.get("points") or []
        if not pts:
            continue
        out.append({
            "id": d["id"],
            "name": d.get("name"),
            "distance_km": d.get("distance_km"),
            "duration_sec": d.get("duration_sec"),
            "driven_at": d.get("driven_at"),
            "created_at": d.get("created_at"),
            "user_id": d.get("user_id"),
            "user_name": d.get("user_name"),
            "user_picture": d.get("user_picture"),
            "user_avatar_frame": d.get("user_avatar_frame"),
            "weather": d.get("weather"),
            "lat": pts[0]["lat"],
            "lng": pts[0]["lng"],
            "path": _downsample(pts),
        })
    await attach_live_frames(out)
    return out


@router.get("/routes/{route_id}")
async def get_route(route_id: str, user: dict = Depends(optional_user)):
    doc = await db.routes.find_one({"id": route_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Route not found")
    if doc.get("owner_locked"):
        from services.users import user_is_admin
        if doc.get("user_id") != user.get("user_id") and not user_is_admin(user):
            raise HTTPException(status_code=404, detail="Route not found")
    # Private routes are unlisted: hidden from feeds and maps, but open to anyone with the link.
    _hide_private_vehicle(doc, user)
    # A deleted linked vehicle keeps its make/model snapshot but is shown as not available.
    v = doc.get("vehicle")
    if v and v.get("id") and not await db.car_records.find_one({"id": v["id"], "user_id": doc.get("user_id")}, {"_id": 1}):
        doc["vehicle_unavailable"] = True
    await attach("route", [doc], user.get("user_id"))
    # Surface the route's current trending-leaderboard rank (1-3) if it's on it.
    doc["trending_rank"] = None
    doc["trending_this_week"] = False
    if doc.get("visibility") == "public":
        rows, _by_id, this_week = await _trending_ranked(user)
        for i, row in enumerate(rows):
            if row["_id"] == route_id:
                doc["trending_rank"] = i + 1
                doc["trending_this_week"] = this_week
                break
    await attach_live_frames([doc])
    return doc


@router.delete("/routes/{route_id}")
async def delete_route(route_id: str, user: dict = Depends(current_user)):
    from services.users import user_is_admin
    # Owners delete their own; admins may delete any route.
    q = {"id": route_id} if user_is_admin(user) else {"id": route_id, "user_id": user["user_id"]}
    res = await db.routes.delete_one(q)
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Route not found")
    # Clear any open flags on the now-deleted route so admin report counts stay accurate.
    await db.content_reports.delete_many({"target_type": "route", "target_id": route_id})
    from services.comments import purge_comments
    await purge_comments("route", [route_id])
    await apply_badges(user)
    return {"deleted": True}


@router.put("/routes/{route_id}/visibility")
async def update_route_visibility(
    route_id: str, req: RouteVisibilityUpdate, user: dict = Depends(current_user)
):
    res = await db.routes.update_one(
        {"id": route_id, "user_id": user["user_id"]},
        {"$set": {"visibility": req.visibility}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Route not found")
    return {"id": route_id, "visibility": req.visibility}


@router.put("/routes/{route_id}/notes")
async def update_route_notes(route_id: str, req: RouteNotesUpdate, user: dict = Depends(current_user)):
    notes = (req.notes or "").strip() or None
    if notes:
        from services.ai import moderate_user_text, moderation_error
        allowed, reason = await moderate_user_text(
            notes, "Those route notes aren't allowed. Please edit them and try again."
        )
        if not allowed:
            raise moderation_error("description", reason)
    update = {"description": notes}
    if req.tags is not None:
        update["tags"] = _clean_tags(req.tags)
    res = await db.routes.update_one(
        {"id": route_id, "user_id": user["user_id"]}, {"$set": update}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Route not found")
    return {"id": route_id, "notes": notes, "tags": update.get("tags")}
