from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from core.db import db
from core.deps import current_user
from services.notifications import notify_follow

router = APIRouter()


async def _hydrate(ids, viewer_id):
    if not ids:
        return []
    users = await db.users.find(
        {"user_id": {"$in": ids}, "is_guest": {"$ne": True}},
        {"_id": 0, "user_id": 1, "name": 1, "picture": 1},
    ).to_list(len(ids))
    by_id = {u["user_id"]: u for u in users}
    mine = await db.follows.find(
        {"follower_id": viewer_id, "following_id": {"$in": ids}},
        {"_id": 0, "following_id": 1},
    ).to_list(len(ids))
    my_set = {m["following_id"] for m in mine}
    out = []
    for i in ids:  # preserve original (recency) order
        u = by_id.get(i)
        if not u:
            continue
        out.append({
            "user_id": i,
            "name": u.get("name") or "Driver",
            "picture": u.get("picture"),
            "is_following": i in my_set,
            "is_me": i == viewer_id,
        })
    return out


@router.post("/users/{user_id}/follow")
async def follow_user(user_id: str, user: dict = Depends(current_user)):
    me = user["user_id"]
    if user_id == me:
        raise HTTPException(status_code=400, detail="You can't follow yourself")
    target = await db.users.find_one(
        {"user_id": user_id}, {"_id": 0, "user_id": 1, "is_guest": 1}
    )
    if not target or target.get("is_guest"):
        raise HTTPException(status_code=404, detail="Driver not found")
    now = datetime.now(timezone.utc).isoformat()
    res = await db.follows.update_one(
        {"follower_id": me, "following_id": user_id},
        {"$setOnInsert": {"follower_id": me, "following_id": user_id, "created_at": now}},
        upsert=True,
    )
    if res.upserted_id is not None:
        await notify_follow(user_id, me)
    return {"ok": True, "following": True}


@router.post("/users/{user_id}/unfollow")
async def unfollow_user(user_id: str, user: dict = Depends(current_user)):
    await db.follows.delete_one(
        {"follower_id": user["user_id"], "following_id": user_id}
    )
    return {"ok": True, "following": False}


@router.get("/users/{user_id}/followers")
async def list_followers(user_id: str, user: dict = Depends(current_user)):
    rows = await db.follows.find(
        {"following_id": user_id}, {"_id": 0, "follower_id": 1}
    ).sort("created_at", -1).to_list(1000)
    return await _hydrate([r["follower_id"] for r in rows], user["user_id"])


@router.get("/users/{user_id}/following")
async def list_following(user_id: str, user: dict = Depends(current_user)):
    rows = await db.follows.find(
        {"follower_id": user_id}, {"_id": 0, "following_id": 1}
    ).sort("created_at", -1).to_list(1000)
    return await _hydrate([r["following_id"] for r in rows], user["user_id"])
