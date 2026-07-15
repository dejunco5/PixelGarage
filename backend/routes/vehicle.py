from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from core.db import db
from core.deps import current_user
from models.schemas import VehicleInfoRequest
from services.ai import generate_vehicle_info

router = APIRouter()


@router.post("/vehicle-info")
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
