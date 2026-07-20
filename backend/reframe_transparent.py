"""One-off/idempotent migration: reframe stored `sprite_transparent` cutouts
onto a 1024x1024 canvas (matching the composited sprite) so the background
on/off toggle no longer resizes the sprite window. Skips already-framed ones."""
import asyncio

from core.db import db
from services.sprites import _decode, frame_cutout, _to_png_data_url, CANVAS


async def go():
    cur = db.car_records.find(
        {"sprite_transparent": {"$nin": [None, ""]}},
        {"_id": 0, "id": 1, "sprite_transparent": 1},
    )
    scanned = updated = skipped = failed = 0
    async for doc in cur:
        scanned += 1
        src = doc.get("sprite_transparent")
        try:
            img = _decode(src).convert("RGBA")
            if img.size == (CANVAS, CANVAS):
                skipped += 1
                continue
            framed = _to_png_data_url(frame_cutout(img))
            await db.car_records.update_one(
                {"id": doc["id"]}, {"$set": {"sprite_transparent": framed}}
            )
            updated += 1
        except Exception as e:
            failed += 1
            print("FAIL", doc.get("id"), e)
    print(f"scanned={scanned} updated={updated} skipped={skipped} failed={failed}")


if __name__ == "__main__":
    asyncio.run(go())
