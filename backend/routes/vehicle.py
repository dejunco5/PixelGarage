import logging
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request

from core.db import db
from core.deps import optional_user
from core.ratelimit import enforce_ai_rate
from models.schemas import VehicleInfoRequest
from services.ai import MODERATION_UNAVAILABLE_MSG, generate_vehicle_info, moderate_user_text
from services.byok import decrypt_user_key

from services.vehicle_types import looks_toy, normalize_vehicle_type
logger = logging.getLogger(__name__)
router = APIRouter()


def _year_int(s):
    m = re.search(r"(\d{4})", str(s or ""))
    return int(m.group(1)) if m else None


def _range_bounds(year_range, fallback_year):
    """Parse a production range string into (start, end) integer bounds."""
    yrs = re.findall(r"\d{4}", str(year_range or ""))
    open_ended = "present" in str(year_range).lower() or str(year_range).strip().endswith("-")
    if len(yrs) >= 2:
        a, b = int(yrs[0]), int(yrs[1])
        return min(a, b), max(a, b)
    if len(yrs) == 1:
        y = int(yrs[0])
        return y, (9999 if open_ended else y)
    fy = _year_int(fallback_year)
    return (fy, fy) if fy is not None else (0, 9999)


def _payload(doc, from_cache):
    return {
        "make": doc.get("make"),
        "model": doc.get("model"),
        "specs": doc.get("specs", []),
        "summary": doc.get("summary", ""),
        "fun_facts": doc.get("fun_facts", []),
        "year_range": doc.get("year_range", ""),
        "generation": doc.get("generation", ""),
        "from_cache": from_cache,
    }


@router.post("/vehicle-info")
async def vehicle_info(req: VehicleInfoRequest, request: Request, user: dict = Depends(optional_user)):
    make = (req.make or "").strip()
    model = (req.model or "").strip()
    mm_key = f"{make}|{model}".lower()
    ryear = _year_int(req.year)
    trim = (req.trim or "").strip()
    generation = (req.generation or "").strip()
    req_range = (req.year_range or "").strip()
    trim_key = trim.lower()
    gen_key = generation.lower()
    # Partitions toy ("diecast") and fictional versions away from the real
    # vehicle's entry (same make/model/trim/generation otherwise) — a toy's
    # collecting history is a different subject than the real car's, and the
    # AI is prompted very differently below. Empty string for every other
    # type so existing cached entries (written before this field existed)
    # keep matching via the $exists:false fallback, no cache-busting.
    type_key = "diecast" if (req.is_toy or looks_toy(req.vehicle_type)) else "fictional" if req.is_fictional else ""

    # Cache is now trim- AND generation-aware (in addition to the year-range
    # window), so e.g. a base Mustang, a Mustang GT, and different generations
    # each get their own encyclopedia entry keyed to the photographed vehicle.
    q = {
        "make_model_key": mm_key,
        "trim_key": trim_key,
        "gen_key": gen_key,
        "type_key": type_key if type_key else {"$in": ["", None]},
        "specs": {"$exists": True, "$ne": []},
    }
    if ryear is not None and not gen_key:
        # Only fall back to the year window when no generation is known — when a
        # generation is provided, gen_key + trim_key fully identify the entry.
        q["year_start"] = {"$lte": ryear}
        q["year_end"] = {"$gte": ryear}
    cached = await db.vehicle_info.find_one(q, {"_id": 0})
    if cached and cached.get("specs"):
        return _payload(cached, True)

    # SEC-001: generating a new encyclopedia entry is a paid AI call. Only
    # signed-in (non-guest) accounts trigger generation; guests still get any
    # already-cached entry above, and a friendly locked response otherwise.
    locked = {
        "make": make, "model": model, "specs": [], "summary": "", "fun_facts": [],
        "year_range": req_range, "generation": generation, "from_cache": False,
    }
    if user.get("is_guest"):
        return {**locked, "guest_locked": True}

    # New entries are written on the requesting user's own Gemini key, Owner
    # included. Cached entries above stay free for everyone.
    user_key = decrypt_user_key(user)
    if not user_key:
        return {**locked, "key_required": True}

    # Only a real AI call counts toward the AI rate cap; cached entries above are free.
    await enforce_ai_rate(user["user_id"], request)
    try:
        info = await generate_vehicle_info(
            make, model, req.year or "", normalize_vehicle_type(req.vehicle_type),
            trim=trim, generation=generation, year_range=req_range,
            api_key=user_key,
            kind=("toy_fictional" if req.is_fictional else "toy") if type_key == "diecast" else type_key,
        )
    except Exception as e:  # timeout or Gemini error: the member gets "Try again"
        logger.warning("vehicle-info generation failed: %s", type(e).__name__)
        return {**locked, "load_failed": True}
    # The entry is shared with everyone (Garage info + Encyclopedia), so it must pass
    # the safety check before it's saved. Fails closed: nothing is cached on a block.
    if not info.get("specs") and not str(info.get("summary") or "").strip():
        return {**locked, "load_failed": True}  # AI call failed or returned nothing; the member can retry
    text = " \n".join(
        [str(info.get("summary") or ""), str(info.get("generation") or ""), str(info.get("year_range") or "")]
        + [str(f) for f in info.get("fun_facts") or []]
        + [f"{s.get('label', '')}: {s.get('value', '')}" for s in info.get("specs") or [] if isinstance(s, dict)]
    )
    allowed, reason = await moderate_user_text(text, "")
    if not allowed:
        return {**locked, "safety_blocked": True, "safety_unavailable": reason == MODERATION_UNAVAILABLE_MSG}

    # Prefer the recognized (photo-based) production range for the cache bounds.
    year_range = req_range or info.get("year_range") or (req.year or "")
    ys, ye = _range_bounds(year_range, req.year)
    doc = {
        "key": f"{mm_key}|{ys}-{ye}|{gen_key}|{trim_key}|{type_key}",
        "make_model_key": mm_key,
        "trim": trim,
        "trim_key": trim_key,
        "gen_key": gen_key,
        "type_key": type_key,
        "is_fictional": bool(req.is_fictional),
        "year_range": year_range,
        "generation": generation or info.get("generation", ""),
        "year_start": ys,
        "year_end": ye,
        "make": make,
        "model": model,
        "vehicle_type": normalize_vehicle_type(req.vehicle_type),
        "specs": info["specs"],
        "summary": info["summary"],
        "fun_facts": info["fun_facts"],
        "body_style": info.get("body_style", ""),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.vehicle_info.update_one({"key": doc["key"]}, {"$set": doc}, upsert=True)
    return _payload(doc, False)
