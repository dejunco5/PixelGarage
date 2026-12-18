"""Viewport map (Phase 21, REQ-241–243): pins for the visible bbox via the 2dsphere indexes (vehicles `geo`,
route `start`, events `geo`), grid-clustered on the server below MAX_CLUSTER_ZOOM, so there is no newest-N cap."""
import json
import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from core.db import db
from core.deps import optional_user
from core.feeds import known_filter, route_filter
from services.frames import attach_live_frames

from services.landmarks import LANDMARK_VISIBLE

router = APIRouter()

CELL_PX = 64            # one cluster per ~64px screen cell
MAX_CLUSTER_ZOOM = 17   # at this zoom and above every pin is shown individually
_LAT = 85.0

_SCAN_PIN = {"_id": 0, "id": 1, "lat": 1, "lng": 1, "make": 1, "model": 1, "user_id": 1, "user_name": 1,
             "user_picture": 1, "user_avatar_frame": 1, "spotted_at": 1, "created_at": 1,
             "location_precision": 1, "vehicle_type": 1}
_ROUTE_PIN = {"_id": 0, "id": 1, "name": 1, "distance_km": 1, "duration_sec": 1, "driven_at": 1, "created_at": 1,
              "user_id": 1, "user_name": 1, "user_picture": 1, "user_avatar_frame": 1, "weather": 1,
              "lat": {"$arrayElemAt": ["$start.coordinates", 1]}, "lng": {"$arrayElemAt": ["$start.coordinates", 0]}}
_EVENT_PIN = {"_id": 0, "id": 1, "title": 1, "type": 1, "location": 1, "start_at": 1, "end_at": 1, "recurrence": 1,
              "recurrence_until": 1, "event_tz": 1, "cover_image": 1, "creator_id": 1, "creator_name": 1,
              "creator_picture": 1, "creator_avatar_frame": 1,
              "lat": {"$arrayElemAt": ["$geo.coordinates", 1]}, "lng": {"$arrayElemAt": ["$geo.coordinates", 0]}}
# Phase 25: landmarks (no creator; the popup shows image, name and category).
_LANDMARK_PIN = {"_id": 0, "id": 1, "name": 1, "category": 1, "lat": 1, "lng": 1, "created_at": 1, "thumb": "$photo.thumb"}
LAYERS = ("scans", "routes", "events", "landmarks")


def _ranges(w: float, e: float):
    if e - w >= 360:
        return [(-180.0, 180.0)]
    span = e - w
    w = ((w + 180) % 360) - 180
    e = w + span
    if e <= 180:
        return [(w, e)]
    return [(w, 180.0), (-180.0, e - 360)]


def _polygons(ranges, s: float, n: float):
    """MultiPolygon covering the bbox: <=90° wide chunks with vertices every 5° so edges follow the parallels."""
    pad = max(0.01, (n - s) * 0.05)
    s, n = max(-_LAT - 4, s - pad), min(_LAT + 4, n + pad)
    polys = []
    for a, b in ranges:
        a, b = max(-180.0, a - pad), min(180.0, b + pad)
        x = a
        while x < b:
            x2 = min(b, x + 90)
            steps = max(1, math.ceil((x2 - x) / 5))
            south = [[x + (x2 - x) * i / steps, s] for i in range(steps + 1)]
            north = [[x2 - (x2 - x) * i / steps, n] for i in range(steps + 1)]
            polys.append([south + north + [south[0]]])
            x = x2
    return {"type": "MultiPolygon", "coordinates": polys}


def _box_match(ranges, s, n):
    lng = [{"lng": {"$gte": a, "$lte": b}} for a, b in ranges]
    return {"lat": {"$gte": s, "$lte": n}, **({"$or": lng} if len(lng) > 1 else lng[0])}


def _cell_expr(zoom: int):
    scale = (2 ** zoom) * 256 / CELL_PX
    lat = {"$min": [_LAT, {"$max": [-_LAT, "$lat"]}]}
    rad = {"$degreesToRadians": lat}
    merc = {"$ln": {"$add": [{"$tan": rad}, {"$divide": [1, {"$cos": rad}]}]}}
    return {"x": {"$floor": {"$multiply": [{"$divide": [{"$add": ["$lng", 180]}, 360]}, scale]}},
            "y": {"$floor": {"$multiply": [{"$divide": [{"$subtract": [1, {"$divide": [merc, math.pi]}]}, 2]}, scale]}}}


def _cell_xy(lat: float, lng: float, zoom: int):
    """Python twin of _cell_expr: the 64px web-mercator cell of a point at `zoom`."""
    scale = (2 ** zoom) * 256 / CELL_PX
    r = math.radians(min(_LAT, max(-_LAT, lat)))
    merc = math.log(math.tan(r) + 1 / math.cos(r))
    return math.floor((lng + 180) / 360 * scale), math.floor((1 - merc / math.pi) / 2 * scale)


def _cell_frac(lat: float, lng: float, zoom: int):
    """Unfloored cell coordinates (same maths as _cell_xy)."""
    scale = (2 ** zoom) * 256 / CELL_PX
    r = math.radians(min(_LAT, max(-_LAT, lat)))
    return (lng + 180) / 360 * scale, (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * scale


_EDGE = 1e-6  # a corner this close to a cell edge may be floored the other way by MongoDB's own maths


def _splits(bounds, z: int) -> bool:
    """True when the bbox corners fall in different cells at `z` with neither sitting on a cell edge."""
    s, w, n, e = bounds
    a, b = _cell_frac(s, w, z), _cell_frac(n, e, z)
    if any(abs(v - round(v)) < _EDGE for v in (*a, *b)):
        return False
    return (math.floor(a[0]), math.floor(a[1])) != (math.floor(b[0]), math.floor(b[1]))


def expand_zoom(bounds, zoom: int) -> int:
    """The first zoom above `zoom` where a cluster's members fall in more than one cell (they split), capped at
    MAX_CLUSTER_ZOOM where every pin shows on its own (same-spot pins fan out there). Corners on a cell edge don't
    count as a split: the server's grouping could floor them together, and the tap would stop one level short."""
    for z in range(zoom + 1, MAX_CLUSTER_ZOOM):
        if _splits(bounds, z):
            return z
    return MAX_CLUSTER_ZOOM


def _stat(c):
    """One layer's share of a cell, in a form that adds up across layers and zoom levels."""
    return {"n": c["count"], "slat": c["slat"], "slng": c["slng"], "s": c["s"], "w": c["w"], "N": c["n"], "e": c["e"],
            "one": c["one"] if c["count"] == 1 else None}


async def _layer_cells(coll, key: str, base: dict, pin_proj: dict, geom, box, zoom: int, exclude: list):
    """{(x, y): stat} for one layer in the viewport, live."""
    where = {"$geoWithin": {"$geometry": geom}} if geom else {"$exists": True}
    stages = [{"$match": {**base, key: where, **({"id": {"$nin": exclude}} if exclude else {})}},
              {"$project": pin_proj}, {"$match": box}, {"$sort": {"created_at": -1, "id": -1}},
              {"$group": {"_id": _cell_expr(zoom), "count": {"$sum": 1}, "one": {"$first": "$$ROOT"},
                          "slat": {"$sum": "$lat"}, "slng": {"$sum": "$lng"},
                          "s": {"$min": "$lat"}, "n": {"$max": "$lat"}, "w": {"$min": "$lng"}, "e": {"$max": "$lng"}}}]
    return {(int(c["_id"]["x"]), int(c["_id"]["y"])): _stat(c) async for c in coll.aggregate(stages, allowDiskUse=True)}


async def _layer_pins(coll, key, base, pin_proj, geom, box, exclude):
    return await coll.aggregate([
        {"$match": {**base, key: {"$geoWithin": {"$geometry": geom}}, **({"id": {"$nin": exclude}} if exclude else {})}},
        {"$project": pin_proj}, {"$match": box}, {"$sort": {"created_at": -1, "id": -1}}]).to_list(None)


def _combine(cells_by_layer: dict, zoom: int):
    """One clustering pass over every visible kind: each cell holding 2+ items (any mix of kinds) is one cluster;
    a cell holding exactly one item is that item's pin. No item is ever both."""
    pins = {k: [] for k in cells_by_layer}
    clusters = []
    keys = set().union(*[set(v) for v in cells_by_layer.values()]) if cells_by_layer else set()
    for xy in sorted(keys):
        parts = {k: v[xy] for k, v in cells_by_layer.items() if xy in v and v[xy]["n"]}
        n = sum(p["n"] for p in parts.values())
        if n == 1:
            kind, p = next(iter(parts.items()))
            if p["one"]:
                pins[kind].append(p["one"])
            continue
        if not n:
            continue
        bounds = [min(p["s"] for p in parts.values()), min(p["w"] for p in parts.values()),
                  max(p["N"] for p in parts.values()), max(p["e"] for p in parts.values())]
        clusters.append({"lat": sum(p["slat"] for p in parts.values()) / n, "lng": sum(p["slng"] for p in parts.values()) / n,
                         "count": n, "kinds": {k: p["n"] for k, p in parts.items()}, "bounds": bounds,
                         "expand_zoom": expand_zoom(bounds, zoom)})
    return pins, clusters


def _scan_base(user, mine):
    q = {**known_filter(user), "lat": {"$ne": None}, "lng": {"$ne": None}}
    if mine:
        q["user_id"] = user.get("user_id")
    return q


def _route_base(user, mine):
    q = route_filter(user, {"visibility": "public"})
    if mine:
        q["user_id"] = user.get("user_id")
    return q


def _event_base(user=None, mine=False):
    now = datetime.now(timezone.utc).isoformat()
    q = {"status": "active", "owner_locked": {"$ne": True}, "visibility": {"$nin": ["unlisted", "private"]},
         "$or": [{"series_end": {"$gte": now}}, {"series_end": None}]}
    if mine:
        q["creator_id"] = user.get("user_id")
    return q


def _landmark_base(user=None, mine=False):
    """Under Mine, only landmarks the member suggested that were approved (nobody owns the curated set)."""
    q = dict(LANDMARK_VISIBLE)
    if mine:
        q.update(source="member", creator_id=user.get("user_id"))
    return q


def _event_pins(docs):
    from routes.events import _occurrence, _dt, LIVE_WINDOW
    now = datetime.now(timezone.utc)
    out = []
    for d in docs:
        ns, ne, is_past = _occurrence(d, now)
        if is_past:
            continue
        loc = d.get("location") or {}
        st = _dt(ns)
        out.append({
            "end_at": ne, "is_happening": bool(st and st <= now <= (_dt(ne) or st + LIVE_WINDOW)),
            "id": d["id"], "title": d.get("title"), "type": d.get("type"),
            "lat": d["lat"], "lng": d["lng"], "start_at": ns, "recurrence": d.get("recurrence") or "none",
            "precision": loc.get("precision") or "exact", "event_tz": d.get("event_tz"), "place": loc.get("name"),
            "cover_image": d.get("cover_image"), "creator_id": d.get("creator_id"), "creator_name": d.get("creator_name"),
            "creator_picture": d.get("creator_picture"), "creator_avatar_frame": d.get("creator_avatar_frame"),
        })
    return out


async def _focus_route(rid, user):
    """The focused route as a pin even when clustered, or the owner's own private route ("Map" button)."""
    owner = user.get("user_id")
    q = {"id": rid, "$or": [route_filter(user, {"visibility": "public"})] + ([{"user_id": owner}] if owner else [])}
    rows = await db.routes.aggregate([{"$match": q}, {"$match": {"start": {"$exists": True}}}, {"$project": _ROUTE_PIN}]).to_list(1)
    return rows


@router.get("/map/view")
async def map_view(
    w: float = Query(..., ge=-540, le=540), s: float = Query(..., ge=-90, le=90),
    e: float = Query(..., ge=-540, le=540), n: float = Query(..., ge=-90, le=90),
    zoom: int = Query(..., ge=0, le=22), layers: str = "scans,routes,events,landmarks", mine: bool = False,
    focus_id: str = "", focus_rid: str = "", focus_eid: str = "", focus_lid: str = "",
    user: dict = Depends(optional_user),
):
    """Pins and clusters for the viewport: {"pins": {kind: [...]}, "clusters": [...]}. Clusters mix kinds."""
    if e < w or n < s:
        raise HTTPException(status_code=400, detail="Invalid map bounds.")
    mine = mine and bool(user.get("user_id")) and not user.get("is_guest")
    want = [k for k in LAYERS if k in set(layers.split(","))]
    ranges = _ranges(w, e)
    geom, box = _polygons(ranges, s, n), _box_match(ranges, s, n)
    exclude = {"scans": [focus_id] if focus_id else [], "routes": [focus_rid] if focus_rid else [],
               "events": [focus_eid] if focus_eid else [], "landmarks": [focus_lid] if focus_lid else []}
    src = {"scans": (db.car_records, "geo", _scan_base(user, mine), _SCAN_PIN),
           "routes": (db.routes, "start", _route_base(user, mine), _ROUTE_PIN),
           "events": (db.events, "geo", _event_base(user, mine), _EVENT_PIN),
           "landmarks": (db.landmarks, "geo", _landmark_base(user, mine), _LANDMARK_PIN)}
    if zoom >= MAX_CLUSTER_ZOOM:
        pins = {k: await _layer_pins(*src[k][:4], geom, box, exclude[k]) for k in want}
        clusters = []
    else:
        stored = zoom <= PYRAMID_ZOOM and not mine
        cells = {}
        if stored:  # community vehicles + routes from the pyramid (focused pins stay inside their cluster here)
            cells.update(await _cells([k for k in want if k in _PYRAMID], zoom, ranges, s, n))
        for k in want:
            if not (stored and k in _PYRAMID):
                cells[k] = await _layer_cells(*src[k][:4], geom, box, zoom, exclude[k])
        pins, clusters = _combine(cells, zoom)
        if stored:
            exclude = {k: [] for k in exclude}  # already counted in a cluster or shown as a pin
    if exclude["scans"]:
        pins.setdefault("scans", []).extend(await db.car_records.find({**src["scans"][2], "id": focus_id}, _SCAN_PIN).to_list(1))
    if exclude["routes"]:
        pins.setdefault("routes", []).extend(await _focus_route(focus_rid, user))
    if exclude["events"] and "events" in want:
        pins["events"].extend(await db.events.aggregate([{"$match": {**src["events"][2], "id": focus_eid, "geo": {"$exists": True}}},
                                                          {"$project": _EVENT_PIN}]).to_list(1))
    if exclude["landmarks"] and "landmarks" in want:
        pins["landmarks"].extend(await db.landmarks.find({**src["landmarks"][2], "id": focus_lid}, _LANDMARK_PIN).to_list(1))
    for p in pins.get("scans", []):
        p.setdefault("vehicle_type", "Car")
    await attach_live_frames(pins.get("scans", []) + pins.get("routes", []))
    if "events" in pins:
        pins["events"] = _event_pins(pins["events"])
    return {"zoom": zoom, "clustered": zoom < MAX_CLUSTER_ZOOM, "pins": pins, "clusters": clusters}


@router.get("/map/home")
async def map_home(user: dict = Depends(optional_user)):
    """Where the map opens (the newest located capture) and whether each layer has any pins at all."""
    newest = await db.car_records.find({**_scan_base(user, False), "geo": {"$exists": True}}, {"_id": 0, "lat": 1, "lng": 1}) \
        .sort([("created_at", -1), ("id", -1)]).limit(1).to_list(1)
    counts = {
        "scans": await db.car_records.count_documents({**_scan_base(user, False), "geo": {"$exists": True}}, limit=1),
        "routes": await db.routes.count_documents({**_route_base(user, False), "start": {"$exists": True}}, limit=1),
        "events": await db.events.count_documents({**_event_base(), "geo": {"$exists": True}}, limit=1),
        "landmarks": await db.landmarks.count_documents(dict(LANDMARK_VISIBLE), limit=1),
    }
    mine = None
    if user.get("user_id") and not user.get("is_guest"):
        mine = {"scans": await db.car_records.count_documents({**_scan_base(user, True), "geo": {"$exists": True}}, limit=1),
                "routes": await db.routes.count_documents({**_route_base(user, True), "start": {"$exists": True}}, limit=1),
                "events": await db.events.count_documents({**_event_base(user, True), "geo": {"$exists": True}}, limit=1),
                "landmarks": await db.landmarks.count_documents(_landmark_base(user, True), limit=1)}
    return {"center": newest[0] if newest else None, "has": counts, "mine": mine}


@router.get("/map/nearest")
async def map_nearest(lat: float = Query(..., ge=-90, le=90), lng: float = Query(..., ge=-180, le=180),
                      layers: str = "scans,routes,events", mine: bool = False, limit: int = Query(6, ge=1, le=20),
                      user: dict = Depends(optional_user)):
    """Nearest pins to a point across the chosen layers ($geoNear, index-backed)."""
    mine = mine and bool(user.get("user_id")) and not user.get("is_guest")
    want = set(layers.split(","))
    near = {"type": "Point", "coordinates": [lng, lat]}
    out = []

    async def nearest(coll, key, query, proj, kind, label):
        rows = await coll.aggregate([
            {"$geoNear": {"near": near, "key": key, "distanceField": "_d", "query": query, "spherical": True}},
            {"$limit": limit}, {"$project": {**proj, "_d": 1}},
        ]).to_list(limit)
        out.extend({"kind": kind, "id": r["id"], "lat": r["lat"], "lng": r["lng"], "label": label(r), "dist": r["_d"] / 1000}
                   for r in rows)

    if "scans" in want:
        await nearest(db.car_records, "geo", _scan_base(user, mine), _SCAN_PIN, "scan",
                      lambda r: f"{r.get('make') or ''} {r.get('model') or ''}".strip() or "Vehicle")
    if "routes" in want:
        await nearest(db.routes, "start", _route_base(user, mine), _ROUTE_PIN, "route", lambda r: r.get("name") or "Route")
    if "events" in want:
        await nearest(db.events, "geo", _event_base(user, mine), _EVENT_PIN, "event", lambda r: r.get("title") or "Event")
    if "landmarks" in want:
        await nearest(db.landmarks, "geo", _landmark_base(user, mine), _LANDMARK_PIN, "landmark", lambda r: r.get("name") or "Landmark")
    out.sort(key=lambda x: x["dist"])
    return out[:limit]


@router.get("/map/route-path/{route_id}")
async def map_route_path(route_id: str, user: dict = Depends(optional_user)):
    """The downsampled preview line for a route pin's popup (loaded when the popup opens)."""
    owner = user.get("user_id")
    q = {"id": route_id, "$or": [route_filter(user, {"visibility": "public"})] + ([{"user_id": owner}] if owner else [])}
    doc = await db.routes.find_one(q, {"_id": 0, "path": 1, "points": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Route not found")
    if "path" not in doc:
        from routes.trips import _downsample
        doc["path"] = _downsample(doc.get("points") or [])
    return {"path": doc["path"]}


# Precomputed cluster pyramid (zoom <= PYRAMID_ZOOM, community-wide layers): one leased refresh groups every pin into
# zoom-9 cells, derives the coarser zooms from those cells, and writes only changed cells to `map_cells`.
PYRAMID_ZOOM = 9
_PYRAMID = {"scans": ("car_records", "geo", _SCAN_PIN), "routes": ("routes", "start", _ROUTE_PIN),
            "landmarks": ("landmarks", "geo", _LANDMARK_PIN)}


def _merge(stats):
    """Child cells (same parent cell, one layer) -> the parent's stat."""
    n = sum(c["n"] for c in stats)
    return {"n": n, "slat": sum(c["slat"] for c in stats), "slng": sum(c["slng"] for c in stats),
            "s": min(c["s"] for c in stats), "w": min(c["w"] for c in stats), "N": max(c["N"] for c in stats),
            "e": max(c["e"] for c in stats), "one": stats[0]["one"] if n == 1 else None}


async def refresh_cells():
    """Every community vehicle and route grouped into zoom-9 cells (one aggregation per layer); coarser zooms are
    derived from those. One doc per (zoom, cell) holds each layer's share; only changed docs are written."""
    import hashlib
    from pymongo import DeleteMany, UpdateOne
    base = {"scans": _scan_base({}, False), "routes": _route_base({}, False), "landmarks": dict(LANDMARK_VISIBLE)}
    level = {}
    for layer, (coll, key, proj) in _PYRAMID.items():
        cells = await _layer_cells(db[coll], key, base[layer], proj, None, {"lat": {"$ne": None}}, PYRAMID_ZOOM, [])
        for xy, st in cells.items():
            level.setdefault(xy, {})[layer] = st
    new = {}
    for z in range(PYRAMID_ZOOM, -1, -1):
        for (x, y), parts in level.items():
            n = sum(p["n"] for p in parts.values())
            doc = {"z": z, "x": x, "y": y, "lat": sum(p["slat"] for p in parts.values()) / n,
                   "lng": sum(p["slng"] for p in parts.values()) / n, "layers": parts}
            doc["h"] = hashlib.md5(json.dumps(doc, sort_keys=True, default=str).encode()).hexdigest()
            new[f"{z}:{x}:{y}"] = doc
        parents = {}
        for (x, y), parts in level.items():
            for layer, st in parts.items():
                parents.setdefault((x // 2, y // 2), {}).setdefault(layer, []).append(st)
        level = {xy: {layer: _merge(v) for layer, v in parts.items()} for xy, parts in parents.items()}
    old = {d["_id"]: d.get("h") async for d in db.map_cells.find({}, {"h": 1})}
    ops = [UpdateOne({"_id": k}, {"$set": v}, upsert=True) for k, v in new.items() if old.get(k) != v["h"]]
    gone = [k for k in old if k not in new]
    if gone:
        ops.append(DeleteMany({"_id": {"$in": gone}}))
    for i in range(0, len(ops), 1000):
        await db.map_cells.bulk_write(ops[i:i + 1000], ordered=False)
    return {"cells": len(new)}


async def _cells(kinds, zoom, ranges, s, n):
    """{kind: {(x, y): stat}} from the pyramid for the viewport (cells whose centre is inside it)."""
    out = {k: {} for k in kinds}
    if not kinds:
        return out
    from services import precompute
    await precompute.get("map:cells")  # cold start builds the pyramid once
    # A cell's stored centre mixes every layer, so fetch cells near the viewport and keep each requested layer
    # whose own centre is inside it: what one layer shows doesn't depend on the others (Phase 25 landmarks).
    pad = 360 / 2 ** zoom
    lng = [{"lng": {"$gte": a - pad, "$lte": b + pad}} for a, b in ranges]
    q = {"z": zoom, "lat": {"$gte": s - pad, "$lte": n + pad}, **({"$or": lng} if len(lng) > 1 else lng[0])}
    async for c in db.map_cells.find(q, {"_id": 0, "x": 1, "y": 1, **{f"layers.{k}": 1 for k in kinds}}):
        for k, st in (c.get("layers") or {}).items():
            clat, clng = st["slat"] / st["n"], st["slng"] / st["n"]
            if s <= clat <= n and any(a <= clng <= b for a, b in ranges):
                out[k][(c["x"], c["y"])] = st
    return out


def _register():
    from services import precompute
    precompute.register("map:cells", refresh_cells)


_register()
