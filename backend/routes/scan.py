import uuid
import asyncio
import logging
from typing import Optional
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, HTTPException, Depends, Request

from core.db import db
from core.deps import current_user, optional_user
from core.ratelimit import enforce_ai_rate
from core.config import SCAN_JOB_TIMEOUT_SEC
from models.schemas import RecognizeRequest, CarRecord
from services.ai import downscale_for_llm, recognize_car, generate_sprite, fuzz_coord, blur_plate_regions, openai_moderate_image_flagged, moderate_user_text
from services.images import validate_image
from services.vehicle_types import normalize_vehicle_type
from services.users import scans_this_month, scan_limit_for
from services.byok import decrypt_user_key

router = APIRouter()
logger = logging.getLogger("scan")


@router.get("/demo/recognize")
async def demo_recognize(user: dict = Depends(optional_user)):
    """Return the fixed generic demo car (matches the pre-filled Scan photo) so
    guests experience the scan flow without any AI call. Includes a pre-rendered
    sprite on its neutral background."""
    from demo_assets import DEMO_SCAN_CAR
    return dict(DEMO_SCAN_CAR)


@router.get("/backgrounds/active-holiday")
async def active_holiday():
    """Return the currently active holiday (if any) so the Scene picker can show
    a Holiday vibe only during its window. Public; no auth needed."""
    from services.backgrounds import get_active_holiday
    h = get_active_holiday()
    return {"holiday": {"key": h["key"], "label": h["label"]} if h else None}


@router.get("/backgrounds/popular")
async def popular_scenes():
    """Most-used setting+vibe scene combos across all scans, for one-tap presets
    on the Scan page. Falls back to curated defaults when usage data is thin."""
    from services.backgrounds import DEFAULT_SCENE_PRESETS, preset_is_valid
    pipeline = [
        {"$match": {"bg_mode": "scene", "bg_vibe": {"$ne": "holiday"}}},
        {"$group": {"_id": {"setting": "$bg_setting", "vibe": "$bg_vibe"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 12},
    ]
    rows = await db.car_records.aggregate(pipeline).to_list(12)
    presets, seen = [], set()
    for r in rows:
        p = {"setting": (r["_id"] or {}).get("setting"), "vibe": (r["_id"] or {}).get("vibe")}
        if not preset_is_valid(p):
            continue
        key = (p["setting"], p["vibe"])
        if key in seen:
            continue
        seen.add(key)
        presets.append(p)
    for p in DEFAULT_SCENE_PRESETS:
        if len(presets) >= 5:
            break
        key = (p["setting"], p["vibe"])
        if key not in seen:
            seen.add(key)
            presets.append(p)
    return {"presets": presets[:5]}


@router.post("/recognize")
async def recognize(req: RecognizeRequest, request: Request, user: dict = Depends(current_user)):
    """Kick off an async recognition job and return its id immediately, so the
    slow AI work (recognize + sprite generation, ~30-40s) runs in the background
    instead of holding the request/worker. Poll GET /recognize/status/{job_id}."""
    user_api_key = decrypt_user_key(user)
    if not user_api_key:
        from core.config import GEMINI_API_KEY
        if not GEMINI_API_KEY:
            raise HTTPException(status_code=500, detail="Gemini API key not configured")
    await enforce_ai_rate(user["user_id"], request)

    # Per-tier monthly cost backstop (SEC-003). None = unlimited (Owner, or a
    # user with their own Gemini key, since PixelGarage isn't paying for those
    # calls). Otherwise a per-tier ceiling that normal use never reaches; it
    # only stops a determined loop from running up AI/image cost.
    limit = scan_limit_for(user)
    if limit is not None and await scans_this_month(user["user_id"]) >= limit:
        raise HTTPException(
            status_code=429,
            detail="You've reached this month's scan limit. It resets at the start of next month.",
        )

    # Validate + bound the image at the server boundary before doing any work (SEC-003).
    clean_b64 = await asyncio.to_thread(validate_image, req.image_base64, "photo")

    # Validate the chosen background and, for AI scenes with custom text, audit it
    # for obscenity/relevance BEFORE reserving quota or dispatching the paid work.
    from services.backgrounds import validate_background
    from services.ai import moderate_scene_prompt
    try:
        background = validate_background(req.background)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if background.get("prompt") and background.get("mode") in ("scene", "custom"):
        allowed, reason = await moderate_scene_prompt(background["prompt"])
        if not allowed:
            raise HTTPException(status_code=400, detail=reason)

    # Clean up any previous uncollected scans for this user so they never accumulate.
    await db.car_records.delete_many({"user_id": user["user_id"], "collected": False})

    job_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    # Reserve this month's quota now (refunded on failure/timeout below).
    await db.scan_events.insert_one({
        "user_id": user["user_id"],
        "created_at": now.isoformat(),
        "ts": now,
        "job_id": job_id,
    })

    await db.scan_jobs.insert_one({
        "id": job_id,
        "user_id": user["user_id"],
        "status": "processing",
        "created_at": now.isoformat(),
        "ts": now,
    })

    req_data = {
        "clean_b64": clean_b64,
        "lat": req.lat, "lng": req.lng,
        "location_precision": req.location_precision,
        "background": background,
    }
    # Fire-and-forget; result is persisted to scan_jobs so any worker/replica can
    # serve the status poll from the DB. The decrypted key (if any) is passed as
    # a plain function argument only — never persisted to scan_jobs/car_records.
    asyncio.create_task(_process_scan(job_id, dict(user), req_data, user_api_key))
    return {"job_id": job_id, "status": "processing"}


@router.get("/scan/usage")
async def scan_usage(user: dict = Depends(current_user)):
    """The signed-in user's scan usage for the current calendar month vs their
    tier's monthly ceiling, so the Scan UI can show a live meter. `ceiling`/
    `remaining` are null and `unlimited` is true for Owner or BYOK users."""
    used = await scans_this_month(user["user_id"])
    limit = scan_limit_for(user)
    return {
        "used": used,
        "ceiling": limit,
        "remaining": None if limit is None else max(0, limit - used),
        "unlimited": limit is None,
    }


@router.get("/recognize/status/{job_id}")
async def recognize_status(job_id: str, user: dict = Depends(current_user)):
    job = await db.scan_jobs.find_one({"id": job_id, "user_id": user["user_id"]}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=404, detail="Scan job not found")
    status = job.get("status")
    if status == "done":
        rec = await db.car_records.find_one({"id": job.get("record_id")}, {"_id": 0})
        if not rec:
            return {"status": "error", "detail": "Scan result is no longer available."}
        return {"status": "done", "record": rec, "new_badges": []}
    if status == "error":
        return {"status": "error", "detail": job.get("error") or "Recognition failed. Try another image."}
    # Stuck-job guard: if a job has been processing far longer than any real scan
    # takes (worker restarted mid-flight), fail it and refund the reserved quota
    # so it never silently counts against the user's monthly allowance.
    ts = job.get("ts")
    if isinstance(ts, str):
        try:
            ts = datetime.fromisoformat(ts)
        except Exception:
            ts = None
    if ts is not None:
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if (datetime.now(timezone.utc) - ts).total_seconds() > SCAN_JOB_TIMEOUT_SEC:
            r = await db.scan_jobs.update_one(
                {"id": job_id, "status": "processing"},
                {"$set": {"status": "error", "error": "Recognition timed out. Please try again."}},
            )
            if r.modified_count == 1:
                await db.scan_events.delete_one({"job_id": job_id})
            return {"status": "error", "detail": "Recognition timed out. Please try again."}
    return {"status": "processing"}


# --- stale-scan reaper -------------------------------------------------------
# The status poll fails + refunds a stuck job lazily, but only if the client
# keeps polling. This background loop proactively fails jobs whose worker died
# mid-scan (e.g. a deploy/restart) and whose client has gone away, refunding the
# reserved monthly-quota event so it never counts against the user.
async def _scan_reaper_loop():
    while True:
        try:
            cutoff = datetime.now(timezone.utc) - timedelta(seconds=SCAN_JOB_TIMEOUT_SEC)
            stale = await db.scan_jobs.find(
                {"status": "processing", "ts": {"$lt": cutoff}},
                {"_id": 0, "id": 1},
            ).limit(500).to_list(500)
            for j in stale:
                r = await db.scan_jobs.update_one(
                    {"id": j["id"], "status": "processing"},
                    {"$set": {"status": "error", "error": "Recognition timed out. Please try again."}},
                )
                if r.modified_count == 1:
                    await db.scan_events.delete_one({"job_id": j["id"]})
        except Exception as e:
            logger.error("scan reaper error: %s", e)
        await asyncio.sleep(60)


_scan_reaper_task = None


def start_scan_reaper():
    global _scan_reaper_task
    if _scan_reaper_task is None or _scan_reaper_task.done():
        _scan_reaper_task = asyncio.create_task(_scan_reaper_loop())
        logger.info("scan reaper started")


def stop_scan_reaper():
    global _scan_reaper_task
    if _scan_reaper_task is not None and not _scan_reaper_task.done():
        _scan_reaper_task.cancel()
        _scan_reaper_task = None



async def _process_scan(job_id: str, user: dict, req_data: dict, api_key: Optional[str] = None):
    """Background worker: run AI recognition + sprite generation, create the
    (uncollected) record, and mark the job done. Errors are recorded on the job."""
    try:
        clean_b64 = req_data["clean_b64"]
        llm_b64 = await asyncio.to_thread(downscale_for_llm, clean_b64)
        # Safety: OpenAI image moderation on the submitted photo (rejects explicit/
        # unsafe uploads). FAILS CLOSED — if the safety check can't run we reject
        # the scan and refund the reserved quota, so an unsafe photo can never
        # slip through during a moderation-provider outage.
        from services.ai import ModerationUnavailable
        try:
            image_flagged = await openai_moderate_image_flagged(llm_b64)
        except ModerationUnavailable:
            await db.scan_events.delete_one({"job_id": job_id})
            await db.scan_jobs.update_one(
                {"id": job_id, "status": "processing"},
                {"$set": {"status": "error",
                          "error": "Our safety check is temporarily unavailable. Please try again in a moment."}},
            )
            return
        if image_flagged:
            await db.scan_events.delete_one({"job_id": job_id})
            await db.scan_jobs.update_one(
                {"id": job_id, "status": "processing"},
                {"$set": {"status": "error",
                          "error": "This photo can't be used. Please submit a safe photo of a vehicle."}},
            )
            return
        car = await recognize_car(llm_b64, api_key=api_key)
        # Privacy: blur any detected license plates on the STORED/DISPLAYED photo.
        # Boxes come from the same recognition call (no extra AI call). We ALSO
        # generate the sprite from this plate-blurred photo so the model never
        # sees the real plate characters and cannot reproduce them — the blurred
        # region still carries the plate's approximate colour/shape, so the sprite
        # draws a plausible but illegible plate.
        stored_b64 = await asyncio.to_thread(blur_plate_regions, clean_b64, car.get("plate_boxes"))
        original_data_url = f"data:image/jpeg;base64,{stored_b64}"

        vtype = str(car.get("vehicle_type", "") or "").strip()
        is_vehicle = vtype.lower() not in ("", "none", "unknown", "n/a", "null")
        if is_vehicle:
            vtype = normalize_vehicle_type(vtype)

        sprite = None
        if is_vehicle:
            _bg = req_data.get("background") or {}
            card_meta = None
            if _bg.get("finish") == "card":
                from services.rarity import compute_rarity
                mk, md = str(car.get("make", "")), str(car.get("model", ""))
                cnt = await db.car_records.count_documents({"make": mk, "model": md}) + 1
                rarity = compute_rarity(cnt, mk, vtype, car.get("livery"))
                name = " ".join(p for p in [
                    str(car.get("year")) if car.get("year") else "", mk, md,
                ] if p and p.lower() not in ("none", "unknown")).strip()
                card_meta = {"name": name or f"{mk} {md}".strip(), "tier": rarity["tier"]}
            sprite = await generate_sprite(stored_b64, car, _bg, card_meta=card_meta, api_key=api_key)

        lat_s, lng_s, prec = None, None, None
        if req_data.get("lat") is not None and req_data.get("lng") is not None:
            prec = (req_data.get("location_precision") or "exact").lower()
            if prec == "obscured":
                lat_s, lng_s = fuzz_coord(req_data["lat"], req_data["lng"])
            else:
                lat_s, lng_s = req_data["lat"], req_data["lng"]

        sprite_full = (sprite or {}).get("sprite") if sprite else None

        # Moderate the AI-generated per-vehicle description (surfaces publicly in
        # the community feed/profile once collected) with the same OpenAI safety
        # check as user free-text — blanks it if flagged, so visual-prompt-
        # injection can't push disallowed text into a public field.
        photo_desc = str(car.get("photo_description") or "").strip() if is_vehicle else ""
        if photo_desc:
            allowed, _ = await moderate_user_text(photo_desc, "")
            if not allowed:
                photo_desc = ""

        record = CarRecord(
            user_id=user["user_id"],
            user_name=user.get("name") or user.get("email"),
            user_picture=user.get("picture"),
            vehicle_type=vtype if is_vehicle else "None",
            make=str(car.get("make", "Unknown")),
            model=str(car.get("model", "Unknown")),
            trim=(str(car.get("trim")).strip() or None) if is_vehicle and car.get("trim") else None,
            year=str(car.get("year")) if car.get("year") is not None else None,
            color=str(car.get("color")) if car.get("color") is not None else None,
            livery=(str(car.get("livery")).strip() or None) if car.get("livery") else None,
            body_type=str(car.get("body_type")) if car.get("body_type") is not None else None,
            confidence=str(car.get("confidence")) if car.get("confidence") is not None else None,
            description=str(car.get("description")) if car.get("description") is not None else None,
            vehicle_blurb=(photo_desc or None),
            year_range=(str(car.get("year_range")).strip() or None) if is_vehicle and car.get("year_range") else None,
            generation=(str(car.get("generation")).strip() or None) if is_vehicle and car.get("generation") else None,
            hint=(str(car.get("hint")).strip() or None) if not is_vehicle and car.get("hint") else None,
            original_image=original_data_url,
            sprite_image=sprite_full,
            bg_mode=(req_data.get("background") or {}).get("mode", "default"),
            bg_setting=(req_data.get("background") or {}).get("setting") if (req_data.get("background") or {}).get("mode") == "scene" else None,
            bg_vibe=(req_data.get("background") or {}).get("vibe") if (req_data.get("background") or {}).get("mode") == "scene" else None,
            lat=lat_s,
            lng=lng_s,
            location_precision=prec,
            collected=False,
        )
        doc = record.model_dump()
        if lat_s is not None and lng_s is not None:
            doc["geo"] = {"type": "Point", "coordinates": [lng_s, lat_s]}
        # Claim the job first; only persist the record if THIS worker still owns
        # the job (status still "processing"). If the reaper already timed it out,
        # the claim no-ops and we skip the insert so no orphan record is left.
        claimed = await db.scan_jobs.update_one(
            {"id": job_id, "status": "processing"},
            {"$set": {"status": "done", "record_id": record.id}},
        )
        if claimed.modified_count == 1:
            await db.car_records.insert_one(doc)
    except Exception as e:
        logger.error(f"Scan job {job_id} failed: {e}")
        # Refund the reserved scan quota so a failed recognition doesn't count
        # against the user's free-tier allowance (idempotent, keyed to job_id).
        await db.scan_events.delete_one({"job_id": job_id})
        await db.scan_jobs.update_one(
            {"id": job_id},
            {"$set": {"status": "error", "error": "Recognition failed. Try another image."}},
        )
