import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from core.db import db
from core.deps import current_user
from models.schemas import VehicleInfoRequest
from services.ai import generate_vehicle_info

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
async def vehicle_info(req: VehicleInfoRequest, _: dict = Depends(current_user)):
    make = (req.make or "").strip()
    model = (req.model or "").strip()
    mm_key = f"{make}|{model}".lower()
    ryear = _year_int(req.year)

    # Cache is generation-aware: reuse an entry only when the requested year falls
    # within that generation's production range (so a 1980 F-150 and a 2021 F-150
    # get distinct encyclopedia entries).
    if ryear is not None:
        cached = await db.vehicle_info.find_one(
            {
                "make_model_key": mm_key,
                "year_start": {"$lte": ryear},
                "year_end": {"$gte": ryear},
                "specs": {"$exists": True, "$ne": []},
            },
            {"_id": 0},
        )
    else:
        # Year unknown — reuse any prior generation entry for this make/model.
        cached = await db.vehicle_info.find_one(
            {"make_model_key": mm_key, "specs": {"$exists": True, "$ne": []}},
            {"_id": 0},
        )
    if cached and cached.get("specs"):
        return _payload(cached, True)

    info = await generate_vehicle_info(make, model, req.year or "", req.vehicle_type or "Car")
    year_range = info.get("year_range") or (req.year or "")
    ys, ye = _range_bounds(year_range, req.year)
    doc = {
        "key": f"{mm_key}|{ys}-{ye}",
        "make_model_key": mm_key,
        "year_range": year_range,
        "generation": info.get("generation", ""),
        "year_start": ys,
        "year_end": ye,
        "make": make,
        "model": model,
        "vehicle_type": req.vehicle_type or "Car",
        "specs": info["specs"],
        "summary": info["summary"],
        "fun_facts": info["fun_facts"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.vehicle_info.update_one({"key": doc["key"]}, {"$set": doc}, upsert=True)
    return _payload(doc, False)
