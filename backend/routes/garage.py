from typing import List, Optional
import re
import base64

import httpx
from fastapi import APIRouter, HTTPException, Depends, Query

from core.db import db
from core.deps import current_user
from models.schemas import CarRecord, NotesUpdate, CollectRequest, OwnedUpdate
from services.ai import strip_data_url, generate_vehicle_blurb, generate_sprite
from services.storage import store_value, store_if, load_bytes_sync
import asyncio
from services.gamification import apply_badges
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
    req: Optional[CollectRequest] = None,
    user: dict = Depends(current_user),
):
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")

    owned = bool(req.owned) if req else False
    was_collected = bool(doc.get("collected"))
    if not doc.get("collected"):
        # Persist images to object storage now that this scan is permanent — keeps
        # MongoDB documents small and avoids orphaning objects for churned scans.
        uid = user["user_id"]
        original_url, sprite_url, transparent_url = await asyncio.gather(
            store_value(f"originals/{uid}", doc.get("original_image")),
            store_value(f"sprites/{uid}", doc.get("sprite_image")),
            store_value(f"sprites/{uid}", doc.get("sprite_transparent")),
        )
        await db.car_records.update_one(
            {"id": record_id, "user_id": user["user_id"]},
            {"$set": {
                "collected": True, "owned": owned,
                "original_image": original_url,
                "sprite_image": sprite_url,
                "sprite_transparent": transparent_url,
            }},
        )
        doc["collected"] = True
        doc["owned"] = owned
        doc["original_image"] = original_url
        doc["sprite_image"] = sprite_url
        doc["sprite_transparent"] = transparent_url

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

    # Recompute badges over the user's collected records + routes.
    quest_res = await evaluate_quests(user, "scan", doc)
    completed_quests = quest_res["completed"]
    hunt_result = None
    if not was_collected:
        hunt_result = await evaluate_hunt(user, doc)
        await evaluate_spotlight(user, doc)
    _, new_badges, level_up = await apply_badges(user)

    # Celebrate if this collected vehicle is one of the community's Rarest Finds.
    if doc.get("collected"):
        from routes.community import maybe_notify_rarest
        await maybe_notify_rarest(record_id)

    return {
        "record": doc, "new_badges": new_badges, "completed_quests": completed_quests,
        "level_up": level_up,
        "quest_streak_milestone": quest_res["streak_milestone"],
        "hunt_completed": bool(hunt_result and hunt_result.get("just_completed")),
    }


@router.put("/garage/{record_id}/notes")
async def update_notes(record_id: str, req: NotesUpdate, user: dict = Depends(current_user)):
    update = {}
    if req.notes is not None:
        update["notes"] = (req.notes or "").strip() or None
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


@router.post("/garage/{record_id}/regenerate-sprite")
async def regenerate_sprite(record_id: str, user: dict = Depends(current_user)):
    """Owner-only. Re-forge the sprite from the stored original photo through the
    current keying pipeline — repairs sprites keyed with an older/buggy cutout
    (e.g. a green vehicle whose body was erased). Keeps the existing background."""
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    original = doc.get("original_image")
    if not original:
        raise HTTPException(status_code=400, detail="No original photo is stored for this vehicle, so it can't be re-forged.")

    try:
        raw = await asyncio.to_thread(load_bytes_sync, original)
        if not raw:
            raise ValueError("empty")
        clean = base64.b64encode(raw).decode()
    except Exception:
        raise HTTPException(status_code=400, detail="Couldn't fetch the original photo to re-forge.")

    sprite = await generate_sprite(clean, doc, bg_id=doc.get("sprite_bg"))
    if not sprite or not sprite.get("sprite"):
        raise HTTPException(status_code=502, detail="Couldn't re-forge the sprite right now. Please try again.")

    uid = doc.get("user_id")
    collected = bool(doc.get("collected"))
    sprite_url, transparent_url = await asyncio.gather(
        store_if(collected, f"sprites/{uid}", sprite["sprite"]),
        store_if(collected, f"sprites/{uid}", sprite["sprite_transparent"]),
    )
    await db.car_records.update_one(
        {"id": record_id},
        {"$set": {
            "sprite_image": sprite_url,
            "sprite_transparent": transparent_url,
            "sprite_bg": sprite["sprite_bg"],
            "sprite_suspect": sprite.get("suspect"),
        }},
    )
    return {
        "sprite_image": sprite_url,
        "sprite_bg": sprite["sprite_bg"],
        "sprite_suspect": sprite.get("suspect"),
    }


@router.post("/garage/{record_id}/shuffle-bg")
async def shuffle_background(record_id: str, user: dict = Depends(current_user)):
    """Re-roll the sprite's background from the stored transparent cutout.
    Allowed only before the scan is collected (backgrounds lock on collect).
    No AI call — just a fresh composite."""
    from services.sprites import composite_on_background, _decode
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if doc.get("collected"):
        raise HTTPException(status_code=409, detail="Background is locked once the vehicle is collected.")
    cutout = doc.get("sprite_transparent")
    if not cutout:
        raise HTTPException(status_code=400, detail="This sprite has no background to shuffle.")
    data_url, bg = composite_on_background(_decode(cutout), vtype=doc.get("vehicle_type"), exclude=doc.get("sprite_bg"))
    # shuffle-bg is pre-collect only (blocked once collected above), so the sprite
    # stays inline here — it's uploaded to storage at collect time.
    await db.car_records.update_one(
        {"id": record_id}, {"$set": {"sprite_image": data_url, "sprite_bg": bg}}
    )
    return {"sprite_image": data_url, "sprite_bg": bg}



@router.get("/garage", response_model=List[CarRecord])
async def get_garage(
    type: str = Query("all", alias="type"),
    sort: str = "newest",
    q: str = "",
    livery: str = "",
    color: str = "",
    trait: str = "",
    trim: str = "",
    skip: int = 0,
    limit: int = 24,
    user: dict = Depends(current_user),
):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    query = {"user_id": user["user_id"], "collected": {"$ne": False}}
    lv = (livery or "").strip()
    if lv and lv != "all":
        query["livery"] = {"$nin": [None, ""]} if lv == "__any__" else lv
    cl = (color or "").strip()
    if cl and cl != "all":
        query["color"] = cl
    tr = (trait or "").strip()
    if tr and tr != "all":
        query["traits"] = {"$exists": True, "$ne": []} if tr == "__any__" else tr
    tm = (trim or "").strip()
    if tm and tm != "all":
        query["trim"] = {"$nin": [None, ""]} if tm == "__any__" else tm
    and_conds = []
    if type and type != "all":
        if type == "Car":
            # Legacy records predate vehicle_type; treat missing/null as Car.
            and_conds.append({"$or": [
                {"vehicle_type": "Car"},
                {"vehicle_type": None},
                {"vehicle_type": {"$exists": False}},
            ]})
        else:
            query["vehicle_type"] = type
    sf = _search_filter(q)
    if sf:
        query.update(sf)  # $text at top level (uses the record_text index)
    if and_conds:
        query["$and"] = and_conds
    field, direction = _SORTS.get(sort, _SORTS["newest"])
    cursor = db.car_records.find(query, {"_id": 0})
    if sort in ("make", "type"):
        cursor = cursor.collation({"locale": "en", "strength": 2})  # case-insensitive A–Z
    docs = await cursor.sort(field, direction).skip(skip).limit(limit).to_list(limit)
    return docs


@router.get("/garage/type-counts")
async def garage_type_counts(q: str = "", user: dict = Depends(current_user)):
    """Per-vehicle-type counts across the user's collected garage (respects search)."""
    match = {"user_id": user["user_id"], "collected": {"$ne": False}}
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
async def garage_livery_counts(q: str = "", user: dict = Depends(current_user)):
    """Per-livery counts across the user's collected liveried vehicles (respects search)."""
    match = {"user_id": user["user_id"], "collected": {"$ne": False}, "livery": {"$nin": [None, ""]}}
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
async def garage_color_counts(q: str = "", user: dict = Depends(current_user)):
    """Per-color counts across the user's collected vehicles (respects search)."""
    match = {"user_id": user["user_id"], "collected": {"$ne": False},
             "color": {"$nin": [None, "", "Unknown", "unknown", "N/A", "n/a"]}}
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
async def garage_trait_counts(q: str = "", user: dict = Depends(current_user)):
    """Per-trait counts across the user's collected traited vehicles (respects search)."""
    match = {"user_id": user["user_id"], "collected": {"$ne": False}, "traits": {"$exists": True, "$ne": []}}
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
async def garage_trim_counts(q: str = "", user: dict = Depends(current_user)):
    """Per-trim counts across the user's collected vehicles that have a trim (respects search)."""
    match = {"user_id": user["user_id"], "collected": {"$ne": False},
             "trim": {"$nin": [None, "", "Unknown", "unknown", "N/A", "n/a"]}}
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
         "vehicle_type": 1, "color": 1, "sprite_image": 1, "sprite_transparent": 1},
    ).sort("created_at", -1).to_list(200)
    return docs



@router.get("/garage/{record_id}/blurb")
async def vehicle_blurb(record_id: str, user: dict = Depends(current_user)):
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

    img = doc.get("original_image") or ""
    clean_b64 = None
    if img.startswith("data:") or (img and not img.startswith("http")):
        clean_b64 = strip_data_url(img)
    elif img.startswith("http"):
        try:
            async with httpx.AsyncClient(timeout=15) as cx:
                resp = await cx.get(img)
                if resp.status_code == 200:
                    clean_b64 = base64.b64encode(resp.content).decode("utf-8")
        except Exception:
            clean_b64 = None
    if not clean_b64:
        return {"blurb": ""}

    blurb = await generate_vehicle_blurb(clean_b64, doc)
    if blurb:
        await db.car_records.update_one({"id": record_id}, {"$set": {"vehicle_blurb": blurb}})
    return {"blurb": blurb}


@router.get("/garage/{record_id}", response_model=CarRecord)
async def get_record(record_id: str, user: dict = Depends(current_user)):
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    return doc


@router.delete("/garage/{record_id}")
async def delete_record(record_id: str, user: dict = Depends(current_user)):
    res = await db.car_records.delete_one({"id": record_id, "user_id": user["user_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
    # Recompute badges after deletion.
    await apply_badges(user)
    return {"deleted": True}
