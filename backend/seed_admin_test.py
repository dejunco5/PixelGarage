"""Seed one real test record into the admin garage so both info-page paragraphs
(the per-vehicle blurb + the encyclopedic summary) can be reviewed. Runs the
actual combined recognition call so photo_description is generated for real."""
import asyncio
import base64
from datetime import datetime, timezone

import httpx

from core.db import db
from models.schemas import CarRecord
from services.ai import downscale_for_llm, recognize_car, generate_sprite

ADMIN_EMAIL = "darkeyedjunco510@icloud.com"
PHOTO_URL = (
    "https://images.unsplash.com/photo-1582258514015-1be36bef6e19"
    "?crop=entropy&cs=srgb&fm=jpg&ixlib=rb-4.1.0&q=85&w=1200"
)


async def main():
    admin = await db.users.find_one({"email": ADMIN_EMAIL}, {"user_id": 1, "name": 1, "picture": 1})
    if not admin:
        print("Admin not found")
        return

    async with httpx.AsyncClient(timeout=30) as cx:
        resp = await cx.get(PHOTO_URL)
        resp.raise_for_status()
        clean_b64 = base64.b64encode(resp.content).decode("utf-8")

    print("Recognizing (combined call)…")
    car = await recognize_car(downscale_for_llm(clean_b64))
    print("  make/model:", car.get("make"), car.get("model"), car.get("year"), "|", car.get("color"))
    print("  description     :", car.get("description"))
    print("  photo_description:", car.get("photo_description"))

    print("Generating sprite…")
    sprite = await generate_sprite(clean_b64, car)

    vtype = str(car.get("vehicle_type", "") or "").strip() or "Car"
    is_vehicle = vtype.lower() not in ("", "none", "unknown", "n/a", "null")

    # Remove any prior test record for this vehicle so re-runs stay idempotent.
    await db.car_records.delete_many({
        "user_id": admin["user_id"], "make": str(car.get("make")), "model": str(car.get("model")),
        "seed_admin_test": True,
    })

    record = CarRecord(
        user_id=admin["user_id"],
        user_name=admin.get("name"),
        user_picture=admin.get("picture"),
        vehicle_type=vtype if is_vehicle else "Car",
        make=str(car.get("make", "Unknown")),
        model=str(car.get("model", "Unknown")),
        year=str(car.get("year")) if car.get("year") is not None else None,
        color=str(car.get("color")) if car.get("color") is not None else None,
        livery=(str(car.get("livery")).strip() or None) if car.get("livery") else None,
        body_type=str(car.get("body_type")) if car.get("body_type") is not None else None,
        confidence=str(car.get("confidence")) if car.get("confidence") is not None else None,
        description=str(car.get("description")) if car.get("description") is not None else None,
        vehicle_blurb=(str(car.get("photo_description")).strip() or None) if car.get("photo_description") else None,
        original_image=f"data:image/jpeg;base64,{clean_b64}",
        sprite_image=sprite,
        collected=True,
        owned=True,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    doc = record.model_dump()
    doc["seed_admin_test"] = True
    await db.car_records.insert_one(doc)
    print("Seeded admin test record:", record.id, "| sprite:", "yes" if sprite else "NO")


if __name__ == "__main__":
    asyncio.run(main())
