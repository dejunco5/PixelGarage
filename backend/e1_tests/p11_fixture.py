"""Phase 11 tester fixtures (own namespace tscheck-p11-*). Usage: python p11_fixture.py plant|clean
Only touches rows it creates (tag tscheck_p11: True, ids prefixed tscheck-p11 / user_tscheckp11other)."""
import asyncio, math, os, sys
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient

OTHER_ID, OTHER_EMAIL = "user_tscheckp11other", "tscheck-p11-other@example.com"
T = {"tscheck": True, "tscheck_p11": True}
COLS = ["car_records", "vehicle_info", "routes", "events", "reactions", "comments", "event_interest"]
VR, VG, VO, VDEL = "tscheck-p11-veh-roadster", "tscheck-p11-veh-ghost", "tscheck-p11-veh-other", "tscheck-p11-veh-deleted"
RT1, RT2, EV = "tscheck-p11-route-linked", "tscheck-p11-route-gone", "evt_tscheckp11"
SPRITE = "https://static.prod-images.emergentagent.com/jobs/ab32ff96-188d-4d4c-a4bd-62765e95795f/images/0773a286b58d6d110f754a2a352dc9e11d53a42ab97e6cb94c27b0298102918c.jpeg"


async def clean(db):
    for c in COLS:
        await db[c].delete_many({"tscheck_p11": True})
    for c, f in (("reactions", "target_id"), ("comments", "target_id"), ("event_interest", "event_id")):
        await db[c].delete_many({f: {"$in": [VR, VG, VO, RT1, RT2, EV]}})
    await db.notifications.delete_many({"dedupe_key": {"$regex": "^reaction:[a-z]+:(evt_tscheckp11|tscheck-p11)"}})
    await db.notifications.delete_many({"$or": [{"user_id": OTHER_ID}, {"actor_id": OTHER_ID}, {"from_user_id": OTHER_ID}]})
    await db.user_sessions.delete_many({"user_id": OTHER_ID})
    await db.users.delete_many({"user_id": OTHER_ID, "tscheck_p11": True})


async def main(mode):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    await clean(db)
    if mode == "clean":
        return
    import bcrypt
    m = await db.users.find_one({"email": "member.test@example.com"})
    other = {k: v for k, v in m.items() if k != "_id"}
    other.update({**T, "user_id": OTHER_ID, "email": OTHER_EMAIL, "name": "P11 Other", "earned_badges": [], "xp": 0, "level": 1,
                  "is_admin": False, "badge_earned_at": {}, "badge_source": {}, "quest_state": {}, "secret_progress": {},
                  "password_hash": bcrypt.hashpw(b"Velvet-Piston-48z", bcrypt.gensalt()).decode()})
    await db.users.insert_one(other)
    now = datetime.now(timezone.utc)
    iso = lambda d: d.isoformat()  # noqa: E731
    who = lambda u: {"user_id": u["user_id"], "user_name": u.get("name"), "user_picture": u.get("picture")}  # noqa: E731
    lat, lng = 37.7793, -122.4192

    def veh(i, u, model, vis, days):
        c = iso(now - timedelta(days=days))
        return {**T, "id": i, **who(u), "vehicle_type": "Car", "is_toy": False, "is_fictional": False, "visibility": vis,
                "make": "Tscheckp11", "model": model, "trim": "Base", "year": "1995", "color": "Blue", "generation": "Mk1",
                "year_range": "1990-1999", "original_image": SPRITE, "sprite_status": "skipped", "scanned": False,
                "lat": lat, "lng": lng, "location_precision": "exact", "geo": {"type": "Point", "coordinates": [lng, lat]},
                "collected": True, "owned": False, "created_at": c, "spotted_at": c, "spot_sort_at": c, "owner_private": False}
    await db.car_records.insert_many([veh(VR, m, "Roadster", "public", 3), veh(VG, m, "Ghost", "private", 2),
                                      veh(VO, other, "Roadster", "public", 1)])
    for model in ("Roadster", "Ghost"):
        await db.vehicle_info.insert_one({
            **T, "key": f"tscheckp11|{model.lower()}|1990-1999|mk1|base|", "make_model_key": f"tscheckp11|{model.lower()}",
            "trim": "Base", "trim_key": "base", "gen_key": "mk1", "type_key": "", "is_fictional": False, "year_range": "1990-1999",
            "generation": "Mk1", "year_start": 1990, "year_end": 1999, "make": "Tscheckp11", "model": model, "vehicle_type": "Car",
            "specs": [{"label": "Engine", "value": "1.8 L I4", "estimated": False}],
            "summary": f"Tester entry for the Tscheckp11 {model}.", "fun_facts": ["Tester fact."], "created_at": iso(now - timedelta(days=10))})
    pts = [{"lat": 37.7694 + 0.004 * math.sin(i / 6), "lng": -122.4862 + 0.0016 * i} for i in range(30)]

    def route(i, name, vid):
        return {**T, "id": i, **who(m), "name": name, "description": "Tester route.", "points": pts, "distance_km": 5.0,
                "duration_sec": 900, "source": "manual",
                "vehicle": {"id": vid, "make": "Tscheckp11", "model": "Roadster", "vehicle_type": "Car", "color": "Blue"},
                "vehicle_private": False, "visibility": "public", "owner_private": False, "driven_at": iso(now - timedelta(days=1)),
                "driven_local_hour": 9, "tags": ["scenic"], "created_at": iso(now - timedelta(hours=20))}
    await db.routes.insert_many([route(RT1, "tscheck-p11 linked loop", VR), route(RT2, "tscheck-p11 gone loop", VDEL)])
    start = (now + timedelta(days=6)).replace(hour=17, minute=0, second=0, microsecond=0)
    await db.events.insert_one({
        **T, "id": EV, "creator_id": m["user_id"], "creator_name": m.get("name"), "creator_picture": m.get("picture"),
        "title": "tscheck-p11 Heart Meet", "description": "Tester event.", "type": "Meet",
        "location": {"name": "Ferry Building Plaza", "lat": 37.7955, "lng": -122.3937, "address": "1 Ferry Building", "precision": "exact"},
        "event_tz": "America/Los_Angeles", "start_at": iso(start), "end_at": iso(start + timedelta(hours=3)), "url": None,
        "cover_image": None, "recurrence": "none", "recurrence_until": None, "status": "active", "visibility": "public",
        "created_at": iso(now - timedelta(days=2)), "updated_at": iso(now - timedelta(days=1))})
    print("planted")

asyncio.run(main(sys.argv[1]))
