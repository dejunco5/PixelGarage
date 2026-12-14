"""Attendee photos on events: checked-in members (and the host) add up to 10 photos
each, from check-in until 7 days after the event. Photos follow the event's own
visibility (anyone who can open the event sees them)."""
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from core.db import db
from core.deps import current_user, optional_user
from services.users import user_is_admin

router = APIRouter()

MAX_PER_MEMBER = 10
UPLOAD_GRACE = timedelta(days=7)


class PhotoUpload(BaseModel):
    image: str = Field(min_length=20)


def _duration(ev):
    from routes.events import _dt, LIVE_WINDOW
    s, e = _dt(ev.get("start_at")), _dt(ev.get("end_at"))
    return (e - s) if s and e and e > s else LIVE_WINDOW


async def can_add_photos(ev: dict, user_id) -> bool:
    """Host always; attendees who checked in, until 7 days after that occurrence ends."""
    if not user_id or ev.get("status") == "hidden" or ev.get("owner_locked"):
        return False
    if ev.get("creator_id") == user_id:
        return True
    since = (datetime.now(timezone.utc) - UPLOAD_GRACE - _duration(ev)).isoformat()
    return await db.event_checkins.find_one(
        {"event_id": ev["id"], "user_id": user_id, "checked_in_at": {"$gte": since}}, {"_id": 1}
    ) is not None


async def _viewable_event(event_id: str, user: dict) -> dict:
    ev = await db.events.find_one({"id": event_id}, {"_id": 0})
    viewer = user.get("user_id")
    if not ev or ((ev.get("status") == "hidden" or ev.get("owner_locked"))
                  and not (user_is_admin(user) or ev.get("creator_id") == viewer)):
        raise HTTPException(status_code=404, detail="Event not found.")
    return ev


@router.get("/events/{event_id}/photos")
async def list_photos(event_id: str, user: dict = Depends(optional_user)):
    ev = await _viewable_event(event_id, user)
    photos = await db.event_photos.find({"event_id": event_id}, {"_id": 0}).sort(
        [("heart_count", -1), ("created_at", -1)]).to_list(500)
    uid = user.get("user_id")
    hearted = set(await db.event_photo_hearts.distinct(
        "photo_id", {"user_id": uid, "photo_id": {"$in": [p["id"] for p in photos]}})) if uid else set()
    for p in photos:
        p["heart_count"] = p.get("heart_count") or 0
        p["my_heart"] = p["id"] in hearted
    mine = sum(1 for p in photos if p["user_id"] == uid)
    allowed = await can_add_photos(ev, uid) and not user.get("is_guest")
    return {"photos": photos, "can_add": allowed, "remaining": max(0, MAX_PER_MEMBER - mine) if allowed else 0}


@router.post("/events/{event_id}/photos")
async def add_photo(event_id: str, req: PhotoUpload, user: dict = Depends(current_user)):
    ev = await _viewable_event(event_id, user)
    if user.get("is_guest") or not await can_add_photos(ev, user["user_id"]):
        raise HTTPException(status_code=403, detail="Only members who checked in can add photos, up to 7 days after the event.")
    if await db.event_photos.count_documents({"event_id": event_id, "user_id": user["user_id"]}) >= MAX_PER_MEMBER:
        raise HTTPException(status_code=400, detail=f"You've added the maximum of {MAX_PER_MEMBER} photos to this event.")
    if not req.image.startswith("data:"):
        raise HTTPException(status_code=400, detail="Invalid photo.")
    from services.images import validate_image
    from services.ai import moderate_image_or_raise
    from services.storage import store_value
    validate_image(req.image, "photo")
    await moderate_image_or_raise(req.image, "photo")
    doc = {
        "id": f"evp_{uuid.uuid4().hex[:12]}",
        "event_id": event_id,
        "user_id": user["user_id"],
        "user_name": user.get("name") or "A driver",
        "user_picture": user.get("picture"),
        "user_avatar_frame": user.get("avatar_frame"),
        "image": await store_value(f"events/{user['user_id']}", req.image),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.event_photos.insert_one(dict(doc))
    from services.notifications import notify_event_photos
    from services.gamification import apply_badges, event_trigger
    await notify_event_photos(event_id, user["user_id"])
    _, new_badges, _lvl = await apply_badges(user, trigger=event_trigger(ev))
    return {**doc, "new_badges": new_badges}


@router.post("/event-photos/{photo_id}/heart")
async def toggle_heart(photo_id: str, user: dict = Depends(current_user)):
    p = await db.event_photos.find_one({"id": photo_id}, {"_id": 0, "user_id": 1, "event_id": 1})
    if not p:
        raise HTTPException(status_code=404, detail="Photo not found.")
    await _viewable_event(p["event_id"], user)
    if user.get("is_guest"):
        raise HTTPException(status_code=403, detail="Sign in to heart photos.")
    if p["user_id"] == user["user_id"]:
        raise HTTPException(status_code=403, detail="You can't heart your own photo.")
    res = await db.event_photo_hearts.delete_one({"photo_id": photo_id, "user_id": user["user_id"]})
    if res.deleted_count:
        mine = False
    else:
        try:
            await db.event_photo_hearts.insert_one({"photo_id": photo_id, "user_id": user["user_id"],
                                                    "created_at": datetime.now(timezone.utc).isoformat()})
        except Exception:  # a concurrent double-tap already added it
            pass
        mine = True
    count = await db.event_photo_hearts.count_documents({"photo_id": photo_id})
    await db.event_photos.update_one({"id": photo_id}, {"$set": {"heart_count": count}})
    return {"my_heart": mine, "heart_count": count}


async def recap_photos(event_id: str, limit: int = 4):
    """Best-loved photos for a past event's card strip."""
    return await db.event_photos.find({"event_id": event_id}, {"_id": 0, "id": 1, "image": 1}).sort(
        [("heart_count", -1), ("created_at", -1)]).limit(limit).to_list(limit)


@router.delete("/event-photos/{photo_id}")
async def delete_photo(photo_id: str, user: dict = Depends(current_user)):
    p = await db.event_photos.find_one({"id": photo_id}, {"_id": 0})
    if not p:
        raise HTTPException(status_code=404, detail="Photo not found.")
    ev = await db.events.find_one({"id": p["event_id"]}, {"_id": 0, "creator_id": 1}) or {}
    if user["user_id"] not in (p["user_id"], ev.get("creator_id")) and not user_is_admin(user):
        raise HTTPException(status_code=403, detail="You can't remove this photo.")
    await db.event_photos.delete_one({"id": photo_id})
    await db.event_photo_hearts.delete_many({"photo_id": photo_id})
    await db.content_reports.delete_many({"target_type": "event_photo", "target_id": photo_id})
    from services.comments import purge_comments
    await purge_comments("event_photo", [photo_id])
    from services.storage import delete_values
    await delete_values([p.get("image")])
    return {"deleted": True}


async def purge_event_photos(event_id: str):
    """Remove every photo (and its file) when the event itself is deleted."""
    photos = await db.event_photos.find({"event_id": event_id}, {"_id": 0, "id": 1, "image": 1}).to_list(5000)
    if not photos:
        return
    await db.event_photos.delete_many({"event_id": event_id})
    await db.event_photo_hearts.delete_many({"photo_id": {"$in": [p["id"] for p in photos]}})
    await db.content_reports.delete_many({"target_type": "event_photo", "target_id": {"$in": [p["id"] for p in photos]}})
    from services.comments import purge_comments
    await purge_comments("event_photo", [p["id"] for p in photos])
    from services.storage import delete_values
    await delete_values([p.get("image") for p in photos])
