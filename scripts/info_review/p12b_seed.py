"""Seed/clean data for the body-style filter + similar thumbnails check. Usage: p12b_seed.py seed|clean"""
import asyncio, os, sys, uuid
from datetime import datetime, timezone
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient

PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
ENTRIES = [("Tscheck Mk", "Alpha", "coupe"), ("Tscheck Ot", "Beta", "coupe"), ("Tscheck Ns", "Gamma", "")]


async def main(cmd):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    if cmd == "clean":
        a = await db.vehicle_info.delete_many({"key": {"$regex": "^tscheck\\|"}})
        b = await db.car_records.delete_many({"id": {"$regex": "^tscheck-p12b-"}})
        print("deleted", a.deleted_count, b.deleted_count)
        return
    member = await db.users.find_one({"email": "member.test@example.com"}, {"user_id": 1})
    now = datetime.now(timezone.utc).isoformat()
    for mk, md, body in ENTRIES:
        mm = f"{mk}|{md}".lower()
        await db.vehicle_info.update_one({"key": f"tscheck|{mm}"}, {"$set": {
            "key": f"tscheck|{mm}", "make": mk, "model": md, "make_model_key": mm, "body_style": body,
            "vehicle_type": "Car", "year_start": 1990, "year_end": 1997, "year_range": "1990–1997",
            "summary": "Check entry.", "specs": [], "fun_facts": ["Fact one."], "created_at": now}}, upsert=True)
    # Alpha (coupe) and Gamma (no body style) in member's garage; Beta has no vehicle -> placeholder thumb.
    for mk, md in (("Tscheck Mk", "Alpha"), ("Tscheck Ns", "Gamma")):
        rid = f"tscheck-p12b-{uuid.uuid4().hex[:6]}"
        await db.car_records.insert_one({"id": rid, "user_id": member["user_id"], "user_name": "Member", "make": mk, "model": md,
                                         "vehicle_type": "Car", "visibility": "public", "collected": True, "owned": True,
                                         "color": "Red", "created_at": now, "original_image": PNG, "sprite_image": PNG})
        print("rec", rid, mk, md)


asyncio.run(main(sys.argv[1]))
