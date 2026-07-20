"""Re-render demo-account sprites through the CURRENT AI + rembg pipeline.

Some demo/persona sprites were cut with the OLD chroma-key flow and are bugged
(holes in the vehicle body). The clean fix is a fresh AI render from the stored
original photo, which now runs neural (rembg) background removal + the muted
scenic background + soft contact shadow. Personas copy from the demo account, so
after this runs, re-run seed_personas.py to propagate.

Idempotent-ish (re-renders each demo vehicle once per run). Run:
    python rerender_showcase.py
"""
import asyncio
import os
import base64
import io

import httpx
from PIL import Image
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

from services.ai import strip_data_url, generate_sprite

load_dotenv()


def _downscale(raw: bytes, max_edge: int = 768) -> str:
    """Shrink the source photo before sending to the image model — the sprite
    render only needs a reference, and a 4MB upload is the main latency."""
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = img.size
    if max(w, h) > max_edge:
        s = max_edge / float(max(w, h))
        img = img.resize((int(w * s), int(h * s)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


async def _photo_b64(original: str) -> str | None:
    if not original:
        return None
    if original.startswith("http://") or original.startswith("https://"):
        try:
            async with httpx.AsyncClient(timeout=25) as c:
                r = await c.get(original)
                r.raise_for_status()
                return _downscale(r.content)
        except Exception as e:
            print("  fetch failed:", e)
            return None
    return _downscale(base64.b64decode(strip_data_url(original)))


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    demo = await db.users.find_one({"email": "demo@pixelgarage.app"})
    demo_id = demo["user_id"]
    batch = int(os.environ.get("BATCH", "3"))
    records = await db.car_records.find(
        {"user_id": demo_id, "rerendered_v2": {"$ne": True}}
    ).limit(batch).to_list(batch)
    remaining = await db.car_records.count_documents(
        {"user_id": demo_id, "rerendered_v2": {"$ne": True}}
    )
    print(f"re-rendering {len(records)} demo vehicles (remaining before this run: {remaining})")

    ok = fail = 0
    for r in records:
        label = f"{r.get('make')} {r.get('model')} ({r.get('vehicle_type')})"
        clean = await _photo_b64(r.get("original_image"))
        if not clean:
            print(f"  SKIP (no photo): {label}")
            await db.car_records.update_one({"_id": r["_id"]}, {"$set": {"rerendered_v2": True}})
            fail += 1
            continue
        sprite = await generate_sprite(clean, r, bg_id=r.get("sprite_bg"))
        if not sprite or not sprite.get("sprite"):
            print(f"  FAIL (no sprite): {label}")
            fail += 1
            continue
        await db.car_records.update_one(
            {"_id": r["_id"]},
            {"$set": {
                "sprite_image": sprite["sprite"],
                "sprite_transparent": sprite["sprite_transparent"],
                "sprite_bg": sprite["sprite_bg"],
                "sprite_suspect": sprite.get("suspect"),
                "rerendered_v2": True,
            }},
        )
        ok += 1
        print(f"  OK{' (SUSPECT)' if sprite.get('suspect') else ''}: {label}")
    left = await db.car_records.count_documents(
        {"user_id": demo_id, "rerendered_v2": {"$ne": True}}
    )
    print(f"done this run: {ok} rendered, {fail} skipped/failed | REMAINING: {left}")


if __name__ == "__main__":
    asyncio.run(main())
