"""Holiday Hunt state management + evaluation, mirroring the daily-quest flow."""
from datetime import datetime, timezone

from core.db import db
from badges import GERMAN, JDM, ITALIAN, AMERICAN, EXOTIC
from holidays import active_holiday
from hunts import HUNT_DEFS
from services.notifications import notify

_MARQUE_SETS = {
    "german": GERMAN, "jdm": JDM, "italian": ITALIAN,
    "american": AMERICAN, "exotic": EXOTIC,
}


def _norm(v):
    return (v or "").strip().lower()


def _step_match(step, rec):
    kind = step["kind"]
    if kind == "any":
        return _norm(rec.get("vehicle_type")) not in ("", "none", "unknown", "n/a", "null")
    if kind == "color":
        col = _norm(rec.get("color"))
        return any(p in col for p in step["params"])
    if kind == "type":
        return _norm(rec.get("vehicle_type")) in step["params"]
    if kind == "marque":
        make = _norm(rec.get("make"))
        return any(make in _MARQUE_SETS.get(p, set()) for p in step["params"])
    return False


def _active_key(dt=None):
    """(holiday_id, hunt_def, key) for the active hunt, or (None, None, None)."""
    dt = dt or datetime.now(timezone.utc)
    h = active_holiday(dt)
    if not h or h["id"] not in HUNT_DEFS:
        return None, None, None
    return h["id"], HUNT_DEFS[h["id"]], f"{h['id']}:{dt.year}"


def _fresh_state(hid, key, hdef):
    return {
        "key": key,
        "holiday_id": hid,
        "steps": [{"id": s["id"], "progress": 0, "done": False} for s in hdef["steps"]],
        "completed_at": None,
    }


def _merge(hdef, state):
    """Hydrate stored per-step progress with live step text/target for display."""
    prog = {s["id"]: s for s in state.get("steps", [])}
    steps = []
    for s in hdef["steps"]:
        p = prog.get(s["id"], {})
        steps.append({
            "id": s["id"], "text": s["text"], "target": s["target"],
            "progress": min(int(p.get("progress", 0)), s["target"]),
            "done": bool(p.get("done")),
        })
    return steps


async def get_active_hunt(user):
    """The active hunt for this user (initialising fresh state on a new window),
    or None when no hunt-enabled holiday is active."""
    if user.get("is_guest"):
        return None
    hid, hdef, key = _active_key()
    if not hid:
        return None
    uid = user["user_id"]
    fresh = await db.users.find_one({"user_id": uid}, {"_id": 0, "hunt_state": 1}) or {}
    state = fresh.get("hunt_state") or {}
    if state.get("key") != key:
        state = _fresh_state(hid, key, hdef)
        await db.users.update_one({"user_id": uid}, {"$set": {"hunt_state": state}})
    return {
        "id": hid,
        "title": hdef["title"],
        "steps": _merge(hdef, state),
        "completed": bool(state.get("completed_at")),
    }


async def evaluate_hunt(user, rec):
    """Advance the active hunt from a newly-collected record. Returns
    {"just_completed": bool} or None if no active hunt. On completion, bumps
    `hunts_completed` so the badge/XP recompute grants the reward."""
    if user.get("is_guest"):
        return None
    hid, hdef, key = _active_key()
    if not hid:
        return None
    uid = user["user_id"]
    fresh = await db.users.find_one({"user_id": uid}, {"_id": 0, "hunt_state": 1}) or {}
    state = fresh.get("hunt_state") or {}
    if state.get("key") != key:
        state = _fresh_state(hid, key, hdef)
    if state.get("completed_at"):
        return {"just_completed": False}

    targets = {s["id"]: s for s in hdef["steps"]}
    changed = False
    for st in state["steps"]:
        defn = targets.get(st["id"])
        if not defn or st.get("done"):
            continue
        if _step_match(defn, rec):
            st["progress"] = int(st.get("progress", 0)) + 1
            changed = True
            if st["progress"] >= defn["target"]:
                st["done"] = True

    just_completed = False
    if changed and all(s.get("done") for s in state["steps"]):
        state["completed_at"] = datetime.now(timezone.utc).isoformat()
        just_completed = True

    if not changed:
        return {"just_completed": False}

    updates = {"$set": {"hunt_state": state}}
    if just_completed:
        updates["$inc"] = {"hunts_completed": 1}
    await db.users.update_one({"user_id": uid}, updates)

    if just_completed:
        await notify(
            uid, "quest",
            f"Hunt complete: {hdef['title']}!",
            "You finished the holiday hunt and earned bonus XP. Well hunted!",
            "PartyPopper",
            link="/home",
            dedupe_key=f"hunt:{key}",
        )
    return {"just_completed": just_completed}
