"""Weekly vehicle spotlight: active-state lookup + per-collect evaluation."""
from core.db import db
from spotlights import active_spotlight, matches_spotlight, week_key


async def get_active_spotlight(user):
    """The current week's spotlight plus this user's weekly progress."""
    spot = active_spotlight()
    wk = week_key()
    progress = 0
    if user and not user.get("is_guest"):
        fresh = await db.users.find_one(
            {"user_id": user["user_id"]}, {"_id": 0, "spotlight_progress": 1}
        ) or {}
        sp = fresh.get("spotlight_progress") or {}
        if sp.get("week") == wk:
            progress = int(sp.get("count") or 0)
    return {
        "id": spot["id"],
        "label": spot["label"],
        "blurb": spot["blurb"],
        "progress": progress,
    }


async def evaluate_spotlight(user, rec):
    """On a newly-collected matching record: bump the weekly counter and the
    all-time `spotlight_hits` (which drives the badge + bonus XP recompute)."""
    if user.get("is_guest"):
        return None
    spot = active_spotlight()
    if not matches_spotlight(rec, spot):
        return None
    uid = user["user_id"]
    wk = week_key()
    fresh = await db.users.find_one({"user_id": uid}, {"_id": 0, "spotlight_progress": 1}) or {}
    sp = fresh.get("spotlight_progress") or {}
    count = int(sp.get("count") or 0) + 1 if sp.get("week") == wk else 1
    await db.users.update_one(
        {"user_id": uid},
        {"$set": {"spotlight_progress": {"week": wk, "count": count}},
         "$inc": {"spotlight_hits": 1}},
    )
    return {"matched": True, "week_count": count}
