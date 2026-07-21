"""Weekly community challenge. One shared, rotating goal per ISO week that the
whole community works toward together — a communal complement to daily quests."""
from datetime import datetime, timezone, timedelta

from core.db import db
from core.feeds import known_filter, route_filter
from badges import EXOTIC, GERMAN, JDM, EV

_BLANK = [None, "", "none", "None", "N/A", "n/a", "null", "unknown", "Unknown"]

# Rotating catalogue. `kind` scan|route. Scan matchers: make_in / vehicle_type /
# color / livery. Route metric: count|distance, optional tag.
CHALLENGES = [
    {"id": "exotic_hunt", "kind": "scan", "title": "Exotic Hunt",
     "desc": "Spot exotic supercars across the community this week.",
     "icon": "Flame", "unit": "exotics", "target": 15, "make_in": EXOTIC},
    {"id": "go_green", "kind": "scan", "title": "Go Green",
     "desc": "Scan electric vehicles this week.",
     "icon": "Leaf", "unit": "EVs", "target": 20, "make_in": EV},
    {"id": "two_wheels", "kind": "scan", "title": "Two Wheels",
     "desc": "Spot motorcycles across the community this week.",
     "icon": "Bike", "unit": "bikes", "target": 25, "vehicle_type": "Motorcycle"},
    {"id": "red_alert", "kind": "scan", "title": "Red Alert",
     "desc": "Catch red vehicles this week.",
     "icon": "Palette", "unit": "red rides", "target": 30, "color": "red"},
    {"id": "keep_trucking", "kind": "scan", "title": "Keep on Trucking",
     "desc": "Spot trucks across the community this week.",
     "icon": "Truck", "unit": "trucks", "target": 20, "vehicle_type": "Truck"},
    {"id": "road_warriors", "kind": "route", "title": "Road Warriors",
     "desc": "Drive community distance this week.",
     "icon": "Route", "unit": "km", "target": 500, "metric": "distance"},
    {"id": "trip_stack", "kind": "route", "title": "Trip Stack",
     "desc": "Log routes across the community this week.",
     "icon": "MapPinned", "unit": "routes", "target": 40, "metric": "count"},
    {"id": "scenic_week", "kind": "route", "title": "Scenic Week",
     "desc": "Log scenic-tagged routes this week.",
     "icon": "Mountain", "unit": "scenic drives", "target": 15, "metric": "count", "tag": "scenic"},
    {"id": "jdm_week", "kind": "scan", "title": "JDM Week",
     "desc": "Spot Japanese marques across the community this week.",
     "icon": "Zap", "unit": "JDM rides", "target": 25, "make_in": JDM},
    {"id": "german_week", "kind": "scan", "title": "German Engineering",
     "desc": "Spot German marques across the community this week.",
     "icon": "Cog", "unit": "German rides", "target": 25, "make_in": GERMAN},
]


def _week_bounds(dt=None):
    dt = dt or datetime.now(timezone.utc)
    start = (dt - timedelta(days=dt.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return start, start + timedelta(days=7)


def active_challenge(dt=None):
    dt = dt or datetime.now(timezone.utc)
    iso = dt.isocalendar()
    idx = (iso[0] * 53 + iso[1]) % len(CHALLENGES)
    return CHALLENGES[idx]


def _scan_criteria_stages(ch):
    """Aggregation stages that narrow scans to the challenge criteria."""
    stages = []
    if ch.get("make_in"):
        stages += [
            {"$addFields": {"_mk": {"$toLower": {"$ifNull": ["$make", ""]}}}},
            {"$match": {"_mk": {"$in": list(ch["make_in"])}}},
        ]
    if ch.get("vehicle_type"):
        stages += [
            {"$addFields": {"_vt": {"$toLower": {"$ifNull": ["$vehicle_type", ""]}}}},
            {"$match": {"_vt": ch["vehicle_type"].lower()}},
        ]
    if ch.get("color"):
        stages += [{"$match": {"color": {"$regex": ch["color"], "$options": "i"}}}]
    if ch.get("livery"):
        stages += [{"$match": {"livery": {"$nin": _BLANK}}}]
    return stages


async def _scan_total(ch, start_iso, user, user_id=None):
    match = known_filter(user, {"created_at": {"$gte": start_iso}})
    if user_id:
        match["user_id"] = user_id
    pipeline = [{"$match": match}] + _scan_criteria_stages(ch) + [{"$count": "n"}]
    rows = await db.car_records.aggregate(pipeline).to_list(1)
    return rows[0]["n"] if rows else 0


async def _scan_contrib(ch, start_iso, user):
    match = known_filter(user, {"created_at": {"$gte": start_iso}})
    pipeline = (
        [{"$match": match}]
        + _scan_criteria_stages(ch)
        + [
            {"$group": {"_id": "$user_id", "c": {"$sum": 1}}},
            {"$sort": {"c": -1}},
            {"$limit": 5},
        ]
    )
    return await db.car_records.aggregate(pipeline).to_list(5)


async def _route_total(ch, start_iso, user, user_id=None):
    match = route_filter(user, {"created_at": {"$gte": start_iso}})
    if ch.get("tag"):
        match["tags"] = ch["tag"]
    if user_id:
        match["user_id"] = user_id
    pipeline = [{"$match": match}]
    if ch.get("metric") == "distance":
        pipeline += [{"$group": {"_id": None, "n": {"$sum": "$distance_km"}}}]
    else:
        pipeline += [{"$count": "n"}]
    rows = await db.routes.aggregate(pipeline).to_list(1)
    return (rows[0].get("n", 0) if rows else 0) or 0


async def _route_contrib(ch, start_iso, user):
    match = route_filter(user, {"created_at": {"$gte": start_iso}})
    if ch.get("tag"):
        match["tags"] = ch["tag"]
    grp = {"_id": "$user_id"}
    grp["c"] = {"$sum": "$distance_km"} if ch.get("metric") == "distance" else {"$sum": 1}
    pipeline = [
        {"$match": match}, {"$group": grp},
        {"$sort": {"c": -1}}, {"$limit": 5},
    ]
    return await db.routes.aggregate(pipeline).to_list(5)


async def _resolve_contributors(rows):
    ids = [r["_id"] for r in rows if r.get("_id")]
    if not ids:
        return []
    users = await db.users.find(
        {"user_id": {"$in": ids}}, {"_id": 0, "user_id": 1, "name": 1, "picture": 1}
    ).to_list(len(ids))
    by_id = {u["user_id"]: u for u in users}
    out = []
    for r in rows:
        u = by_id.get(r["_id"])
        if not u:
            continue
        out.append({
            "user_id": r["_id"],
            "name": u.get("name") or "Driver",
            "picture": u.get("picture"),
            "value": round(r["c"]),
        })
    return out


async def challenge_progress(user):
    ch = active_challenge()
    start, end = _week_bounds()
    start_iso = start.isoformat()
    is_real = user and not user.get("is_guest")
    uid = user.get("user_id") if user else None

    if ch["kind"] == "scan":
        total = await _scan_total(ch, start_iso, user)
        me = await _scan_total(ch, start_iso, user, user_id=uid) if is_real else 0
        contrib_rows = await _scan_contrib(ch, start_iso, user)
    else:
        total = await _route_total(ch, start_iso, user)
        me = await _route_total(ch, start_iso, user, user_id=uid) if is_real else 0
        contrib_rows = await _route_contrib(ch, start_iso, user)

    total = round(total)
    me = round(me)
    target = ch["target"]
    contributors = await _resolve_contributors(contrib_rows)
    return {
        "id": ch["id"],
        "title": ch["title"],
        "description": ch["desc"],
        "icon": ch["icon"],
        "unit": ch["unit"],
        "kind": ch["kind"],
        "target": target,
        "total": total,
        "me": me,
        "percent": min(100, round(total / target * 100)) if target else 0,
        "completed": total >= target,
        "contributors": contributors,
        "ends_at": end.isoformat(),
    }
