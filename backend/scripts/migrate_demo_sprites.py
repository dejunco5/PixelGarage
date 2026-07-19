"""Migrate existing demo account sprites to the new no-background + random
cozy-background pipeline. Regenerates each sprite from its original photo.

Run:  PYTHONPATH=/app/backend python3 scripts/migrate_demo_sprites.py
"""
import asyncio, os, base64, urllib.request
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv()
from services.ai import generate_sprite

DEMO_EMAIL = "demo@pixelgarage.app"


def fetch_b64(url):
    if str(url).startswith("data:") and "," in str(url):
        return str(url).split(",", 1)[1]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return base64.b64encode(urllib.request.urlopen(req, timeout=30).read()).decode()


async def main():
    c = AsyncIOMotorClient(os.environ["MONGO_URL"]); db = c[os.environ["DB_NAME"]]
    demo = await db.users.find_one({"email": DEMO_EMAIL}, {"user_id": 1})
    q = {"user_id": demo["user_id"], "sprite_image": {"$ne": None}, "collected": {"$ne": False}}
    recs = await db.car_records.find(q, {"_id": 0, "id": 1, "make": 1, "model": 1,
        "original_image": 1, "vehicle_type": 1, "year": 1, "color": 1, "livery": 1}).to_list(200)
    print(f"migrating {len(recs)} demo sprites")
    ok = 0
    for i, rec in enumerate(recs, 1):
        car = {k: rec.get(k) for k in ("vehicle_type", "make", "model", "year", "color", "livery")}
        try:
            b64 = fetch_b64(rec["original_image"])
            res = await generate_sprite(b64, car)
        except Exception as e:
            print(f"[{i}] {rec['make']} {rec['model']}: ERROR {e}"); continue
        if not res:
            print(f"[{i}] {rec['make']} {rec['model']}: no sprite"); continue
        await db.car_records.update_one({"id": rec["id"]}, {"$set": {
            "sprite_image": res["sprite"],
            "sprite_transparent": res["sprite_transparent"],
            "sprite_bg": res["sprite_bg"],
        }})
        ok += 1
        print(f"[{i}] {rec['make']} {rec['model']}: OK bg={res['sprite_bg']}")
    print(f"done: {ok}/{len(recs)} migrated")


if __name__ == "__main__":
    asyncio.run(main())
