"""Capture without AI: save a photo with hand-entered details, and scan such a photo later."""
from routes.geo import schedule_place_name
import asyncio
import base64
import io
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from pydantic import BaseModel, Field

from core.db import db
from core.filters import DERIVED_SET, make_lc
from core.deps import current_user
from core.ratelimit import enforce_ai_rate
from models.schemas import CarRecord, normalize_spotted_at
from services.ai import (
    ModerationUnavailable, blur_plate_regions, downscale_for_llm, fuzz_coord,
    moderate_user_text, moderation_error, openai_moderate_image_flagged, recognize_car,
)
from services.byok import decrypt_user_key
from services.gemini_client import UserKeyProblem
from services.images import validate_image, run_image, intake_upload, form_model
from services.vehicle_types import flag, looks_toy, normalize_vehicle_type

router = APIRouter()


class ManualCaptureRequest(BaseModel):
    image_base64: str
    vehicle_type: str = Field(min_length=1, max_length=40)
    is_toy: bool = False
    is_fictional: bool = False
    make: str = Field(min_length=1, max_length=60)
    model: str = Field(min_length=1, max_length=80)
    year: Optional[str] = Field(default=None, max_length=12)
    trim: Optional[str] = Field(default=None, max_length=60)
    color: Optional[str] = Field(default=None, max_length=40)
    # Plate areas the person marked, as [ymin, xmin, ymax, xmax] on a 0-1000 grid.
    blur_boxes: List[List[float]] = Field(default_factory=list, max_length=12)
    lat: Optional[float] = None
    lng: Optional[float] = None
    location_precision: Optional[str] = "exact"
    spotted_at: Optional[str] = None


def _clean(v: Optional[str]) -> Optional[str]:
    v = " ".join((v or "").split())
    return v or None


def _upright_without_metadata(b64: str) -> str:
    from PIL import Image, ImageOps
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(base64.b64decode(b64)))).convert("RGB")
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return base64.b64encode(out.getvalue()).decode()


async def _require_safe_photo(b64: str):
    try:
        flagged = await openai_moderate_image_flagged(await run_image(downscale_for_llm, b64))
    except ModerationUnavailable:
        raise HTTPException(status_code=503, detail="Our safety check is temporarily unavailable. Please try again in a moment.")
    if flagged:
        raise HTTPException(status_code=400, detail="This photo can't be used. Please submit a safe photo of a vehicle.")


@router.post("/capture/manual")
async def capture_manual(req: ManualCaptureRequest, request: Request, user: dict = Depends(current_user)):
    return await _capture(req, request, user, lambda: run_image(validate_image, req.image_base64, "photo"))


@router.post("/capture/manual/upload")
async def capture_manual_upload(request: Request, image: UploadFile = File(...), payload: str = Form("{}"),
                                user: dict = Depends(current_user)):
    """Multipart twin of /capture/manual (Phase 21, REQ-240)."""
    return await _capture(form_model(ManualCaptureRequest, payload), request, user, lambda: intake_upload(image))


async def _capture(req: ManualCaptureRequest, request: Request, user: dict, intake):
    if user.get("is_guest"):
        raise HTTPException(status_code=403, detail="Create a free account to add vehicles.")
    await enforce_ai_rate(user["user_id"], request)
    clean_b64 = await intake()
    fields = {k: _clean(getattr(req, k)) for k in ("make", "model", "year", "trim", "color")}
    if not fields["make"] or not fields["model"]:
        raise HTTPException(status_code=400, detail="Please enter a make and model.")
    allowed, reason = await moderate_user_text(
        " / ".join(v for v in fields.values() if v), "Those details aren't allowed. Please edit them and try again.")
    if not allowed:
        raise moderation_error("details", reason)
    await _require_safe_photo(clean_b64)
    # Match what the browser showed (EXIF rotation) and drop hidden metadata such as GPS before blurring.
    clean_b64 = await run_image(_upright_without_metadata, clean_b64)
    boxes = [{"box_2d": b} for b in req.blur_boxes if len(b) == 4]
    stored_b64 = await run_image(blur_plate_regions, clean_b64, boxes)
    if boxes and stored_b64 == clean_b64:
        # Never publish a plate the person asked us to hide.
        raise HTTPException(status_code=400, detail="We couldn't blur the plates you marked. Please try again, or mark them again.")

    lat_s = lng_s = prec = place = None
    if req.lat is not None and req.lng is not None:
        prec = (req.location_precision or "exact").lower()
        lat_s, lng_s = fuzz_coord(req.lat, req.lng) if prec == "obscured" else (req.lat, req.lng)
    place = None  # filled in the background after the save (Phase 19, Nominatim limiter)

    await db.car_records.delete_many({"user_id": user["user_id"], "collected": False})
    record = CarRecord(
        user_id=user["user_id"], user_name=user.get("name") or user.get("email"), user_picture=user.get("picture"),
        user_avatar_frame=user.get("avatar_frame"),
        vehicle_type=normalize_vehicle_type(req.vehicle_type), make=fields["make"], model=fields["model"],
        is_toy=req.is_toy or looks_toy(req.vehicle_type), is_fictional=req.is_fictional,
        year=fields["year"], trim=fields["trim"], color=fields["color"],
        original_image=f"data:image/jpeg;base64,{stored_b64}", sprite_status="skipped", scanned=False,
        lat=lat_s, lng=lng_s, location_precision=prec, place_name=place, spotted_at=normalize_spotted_at(req.spotted_at), collected=False,
    )
    doc = record.model_dump()
    if lat_s is not None and lng_s is not None:
        doc["geo"] = {"type": "Point", "coordinates": [lng_s, lat_s]}
    doc.setdefault("heart_count", 0)
    doc["make_lc"] = make_lc(doc.get("make"))
    if lat_s is not None:
        doc["place_pending"] = True
    await db.car_records.insert_one(doc)
    schedule_place_name("car_records", doc["id"], lat_s, lng_s)
    await db.car_records.update_one({"id": doc["id"]}, [DERIVED_SET])
    doc.pop("_id", None)
    return {"record": doc}


@router.post("/garage/{record_id}/scan-photo")
async def scan_saved_photo(record_id: str, request: Request, user: dict = Depends(current_user)):
    """Run AI identification on a manually-added vehicle's photo; its details are replaced and it becomes Scanned."""
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if doc.get("scanned", True):
        return {"record": doc}
    api_key = decrypt_user_key(user)
    if not api_key:
        raise HTTPException(status_code=403, detail={
            "code": "own_key_required", "message": "Add your own Gemini API key in Settings to scan photos."})
    await enforce_ai_rate(user["user_id"], request)
    from services.storage import load_bytes_mime_sync, store_if, delete_values
    loaded = await asyncio.to_thread(load_bytes_mime_sync, doc.get("original_image"))
    if not loaded:
        raise HTTPException(status_code=400, detail="This vehicle's photo couldn't be loaded.")
    b64 = base64.b64encode(loaded[0]).decode()
    try:
        car = await recognize_car(await run_image(downscale_for_llm, b64), api_key=api_key)
    except UserKeyProblem as e:
        raise HTTPException(status_code=400, detail={"code": "own_key", "message": str(e)})
    from services.ai import MODERATION_UNAVAILABLE_MSG, moderate_recognition
    text_ok, text_reason = await moderate_recognition(car)
    if not text_ok:
        raise HTTPException(status_code=503 if text_reason == MODERATION_UNAVAILABLE_MSG else 400, detail=text_reason)
    vtype = str(car.get("vehicle_type") or "").strip()
    if vtype.lower() in ("", "none", "unknown", "n/a", "null"):
        raise HTTPException(status_code=422, detail="The AI couldn't find a vehicle in this photo, so your details were kept.")

    def _opt(k):
        v = car.get(k)
        return (str(v).strip() or None) if v not in (None, "") else None

    update = {
        "scanned": True, "vehicle_type": normalize_vehicle_type(vtype),
        "is_toy": flag(car.get("is_toy")) or looks_toy(vtype), "is_fictional": flag(car.get("is_fictional")),
        "make": str(car.get("make") or doc["make"]), "model": str(car.get("model") or doc["model"]),
        **{k: _opt(k) for k in ("year", "trim", "color", "livery", "body_type", "confidence",
                                "description", "year_range", "generation")},
    }
    if car.get("plate_boxes"):
        blurred = await run_image(blur_plate_regions, b64, car.get("plate_boxes"))
        new_url = await store_if(doc.get("collected"), f"originals/{user['user_id']}", f"data:image/jpeg;base64,{blurred}")
        if new_url and new_url != doc.get("original_image"):
            update["original_image"] = new_url
            if doc.get("collected"):
                await delete_values([doc.get("original_image")])
    await db.car_records.update_one({"id": record_id, "user_id": user["user_id"]}, {"$set": update})
    return {"record": {**doc, **update}}
