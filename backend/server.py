from fastapi import FastAPI, APIRouter, HTTPException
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
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone

from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
from PIL import Image
import io

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

VISION_MODEL = "gemini-3.1-pro-preview"
IMAGE_MODEL = "gemini-3.1-flash-image-preview"

app = FastAPI()
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class RecognizeRequest(BaseModel):
    image_base64: str  # raw base64 (no data URL prefix)


class CarRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    make: str
    model: str
    year: Optional[str] = None
    color: Optional[str] = None
    body_type: Optional[str] = None
    confidence: Optional[str] = None
    description: Optional[str] = None
    original_image: str  # data URL
    sprite_image: Optional[str] = None  # data URL
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def strip_data_url(b64: str) -> str:
    if "," in b64 and b64.strip().startswith("data:"):
        return b64.split(",", 1)[1]
    return b64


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
            "You are an expert automotive identification system. Given a photo of a car, "
            "identify it as accurately as possible and respond ONLY with strict JSON."
        ),
    ).with_model("gemini", VISION_MODEL)

    prompt = (
        "Identify the car in this image. Respond ONLY with a JSON object using exactly these keys: "
        '"make", "model", "year", "color", "body_type", "confidence", "description". '
        "'year' is a best-guess model year or range. 'confidence' is one of Low/Medium/High. "
        "'description' is one short sentence about the car. If no car is visible, set make and model to \"Unknown\"."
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
        raise HTTPException(status_code=502, detail="Could not identify the car from the image.")
    return data


async def generate_sprite(image_b64: str, car: dict) -> Optional[str]:
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"sprite-{uuid.uuid4()}",
        system_message="You are a professional pixel-art sprite artist.",
    ).with_model("gemini", IMAGE_MODEL).with_params(modalities=["image", "text"])

    descriptor = f"{car.get('year','')} {car.get('color','')} {car.get('make','')} {car.get('model','')}".strip()
    prompt = (
        f"Create a clean, high-definition, modern cell-shaded pixel art sprite of this exact car "
        f"(a {descriptor}). Render it as a crisp side-profile game sprite: bold cel-shaded coloring, "
        f"clean pixel edges, subtle highlights and shadows, vibrant colors matching the real car. "
        f"Center the car on a flat solid dark background. No text, no watermark, single vehicle."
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


@api_router.post("/recognize", response_model=CarRecord)
async def recognize(req: RecognizeRequest):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="LLM key not configured")

    clean_b64 = strip_data_url(req.image_base64)
    try:
        base64.b64decode(clean_b64, validate=True)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image data")

    # Downscaled/compressed copy sent to the AI models to reduce credit cost.
    llm_b64 = downscale_for_llm(clean_b64)

    car = await recognize_car(llm_b64)
    original_data_url = f"data:image/jpeg;base64,{clean_b64}"

    sprite = None
    if str(car.get("make", "")).lower() != "unknown":
        sprite = await generate_sprite(clean_b64, car)

    record = CarRecord(
        make=str(car.get("make", "Unknown")),
        model=str(car.get("model", "Unknown")),
        year=str(car.get("year")) if car.get("year") is not None else None,
        color=str(car.get("color")) if car.get("color") is not None else None,
        body_type=str(car.get("body_type")) if car.get("body_type") is not None else None,
        confidence=str(car.get("confidence")) if car.get("confidence") is not None else None,
        description=str(car.get("description")) if car.get("description") is not None else None,
        original_image=original_data_url,
        sprite_image=sprite,
    )
    await db.car_records.insert_one(record.model_dump())
    return record


@api_router.get("/history", response_model=List[CarRecord])
async def get_history():
    docs = await db.car_records.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return docs


@api_router.get("/history/{record_id}", response_model=CarRecord)
async def get_record(record_id: str):
    doc = await db.car_records.find_one({"id": record_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    return doc


@api_router.delete("/history/{record_id}")
async def delete_record(record_id: str):
    res = await db.car_records.delete_one({"id": record_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
    return {"deleted": True}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
