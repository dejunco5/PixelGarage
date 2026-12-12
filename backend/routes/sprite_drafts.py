"""Draft renders for garage vehicles: the new artwork stays private on the record
(sprite_draft) until the owner saves it; cancel/discard throws it away."""
import asyncio
import base64
import logging
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from core.db import db
from core.deps import current_user
from core.ratelimit import enforce_ai_rate
from models.schemas import SpriteRegenRequest
from services.byok import decrypt_user_key
from services.gamification import apply_badges, vehicle_trigger
from services.storage import delete_values
from routes.garage import parse_render_opts, _SPRITE_TASKS, _SPRITE_STALE_SEC, _later_background

router = APIRouter()
log = logging.getLogger("garage.drafts")

DRAFT_FIELDS = ("sprite_draft", "art_style_draft", "draft_prev", "art_style_draft_prev", "draft_status",
                "draft_stage", "draft_error", "draft_gen_id", "draft_started_at")


async def _owned(record_id: str, user: dict) -> dict:
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    return doc


async def _render_draft(doc: dict, user: dict, api_key: str, gen_id: str, ro: dict):
    from services.ai import generate_sprite, RenderCancelled, ArtworkRejected
    from services.gemini_client import ImageBillingRequired, UserKeyProblem
    from services.storage import load_bytes_mime_sync, store_value
    rid, uid = doc["id"], user["user_id"]
    style = ro.get("style") or doc.get("art_style")
    status, url, error = "failed", None, None

    async def _on_stage(name):
        res = await db.car_records.update_one({"id": rid, "user_id": uid, "draft_gen_id": gen_id},
                                              {"$set": {"draft_stage": name}})
        if res.matched_count == 0:
            raise RenderCancelled()

    try:
        loaded = await asyncio.to_thread(load_bytes_mime_sync, doc.get("original_image"))
        if loaded:
            opts = {**ro, "background": ro.get("background") or _later_background(doc), "style": style}
            sprite = await generate_sprite(base64.b64encode(loaded[0]).decode(), doc, opts.pop("background"),
                                           api_key=api_key, on_stage=_on_stage, **opts)
            if sprite and sprite.get("sprite"):
                url = await store_value(f"sprites/{uid}", sprite["sprite"])
                status = "ok"
    except RenderCancelled:
        return
    except ArtworkRejected as ar:
        error = str(ar)
    except UserKeyProblem as kp:
        status, error = "key_problem", str(kp)
    except ImageBillingRequired:
        status = "needs_billing"
        await db.users.update_one({"user_id": uid}, {"$set": {
            "sprites_billing_off": True, "sprites_checked_at": datetime.now(timezone.utc).isoformat()}})
    except Exception as e:  # noqa: BLE001 — record the failure on the draft
        log.error("Draft render failed for %s: %s", rid, e)

    fresh = await db.car_records.find_one({"id": rid, "user_id": uid, "draft_gen_id": gen_id},
                                          {"_id": 0, "draft_prev": 1, "art_style_draft_prev": 1})
    if fresh is None:  # cancelled/discarded meanwhile
        if url:
            await delete_values([url])
        return
    upd = {"draft_status": status, "draft_error": error}
    if url:
        upd.update(sprite_draft=url, art_style_draft=style)
    elif fresh.get("draft_prev"):  # failed redraw keeps the previous draft
        upd.update(sprite_draft=fresh["draft_prev"], art_style_draft=fresh.get("art_style_draft_prev"))
    res = await db.car_records.update_one(
        {"id": rid, "user_id": uid, "draft_gen_id": gen_id},
        {"$set": upd, "$unset": {"draft_gen_id": "", "draft_stage": "", "draft_started_at": "",
                                 "draft_prev": "", "art_style_draft_prev": ""}})
    if res.modified_count != 1:
        if url:
            await delete_values([url])
    elif url and fresh.get("draft_prev"):
        await delete_values([fresh["draft_prev"]])


@router.post("/garage/{record_id}/sprite/draft")
async def start_draft(record_id: str, request: Request, opts: Optional[SpriteRegenRequest] = None,
                      user: dict = Depends(current_user)):
    """Render (or redraw) a private draft; poll GET .../sprite/draft."""
    doc = await _owned(record_id, user)
    if str(doc.get("vehicle_type") or "None") == "None" or not doc.get("original_image"):
        raise HTTPException(status_code=400, detail="This scan has no vehicle photo to draw from.")
    api_key = decrypt_user_key(user)
    if not api_key:
        raise HTTPException(status_code=403, detail={
            "code": "own_key_required", "message": "Add your own Gemini API key in Settings to make sprites."})
    ro = await parse_render_opts(opts, api_key)
    await enforce_ai_rate(user["user_id"], request)
    now = datetime.now(timezone.utc)
    stale = (now - timedelta(seconds=_SPRITE_STALE_SEC)).isoformat()
    gen_id = uuid.uuid4().hex
    op = {"$set": {"draft_status": "generating", "draft_stage": "preparing", "draft_gen_id": gen_id,
                   "draft_started_at": now.isoformat()},
          "$unset": {"sprite_draft": "", "art_style_draft": "", "draft_error": ""}}
    if doc.get("sprite_draft") and doc.get("draft_status") != "generating":
        op["$set"].update(draft_prev=doc["sprite_draft"], art_style_draft_prev=doc.get("art_style_draft"))
    claimed = await db.car_records.update_one(
        {"id": record_id, "user_id": user["user_id"], "$or": [
            {"draft_status": {"$ne": "generating"}}, {"draft_started_at": {"$lt": stale}}]}, op)
    if claimed.modified_count == 1:
        task = asyncio.create_task(_render_draft(doc, dict(user), api_key, gen_id, ro))
        _SPRITE_TASKS.add(task)
        task.add_done_callback(_SPRITE_TASKS.discard)
    return {"status": "generating"}


@router.get("/garage/{record_id}/sprite/draft")
async def get_draft(record_id: str, user: dict = Depends(current_user)):
    doc = await _owned(record_id, user)
    return {"sprite_status": doc.get("draft_status"), "sprite_stage": doc.get("draft_stage"),
            "sprite_image": doc.get("sprite_draft"), "sprite_error": doc.get("draft_error"),
            "art_style": doc.get("art_style_draft")}


@router.post("/garage/{record_id}/sprite/draft/cancel")
async def cancel_draft_render(record_id: str, user: dict = Depends(current_user)):
    """Stop an in-progress draft render; any earlier draft is kept."""
    doc = await _owned(record_id, user)
    if doc.get("draft_status") != "generating":
        return {"status": "not_generating"}
    op = {"$unset": {"draft_gen_id": "", "draft_stage": "", "draft_started_at": "",
                     "draft_prev": "", "art_style_draft_prev": ""}}
    if doc.get("draft_prev"):
        op["$set"] = {"draft_status": "ok", "sprite_draft": doc["draft_prev"],
                      "art_style_draft": doc.get("art_style_draft_prev")}
    else:
        op["$unset"]["draft_status"] = ""
    await db.car_records.update_one({"id": record_id, "user_id": user["user_id"]}, op)
    return {"status": "cancelled"}


@router.post("/garage/{record_id}/sprite/draft/save")
async def save_draft(record_id: str, user: dict = Depends(current_user)):
    """Promote the draft to the vehicle's artwork."""
    doc = await _owned(record_id, user)
    draft = doc.get("sprite_draft")
    if not draft or doc.get("draft_status") == "generating":
        raise HTTPException(status_code=409, detail="There's no finished artwork to save yet.")
    style = doc.get("art_style_draft") or doc.get("art_style") or "pixel_art"
    res = await db.car_records.update_one(
        {"id": record_id, "user_id": user["user_id"], "sprite_draft": draft},
        {"$set": {"sprite_image": draft, "art_style": style, "sprite_status": "ok"},
         "$unset": {**{f: "" for f in DRAFT_FIELDS}, "sprite_error": ""}})
    if res.modified_count != 1:
        raise HTTPException(status_code=409, detail="That artwork changed. Please try again.")
    old = doc.get("sprite_image")
    if old and old != draft:
        await delete_values([old])
    from services.gamification import note_technical_look
    await note_technical_look(user["user_id"], style)
    try:
        await apply_badges(user, trigger=vehicle_trigger({**doc, "sprite_image": draft, "art_style": style}))
    except Exception as e:  # noqa: BLE001 — badge recompute must never block the save
        log.warning("apply_badges after draft save failed for %s: %s", record_id, e)
    return {"sprite_image": draft, "art_style": style}


@router.delete("/garage/{record_id}/sprite/draft")
async def discard_draft(record_id: str, user: dict = Depends(current_user)):
    """Throw away the draft (and stop any render in progress)."""
    doc = await _owned(record_id, user)
    await db.car_records.update_one({"id": record_id, "user_id": user["user_id"]},
                                    {"$unset": {f: "" for f in DRAFT_FIELDS}})
    await delete_values([doc.get("sprite_draft"), doc.get("draft_prev")])
    return {"status": "discarded"}
