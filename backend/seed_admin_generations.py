"""Seed the admin garage with TWO generations of the same make/model (Ford
Mustang: a classic '60s fastback and a modern one) via the real combined
recognition + sprite, so generation-specific blurbs and the generation label
can be reviewed side by side."""
import asyncio
import base64
from datetime import datetime, timezone

import httpx

from core.db import db
from models.schemas import CarRecord
from services.ai import downscale_for_llm, recognize_car, generate_sprite

ADMIN_EMAIL = "darkeyedjunco510@icloud.com"
PHOTOS = [
    # Classic ~1960s Mustang fastback
    "https://images.unsplash.com/photo-1591293836027-e05b48473b67?crop=entropy&cs=srgb&fm=jpg&ixlib=rb-4.1.0&q=85&w=1200",
    # Modern Mustang
    "https://images.pexels.com/photos/29615596/pexels-photo-29615596.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=800&w=1200",
]


async def seed_one(admin, url):
    async with httpx.AsyncClient(timeout=30) as cx:
        resp = await cx.get(url)
        resp.raise_for_status()
        clean_b64 = base64.b64encode(resp.content).decode("utf-8")

    car = await recognize_car(downscale_for_llm(clean_b64))
    print(f"  -> {car.get('year')} {car.get('color')} {car.get('make')} {car.get('model')} | gen={car.get('generation')!r} range={car.get('year_range')!r}")
    print(f"     description     : {car.get('description')}")
    print(f"     photo_description: {car.get('photo_description')}")

    sprite = await generate_sprite(clean_b64, car)
    vtype = str(car.get("vehicle_type", "") or "").strip() or "Car"

    record = CarRecord(
        user_id=admin["user_id"],
        user_name=admin.get("name"),
        user_picture=admin.get("picture"),
        vehicle_type=vtype,
        make=str(car.get("make", "Unknown")),
        model=str(car.get("model", "Unknown")),
        year=str(car.get("year")) if car.get("year") is not None else None,
        color=str(car.get("color")) if car.get("color") is not None else None,
        livery=(str(car.get("livery")).strip() or None) if car.get("livery") else None,
        body_type=str(car.get("body_type")) if car.get("body_type") is not None else None,
        confidence=str(car.get("confidence")) if car.get("confidence") is not None else None,
        description=str(car.get("description")) if car.get("description") is not None else None,
        vehicle_blurb=(str(car.get("photo_description")).strip() or None) if car.get("photo_description") else None,
        year_range=(str(car.get("year_range")).strip() or None) if car.get("year_range") else None,
        generation=(str(car.get("generation")).strip() or None) if car.get("generation") else None,
        original_image=f"data:image/jpeg;base64,{clean_b64}",
        sprite_image=(sprite or {}).get("sprite") if sprite else None,
        sprite_transparent=(sprite or {}).get("sprite_transparent") if sprite else None,
        sprite_bg=(sprite or {}).get("sprite_bg") if sprite else None,
        collected=True,
        owned=True,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    doc = record.model_dump()
    doc["seed_admin_test"] = True
    await db.car_records.insert_one(doc)
    print(f"     seeded {record.id} | sprite: {'yes' if sprite else 'NO'}")


async def main():
    admin = await db.users.find_one({"email": ADMIN_EMAIL}, {"user_id": 1, "name": 1, "picture": 1})
    if not admin:
        print("Admin not found")
        return
    # Remove prior Mustang test seeds for idempotency.
    await db.car_records.delete_many(
        {"user_id": admin["user_id"], "seed_admin_test": True, "model": {"$regex": "mustang", "$options": "i"}}
    )
    for i, url in enumerate(PHOTOS, 1):
        print(f"[{i}/{len(PHOTOS)}] scanning…")
        try:
            await seed_one(admin, url)
        except Exception as e:
            print("  ERROR:", e)


if __name__ == "__main__":
    asyncio.run(main())
