"""Real-world vehicle events: any signed-in user can create an event (Cars &
Coffee, shows, meets, track days, cruises...), others discover them on the map /
a list, mark themselves Interested, and report bad ones. Admins moderate.

Backend + data model only — the UI is designed separately. Public read
endpoints use optional auth so demo/guests can browse but not create."""
import asyncio
import math
import uuid
from datetime import datetime, timezone, timedelta

from dateutil.relativedelta import relativedelta
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response as FastAPIResponse

import auth as auth_mod
from core.db import db
from core.deps import current_user
from services.users import user_is_admin
from services.notifications import notify_event_interest
from services.gamification import apply_badges, event_trigger
from services.ai import fuzz_coord
from models.schemas import EventCreate, EventUpdate, EventCheckin, EventRecap

router = APIRouter()

_STEP = {"daily": timedelta(days=1), "weekly": timedelta(days=7), "biweekly": timedelta(days=14)}
CHECKIN_LEAD = timedelta(hours=1)   # check-in opens 1h before start
GEO_RADIUS_KM = 1.0                 # within this range → verified check-in

_TF = None


def _event_tz(lat, lng):
    """Best-effort IANA timezone for an event's coordinates (offline lookup).
    Returns None if it can't be resolved, so the client falls back to the
    viewer's local time."""
    global _TF
    try:
        if _TF is None:
            from timezonefinder import TimezoneFinder
            _TF = TimezoneFinder()
        return _TF.timezone_at(lat=float(lat), lng=float(lng))
    except Exception:
        return None


async def _store_cover(user_id, value, existing=None):
    """Validate + push a base64 data-URL cover image to object storage. Any other
    value may only keep the event's current cover (no arbitrary URLs)."""
    if not value:
        return None
    if isinstance(value, str) and value.startswith("data:"):
        from services.images import validate_image
        validate_image(value, "cover image")
        from services.ai import moderate_image_or_raise
        await moderate_image_or_raise(value, "cover image")
        from services.storage import store_value
        return await store_value(f"events/{user_id}", value)
    if value == existing:
        return value
    raise HTTPException(status_code=400, detail="Invalid cover image.")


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


def _dt(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None
    return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)


def _zone(tz):
    try:
        return ZoneInfo(tz) if tz else None
    except Exception:
        return None


def _nth(start, freq, n, tz=None):
    """The n-th occurrence counted from the original start (no month-end drift)."""
    if freq == "monthly":
        step = relativedelta(months=n)
    else:
        step = _STEP.get(freq, timedelta(days=7)) * n
    z = _zone(tz)
    if not z:
        return start + step
    local = start.astimezone(z).replace(tzinfo=None) + step
    return local.replace(tzinfo=z).astimezone(timezone.utc)


def _advance(dt, freq, tz=None):
    """Next occurrence, stepped on the event's local wall-clock time so repeats keep
    the same local start across daylight-saving changes."""
    step = relativedelta(months=1) if freq == "monthly" else _STEP.get(freq, timedelta(days=7))
    z = _zone(tz)
    if not z:
        return dt + step
    local = dt.astimezone(z).replace(tzinfo=None) + step
    return local.replace(tzinfo=z).astimezone(timezone.utc)


LIVE_WINDOW = timedelta(hours=2)  # how long an event with no end time stays live


def _occurrence(doc, now=None):
    """Return (start_iso, end_iso, is_past) for the NEXT occurrence.

    Non-recurring events use their stored start/end. Recurring events roll
    forward to the next occurrence whose end is >= now; when the series has
    passed its recurrence_until, the event is considered fully past."""
    now = now or datetime.now(timezone.utc)
    start = _dt(doc.get("start_at"))
    end = _dt(doc.get("end_at"))
    freq = doc.get("recurrence") or "none"
    if not start:
        return doc.get("start_at"), doc.get("end_at"), True
    if freq == "none":
        eff_end = end or (start + LIVE_WINDOW)
        return start.isoformat(), (end.isoformat() if end else None), eff_end < now
    until = _dt(doc.get("recurrence_until"))
    duration = (end - start) if end else None
    occ = start
    guard = 0
    while guard < 3000:
        occ_end = occ + (duration or LIVE_WINDOW)
        if occ_end >= now:
            break
        guard += 1
        occ = _nth(start, freq, guard, doc.get("event_tz"))
    if until and occ > until:
        # No future occurrence remains — series has ended.
        last, n = start, 0
        while n < 3000:
            n += 1
            nxt = _nth(start, freq, n, doc.get("event_tz"))
            if nxt > until:
                break
            last = nxt
        last_end = (last + duration) if duration else last
        return last.isoformat(), (last_end.isoformat() if duration else None), True
    occ_end = (occ + duration) if duration else None
    return occ.isoformat(), (occ_end.isoformat() if occ_end else None), False


_FOREVER = "9999-12-31T00:00:00+00:00"
_NEVER = ""


def series_end(doc) -> str:
    """Stored `series_end` (Phase 21, REQ-250): the event is past exactly when now > series_end, matching
    `_occurrence`, so list queries can drop past/upcoming events with an index instead of in Python."""
    start, end = _dt(doc.get("start_at")), _dt(doc.get("end_at"))
    if not start:
        return _NEVER
    freq = doc.get("recurrence") or "none"
    if freq == "none":
        return _iso_utc(end or (start + LIVE_WINDOW))
    until = _dt(doc.get("recurrence_until"))
    if not until:
        return _FOREVER
    if start > until:
        return _NEVER
    last, n = start, 0
    while n < 3000:
        n += 1
        nxt = _nth(start, freq, n, doc.get("event_tz"))
        if nxt > until:
            break
        last = nxt
    return _iso_utc(last + ((end - start) if end else LIVE_WINDOW))


def event_geo(doc):
    """GeoJSON point for the events `geo` 2dsphere index (map viewport, Phase 21), or None."""
    loc = doc.get("location") or {}
    lat, lng = loc.get("lat"), loc.get("lng")
    if isinstance(lat, (int, float)) and isinstance(lng, (int, float)) and -90 <= lat <= 90 and -180 <= lng <= 180:
        return {"type": "Point", "coordinates": [float(lng), float(lat)]}
    return None


def derived(doc) -> dict:
    """Stored derived fields: $set for series_end + geo (geo unset when the event has no point)."""
    return {"series_end": series_end(doc), "geo": event_geo(doc)}


def _iso_utc(d) -> str:
    return d.astimezone(timezone.utc).isoformat()


_LIST_PROJ = {"_id": 0, "id": 1, "start_at": 1, "end_at": 1, "recurrence": 1, "recurrence_until": 1,
              "event_tz": 1, "location.lat": 1, "location.lng": 1, "heart_count": 1}


async def _public(doc: dict, viewer_id):
    d = {k: v for k, v in doc.items() if k not in ("_id", "series_end", "geo")}
    d["interested_count"] = await db.event_interest.count_documents({"event_id": doc["id"]})
    d["is_interested"] = bool(viewer_id) and (
        await db.event_interest.find_one(
            {"event_id": doc["id"], "user_id": viewer_id}, {"_id": 1}
        )
        is not None
    )
    d["is_mine"] = bool(viewer_id) and doc.get("creator_id") == viewer_id
    d["photo_count"] = await db.event_photos.count_documents({"event_id": doc["id"]})
    d["comment_count"] = await db.comments.count_documents({"target_type": "event", "target_id": doc["id"], "status": {"$ne": "removed"}})
    d["recurrence"] = doc.get("recurrence") or "none"
    d["recurrence_until"] = doc.get("recurrence_until")
    next_start, next_end, is_past = _occurrence(doc)
    d["next_start_at"] = next_start
    d["next_end_at"] = next_end
    d["is_recurring"] = d["recurrence"] != "none"
    d["is_past"] = is_past
    recap = doc.get("recap")
    if is_past and recap:
        # Host recap replaces the automatic one; deleted photos simply drop out.
        ids = recap.get("photo_ids") or []
        found = {p["id"]: p for p in await db.event_photos.find({"id": {"$in": ids}, "event_id": doc["id"]}, {"_id": 0, "id": 1, "image": 1}).to_list(4)}
        photos = [found[i] for i in ids if i in found]
        d["host_recap"] = {"note": recap.get("note", ""), "photos": photos, "photo_ids": [p["id"] for p in photos],
                           "updated_at": recap.get("updated_at")}
        d["recap_photos"] = photos
    elif is_past and d["photo_count"]:
        from routes.event_photos import recap_photos
        d["recap_photos"] = await recap_photos(doc["id"])

    now = datetime.now(timezone.utc)
    start = _dt(next_start)
    end = _dt(next_end) or (start + timedelta(hours=2) if start else None)
    d["is_happening"] = bool(start and end and start <= now <= end)
    d["can_checkin"] = bool(start and end and (start - CHECKIN_LEAD) <= now <= end)
    occ_date = start.date().isoformat() if start else None
    d["occurrence_date"] = occ_date

    ci_q = {"event_id": doc["id"], "occurrence_date": occ_date}
    d["checkin_count"] = await db.event_checkins.count_documents(ci_q)
    d["is_checked_in"] = bool(viewer_id) and (
        await db.event_checkins.find_one({**ci_q, "user_id": viewer_id}, {"_id": 1}) is not None
    )
    d["checkins"] = await db.event_checkins.find(
        ci_q, {"_id": 0, "user_name": 1, "user_picture": 1, "user_avatar_frame": 1, "verified": 1}
    ).sort("checked_in_at", -1).limit(8).to_list(8)
    return d


def _validate_times(start_at, end_at):
    start = _parse_dt(start_at)
    end = _parse_dt(end_at) if end_at else None
    if end and end < start:
        raise HTTPException(status_code=400, detail="Event end must be after its start.")
    return start.isoformat(), (end.isoformat() if end else None)


def _apply_precision(loc: dict) -> dict:
    """When a host chooses 'obscured', fuzz the coords (~500m) and drop the exact
    street address so only an approximate area is published. 'exact' is stored
    verbatim. Mirrors the scan location-precision behaviour."""
    prec = (loc.get("precision") or "exact").lower()
    if prec == "obscured":
        flat, flng = fuzz_coord(loc["lat"], loc["lng"])
        return {"name": loc.get("name"), "lat": flat, "lng": flng,
                "address": None, "precision": "obscured"}
    return {"name": loc.get("name"), "lat": loc["lat"], "lng": loc["lng"],
            "address": loc.get("address"), "precision": "exact"}


async def _public_location(loc: dict) -> dict:
    """Approx events publish an area name, never the venue or street the host searched."""
    out = _apply_precision(loc)
    if out["precision"] == "obscured":
        from routes.geo import area_label
        out["name"] = await area_label(out["lat"], out["lng"])
        out["area_named"] = out["name"] != "Approximate area"
    return out


def _require_address(loc: dict):
    """Guests need a real address to find an Exact-location meet, not just a dropped pin
    (Approx events deliberately publish only the area)."""
    if loc.get("precision") != "obscured" and not (loc.get("address") or "").strip():
        raise HTTPException(status_code=422, detail={"field": "location", "message":
                            "Couldn't find an address for this spot. Move the pin or search for the place."})


async def _moderate_location(loc: dict) -> None:
    """Safety-moderate a user-entered event location name + address (shown publicly)."""
    bits = " / ".join(
        str(loc[k]).strip() for k in ("name", "address") if (loc.get(k) or "").strip()
    )
    if not bits:
        return
    from services.ai import moderate_user_text, moderation_error
    allowed, reason = await moderate_user_text(
        bits, "That location isn't allowed. Please choose a different place."
    )
    if not allowed:
        raise moderation_error("location", reason)


@router.post("/events")
async def create_event(req: EventCreate, user: dict = Depends(current_user)):
    start_iso, end_iso = _validate_times(req.start_at, req.end_at)
    now = datetime.now(timezone.utc).isoformat()
    ev_title = req.title.strip()
    ev_desc = (req.description or "").strip() or None
    from services.ai import moderate_user_text, moderation_error
    allowed, reason = await moderate_user_text(
        ev_title, "That event title isn't allowed. Please edit it and try again."
    )
    if not allowed:
        raise moderation_error("title", reason)
    if ev_desc:
        allowed, reason = await moderate_user_text(
            ev_desc, "Those event details aren't allowed. Please edit them and try again."
        )
        if not allowed:
            raise moderation_error("description", reason)
    until_iso = None
    if req.recurrence and req.recurrence != "none" and req.recurrence_until:
        d = _dt(req.recurrence_until)
        until_iso = d.isoformat() if d else None
    _require_address(req.location.model_dump())
    await _moderate_location(req.location.model_dump())
    doc = {
        "id": f"evt_{uuid.uuid4().hex[:12]}",
        "creator_id": user["user_id"],
        "creator_name": user.get("name") or "A driver",
        "creator_picture": user.get("picture"),
        "creator_avatar_frame": user.get("avatar_frame"),
        "title": ev_title,
        "description": ev_desc,
        "type": req.type,
        "location": await _public_location(req.location.model_dump()),
        "event_tz": _event_tz(req.location.lat, req.location.lng),
        "start_at": start_iso,
        "end_at": end_iso,
        "url": (req.url or "").strip() or None,
        "cover_image": await _store_cover(user["user_id"], req.cover_image),
        "recurrence": req.recurrence or "none",
        "recurrence_until": until_iso,
        "status": "active",
        "visibility": req.visibility,
        "created_at": now,
        "updated_at": now,
    }
    doc.setdefault("heart_count", 0)
    doc.update({k: v for k, v in derived(doc).items() if v is not None})
    await db.events.insert_one(doc)
    _, new_badges, _lvl = await apply_badges(user, trigger=event_trigger(doc))
    result = await _public(doc, user["user_id"])
    result["new_badges"] = new_badges
    return result


@router.get("/events/top")
async def top_events(user: dict = Depends(optional_user)):
    """Discover "Top upcoming events": up to 5 public events starting in the next 30 days, most hearts first."""
    viewer_id = user["user_id"] if user else None
    rows = await _ranked("upcoming", "", None, None, None, "hearted", viewer_id)
    horizon = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    soon = [d for d in rows if (d.get("_ns") or d.get("start_at") or "") <= horizon]
    return {"events": await _page(soon[:5], viewer_id)}


@router.get("/events")
async def list_events(
    scope: str = Query("upcoming", pattern="^(upcoming|past|all|mine)$"),
    type: str = Query(""),
    lat: float | None = None,
    lng: float | None = None,
    radius_km: float | None = None,
    limit: int = Query(60, le=200),
    sort: str = Query("", pattern="^(|hearted)$"),
    user: dict = Depends(optional_user),
):
    viewer_id = user["user_id"] if user else None
    rows = await _ranked(scope, type, lat, lng, radius_km, sort, viewer_id)
    return {"events": await _page(rows[:limit], viewer_id)}


async def _ranked(scope, type, lat, lng, radius_km, sort, viewer_id):
    """Light rows in list order (index-backed scope filter on series_end, then the exact occurrence check)."""
    q: dict = {"status": "active", "owner_locked": {"$ne": True}, "visibility": {"$nin": ["unlisted", "private"]}}
    if scope == "mine":
        if not viewer_id:
            return []
        q = {"creator_id": viewer_id, "status": {"$ne": "hidden"}}
    if type:
        q["type"] = {"$in": [t for t in type.split(",") if t]}

    # Index-backed scope filter on the stored series_end; only light rows are ranked, full docs for the page.
    now = datetime.now(timezone.utc)
    if scope in ("upcoming", "past"):  # records written without series_end (seeds) still reach the exact check
        op = "$gte" if scope == "upcoming" else "$lt"
        q["$or"] = [{"series_end": {op: now.isoformat()}}, {"series_end": None}]
    docs = await db.events.find(q, _LIST_PROJ).to_list(None)

    enriched = []
    for d in docs:
        ns, ne, is_past = _occurrence(d, now)
        d["_ns"] = ns
        d["_past"] = is_past
        if scope == "upcoming" and is_past:
            continue
        if scope == "past" and not is_past:
            continue
        enriched.append(d)

    if lat is not None and lng is not None:
        for d in enriched:
            loc = d.get("location") or {}
            d["_dist"] = _haversine_km(lat, lng, loc.get("lat", 0), loc.get("lng", 0))
        if radius_km:
            enriched = [d for d in enriched if d.get("_dist", 1e9) <= radius_km]
        enriched.sort(key=lambda d: d.get("_dist", 1e9))
    else:
        enriched.sort(key=lambda d: d.get("_ns") or "", reverse=(scope == "past"))
    if sort == "hearted":  # most hearts first, then sooner
        from services.reactions import summarize
        h = await summarize("event", [d["id"] for d in enriched], viewer_id)
        enriched.sort(key=lambda d: (-(h[d["id"]]["counts"].get("heart") or 0), d.get("_ns") or ""))

    return enriched


async def _page(rows, viewer_id):
    """Full public docs for one page of light rows (built concurrently), with hearts."""
    page_ids = [d["id"] for d in rows]
    full = {d["id"]: d for d in await db.events.find({"id": {"$in": page_ids}}).to_list(len(page_ids))}
    gate = asyncio.Semaphore(8)  # a few at a time: overlaps round trips without draining the Mongo pool

    async def one(d):
        async with gate:
            return await _public(d, viewer_id)
    out = await asyncio.gather(*[one(full[i]) for i in page_ids if i in full])
    from services.reactions import summarize
    hearts = await summarize("event", [e["id"] for e in out], viewer_id)
    for e in out:
        e["reactions"], e["my_reaction"] = hearts[e["id"]]["counts"], hearts[e["id"]]["my_reaction"]
    return list(out)


@router.get("/events/map")
async def events_map(user: dict = Depends(optional_user)):
    """Lightweight upcoming-event pins for the map (recurrence-aware)."""
    now = datetime.now(timezone.utc)
    docs = await db.events.find(
        {"status": "active", "owner_locked": {"$ne": True}, "visibility": {"$nin": ["unlisted", "private"]}},
        {"_id": 0, "id": 1, "title": 1, "type": 1, "location": 1,
         "start_at": 1, "end_at": 1, "recurrence": 1, "recurrence_until": 1, "event_tz": 1,
         "cover_image": 1, "creator_id": 1, "creator_name": 1, "creator_picture": 1, "creator_avatar_frame": 1},
    ).limit(500).to_list(500)
    pins = []
    for d in docs:
        loc = d.get("location") or {}
        if loc.get("lat") is None or loc.get("lng") is None:
            continue
        ns, ne, is_past = _occurrence(d, now)
        if is_past:
            continue
        st = _dt(ns)
        live = bool(st and st <= now <= (_dt(ne) or st + LIVE_WINDOW))
        pins.append({
            "end_at": ne, "is_happening": live,
            "id": d["id"], "title": d.get("title"), "type": d.get("type"),
            "lat": loc["lat"], "lng": loc["lng"], "start_at": ns,
            "recurrence": d.get("recurrence") or "none",
            "precision": loc.get("precision") or "exact",
            "event_tz": d.get("event_tz"), "place": loc.get("name"),
            "cover_image": d.get("cover_image"), "creator_id": d.get("creator_id"),
            "creator_name": d.get("creator_name"), "creator_picture": d.get("creator_picture"),
            "creator_avatar_frame": d.get("creator_avatar_frame"),
        })
    return pins


@router.get("/events/{event_id}")
async def get_event(event_id: str, user: dict = Depends(optional_user)):
    doc = await db.events.find_one({"id": event_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    viewer_id = user["user_id"] if user else None
    if (doc.get("status") == "hidden" or doc.get("owner_locked")) and not (
        user and (user_is_admin(user) or doc.get("creator_id") == viewer_id)
    ):
        raise HTTPException(status_code=404, detail="Event not found.")
    d = await _public(doc, viewer_id)
    from services.reactions import summarize
    s = (await summarize("event", [d["id"]], viewer_id))[d["id"]]
    d["reactions"], d["my_reaction"] = s["counts"], s["my_reaction"]
    return d


@router.put("/events/{event_id}")
async def update_event(event_id: str, req: EventUpdate, user: dict = Depends(current_user)):
    doc = await db.events.find_one({"id": event_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    if doc.get("creator_id") != user["user_id"] and not user_is_admin(user):
        raise HTTPException(status_code=403, detail="You can only edit your own events.")

    updates = {}
    old_cover = None
    data = req.model_dump(exclude_unset=True)
    if "location" in data and data["location"] is not None:
        _require_address(req.location.model_dump())
        await _moderate_location(req.location.model_dump())
        new_loc = req.location.model_dump()
        old_loc = doc.get("location") or {}
        if (new_loc.get("precision") == "obscured" and old_loc.get("precision") == "obscured"
                and new_loc.get("lat") == old_loc.get("lat") and new_loc.get("lng") == old_loc.get("lng")):
            # Unmoved Approx pin: its coords are already fuzzed, so don't offset them again.
            from routes.geo import area_label
            name = await area_label(new_loc["lat"], new_loc["lng"])
            updates["location"] = {**new_loc, "address": None, "name": name, "area_named": name != "Approximate area"}
        else:
            updates["location"] = await _public_location(new_loc)
        updates["event_tz"] = _event_tz(req.location.lat, req.location.lng)
    for f in ("title", "description", "type", "url", "cover_image", "visibility"):
        if f in data:
            v = data[f]
            if f == "cover_image":
                v = await _store_cover(user["user_id"], v, doc.get("cover_image"))
                if doc.get("cover_image") and v != doc["cover_image"]:
                    old_cover = doc["cover_image"]  # deleted from storage once the update is saved
            v = v.strip() if isinstance(v, str) else v
            if f in ("title", "description") and isinstance(v, str) and v:
                from services.ai import moderate_user_text, moderation_error
                msg = ("That event title isn't allowed. Please edit it and try again."
                       if f == "title" else
                       "Those event details aren't allowed. Please edit them and try again.")
                allowed, reason = await moderate_user_text(v, msg)
                if not allowed:
                    raise moderation_error(f, reason)
            updates[f] = v
    if "start_at" in data or "end_at" in data:
        start_iso, end_iso = _validate_times(
            data.get("start_at", doc["start_at"]), data.get("end_at", doc.get("end_at"))
        )
        updates["start_at"] = start_iso
        updates["end_at"] = end_iso
    if "recurrence" in data and data["recurrence"] is not None:
        updates["recurrence"] = data["recurrence"]
    if "recurrence_until" in data:
        d = _dt(data["recurrence_until"]) if data["recurrence_until"] else None
        updates["recurrence_until"] = d.isoformat() if d else None
    # A non-recurring event must not keep a stale until date.
    if updates.get("recurrence") == "none":
        updates["recurrence_until"] = None
    if updates:
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.events.update_one({"id": event_id}, {"$set": updates})
        cur = await db.events.find_one({"id": event_id}, _LIST_PROJ)
        der = derived(cur)
        await db.events.update_one({"id": event_id}, {"$set": {k: v for k, v in der.items() if v is not None},
                                                      **({"$unset": {"geo": ""}} if der["geo"] is None else {})})
        if old_cover:
            from services.storage import delete_values
            await delete_values([old_cover])
    fresh = await db.events.find_one({"id": event_id})
    return await _public(fresh, user["user_id"])


def _ics_dt(iso):
    d = _dt(iso)
    return d.strftime("%Y%m%dT%H%M%SZ") if d else ""


def _ics_escape(s):
    # Normalise CRLF / lone CR to LF first so no carriage return can reach the ICS output.
    return (str(s or "").replace("\r\n", "\n").replace("\r", "\n")
            .replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


@router.get("/events/{event_id}/ics")
async def event_ics(event_id: str, user: dict = Depends(optional_user)):
    doc = await db.events.find_one({"id": event_id})
    if not doc or doc.get("status") == "hidden" or doc.get("owner_locked"):
        raise HTTPException(status_code=404, detail="Event not found.")
    start = _dt(doc.get("start_at"))
    end = _dt(doc.get("end_at")) or (start + timedelta(hours=2) if start else None)
    loc = doc.get("location") or {}
    loc_str = loc.get("address") or loc.get("name") or ""
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Art Garage//Events//EN",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT",
        f"UID:{doc['id']}@pixelgarage",
        f"DTSTAMP:{_ics_dt(datetime.now(timezone.utc).isoformat())}",
    ]
    freq = doc.get("recurrence") or "none"
    z = _zone(doc.get("event_tz")) if freq != "none" else None
    if z and start:
        # Repeating events use local time + zone so calendars keep them steady across DST.
        lines.append(f"DTSTART;TZID={doc['event_tz']}:{start.astimezone(z).strftime('%Y%m%dT%H%M%S')}")
        if end:
            lines.append(f"DTEND;TZID={doc['event_tz']}:{end.astimezone(z).strftime('%Y%m%dT%H%M%S')}")
    else:
        lines.append(f"DTSTART:{_ics_dt(doc.get('start_at'))}")
        if end:
            lines.append(f"DTEND:{_ics_dt(end.isoformat())}")
    if freq != "none":
        rmap = {"daily": "DAILY", "weekly": "WEEKLY", "biweekly": "WEEKLY", "monthly": "MONTHLY"}
        rule = f"FREQ={rmap[freq]}"
        if freq == "biweekly":
            rule += ";INTERVAL=2"
        until = _dt(doc.get("recurrence_until"))
        if until:
            rule += f";UNTIL={until.strftime('%Y%m%dT%H%M%SZ')}"
        lines.append(f"RRULE:{rule}")
    lines += [
        f"SUMMARY:{_ics_escape(doc.get('title'))}",
        f"DESCRIPTION:{_ics_escape(doc.get('description'))}",
        f"LOCATION:{_ics_escape(loc_str)}",
    ]
    if doc.get("url"):
        lines.append(f"URL:{_ics_escape(doc['url'])}")
    lines += ["END:VEVENT", "END:VCALENDAR"]
    body = "\r\n".join(lines) + "\r\n"
    fname = (doc.get("title") or "event").lower()
    fname = "".join(c if c.isalnum() else "_" for c in fname)[:40] or "event"
    return FastAPIResponse(
        content=body,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="{fname}.ics"'},
    )


@router.delete("/events/{event_id}")
async def delete_event(event_id: str, user: dict = Depends(current_user)):
    doc = await db.events.find_one({"id": event_id}, {"_id": 0, "creator_id": 1, "cover_image": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    if doc.get("creator_id") != user["user_id"] and not user_is_admin(user):
        raise HTTPException(status_code=403, detail="You can only delete your own events.")
    await db.events.delete_one({"id": event_id})
    if doc.get("cover_image"):
        from services.storage import delete_values
        await delete_values([doc["cover_image"]])
    from routes.event_photos import purge_event_photos
    await purge_event_photos(event_id)
    await db.event_interest.delete_many({"event_id": event_id})
    await db.reactions.delete_many({"target_type": "event", "target_id": event_id})
    await db.event_checkins.delete_many({"event_id": event_id})
    # Clear any open flags on the now-deleted event so admin report counts stay accurate.
    await db.content_reports.delete_many({"target_type": "event", "target_id": event_id})
    from services.account_erasure import purge_event_reminders
    await purge_event_reminders([event_id])
    from services.comments import purge_comments
    await purge_comments("event", [event_id])
    return {"deleted": True}


@router.post("/events/{event_id}/checkin")
async def checkin_event(event_id: str, req: EventCheckin, user: dict = Depends(current_user)):
    doc = await db.events.find_one({"id": event_id})
    if not doc or doc.get("status") == "hidden":
        raise HTTPException(status_code=404, detail="Event not found.")
    now = datetime.now(timezone.utc)
    ns, ne, _ = _occurrence(doc, now)
    start = _dt(ns)
    end = _dt(ne) or (start + timedelta(hours=2) if start else None)
    if not start or not end:
        raise HTTPException(status_code=400, detail="This event has no scheduled time to check in to.")
    if now < start - CHECKIN_LEAD:
        raise HTTPException(status_code=400, detail="Check-in opens 1 hour before the event starts.")
    if now > end:
        raise HTTPException(status_code=400, detail="This event has already ended.")

    loc = doc.get("location") or {}
    verified = False
    if req.lat is not None and req.lng is not None and loc.get("lat") is not None and loc.get("lng") is not None:
        verified = _haversine_km(req.lat, req.lng, loc["lat"], loc["lng"]) <= GEO_RADIUS_KM

    occ_date = start.date().isoformat()
    uid = user["user_id"]
    existing = await db.event_checkins.find_one(
        {"event_id": event_id, "user_id": uid, "occurrence_date": occ_date}, {"_id": 1}
    )
    new_badges = []
    if not existing:
        await db.event_checkins.insert_one({
            "id": f"eci_{uuid.uuid4().hex[:12]}",
            "event_id": event_id,
            "user_id": uid,
            "user_name": user.get("name") or "A driver",
            "user_picture": user.get("picture"),
            "user_avatar_frame": user.get("avatar_frame"),
            "occurrence_date": occ_date,
            "checked_in_at": now.isoformat(),
            "lat": req.lat,
            "lng": req.lng,
            "verified": verified,
        })
        _, new_badges, _lvl = await apply_badges(user, trigger=event_trigger(doc))
    count = await db.event_checkins.count_documents(
        {"event_id": event_id, "occurrence_date": occ_date}
    )
    return {"is_checked_in": True, "checkin_count": count, "verified": verified, "new_badges": new_badges}


@router.delete("/events/{event_id}/checkin")
async def uncheckin_event(event_id: str, user: dict = Depends(current_user)):
    doc = await db.events.find_one({"id": event_id}, {"_id": 0, "start_at": 1, "end_at": 1, "recurrence": 1, "recurrence_until": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    ns, _, _ = _occurrence(doc)
    start = _dt(ns)
    occ_date = start.date().isoformat() if start else None
    uid = user["user_id"]
    await db.event_checkins.delete_one(
        {"event_id": event_id, "user_id": uid, "occurrence_date": occ_date}
    )
    count = await db.event_checkins.count_documents(
        {"event_id": event_id, "occurrence_date": occ_date}
    )
    return {"is_checked_in": False, "checkin_count": count}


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


async def _own_past_event(event_id: str, user: dict) -> dict:
    doc = await db.events.find_one({"id": event_id, "status": {"$ne": "hidden"}}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    if doc.get("creator_id") != user["user_id"]:
        raise HTTPException(status_code=403, detail="Only the host can add a recap.")
    if not _occurrence(doc, datetime.now(timezone.utc))[2]:
        raise HTTPException(status_code=400, detail="You can add a recap once the event has ended.")
    return doc


@router.put("/events/{event_id}/recap")
async def save_recap(event_id: str, req: EventRecap, user: dict = Depends(current_user)):
    """Host recap on an ended event: a short note + up to 4 of its attendee photos (REQ-136..138)."""
    doc = await _own_past_event(event_id, user)
    note = (req.note or "").strip()
    ids = list(dict.fromkeys(req.photo_ids or []))
    if len(ids) > 4:
        raise HTTPException(status_code=400, detail="Pick up to 4 photos.")
    if ids and await db.event_photos.count_documents({"id": {"$in": ids}, "event_id": event_id}) != len(ids):
        raise HTTPException(status_code=400, detail="Pick photos from this event.")
    if not note and not ids:
        raise HTTPException(status_code=400, detail="Add a note or pick at least one photo.")
    if note:
        from services.ai import moderate_user_text, moderation_error
        allowed, reason = await moderate_user_text(note, "That recap note isn't allowed. Please reword it.")
        if not allowed:
            raise moderation_error("note", reason)
    now = datetime.now(timezone.utc).isoformat()
    await db.events.update_one({"id": event_id}, {"$set": {"recap": {"note": note, "photo_ids": ids, "updated_at": now}}})
    if not doc.get("recap_notified"):  # first publish only (edits / re-publish stay quiet)
        await db.events.update_one({"id": event_id}, {"$set": {"recap_notified": now}})
        from services.notifications import notify_event_recap
        await notify_event_recap(doc)
    return await _public(await db.events.find_one({"id": event_id}, {"_id": 0}), user["user_id"])


@router.delete("/events/{event_id}/recap")
async def delete_recap(event_id: str, user: dict = Depends(current_user)):
    await _own_past_event(event_id, user)
    await db.events.update_one({"id": event_id}, {"$unset": {"recap": ""}})
    return await _public(await db.events.find_one({"id": event_id}, {"_id": 0}), user["user_id"])
