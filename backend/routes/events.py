"""Real-world vehicle events: any signed-in user can create an event (Cars &
Coffee, shows, meets, track days, cruises...), others discover them on the map /
a list, mark themselves Interested, and report bad ones. Admins moderate.

Backend + data model only — the UI is designed separately. Public read
endpoints use optional auth so demo/guests can browse but not create."""
import math
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request

import auth as auth_mod
from core.db import db
from core.deps import current_user, require_admin
from services.users import user_is_admin
from services.notifications import notify_event_interest
from models.schemas import EventCreate, EventUpdate, EventReport, EventStatusUpdate

router = APIRouter()


async def optional_user(request: Request):
    try:
        return await auth_mod.get_current_user(request, db)
    except HTTPException:
        return None


def _parse_dt(s: str) -> datetime:
    try:
        dt = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid date/time format.")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _haversine_km(lat1, lng1, lat2, lng2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def _public(doc: dict, viewer_id):
    d = {k: v for k, v in doc.items() if k != "_id"}
    d["interested_count"] = await db.event_interest.count_documents({"event_id": doc["id"]})
    d["is_interested"] = bool(viewer_id) and (
        await db.event_interest.find_one(
            {"event_id": doc["id"], "user_id": viewer_id}, {"_id": 1}
        )
        is not None
    )
    d["is_mine"] = bool(viewer_id) and doc.get("creator_id") == viewer_id
    eff_end = doc.get("end_at") or doc.get("start_at")
    d["is_past"] = bool(eff_end) and eff_end < datetime.now(timezone.utc).isoformat()
    return d


def _validate_times(start_at, end_at):
    start = _parse_dt(start_at)
    end = _parse_dt(end_at) if end_at else None
    if end and end < start:
        raise HTTPException(status_code=400, detail="Event end must be after its start.")
    return start.isoformat(), (end.isoformat() if end else None)


@router.post("/events")
async def create_event(req: EventCreate, user: dict = Depends(current_user)):
    start_iso, end_iso = _validate_times(req.start_at, req.end_at)
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "id": f"evt_{uuid.uuid4().hex[:12]}",
        "creator_id": user["user_id"],
        "creator_name": user.get("name") or "A driver",
        "creator_picture": user.get("picture"),
        "title": req.title.strip(),
        "description": (req.description or "").strip() or None,
        "type": req.type,
        "location": req.location.model_dump(),
        "start_at": start_iso,
        "end_at": end_iso,
        "url": (req.url or "").strip() or None,
        "cover_image": req.cover_image,
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }
    await db.events.insert_one(doc)
    return await _public(doc, user["user_id"])


@router.get("/events")
async def list_events(
    scope: str = Query("upcoming", pattern="^(upcoming|past|all|mine)$"),
    type: str = Query(""),
    lat: float | None = None,
    lng: float | None = None,
    radius_km: float | None = None,
    limit: int = Query(60, le=200),
    user: dict = Depends(optional_user),
):
    viewer_id = user["user_id"] if user else None
    now = datetime.now(timezone.utc).isoformat()
    q: dict = {"status": "active"}
    if scope == "mine":
        if not viewer_id:
            return {"events": []}
        q = {"creator_id": viewer_id, "status": {"$ne": "hidden"}}
    elif scope == "upcoming":
        q["$or"] = [{"end_at": {"$gte": now}}, {"end_at": None, "start_at": {"$gte": now}}]
    elif scope == "past":
        q["$and"] = [
            {"$or": [{"end_at": {"$lt": now}}, {"end_at": None, "start_at": {"$lt": now}}]}
        ]
    if type:
        q["type"] = {"$in": [t for t in type.split(",") if t]}

    docs = await db.events.find(q).sort("start_at", 1 if scope != "past" else -1).limit(500).to_list(500)

    if lat is not None and lng is not None:
        for d in docs:
            loc = d.get("location") or {}
            d["_dist"] = _haversine_km(lat, lng, loc.get("lat", 0), loc.get("lng", 0))
        if radius_km:
            docs = [d for d in docs if d.get("_dist", 1e9) <= radius_km]
        docs.sort(key=lambda d: d.get("_dist", 1e9))

    docs = docs[:limit]
    out = []
    for d in docs:
        d.pop("_dist", None)
        item = await _public(d, viewer_id)
        out.append(item)
    return {"events": out}


@router.get("/events/map")
async def events_map(user: dict = Depends(optional_user)):
    """Lightweight upcoming-event pins for the map."""
    now = datetime.now(timezone.utc).isoformat()
    q = {
        "status": "active",
        "$or": [{"end_at": {"$gte": now}}, {"end_at": None, "start_at": {"$gte": now}}],
    }
    docs = await db.events.find(
        q, {"_id": 0, "id": 1, "title": 1, "type": 1, "location": 1, "start_at": 1}
    ).limit(500).to_list(500)
    pins = []
    for d in docs:
        loc = d.get("location") or {}
        if loc.get("lat") is None or loc.get("lng") is None:
            continue
        pins.append({
            "id": d["id"], "title": d.get("title"), "type": d.get("type"),
            "lat": loc["lat"], "lng": loc["lng"], "start_at": d.get("start_at"),
        })
    return pins


@router.get("/events/{event_id}")
async def get_event(event_id: str, user: dict = Depends(optional_user)):
    doc = await db.events.find_one({"id": event_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    viewer_id = user["user_id"] if user else None
    if doc.get("status") == "hidden" and not (
        user and (user_is_admin(user) or doc.get("creator_id") == viewer_id)
    ):
        raise HTTPException(status_code=404, detail="Event not found.")
    return await _public(doc, viewer_id)


@router.put("/events/{event_id}")
async def update_event(event_id: str, req: EventUpdate, user: dict = Depends(current_user)):
    doc = await db.events.find_one({"id": event_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    if doc.get("creator_id") != user["user_id"] and not user_is_admin(user):
        raise HTTPException(status_code=403, detail="You can only edit your own events.")

    updates = {}
    data = req.model_dump(exclude_unset=True)
    if "location" in data and data["location"] is not None:
        updates["location"] = req.location.model_dump()
    for f in ("title", "description", "type", "url", "cover_image"):
        if f in data:
            v = data[f]
            updates[f] = v.strip() if isinstance(v, str) else v
    if "start_at" in data or "end_at" in data:
        start_iso, end_iso = _validate_times(
            data.get("start_at", doc["start_at"]), data.get("end_at", doc.get("end_at"))
        )
        updates["start_at"] = start_iso
        updates["end_at"] = end_iso
    if updates:
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.events.update_one({"id": event_id}, {"$set": updates})
    fresh = await db.events.find_one({"id": event_id})
    return await _public(fresh, user["user_id"])


@router.delete("/events/{event_id}")
async def delete_event(event_id: str, user: dict = Depends(current_user)):
    doc = await db.events.find_one({"id": event_id}, {"_id": 0, "creator_id": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    if doc.get("creator_id") != user["user_id"] and not user_is_admin(user):
        raise HTTPException(status_code=403, detail="You can only delete your own events.")
    await db.events.delete_one({"id": event_id})
    await db.event_interest.delete_many({"event_id": event_id})
    return {"deleted": True}


@router.post("/events/{event_id}/interested")
async def toggle_interested(event_id: str, user: dict = Depends(current_user)):
    doc = await db.events.find_one({"id": event_id}, {"_id": 0, "id": 1, "status": 1})
    if not doc or doc.get("status") == "hidden":
        raise HTTPException(status_code=404, detail="Event not found.")
    uid = user["user_id"]
    existing = await db.event_interest.find_one({"event_id": event_id, "user_id": uid}, {"_id": 1})
    if existing:
        await db.event_interest.delete_one({"_id": existing["_id"]})
        interested = False
    else:
        await db.event_interest.insert_one({
            "event_id": event_id, "user_id": uid,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        interested = True
        await notify_event_interest(event_id, uid)
    count = await db.event_interest.count_documents({"event_id": event_id})
    return {"is_interested": interested, "interested_count": count}


@router.post("/events/{event_id}/report")
async def report_event(event_id: str, req: EventReport, user: dict = Depends(current_user)):
    doc = await db.events.find_one({"id": event_id}, {"_id": 0, "id": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    await db.event_reports.insert_one({
        "id": f"evr_{uuid.uuid4().hex[:12]}",
        "event_id": event_id,
        "reporter_id": user["user_id"],
        "reason": (req.reason or "").strip() or None,
        "read": False,
        "archived": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"reported": True}


# ---- Admin moderation ----

@router.get("/admin/events")
async def admin_list_events(
    status: str = Query(""), limit: int = Query(100, le=300), _: dict = Depends(require_admin)
):
    q = {"status": status} if status else {}
    docs = await db.events.find(q, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    for d in docs:
        d["interested_count"] = await db.event_interest.count_documents({"event_id": d["id"]})
        d["report_count"] = await db.event_reports.count_documents(
            {"event_id": d["id"], "archived": {"$ne": True}}
        )
    return {"events": docs}


@router.post("/admin/events/status")
async def admin_set_status(req: EventStatusUpdate, _: dict = Depends(require_admin)):
    r = await db.events.update_one({"id": req.id}, {"$set": {"status": req.status}})
    if not r.matched_count:
        raise HTTPException(status_code=404, detail="Event not found.")
    return {"updated": True, "status": req.status}


@router.get("/admin/event-reports")
async def admin_list_reports(archived: bool = False, _: dict = Depends(require_admin)):
    q = {"archived": archived}
    docs = await db.event_reports.find(q, {"_id": 0}).sort("created_at", -1).limit(200).to_list(200)
    for d in docs:
        ev = await db.events.find_one(
            {"id": d["event_id"]}, {"_id": 0, "title": 1, "status": 1, "creator_name": 1}
        )
        d["event"] = ev
    return {"reports": docs}
