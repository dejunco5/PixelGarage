from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, EmailStr

from core.db import db
from core.config import BOOTSTRAP_ADMIN_EMAIL
from core.deps import require_admin
from services.users import user_is_admin, user_is_pro

router = APIRouter()


class AdminEmailRequest(BaseModel):
    email: EmailStr


def _user_row(u: dict) -> dict:
    return {
        "user_id": u.get("user_id"),
        "email": u.get("email"),
        "name": u.get("name"),
        "picture": u.get("picture"),
        "auth_provider": u.get("auth_provider"),
        "is_admin": user_is_admin(u),
        "is_pro": user_is_pro(u),
        "is_guest": bool(u.get("is_guest")),
        "is_bootstrap": (u.get("email") or "").lower().strip() == BOOTSTRAP_ADMIN_EMAIL,
        "created_at": u.get("created_at"),
    }


@router.get("/admin/users")
async def list_users(search: str = "", limit: int = 50, _: dict = Depends(require_admin)):
    q = {"is_guest": {"$ne": True}}
    s = (search or "").strip()
    if s:
        q["$or"] = [
            {"email": {"$regex": s, "$options": "i"}},
            {"name": {"$regex": s, "$options": "i"}},
        ]
    limit = max(1, min(limit, 200))
    docs = await db.users.find(q, {"_id": 0, "password_hash": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    return {"users": [_user_row(u) for u in docs]}


@router.post("/admin/users/grant")
async def grant_admin(req: AdminEmailRequest, _: dict = Depends(require_admin)):
    email = str(req.email).lower().strip()
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")
    if user.get("is_guest"):
        raise HTTPException(status_code=400, detail="Cannot grant admin to a demo/guest account.")
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"is_admin": True}})
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return _user_row(fresh)


@router.post("/admin/users/revoke")
async def revoke_admin(req: AdminEmailRequest, _: dict = Depends(require_admin)):
    email = str(req.email).lower().strip()
    if BOOTSTRAP_ADMIN_EMAIL and email == BOOTSTRAP_ADMIN_EMAIL:
        raise HTTPException(status_code=400, detail="The bootstrap admin cannot be revoked.")
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that email.")
    # Revoke admin AND the auto-granted Pro. A genuine paid subscription (pro_until)
    # is preserved because is_pro falls back to pro_until once is_admin is false.
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"is_admin": False}})
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return _user_row(fresh)


@router.get("/admin/counts")
async def admin_counts(_: dict = Depends(require_admin)):
    dmca = await db.dmca_requests.count_documents({"read": False})
    contact = await db.support_requests.count_documents({"read": False})
    return {"dmca": dmca, "contact": contact, "total": dmca + contact}


@router.get("/admin/dmca")
async def list_dmca(_: dict = Depends(require_admin)):
    docs = await db.dmca_requests.find({}, {"_id": 0}).sort("created_at", -1).limit(200).to_list(200)
    await db.dmca_requests.update_many({"read": False}, {"$set": {"read": True}})
    return {"requests": docs}


@router.get("/admin/contact")
async def list_contact(_: dict = Depends(require_admin)):
    docs = await db.support_requests.find({}, {"_id": 0}).sort("created_at", -1).limit(200).to_list(200)
    await db.support_requests.update_many({"read": False}, {"$set": {"read": True}})
    return {"messages": docs}
