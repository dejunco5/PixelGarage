from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import re
import json
import base64
import logging
import uuid
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime, timezone, timedelta

from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
from emergentintegrations.payments.stripe.checkout import (
    StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest,
)
from PIL import Image
import io

import auth as auth_mod
from badges import BADGES, evaluate_badges

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY')

# Pro / monetization config (server-defined; never trust client for amounts)
FREE_SCAN_LIMIT = 20            # scans per calendar month for free users
PRO_DAYS = 30                   # days of Pro granted per payment
PRO_PACKAGES = {"pro_monthly": 3.99}  # USD, fixed server-side

VISION_MODEL = "gemini-3.1-pro-preview"
IMAGE_MODEL = "gemini-3.1-flash-image-preview"

app = FastAPI()
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class RecognizeRequest(BaseModel):
    image_base64: str  # raw base64 (no data URL prefix)
    lat: Optional[float] = None
    lng: Optional[float] = None
    location_precision: Optional[str] = "exact"  # "exact" | "obscured"


class CarRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_picture: Optional[str] = None
    vehicle_type: Optional[str] = "Car"
    make: str
    model: str
    year: Optional[str] = None
    color: Optional[str] = None
    body_type: Optional[str] = None
    confidence: Optional[str] = None
    description: Optional[str] = None
    original_image: str  # data URL
    sprite_image: Optional[str] = None  # data URL
    lat: Optional[float] = None
    lng: Optional[float] = None
    location_precision: Optional[str] = None
    collected: bool = False  # only collected scans appear in garage/feed/map
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str = Field(min_length=1)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class VehicleInfoRequest(BaseModel):
    make: str
    model: str
    year: Optional[str] = None
    vehicle_type: Optional[str] = "Car"


class GoogleSessionRequest(BaseModel):
    session_id: str


class DreamCar(BaseModel):
    make: Optional[str] = None
    model: Optional[str] = None


class HomeLocation(BaseModel):
    name: str
    lat: Optional[float] = None
    lng: Optional[float] = None


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=60)
    picture: Optional[str] = None  # avatar path (/avatars/..) or base64 data URL
    bio: Optional[str] = Field(default=None, max_length=250)
    dream_car: Optional[DreamCar] = None
    home_location: Optional[HomeLocation] = None
    email: Optional[EmailStr] = None
    current_password: Optional[str] = None


async def current_user(request: Request) -> dict:
    return await auth_mod.get_current_user(request, db)


def strip_data_url(b64: str) -> str:
    if "," in b64 and b64.strip().startswith("data:"):
        return b64.split(",", 1)[1]
    return b64


def fuzz_coord(lat: float, lng: float):
    """Offset (~up to ~500m) and round coordinates for privacy."""
    import random
    jlat = round(lat + random.uniform(-0.004, 0.004), 3)
    jlng = round(lng + random.uniform(-0.004, 0.004), 3)
    return jlat, jlng


# Longest-edge target and JPEG quality tuned to the lowest settings that still
# give consistent vehicle make/model detection while minimizing token cost.
LLM_MAX_EDGE = 512
LLM_JPEG_QUALITY = 70


def downscale_for_llm(clean_b64: str) -> str:
    """Return a small, low-quality JPEG base64 to cut LLM token cost."""
    try:
        raw = base64.b64decode(clean_b64)
        img = Image.open(io.BytesIO(raw))
        img = img.convert("RGB")
        w, h = img.size
        longest = max(w, h)
        if longest > LLM_MAX_EDGE:
            scale = LLM_MAX_EDGE / float(longest)
            img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=LLM_JPEG_QUALITY, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        logger.error(f"Downscale failed, using original: {e}")
        return clean_b64


def extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except Exception:
        return {}


async def recognize_car(image_b64: str) -> dict:
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"recognize-{uuid.uuid4()}",
        system_message=(
            "You are an expert vehicle identification system covering ALL vehicle types "
            "(cars, motorcycles, trucks, buses, vans, airplanes, helicopters, trains, boats/ships, "
            "tractors and other machinery). Given a photo, identify the vehicle as accurately as "
            "possible and respond ONLY with strict JSON."
        ),
    ).with_model("gemini", VISION_MODEL)

    prompt = (
        "Identify the vehicle in this image. Respond ONLY with a JSON object using exactly these keys: "
        '"vehicle_type", "make", "model", "year", "color", "body_type", "confidence", "description". '
        '"vehicle_type" MUST be one of exactly: '
        '"Car", "Motorcycle", "Truck", "Bus", "Van", "Airplane", "Helicopter", "Train", "Boat", "Tractor", "Other". '
        "'make' is the manufacturer/brand (use \"Unknown\" if unclear), 'model' the model name. "
        "'year' is a best-guess year or range. 'confidence' is one of Low/Medium/High. "
        "'description' is one short, general sentence about the make and model overall (its typical "
        "characteristics, reputation, or category) — NOT a description of this specific pictured vehicle "
        "(do not mention its color, livery, angle, background or condition). "
        "If NO vehicle is visible at all, set vehicle_type to \"None\" and make and model to \"Unknown\"."
    )
    msg = UserMessage(text=prompt, file_contents=[ImageContent(image_b64)])
    try:
        resp = await chat.send_message(msg)
    except Exception as e:
        err = str(e)
        logger.error(f"Recognition LLM call failed: {err}")
        if "Budget has been exceeded" in err or "budget" in err.lower():
            raise HTTPException(
                status_code=402,
                detail="AI credits exhausted. Top up your Universal Key (Profile → Universal Key → Add Balance) and try again.",
            )
        raise HTTPException(status_code=502, detail="AI recognition service is unavailable right now. Please try again.")
    data = extract_json(resp if isinstance(resp, str) else str(resp))
    if not data:
        raise HTTPException(status_code=502, detail="Could not identify the vehicle from the image.")
    return data


async def generate_sprite(image_b64: str, car: dict) -> Optional[str]:
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"sprite-{uuid.uuid4()}",
        system_message="You are a professional pixel-art sprite artist.",
    ).with_model("gemini", IMAGE_MODEL).with_params(modalities=["image", "text"])

    vtype = car.get("vehicle_type", "") or "vehicle"
    descriptor = f"{car.get('year','')} {car.get('color','')} {car.get('make','')} {car.get('model','')}".strip()
    prompt = (
        f"Create a clean, high-definition retro pixel art sprite of this exact {vtype.lower()} "
        f"(a {descriptor}). Render it from a three-quarter (3/4) FRONT angle viewed slightly from "
        f"ABOVE (looking down at the front-left corner), showing the front face of the {vtype.lower()}. "
        f"Strong cel-shaded video-game style: bold outlines, flat cel-shaded color bands with only a few "
        f"distinct shades, hard-edged specular highlights, crisp aliased pixel edges (not photorealistic, "
        f"no smooth gradients), vibrant colors matching the real vehicle. "
        f"Center the {vtype.lower()} on a flat solid dark background. No text, no watermark, single vehicle."
    )
    msg = UserMessage(text=prompt, file_contents=[ImageContent(image_b64)])
    try:
        _, images = await chat.send_message_multimodal_response(msg)
    except Exception as e:
        logger.error(f"Sprite generation failed: {e}")
        return None
    if images:
        img = images[0]
        return f"data:{img['mime_type']};base64,{img['data']}"
    return None


@api_router.get("/")
async def root():
    return {"message": "Pixel Garage API"}


# ---------------- Auth ----------------

MAX_FAILED = 5
LOCKOUT_MIN = 15


def user_is_pro(user: dict) -> bool:
    pu = user.get("pro_until")
    if not pu:
        return False
    if isinstance(pu, str):
        try:
            pu = datetime.fromisoformat(pu)
        except Exception:
            return False
    if pu.tzinfo is None:
        pu = pu.replace(tzinfo=timezone.utc)
    return pu > datetime.now(timezone.utc)


def month_start() -> str:
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


async def scans_this_month(user_id: str) -> int:
    return await db.scan_events.count_documents(
        {"user_id": user_id, "created_at": {"$gte": month_start()}}
    )


def public_user(user: dict) -> dict:
    return {
        "user_id": user.get("user_id"),
        "email": user.get("email"),
        "name": user.get("name"),
        "picture": user.get("picture"),
        "auth_provider": user.get("auth_provider"),
        "is_pro": user_is_pro(user),
        "pro_until": user.get("pro_until"),
        "bio": user.get("bio"),
        "dream_car": user.get("dream_car"),
        "home_location": user.get("home_location"),
    }


@api_router.post("/auth/register")
async def register(req: RegisterRequest, response: Response):
    email = req.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    doc = {
        "user_id": user_id,
        "email": email,
        "name": req.name.strip(),
        "picture": None,
        "password_hash": auth_mod.hash_password(req.password),
        "auth_provider": "email",
        "earned_badges": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(doc)
    token = await auth_mod.create_session(db, user_id)
    auth_mod.set_session_cookie(response, token)
    return public_user(doc)


@api_router.post("/auth/login")
async def login(req: LoginRequest, request: Request, response: Response):
    email = req.email.lower().strip()
    # Real client IP: behind k8s ingress request.client.host is the pod IP, so
    # prefer the first hop of X-Forwarded-For to keep the lockout counter consistent.
    xff = request.headers.get("x-forwarded-for", "")
    ip = xff.split(",")[0].strip() if xff else (request.client.host if request.client else "unknown")
    identifier = f"{ip}:{email}"
    attempt = await db.login_attempts.find_one({"identifier": identifier})
    if attempt and attempt.get("count", 0) >= MAX_FAILED:
        last = attempt.get("last")
        if isinstance(last, str):
            last = datetime.fromisoformat(last)
        if last and last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        if last and (datetime.now(timezone.utc) - last).total_seconds() < LOCKOUT_MIN * 60:
            raise HTTPException(status_code=429, detail="Too many failed attempts. Try again in 15 minutes.")

    user = await db.users.find_one({"email": email})
    if not user or not user.get("password_hash") or not auth_mod.verify_password(req.password, user["password_hash"]):
        await db.login_attempts.update_one(
            {"identifier": identifier},
            {"$inc": {"count": 1}, "$set": {"last": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    await db.login_attempts.delete_one({"identifier": identifier})
    token = await auth_mod.create_session(db, user["user_id"])
    auth_mod.set_session_cookie(response, token)
    return public_user(user)


@api_router.post("/auth/google-session")
async def google_session(req: GoogleSessionRequest, response: Response):
    data = await auth_mod.fetch_emergent_user(req.session_id)
    email = data["email"].lower().strip()
    existing = await db.users.find_one({"email": email})
    if existing:
        user_id = existing["user_id"]
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {"name": data.get("name"), "picture": data.get("picture")}},
        )
    else:
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        await db.users.insert_one({
            "user_id": user_id,
            "email": email,
            "name": data.get("name"),
            "picture": data.get("picture"),
            "password_hash": None,
            "auth_provider": "google",
            "earned_badges": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    token = await auth_mod.create_session(db, user_id, token=data.get("session_token"))
    auth_mod.set_session_cookie(response, token)
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    return public_user(user)


@api_router.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get(auth_mod.COOKIE_NAME)
    if token:
        await db.user_sessions.delete_one({"session_token": token})
    auth_mod.clear_session_cookie(response)
    return {"ok": True}


@api_router.get("/auth/me")
async def me(user: dict = Depends(current_user)):
    data = public_user(user)
    used = await scans_this_month(user["user_id"])
    data["scans_used"] = used
    data["scan_limit"] = None if data["is_pro"] else FREE_SCAN_LIMIT
    return data


# ---------------- Recognition ----------------


@api_router.post("/recognize")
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
        body_type=str(car.get("body_type")) if car.get("body_type") is not None else None,
        confidence=str(car.get("confidence")) if car.get("confidence") is not None else None,
        description=str(car.get("description")) if car.get("description") is not None else None,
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


@api_router.post("/garage/{record_id}/collect")
async def collect_record(record_id: str, user: dict = Depends(current_user)):
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")

    if not doc.get("collected"):
        await db.car_records.update_one(
            {"id": record_id, "user_id": user["user_id"]}, {"$set": {"collected": True}}
        )
        doc["collected"] = True

    # Recompute badges over the user's collected records and detect new ones.
    records = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}},
        {"_id": 0, "make": 1, "model": 1, "vehicle_type": 1},
    ).to_list(1000)
    earned = evaluate_badges(records)
    previous = set(user.get("earned_badges", []))
    new_ids = earned - previous
    if earned != previous:
        await db.users.update_one(
            {"user_id": user["user_id"]}, {"$set": {"earned_badges": sorted(earned)}}
        )
    new_badges = [b for b in BADGES if b["id"] in new_ids]

    return {"record": doc, "new_badges": new_badges}


@api_router.get("/garage", response_model=List[CarRecord])
async def get_garage(user: dict = Depends(current_user)):
    docs = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}}, {"_id": 0}
    ).sort("created_at", -1).to_list(500)
    return docs


@api_router.get("/garage/{record_id}", response_model=CarRecord)
async def get_record(record_id: str, user: dict = Depends(current_user)):
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    return doc


@api_router.delete("/garage/{record_id}")
async def delete_record(record_id: str, user: dict = Depends(current_user)):
    res = await db.car_records.delete_one({"id": record_id, "user_id": user["user_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
    # Recompute badges after deletion.
    records = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}},
        {"_id": 0, "make": 1, "model": 1, "vehicle_type": 1},
    ).to_list(1000)
    await db.users.update_one(
        {"user_id": user["user_id"]}, {"$set": {"earned_badges": sorted(evaluate_badges(records))}}
    )
    return {"deleted": True}


@api_router.get("/profile")
async def get_profile(user: dict = Depends(current_user)):
    records = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}},
        {"_id": 0, "make": 1, "model": 1, "created_at": 1},
    ).to_list(1000)
    known = [r for r in records if str(r.get("make", "")).lower() not in ("", "unknown")]
    unique_makes = {str(r.get("make", "")).strip().lower() for r in known}
    unique_models = {
        (str(r.get("make", "")).strip().lower(), str(r.get("model", "")).strip().lower())
        for r in known
    }
    earned = set(user.get("earned_badges", []))
    badges = [{**b, "earned": b["id"] in earned} for b in BADGES]
    return {
        "user": public_user(user),
        "stats": {
            "total_scans": len(known),
            "unique_makes": len(unique_makes),
            "unique_models": len(unique_models),
            "badges_earned": len(earned),
            "badges_total": len(BADGES),
        },
        "badges": badges,
    }


@api_router.put("/profile")
async def update_profile(req: ProfileUpdate, user: dict = Depends(current_user)):
    updates = {}

    # Email change requires current-password verification (email accounts only).
    if req.email is not None:
        new_email = req.email.lower().strip()
        if new_email != (user.get("email") or "").lower():
            full = await db.users.find_one({"user_id": user["user_id"]})
            if user.get("auth_provider") != "email" or not full or not full.get("password_hash"):
                raise HTTPException(
                    status_code=400,
                    detail="Email can only be changed on password-based accounts.",
                )
            if not req.current_password or not auth_mod.verify_password(
                req.current_password, full["password_hash"]
            ):
                raise HTTPException(status_code=403, detail="Incorrect password.")
            existing = await db.users.find_one({"email": new_email})
            if existing and existing.get("user_id") != user["user_id"]:
                raise HTTPException(status_code=409, detail="That email is already in use.")
            updates["email"] = new_email

    if req.name is not None:
        name = req.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Driver name cannot be empty.")
        updates["name"] = name
    if req.picture is not None:
        updates["picture"] = req.picture
    if req.bio is not None:
        updates["bio"] = req.bio.strip()
    if req.dream_car is not None:
        updates["dream_car"] = req.dream_car.model_dump()
    if req.home_location is not None:
        updates["home_location"] = req.home_location.model_dump()

    if updates:
        await db.users.update_one({"user_id": user["user_id"]}, {"$set": updates})
        # Propagate name/avatar changes to all of this user's scans (feed/garage/map).
        propagate = {}
        if "name" in updates:
            propagate["user_name"] = updates["name"]
        if "picture" in updates:
            propagate["user_picture"] = updates["picture"]
        if propagate:
            await db.car_records.update_many(
                {"user_id": user["user_id"]}, {"$set": propagate}
            )

    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return public_user(fresh)


@api_router.get("/users/{user_id}/public")
async def public_profile(user_id: str, _: dict = Depends(current_user)):
    u = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    if not u:
        raise HTTPException(status_code=404, detail="Driver not found")
    earned = set(u.get("earned_badges", []))
    badges = [b for b in BADGES if b["id"] in earned]
    records = await db.car_records.find(
        {"user_id": user_id, "collected": {"$ne": False}}, {"_id": 0, "make": 1}
    ).to_list(1000)
    known = [
        r for r in records
        if str(r.get("make", "")).lower() not in ("", "unknown", "none")
    ]
    home = u.get("home_location")
    return {
        "user_id": user_id,
        "name": u.get("name"),
        "picture": u.get("picture"),
        "bio": u.get("bio"),
        "dream_car": u.get("dream_car"),
        "home_location": {"name": home.get("name")} if home and home.get("name") else None,
        "badges": badges,
        "total_collected": len(known),
    }


@api_router.get("/badges")
async def list_badges():
    return BADGES


async def generate_vehicle_info(make: str, model: str, year: str, vtype: str) -> dict:
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"vinfo-{uuid.uuid4()}",
        system_message=(
            "You are an automotive and vehicle encyclopedia covering ALL vehicle types "
            "(cars, motorcycles, trucks, airplanes, boats, trains, tractors, etc.). Provide "
            "accurate, concise, factual reference information. Respond ONLY with strict JSON."
        ),
    ).with_model("gemini", VISION_MODEL)

    yr = f" ({year})" if year else ""
    prompt = (
        f"Provide reference information about this {vtype.lower()}: {make} {model}{yr}. "
        "Respond ONLY with a JSON object with exactly these keys: "
        "'specs' (array of 5-8 objects, each {\"label\": <short label>, \"value\": <short value>}, "
        "of the most relevant technical specifications for this kind of vehicle. For cars prefer: "
        "Horsepower, Top speed, 0-60 mph, Price (MSRP range), Engine, Drivetrain, Fuel economy or Range, "
        "Body style, Country of origin, Production years. Adapt sensibly for other vehicle types "
        "(e.g. aircraft: cruise speed, range, passenger capacity, engines; boats: length, top speed, capacity). "
        "Keep values short, e.g. '400 hp', '155 mph', '3.9 s', '$45,000-$60,000'), "
        "'summary' (ONE encyclopedic paragraph of about 4-6 sentences, Wikipedia-style: what it is, brief "
        "history, notable traits, and current status), "
        "'fun_facts' (array of 2-3 short, genuinely interesting facts, each a single sentence). "
        "If uncertain about a spec, give a reasonable typical estimate rather than omitting it. "
        "Do not include markdown or any text outside the JSON."
    )
    resp = await chat.send_message(UserMessage(text=prompt))
    data = extract_json(resp if isinstance(resp, str) else str(resp))
    specs = data.get("specs") or []
    clean_specs = [
        {"label": str(s.get("label", "")).strip(), "value": str(s.get("value", "")).strip()}
        for s in specs
        if isinstance(s, dict) and s.get("label") and s.get("value")
    ]
    facts = [str(f).strip() for f in (data.get("fun_facts") or []) if str(f).strip()]
    return {
        "specs": clean_specs,
        "summary": str(data.get("summary", "")).strip(),
        "fun_facts": facts[:3],
    }


@api_router.post("/vehicle-info")
async def vehicle_info(req: VehicleInfoRequest, _: dict = Depends(current_user)):
    make = (req.make or "").strip()
    model = (req.model or "").strip()
    key = f"{make}|{model}".lower()
    cached = await db.vehicle_info.find_one({"key": key}, {"_id": 0})
    if cached and cached.get("specs"):
        return {
            "make": make,
            "model": model,
            "specs": cached.get("specs", []),
            "summary": cached.get("summary", ""),
            "fun_facts": cached.get("fun_facts", []),
            "from_cache": True,
        }

    info = await generate_vehicle_info(make, model, req.year or "", req.vehicle_type or "Car")
    doc = {
        "key": key,
        "make": make,
        "model": model,
        "vehicle_type": req.vehicle_type or "Car",
        "specs": info["specs"],
        "summary": info["summary"],
        "fun_facts": info["fun_facts"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.vehicle_info.update_one({"key": key}, {"$set": doc}, upsert=True)
    return {
        "make": make,
        "model": model,
        "specs": info["specs"],
        "summary": info["summary"],
        "fun_facts": info["fun_facts"],
        "from_cache": False,
    }


# ---------------- Community: Feed & Map ----------------

# Any collected record that produced a sprite is a recognized vehicle.
KNOWN_FILTER = {"sprite_image": {"$ne": None}, "collected": {"$ne": False}}


@api_router.get("/feed")
async def get_feed(limit: int = 30, skip: int = 0, _: dict = Depends(current_user)):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)
    docs = await db.car_records.find(KNOWN_FILTER, {"_id": 0}).sort(
        "created_at", -1
    ).skip(skip).limit(limit).to_list(limit)
    # Normalize legacy records that predate the location/user_name fields.
    for d in docs:
        d.setdefault("user_name", None)
        d.setdefault("vehicle_type", "Car")
        d.setdefault("lat", None)
        d.setdefault("lng", None)
        d.setdefault("location_precision", None)
    return docs


@api_router.get("/map/points")
async def map_points(_: dict = Depends(current_user)):
    query = {**KNOWN_FILTER, "lat": {"$ne": None}, "lng": {"$ne": None}}
    docs = await db.car_records.find(
        query, {"_id": 0, "original_image": 0, "sprite_image": 0}
    ).sort("created_at", -1).limit(1000).to_list(1000)
    for d in docs:
        d.setdefault("vehicle_type", "Car")  # legacy records predate vehicle_type
    return docs


@api_router.get("/public/scan/{record_id}")
async def public_scan(record_id: str, _: dict = Depends(current_user)):
    doc = await db.car_records.find_one({"id": record_id, "collected": {"$ne": False}}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Scan not found")
    return doc


# ---------------- Payments (Stripe) : Pro upgrade ----------------


class CheckoutRequest(BaseModel):
    package_id: str
    origin_url: str


async def grant_pro(user_id: str):
    """Extend the user's Pro window by PRO_DAYS from now (or from current expiry)."""
    user = await db.users.find_one({"user_id": user_id})
    if not user:
        return
    now = datetime.now(timezone.utc)
    base = now
    cur = user.get("pro_until")
    if cur:
        if isinstance(cur, str):
            try:
                cur = datetime.fromisoformat(cur)
            except Exception:
                cur = None
        if cur:
            if cur.tzinfo is None:
                cur = cur.replace(tzinfo=timezone.utc)
            if cur > now:
                base = cur
    new_until = (base + timedelta(days=PRO_DAYS)).isoformat()
    await db.users.update_one({"user_id": user_id}, {"$set": {"pro_until": new_until}})


async def process_paid_session(session_id: str):
    """Idempotently mark a transaction paid and grant Pro exactly once."""
    txn = await db.payment_transactions.find_one({"session_id": session_id})
    if not txn or txn.get("payment_status") == "paid":
        return
    await db.payment_transactions.update_one(
        {"session_id": session_id}, {"$set": {"payment_status": "paid", "status": "complete"}}
    )
    if txn.get("user_id"):
        await grant_pro(txn["user_id"])


@api_router.post("/payments/checkout")
async def create_checkout(req: CheckoutRequest, http_request: Request, user: dict = Depends(current_user)):
    if req.package_id not in PRO_PACKAGES:
        raise HTTPException(status_code=400, detail="Invalid package")
    amount = float(PRO_PACKAGES[req.package_id])

    host_url = str(http_request.base_url)
    webhook_url = f"{host_url}api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)

    origin = req.origin_url.rstrip("/")
    success_url = f"{origin}/pro?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/pro"
    metadata = {"user_id": user["user_id"], "package_id": req.package_id, "purpose": "pro_upgrade"}

    checkout_req = CheckoutSessionRequest(
        amount=amount, currency="usd", success_url=success_url, cancel_url=cancel_url, metadata=metadata
    )
    session: CheckoutSessionResponse = await stripe_checkout.create_checkout_session(checkout_req)

    await db.payment_transactions.insert_one({
        "session_id": session.session_id,
        "user_id": user["user_id"],
        "email": user.get("email"),
        "package_id": req.package_id,
        "amount": amount,
        "currency": "usd",
        "metadata": metadata,
        "status": "initiated",
        "payment_status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"url": session.url, "session_id": session.session_id}


@api_router.get("/payments/status/{session_id}")
async def checkout_status(session_id: str, user: dict = Depends(current_user)):
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
    status: CheckoutStatusResponse = await stripe_checkout.get_checkout_status(session_id)
    if status.payment_status == "paid":
        await process_paid_session(session_id)
    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return {
        "status": status.status,
        "payment_status": status.payment_status,
        "is_pro": user_is_pro(fresh) if fresh else False,
        "pro_until": fresh.get("pro_until") if fresh else None,
    }


@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
    try:
        result = await stripe_checkout.handle_webhook(body, request.headers.get("Stripe-Signature"))
    except Exception as e:
        logger.error(f"Stripe webhook error: {e}")
        raise HTTPException(status_code=400, detail="Invalid webhook")
    if getattr(result, "payment_status", None) == "paid" and getattr(result, "session_id", None):
        await process_paid_session(result.session_id)
    return {"received": True}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', 'http://localhost:3000').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    await db.users.create_index("email", unique=True)
    await db.users.create_index("user_id", unique=True)
    await db.user_sessions.create_index("session_token", unique=True)
    await db.car_records.create_index("user_id")
    await db.car_records.create_index("created_at")
    await db.login_attempts.create_index("identifier")
    # Seed a demo email/password account for testing.
    demo_email = os.environ.get("ADMIN_EMAIL")
    demo_password = os.environ.get("ADMIN_PASSWORD")
    if demo_email and demo_password:
        existing = await db.users.find_one({"email": demo_email.lower()})
        if not existing:
            await db.users.insert_one({
                "user_id": f"user_{uuid.uuid4().hex[:12]}",
                "email": demo_email.lower(),
                "name": "Demo Driver",
                "picture": None,
                "password_hash": auth_mod.hash_password(demo_password),
                "auth_provider": "email",
                "earned_badges": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        elif existing.get("password_hash") and not auth_mod.verify_password(demo_password, existing["password_hash"]):
            await db.users.update_one(
                {"email": demo_email.lower()},
                {"$set": {"password_hash": auth_mod.hash_password(demo_password)}},
            )


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
