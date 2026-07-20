"""Re-composite demo-account + persona vehicles onto the CURRENT background art.

The backgrounds were regenerated (new PNGs, same bg ids). Stored sprite_image
data URLs still have the OLD art baked in. This rebuilds them from each record's
stored transparent cutout + its existing sprite_bg (falling back to a type bg),
and now includes the new soft contact shadow. Idempotent. Run: python recomposite_showcase.py
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from PIL import Image
import io
import base64

from services.sprites import composite_on_background, backgrounds_for_type, BACKGROUNDS_BY_TYPE

load_dotenv()


def _decode_cutout(data_url: str) -> Image.Image:
    s = data_url.split(",", 1)[1] if "," in data_url else data_url
    return Image.open(io.BytesIO(base64.b64decode(s))).convert("RGBA")


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    demo = await db.users.find_one({"email": "demo@pixelgarage.app"})
    demo_id = demo["user_id"] if demo else None

    query = {"$or": [{"user_id": demo_id}, {"persona": True}], "sprite_transparent": {"$ne": None}}
    records = await db.car_records.find(query).to_list(2000)
    print(f"re-compositing {len(records)} showcase vehicles")

    updated = 0
    for r in records:
        cut = _decode_cutout(r["sprite_transparent"])
        vtype = r.get("vehicle_type") or "Car"
        pool = backgrounds_for_type(vtype)
        bg_id = r.get("sprite_bg")
        if bg_id not in pool:
            bg_id = pool[0]
        sprite, chosen = composite_on_background(cut, bg_id=bg_id, vtype=vtype)
        await db.car_records.update_one(
            {"_id": r["_id"]},
            {"$set": {"sprite_image": sprite, "sprite_bg": chosen}},
        )
        updated += 1
    print(f"updated {updated} records")


if __name__ == "__main__":
    asyncio.run(main())
