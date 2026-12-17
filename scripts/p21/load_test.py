"""Phase 21 load check (Q-62, Q-63, Q-65) on a THROWAWAY database only: 200k vehicles, 50k routes, 5k events.
  - Map viewport queries (world / country / city / street zoom): p95 <= 300 ms, payload <= 200 KB.
  - Precomputed stats / leaderboards / style trends / standings: served p95 <= 100 ms; refresh time reported.
  - Events lists, route lists (no GPS points), word-prefix suggestions: p95 <= 300 ms.
  - Boot: one-time migrations run once, then a restart skips them; startup (index checks) ready <= 10 s.
Reads the Mongo profiler for COLLSCANs on the served paths. Drops the DB at the end.
  cd /app/backend && python3 ../scripts/p21/load_test.py [vehicles] [routes] [events]"""
import asyncio, json, os, random, sys, time, uuid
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
N_E = int(sys.argv[3]) if len(sys.argv) > 3 else 5_000
N_U = 2000
MAKES = ["Porsche", "Ferrari", "BMW", "Ford", "Toyota", "Honda", "Volvo", "Nissan", "Mazda", "Audi", "Škoda", "McLaren"]
random.seed(21)
VIEWER = {"user_id": "load_u7", "name": "Viewer", "email": "viewer@example.com"}
GUEST = {}


def where():
    # 70% in ten metro clusters, 30% spread over the US: realistic density for clustering.
    if random.random() < 0.7:
        c = random.choice([(37.77, -122.42), (40.71, -74.0), (34.05, -118.24), (41.88, -87.63), (47.6, -122.33),
                           (29.76, -95.37), (33.75, -84.39), (39.74, -104.99), (25.76, -80.19), (42.36, -71.06)])
        return c[0] + random.gauss(0, 0.15), c[1] + random.gauss(0, 0.15)
    return random.uniform(25, 49), random.uniform(-124, -67)


async def seed(src, db):
    for coll in ("car_records", "routes", "events", "reactions", "users", "lb_ranks", "login_attempts"):
        for name, spec in (await src[coll].index_information()).items():
            if name == "_id_":
                continue
            opts = {k: v for k, v in spec.items() if k not in ("v", "key", "ns", "background")}
            await db[coll].create_index(spec["key"], name=name, **opts)
    now = datetime.now(timezone.utc)
    users = [f"load_u{i}" for i in range(N_U)]
    await db.users.insert_many([{"user_id": u, "name": f"Driver {i}", "email": f"{u}@example.com", "earned_badges": ["b"] * random.randint(0, 30),
                                 "total_quests_completed": random.randint(0, 80), "name_words": ["driver", str(i)]} for i, u in enumerate(users)])
    batch = []
    for i in range(N_V):
        mk = random.choice(MAKES)
        md = f"M{random.randint(1, 40)}"
        lat, lng = where()
        batch.append({"id": f"lv{i}", "user_id": random.choice(users), "user_name": "Load", "make": mk, "make_lc": mk.lower(),
                      "model": md, "mm_key": f"{mk}|{md}".lower(), "sw": sorted({mk.lower(), md.lower()}), "vehicle_type": "Car",
                      "color": "Red", "art_style": "pixel_art", "sprite_image": "x", "visibility": "public", "collected": True,
                      "heart_count": random.randint(0, 40), "traits": [], "lat": lat, "lng": lng,
                      "geo": {"type": "Point", "coordinates": [lng, lat]},
                      "created_at": (now - timedelta(minutes=random.randint(0, 600_000))).isoformat()})
        if len(batch) == 5000:
            await db.car_records.insert_many(batch)
            batch = []
    if batch:
        await db.car_records.insert_many(batch)
    batch = []
    for i in range(N_R):
        lat, lng = where()
        pts = [{"lat": lat + k * 0.001, "lng": lng + k * 0.001, "t": k} for k in range(120)]  # full GPS trace
        batch.append({"id": f"lr{i}", "user_id": random.choice(users), "name": f"Coast Road {i}", "name_words": ["coast", "road", str(i)],
                      "source": "manual", "visibility": "public", "points": pts, "path": pts[::3][:50],
                      "start": {"type": "Point", "coordinates": [lng, lat]}, "heart_count": random.randint(0, 20),
                      "distance_km": random.uniform(1, 80), "created_at": (now - timedelta(minutes=random.randint(0, 600_000))).isoformat()})
        if len(batch) == 2000:
            await db.routes.insert_many(batch)
            batch = []
    if batch:
        await db.routes.insert_many(batch)
    from routes.events import derived
    evs = []
    for i in range(N_E):
        lat, lng = where()
        start = now + timedelta(hours=random.randint(-24 * 300, 24 * 60))
        rec = random.choice(["none"] * 8 + ["weekly", "monthly"])
        ev = {"id": f"le{i}", "creator_id": random.choice(users), "creator_name": "Host", "title": f"Meet {i}", "type": "meet",
              "location": {"lat": lat, "lng": lng, "name": "Somewhere", "precision": "exact"}, "event_tz": "UTC",
              "start_at": start.isoformat(), "end_at": (start + timedelta(hours=3)).isoformat(), "recurrence": rec,
              "recurrence_until": (start + timedelta(days=120)).isoformat() if rec != "none" and random.random() < 0.5 else None,
              "status": "active", "visibility": "public", "heart_count": random.randint(0, 15), "created_at": now.isoformat()}
        ev.update({k: v for k, v in derived(ev).items() if v is not None})
        evs.append(ev)
    await db.events.insert_many(evs)


def p95(times):
    times = sorted(times)
    return times[max(0, int(len(times) * 0.95) - 1)]


async def timed(fn, n=20):
    out, size = [], 0
    for _ in range(n):
        t = time.perf_counter()
        r = await fn()
        out.append((time.perf_counter() - t) * 1000)
    size = len(json.dumps(r, default=str))
    return p95(out), size


async def boot_check(db):
    import server
    from core.migrations import run_all
    t = time.perf_counter()
    await run_all(server._ONE_TIME_MIGRATIONS)
    first = time.perf_counter() - t
    done = await db.migrations.count_documents({})
    t = time.perf_counter()
    await run_all(server._ONE_TIME_MIGRATIONS)
    second = time.perf_counter() - t
    real = asyncio.create_task
    started = []

    def no_bg(coro, **kw):  # the boot's background loops are not part of "ready"
        started.append(getattr(coro, "__name__", "?"))
        coro.close()
        return real(asyncio.sleep(0))

    asyncio.create_task = no_bg
    try:
        t = time.perf_counter()
        await server._run_startup()
        ready = time.perf_counter() - t
    finally:
        asyncio.create_task = real
    print(f"boot: migrations first run {first:.1f}s ({done} recorded), second run {second * 1000:.0f} ms (skipped); "
          f"startup ready {ready:.1f}s -> {'OK' if ready <= 10 else 'SLOW'}")
    return ready <= 10 and second < 1


async def main():
    client = AsyncIOMotorClient(ENV["MONGO_URL"])
    src, db = client[ENV["DB_NAME"]], client[LOAD_DB]
    ok = True
    try:
        t0 = time.time()
        await seed(src, db)
        print(f"seeded {N_V} vehicles / {N_R} routes / {N_E} events in {time.time() - t0:.0f}s into {LOAD_DB}")
        ok &= await boot_check(db)
        from services import precompute
        from routes import community, events, trips, mapview
        t = time.perf_counter()
        await precompute.refresh_all()
        print(f"precompute refresh (boards, stats, trends, vocabulary, map cluster pyramid): {time.perf_counter() - t:.1f}s "
              f"in the background job; {await db.map_cells.count_documents({})} map cells")
        ranks = await db.lb_ranks.count_documents({})
        world = dict(w=-180, s=-85, e=180, n=85)
        us = dict(w=-125, s=24, e=-66, n=50)
        sf = dict(w=-122.6, s=37.6, e=-122.2, n=37.9)
        street = dict(w=-122.43, s=37.77, e=-122.41, n=37.78)
        hot = {
            "map_world_z2": lambda: mapview.map_view(**world, zoom=2, user=GUEST),
            "map_us_z4": lambda: mapview.map_view(**us, zoom=4, user=VIEWER),
            "map_region_z9": lambda: mapview.map_view(w=-123.6, s=37.0, e=-121.2, n=38.6, zoom=9, user=VIEWER),
            "map_metro_z10": lambda: mapview.map_view(w=-123.0, s=37.4, e=-121.8, n=38.2, zoom=10, user=VIEWER),
            "map_sf_z11": lambda: mapview.map_view(**sf, zoom=11, user=VIEWER),
            "map_street_z17": lambda: mapview.map_view(**street, zoom=17, user=VIEWER),
            "map_nearest": lambda: mapview.map_nearest(lat=37.77, lng=-122.42, layers="scans,routes,events", mine=False, limit=6, user=VIEWER),
            "events_upcoming": lambda: events.list_events(scope="upcoming", type="", lat=None, lng=None, radius_km=None, limit=60, sort="", user=VIEWER),
            "events_past": lambda: events.list_events(scope="past", type="", lat=None, lng=None, radius_km=None, limit=60, sort="", user=VIEWER),
            "events_top": lambda: events.top_events(user=VIEWER),
            "routes_feed": lambda: trips.routes_feed(limit=30, user=VIEWER),
            "routes_search": lambda: trips.routes_feed(limit=30, q="coast ro", user=VIEWER),
            "vehicle_suggest": lambda: community.feed_suggest(q="por", user=VIEWER),
        }
        served = {
            "stats": lambda: community.community_stats(user=VIEWER),
            "leaderboards": lambda: community.community_leaderboards(user=VIEWER),
            "style_trends": lambda: community.community_style_trends(user=VIEWER),
            "standings": lambda: community.user_standings("load_u9", user=VIEWER),
        }
        await db.command("profile", 2)
        res = {}
        for name, fn in hot.items():
            res[name] = (*await timed(fn), 300)
        for name, fn in served.items():
            res[name] = (*await timed(fn), 100)
        await db.command("profile", 0)
        scans = {}
        async for p in db["system.profile"].find({"planSummary": {"$regex": "COLLSCAN"}}, {"ns": 1, "command": 1}):
            ns = p["ns"].split(".", 1)[1]
            if ns != "system.profile":
                scans[ns] = scans.get(ns, 0) + 1
        for name, (ms, size, limit) in res.items():
            big = name.startswith("map_") and size > 200_000
            print(f"{name:18s} p95 {ms:7.1f} ms (target {limit})  payload {size / 1000:6.1f} KB  {'OK' if ms <= limit and not big else 'FAIL'}")
            ok &= ms <= limit and not big
        print(f"lb_ranks docs: {ranks} (every ranked member, no cap)")
        print("COLLSCAN on served paths:", scans or "none")
        ok &= not scans
        print("RESULT", "PASS" if ok else "FAIL")
    finally:
        await client.drop_database(LOAD_DB)
        print("dropped", LOAD_DB)


asyncio.run(main())
