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

# Real vehicle photos (the "photo" view, distinct from the pixel sprite).
PHOTOS = {
    "porsche": "https://images.unsplash.com/photo-1680553986778-e833de3ffd0b?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1NzB8MHwxfHNlYXJjaHwxfHxyZWQlMjBQb3JzY2hlJTIwOTExJTIwR1QzJTIwc3BvcnRzJTIwY2FyfGVufDB8fHx8MTc4NDQxODYwOXww&ixlib=rb-4.1.0&q=85",
    "supra": "https://images.pexels.com/photos/36417232/pexels-photo-36417232.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    "f150": "https://images.unsplash.com/photo-1551830820-330a71b99659?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NTYxODF8MHwxfHNlYXJjaHwxfHxibHVlJTIwRm9yZCUyMEYtMTUwJTIwcGlja3VwJTIwdHJ1Y2t8ZW58MHx8fHwxNzg0NDE4NjA5fDA&ixlib=rb-4.1.0&q=85",
    "wrangler": "https://images.unsplash.com/photo-1602250309868-9bf2fe138f11?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1MDZ8MHwxfHNlYXJjaHwyfHxncmVlbiUyMEplZXAlMjBXcmFuZ2xlciUyMG9mZi1yb2FkJTIwU1VWfGVufDB8fHx8MTc4NDQxODYyNHww&ixlib=rb-4.1.0&q=85",
    "ducati": "https://images.pexels.com/photos/15083099/pexels-photo-15083099.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
    "beetle": "https://images.unsplash.com/photo-1565520651265-1148c3b277f4?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1ODh8MHwxfHNlYXJjaHwxfHxjbGFzc2ljJTIweWVsbG93JTIwVm9sa3N3YWdlbiUyMEJlZXRsZSUyMDE5Njh8ZW58MHx8fHwxNzg0NDE4NjI0fDA&ixlib=rb-4.1.0&q=85",
    "tesla": "https://images.unsplash.com/photo-1453491945771-a1e904948959?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2Mzl8MHwxfHNlYXJjaHwxfHx3aGl0ZSUyMFRlc2xhJTIwTW9kZWwlMjBTJTIwc2VkYW58ZW58MHx8fHwxNzg0NDE4NjI0fDA&ixlib=rb-4.1.0&q=85",
    "defender": "https://images.unsplash.com/photo-1659596513612-23f9db4984aa?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwxfHxzaWx2ZXIlMjBMYW5kJTIwUm92ZXIlMjBEZWZlbmRlciUyMFNVVnxlbnwwfHx8fDE3ODQ0MTg2NDB8MA&ixlib=rb-4.1.0&q=85",
    "vespa": "https://images.unsplash.com/photo-1666275898279-29e7b777bafb?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1ODF8MHwxfHNlYXJjaHwxfHx0ZWFsJTIwUGlhZ2dpbyUyMFZlc3BhJTIwc2Nvb3RlcnxlbnwwfHx8fDE3ODQ0MTg2NDF8MA&ixlib=rb-4.1.0&q=85",
    "skyline": "https://images.unsplash.com/photo-1743308283954-f391790c418e?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1NzR8MHwxfHNlYXJjaHwyfHxibHVlJTIwTmlzc2FuJTIwU2t5bGluZSUyMEdULVIlMjBSMzR8ZW58MHx8fHwxNzg0NDE4NjQwfDA&ixlib=rb-4.1.0&q=85",
}

# Descriptions that describe the actual VEHICLE (not the sprite).
DESCRIPTIONS = {
    "porsche": "A track-bred icon — the 911 GT3 pairs a screaming naturally-aspirated flat-six with razor-sharp handling and that unmistakable fixed rear wing.",
    "supra": "The legendary MK4 Supra, home of the bulletproof 2JZ inline-six — a '90s tuner hero adored for its huge power potential and timeless lines.",
    "f150": "America's best-selling pickup — the F-150 blends everyday practicality with serious towing muscle and a go-anywhere attitude.",
    "wrangler": "Built for the trail — the Wrangler's solid axles, removable roof and boxy silhouette make it the definitive off-road icon.",
    "ducati": "Ducati's MotoGP-derived superbike — the Panigale V4 wraps a howling 1,100cc V4 engine in aggressive Italian bodywork.",
    "beetle": "The people's car — this air-cooled classic Beetle charmed the world with its friendly curves and simple, rear-engined design.",
    "tesla": "The EV that changed everything — the Model S delivers ludicrous acceleration, long range and a minimalist, tech-forward cabin.",
    "defender": "Rugged luxury reborn — the modern Defender tackles the toughest terrain while keeping you pampered on the road.",
    "vespa": "La dolce vita on two wheels — the Vespa's steel monocoque and retro styling have defined Italian scooter cool since 1946.",
    "skyline": "Godzilla itself — the R34 GT-R's twin-turbo RB26 engine and ATTESA all-wheel drive made it a JDM legend on road, track and screen.",
}

# Blurbs about the SPECIFIC pictured vehicle (info-page only, above the summary).
BLURBS = {
    "porsche": "This 911 GT3 wears a vivid, track-focused red over a low, muscular stance, crowned by a towering fixed rear wing, a deep front splitter and lightweight center-lock wheels. Every panel looks shaped for downforce, from the vented hood to the aggressive lower diffuser.",
    "supra": "Finished in a bold orange, this MK4 Supra shows off its sleek, muscular fastback profile and the signature tall rear spoiler that defined its era. Wide rear fenders and those unmistakable flowing curves give it a proper '90s Japanese supercar presence.",
    "f150": "This blue F-150 stands tall behind a bold, broad grille and chunky tires, its full-size cab and long bed projecting rugged, work-ready capability. The squared-off body and high ground clearance make it look at home on the job site or the open highway.",
    "wrangler": "This green Wrangler is pure off-road attitude — an upright windshield, round headlamps flanking the iconic seven-slot grille, and knobby tires on rugged wheels. Its boxy, removable-top body sits high on a stance built for the trail.",
    "ducati": "This Ducati Panigale V4 gleams in racing red, its sculpted fairings, single-sided swingarm and stubby tail giving it a coiled, ready-to-pounce stance. Aggressive aero winglets, a sharp LED headlight and a compact rear complete its superbike look.",
    "beetle": "This sunny yellow Beetle charms with its rounded, bug-like silhouette, bright chrome bumpers and simple round headlights set into curved fenders. The classic domed roofline and small steel wheels give this air-cooled icon its timeless, friendly character.",
    "tesla": "This white Model S carries a clean, minimalist shape — a smooth grille-less nose, flush door handles and a sweeping fastback roofline. Aero-optimized wheels and tight panel gaps underline its sleek, high-tech electric character.",
    "defender": "This silver Defender blends rugged and refined: a boxy, upright body with short overhangs, squared wheel arches and chunky tires on sturdy alloys. Its purposeful, high-riding stance makes its go-anywhere intent unmistakable.",
    "vespa": "This teal Vespa is Italian style on two wheels, with its smooth pressed-steel body, rounded front shield and single headlight. The step-through frame, small wheels and curvy rear cowl give it that effortlessly retro scooter charm.",
    "skyline": "Finished in its signature bright blue, this R34 GT-R shows a wide, purposeful body, boxy flared fenders and the trademark round tail lights. A large rear wing, aggressive front bumper and multi-spoke wheels mark it out as a legendary all-wheel-drive performance machine.",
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
            "description": DESCRIPTIONS[sp],
            "vehicle_blurb": BLURBS[sp],
            "original_image": PHOTOS[sp],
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
