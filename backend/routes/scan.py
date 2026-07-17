import base64
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends

from core.db import db
from core.deps import current_user
from core.config import EMERGENT_LLM_KEY, FREE_SCAN_LIMIT
from models.schemas import RecognizeRequest, CarRecord
from services.users import user_is_pro, scans_this_month
from services.ai import strip_data_url, downscale_for_llm, recognize_car, generate_sprite, fuzz_coord

router = APIRouter()


@router.get("/demo/recognize")
async def demo_recognize(user: dict = Depends(current_user)):
    """Return a pre-generated sample vehicle so guests can experience the scan flow
    without any AI call. Read-only; picks a random car from the guest's seeded garage."""
    recs = await db.car_records.find(
        {
            "user_id": user["user_id"],
            "sprite_image": {"$ne": None},
            "vehicle_type": {"$nin": [None, "", "None", "unknown", "n/a"]},
        },
        {"_id": 0},
    ).to_list(20)
    if not recs:
        raise HTTPException(status_code=404, detail="No demo vehicles available")
    import random
    r = random.choice(recs)
    return {
        "make": r.get("make"),
        "model": r.get("model"),
        "vehicle_type": r.get("vehicle_type") or "Car",
        "year": r.get("year"),
        "color": r.get("color"),
        "livery": r.get("livery"),
        "body_type": r.get("body_type"),
        "confidence": r.get("confidence") or "Demo",
        "sprite_image": r.get("sprite_image"),
        "original_image": r.get("original_image"),
    }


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

    record = CarRecord(
        user_id=user["user_id"],
        user_name=user.get("name") or user.get("email"),
        user_picture=user.get("picture"),
        vehicle_type=vtype if is_vehicle else "None",
        make=str(car.get("make", "Unknown")),
        model=str(car.get("model", "Unknown")),
        year=str(car.get("year")) if car.get("year") is not None else None,
        color=str(car.get("color")) if car.get("color") is not None else None,
        livery=(str(car.get("livery")).strip() or None) if car.get("livery") else None,
        body_type=str(car.get("body_type")) if car.get("body_type") is not None else None,
        confidence=str(car.get("confidence")) if car.get("confidence") is not None else None,
        description=str(car.get("description")) if car.get("description") is not None else None,
        hint=(str(car.get("hint")).strip() or None) if not is_vehicle and car.get("hint") else None,
        original_image=original_data_url,
        sprite_image=sprite,
        lat=lat_s,
        lng=lng_s,
        location_precision=prec,
        collected=False,
    )
    await db.car_records.insert_one(record.model_dump())

    # Recognition is not saved to the garage/feed until the user chooses to
    # "Collect" it. Badges are awarded at collect time.
    return {"record": record.model_dump(), "new_badges": []}
