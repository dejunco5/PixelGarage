"""Confirm-before-apply email changes: the new address must click a link before
the account email changes; the old address is notified and can cancel."""
import secrets
from datetime import datetime, timezone, timedelta

from fastapi import HTTPException

import auth as auth_mod
from core.config import APP_URL, BOOTSTRAP_ADMIN_EMAIL
from core.db import db
from services.email import (
    send_email_change_confirm, send_email_change_notice, send_email_changed_notice,
)

CHANGE_HOURS = 24
RESEND_COOLDOWN_SEC = 60


def _aware(v):
    if isinstance(v, str):
        v = datetime.fromisoformat(v)
    if v is not None and v.tzinfo is None:
        v = v.replace(tzinfo=timezone.utc)
    return v


async def _send(user: dict, rec: dict, notify_old: bool):
    raw, raw_cancel = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    fields = {"token_hash": auth_mod.hash_token(raw), "sent_at": datetime.now(timezone.utc).isoformat()}
    if notify_old:
        # Resends keep the original cancel link valid, since the old address only ever gets one notice.
        fields["cancel_hash"] = auth_mod.hash_token(raw_cancel)
    await db.email_changes.update_one({"id": rec["id"]}, {"$set": fields})
    base = APP_URL.rstrip("/")
    name = user.get("name") or ""
    await send_email_change_confirm(rec["new_email"], name, f"{base}/confirm-email-change?token={raw}")
    if notify_old and user.get("email"):
        await send_email_change_notice(user["email"], name, rec["new_email"],
                                       f"{base}/confirm-email-change?cancel={raw_cancel}")


async def start_email_change(user: dict, new_email: str):
    now = datetime.now(timezone.utc)
    await db.email_changes.delete_many({"user_id": user["user_id"]})
    rec = {
        "id": secrets.token_hex(12), "user_id": user["user_id"], "new_email": new_email,
        "old_email": user.get("email"), "created_at": now.isoformat(),
        "expires_at": (now + timedelta(hours=CHANGE_HOURS)).isoformat(),
    }
    await db.email_changes.insert_one(rec)
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"pending_email": new_email}})
    await _send(user, rec, notify_old=True)


async def resend_email_change(user: dict):
    rec = await db.email_changes.find_one({"user_id": user["user_id"]}, {"_id": 0})
    if not rec:
        raise HTTPException(status_code=404, detail="There's no pending email change.")
    sent = _aware(rec.get("sent_at"))
    if sent and (datetime.now(timezone.utc) - sent).total_seconds() < RESEND_COOLDOWN_SEC:
        raise HTTPException(status_code=429, detail="Please wait a minute before resending.")
    await _send(user, rec, notify_old=False)


async def cancel_for_user(user_id: str):
    await db.email_changes.delete_many({"user_id": user_id})
    await db.users.update_one({"user_id": user_id}, {"$unset": {"pending_email": ""}})


async def cancel_by_token(raw: str):
    rec = await db.email_changes.find_one({"cancel_hash": auth_mod.hash_token(raw)}, {"_id": 0})
    if not rec:
        raise HTTPException(status_code=400, detail="This link is invalid, expired, or the change was already cancelled.")
    await cancel_for_user(rec["user_id"])


async def confirm_email_change(raw: str) -> dict:
    # Atomic single-use claim: a cancel (which deletes the row) and a confirm can never both win.
    rec = await db.email_changes.find_one_and_delete({"token_hash": auth_mod.hash_token(raw)}, {"_id": 0})
    if not rec:
        raise HTTPException(status_code=400, detail="This confirmation link is invalid or has already been used.")
    if _aware(rec.get("expires_at")) < datetime.now(timezone.utc):
        await cancel_for_user(rec["user_id"])
        raise HTTPException(status_code=400, detail="This confirmation link has expired. Request the change again in your profile.")
    new_email = rec["new_email"]
    taken = await db.users.find_one({"email": new_email, "user_id": {"$ne": rec["user_id"]}}, {"_id": 1})
    if taken or new_email == BOOTSTRAP_ADMIN_EMAIL:
        await cancel_for_user(rec["user_id"])
        raise HTTPException(status_code=409, detail="That email is already in use by another account.")
    from services.users import SAFE_USER_PROJECTION
    user = await db.users.find_one({"user_id": rec["user_id"]}, SAFE_USER_PROJECTION)
    if not user or user.get("is_locked"):
        await cancel_for_user(rec["user_id"])
        raise HTTPException(status_code=403, detail="This account is unavailable.")
    old_email = user.get("email")
    await db.users.update_one(
        {"user_id": rec["user_id"]},
        {"$set": {"email": new_email, "email_verified": True}, "$unset": {"pending_email": ""}},
    )
    await db.email_changes.delete_many({"user_id": rec["user_id"]})
    await db.password_resets.delete_many({"user_id": rec["user_id"]})
    if old_email and old_email != new_email:
        await send_email_changed_notice(old_email, user.get("name") or "", new_email)
    return {"ok": True, "email": new_email}
