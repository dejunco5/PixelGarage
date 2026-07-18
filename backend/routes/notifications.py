from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Depends

from core.db import db
from core.deps import current_user
from services.notifications import notify_spotlight

router = APIRouter()


def _public(doc):
    doc.pop("_id", None)
    doc.pop("dedupe_key", None)
    return doc


@router.get("/notifications")
async def list_notifications(
    limit: int = 20, offset: int = 0, type: str = "", user: dict = Depends(current_user)
):
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    uid = user["user_id"]
    q = {"user_id": uid}
    types = [t.strip() for t in (type or "").split(",") if t.strip()]
    if types:
        q["type"] = {"$in": types}
    docs = await db.notifications.find(q).sort("created_at", -1).skip(offset).limit(limit).to_list(limit)
    total = await db.notifications.count_documents(q)
    unread = await db.notifications.count_documents({"user_id": uid, "read": False})
    return {"items": [_public(d) for d in docs], "unread": unread, "total": total}


@router.get("/notifications/count")
async def notifications_count(user: dict = Depends(current_user)):
    uid = user["user_id"]
    unread = await db.notifications.count_documents({"user_id": uid, "read": False})
    rows = await db.notifications.aggregate([
        {"$match": {"user_id": uid, "read": False}},
        {"$group": {"_id": "$type", "c": {"$sum": 1}}},
    ]).to_list(50)
    by_type = {r["_id"]: r["c"] for r in rows if r["_id"]}
    return {"unread": unread, "by_type": by_type}


@router.post("/notifications/{notif_id}/read")
async def mark_read(notif_id: str, user: dict = Depends(current_user)):
    res = await db.notifications.update_one(
        {"id": notif_id, "user_id": user["user_id"]}, {"$set": {"read": True}}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"ok": True}


@router.post("/notifications/{notif_id}/unread")
async def mark_unread(notif_id: str, user: dict = Depends(current_user)):
    res = await db.notifications.update_one(
        {"id": notif_id, "user_id": user["user_id"]}, {"$set": {"read": False}}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"ok": True}


@router.post("/notifications/read-all")
async def mark_all_read(user: dict = Depends(current_user)):
    await db.notifications.update_many(
        {"user_id": user["user_id"], "read": False}, {"$set": {"read": True}}
    )
    return {"ok": True}


@router.delete("/notifications/{notif_id}")
async def delete_one(notif_id: str, user: dict = Depends(current_user)):
    res = await db.notifications.delete_one({"id": notif_id, "user_id": user["user_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"ok": True}


@router.delete("/notifications")
async def clear_all(user: dict = Depends(current_user)):
    await db.notifications.delete_many({"user_id": user["user_id"]})
    return {"ok": True}


class SpotlightNotify(BaseModel):
    id: str
    kind: str  # "rarest" | "loved"


@router.post("/notifications/spotlight")
async def create_spotlight_notification(req: SpotlightNotify, user: dict = Depends(current_user)):
    """Client-triggered when it detects one of the user's vehicles entering a
    community spotlight. Server re-verifies against the current spotlight sets."""
    from routes.community import _rarest_rows, _top_hearts_items

    kind = req.kind if req.kind in ("rarest", "loved") else None
    if not kind:
        raise HTTPException(status_code=400, detail="Invalid kind")

    doc = await db.car_records.find_one(
        {"id": req.id, "user_id": user["user_id"], "collected": {"$ne": False}},
        {"_id": 0, "id": 1, "make": 1, "model": 1},
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    if kind == "rarest":
        valid = req.id in {r["id"] for r in await _rarest_rows(6)}
    else:
        valid = req.id in {it["id"] for it in await _top_hearts_items(6) if it["kind"] == "vehicle"}
    if not valid:
        return {"ok": False}

    await notify_spotlight(user["user_id"], kind, doc.get("make"), doc.get("model"), req.id)
    return {"ok": True}
