"""Lightweight guest-mode showcase: 5 personas, each with 1 vehicle + 1 route,
plus 5 persona events. Guests (is_guest) see ONLY persona-flagged data; the live
app for real users is untouched.

Vehicles are rendered fresh through the CURRENT pipeline (recognize_car +
generate_sprite -> neural rembg cutout + scenic background) from real source
photos, so no stale chroma-key artifacts.

Idempotent: wipes existing persona users/vehicles/routes/events, then reseeds.
Prints progress per item (run in the background and tail the log).

Run:  python seed_guest_demo.py
"""
import asyncio
import io
import os
import sys
import uuid
import base64
from datetime import datetime, timezone, timedelta

import httpx
from PIL import Image
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

from demo_route_paths import DEMO_ROUTE_PATHS
from services.ai import recognize_car, generate_sprite

load_dotenv()


def log(*a):
    print(*a, flush=True)


def _downscale(raw: bytes, max_edge: int = 768) -> str:
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = img.size
    if max(w, h) > max_edge:
        s = max_edge / float(max(w, h))
        img = img.resize((int(w * s), int(h * s)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


async def _photo_b64(url: str) -> str | None:
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as c:
            r = await c.get(url)
            r.raise_for_status()
            return _downscale(r.content)
    except Exception as e:
        log("  fetch failed:", e)
        return None


# persona home cities (well separated so pins never overlap)
PERSONAS = [
    {"name": "Pixel Pete",   "av": "/avatars/av1.png", "city": (34.0522, -118.2437),  # LA
     "quests": 34, "route": "Coastal Cruise",   "etype": "Cars & Coffee",
     "photo": "https://images.pexels.com/photos/627724/pexels-photo-627724.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"name": "Turbo Tanya",  "av": "/avatars/av2.png", "city": (51.5074, -0.1278),    # London
     "quests": 51, "route": "Downtown Loop",    "etype": "Track Day",
     "photo": "https://images.pexels.com/photos/27786691/pexels-photo-27786691.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"name": "Cruise Carlos","av": "/avatars/av3.png", "city": (41.3874, 2.1686),     # Barcelona
     "quests": 27, "route": "Old Town Wander",  "etype": "Meet",
     "photo": "https://images.pexels.com/photos/7873720/pexels-photo-7873720.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"name": "Neon Nadia",   "av": "/avatars/av4.png", "city": (35.6762, 139.6503),   # Tokyo
     "quests": 44, "route": "Sunset Boulevard", "etype": "Cruise",
     "photo": "https://images.pexels.com/photos/37458437/pexels-photo-37458437.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
    {"name": "Drift Dan",    "av": "/avatars/av5.png", "city": (52.5200, 13.4050),    # Berlin
     "quests": 19, "route": "Mountain Pass Run","etype": "Show",
     "photo": "https://images.pexels.com/photos/5807638/pexels-photo-5807638.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"},
]

BADGE_POOL = [
    "first_scan", "scans_5", "scans_10", "scans_25", "scans_50",
    "type_car_1", "type_car_10", "scans_100", "scans_150",
]
ROUTE_TAGS = [["scenic", "coastal"], ["city", "twisty"], ["old-town", "chill"],
              ["scenic", "sunset"], ["mountain", "epic"]]
EVENT_TITLES = ["Sunrise Cars & Coffee", "City Circuit Track Day",
                "Old Town Meetup", "Golden Hour Cruise", "Pixel Show & Shine"]


def _jit(v, seed):
    return round(v + ((seed % 7) - 3) * 0.008, 5)


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]

    # --- wipe existing persona data (users, vehicles, routes, events, reactions) ---
    old = await db.users.find({"persona": True}, {"user_id": 1, "_id": 0}).to_list(1000)
    old_ids = [u["user_id"] for u in old]
    if old_ids:
        q = {"user_id": {"$in": old_ids}}
        await db.users.delete_many(q)
        await db.car_records.delete_many(q)
        await db.routes.delete_many(q)
    await db.car_records.delete_many({"persona": True})
    await db.routes.delete_many({"persona": True})
    await db.events.delete_many({"persona": True})
    log(f"wiped {len(old_ids)} old personas + persona vehicles/routes/events")

    now = datetime.now(timezone.utc)
    persona_ids = []
    vehicle_ids = []

    for pi, p in enumerate(PERSONAS):
        label = p["name"]
        log(f"[{pi+1}/5] {label}: fetching photo...")
        b64 = await _photo_b64(p["photo"])
        if not b64:
            log(f"  SKIP {label}: no photo")
            continue

        log(f"  recognizing vehicle...")
        try:
            car = await recognize_car(b64)
        except Exception as e:
            log(f"  recognize failed ({e}); using generic Car")
            car = {"vehicle_type": "Car", "make": "Unknown", "model": "Ride"}
        vt = car.get("vehicle_type") or "Car"
        log(f"  -> {car.get('make')} {car.get('model')} ({vt}); rendering sprite...")

        sprite = None
        for attempt in range(2):
            sprite = await generate_sprite(b64, car)
            if sprite and sprite.get("sprite"):
                break
            log(f"  sprite attempt {attempt+1} failed, retrying...")
        if not sprite or not sprite.get("sprite"):
            log(f"  FAIL {label}: sprite generation failed")
            continue
        log(f"  sprite OK (bg={sprite.get('sprite_bg')}, suspect={sprite.get('suspect')})")

        pid = f"persona_{uuid.uuid4().hex[:10]}"
        persona_ids.append(pid)
        await db.users.insert_one({
            "user_id": pid,
            "email": f"{pid}@personas.pixelgarage.app",
            "name": p["name"],
            "picture": p["av"],
            "password_hash": None,
            "auth_provider": "persona",
            "persona": True,
            "is_guest": False,
            "earned_badges": BADGE_POOL[: min(pi + 4, len(BADGE_POOL))],
            "total_quests_completed": p["quests"],
            "created_at": (now - timedelta(days=40 + pi)).isoformat(),
        })

        lat, lng = p["city"]
        vid = str(uuid.uuid4())
        vehicle_ids.append((vid, pid))
        await db.car_records.insert_one({
            "id": vid,
            "user_id": pid,
            "user_name": p["name"],
            "user_picture": p["av"],
            "persona": True,
            "collected": True,
            "make": car.get("make"),
            "model": car.get("model"),
            "year": car.get("year"),
            "color": car.get("color"),
            "livery": car.get("livery"),
            "body_type": car.get("body_type"),
            "vehicle_type": vt,
            "confidence": car.get("confidence") or "High",
            "description": car.get("description"),
            "sprite_image": sprite["sprite"],
            "sprite_transparent": sprite.get("sprite_transparent"),
            "sprite_bg": sprite.get("sprite_bg"),
            "original_image": p["photo"],
            "traits": [],
            "lat": _jit(lat, pi), "lng": _jit(lng, pi + 3),
            "location_precision": "city",
            "created_at": (now - timedelta(days=pi * 2, hours=pi)).isoformat(),
        })

        # one public route
        rpath = DEMO_ROUTE_PATHS.get(p["route"], {})
        pts = rpath.get("points") or [{"lat": lat, "lng": lng},
                                      {"lat": lat + 0.01, "lng": lng + 0.01}]
        await db.routes.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": pid,
            "user_name": p["name"],
            "user_picture": p["av"],
            "persona": True,
            "name": p["route"],
            "description": "A favorite drive worth remembering.",
            "points": pts,
            "distance_km": rpath.get("distance_km", round(4 + pi * 1.3, 2)),
            "duration_sec": 1200 + pi * 400,
            "source": "manual",
            "visibility": "public",
            "tags": ROUTE_TAGS[pi % len(ROUTE_TAGS)],
            "driven_at": (now - timedelta(days=pi + 1)).isoformat(),
            "created_at": (now - timedelta(days=pi + 1)).isoformat(),
        })

        # one upcoming event hosted by this persona
        estart = (now + timedelta(days=pi * 3 + 3, hours=9)).replace(minute=0, second=0, microsecond=0)
        eend = estart + timedelta(hours=3)
        await db.events.insert_one({
            "id": f"evt_{uuid.uuid4().hex[:12]}",
            "creator_id": pid,
            "creator_name": p["name"],
            "creator_picture": p["av"],
            "persona": True,
            "title": EVENT_TITLES[pi % len(EVENT_TITLES)],
            "description": "A relaxed community gathering — bring your ride and say hi!",
            "type": p["etype"],
            "location": {"name": f"{p['name']}'s home turf",
                         "lat": _jit(lat, pi + 1), "lng": _jit(lng, pi + 2),
                         "address": None, "precision": "exact"},
            "start_at": estart.isoformat(),
            "end_at": eend.isoformat(),
            "url": None,
            "cover_image": None,
            "recurrence": "none",
            "recurrence_until": None,
            "status": "active",
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        })
        log(f"  seeded {label}: vehicle + route + event")

    # reactions so "Most Loved" populates for guests
    reactions = []
    for idx, (vid, owner) in enumerate(vehicle_ids):
        for r in range(idx % 4):
            reactor = persona_ids[(idx + r + 1) % len(persona_ids)]
            if reactor == owner:
                continue
            reactions.append({
                "target_type": "vehicle", "target_id": vid,
                "user_id": reactor, "reaction": "heart",
                "updated_at": now.isoformat(),
            })
    if reactions:
        await db.reactions.insert_many(reactions)

    log(f"DONE: {len(persona_ids)} personas, {len(vehicle_ids)} vehicles, "
        f"{len(reactions)} reactions")


if __name__ == "__main__":
    asyncio.run(main())
