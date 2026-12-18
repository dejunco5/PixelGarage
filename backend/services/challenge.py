"""Weekly community challenge. One shared, rotating goal per ISO week that the
whole community works toward together — a communal complement to daily quests."""
import re
from datetime import date, datetime, timezone, timedelta

from core.db import db
from core.feeds import known_filter, route_filter
from services.leveling import CHALLENGE_XP
from badges import (
    EXOTIC, GERMAN, JDM, EV, BRITISH, FRENCH, KOREAN, SWEDISH, AMERICAN,
)
from spotlights import _BODY_KEYWORDS, KEI_MODELS, CLASSIC_AGE

_BLANK = [None, "", "none", "None", "N/A", "n/a", "null", "unknown", "Unknown"]

# Rotating catalogue. `kind` scan|route. Scan matchers: make_in / vehicle_type /
# color / livery / body / age_min / kei. Route metric: count|distance, optional
# tag / source.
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
    {"id": "road_warriors", "kind": "route", "title": "Long Haul",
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
    # --- New scan challenges ------------------------------------------------
    {"id": "supercharged", "kind": "scan", "title": "Supercharged",
     "desc": "Collect electric vehicles across the community this week.",
     "icon": "Zap", "unit": "EVs", "target": 20, "make_in": EV},
    {"id": "kei_craze", "kind": "scan", "title": "Kei Craze",
     "desc": "Spot tiny Japanese kei cars this week.",
     "icon": "CarFront", "unit": "kei cars", "target": 12, "kei": True},
    {"id": "british_invasion", "kind": "scan", "title": "British Invasion",
     "desc": "Collect British marques across the community this week.",
     "icon": "Crown", "unit": "British rides", "target": 20, "make_in": BRITISH},
    {"id": "bonjour", "kind": "scan", "title": "Bonjour",
     "desc": "Collect French marques across the community this week.",
     "icon": "Star", "unit": "French rides", "target": 15, "make_in": FRENCH},
    {"id": "k_wave", "kind": "scan", "title": "K-Wave",
     "desc": "Collect Korean marques across the community this week.",
     "icon": "Waves", "unit": "Korean rides", "target": 20, "make_in": KOREAN},
    # Phase 27: landmark goals (community check-ins this week).
    {"id": "landmark_week", "kind": "landmark", "title": "Landmark Week",
     "desc": "Check in at landmarks across the community this week.",
     "icon": "MapPinCheck", "unit": "check-ins", "target": 25},
    {"id": "scandi_style", "kind": "scan", "title": "Scandi Style",
     "desc": "Collect Swedish marques across the community this week.",
     "icon": "Snowflake", "unit": "Swedish rides", "target": 15, "make_in": SWEDISH},
    {"id": "muscle_up", "kind": "scan", "title": "Muscle Up",
     "desc": "Collect American marques across the community this week.",
     "icon": "Dumbbell", "unit": "American rides", "target": 25, "make_in": AMERICAN},
    {"id": "set_sail", "kind": "scan", "title": "Set Sail",
     "desc": "Spot boats across the community this week.",
     "icon": "Ship", "unit": "boats", "target": 12, "vehicle_type": "Boat"},
    {"id": "sky_high", "kind": "scan", "title": "Sky High",
     "desc": "Spot aircraft across the community this week.",
     "icon": "Plane", "unit": "aircraft", "target": 10, "vehicle_type": "Aircraft"},
    {"id": "suv_surge", "kind": "scan", "title": "SUV Surge",
     "desc": "Collect SUVs and crossovers this week.",
     "icon": "CarFront", "unit": "SUVs", "target": 25, "body": "suv"},
    {"id": "long_roof_love", "kind": "scan", "title": "Long-Roof Love",
     "desc": "Collect wagons and estates this week.",
     "icon": "Caravan", "unit": "wagons", "target": 15, "body": "wagon"},
    {"id": "vintage_vault", "kind": "scan", "title": "Vintage Vault",
     "desc": "Collect classics 25+ years old this week.",
     "icon": "Hourglass", "unit": "classics", "target": 18, "age_min": CLASSIC_AGE},
    {"id": "livery_hunt", "kind": "scan", "title": "Livery Hunt",
     "desc": "Collect vehicles with branded liveries this week.",
     "icon": "Tag", "unit": "liveries", "target": 15, "livery": True},
    # --- New route challenges -----------------------------------------------
    {"id": "coastal_cruise", "kind": "route", "title": "Coastal Cruise",
     "desc": "Log coastal-tagged routes this week.",
     "icon": "Waves", "unit": "coastal drives", "target": 15, "metric": "count", "tag": "coastal"},
    {"id": "summit_seekers", "kind": "route", "title": "Summit Seekers",
     "desc": "Log twisty-tagged routes this week.",
     "icon": "Mountain", "unit": "twisty drives", "target": 15, "metric": "count", "tag": "twisty"},
    {"id": "city_sprints", "kind": "route", "title": "City Sprints",
     "desc": "Log city-tagged routes this week.",
     "icon": "Building2", "unit": "city drives", "target": 20, "metric": "count", "tag": "city"},
    {"id": "marathon_miles", "kind": "route", "title": "Marathon Miles",
     "desc": "Rack up community distance this week.",
     "icon": "Route", "unit": "km", "target": 750, "metric": "distance"},
    {"id": "gpx_gurus", "kind": "route", "title": "GPX Gurus",
     "desc": "Import routes from GPX files this week.",
     "icon": "Upload", "unit": "imports", "target": 15, "metric": "count", "source": "gpx"},
    {"id": "scenic_society", "kind": "route", "title": "Scenic Society",
     "desc": "Log scenic-tagged routes this week.",
     "icon": "TreePine", "unit": "scenic drives", "target": 20, "metric": "count", "tag": "scenic"},
    {"id": "live_direct", "kind": "route", "title": "Live & Direct",
     "desc": "Record routes live with GPS this week.",
     "icon": "Radio", "unit": "live routes", "target": 20, "metric": "count", "source": "live"},
    {"id": "heritage_run", "kind": "landmark", "title": "Heritage Run",
     "desc": "Check in at race tracks, historic garages and transport museums this week.",
     "icon": "Landmark", "unit": "check-ins", "target": 15,
     "categories": ["race_tracks", "garages", "transport_museums"]},
]


def _week_bounds(dt=None):
    dt = dt or datetime.now(timezone.utc)
    start = (dt - timedelta(days=dt.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return start, start + timedelta(days=7)


# --- Rotation -------------------------------------------------------------------
# Weeks are numbered from a fixed Monday (2024-W01). Every 3rd week (n % 3 == 2) is a style week;
# the other weeks walk the CHALLENGES list in order (none skipped). The offsets keep the goal live at
# release (2026-W51, Live & Direct) and start the look rotation on the first style week (2026-W52).
# Phase 27 added two landmark goals (list now 32); the offset was re-solved so 2026-W51 stays on Live & Direct.
_EPOCH = date(2024, 1, 1)
_GOAL_OFFSET = 23
_STYLE_OFFSET = 51
STYLE_WEEK_TARGET = 20


def _style_rotation():
    """Every non-Custom look, interleaving the style groups round-robin (group table order)."""
    from services.styles import STYLE_GROUPS
    lists = [list(g["looks"]) for g in STYLE_GROUPS if g["id"] != "custom"]
    out = []
    while any(lists):
        out += [lst.pop(0) for lst in lists if lst]
    return out


STYLE_ROTATION = _style_rotation()


def week_number(dt=None):
    dt = dt or datetime.now(timezone.utc)
    y, w, _ = dt.isocalendar()
    return (date.fromisocalendar(y, w, 1) - _EPOCH).days // 7


def week_key(dt=None):
    y, w, _ = (dt or datetime.now(timezone.utc)).isocalendar()
    return f"{y}-W{w:02d}"


def _style_challenge(sid):
    from services.styles import STYLES
    label = STYLES[sid]["label"]
    return {"id": f"style_week_{sid}", "kind": "style", "style": sid, "title": f"{label} Week",
            "desc": f"Render artworks in {label} across the community this week.",
            "icon": "Paintbrush", "unit": "artworks", "target": STYLE_WEEK_TARGET}


def active_challenge(dt=None):
    n = week_number(dt)
    if n % 3 == 2:
        return _style_challenge(STYLE_ROTATION[(n // 3 - _STYLE_OFFSET) % len(STYLE_ROTATION)])
    return CHALLENGES[(n - n // 3 + _GOAL_OFFSET) % len(CHALLENGES)]


def featured_look(dt=None):
    """The style week's featured look id, or None on a goal week (drives the picker's challenge tag)."""
    return active_challenge(dt).get("style")


def _scan_criteria_stages(ch):
    """Aggregation stages that narrow scans to the challenge criteria (real vehicles only)."""
    stages = [{"$match": {"is_toy": {"$ne": True}, "is_fictional": {"$ne": True}}}]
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
    if ch.get("body"):
        kws = _BODY_KEYWORDS.get(ch["body"], [])
        if kws:
            pattern = "|".join(re.escape(k) for k in kws)
            stages += [{"$match": {"body_type": {"$regex": pattern, "$options": "i"}}}]
    if ch.get("age_min"):
        cy = datetime.now(timezone.utc).year
        stages += [
            {"$addFields": {"_ym": {"$regexFind": {
                "input": {"$concat": [
                    {"$ifNull": ["$year", ""]}, " ", {"$ifNull": ["$year_range", ""]}]},
                "regex": r"(19|20)\d{2}"}}}},
            {"$addFields": {"_yr": {"$toInt": {"$ifNull": ["$_ym.match", "0"]}}}},
            {"$match": {"$expr": {"$and": [
                {"$gt": ["$_yr", 0]},
                {"$gte": [{"$subtract": [cy, "$_yr"]}, ch["age_min"]]}]}}},
        ]
    if ch.get("kei"):
        ors = []
        for mk, kws in KEI_MODELS.items():
            pat = "|".join(re.escape(k) for k in kws)
            ors.append({"$and": [{"_mk_kei": mk}, {"model": {"$regex": pat, "$options": "i"}}]})
        stages += [
            {"$addFields": {"_mk_kei": {"$toLower": {"$ifNull": ["$make", ""]}}}},
            {"$match": {"$or": ors}},
        ]
    return stages


async def _scan_total(ch, start_iso, user, user_id=None):
    # Unlisted/private vehicles still count toward the total, just not by name (see _scan_contrib).
    match = known_filter(user, {"created_at": {"$gte": start_iso}}, listed=False)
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
            {"$sort": {"c": -1, "_id": 1}},
            {"$limit": 5},
        ]
    )
    return await db.car_records.aggregate(pipeline).to_list(5)


async def _route_total(ch, start_iso, user, user_id=None):
    # Private-profile members' routes still count toward totals (not named in contributors).
    match = route_filter(user, {"created_at": {"$gte": start_iso}}, listed=False)
    if ch.get("tag"):
        match["tags"] = ch["tag"]
    if ch.get("source"):
        match["source"] = ch["source"]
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
    # Named contributors: Public routes only (Private routes still count toward the total).
    match = route_filter(user, {"created_at": {"$gte": start_iso}, "visibility": "public"})
    if ch.get("tag"):
        match["tags"] = ch["tag"]
    if ch.get("source"):
        match["source"] = ch["source"]
    grp = {"_id": "$user_id"}
    grp["c"] = {"$sum": "$distance_km"} if ch.get("metric") == "distance" else {"$sum": 1}
    pipeline = [
        {"$match": match}, {"$group": grp},
        {"$sort": {"c": -1, "_id": 1}}, {"$limit": 5},
    ]
    return await db.routes.aggregate(pipeline).to_list(5)


async def _style_total(ch, start_iso, user_id=None, end_iso=None):
    """Artworks rendered in the featured look this week (every render, re-renders included)."""
    match = {"style": ch["style"], "at": {"$gte": start_iso, **({"$lt": end_iso} if end_iso else {})}}
    if user_id:
        match["user_id"] = user_id
    return await db.art_renders.count_documents(match)


async def _style_contrib(ch, start_iso):
    # Named contributors: members with a public profile only (private members still count).
    pipeline = [
        {"$match": {"style": ch["style"], "at": {"$gte": start_iso}, "owner_private": {"$ne": True}}},
        {"$group": {"_id": "$user_id", "c": {"$sum": 1}}},
        {"$sort": {"c": -1, "_id": 1}}, {"$limit": 5},
    ]
    return await db.art_renders.aggregate(pipeline).to_list(5)


def _landmark_match(ch, start_iso, end_iso=None, user_id=None):
    m = {"checked_in_at": {"$gte": start_iso, **({"$lt": end_iso} if end_iso else {})}}
    if ch.get("categories"):
        m["category"] = {"$in": ch["categories"]}
    if user_id:
        m["user_id"] = user_id
    return m


async def _landmark_total(ch, start_iso, user_id=None, end_iso=None):
    return await db.landmark_checkins.count_documents(_landmark_match(ch, start_iso, end_iso, user_id))


async def _landmark_contrib(ch, start_iso):
    pipeline = [{"$match": {**_landmark_match(ch, start_iso), "user_private": {"$ne": True}}},
                {"$group": {"_id": "$user_id", "c": {"$sum": 1}}}, {"$sort": {"c": -1, "_id": 1}}, {"$limit": 5}]
    return await db.landmark_checkins.aggregate(pipeline).to_list(5)


async def my_challenge_total(user, dt=None):
    """This member's contribution to the active challenge this week."""
    ch = active_challenge(dt)
    start, end = _week_bounds(dt)
    start_iso = start.isoformat()
    uid = user["user_id"]
    if ch["kind"] == "scan":
        return await _scan_total(ch, start_iso, user, user_id=uid)
    if ch["kind"] == "route":
        return await _route_total(ch, start_iso, user, user_id=uid)
    if ch["kind"] == "landmark":
        return await _landmark_total(ch, start_iso, user_id=uid, end_iso=end.isoformat())
    return await _style_total(ch, start_iso, user_id=uid, end_iso=end.isoformat())


async def note_challenge_week(user, dt=None):
    """Durably record that a member contributed to this week's challenge: one entry per ISO week, so
    the 50 XP survives deletions and recomputes and can never double-count."""
    if user.get("is_guest") or await my_challenge_total(user, dt) <= 0:
        return None
    key = week_key(dt)
    await db.users.update_one({"user_id": user["user_id"]}, {"$addToSet": {"challenge_weeks": key}})
    return key


async def _resolve_contributors(rows):
    ids = [r["_id"] for r in rows if r.get("_id")]
    if not ids:
        return []
    users = await db.users.find(
        {"user_id": {"$in": ids}}, {"_id": 0, "user_id": 1, "name": 1, "picture": 1, "preferences.profileVisibility": 1}
    ).to_list(len(ids))
    by_id = {u["user_id"]: u for u in users}
    out = []
    for r in rows:
        u = by_id.get(r["_id"])
        if not u:
            continue
        if (u.get("preferences") or {}).get("profileVisibility") == "private":
            # Private members: counted and shown anonymously, never linked (owner, 2026-12).
            out.append({"user_id": None, "name": "A private member", "picture": None, "private": True, "value": round(r["c"])})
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
    elif ch["kind"] == "landmark":
        total = await _landmark_total(ch, start_iso)
        me = await _landmark_total(ch, start_iso, user_id=uid) if is_real else 0
        contrib_rows = await _landmark_contrib(ch, start_iso)
    elif ch["kind"] == "style":
        total = await _style_total(ch, start_iso)
        me = await _style_total(ch, start_iso, user_id=uid) if is_real else 0
        contrib_rows = await _style_contrib(ch, start_iso)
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
        "style": ch.get("style"),
        "xp_reward": CHALLENGE_XP,
        "xp_earned": bool(is_real and week_key() in (user.get("challenge_weeks") or [])),
        "target": target,
        "total": total,
        "me": me,
        "percent": min(100, round(total / target * 100)) if target else 0,
        "completed": total >= target,
        "contributors": contributors,
        "ends_at": end.isoformat(),
    }
