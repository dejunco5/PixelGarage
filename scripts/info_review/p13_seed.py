"""Phase 13 extra review data on top of seed_info.py plant (all tagged tscheck, removed by seed_info.py clean).
Usage: p13_seed.py plant   (run after: seed_info.py plant)"""
import asyncio, os, sys
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient

T = {"tscheck": True}
PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="


def iso(d):
    return d.isoformat()


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    m = await db.users.find_one({"email": "member.test@example.com"})
    a = await db.users.find_one({"email": "admin.test@example.com"})
    now = datetime.now(timezone.utc)
    who = {"user_id": m["user_id"], "user_name": m.get("name"), "user_picture": m.get("picture"), "user_avatar_frame": m.get("avatar_frame")}
    veh = await db.car_records.find_one({"id": "tscheck-veh-911"})
    lat, lng = 37.7793, -122.4192
    await db.car_records.insert_many([
        # JRN-124: no year, no colour, no location.
        {**T, **who, "id": "tscheck-veh-bare", "vehicle_type": "Car", "visibility": "public", "make": "Tscheckmo", "model": "Bare",
         "original_image": veh["original_image"], "sprite_status": "skipped", "scanned": False, "collected": True,
         "created_at": iso(now - timedelta(hours=5)), "spot_sort_at": iso(now - timedelta(hours=5)), "owner_private": False},
        # JRN-122: owned, private, scanned, located toy with a rarity score.
        {**T, **who, "id": "tscheck-veh-owned", "vehicle_type": "Car", "is_toy": True, "visibility": "private", "make": "Porsche",
         "model": "911", "year": "1989", "color": "Silver", "original_image": veh["original_image"], "sprite_image": veh["sprite_image"],
         "sprite_status": "ok", "scanned": True, "owned": True, "collected": True, "rarity_score": 35,
         "rarity_reason": "Common die-cast.", "lat": lat, "lng": lng, "location_precision": "exact", "place_name": "San Francisco, CA",
         "geo": {"type": "Point", "coordinates": [lng, lat]}, "created_at": iso(now - timedelta(hours=3)),
         "spotted_at": iso(now - timedelta(hours=3)), "spot_sort_at": iso(now - timedelta(hours=3)), "owner_private": False},
    ])
    await db.vehicle_info.update_one({"tscheck": True, "make_model_key": "porsche|911"}, {"$set": {"body_style": "coupe"}})
    base = {**T, "vehicle_type": "Car", "summary": "Review entry.", "specs": [{"label": "Engine", "value": "2.4 L", "estimated": True}],
            "created_at": iso(now - timedelta(days=20))}
    await db.vehicle_info.insert_many([
        {**base, "key": "porsche|911|1989-1994|964|carrera 4|", "make_model_key": "porsche|911", "make": "Porsche", "model": "911",
         "trim": "Carrera 4", "trim_key": "carrera 4", "gen_key": "964", "type_key": "", "generation": "964", "year_range": "1989-1994",
         "year_start": 1989, "year_end": 1994, "body_style": "coupe", "fun_facts": ["The 964 was the first 911 with all-wheel drive."]},
        {**base, "key": "datsun|240z|1970-1973|s30||", "make_model_key": "datsun|240z", "make": "Datsun", "model": "240Z",
         "trim": "", "trim_key": "", "gen_key": "s30", "type_key": "", "generation": "S30", "year_range": "1970-1973",
         "year_start": 1970, "year_end": 1973, "body_style": "coupe", "fun_facts": ["The 240Z made Datsun a sports-car name."]},
        {**base, "key": "hot wheels|bone shaker||||toy", "make_model_key": "hot wheels|bone shaker", "make": "Hot Wheels",
         "model": "Bone Shaker", "trim": "", "trim_key": "", "gen_key": "", "type_key": "diecast", "generation": "",
         "year_range": "2006", "year_start": 2006, "year_end": 2006, "fun_facts": ["Designed by Larry Wood."]},
    ])
    loc = {"name": "Ferry Building Plaza", "lat": 37.7955, "lng": -122.3937, "address": "1 Ferry Building, San Francisco, CA 94111", "precision": "exact"}
    ev = lambda eid, title, s, vis: {**T, "id": eid, "creator_id": m["user_id"], "creator_name": m.get("name"),  # noqa: E731
                                     "creator_picture": m.get("picture"), "title": title, "description": "Review event.", "type": "Cruise",
                                     "location": loc, "event_tz": "America/Los_Angeles", "start_at": iso(s), "end_at": iso(s + timedelta(hours=4)),
                                     "url": None, "cover_image": None, "recurrence": "none", "status": "active", "visibility": vis,
                                     "created_at": iso(now - timedelta(days=3)), "updated_at": iso(now - timedelta(days=3))}
    await db.events.insert_many([ev("evt_tscheclive", "Live Night Cruise", now - timedelta(hours=1), "public"),
                                 ev("evt_tscheckpriv", "Private Garage Day", now + timedelta(days=3), "private")])
    await db.reactions.insert_one({**T, "target_type": "event", "target_id": "evt_tscheckupcoming", "user_id": a["user_id"],
                                   "reaction": "heart", "created_at": iso(now - timedelta(hours=2))})
    print("planted p13 extras")


if __name__ == "__main__" and sys.argv[1:] == ["plant"]:
    asyncio.run(main())
