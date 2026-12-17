from typing import List, Optional
import logging
import re
import base64
import uuid

from fastapi import APIRouter, HTTPException, Depends, Query, Request

from core.db import db
from core.deps import current_user
from core.filters import DERIVED_SET, make_lc, KIND_COUNTS_GROUP, VIS_COUNTS_GROUP, apply_vehicle_filters, facet_match, body_cond, body_counts
from services.rarity import TIER_EXPR
from services.vehicle_types import normalize_vehicle_type
from core.ratelimit import enforce_ai_rate
from models.schemas import (CarRecord, NotesUpdate, CollectRequest, OwnedUpdate, SpriteRegenRequest, DetailsUpdate,
                            VehicleVisibilityUpdate)
from services.ai import strip_data_url, generate_vehicle_blurb
from services.byok import decrypt_user_key
from services.storage import store_value, fetch_remote_image
import asyncio
from services.gamification import apply_badges, vehicle_trigger
from services.users import user_is_admin
from services.quests import evaluate_quests
from services.hunts import evaluate_hunt
from services.spotlights import evaluate_spotlight
from services.search import suggest_terms

router = APIRouter()

_TRAIT_RE = re.compile(r"^[a-z0-9-]{1,30}$")
MAX_TRAITS = 5


def _clean_traits(traits):
    """Normalize/validate user-selected trait ids (kebab-case, capped)."""
    out = []
    for t in (traits or []):
        t = (t or "").strip().lower()
        if _TRAIT_RE.match(t) and t not in out:
            out.append(t)
        if len(out) >= MAX_TRAITS:
            break
    return out

_SORTS = {
    "newest": ("created_at", -1),
    "oldest": ("created_at", 1),
    "spotted_newest": ("spot_sort_at", -1),
    "spotted_oldest": ("spot_sort_at", 1),
    "make": ("make", 1),
    "type": ("vehicle_type", 1),
}


def _search_filter(q: str):
    """Index-backed full-text (whole-word) phrase search across a record's text fields."""
    q = (q or "").strip().replace('"', "")
    if not q:
        return None
    return {"$text": {"$search": f'"{q}"'}}  # quoted => phrase match (avoids OR tokenization)


@router.post("/garage/{record_id}/collect")
async def collect_record(
    record_id: str,
    request: Request,
    req: Optional[CollectRequest] = None,
    user: dict = Depends(current_user),
):
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")

    if req and (req.notes or "").strip():
        from services.ai import moderate_user_text, moderation_error
        allowed, reason = await moderate_user_text(
            req.notes.strip(), "That note isn't allowed. Please edit it and try again."
        )
        if not allowed:
            raise moderation_error("notes", reason, code="note_rejected")

    # Moderate result-screen corrections BEFORE publishing (collected=true).
    if req:
        await _moderate_detail_edits({
            k: getattr(req, k).strip() for k in ("make", "model", "year", "color", "trim")
            if getattr(req, k, None) and getattr(req, k).strip()
        })

    # Type / toy / fictional corrections (re-rated while the photo is still on the record).
    # Rate the corrected vehicle: apply the submitted make/model/year/trim first.
    # A field the member cleared (empty string) is removed, so the AI doesn't use the old value.
    pending = {k: (getattr(req, k).strip() or None) for k in ("make", "model", "year", "trim")
               if req and getattr(req, k, None) is not None}
    pending = {k: v for k, v in pending.items() if v or k in ("year", "trim")}
    kind_edits = (await _type_and_kind_edits(req, {**doc, **pending}, user, request)
                  if req and not doc.get("collected") else {})
    rerate_failed = bool(kind_edits.pop("_rerate_failed", False))
    if kind_edits:
        await db.car_records.update_one({"id": record_id, "user_id": user["user_id"]}, {"$set": kind_edits})
        doc.update(kind_edits)

    owned = bool(req.owned) if req else False
    was_collected = bool(doc.get("collected"))
    if not doc.get("collected"):
        # Persist images to object storage now that this scan is permanent — keeps
        # MongoDB documents small and avoids orphaning objects for churned scans.
        uid = user["user_id"]
        original_url, sprite_url = await asyncio.gather(
            store_value(f"originals/{uid}", doc.get("original_image")),
            store_value(f"sprites/{uid}", doc.get("sprite_image")),
        )
        await db.car_records.update_one(
            {"id": record_id, "user_id": user["user_id"]},
            {"$set": {
                "collected": True, "owned": owned,
                "visibility": req.visibility if req else "public",
                "owner_private": (user.get("preferences") or {}).get("profileVisibility") == "private",
                "original_image": original_url,
                "sprite_image": sprite_url,
            }},
        )
        doc["collected"] = True
        doc["owned"] = owned
        doc["original_image"] = original_url
        doc["sprite_image"] = sprite_url

    # Notes + traits entered on the scan-results page carry through to the garage record.
    if req and req.notes is not None:
        notes_val = (req.notes or "").strip() or None
        await db.car_records.update_one(
            {"id": record_id, "user_id": user["user_id"]}, {"$set": {"notes": notes_val}}
        )
        doc["notes"] = notes_val
    if req and req.traits is not None:
        traits_val = _clean_traits(req.traits)
        await db.car_records.update_one(
            {"id": record_id, "user_id": user["user_id"]}, {"$set": {"traits": traits_val}}
        )
        doc["traits"] = traits_val

    # Quick corrections to make/model/year/color/trim made on the result screen before collecting.
    if req:
        edits = {}
        if req.make is not None and req.make.strip():
            edits["make"] = req.make.strip()[:60]
        if req.model is not None and req.model.strip():
            edits["model"] = req.model.strip()[:80]
        if req.year is not None:
            edits["year"] = req.year.strip()[:12] or None
        if req.color is not None:
            edits["color"] = req.color.strip()[:40] or None
        if req.trim is not None:
            edits["trim"] = req.trim.strip()[:60] or None
        if edits:
            if "make" in edits:
                edits["make_lc"] = make_lc(edits["make"])
            await db.car_records.update_one(
                {"id": record_id, "user_id": user["user_id"]}, {"$set": edits}
            )
            if "make" in edits or "model" in edits:
                await db.car_records.update_one({"id": record_id}, [DERIVED_SET])
            doc.update(edits)

    # Recompute badges over the user's collected records + routes.
    quest_res = await evaluate_quests(user, "scan", doc)
    completed_quests = quest_res["completed"]
    hunt_result = None
    if not was_collected:
        hunt_result = await evaluate_hunt(user, doc)
        await evaluate_spotlight(user, doc)
    _, new_badges, level_up = await apply_badges(user, trigger=vehicle_trigger(doc))
    # Celebrate if this collected vehicle is one of the community's Rarest Finds.
    if doc.get("collected"):
        from routes.community import maybe_notify_rarest
        await maybe_notify_rarest(record_id)

    return {
        "record": doc, "new_badges": new_badges, "completed_quests": completed_quests,
        "level_up": level_up,
        "quest_streak_milestone": quest_res["streak_milestone"],
        "hunt_completed": bool(hunt_result and hunt_result.get("just_completed")),
        "rarity_rerate_failed": rerate_failed,
    }


@router.put("/garage/{record_id}/notes")
async def update_notes(record_id: str, req: NotesUpdate, user: dict = Depends(current_user)):
    update = {}
    if req.notes is not None:
        notes_val = (req.notes or "").strip() or None
        # Notes follow the vehicle's visibility, so they're moderated like route notes.
        if notes_val:
            from services.ai import moderate_user_text, moderation_error
            allowed, reason = await moderate_user_text(
                notes_val, "That note isn't allowed. Please edit it and try again."
            )
            if not allowed:
                raise moderation_error("notes", reason, code="note_rejected")
        update["notes"] = notes_val
    if req.traits is not None:
        update["traits"] = _clean_traits(req.traits)
    if not update:
        raise HTTPException(status_code=400, detail="Nothing to update")
    res = await db.car_records.update_one(
        {"id": record_id, "user_id": user["user_id"]}, {"$set": update}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
    return {"id": record_id, "notes": update.get("notes"), "traits": update.get("traits")}


@router.put("/garage/{record_id}/owned")
async def update_owned(record_id: str, req: OwnedUpdate, user: dict = Depends(current_user)):
    res = await db.car_records.update_one(
        {"id": record_id, "user_id": user["user_id"]}, {"$set": {"owned": bool(req.owned)}}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
    return {"id": record_id, "owned": bool(req.owned)}


@router.get("/garage", response_model=List[CarRecord])
async def get_garage(
    type: str = Query("all", alias="type"),
    sort: str = "newest",
    q: str = "",
    livery: str = "",
    color: str = "",
    trait: str = "",
    trim: str = "",
    style: str = "", rarity: str = "", kind: str = "", vis: str = "", body: str = "",
    skip: int = 0,
    limit: int = 24,
    user: dict = Depends(current_user),
):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    query = {"user_id": user["user_id"], "collected": {"$ne": False}}
    and_conds = []
    apply_vehicle_filters(query, and_conds, type=type, trait=trait, livery=livery,
                          color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    bc = await body_cond(body)
    if bc:
        and_conds.append(bc)
    sf = _search_filter(q)
    if sf:
        query.update(sf)  # $text at top level (uses the record_text index)
    if and_conds:
        query["$and"] = and_conds
    if sort == "hearted":
        from services.reactions import most_loved_page
        docs = await most_loved_page(db.car_records, query, "vehicle", skip, limit, {"_id": 0})
    else:
        field, direction = _SORTS.get(sort, _SORTS["newest"])
        cursor = db.car_records.find(query, {"_id": 0})
        if sort in ("make", "type"):
            cursor = cursor.collation({"locale": "en", "strength": 2})  # case-insensitive A–Z
        order = [(field, direction), ("id", direction)] if sort.startswith("spotted_") else [(field, direction)]
        docs = await cursor.sort(order).skip(skip).limit(limit).to_list(limit)
    from services.reactions import attach
    await attach("vehicle", docs, user["user_id"])  # heart totals for the owner's info page
    from routes.community import _flag_encyclopedia
    await _flag_encyclopedia(docs)  # info page's Encyclopedia link
    return docs


@router.get("/garage/style-counts")
async def garage_style_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                              color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                              user: dict = Depends(current_user)):
    """Per-art-style counts across the user's collected ARTWORK (sprite-bearing)."""
    base = {
        "user_id": user["user_id"],
        "collected": {"$ne": False},
        "sprite_image": {"$nin": [None, ""]},
    }
    match = facet_match(base, skip="style", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    rows = await db.car_records.aggregate([
        {"$match": match},
        {"$group": {"_id": {"$ifNull": ["$art_style", "pixel_art"]}, "count": {"$sum": 1}}},
    ]).to_list(100)
    counts, total = {}, 0
    for r in rows:
        key = r["_id"] or "pixel_art"
        counts[key] = counts.get(key, 0) + r["count"]
        total += r["count"]
    no_art = {**match, "sprite_image": {"$in": [None, ""]}}
    no_art.pop("art_style", None)
    return {"total": total, "counts": counts, "no_artwork": await db.car_records.count_documents(no_art)}


@router.get("/garage/rarity-counts")
async def garage_rarity_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                               color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                               user: dict = Depends(current_user)):
    """Per-rarity-tier counts across the user's AI-rated vehicles (respects search + other filters)."""
    base = {"user_id": user["user_id"], "collected": {"$ne": False},
            "rarity_score": {"$ne": None}}
    match = facet_match(base, skip="rarity", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    rows = await db.car_records.aggregate([
        {"$match": match},
        {"$group": {"_id": TIER_EXPR, "count": {"$sum": 1}}},
    ]).to_list(10)
    counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
    return {"total": sum(counts.values()), "counts": counts}


@router.get("/garage/kind-counts")
async def garage_kind_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                             color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                             user: dict = Depends(current_user)):
    """Real / Toy / Fictional counts across the user's garage (respects search + other filters)."""
    base = {"user_id": user["user_id"], "collected": {"$ne": False}}
    match = facet_match(base, skip="kind", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    rows = await db.car_records.aggregate([{"$match": match}, KIND_COUNTS_GROUP]).to_list(1)
    counts = {k: v for k, v in (rows[0] if rows else {}).items() if k != "_id" and v}
    return {"counts": counts}


@router.get("/garage/body-counts")
async def garage_body_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                             color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                             user: dict = Depends(current_user)):
    """Body style counts across the user's garage, from each make + model's encyclopedia entry."""
    match = facet_match({"user_id": user["user_id"], "collected": {"$ne": False}}, skip="body", type=type, trait=trait,
                        livery=livery, color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    return {"counts": await body_counts(match)}


@router.get("/garage/visibility-counts")
async def garage_visibility_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                                   color: str = "", trim: str = "", style: str = "", rarity: str = "",
                                   kind: str = "", vis: str = "", user: dict = Depends(current_user)):
    """Public / Private counts across the user's garage (respects search + other filters)."""
    base = {"user_id": user["user_id"], "collected": {"$ne": False}}
    match = facet_match(base, skip="vis", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    rows = await db.car_records.aggregate([{"$match": match}, VIS_COUNTS_GROUP]).to_list(1)
    return {"counts": {k: v for k, v in (rows[0] if rows else {}).items() if k != "_id" and v}}


@router.get("/garage/type-counts")
async def garage_type_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                             color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                             user: dict = Depends(current_user)):
    """Per-vehicle-type counts across the user's collected garage (respects search + other filters)."""
    base = {"user_id": user["user_id"], "collected": {"$ne": False}}
    match = facet_match(base, skip="type", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    pipeline = [
        {"$match": match},
        {"$group": {"_id": {"$ifNull": ["$vehicle_type", "Car"]}, "count": {"$sum": 1}}},
    ]
    rows = await db.car_records.aggregate(pipeline).to_list(100)
    counts = {}
    total = 0
    for r in rows:
        key = r["_id"] or "Car"
        counts[key] = counts.get(key, 0) + r["count"]
        total += r["count"]
    return {"total": total, "counts": counts}


@router.get("/garage/livery-counts")
async def garage_livery_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                               color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                               user: dict = Depends(current_user)):
    """Per-livery counts across the user's collected liveried vehicles (respects search + other filters)."""
    base = {"user_id": user["user_id"], "collected": {"$ne": False}, "livery": {"$nin": [None, ""]}}
    match = facet_match(base, skip="paint", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    rows = await db.car_records.aggregate([
        {"$match": match},
        {"$group": {"_id": "$livery", "count": {"$sum": 1}}},
    ]).to_list(200)
    counts, total = {}, 0
    for r in rows:
        key = r["_id"]
        if not key:
            continue
        counts[key] = counts.get(key, 0) + r["count"]
        total += r["count"]
    return {"total": total, "counts": counts}


@router.get("/garage/color-counts")
async def garage_color_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                              color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                              user: dict = Depends(current_user)):
    """Per-color counts across the user's collected vehicles (respects search + other filters)."""
    base = {"user_id": user["user_id"], "collected": {"$ne": False},
            "color": {"$nin": [None, "", "Unknown", "unknown", "N/A", "n/a"]}}
    match = facet_match(base, skip="paint", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    rows = await db.car_records.aggregate([
        {"$match": match},
        {"$group": {"_id": "$color", "count": {"$sum": 1}}},
    ]).to_list(500)
    counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
    total = sum(counts.values())
    return {"total": total, "counts": counts}


@router.get("/garage/trait-counts")
async def garage_trait_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                              color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                              user: dict = Depends(current_user)):
    """Per-trait counts across the user's collected traited vehicles (respects search + other filters)."""
    base = {"user_id": user["user_id"], "collected": {"$ne": False}, "traits": {"$exists": True, "$ne": []}}
    match = facet_match(base, skip="trait", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    rows = await db.car_records.aggregate([
        {"$match": match},
        {"$unwind": "$traits"},
        {"$group": {"_id": "$traits", "count": {"$sum": 1}}},
    ]).to_list(500)
    counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
    total = await db.car_records.count_documents(match)
    return {"total": total, "counts": counts}


@router.get("/garage/trim-counts")
async def garage_trim_counts(q: str = "", type: str = "", trait: str = "", livery: str = "",
                             color: str = "", trim: str = "", style: str = "", rarity: str = "", kind: str = "", vis: str = "",
                             user: dict = Depends(current_user)):
    """Per-trim counts across the user's collected vehicles that have a trim (respects search + other filters)."""
    base = {"user_id": user["user_id"], "collected": {"$ne": False},
            "trim": {"$nin": [None, "", "Unknown", "unknown", "N/A", "n/a"]}}
    match = facet_match(base, skip="trim", type=type, trait=trait, livery=livery,
                        color=color, trim=trim, style=style, rarity=rarity, kind=kind, vis=vis)
    sf = _search_filter(q)
    if sf:
        match.update(sf)
    rows = await db.car_records.aggregate([
        {"$match": match},
        {"$group": {"_id": "$trim", "count": {"$sum": 1}}},
    ]).to_list(500)
    counts = {r["_id"]: r["count"] for r in rows if r["_id"]}
    total = sum(counts.values())
    return {"total": total, "counts": counts}


@router.get("/garage/suggest")
async def garage_suggest(q: str = "", user: dict = Depends(current_user)):
    # NOTE: keep this route declared BEFORE /garage/{record_id} so "suggest"
    # is not captured as a record id.
    return await suggest_terms(q, {"user_id": user["user_id"], "collected": {"$ne": False}})


@router.get("/garage/shareable")
async def garage_shareable(user: dict = Depends(current_user)):
    # NOTE: declared BEFORE /garage/{record_id}. Lightweight list (sprite thumbs,
    # no source photos) for the "Share my garage" collage picker.
    docs = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False},
         "sprite_image": {"$nin": [None, ""]}},
        {"_id": 0, "id": 1, "make": 1, "model": 1, "year": 1,
         "vehicle_type": 1, "color": 1, "sprite_image": 1},
    ).sort("created_at", -1).to_list(200)
    return docs



async def _record_image_b64(doc) -> Optional[str]:
    """The record's photo as plain base64 (data URL or stored object), or None."""
    img = doc.get("original_image") or ""
    if img.startswith("data:") or (img and not img.startswith("http")):
        return strip_data_url(img)
    if img.startswith("http"):
        # SSRF-hardened: public host only, IP-pinned, no redirects (see storage).
        res = await fetch_remote_image(img, timeout=15)
        if res:
            return base64.b64encode(res[0]).decode("utf-8")
    return None


async def _rerate(rec, user, request) -> dict:
    """AI re-rating on the member's own key after a toy/fictional change; cleared if it can't run."""
    from services.ai import downscale_for_llm, moderate_user_text, rate_rarity
    cleared = {"rarity_score": None, "rarity_reason": None, "_rerate_failed": True}  # flag popped by callers
    key = decrypt_user_key(user)
    b64 = await _record_image_b64(rec) if key else None
    if not b64:
        return cleared
    try:
        await enforce_ai_rate(user["user_id"], request)
        out = await rate_rarity(await asyncio.to_thread(downscale_for_llm, b64), rec, key)
    except Exception as e:  # noqa: BLE001 — a failed re-rate must never block saving
        logging.getLogger("garage").warning("rarity re-rate failed for %s: %s", rec.get("id"), e)
        return cleared
    if out["rarity_reason"] and not (await moderate_user_text(out["rarity_reason"], ""))[0]:
        out["rarity_reason"] = None
    return out


async def _type_and_kind_edits(req, doc, user, request) -> dict:
    """Result-screen type + toy/fictional corrections; changing a label re-rates the rarity."""
    edits = {}
    if getattr(req, "vehicle_type", None):
        edits["vehicle_type"] = normalize_vehicle_type(req.vehicle_type)
    for f in ("is_toy", "is_fictional"):
        val = getattr(req, f, None)
        if val is not None and val != bool(doc.get(f)):
            edits[f] = val
    if "is_toy" in edits or "is_fictional" in edits:
        edits.update(await _rerate({**doc, **edits}, user, request))
    return edits


@router.get("/garage/{record_id}/blurb")
async def vehicle_blurb(record_id: str, request: Request, user: dict = Depends(current_user)):
    """Lazily generate (and cache) a short paragraph about THIS specific vehicle,
    from its scanned photo. Independent of the /vehicle-info summary."""
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if doc.get("vehicle_blurb"):
        return {"blurb": doc["vehicle_blurb"]}
    # Don't spend AI credits generating for read-only demo guests.
    if user.get("is_guest"):
        return {"blurb": ""}

    clean_b64 = await _record_image_b64(doc)
    if not clean_b64:
        return {"blurb": ""}

    # AI write-ups use the user's own key.
    user_key = decrypt_user_key(user)
    if not user_key:
        return {"blurb": ""}
    await enforce_ai_rate(user["user_id"], request)
    blurb = await generate_vehicle_blurb(clean_b64, doc, api_key=user_key)
    if blurb:
        # Moderate AI-generated text before it's stored/shown publicly (feed/profile).
        from services.ai import moderate_user_text
        allowed, _ = await moderate_user_text(blurb, "")
        if not allowed:
            blurb = ""
    if blurb:
        await db.car_records.update_one(
            {"id": record_id, "user_id": user["user_id"]}, {"$set": {"vehicle_blurb": blurb}}
        )
    return {"blurb": blurb}


_SPRITE_TASKS = set()
_SPRITE_STALE_SEC = 180


def _later_background(doc: dict) -> dict:
    if doc.get("bg_mode") == "scene" and doc.get("bg_setting"):
        return {"mode": "scene", "setting": doc.get("bg_setting"), "vibe": doc.get("bg_vibe")}
    return {"mode": "default"}


async def _make_sprite_later(doc: dict, user: dict, api_key: Optional[str],
                             background: Optional[dict] = None, user_hint: Optional[str] = None,
                             style: Optional[str] = None, style_ref_b64: Optional[str] = None,
                             render_mode: str = "faithful", style_strength: Optional[int] = None,
                             palette_source: str = "original", style_prompt: Optional[str] = None,
                             gen_id: Optional[str] = None):
    from datetime import datetime, timezone
    from services.ai import generate_sprite, RenderCancelled, ArtworkRejected
    from services.gemini_client import ImageBillingRequired, UserKeyProblem
    from services.storage import load_bytes_mime_sync
    rid, uid = doc["id"], user["user_id"]
    bg = background if background is not None else _later_background(doc)
    art_style = style or doc.get("art_style")
    status, sprite_url, sprite_error = "failed", None, None

    async def _on_stage(name):
        # Stage update is conditional on the generation token: if it no longer
        # matches (the user cancelled, or a newer render superseded this one),
        # abort by raising RenderCancelled so we don't do the costly image gen.
        res = await db.car_records.update_one(
            {"id": rid, "user_id": uid, "sprite_gen_id": gen_id},
            {"$set": {"sprite_stage": name}})
        if res.matched_count == 0:
            raise RenderCancelled()

    try:
        loaded = await asyncio.to_thread(load_bytes_mime_sync, doc.get("original_image"))
        if loaded:
            img_b64 = base64.b64encode(loaded[0]).decode()
            sprite = await generate_sprite(img_b64, doc, bg, api_key=api_key, user_hint=user_hint,
                                           style=art_style, style_ref_b64=style_ref_b64,
                                           render_mode=render_mode, style_strength=style_strength,
                                           palette_source=palette_source, style_prompt=style_prompt,
                                           on_stage=_on_stage)
            if sprite and sprite.get("sprite"):
                from services.storage import store_if
                fresh = await db.car_records.find_one({"id": rid, "user_id": uid}, {"_id": 0, "collected": 1}) or {}
                sprite_url = await store_if(fresh.get("collected"), f"sprites/{uid}", sprite["sprite"])
                status = "ok"
    except RenderCancelled:
        return  # user cancelled — the cancel endpoint already restored the record
    except ArtworkRejected as ar:
        status, sprite_error = "failed", str(ar)
    except UserKeyProblem as kp:
        status, sprite_error = "key_problem", str(kp)
    except ImageBillingRequired:
        status = "needs_billing"
        await db.users.update_one({"user_id": uid}, {"$set": {
            "sprites_billing_off": True, "sprites_checked_at": datetime.now(timezone.utc).isoformat()}})
    except Exception as e:  # noqa: BLE001 — record the failure on the vehicle
        import logging
        logging.getLogger("garage").error("Sprite-later failed for %s: %s", rid, e)
    update = {"sprite_status": status, "sprite_error": sprite_error}
    prev_sprite = doc.get("sprite_image")
    if sprite_url:
        update["sprite_image"] = sprite_url
    elif prev_sprite:
        # Failed/rejected redraw: put the previous artwork (and its style) back instead of losing it.
        update["sprite_image"] = prev_sprite
        update["art_style"] = doc.get("art_style") or "pixel_art"
        await db.users.update_one({"user_id": uid}, {"$unset": {"sprites_billing_off": "", "sprites_checked_at": ""}})
    # Only write the result if this render still owns the token (not cancelled/superseded).
    res = await db.car_records.update_one(
        {"id": rid, "user_id": uid, "sprite_gen_id": gen_id},
        {"$set": update, "$unset": {"sprite_started_at": "", "sprite_stage": "", "sprite_gen_id": "",
                                    "sprite_prev": "", "art_style_prev": ""}})
    # Recompute badges so art-style badges unlock as soon as the artwork lands
    # (only when this render still owned the token and actually produced art).
    if status == "ok" and sprite_url and res.modified_count == 1 and prev_sprite and prev_sprite != sprite_url:
        from services.storage import delete_values
        await delete_values([prev_sprite])
    if status == "ok" and sprite_url and res.modified_count == 1:
        from services.gamification import note_technical_look
        await note_technical_look(uid, art_style)
        try:
            await apply_badges(user, trigger=vehicle_trigger({**doc, "sprite_image": sprite_url, "art_style": art_style}))
        except Exception as e:  # noqa: BLE001 — badge recompute must never break the render
            import logging
            logging.getLogger("garage").warning("apply_badges after render failed for %s: %s", rid, e)


async def parse_render_opts(opts: Optional[SpriteRegenRequest], api_key: str) -> dict:
    """Validate + moderate render options before any paid draw (shared by render and draft)."""
    # Regenerate options: validate the chosen background and moderate the free-text
    # scene prompt + refinement hint BEFORE dispatching the paid redraw.
    background, user_hint, style, style_ref_b64 = None, None, None, None
    style_prompt = None
    render_mode = "faithful"
    style_strength, palette_source = None, "original"
    # Options (style / background / refinement hint). Parsed for the FIRST render
    # too (two-step flow: identify, then render with a chosen style), not only
    # regenerate. Moderate any free-text BEFORE dispatching the paid draw.
    if opts:
        if opts.background is not None:
            from services.backgrounds import validate_background
            from services.ai import moderate_scene_prompt, moderation_error
            try:
                background = validate_background(opts.background)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
            if background.get("prompt") and background.get("mode") in ("scene", "custom"):
                allowed, reason = await moderate_scene_prompt(background["prompt"], api_key=api_key)
                if not allowed:
                    raise moderation_error("background", reason)
        # One-off style reference image (a data URL / base64). Never stored; only
        # its artistic look is transferred, tagged as the "custom" style.
        if (opts.style_ref or "").strip():
            raw = opts.style_ref.strip()
            style_ref_b64 = raw.split(",", 1)[1] if raw.startswith("data:") else raw
            style = "custom"
        elif opts.style:
            from services.styles import normalize_style_id
            style = normalize_style_id(opts.style)
        # Typed artist / art-movement name — an alternative (or additional) custom
        # style directive. Free text, so moderate it (safety + relevance) BEFORE
        # dispatching the draw.
        if (opts.style_prompt or "").strip():
            from services.ai import moderate_style_prompt, moderation_error
            allowed, reason = await moderate_style_prompt(
                opts.style_prompt.strip()[:120], api_key=api_key,
            )
            if not allowed:
                raise moderation_error("style_prompt", reason)
            style_prompt = opts.style_prompt.strip()[:120]
            style = "custom"
        if (opts.hint or "").strip():
            from services.ai import moderate_user_text, moderation_error
            allowed, reason = await moderate_user_text(
                opts.hint.strip(), "That suggestion isn't allowed. Please edit it and try again."
            )
            if not allowed:
                raise moderation_error("hint", reason)
            user_hint = opts.hint.strip()
        if (opts.render_mode or "").strip().lower() == "painted":
            render_mode = "painted"
        if opts.style_strength is not None:
            style_strength = max(0, min(100, int(opts.style_strength)))
        if str(opts.palette_source or "").lower() == "reference":
            palette_source = "reference"
        # Any uploaded reference image is moderated (fail-closed) before rendering.
        if style_ref_b64:
            from services.ai import moderate_image_or_raise
            await moderate_image_or_raise(style_ref_b64, "reference image")
    return {"background": background, "user_hint": user_hint, "style": style,
            "style_ref_b64": style_ref_b64, "render_mode": render_mode, "style_strength": style_strength,
            "palette_source": palette_source, "style_prompt": style_prompt}


@router.post("/garage/{record_id}/sprite")
async def make_sprite_later(record_id: str, request: Request, regenerate: bool = False,
                            opts: Optional[SpriteRegenRequest] = None, user: dict = Depends(current_user)):
    """Turn a saved photo-only vehicle into artwork (runs in the background;
    poll GET /garage/{id} until sprite_status leaves "generating"). Pass
    ?regenerate=true (with an optional background + hint) to redraw a vehicle
    that already has a sprite."""
    from datetime import datetime, timezone, timedelta
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if doc.get("sprite_image") and not regenerate:
        return {"status": "ok"}
    if str(doc.get("vehicle_type") or "None") == "None" or not doc.get("original_image"):
        raise HTTPException(status_code=400, detail="This vehicle has no photo to draw from.")
    api_key = decrypt_user_key(user)
    if not api_key:
        raise HTTPException(status_code=403, detail={
            "code": "own_key_required", "message": "Add your own Gemini API key in Settings to make sprites."})

    ro = await parse_render_opts(opts, api_key)
    style = ro["style"]
    await enforce_ai_rate(user["user_id"], request)
    now = datetime.now(timezone.utc)
    gen_id = uuid.uuid4().hex
    stale = (now - timedelta(seconds=_SPRITE_STALE_SEC)).isoformat()
    update = {"$set": {"sprite_status": "generating", "sprite_started_at": now.isoformat(), "sprite_stage": "preparing", "sprite_gen_id": gen_id}}
    if style:
        update["$set"]["art_style"] = style
    # Redraw: clear the current sprite so pollers wait for the fresh one, not the old.
    if regenerate:
        update["$unset"] = {"sprite_image": "", "sprite_error": ""}
        if doc.get("sprite_image"):
            update["$set"]["sprite_prev"] = doc["sprite_image"]
            update["$set"]["art_style_prev"] = doc.get("art_style") or "pixel_art"
    claimed = await db.car_records.update_one(
        {"id": record_id, "user_id": user["user_id"], "$or": [
            {"sprite_status": {"$ne": "generating"}}, {"sprite_started_at": {"$lt": stale}}]},
        update,
    )
    if claimed.modified_count == 1:
        # The previous artwork is kept until the redraw succeeds (restored if it fails).
        task = asyncio.create_task(_make_sprite_later(doc, dict(user), api_key, **ro, gen_id=gen_id))
        _SPRITE_TASKS.add(task)
        task.add_done_callback(_SPRITE_TASKS.discard)
    return {"status": "generating"}


@router.post("/garage/{record_id}/sprite/cancel")
async def cancel_sprite(record_id: str, user: dict = Depends(current_user)):
    """Cancel an in-progress render. Clears the generation token so the running
    task discards its result (and skips the costly image gen if not started yet),
    and returns the vehicle to its pre-render state (photo-only)."""
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]},
        {"_id": 0, "sprite_status": 1, "sprite_image": 1, "sprite_prev": 1, "art_style_prev": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if doc.get("sprite_status") != "generating":
        return {"status": "not_generating"}
    set_fields = {"sprite_status": "ok"} if doc.get("sprite_image") else {}
    if not doc.get("sprite_image") and doc.get("sprite_prev"):
        # Cancelled redraw: restore the previous artwork and its style.
        set_fields = {"sprite_status": "ok", "sprite_image": doc["sprite_prev"],
                      "art_style": doc.get("art_style_prev") or "pixel_art"}
    unset_fields = {"sprite_gen_id": "", "sprite_stage": "", "sprite_started_at": "",
                    "sprite_prev": "", "art_style_prev": ""}
    if not set_fields:
        unset_fields["sprite_status"] = ""
    op = {"$unset": unset_fields}
    if set_fields:
        op["$set"] = set_fields
    await db.car_records.update_one({"id": record_id, "user_id": user["user_id"]}, op)
    return {"status": "cancelled"}


@router.put("/garage/{record_id}/visibility")
async def update_vehicle_visibility(record_id: str, req: VehicleVisibilityUpdate, user: dict = Depends(current_user)):
    """Public (feed, map, leaderboards), Unlisted (share link only) or Private (only you)."""
    res = await db.car_records.update_one(
        {"id": record_id, "user_id": user["user_id"]}, {"$set": {"visibility": req.visibility}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="Record not found")
    # Routes embed a copy of the vehicle; hide it from other viewers while Private.
    await db.routes.update_many({"user_id": user["user_id"], "vehicle.id": record_id},
                                {"$set": {"vehicle_private": req.visibility == "private"}})
    return {"id": record_id, "visibility": req.visibility}


@router.patch("/garage/{record_id}/details")
async def update_details(record_id: str, req: DetailsUpdate, request: Request, user: dict = Depends(current_user)):
    """Persist quick make/model/year/colour/trim corrections to an UNCOLLECTED
    spot — used in the two-step flow so the art render reflects the fixes."""
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if doc.get("collected"):
        raise HTTPException(status_code=400, detail="This spot is already collected and locked.")
    edits = {}
    if req.make is not None and req.make.strip():
        edits["make"] = req.make.strip()[:60]
    if req.model is not None and req.model.strip():
        edits["model"] = req.model.strip()[:80]
    if req.year is not None:
        edits["year"] = req.year.strip()[:12] or None
    if req.color is not None:
        edits["color"] = req.color.strip()[:40] or None
    if req.trim is not None:
        edits["trim"] = req.trim.strip()[:60] or None
    await _moderate_detail_edits(edits)
    edits.update(await _type_and_kind_edits(req, {**doc, **edits}, user, request))
    rerate_failed = bool(edits.pop("_rerate_failed", False))
    if edits:
        if "make" in edits:
            edits["make_lc"] = make_lc(edits["make"])
        await db.car_records.update_one(
            {"id": record_id, "user_id": user["user_id"]}, {"$set": edits}
        )
        if "make" in edits or "model" in edits:
            await db.car_records.update_one({"id": record_id}, [DERIVED_SET])
    edits.pop("make_lc", None)
    return {"status": "ok", **edits, "rarity_rerate_failed": rerate_failed}


async def _moderate_detail_edits(edits: dict):
    text_bits = " / ".join(str(edits[k]) for k in ("make", "model", "year", "color", "trim") if edits.get(k))
    if text_bits:
        from services.ai import moderate_user_text, moderation_error
        allowed, reason = await moderate_user_text(
            text_bits, "Those details aren't allowed. Please edit them and try again."
        )
        if not allowed:
            raise moderation_error("details", reason, code="details_rejected")


@router.delete("/garage/{record_id}/sprite")
async def remove_sprite(record_id: str, user: dict = Depends(current_user)):
    """Drop a vehicle's sprite, keeping the source photo (used before collecting
    when the user doesn't want a sprite, or wants to redraw from scratch)."""
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0, "sprite_image": 1}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if doc.get("sprite_image"):
        from services.storage import delete_values
        await delete_values([doc.get("sprite_image")])
    await db.car_records.update_one(
        {"id": record_id, "user_id": user["user_id"]},
        {"$set": {"sprite_status": "skipped"},
         "$unset": {"sprite_image": "", "sprite_error": "", "sprite_started_at": ""}},
    )
    return {"status": "removed"}


@router.get("/garage/{record_id}", response_model=CarRecord)
async def get_record(record_id: str, user: dict = Depends(current_user)):
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    from services.reactions import attach
    from routes.community import _flag_encyclopedia
    await attach("vehicle", [doc], user["user_id"])  # same extras as the Garage list for the info page
    await _flag_encyclopedia([doc])
    return doc


@router.delete("/garage/{record_id}")
async def delete_record(record_id: str, user: dict = Depends(current_user)):
    # Owners delete their own; admins may delete anyone's vehicle.
    q = {"id": record_id} if user_is_admin(user) else {"id": record_id, "user_id": user["user_id"]}
    doc = await db.car_records.find_one(q, {"_id": 0, "user_id": 1, "original_image": 1, "sprite_image": 1, "sprite_draft": 1, "draft_prev": 1, "share_id": 1})
    res = await db.car_records.delete_one(q)
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
    from services.storage import delete_values
    await delete_values([doc.get("original_image"), doc.get("sprite_image"), doc.get("sprite_draft"), doc.get("draft_prev")])
    from routes.share import purge_share_renders
    owner = await db.users.find_one({"user_id": doc.get("user_id") or user["user_id"]}, {"_id": 0, "garage_share_id": 1}) or {}
    keys = [f"polaroid:{doc['share_id']}"] if doc.get("share_id") else []
    if owner.get("garage_share_id"):
        keys.append(f"collage:{owner['garage_share_id']}")  # re-rendered without this vehicle
    if keys:
        await purge_share_renders({"key": {"$in": keys}})
    # Clear any open flags on the now-deleted vehicle so admin report counts stay accurate.
    await db.content_reports.delete_many({"target_type": "vehicle", "target_id": record_id})
    from services.comments import purge_comments
    await purge_comments("vehicle", [record_id])
    # Recompute badges + XP for the vehicle's owner (an admin deleting doesn't change their own).
    owner_id = doc.get("user_id") or user["user_id"]
    await apply_badges(user if owner_id == user["user_id"] else {"user_id": owner_id})
    return {"deleted": True}
