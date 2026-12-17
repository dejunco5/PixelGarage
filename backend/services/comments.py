"""Comments on Community vehicles, routes, events and event photos (flat, no replies).
Comments follow their item's visibility; removal is soft (status="removed")."""
from datetime import datetime, timezone

from fastapi import HTTPException

from core.db import db
from core.feeds import known_filter
from services.users import user_is_admin

TARGET_TYPES = {"vehicle", "route", "event", "event_photo", "landmark"}
VISIBLE = {"status": {"$ne": "removed"}}


async def resolve_target(target_type: str, target_id: str, user: dict) -> dict:
    """Return the item a comment hangs off, or 404 if the viewer can't open it.
    owners: who may remove comments; owner_id: who gets "new comment" alerts."""
    uid = user.get("user_id")
    admin = user_is_admin(user)
    if target_type == "vehicle":
        d = await db.car_records.find_one({"id": target_id} if admin else {**known_filter(user, listed=False), "id": target_id},
                                          {"_id": 0, "user_id": 1, "make": 1, "model": 1, "visibility": 1, "owner_private": 1})
        if not d:
            raise HTTPException(status_code=404, detail="Not found.")
        return {"owner_id": d["user_id"], "owners": {d["user_id"]},
                "label": f"{d.get('make', '')} {d.get('model', '')}".strip() or "ride",
                "link": f"/feed?focus={target_id}&comments=1", "public": d.get("visibility") == "public" and not d.get("owner_private")}
    if target_type == "route":
        d = await db.routes.find_one({"id": target_id}, {"_id": 0, "user_id": 1, "name": 1, "visibility": 1, "owner_locked": 1})
        if not d or (d.get("owner_locked") and d.get("user_id") != uid and not admin):
            raise HTTPException(status_code=404, detail="Not found.")
        return {"owner_id": d["user_id"], "owners": {d["user_id"]}, "label": d.get("name") or "route",
                "link": f"/routes/{target_id}", "public": d.get("visibility") == "public"}
    if target_type == "landmark":  # no creator: nobody gets "new comment" alerts; admins moderate
        d = await db.landmarks.find_one({"id": target_id}, {"_id": 0, "name": 1})
        if not d:
            raise HTTPException(status_code=404, detail="Not found.")
        return {"owner_id": None, "owners": set(), "label": d.get("name") or "landmark",
                "link": f"/landmarks/{target_id}", "public": True}
    if target_type in ("event", "event_photo"):
        from routes.event_photos import _viewable_event
        photo = None
        event_id = target_id
        if target_type == "event_photo":
            photo = await db.event_photos.find_one({"id": target_id}, {"_id": 0, "user_id": 1, "event_id": 1})
            if not photo:
                raise HTTPException(status_code=404, detail="Not found.")
            event_id = photo["event_id"]
        ev = await _viewable_event(event_id, user)
        public = ev.get("visibility", "public") == "public" and ev.get("status") != "hidden"
        if photo:
            return {"owner_id": photo["user_id"], "owners": {photo["user_id"], ev.get("creator_id")},
                    "label": f"your photo from {ev.get('title') or 'an event'}", "event": ev,
                    "link": f"/events/{event_id}?photo={target_id}", "public": public}
        return {"owner_id": ev.get("creator_id"), "owners": {ev.get("creator_id")}, "label": ev.get("title") or "your event",
                "event": ev, "link": f"/events/{event_id}", "public": public}
    raise HTTPException(status_code=400, detail="Invalid target type.")


async def blocked_ids(user_id) -> set:
    """Members this user blocked (their comments are hidden from this user)."""
    if not user_id:
        return set()
    return set(await db.user_blocks.distinct("blocked_id", {"blocker_id": user_id}))


async def is_blocked_by(owner_id, user_id) -> bool:
    return bool(owner_id and user_id) and await db.user_blocks.find_one(
        {"blocker_id": owner_id, "blocked_id": user_id}, {"_id": 1}) is not None


async def counts(target_type: str, ids: list) -> dict:
    if not ids:
        return {}
    rows = await db.comments.aggregate([
        {"$match": {"target_type": target_type, "target_id": {"$in": ids}, **VISIBLE}},
        {"$group": {"_id": "$target_id", "c": {"$sum": 1}}},
    ]).to_list(len(ids))
    return {r["_id"]: r["c"] for r in rows}


async def attach_counts(target_type: str, docs: list):
    c = await counts(target_type, [d["id"] for d in docs if d.get("id")])
    for d in docs:
        d["comment_count"] = c.get(d.get("id"), 0)


async def badge_metrics(user_id) -> tuple[int, int]:
    """(comments posted, hearts received on comments) for the comment badges."""
    rows = await db.comments.aggregate([
        {"$match": {"user_id": user_id, **VISIBLE}},
        {"$group": {"_id": None, "n": {"$sum": 1}, "h": {"$sum": {"$ifNull": ["$heart_count", 0]}}}},
    ]).to_list(1)
    return (rows[0]["n"], rows[0]["h"]) if rows else (0, 0)


def now_iso():
    return datetime.now(timezone.utc).isoformat()


_LINKS = {"vehicle": "/feed?focus={}&comments=1", "route": "/routes/{}", "event": "/events/{}", "landmark": "/landmarks/{}"}
_PARENTS = {"vehicle": "car_records", "route": "routes", "event": "events", "event_photo": "event_photos",
            "landmark": "landmarks"}


async def purge_comments(target_type: str, target_ids: list):
    """Deleted items take their comments along: hearts, comment/mention/host-update alerts, open reports."""
    if not target_ids:
        return
    import re
    from core.config import APP_URL
    ids = await db.comments.distinct("id", {"target_type": target_type, "target_id": {"$in": target_ids}})
    if ids:
        await db.content_reports.update_many(
            {"target_type": "comment", "target_id": {"$in": ids}, "archived": {"$ne": True}},
            {"$set": {"archived": True, "read": True, "resolved_at": datetime.now(timezone.utc).isoformat()}})
        await db.comment_hearts.delete_many({"comment_id": {"$in": ids}})
        for n in range(0, len(ids), 200):
            alt = "|".join(re.escape(c) for c in ids[n:n + 200])
            await db.notifications.delete_many({"dedupe_key": {"$regex": f"^(mention|host_update):({alt}):"}})
        await db.comments.delete_many({"id": {"$in": ids}})
    alerts = [{"dedupe_key": {"$in": [f"comments:{target_type}:{t}" for t in target_ids]}}]
    if target_type in _LINKS:  # the item is gone, so every alert linking to it is dead
        alerts.append({"link": {"$in": [base + _LINKS[target_type].format(t) for t in target_ids for base in ("", APP_URL)]}})
    await db.notifications.delete_many({"$or": alerts})


async def purge_orphan_comments():
    """Startup sweep (idempotent): comments whose vehicle, route, event or event photo no longer exists."""
    for target_type, coll in _PARENTS.items():
        targets = await db.comments.distinct("target_id", {"target_type": target_type})
        if targets:
            alive = set(await db[coll].distinct("id", {"id": {"$in": targets}}))
            await purge_comments(target_type, [t for t in targets if t not in alive])
