import base64
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends

from core.db import db
from core.deps import current_user
from core.config import EMERGENT_LLM_KEY, FREE_SCAN_LIMIT
from models.schemas import RecognizeRequest, CarRecord
from services.users import user_is_pro, scans_this_month
from services.ai import strip_data_url, downscale_for_llm, recognize_car, generate_sprite, fuzz_coord
from services.storage import store_value
from services.vehicle_types import normalize_vehicle_type
import asyncio

router = APIRouter()


@router.get("/demo/recognize")
async def demo_recognize(user: dict = Depends(current_user)):
    """Return the fixed generic demo car (matches the pre-filled Scan photo) so
    guests experience the scan flow without any AI call. The sprite is the
    pre-seeded transparent cutout composited on a random cozy background."""
    from demo_assets import DEMO_SCAN_CAR
    from services.sprites import composite_demo
    car = dict(DEMO_SCAN_CAR)
    try:
        sprite, bg = composite_demo()
        car["sprite_image"] = sprite
        car["sprite_bg"] = bg
    except Exception:
        pass
    return car


@router.get("/demo/shuffle-bg")
async def demo_shuffle_bg(exclude: str | None = None, user: dict = Depends(current_user)):
    """Re-composite the demo cutout on a fresh random background (no AI, no write)."""
    from services.sprites import composite_demo
    sprite, bg = composite_demo(exclude=exclude)
    return {"sprite_image": sprite, "sprite_bg": bg}


@router.post("/recognize")
async def recognize(req: RecognizeRequest, user: dict = Depends(current_user)):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="LLM key not configured")

    # Free-tier monthly scan limit (Pro users are unlimited).
    if not user_is_pro(user):
        used = await scans_this_month(user["user_id"])
        if used >= FREE_SCAN_LIMIT:
            raise HTTPException(
                status_code=402,
                detail=f"You've used all {FREE_SCAN_LIMIT} free scans this month. Upgrade to Pro for unlimited scans.",
            )

    clean_b64 = strip_data_url(req.image_base64)
    try:
        base64.b64decode(clean_b64, validate=True)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image data")

    # Clean up any previous uncollected scans for this user so they never accumulate.
    await db.car_records.delete_many({"user_id": user["user_id"], "collected": False})

    # Downscaled/compressed copy sent to the recognition model to reduce credit cost.
    llm_b64 = downscale_for_llm(clean_b64)

    car = await recognize_car(llm_b64)
    original_data_url = f"data:image/jpeg;base64,{clean_b64}"

    # Log the credit-consuming recognition for monthly usage tracking (independent
    # of whether the scan is later collected).
    await db.scan_events.insert_one(
        {"user_id": user["user_id"], "created_at": datetime.now(timezone.utc).isoformat()}
    )

    vtype = str(car.get("vehicle_type", "") or "").strip()
    is_vehicle = vtype.lower() not in ("", "none", "unknown", "n/a", "null")
    # Coerce onto the canonical 15-type set so body-styles/synonyms the model
    # sometimes returns (e.g. "SUV", "Crossover", "Pickup") don't become orphan
    # categories that break type filters, profile breakdowns, and badges.
    if is_vehicle:
        vtype = normalize_vehicle_type(vtype)

    sprite = None
    if is_vehicle:
        sprite = await generate_sprite(clean_b64, car)  # full-res reference for sharper sprite

    # Location (optional): fuzz when the user chose obscured precision.
    lat_s, lng_s, prec = None, None, None
    if req.lat is not None and req.lng is not None:
        prec = (req.location_precision or "exact").lower()
        if prec == "obscured":
            lat_s, lng_s = fuzz_coord(req.lat, req.lng)
        else:
            lat_s, lng_s = req.lat, req.lng

    # Upload images to object storage; store compact media URLs (not base64) so
    # MongoDB documents stay small. Uploads run in parallel to limit latency.
    uid = user["user_id"]
    sprite_full = (sprite or {}).get("sprite") if sprite else None
    sprite_cut = (sprite or {}).get("sprite_transparent") if sprite else None
    original_url, sprite_url, transparent_url = await asyncio.gather(
        store_value(f"originals/{uid}", original_data_url),
        store_value(f"sprites/{uid}", sprite_full),
        store_value(f"sprites/{uid}", sprite_cut),
    )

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
        vehicle_blurb=(str(car.get("photo_description")).strip() or None) if is_vehicle and car.get("photo_description") else None,
        year_range=(str(car.get("year_range")).strip() or None) if is_vehicle and car.get("year_range") else None,
        generation=(str(car.get("generation")).strip() or None) if is_vehicle and car.get("generation") else None,
        hint=(str(car.get("hint")).strip() or None) if not is_vehicle and car.get("hint") else None,
        original_image=original_url,
        sprite_image=sprite_url,
        sprite_transparent=transparent_url,
        sprite_bg=(sprite or {}).get("sprite_bg") if sprite else None,
        sprite_suspect=(sprite or {}).get("suspect") if sprite else None,
        lat=lat_s,
        lng=lng_s,
        location_precision=prec,
        collected=False,
    )
    await db.car_records.insert_one(record.model_dump())

    # Recognition is not saved to the garage/feed until the user chooses to
    # "Collect" it. Badges are awarded at collect time.
    return {"record": record.model_dump(), "new_badges": []}
