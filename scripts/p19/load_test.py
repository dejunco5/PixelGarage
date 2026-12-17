"""Phase 19 load check (REQ-231, Q-53..56) on a THROWAWAY database only: 200k vehicles, 50k routes, ~300k hearts.
Times the real handlers (most loved, filters + *-counts, nearest routes, top hearts) and reads the Mongo profiler for
every query they ran: p95 per path and any COLLSCAN on a hot path. Drops the DB at the end.
  cd /app/backend && python3 ../scripts/p19/load_test.py [vehicles] [routes]"""
import asyncio, os, random, sys, time, uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend")
from dotenv import dotenv_values  # noqa: E402

ENV = dotenv_values("/app/backend/.env")
LOAD_DB = f"artgarage_test_load_{uuid.uuid4().hex[:6]}"
os.environ.update(MONGO_URL=ENV["MONGO_URL"], DB_NAME=LOAD_DB, REDIS_URL="")
assert LOAD_DB.startswith("artgarage_test_")
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

N_V = int(sys.argv[1]) if len(sys.argv) > 1 else 200_000
N_R = int(sys.argv[2]) if len(sys.argv) > 2 else 50_000
MAKES = ["Porsche", "Ferrari", "BMW", "Ford", "Toyota", "Honda", "Volvo", "Nissan", "Mazda", "Audi", "Škoda", "McLaren"]
COLORS = ["Red", "Blue", "Black", "White", "Silver", "Green", "Yellow", "Orange"]
TYPES = ["Car", "Truck", "Motorcycle", "Van", "SUV"]
STYLES = ["pixel", "comic", "watercolor", "neon"]
random.seed(19)
VIEWER = {"user_id": "load_viewer", "name": "Viewer", "email": "viewer@example.com"}


def zipf_hearts():
    r = random.random()
    return 0 if r < 0.6 else int(1 / max(1e-3, random.random()) ** 0.7) % 400


async def seed(src, db):
    for coll in ("car_records", "routes", "events", "reactions", "users"):  # same indexes as the app
        for name, spec in (await src[coll].index_information()).items():
            if name == "_id_":
                continue
            opts = {k: v for k, v in spec.items() if k not in ("v", "key", "ns", "background")}
            await db[coll].create_index(spec["key"], name=name, **opts)
    now = datetime.now(timezone.utc)
    users = [f"load_u{i}" for i in range(2000)]
    batch = []
    for i in range(N_V):
        mk = random.choice(MAKES)
        md = f"M{random.randint(1, 40)}"
        lat, lng = random.uniform(25, 49), random.uniform(-124, -67)
        batch.append({"id": f"lv{i}", "user_id": random.choice(users), "user_name": "Load", "make": mk, "make_lc": mk.lower(),
                      "model": md, "mm_key": f"{mk}|{md}".lower(), "vehicle_type": random.choice(TYPES), "color": random.choice(COLORS),
                      "art_style": random.choice(STYLES), "rarity_score": random.randint(1, 100), "visibility": random.choice(["public"] * 9 + ["private"]),
                      "collected": True, "is_toy": random.random() < 0.05, "heart_count": zipf_hearts(), "traits": [],
                      "lat": lat, "lng": lng, "geo": {"type": "Point", "coordinates": [lng, lat]},
                      "created_at": (now - timedelta(minutes=random.randint(0, 600_000))).isoformat()})
        if len(batch) == 5000:
            await db.car_records.insert_many(batch)
            batch = []
    if batch:
        await db.car_records.insert_many(batch)
    batch = []
    for i in range(N_R):
        lat, lng = random.uniform(25, 49), random.uniform(-124, -67)
        pts = [{"lat": lat + k * 0.01, "lng": lng + k * 0.01} for k in range(5)]
        batch.append({"id": f"lr{i}", "user_id": random.choice(users), "name": f"Route {i}", "source": "manual", "visibility": "public",
                      "points": pts, "start": {"type": "Point", "coordinates": [lng, lat]}, "heart_count": zipf_hearts(),
                      "distance_km": 4.0, "created_at": (now - timedelta(minutes=random.randint(0, 600_000))).isoformat()})
        if len(batch) == 5000:
            await db.routes.insert_many(batch)
            batch = []
    if batch:
        await db.routes.insert_many(batch)
    hearts = [{"target_type": "vehicle", "target_id": f"lv{random.randint(0, N_V - 1)}", "user_id": random.choice(users),
               "reaction": "heart", "created_at": now.isoformat()} for _ in range(300_000)]
    for k in range(0, len(hearts), 10_000):
        await db.reactions.insert_many(hearts[k:k + 10_000], ordered=False)


async def main():
    client = AsyncIOMotorClient(ENV["MONGO_URL"])
    src, db = client[ENV["DB_NAME"]], client[LOAD_DB]
    try:
        t0 = time.time()
        await seed(src, db)
        print(f"seeded {N_V} vehicles / {N_R} routes in {time.time() - t0:.0f}s into {LOAD_DB}")
        from core.cache import invalidate
        from routes.community import get_feed, feed_color_counts, feed_type_counts, top_hearts
        from routes.trips import routes_feed
        paths = {
            "most_loved": lambda: get_feed(limit=24, sort="hearted", user=VIEWER),
            "most_loved_p10": lambda: get_feed(limit=24, skip=240, sort="hearted", user=VIEWER),
            "filter_color": lambda: get_feed(limit=24, color="Red", user=VIEWER),
            "filter_make": lambda: get_feed(limit=24, make="porsche", user=VIEWER),
            "filter_type_style": lambda: get_feed(limit=24, type="Truck", style="pixel", user=VIEWER),
            "filter_loved_make": lambda: get_feed(limit=24, make="ferrari", sort="hearted", user=VIEWER),
            "counts_color": lambda: feed_color_counts(user=VIEWER),
            "counts_type": lambda: feed_type_counts(user=VIEWER),
            "nearest_routes": lambda: routes_feed(limit=24, sort="nearest", lat=37.77, lng=-122.42, user=VIEWER),
            "nearest_routes_p5": lambda: routes_feed(limit=24, skip=120, sort="nearest", lat=40.7, lng=-74.0, user=VIEWER),
            "loved_routes": lambda: routes_feed(limit=24, sort="hearted", user=VIEWER),
            "top_hearts": lambda: top_hearts(limit=6, events=False, user=VIEWER),
        }
        await db.command("profile", 2)
        res = {}
        for name, fn in paths.items():
            times = []
            warm = name.startswith("counts_")  # counts are served stale-while-revalidate: members hit the cache
            if warm:
                invalidate()
                t = time.perf_counter()
                await fn()
                res[name + "_cold"] = (time.perf_counter() - t) * 1000
            for _ in range(25):
                if not warm:
                    invalidate()
                t = time.perf_counter()
                await fn()
                times.append((time.perf_counter() - t) * 1000)
            times.sort()
            res[name] = times[int(len(times) * 0.95) - 1]
        await db.command("profile", 0)
        scans = {}
        async for p in db["system.profile"].find({"planSummary": {"$regex": "COLLSCAN"}}, {"ns": 1, "planSummary": 1, "command": 1}):
            ns = p["ns"].split(".", 1)[1]
            if ns not in ("system.profile",):
                scans[ns] = scans.get(ns, 0) + 1
        for name, p95 in res.items():
            print(f"{name:22s} p95 {p95:7.1f} ms {'(cold miss, once per key)' if name.endswith('_cold') else 'OK' if p95 <= 300 else 'SLOW'}")
        print("COLLSCAN by collection:", scans or "none")
        print("RESULT", "PASS" if all(v <= 300 for k, v in res.items() if not k.endswith("_cold")) and not scans else "FAIL")
    finally:
        await client.drop_database(LOAD_DB)
        print("dropped", LOAD_DB)


asyncio.run(main())
