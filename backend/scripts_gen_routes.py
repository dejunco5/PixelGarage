"""One-off: fetch street-following geometry from OSRM for the demo + persona
routes, update the DB, and write a static `demo_route_paths.py` module so the
seed scripts reproduce the same real-street paths. Straight diagonal lines out,
diverse real routes in.
"""
import asyncio
import json
import os
import urllib.request

from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

OSRM = "https://router.project-osrm.org/route/v1/driving/"

# name -> list of (lat, lng) waypoints in a distinct city with rich streets.
ROUTES = {
    # persona routes
    "Coastal Cruise":     [(37.7594, -122.5107), (37.7803, -122.5137), (37.8021, -122.4736)],  # SF Ocean Beach -> Presidio
    "Downtown Loop":      [(41.8836, -87.6270), (41.8790, -87.6230), (41.8760, -87.6300), (41.8836, -87.6270)],  # Chicago Loop
    "Mountain Pass Run":  [(35.4658, -83.9088), (35.4810, -83.9200), (35.4959, -83.9370)],  # Tail of the Dragon, NC
    "Sunset Boulevard":   [(34.0980, -118.3270), (34.0905, -118.3700), (34.0817, -118.4110)],  # LA Sunset Blvd
    "Old Town Wander":    [(41.3809, -2.1735), (41.3835, -2.1770), (41.3851, -2.1725), (41.3820, -2.1700)],  # Barcelona Gothic (approx)
    # demo account routes
    "Pacific Coast Cruise": [(34.0370, -118.6800), (34.0270, -118.5900), (34.0089, -118.4973)],  # Malibu PCH -> Santa Monica
    "Downtown Night Loop":  [(40.7128, -74.0060), (40.7075, -74.0113), (40.7033, -74.0100), (40.7128, -74.0060)],  # Lower Manhattan loop
}


def fetch(waypoints):
    coords = ";".join(f"{lng},{lat}" for lat, lng in waypoints)
    url = f"{OSRM}{coords}?overview=full&geometries=geojson"
    with urllib.request.urlopen(url, timeout=30) as r:
        data = json.loads(r.read().decode())
    route = data["routes"][0]
    coords = route["geometry"]["coordinates"]  # [lng, lat]
    dist_km = round(route["distance"] / 1000.0, 2)
    # downsample to <= 48 points, keep first & last
    if len(coords) > 48:
        step = len(coords) / 48.0
        idx = sorted(set([int(i * step) for i in range(48)] + [len(coords) - 1]))
        coords = [coords[i] for i in idx]
    points = [{"lat": round(c[1], 6), "lng": round(c[0], 6)} for c in coords]
    return points, dist_km


async def main():
    paths = {}
    for name, wps in ROUTES.items():
        pts, dist = fetch(wps)
        paths[name] = {"points": pts, "distance_km": dist}
        print(f"{name}: {len(pts)} pts, {dist} km")

    # write static module
    with open(os.path.join(os.path.dirname(__file__), "demo_route_paths.py"), "w") as f:
        f.write('"""Precomputed street-following point paths for demo + persona routes.\n')
        f.write('Generated via OSRM. Keyed by route name.\n"""\n\n')
        f.write("DEMO_ROUTE_PATHS = " + json.dumps(paths, indent=4) + "\n")
    print("wrote demo_route_paths.py")

    # update DB
    c = AsyncIOMotorClient(os.environ["MONGO_URL"])
    db = c[os.environ["DB_NAME"]]
    demo = await db.users.find_one({"email": "demo@pixelgarage.app"}, {"user_id": 1})
    demo_id = demo["user_id"] if demo else None

    for name, data in paths.items():
        upd = {"$set": {"points": data["points"], "distance_km": data["distance_km"]}}
        # persona routes
        r1 = await db.routes.update_many({"name": name, "persona": True}, upd)
        # demo account routes (+ any guest clones of them)
        r2 = await db.routes.update_many({"name": name, "user_id": {"$ne": None}, "persona": {"$ne": True}}, upd)
        print(f"updated {name}: persona={r1.modified_count} others={r2.modified_count}")

    c.close()


if __name__ == "__main__":
    asyncio.run(main())
