"""One-off recovery: rebuild the demo account garage + a couple of routes after
an accidental wipe, then personas are re-seeded from it via seed_personas.py.
"""
import os
import uuid
from datetime import datetime, timezone, timedelta

from pymongo import MongoClient
from dotenv import load_dotenv

from demo_route_paths import DEMO_ROUTE_PATHS

load_dotenv()

DEMO_EMAIL = "demo@pixelgarage.app"

SPRITES = {
    "porsche": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/b70314f3f4d057c950e5f7d454701ee845c88b2529f7e11fab75a468666430c1.png",
    "supra": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/19d1c73d47c02368bdb3b787657c473be0d154acd776499faa598f4289f6c86d.png",
    "f150": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/74dadf0df69f2bb4d7741f848f6851d66253e884f5b5b1b9e195a7c1235cc62b.png",
    "wrangler": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/2422414e537e201ead889afd701fd21def5b9e50aa65b321dbdaf3637787f661.png",
    "ducati": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/739015b40c289a3602c048ccdd29bbec9d7b795d1b95a53eb88d8dc38ba92e4e.png",
    "beetle": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/69e06c91055e345c09db9a590505061a748cf1c065a9b0cc4cefef17e748ca6a.png",
    "tesla": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/68beb189839c17e63157a5d30f318b4cee38b4839fbd8ed319d6fd86365d8380.png",
    "defender": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/88b87a37358a42cd99b02c829c7b7d112418e15ee44de68121164cfaf4ffc1d6.png",
    "vespa": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/3fa6bbe0bfdeceff86fe9788ebe2acb3c33666e665659ee987f34d110b878117.png",
    "skyline": "https://static.prod-images.emergentagent.com/jobs/2a839995-1bc2-4028-83b8-caa0eddbde65/images/83269a681526466e26f9de59902ffd7c963a43d32aada5885aea9bfe06801093.png",
}

# make, model, year, color, type, sprite, traits, (lat,lng), owned
CARS = [
    ("Porsche", "911 GT3", "2022", "Red", "Car", "porsche", ["rare", "pristine"], (34.0522, -118.2437), True),
    ("Toyota", "Supra", "1998", "Orange", "Car", "supra", ["classic", "modified"], (35.6762, 139.6503), True),
    ("Ford", "F-150", "2021", "Blue", "Truck", "f150", ["lifted"], (40.7128, -74.0060), False),
    ("Jeep", "Wrangler", "2020", "Green", "SUV", "wrangler", ["custom", "lifted"], (39.7392, -104.9903), True),
    ("Ducati", "Panigale V4", "2023", "Red", "Motorcycle", "ducati", ["rare"], (45.4642, 9.1900), False),
    ("Volkswagen", "Beetle", "1968", "Yellow", "Car", "beetle", ["classic", "weathered"], (48.1351, 11.5820), False),
    ("Tesla", "Model S", "2023", "White", "Car", "tesla", ["pristine", "luxury"], (37.7749, -122.4194), True),
    ("Land Rover", "Defender", "2022", "Silver", "SUV", "defender", ["luxury"], (51.5074, -0.1278), False),
    ("Piaggio", "Vespa", "2019", "Teal", "Scooter", "vespa", ["custom"], (41.9028, 12.4964), False),
    ("Nissan", "Skyline GT-R R34", "1999", "Blue", "Car", "skyline", ["rare", "modified"], (-33.8688, 151.2093), True),
]

DESC = "A cel-shaded pixel sprite immortalizing this ride — recognized and collected in the PixelGarage."


def main():
    c = MongoClient(os.environ["MONGO_URL"])
    db = c[os.environ["DB_NAME"]]
    demo = db.users.find_one({"email": DEMO_EMAIL}, {"user_id": 1, "name": 1, "picture": 1})
    if not demo:
        print("ERROR: demo account missing")
        return
    uid = demo["user_id"]
    uname = demo.get("name") or "Demo Driver"
    upic = demo.get("picture")

    # wipe any stray demo records first (idempotent)
    db.car_records.delete_many({"user_id": uid})
    db.routes.delete_many({"user_id": uid})

    now = datetime.now(timezone.utc)
    recs = []
    for i, (mk, md, yr, col, vt, sp, traits, (lat, lng), owned) in enumerate(CARS):
        url = SPRITES[sp]
        recs.append({
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "user_name": uname,
            "user_picture": upic,
            "vehicle_type": vt,
            "make": mk,
            "model": md,
            "year": yr,
            "color": col,
            "livery": None,
            "traits": traits,
            "body_type": vt,
            "confidence": "High",
            "description": DESC,
            "original_image": url,
            "sprite_image": url,
            "lat": lat,
            "lng": lng,
            "location_precision": "exact",
            "collected": True,
            "owned": owned,
            "created_at": (now - timedelta(days=i, hours=i * 2)).isoformat(),
        })
    db.car_records.insert_many(recs)

    # a couple of public demo routes
    routes = [
        ("Pacific Coast Cruise", (34.0522, -118.2437), ["scenic", "coastal", "chill"], 2),
        ("Downtown Night Loop", (40.7128, -74.0060), ["city", "twisty"], 5),
    ]
    for i, (name, (lat, lng), tags, days) in enumerate(routes):
        rpath = DEMO_ROUTE_PATHS.get(name, {})
        pts = rpath.get("points") or [{"lat": lat + k * 0.004, "lng": lng + k * 0.006} for k in range(7)]
        db.routes.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "user_name": uname,
            "user_picture": upic,
            "name": name,
            "description": "A favorite drive worth remembering.",
            "points": pts,
            "distance_km": rpath.get("distance_km", round(4.2 + i * 2.1, 2)),
            "duration_sec": 1500 + i * 600,
            "source": "manual",
            "visibility": "public",
            "tags": tags,
            "driven_at": (now - timedelta(days=days)).isoformat(),
            "created_at": (now - timedelta(days=days)).isoformat(),
        })

    print(f"inserted {len(recs)} demo cars + {len(routes)} routes for {uid}")


if __name__ == "__main__":
    main()
