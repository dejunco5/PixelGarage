import asyncio, os, sys, uuid
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

async def main():
    c = AsyncIOMotorClient(MONGO_URL)
    db = c[DB_NAME]
    uid = "mobiletester_001"
    await db.car_records.delete_many({"user_id": uid, "make": "Mazda", "model": "MX-5 Miata"})
    rid = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    await db.car_records.insert_one({
        "id": rid, "user_id": uid,
        "make": "Mazda", "model": "MX-5 Miata", "year": "1994", "trim": "NA",
        "color": "Classic Red", "vehicle_type": "Car",
        "sprite_image": "https://images.unsplash.com/photo-1552519507-da3b142c6e3d?w=600",
        "original_image": "https://images.unsplash.com/photo-1552519507-da3b142c6e3d?w=600",
        "scanned": False, "owned": True, "collected": True,
        "notes": "", "lat": 37.77, "lng": -122.41,
        "vehicle_blurb": "The little roadster that revived the affordable sports car.",
        "created_at": now,
    })
    print("seeded vehicle", rid, "for", uid)
    c.close()

asyncio.run(main())
