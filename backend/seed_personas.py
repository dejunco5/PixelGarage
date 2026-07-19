"""Seed static demo-mode personas (users + vehicles + routes + reactions).

Guests see ONLY these personas in the community feed / map / leaderboards.
Idempotent: wipes any existing persona data and re-seeds. Also deletes the
stray "ZZ Test Route Delete" routes.

Run:  python seed_personas.py
"""
import asyncio
import os
import uuid
from datetime import datetime, timezone, timedelta

from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

from demo_route_paths import DEMO_ROUTE_PATHS

load_dotenv()

DEMO_SOURCE_EMAIL = "demo@pixelgarage.app"

PERSONAS = [
    {"name": "Pixel Pete", "av": "/avatars/av1.png", "city": (34.0522, -118.2437),
     "quests": 34, "badges": 22},
    {"name": "Turbo Tanya", "av": "/avatars/av2.png", "city": (51.5074, -0.1278),
     "quests": 51, "badges": 31},
    {"name": "Cruise Carlos", "av": "/avatars/av3.png", "city": (41.3874, 2.1686),
     "quests": 27, "badges": 18},
    {"name": "Neon Nadia", "av": "/avatars/av4.png", "city": (35.6762, 139.6503),
     "quests": 44, "badges": 27},
    {"name": "Drift Dan", "av": "/avatars/av5.png", "city": (52.5200, 13.4050),
     "quests": 19, "badges": 12},
]

# Real badge ids (mix of tiers incl. diamond) — used for leaderboard/profile counts.
BADGE_POOL = [
    "first_scan", "scans_5", "scans_10", "scans_25", "scans_50", "scans_100",
    "type_car_1", "type_car_10", "type_car_25", "type_car_50",
    "scans_150", "scans_200", "scans_250", "scans_500",
]

ROUTE_TAGS_POOL = [
    ["scenic", "coastal", "chill"],
    ["city", "twisty"],
    ["highway", "epic"],
    ["scenic", "sunset"],
    ["offroad", "epic"],
]

# Well-separated world cities so scan + route pins never overlap when zoomed out.
CITY_POOL = [
    (34.0522, -118.2437),   # Los Angeles
    (40.7128, -74.0060),    # New York
    (51.5074, -0.1278),     # London
    (48.8566, 2.3522),      # Paris
    (35.6762, 139.6503),    # Tokyo
    (-33.8688, 151.2093),   # Sydney
    (52.5200, 13.4050),     # Berlin
    (41.3874, 2.1686),      # Barcelona
    (25.2048, 55.2708),     # Dubai
    (43.6532, -79.3832),    # Toronto
    (37.7749, -122.4194),   # San Francisco
    (-23.5505, -46.6333),   # Sao Paulo
    (1.3521, 103.8198),     # Singapore
    (55.7558, 37.6173),     # Moscow
    (19.4326, -99.1332),    # Mexico City
]


def _jitter(base, seed):
    # deterministic small offset so pins don't stack exactly
    return base + ((seed % 7) - 3) * 0.01


async def main():
    client = AsyncIOMotorClient(os.environ["MONGO_URL"])
    db = client[os.environ["DB_NAME"]]

    # 0) delete stray test routes
    res = await db.routes.delete_many({"name": {"$regex": "ZZ Test", "$options": "i"}})
    print(f"deleted ZZ test routes: {res.deleted_count}")

    # 1) wipe existing persona data
    old = await db.users.find({"persona": True}, {"user_id": 1, "_id": 0}).to_list(1000)
    old_ids = [u["user_id"] for u in old]
    if old_ids:
        q = {"user_id": {"$in": old_ids}}
        await db.users.delete_many(q)
        await db.car_records.delete_many(q)
        await db.routes.delete_many(q)
    await db.car_records.delete_many({"persona": True})
    await db.routes.delete_many({"persona": True})
    print(f"wiped {len(old_ids)} old personas")

    # 2) source vehicles from the demo account
    demo = await db.users.find_one({"email": DEMO_SOURCE_EMAIL}, {"user_id": 1})
    if not demo:
        print("ERROR: demo source account not found")
        return
    demo_id = demo["user_id"]
    src_cars = await db.car_records.find(
        {"user_id": demo_id, "sprite_image": {"$ne": None}, "collected": {"$ne": False}},
        {"_id": 0},
    ).to_list(50)
    print(f"source cars available: {len(src_cars)}")

    now = datetime.now(timezone.utc)
    persona_ids = []
    all_vehicle_ids = []
    veh_i = 0  # global index into CITY_POOL for vehicles (distinct city each)

    for pi, p in enumerate(PERSONAS):
        pid = f"persona_{uuid.uuid4().hex[:10]}"
        persona_ids.append(pid)
        badges = BADGE_POOL[: p["badges"] % (len(BADGE_POOL) + 1)] or BADGE_POOL[:6]
        await db.users.insert_one({
            "user_id": pid,
            "email": f"{pid}@personas.pixelgarage.app",
            "name": p["name"],
            "picture": p["av"],
            "password_hash": None,
            "auth_provider": "persona",
            "persona": True,
            "is_guest": False,
            "earned_badges": BADGE_POOL[: min(p["badges"], len(BADGE_POOL))],
            "total_quests_completed": p["quests"],
            "created_at": (now - timedelta(days=40 + pi)).isoformat(),
        })

        # assign 2 vehicles per persona — each in its OWN distinct city
        for k in range(2):
            si = (pi * 2 + k) % len(src_cars)
            src = dict(src_cars[si])
            vid = str(uuid.uuid4())
            all_vehicle_ids.append((vid, pid))
            lat, lng = CITY_POOL[veh_i % len(CITY_POOL)]
            veh_i += 1
            rec = {
                "id": vid,
                "user_id": pid,
                "user_name": p["name"],
                "user_picture": p["av"],
                "persona": True,
                "collected": True,
                "make": src.get("make"),
                "model": src.get("model"),
                "year": src.get("year"),
                "color": src.get("color"),
                "livery": src.get("livery"),
                "body_type": src.get("body_type"),
                "vehicle_type": src.get("vehicle_type") or "Car",
                "confidence": src.get("confidence") or "High",
                "sprite_image": src.get("sprite_image"),
                "sprite_transparent": src.get("sprite_transparent"),
                "sprite_bg": src.get("sprite_bg"),
                "original_image": src.get("original_image"),
                "description": src.get("description"),
                "traits": src.get("traits") or [],
                "lat": lat,
                "lng": lng,
                "location_precision": "city",
                "created_at": (now - timedelta(days=pi * 2 + k, hours=k * 3)).isoformat(),
            }
            await db.car_records.insert_one(rec)

        # one public route per persona — real street-following path (distinct city)
        route_names = ["Coastal Cruise", "Downtown Loop", "Mountain Pass Run",
                       "Sunset Boulevard", "Old Town Wander"]
        rname = route_names[pi % len(route_names)]
        rpath = DEMO_ROUTE_PATHS.get(rname, {})
        pts = rpath.get("points") or [{"lat": 34.0522, "lng": -118.2437}, {"lat": 34.056, "lng": -118.24}]
        await db.routes.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": pid,
            "user_name": p["name"],
            "user_picture": p["av"],
            "persona": True,
            "name": rname,
            "description": "A favorite drive worth remembering.",
            "points": pts,
            "distance_km": rpath.get("distance_km", round(3.5 + pi * 1.4, 2)),
            "duration_sec": 1200 + pi * 400,
            "source": "manual",
            "visibility": "public",
            "tags": ROUTE_TAGS_POOL[pi % len(ROUTE_TAGS_POOL)],
            "driven_at": (now - timedelta(days=pi * 2 + 1)).isoformat(),
            "created_at": (now - timedelta(days=pi * 2 + 1)).isoformat(),
        })

    # 3) seed reactions so "Most Loved" populates for guests
    reactions = []
    for idx, (vid, owner) in enumerate(all_vehicle_ids):
        # each vehicle gets hearts from a few OTHER personas
        for r in range(idx % 4):
            reactor = persona_ids[(idx + r + 1) % len(persona_ids)]
            if reactor == owner:
                continue
            reactions.append({
                "target_type": "vehicle",
                "target_id": vid,
                "user_id": reactor,
                "reaction": "heart",
                "updated_at": now.isoformat(),
            })
    if reactions:
        await db.reactions.insert_many(reactions)

    print(f"seeded {len(persona_ids)} personas, {len(all_vehicle_ids)} vehicles, "
          f"{len(reactions)} reactions")


if __name__ == "__main__":
    asyncio.run(main())
