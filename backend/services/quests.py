"""Daily quest generation, evaluation, and streak tracking."""
import random
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

from core.db import db
from core.feeds import distance_km
from badges import EXOTIC, GERMAN, JDM, ITALIAN, AMERICAN, BRITISH, KOREAN, EV
from spotlights import _BODY_KEYWORDS, is_classic
from services.notifications import notify_quests, notify_streak

# ---- Quest catalogue ---------------------------------------------------------
_SCAN_TYPES = [
    ("car", "a car"), ("motorcycle", "a motorcycle"), ("truck", "a truck"),
    ("boat", "a boat"), ("van", "a van"), ("bus", "a bus"), ("aircraft", "an aircraft"),
]
_SCAN_COLORS = ["red", "blue", "black", "white", "silver", "green", "yellow", "orange"]
_SCAN_MARQUES = [
    ("german", "a German marque"), ("jdm", "a Japanese marque"),
    ("italian", "an Italian marque"), ("american", "an American marque"),
    ("exotic", "an exotic supercar"), ("british", "a British marque"),
    ("korean", "a Korean marque"),
]
_MARQUE_SETS = {
    "german": GERMAN, "jdm": JDM, "italian": ITALIAN,
    "american": AMERICAN, "exotic": EXOTIC, "british": BRITISH, "korean": KOREAN,
}
_SCAN_BODIES = [("suv", "an SUV"), ("convertible", "a convertible")]

_ROUTE_DISTANCES = [5, 10, 25, 50, 100]
_ROUTE_TAGS = [
    ("scenic", "Scenic"), ("coastal", "Coastal"), ("city", "City"),
    ("twisty", "Twisty"), ("highway", "Highway"), ("chill", "Chill"), ("epic", "Epic"),
]
_ROUTE_SOURCES = [
    ("live", "Record a route live with GPS", "Radio"),
    ("manual", "Draw a route by hand on the map", "MousePointerClick"),
    ("gpx", "Import a route from a GPX file", "Upload"),
]


def _build_scan_quests():
    q = [{"id": "scan_any", "text": "Scan & collect any vehicle", "icon": "ImagePlus"}]
    for key, label in _SCAN_TYPES:
        q.append({"id": f"scan_type:{key}", "text": f"Collect {label}", "icon": "ImagePlus"})
    for c in _SCAN_COLORS:
        q.append({"id": f"scan_color:{c}", "text": f"Collect a {c} vehicle", "icon": "ImagePlus"})
    for key, label in _SCAN_MARQUES:
        q.append({"id": f"scan_marque:{key}", "text": f"Collect {label}", "icon": "ImagePlus"})
    for key, label in _SCAN_BODIES:
        q.append({"id": f"scan_body:{key}", "text": f"Collect {label}", "icon": "ImagePlus"})
    q.append({"id": "scan_age:classic", "text": "Collect a classic (25+ years old)", "icon": "ImagePlus"})
    q.append({"id": "scan_ev", "text": "Collect an electric vehicle", "icon": "ImagePlus"})
    q.append({"id": "scan_owned", "text": "Mark a vehicle as owned", "icon": "ImagePlus"})
    q.append({"id": "scan_type:diecast", "text": "Collect a toy", "icon": "ImagePlus"})
    return q


def _build_route_quests():
    q = [{"id": "route_any", "text": "Log any route", "icon": "Milestone"}]
    for d in _ROUTE_DISTANCES:
        q.append({"id": f"route_distance:{d}", "text": f"Log a route of {d} km or more", "icon": "Milestone"})
    for key, label in _ROUTE_TAGS:
        q.append({"id": f"route_tag:{key}", "text": f"Log a route with the {label} vibe", "icon": "Milestone"})
    for key, text, _icon in _ROUTE_SOURCES:
        q.append({"id": f"route_source:{key}", "text": text, "icon": "Milestone"})
    q.append({"id": "route_vehicle", "text": "Attach a vehicle to a route", "icon": "Milestone"})
    q.append({"id": "route_loop", "text": "Log a round-trip loop (start & finish nearby)", "icon": "Milestone"})
    q.append({"id": "route_weekend", "text": "Log a route on the weekend", "icon": "Milestone"})
    q.append({"id": "route_dawn", "text": "Log a route started before 9am", "icon": "Milestone"})
    q.append({"id": "route_notes", "text": "Log a route with notes", "icon": "Milestone"})
    q.append({"id": "route_duration", "text": "Log a route lasting 30 minutes or more", "icon": "Milestone"})
    return q


SCAN_QUESTS = _build_scan_quests()
ROUTE_QUESTS = _build_route_quests()

# id -> definition, so display fields (icon/text) are always read fresh from the
# source of truth rather than whatever was persisted in the user's quest_state.
QUEST_BY_ID = {q["id"]: q for q in SCAN_QUESTS + ROUTE_QUESTS}

# Harder / less common quests that grant a small bonus XP on completion.
RARE_QUEST_IDS = {
    "scan_age:classic", "scan_ev", "scan_marque:exotic", "scan_marque:italian",
    "scan_body:convertible", "scan_color:orange", "scan_color:yellow",
    "route_distance:50", "route_distance:100", "route_loop", "route_dawn",
    "route_duration", "route_source:gpx",
}


def _hydrate(quests):
    """Merge live definition (icon/text) over the stored per-user quest state so
    icon/text edits take effect immediately, without waiting for a new day."""
    out = []
    for q in quests or []:
        defn = QUEST_BY_ID.get(q.get("id"), {})
        out.append({**q, **defn, "cat": q.get("cat"), "done": bool(q.get("done"))})
    return out


# ---- Helpers -----------------------------------------------------------------
def _norm(v):
    return (v or "").strip().lower()


def _parse_dt(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def _user_zone(user):
    tzname = (user or {}).get("timezone")
    if tzname:
        try:
            return ZoneInfo(tzname)
        except Exception:
            pass
    return timezone.utc


def _today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _today_for(user):
    """Current calendar date in the user's saved timezone (falls back to UTC).
    Daily quests and the completion streak roll over on the user's local day."""
    return datetime.now(_user_zone(user)).strftime("%Y-%m-%d")


def local_hour(user):
    """Current hour (0-23) in the user's saved timezone (falls back to UTC)."""
    return datetime.now(_user_zone(user)).hour


def _yesterday(date_str):
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        return (d - timedelta(days=1)).strftime("%Y-%m-%d")
    except Exception:
        return None


def _pick(pool, seed, avoid_id):
    rng = random.Random(seed)
    order = pool[:]
    rng.shuffle(order)
    for q in order:
        if q["id"] != avoid_id:
            return q
    return order[0]


def _generate(user_id, date, prev):
    scan = _pick(SCAN_QUESTS, f"{user_id}:{date}:scan", prev.get("scan"))
    route = _pick(ROUTE_QUESTS, f"{user_id}:{date}:route", prev.get("route"))
    return [
        {**scan, "cat": "scan", "done": False},
        {**route, "cat": "route", "done": False},
    ]


async def ensure_today(user):
    """Return (fresh_user_fields, today's quest state), regenerating on a new day."""
    uid = user["user_id"]
    fresh = await db.users.find_one(
        {"user_id": uid},
        {"_id": 0, "quest_state": 1, "total_quests_completed": 1, "quest_streak": 1, "quest_streak_best": 1},
    ) or {}
    state = fresh.get("quest_state") or {}
    today = _today_for(user)
    if state.get("date") == today and state.get("quests"):
        return fresh, {**state, "quests": _hydrate(state["quests"])}
    prev = {q["cat"]: q["id"] for q in (state.get("quests") or [])}
    state = {"date": today, "quests": _generate(uid, today, prev), "reroll_used": False}
    await db.users.update_one({"user_id": uid}, {"$set": {"quest_state": state}})
    fresh["quest_state"] = state
    return fresh, {**state, "quests": _hydrate(state["quests"])}


# ---- Completion checks -------------------------------------------------------
def _check_scan(qid, rec):
    kind, _, param = qid.partition(":")
    vt = _norm(rec.get("vehicle_type"))
    is_vehicle = vt not in ("", "none", "unknown", "n/a", "null")
    if kind == "scan_any":
        return is_vehicle
    toy = bool(rec.get("is_toy")) or vt == "diecast"
    if kind == "scan_type" and param == "diecast":
        return toy
    # Toys and fictional vehicles only count toward "any", owned and toy quests, not real-world ones.
    if (toy or rec.get("is_fictional")) and kind != "scan_owned":
        return False
    if kind == "scan_type":
        return vt == param
    if kind == "scan_color":
        return bool(param) and param in _norm(rec.get("color"))
    if kind == "scan_marque":
        return _norm(rec.get("make")) in _MARQUE_SETS.get(param, set())
    if kind == "scan_body":
        body = _norm(rec.get("body_type"))
        return any(k in body for k in _BODY_KEYWORDS.get(param, []))
    if kind == "scan_age":
        return param == "classic" and is_classic(rec)
    if kind == "scan_ev":
        return _norm(rec.get("make")) in EV
    if kind == "scan_owned":
        return bool(rec.get("owned"))
    return False


def _check_route(qid, route, user=None):
    kind, _, param = qid.partition(":")
    if kind == "route_any":
        return True
    if kind == "route_distance":
        try:
            return (route.get("distance_km") or 0) >= float(param)
        except ValueError:
            return False
    if kind == "route_tag":
        return param in (route.get("tags") or [])
    if kind == "route_source":
        return _norm(route.get("source")) == param
    if kind == "route_vehicle":
        v = route.get("vehicle")
        return bool(v and v.get("id"))
    if kind == "route_loop":
        pts = route.get("points") or []
        if len(pts) < 2:
            return False
        a, b = pts[0], pts[-1]
        try:
            return distance_km(a["lat"], a["lng"], b["lat"], b["lng"]) <= 0.5
        except Exception:
            return False
    if kind == "route_weekend":
        dt = _parse_dt(route.get("driven_at") or route.get("created_at"))
        if dt is None:
            return False
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        # Judge the weekend by the driver's LOCAL day, not server UTC, so a
        # Friday/Sunday-night drive near midnight isn't mis-classified.
        return dt.astimezone(_user_zone(user)).weekday() >= 5
    if kind == "route_dawn":
        h = route.get("driven_local_hour")
        if h is None:
            dt = _parse_dt(route.get("driven_at") or route.get("created_at"))
            h = dt.hour if dt else None
        return h is not None and h < 9
    if kind == "route_notes":
        return bool((route.get("description") or "").strip())
    if kind == "route_duration":
        return (route.get("duration_sec") or 0) >= 1800
    return False


async def evaluate_quests(user, cat, obj):
    """Mark matching daily quests complete for an action.

    Returns {"completed": [...], "streak_milestone": 7|30|None}. Also updates
    total_quests_completed, rare_quests_completed, the daily-completion streak,
    and the all-time best streak (for keepsake streak badges).
    """
    if user.get("is_guest"):
        return {"completed": [], "streak_milestone": None}
    fresh, state = await ensure_today(user)
    quests = state["quests"]
    completed = []
    for q in quests:
        if q["cat"] != cat or q.get("done"):
            continue
        ok = _check_scan(q["id"], obj) if cat == "scan" else _check_route(q["id"], obj, user)
        if ok:
            q["done"] = True
            completed.append(q)
    if not completed:
        return {"completed": [], "streak_milestone": None}

    uid = user["user_id"]
    set_updates = {"quest_state": state}
    inc_updates = {"total_quests_completed": len(completed)}
    rare_n = sum(1 for q in completed if q["id"] in RARE_QUEST_IDS)
    if rare_n:
        inc_updates["rare_quests_completed"] = rare_n

    streak_milestone = None
    both_done = all(x.get("done") for x in quests)
    streak = fresh.get("quest_streak") or {"count": 0, "last_date": None}
    if both_done and streak.get("last_date") != state["date"]:
        prev_count = int(streak.get("count") or 0)
        new_count = prev_count + 1 if streak.get("last_date") == _yesterday(state["date"]) else 1
        set_updates["quest_streak"] = {"count": new_count, "last_date": state["date"]}
        best = max(int(fresh.get("quest_streak_best") or 0), new_count)
        set_updates["quest_streak_best"] = best
        if new_count in (7, 30):
            streak_milestone = new_count

    await db.users.update_one(
        {"user_id": uid},
        {"$set": set_updates, "$inc": inc_updates},
    )
    await notify_quests(uid, completed, state["date"])
    if "quest_streak" in set_updates:
        await notify_streak(uid, set_updates["quest_streak"]["count"])
    return {"completed": completed, "streak_milestone": streak_milestone}


async def reroll_quest(user, cat):
    """Swap today's `cat` quest for a fresh one. One reroll per quest per day; a completed
    quest can't be rerolled. Returns the hydrated quest list + reroll_used (all used)."""
    if user.get("is_guest"):
        return {"error": "guest"}
    if cat not in ("scan", "route"):
        return {"error": "bad_cat"}
    fresh, _ = await ensure_today(user)
    state = fresh.get("quest_state")
    quests = state["quests"]
    idx = next((i for i, q in enumerate(quests) if q.get("cat") == cat), None)
    if idx is None:
        return {"error": "no_quest"}
    if quests[idx].get("rerolled"):
        return {"error": "used"}
    if quests[idx].get("done"):
        return {"error": "done"}
    pool = SCAN_QUESTS if cat == "scan" else ROUTE_QUESTS
    seed = f"{user['user_id']}:{state['date']}:reroll:{cat}"
    newq = _pick(pool, seed, quests[idx]["id"])
    quests[idx] = {**newq, "cat": cat, "done": False, "rerolled": True}
    state["reroll_used"] = all(q.get("rerolled") for q in quests)
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"quest_state": state}})
    return {"quests": _hydrate(quests), "reroll_used": state["reroll_used"], "date": state["date"]}
