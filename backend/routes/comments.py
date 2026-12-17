import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from core.db import db
from core.deps import current_user, optional_user, require_admin
from services.comments import (VISIBLE, resolve_target, blocked_ids, is_blocked_by, now_iso)
from services.users import user_is_admin

router = APIRouter()

MAX_LEN = 500
EDIT_WINDOW = timedelta(minutes=15)
PER_MINUTE, PER_DAY = 10, 200
TargetType = Literal["vehicle", "route", "event", "event_photo", "landmark"]


class CommentCreate(BaseModel):
    target_type: TargetType
    target_id: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=MAX_LEN)
    mentions: List[str] = Field(default_factory=list, max_length=5)
    host_update: bool = False


class CommentEdit(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_LEN)
    mentions: List[str] = Field(default_factory=list, max_length=5)


def _out(c, viewer, target, hearted):
    uid = viewer.get("user_id")
    mine = c["user_id"] == uid
    created = datetime.fromisoformat(c["created_at"])
    return {
        **{k: c.get(k) for k in ("id", "target_type", "target_id", "user_id", "user_name", "user_picture",
                                 "user_avatar_frame", "text", "mentions", "created_at", "edited_at", "pinned")},
        "heart_count": c.get("heart_count") or 0,
        "my_heart": c["id"] in hearted,
        "is_owner": c["user_id"] in target["owners"] and c["user_id"] == target["owner_id"],
        "can_edit": mine and datetime.now(timezone.utc) - created < EDIT_WINDOW,
        "can_delete": mine or uid in target["owners"] or user_is_admin(viewer),
    }


async def _clean_mentions(ids, author_id):
    ids = [i for i in dict.fromkeys(ids) if i and i != author_id][:5]
    if not ids:
        return []
    rows = await db.users.find({"user_id": {"$in": ids}, "is_guest": {"$ne": True}},
                               {"_id": 0, "user_id": 1, "name": 1}).to_list(5)
    return [{"user_id": r["user_id"], "name": r.get("name") or "member"} for r in rows]


async def _moderate(text):
    from services.ai import moderate_user_text, moderation_error, MODERATION_UNAVAILABLE_MSG
    ok, reason = await moderate_user_text(text, "That comment isn't allowed. Please edit it and try again.")
    if not ok:
        raise moderation_error("text", reason, "moderation_unavailable" if reason == MODERATION_UNAVAILABLE_MSG else "moderation_rejected")


@router.get("/comments")
async def list_comments(target_type: TargetType, target_id: str, user: dict = Depends(optional_user)):
    target = await resolve_target(target_type, target_id, user)
    hide = await blocked_ids(user.get("user_id"))
    docs = await db.comments.find({"target_type": target_type, "target_id": target_id, **VISIBLE,
                                   "user_id": {"$nin": list(hide)}}, {"_id": 0}).sort("created_at", -1).to_list(500)
    uid = user.get("user_id")
    hearted = set(await db.comment_hearts.distinct("comment_id", {"user_id": uid, "comment_id": {"$in": [d["id"] for d in docs]}})) if uid else set()
    can = bool(uid) and not user.get("is_guest") and not await is_blocked_by(target["owner_id"], uid)
    return {
        "comments": [_out(d, user, target, hearted) for d in docs],
        "can_comment": can,
        "can_host_update": target_type == "event" and uid == target["owner_id"],
    }


@router.post("/comments")
async def add_comment(req: CommentCreate, user: dict = Depends(current_user)):
    if user.get("is_guest"):
        raise HTTPException(status_code=403, detail="Sign up to join the conversation.")
    target = await resolve_target(req.target_type, req.target_id, user)
    if await is_blocked_by(target["owner_id"], user["user_id"]):
        raise HTTPException(status_code=403, detail="You can't comment here.")
    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Write something first.")
    now = datetime.now(timezone.utc)
    mine = {"user_id": user["user_id"]}
    if await db.comments.count_documents({**mine, "created_at": {"$gte": (now - timedelta(minutes=1)).isoformat()}}) >= PER_MINUTE \
            or await db.comments.count_documents({**mine, "created_at": {"$gte": (now - timedelta(days=1)).isoformat()}}) >= PER_DAY:
        raise HTTPException(status_code=429, detail="You're commenting a bit fast — please wait a moment.")
    if await db.comments.find_one({**mine, "target_type": req.target_type, "target_id": req.target_id, "text": text, **VISIBLE,
                                   "created_at": {"$gte": (now - timedelta(minutes=10)).isoformat()}}, {"_id": 1}):
        raise HTTPException(status_code=400, detail="You just posted that.")
    await _moderate(text)
    host_update = req.host_update and req.target_type == "event" and user["user_id"] == target["owner_id"]
    doc = {
        "id": f"cmt_{uuid.uuid4().hex[:12]}", "target_type": req.target_type, "target_id": req.target_id,
        "user_id": user["user_id"], "user_name": user.get("name") or "A driver", "user_picture": user.get("picture"),
        "user_avatar_frame": user.get("avatar_frame"), "text": text,
        "mentions": await _clean_mentions(req.mentions, user["user_id"]),
        "heart_count": 0, "created_at": now.isoformat(), "edited_at": None, "pinned": host_update, "status": "visible",
    }
    if host_update:
        await db.comments.update_many({"target_type": "event", "target_id": req.target_id, "pinned": True}, {"$set": {"pinned": False}})
    await db.comments.insert_one(dict(doc))
    from services.notifications import notify_comment, notify_mentions, notify_host_update
    from services.gamification import apply_badges
    await notify_comment(req.target_type, req.target_id, target, user["user_id"], doc["user_name"], text)
    await notify_mentions([m["user_id"] for m in doc["mentions"]], doc["id"], target, user["user_id"], doc["user_name"])
    if host_update:
        await notify_host_update(target["event"], doc["id"], text)
    _, new_badges, _lvl = await apply_badges(user)
    return {**_out(doc, user, target, set()), "new_badges": new_badges}


async def _own_comment(comment_id):
    c = await db.comments.find_one({"id": comment_id, **VISIBLE}, {"_id": 0})
    if not c:
        raise HTTPException(status_code=404, detail="Comment not found.")
    return c


@router.patch("/comments/{comment_id}")
async def edit_comment(comment_id: str, req: CommentEdit, user: dict = Depends(current_user)):
    c = await _own_comment(comment_id)
    if c["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="You can only edit your own comments.")
    if datetime.now(timezone.utc) - datetime.fromisoformat(c["created_at"]) >= EDIT_WINDOW:
        raise HTTPException(status_code=400, detail="Comments can only be edited for 15 minutes.")
    text = req.text.strip()
    await _moderate(text)
    target = await resolve_target(c["target_type"], c["target_id"], user)
    old = {m["user_id"] for m in c.get("mentions") or []}
    mentions = await _clean_mentions(req.mentions, user["user_id"])
    await db.comments.update_one({"id": comment_id}, {"$set": {"text": text, "mentions": mentions, "edited_at": now_iso()}})
    from services.notifications import notify_mentions
    await notify_mentions([m["user_id"] for m in mentions if m["user_id"] not in old], comment_id, target, user["user_id"], c["user_name"])
    c.update(text=text, mentions=mentions, edited_at=now_iso())
    return _out(c, user, target, set())


@router.delete("/comments/{comment_id}")
async def remove_comment(comment_id: str, user: dict = Depends(current_user)):
    c = await _own_comment(comment_id)
    target = await resolve_target(c["target_type"], c["target_id"], user)
    if c["user_id"] != user["user_id"] and user["user_id"] not in target["owners"] and not user_is_admin(user):
        raise HTTPException(status_code=403, detail="You can't remove this comment.")
    # Soft removal: kept for moderation history, hidden everywhere.
    await db.comments.update_one({"id": comment_id}, {"$set": {"status": "removed", "removed_by": user["user_id"],
                                                               "removed_at": now_iso(), "pinned": False}})
    await db.content_reports.update_many({"target_type": "comment", "target_id": comment_id, "archived": {"$ne": True}},
                                         {"$set": {"archived": True, "read": True, "resolved_at": now_iso()}})
    # Withdraw this comment's own alerts (mentions, host update) from other members' lists.
    await db.notifications.delete_many({"dedupe_key": {"$regex": f"^(mention|host_update):{re.escape(comment_id)}:"}})
    return {"removed": True}


@router.post("/comments/{comment_id}/heart")
async def heart_comment(comment_id: str, user: dict = Depends(current_user)):
    c = await _own_comment(comment_id)
    await resolve_target(c["target_type"], c["target_id"], user)
    if user.get("is_guest"):
        raise HTTPException(status_code=403, detail="Sign up to heart comments.")
    if c["user_id"] == user["user_id"]:
        raise HTTPException(status_code=403, detail="You can't heart your own comment.")
    res = await db.comment_hearts.delete_one({"comment_id": comment_id, "user_id": user["user_id"]})
    if not res.deleted_count:
        try:
            await db.comment_hearts.insert_one({"comment_id": comment_id, "user_id": user["user_id"], "created_at": now_iso()})
        except Exception:  # concurrent double-tap
            pass
    n = await db.comment_hearts.count_documents({"comment_id": comment_id})
    await db.comments.update_one({"id": comment_id}, {"$set": {"heart_count": n}})
    author = await db.users.find_one({"user_id": c["user_id"]}, {"_id": 0})
    if author:
        from services.gamification import apply_badges
        await apply_badges(author)  # Community Voice counts hearts received
    return {"my_heart": not res.deleted_count, "heart_count": n}


@router.post("/comments/{comment_id}/pin")
async def pin_comment(comment_id: str, pinned: bool = True, user: dict = Depends(current_user)):
    c = await _own_comment(comment_id)
    if c["target_type"] != "event":
        raise HTTPException(status_code=400, detail="Only event comments can be pinned.")
    target = await resolve_target("event", c["target_id"], user)
    if user["user_id"] != target["owner_id"]:
        raise HTTPException(status_code=403, detail="Only the host can pin a host update.")
    if pinned and c["user_id"] != user["user_id"]:
        raise HTTPException(status_code=400, detail="Only your own comment can be a host update.")
    await db.comments.update_many({"target_type": "event", "target_id": c["target_id"], "pinned": True}, {"$set": {"pinned": False}})
    if pinned:
        await db.comments.update_one({"id": comment_id}, {"$set": {"pinned": True}})
        from services.notifications import notify_host_update
        await notify_host_update(target["event"], comment_id, c["text"])
    return {"pinned": pinned}


@router.get("/comments/mention-suggestions")
async def mention_suggestions(target_type: TargetType, target_id: str, q: str = Query("", max_length=40),
                              user: dict = Depends(current_user)):
    """People you can @mention: the item's owner, people in this thread, and people you follow or who follow you."""
    target = await resolve_target(target_type, target_id, user)
    ids = {target["owner_id"]}
    ids |= set(await db.comments.distinct("user_id", {"target_type": target_type, "target_id": target_id, **VISIBLE}))
    ids |= set(await db.follows.distinct("following_id", {"follower_id": user["user_id"]}))
    ids |= set(await db.follows.distinct("follower_id", {"following_id": user["user_id"]}))
    ids.discard(user["user_id"])
    ids.discard(None)
    blocked = set(await db.user_blocks.distinct("blocked_id", {"blocker_id": user["user_id"]}))
    blocked |= set(await db.user_blocks.distinct("blocker_id", {"blocked_id": user["user_id"]}))
    ids -= blocked
    f = {"user_id": {"$in": list(ids)}, "is_guest": {"$ne": True}}
    if q.strip():
        f["name"] = {"$regex": "^" + re.escape(q.strip()), "$options": "i"}
    rows = await db.users.find(f, {"_id": 0, "user_id": 1, "name": 1, "picture": 1, "avatar_frame": 1}).limit(5).to_list(5)
    return [r for r in rows if r.get("name")]


@router.post("/users/{user_id}/block")
async def block_user(user_id: str, user: dict = Depends(current_user)):
    if user_id == user["user_id"]:
        raise HTTPException(status_code=400, detail="You can't block yourself.")
    if not await db.users.find_one({"user_id": user_id}, {"_id": 1}):
        raise HTTPException(status_code=404, detail="Member not found.")
    await db.user_blocks.update_one({"blocker_id": user["user_id"], "blocked_id": user_id},
                                    {"$setOnInsert": {"created_at": now_iso()}}, upsert=True)
    return {"blocked": True}


@router.delete("/users/{user_id}/block")
async def unblock_user(user_id: str, user: dict = Depends(current_user)):
    await db.user_blocks.delete_one({"blocker_id": user["user_id"], "blocked_id": user_id})
    return {"blocked": False}


@router.get("/me/blocks")
async def my_blocks(user: dict = Depends(current_user)):
    ids = await db.user_blocks.distinct("blocked_id", {"blocker_id": user["user_id"]})
    rows = await db.users.find({"user_id": {"$in": ids}}, {"_id": 0, "user_id": 1, "name": 1, "picture": 1}).to_list(500)
    return rows


@router.get("/admin/comments/recent")
async def admin_recent_comments(_: dict = Depends(require_admin)):
    return await db.comments.find(VISIBLE, {"_id": 0}).sort("created_at", -1).limit(100).to_list(100)



@router.get("/community/activity")
async def community_activity(user: dict = Depends(optional_user)):
    """This week's most discussed public posts and most-loved event photo."""
    from core.feeds import known_filter
    since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    rows = await db.comments.aggregate([
        {"$match": {"created_at": {"$gte": since}, **VISIBLE, "target_type": {"$in": ["vehicle", "route", "event"]}}},
        {"$group": {"_id": {"t": "$target_type", "id": "$target_id"}, "n": {"$sum": 1}}},
        {"$sort": {"n": -1}}, {"$limit": 25},
    ]).to_list(25)
    discussed = []
    for r in rows:
        t, tid = r["_id"]["t"], r["_id"]["id"]
        if t == "vehicle":
            d = await db.car_records.find_one({**known_filter(user), "id": tid},
                                              {"_id": 0, "make": 1, "model": 1, "sprite_image": 1, "original_image": 1})
            item = d and {"label": f"{d.get('make', '')} {d.get('model', '')}".strip(), "make": d.get("make"), "model": d.get("model"),
                          "image": d.get("sprite_image") or d.get("original_image")}
        elif t == "route":
            from core.feeds import route_filter
            d = await db.routes.find_one(route_filter(user, {"id": tid, "visibility": "public"}), {"_id": 0, "name": 1, "path": 1})
            item = d and {"label": d.get("name") or "Route", "path": d.get("path")}
        else:
            d = await db.events.find_one({"id": tid, "visibility": {"$ne": "private"}, "status": {"$ne": "hidden"},
                                          "owner_locked": {"$ne": True}}, {"_id": 0, "title": 1, "cover_image": 1})
            item = d and {"label": d.get("title") or "Event", "image": d.get("cover_image")}
        if item:
            discussed.append({"kind": t, "id": tid, "comments": r["n"], **item})
        if len(discussed) == 5:
            break
    top_photo = None
    # Photos loved this week, ranked by their total hearts.
    active = await db.event_photo_hearts.distinct("photo_id", {"created_at": {"$gte": since}})
    ranked = await db.event_photos.find({"id": {"$in": active}}, {"_id": 0}).sort(
        [("heart_count", -1), ("created_at", -1)]).limit(10).to_list(10)
    for p in ranked:
        h = {"n": p.get("heart_count") or 0}
        ev = await db.events.find_one({"id": p["event_id"], "visibility": {"$ne": "private"}, "status": {"$ne": "hidden"},
                                             "owner_locked": {"$ne": True}}, {"_id": 0, "id": 1, "title": 1})
        if ev:
            top_photo = {"id": p["id"], "image": p["image"], "user_name": p.get("user_name"), "event_id": ev["id"],
                         "event_title": ev.get("title"), "hearts_this_week": h["n"], "heart_count": p.get("heart_count") or h["n"]}
            break
    return {"most_discussed": discussed, "top_photo": top_photo}
