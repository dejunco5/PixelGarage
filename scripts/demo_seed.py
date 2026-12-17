"""Persistent preview demo data (Phase 14, REQ-162..168).

  python3 scripts/demo_seed.py plant   # (re)create the demo data — idempotent, one copy
  python3 scripts/demo_seed.py clean   # remove every demo record + image; member.test / admin.test restored

- Runs only against preview (APP_URL on *.preview.emergentagent.com); refuses anything else.
- Every demo document has `demo: True` and an id starting "demo-"; images are stored under "<app>/<category>/demo/" in
  object storage and listed in `demo_meta` so clean deletes them. No AI, moderation or email calls.
- member.test / admin.test take part (vehicles, routes, follows, notifications…); their own user fields are
  snapshotted into `demo_meta` on the first plant and restored by clean.
Demo members sign in with the password in /app/memory/test_credentials.md."""
import asyncio
import math
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import bcrypt
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(ROOT, "..", "backend", ".env"))
sys.path.insert(0, os.path.join(ROOT, "..", "backend"))
sys.path.insert(0, ROOT)
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

import demo_images as img  # noqa: E402

PASSWORD = "Demo-Piston-48z"
D = {"demo": True}
META = "demo_meta"
# Account fields the app may change while demo data exists (badges, quests, XP…); restored on clean.
KEEP_FIELDS = {"_id", "user_id", "email", "password_hash", "auth_provider", "email_verified", "name", "picture", "created_at",
               "terms_accepted_at", "terms_version", "is_admin", "role", "mfa_secret", "mfa_enabled", "mfa_backup_codes"}
COLLECTIONS = ["users", "car_records", "vehicle_info", "routes", "events", "event_photos", "event_checkins", "event_interest",
               "event_photo_hearts", "comments", "comment_hearts", "reactions", "follows", "notifications", "content_reports",
               "landmark_checkins", "landmark_photos"]
# Rows the app creates for demo users / on demo content (sign-ins, alerts…), removed by clean.
USER_ROWS = ["user_sessions", "known_devices", "alert_tokens", "notification_log", "notifications", "scan_events",
             "event_interest", "event_checkins", "reactions", "comments", "comment_hearts", "event_photo_hearts", "follows",
             "landmark_checkins", "landmark_photos"]

MEMBERS = [  # key, name, timezone, avatar colour
    ("ava", "Ava Torres", "America/Los_Angeles", "#e4572e"),
    ("ben", "Ben Okafor", "America/New_York", "#2f6fdb"),
    ("chloe", "Chloé Martin", "Europe/Paris", "#8a5cd6"),
    ("dev", "Dev Patel", "America/Chicago", "#2e9e6b"),
    ("emi", "Emi Sato", "Asia/Tokyo", "#f2a541"),
]
BADGES = {"ava": ["first_scan", "scans_5", "type_car_1", "type_diecast_1", "first_located", "first_route", "host_1", "quest_1", "night_owl"],
          "ben": ["first_scan", "type_car_1", "type_fictional_1", "first_route", "quest_1"],
          "chloe": ["first_scan", "type_car_1", "type_scooter_1", "first_route", "host_1"],
          "dev": ["first_scan", "type_car_1", "type_truck_1"],
          "emi": ["first_scan", "type_car_1", "type_motorcycle_1", "host_1", "quest_1"]}
QUESTS = {"ava": (14, 6, 9), "ben": (9, 3, 5), "chloe": (6, 0, 4), "dev": (2, 1, 2), "emi": (11, 4, 7)}  # total, streak, best

# Places (lat, lng, label as the info page shows it).
SF, OAK, BERK, LA, MONT = (37.8030, -122.4490, "San Francisco, CA"), (37.8044, -122.2712, "Oakland, CA"), (37.8715, -122.2730, "Berkeley, CA"), \
    (34.0522, -118.2437, "Los Angeles, CA"), (36.6002, -121.8947, "Monterey, CA")
PARIS, CHI, TOK, KYO, PDX = (48.8566, 2.3522, "Paris, Île-de-France"), (41.8781, -87.6298, "Chicago, IL"), (35.6762, 139.6503, "Tokyo, Japan"), \
    (35.0116, 135.7681, "Kyoto, Japan"), (45.5152, -122.6784, "Portland, OR")

# id, owner, type, make, model, trim, year, colour, hex, body, rarity, flags, place, precision, artwork, days ago
V = [
    ("911", "ava", "Car", "Porsche", "911", "Carrera", "1987", "Guards Red", "#c8102e", "coupe", 71, "owned", SF, "exact", True, 0),
    ("bronco", "ava", "Car", "Ford", "Bronco", None, "1972", "Sky Blue", "#5aa9e6", "suv", 48, "", OAK, "exact", False, 1),
    ("mx5", "ava", "Car", "Mazda", "MX-5", "Miata", "1991", "Classic Red", "#d7263d", "roadster", 30, "", BERK, "obscured", True, 2),
    ("beetle", "ava", "Car", "Volkswagen", "Beetle", None, "1967", "Pastel Blue", "#9ad1d4", "hatchback", 22, "", None, None, True, 3),
    ("boneshaker", "ava", "Car", "Hot Wheels", "Bone Shaker", None, "2006", "Black", "#2b2b2b", "roadster", 35, "toy", SF, "exact", True, 4),
    ("delorean", "ben", "Car", "DeLorean", "DMC-12", None, "1981", "Stainless", "#b8bcc2", "coupe", 88, "fictional", LA, "exact", True, 1),
    ("fj40", "ben", "Car", "Toyota", "Land Cruiser", "FJ40", "1978", "Beige", "#d9c7a1", "suv", 55, "owned,private", LA, "exact", True, 2),
    ("countach", "ben", "Car", "Lamborghini", "Countach", "LP5000 S", "1985", "White", "#f4f4f4", "coupe", 96, "", MONT, "exact", True, 3),
    ("2cv", "chloe", "Car", "Citroën", "2CV", None, "1974", "Yellow", "#f2c14e", "sedan", 40, "", PARIS, "exact", True, 1),
    ("vespa", "chloe", "Scooter", "Vespa", "GTS 300", None, "2019", "Mint", "#9ee0c4", "scooter", 18, "", PARIS, "obscured", False, 2),
    ("f100", "dev", "Truck", "Ford", "F-100", None, "1956", "Turquoise", "#3fb7b0", "pickup", 60, "manual", CHI, "exact", False, 1),
    ("corvette", "dev", "Car", "Chevrolet", "Corvette", "Sting Ray", "1963", "Silver", "#a7adb5", "coupe", 78, "", CHI, "exact", True, 4),
    ("skyline", "emi", "Car", "Nissan", "Skyline", "GT-R R34", "1999", "Bayside Blue", "#1f5fbf", "coupe", 84, "", TOK, "exact", True, 1),
    ("supercub", "emi", "Motorcycle", "Honda", "Super Cub", None, "1966", "Red", "#d33a2c", "motorcycle", 26, "", KYO, "exact", True, 2),
    ("240z", "member", "Car", "Datsun", "240Z", None, "1971", "Safari Gold", "#e09f3e", "coupe", 52, "owned", SF, "exact", True, 0),
    ("mini", "member", "Car", "Mini", "Cooper", "S", "1965", "British Green", "#1d6b45", "hatchback", 33, "", SF, "obscured", True, 2),
    ("volvo", "admin", "Car", "Volvo", "240", "Wagon", "1988", "Navy", "#24365c", "wagon", 20, "manual", PDX, "exact", False, 5),
]
LORE = {
    "porsche|911": ("The rear-engined icon, refined for decades.", [("Engine", "3.2 L flat-six", False), ("Power", "231 hp", False), ("0-60 mph", "5.6 s", True)],
                    ["The 911 has kept its rear-engine layout since 1964.", "Early cars were nearly called the 901."]),
    "ford|bronco": ("Ford's original compact 4x4.", [("Engine", "4.9 L V8", False), ("Drive", "4WD", False)], ["First-gen Broncos were built from 1966 to 1977."]),
    "mazda|mx-5": ("The light, simple roadster that revived the class.", [("Engine", "1.6 L I4", False), ("Weight", "940 kg", True)],
                   ["The MX-5 is the best-selling two-seat sports car ever."]),
    "volkswagen|beetle": ("The people's car, built for 65 years.", [("Engine", "1.5 L flat-four", False)], ["Over 21 million Beetles were made."]),
    "hot wheels|bone shaker": ("A hot-rod die-cast with a skull grille.", [("Scale", "1:64", False)], ["Designed by Larry Wood in 2006."]),
    "delorean|dmc-12": ("Gull-wing doors and brushed steel.", [("Engine", "2.85 L V6", False), ("Doors", "Gull-wing", False)], ["About 9,000 were built."]),
    "toyota|land cruiser": ("Go-anywhere toughness.", [("Engine", "4.2 L I6", False)], ["FJ40s are still working on farms worldwide."]),
    "lamborghini|countach": ("The wedge that defined the poster car.", [("Engine", "4.8 L V12", False), ("Top speed", "290 km/h", True)],
                             ["Its name is a Piedmontese exclamation of amazement."]),
    "citroën|2cv": ("An umbrella on four wheels.", [("Engine", "602 cc flat-twin", False)], ["Designed to carry eggs across a ploughed field."]),
    "vespa|gts 300": ("A modern classic scooter.", [("Engine", "278 cc", False)], ["Vespa means 'wasp' in Italian."]),
    "ford|f-100": ("The truck that started America's pickup love affair.", [("Engine", "4.5 L V8", True)], ["1956 was the last year of the wraparound-windshield-free cab."]),
    "chevrolet|corvette": ("Split-window Sting Ray drama.", [("Engine", "5.4 L V8", False)], ["The 1963 split rear window lasted one year."]),
    "nissan|skyline": ("Godzilla in its R34 form.", [("Engine", "2.6 L twin-turbo I6", False), ("Drive", "AWD", False)], ["The RB26 was officially rated at 276 hp."]),
    "honda|super cub": ("The best-selling motor vehicle in history.", [("Engine", "50 cc", False)], ["More than 100 million have been built."]),
    "datsun|240z": ("Affordable sports-car style from Japan.", [("Engine", "2.4 L I6", False), ("Power", "151 hp", False)], ["It made Datsun a sports-car name."]),
    "mini|cooper": ("Small car, rally giant.", [("Engine", "1.3 L I4", False)], ["A Cooper S won the 1964 Monte Carlo Rally."]),
    "volvo|240": ("The boxy, unbreakable wagon.", [("Engine", "2.3 L I4", False)], ["Built from 1974 to 1993."]),
}
# Landmark check-ins (Phase 28 demo): member -> [(landmark id, days ago)]. Real landmark ids from the imported set.
LM = {"silverstone": "lm_Q171402", "spa": "lm_Q172851", "monza": "lm_Q171417", "monaco": "lm_Q171400", "nurburgring": "lm_Q152207",
      "goodwood": "lm_Q953716", "stelvio": "lm_Q1334855", "grossglockner": "lm_Q694270", "beaulieu": "lm_Q568785",
      "mercedes": "lm_Q707377", "heathrow": "lm_Q8691", "gemini": "lm_Q5530651", "amblers": "lm_Q3497324", "smpier": "lm_Q595439",
      "kennedy": "lm_Q48821", "suzuka": "lm_Q174170", "tsukuba": "lm_Q2097263", "daikoku": "lm_Q10938704", "matsudo": "lm_Q6788083",
      "albertpark": "lm_Q171288", "greatocean": "lm_Q74046", "panorama": "lm_Q1950645", "petersen": "lm_Q2358105",
      "cadillac": "lm_Q254602", "bluewhale": "lm_Q4930019", "canaveral": "lm_Q334465", "daytona": "lm_Q1179250",
      "indy": "lm_Q172732", "slickrock": "lm_Q2059819", "miami": "lm_Q106544792", "villeneuve": "lm_Q172860",
      "intrepid": "lm_Q1351288", "pikes": "lm_Q1423492", "stpaul": "lm_Q1587587", "sarthe": "lm_Q174090", "roses": "lm_Q15125080",
      "brooklands": "lm_Q929193", "hendon": "lm_Q1308799", "kyalami": "lm_Q171667", "fuegian": "lm_Q115044", "kalibo": "lm_Q1209088"}
VISITS = {
    "member": [("silverstone", 26), ("spa", 25), ("monza", 21), ("monaco", 20), ("nurburgring", 18), ("goodwood", 16), ("stelvio", 14),
               ("grossglockner", 13), ("beaulieu", 11), ("mercedes", 9), ("heathrow", 8), ("gemini", 6), ("amblers", 5),
               ("smpier", 3), ("kennedy", 1)],
    "admin": [("suzuka", 24), ("tsukuba", 23), ("daikoku", 22), ("matsudo", 19), ("albertpark", 12), ("greatocean", 10), ("panorama", 4)],
    "ava": [("smpier", 27), ("petersen", 22), ("cadillac", 17), ("gemini", 15), ("bluewhale", 15), ("canaveral", 9), ("daytona", 8),
            ("slickrock", 4), ("miami", 2)],
    "ben": [("indy", 28), ("daytona", 20), ("villeneuve", 13), ("intrepid", 7), ("kennedy", 6), ("pikes", 3), ("stpaul", 1)],
    "chloe": [("sarthe", 26), ("monaco", 19), ("spa", 17), ("stelvio", 12), ("roses", 10), ("brooklands", 6), ("silverstone", 2),
              ("hendon", 1)],
    "dev": [("gemini", 21), ("amblers", 20), ("indy", 11), ("kyalami", 5)],
    "emi": [("suzuka", 25), ("tsukuba", 18), ("daikoku", 14), ("matsudo", 9), ("fuegian", 7), ("kalibo", 2)],
}
# Check-in photos: (member, landmark, sky colours, ground, car body, car colour).
LM_PHOTOS = [("member", "silverstone", ("#9cc3e6", "#e8eef5"), "#4f7d45", "coupe", "#e09f3e"),
             ("member", "stelvio", ("#7fb2e5", "#d9e8f5"), "#6f7f6a", "roadster", "#c8102e"),
             ("member", "spa", ("#a3b8c8", "#dfe6ec"), "#3f6b3a", "coupe", "#e09f3e"),
             ("admin", "panorama", ("#f6c177", "#fbe3c0"), "#8a6f3b", "sedan", "#2f6fdb"),
             ("ava", "smpier", ("#ffb88c", "#ffe4c4"), "#c9b38a", "roadster", "#d7263d"),
             ("ava", "cadillac", ("#f8d49b", "#fdf0d5"), "#b9925a", "pickup", "#f4f4f4"),
             ("ben", "indy", ("#8ec5fc", "#e0f0ff"), "#5b8c51", "sedan", "#d9c7a1"),
             ("ben", "kennedy", ("#89b4e0", "#e6f0fa"), "#6a8f63", "suv", "#d9c7a1"),
             ("chloe", "sarthe", ("#c3cfe2", "#f5f7fa"), "#4a7a44", "hatchback", "#f2c14e"),
             ("chloe", "monaco", ("#74b9ff", "#dff1ff"), "#7c8a96", "hatchback", "#f2c14e"),
             ("emi", "daikoku", ("#2c3e70", "#5b6fa8"), "#3b3f4a", "coupe", "#f2a541"),
             ("emi", "suzuka", ("#a1c4fd", "#c2e9fb"), "#4c8c4a", "coupe", "#f2a541")]
LM_HEARTS = {"silverstone": ["ava", "ben", "chloe", "emi", "admin"], "smpier": ["ava", "ben", "dev", "member"],
             "suzuka": ["emi", "admin", "member"], "stelvio": ["chloe", "member"], "nurburgring": ["dev"]}
LM_TALK = [("silverstone", "chloe", "The old pit straight is still magic at sunrise."),
           ("silverstone", "member", "Got my first stamp here. The museum is worth the stop too!"),
           ("suzuka", "emi", "Figure-eight layout in person is something else."),
           ("smpier", "ava", "End of the road! Route 66 sign photo done."),
           ("stelvio", "member", "48 hairpins. Went up twice.")]

ROUTES = [  # id, owner, name, centre, vehicle, km, min, weather, tags, hearts, visibility
    ("twinpeaks", "ava", "Twin Peaks sunrise loop", (37.7544, -122.4477, "San Francisco, CA"), "911", 11.2, 34, (14.5, 0, "Clear sky", "Sun"), ["scenic", "city"], 7, "public"),
    ("pch", "ben", "Pacific Coast Highway: Malibu run", (34.0480, -118.6900, "Malibu, CA"), "countach", 42.8, 61, (21.0, 1, "Mainly clear", "CloudSun"), ["coastal", "epic", "highway"], 5, "public"),
    ("seine", "chloe", "Seine riverside cruise", PARIS, "2cv", 9.6, 38, (9.0, 3, "Overcast", "Cloud"), ["city", "chill"], 3, "public"),
    ("lakeshore", "dev", "Lake Shore Drive night cruise", (41.8800, -87.6400, "Chicago, IL"), None, 18.4, 27, (3.0, 0, "Clear sky", "Moon"), ["city", "highway"], 1, "public"),
    ("headlands", "member", "Marin Headlands climb", (37.8270, -122.4990, "Sausalito, CA"), "240z", 14.1, 29, (12.0, 2, "Partly cloudy", "CloudSun"), ["twisty", "scenic"], 0, "private"),
]


def _check_preview():
    url = os.environ.get("APP_URL", "")
    if ".preview.emergentagent.com" not in url:
        sys.exit(f"demo_seed: refusing to run — APP_URL is {url or '(unset)'}, not the preview host (*.preview.emergentagent.com). "
                 "Demo data is for preview only.")


def iso(d):
    return d.isoformat()


class Seed:
    def __init__(self, db):
        self.db, self.now, self.media = db, datetime.now(timezone.utc), []

    def upload(self, cat, data):
        """cat = a public media category (originals/sprites/avatars/events); demo images sit in <cat>/demo/."""
        from services.storage import store_bytes_sync
        url = store_bytes_sync(f"{cat}/demo", data, "image/jpeg")
        self.media.append(url)
        return url

    async def put(self, coll, docs):
        if docs:
            await self.db[coll].insert_many([{**D, **d} for d in docs])

    def person(self, u):
        return {"user_id": u["user_id"], "user_name": u["name"], "user_picture": u.get("picture"), "user_avatar_frame": u.get("avatar_frame")}

    async def run(self):
        db, now = self.db, self.now
        test = {k: await db.users.find_one({"email": f"{k}.test@example.com"}) for k in ("member", "admin")}
        meta = await db[META].find_one({"_id": "snapshot"})
        if not meta:  # first plant: remember the test accounts exactly as they were
            await db[META].insert_one({"_id": "snapshot", "users": {k: {f: v for f, v in u.items() if f not in KEEP_FIELDS}
                                                                    for k, u in test.items()}, "created_at": iso(now)})
        pw = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt()).decode()
        users = {}
        for key, name, tz, colour in MEMBERS:
            total, streak, best = QUESTS[key]
            initials = "".join(p[0] for p in name.split()[:2]).upper()
            u = {"user_id": f"demo-u-{key}", "email": f"demo-{key}@example.com", "name": name, "auth_provider": "email",
                 "password_hash": pw, "email_verified": True, "onboarded": True, "picture": self.upload("avatars", img.avatar(initials, colour)),
                 "terms_accepted_at": test["member"].get("terms_accepted_at"), "terms_version": test["member"].get("terms_version"),
                 "created_at": iso(now - timedelta(days=60)), "timezone": tz, "timezone_manual": True, "level": 2 + total // 5,
                 "xp": 120 + total * 25, "earned_badges": BADGES[key],
                 "badge_earned_at": {b: iso(now - timedelta(days=20 - i)) for i, b in enumerate(BADGES[key])},
                 "total_quests_completed": total, "quest_streak_best": best,
                 "quest_streak": {"count": streak, "last_date": (now.astimezone(ZoneInfo(tz)) - timedelta(days=1)).strftime("%Y-%m-%d")} if streak else {}}
            users[key] = u
        await self.put("users", list(users.values()))
        users.update(test)

        # Encyclopedia: one entry per model (+ a second 911 version so it groups), with body styles for Similar.
        entries, seen = [], set()
        for vid, owner, vtype, make, model, trim, year, colour, hx, body, rar, flags, place, prec, art, ago in V:
            mm = f"{make}|{model}".lower()
            if mm in seen:
                continue
            seen.add(mm)
            summary, specs, facts = LORE[mm]
            y = int(year)
            type_key = "diecast" if "toy" in flags else ""
            entries.append({"key": f"{mm}|{y - 2}-{y + 4}||{(trim or '').lower()}|{type_key}", "make_model_key": mm, "make": make,
                            "model": model, "trim": trim or "", "trim_key": (trim or "").lower(), "gen_key": "", "type_key": type_key,
                            "generation": "", "vehicle_type": vtype, "year_range": f"{y - 2}-{y + 4}", "year_start": y - 2, "year_end": y + 4,
                            "body_style": None if "toy" in flags else body, "summary": summary,
                            "specs": [{"label": a, "value": b, "estimated": e} for a, b, e in specs], "fun_facts": facts,
                            "created_at": iso(now - timedelta(days=30))})
        entries.append({**entries[0], "key": "porsche|911|1989-1994|964|carrera 4|", "trim": "Carrera 4", "trim_key": "carrera 4",
                        "gen_key": "964", "generation": "964", "year_range": "1989-1994", "year_start": 1989, "year_end": 1994,
                        "summary": "The 964 brought all-wheel drive and power steering to the 911.",
                        "fun_facts": ["The 964 was about 85% new parts."]})
        await self.put("vehicle_info", entries)

        # Vehicles: photo for all, pixel-art artwork for most; places stored as the app now does at save.
        cars = []
        for i, (vid, owner, vtype, make, model, trim, year, colour, hx, body, rar, flags, place, prec, art, ago) in enumerate(V):
            u = users[owner]
            at = now - timedelta(days=ago, hours=2 + i % 5)
            photo = self.upload("originals", img.vehicle_photo(body, hx, i))
            lat = lng = None
            if place:
                lat, lng = (place[0] + 0.004, place[1] - 0.003) if prec == "obscured" else (place[0], place[1])
            cars.append({
                "id": f"demo-v-{vid}", **self.person(u), "vehicle_type": vtype, "is_toy": "toy" in flags, "is_fictional": "fictional" in flags,
                "visibility": "private" if "private" in flags else "public", "make": make, "model": model, "trim": trim, "year": year,
                "color": colour, "body_type": body.title() if body not in ("suv",) else "SUV", "confidence": "high",
                "description": f"{year} {make} {model} in {colour}.", "vehicle_blurb": f"A {colour.lower()} {make} {model} spotted out and about.",
                "rarity_score": rar, "rarity_reason": "Seen rarely on today's roads." if rar >= 60 else "A familiar sight at meets.",
                "original_image": photo, "sprite_image": self.upload("sprites", img.vehicle_art(body, hx, i)) if art else None,
                "sprite_status": "ok" if art else "skipped", "scanned": "manual" not in flags, "owned": "owned" in flags, "collected": True,
                "lat": lat, "lng": lng, "location_precision": prec, "place_name": place[2] if place else None,
                **({"geo": {"type": "Point", "coordinates": [lng, lat]}} if place else {}),
                "spotted_at": iso(at), "created_at": iso(at), "spot_sort_at": iso(at), "owner_private": False})
        await self.put("car_records", cars)
        car = {c["id"][7:]: c for c in cars}

        # Routes: a loop around each centre; three most-hearted public ones are trending.
        routes, hearts = [], []
        fans = ["ava", "ben", "chloe", "dev", "emi", "member", "admin"]
        for n, (rid, owner, name, c, vid, km, mins, w, tags, h, vis) in enumerate(ROUTES):
            pts = [{"lat": c[0] + 0.009 * math.sin(t / 24 * 2 * math.pi), "lng": c[1] + 0.013 * math.cos(t / 24 * 2 * math.pi)} for t in range(25)]
            v = car.get(vid)
            driven = now - timedelta(days=n + 1, hours=3)
            routes.append({"id": f"demo-r-{rid}", **self.person(users[owner]), "name": name, "description": f"{name}: one of our favourite drives.",
                           "points": pts, "distance_km": km, "duration_sec": mins * 60, "source": "live" if n % 2 else "manual",
                           "vehicle": {"id": v["id"], "make": v["make"], "model": v["model"], "vehicle_type": v["vehicle_type"],
                                       "color": v["color"], "sprite_image": v["sprite_image"]} if v else None,
                           "vehicle_private": False, "weather": {"temp_c": w[0], "code": w[1], "label": w[2], "icon": w[3]},
                           "place_name": c[2] or None,  # stored at save, like the app now does
                           "visibility": vis, "owner_private": False, "driven_at": iso(driven), "driven_local_hour": 7 + n,
                           "tags": tags, "created_at": iso(driven + timedelta(hours=2))})
            hearts += [{"target_type": "route", "target_id": f"demo-r-{rid}", "user_id": users[f]["user_id"], "reaction": "heart",
                        "created_at": iso(now - timedelta(days=1)), "updated_at": iso(now - timedelta(days=1))}
                       for f in fans if f != owner][:h]
        await self.put("routes", routes)

        # Events in every state.
        def ev(eid, owner, title, typ, place, start, hours=3, vis="public", rec="none", cover=None, **extra):
            u = users[owner]
            return {"id": f"demo-e-{eid}", "creator_id": u["user_id"], "creator_name": u["name"], "creator_picture": u.get("picture"),
                    "title": title, "description": f"{title}. All makes and models welcome, bring a friend!", "type": typ,
                    "location": {"name": place[2] or "Marina Green", "lat": place[0], "lng": place[1], "address": f"Central meeting point, {place[2]}",
                                 "precision": "exact"},
                    "event_tz": {"Paris": "Europe/Paris", "Tokyo": "Asia/Tokyo", "Chicago": "America/Chicago"}.get(
                        (place[2] or "").split(",")[0], "America/Los_Angeles"),
                    "start_at": iso(start), "end_at": iso(start + timedelta(hours=hours)), "url": None,
                    "cover_image": self.upload("events", img.event_cover(eid, cover)) if cover else None, "recurrence": rec, "status": "active",
                    "visibility": vis, "created_at": iso(now - timedelta(days=14)), "updated_at": iso(now - timedelta(days=14)), **extra}
        def local(tz, days, hour, minute=0):  # a realistic local start time, `days` from today
            d = now.astimezone(ZoneInfo(tz)) + timedelta(days=days)
            return d.replace(hour=hour, minute=minute, second=0, microsecond=0).astimezone(timezone.utc)
        tue = (1 - now.astimezone(ZoneInfo("Asia/Tokyo")).weekday()) % 7 - 28  # a Tuesday four weeks back
        events = [
            ev("marina", "ava", "Cars & Coffee: Marina Green", "Cars & Coffee", SF, local("America/Los_Angeles", 5, 8, 30), cover=("#ffb88c", "#ffe4c4")),
            ev("sunset", "ben", "Sunset Cruise Night", "Cruise", LA, now - timedelta(hours=1), cover=("#ff7e5f", "#feb47b")),
            ev("concours", "chloe", "Concours de Quartier", "Show", PARIS, local("Europe/Paris", -3, 10), cover=("#a1c4fd", "#c2e9fb")),
            ev("openhouse", "dev", "Garage open house", "Meet", CHI, local("America/Chicago", 10, 14), vis="private"),
            ev("tuesday", "emi", "Tuesday Night Meet", "Meet", TOK, local("Asia/Tokyo", tue, 19, 30), rec="weekly", cover=("#43cea2", "#185a9d")),
            ev("breakfast", "member", "Datsun owners breakfast", "Cars & Coffee", SF, local("America/Los_Angeles", 12, 8)),
        ]
        past = events[2]
        occ = datetime.fromisoformat(past["start_at"]).date().isoformat()
        checkins = [{"id": f"demo-ci-{k}", "event_id": past["id"], **self.person(users[k]), "occurrence_date": occ,
                     "checked_in_at": iso(datetime.fromisoformat(past["start_at"]) + timedelta(minutes=20 * i))}
                    for i, k in enumerate(["ava", "ben", "member", "chloe"])]
        photos = [{"id": f"demo-ep-{i}", "event_id": past["id"], **self.person(users[k]),
                   "image": self.upload("events", img.vehicle_photo(b, hx, 100 + i)), "created_at": iso(now - timedelta(days=3, hours=1 - i))}
                  for i, (k, b, hx) in enumerate([("ava", "coupe", "#c8102e"), ("ben", "suv", "#d9c7a1"), ("member", "coupe", "#e09f3e"),
                                                  ("chloe", "sedan", "#f2c14e"), ("ava", "roadster", "#d7263d")])]
        past["recap"] = {"note": "What a morning! 40 cars, perfect light and croissants for everyone. Merci à tous!",
                         "photo_ids": [p["id"] for p in photos[:3]], "updated_at": iso(now - timedelta(days=2))}
        past["recap_notified"] = True
        await self.put("events", events)
        await self.put("event_checkins", checkins)
        await self.put("event_photos", photos)
        await self.put("event_photo_hearts", [{"photo_id": photos[0]["id"], "user_id": users[k]["user_id"], "created_at": iso(now - timedelta(days=2))}
                                              for k in ("ben", "member")])
        interest = [("marina", ["ben", "chloe", "member", "emi"]), ("sunset", ["ava", "dev"]), ("concours", ["ava", "ben", "member"]),
                    ("tuesday", ["emi", "ava"]), ("breakfast", ["ava", "ben"]), ("openhouse", ["emi"])]
        await self.put("event_interest", [{"event_id": f"demo-e-{e}", "user_id": users[k]["user_id"], "created_at": iso(now - timedelta(days=2))}
                                          for e, ks in interest for k in ks])
        hearts += [{"target_type": "event", "target_id": f"demo-e-{e}", "user_id": users[k]["user_id"], "reaction": "heart",
                    "created_at": iso(now - timedelta(days=1))} for e, ks in (("marina", fans[1:5]), ("breakfast", ["ava", "ben", "chloe"]),
                                                                             ("tuesday", ["ava"])) for k in ks]
        # Hearts on vehicles (Most loved, notifications).
        for vid, ks in (("countach", ["ava", "chloe", "dev", "emi", "member"]), ("911", ["ben", "chloe", "member", "admin"]),
                        ("skyline", ["ava", "ben", "dev"]), ("240z", ["ava", "ben"]), ("2cv", ["emi"])):
            hearts += [{"target_type": "vehicle", "target_id": f"demo-v-{vid}", "user_id": users[k]["user_id"], "reaction": "heart",
                        "created_at": iso(now - timedelta(hours=10))} for k in ks]
        await self.put("reactions", hearts)

        talk = [("vehicle", "demo-v-911", "ben", "That Guards Red is perfect. Where was this?"),
                ("vehicle", "demo-v-911", "ava", "Outside the Palace of Fine Arts, early Sunday!"),
                ("vehicle", "demo-v-countach", "member", "Poster car in real life!"),
                ("vehicle", "demo-v-240z", "ava", "Love the Safari Gold. Original paint?"),
                ("route", "demo-r-twinpeaks", "dev", "Did this at 6am last week. Empty roads, great views."),
                ("event", "demo-e-marina", "chloe", "Bringing the 2CV if it starts :)"),
                ("event", "demo-e-concours", "ben", "Thanks for hosting, best meet this year.")]
        comments = [{"id": f"demo-c-{i}", "target_type": t, "target_id": tid, **self.person(users[k]), "text": txt, "mentions": [],
                     "heart_count": 1 if i == 1 else 0, "created_at": iso(now - timedelta(hours=30 - i * 3)), "edited_at": None,
                     "pinned": False, "status": "visible"} for i, (t, tid, k, txt) in enumerate(talk)]
        await self.put("comments", comments)
        await self.put("comment_hearts", [{"comment_id": "demo-c-1", "user_id": users["ben"]["user_id"], "created_at": iso(now - timedelta(hours=20))}])

        follows = [("ava", "ben"), ("ben", "ava"), ("chloe", "ava"), ("dev", "emi"), ("member", "ava"), ("ben", "member"),
                   ("emi", "member"), ("admin", "chloe"), ("emi", "ava")]
        await self.put("follows", [{"follower_id": users[a]["user_id"], "following_id": users[b]["user_id"],
                                    "created_at": iso(now - timedelta(days=5))} for a, b in follows])

        m = users["member"]["user_id"]
        notes = [("follow", "New follower", "Ben Okafor started following you.", "UserPlus", "/u/demo-u-ben"),
                 ("follow", "New follower", "Emi Sato started following you.", "UserPlus", "/u/demo-u-emi"),
                 ("comment", "New comment", "Ava Torres commented on your Datsun 240Z.", "MessageCircle", "/garage?focus=demo-v-240z&comments=1"),
                 ("reaction", "New heart!", "Ava Torres and 1 other hearted your Datsun 240Z.", "Heart", "/garage?focus=demo-v-240z"),
                 ("event_interest", "Someone's interested", "Ava Torres and 1 other are interested in Datsun owners breakfast.", "Star",
                  "/events/demo-e-breakfast")]
        await self.put("notifications", [{"user_id": uid, "type": t, "title": ti, "body": b, "icon": ic, "link": ln,
                                          "read": i > 2, "created_at": iso(now - timedelta(hours=i * 4 + 1)), "dedupe_key": f"demo:{uid}:{i}"}
                                         for uid in (m, users["ava"]["user_id"]) for i, (t, ti, b, ic, ln) in enumerate(notes)])

        await self.put("content_reports", [
            {"id": "demo-rep-1", "target_type": "vehicle", "target_id": "demo-v-countach", "reporter_id": users["dev"]["user_id"],
             "reason": "Number plate is readable in the photo.", "read": False, "archived": False, "created_at": iso(now - timedelta(hours=6))},
            {"id": "demo-rep-2", "target_type": "comment", "target_id": "demo-c-2", "reporter_id": users["emi"]["user_id"],
             "reason": "Spam?", "read": False, "archived": False, "created_at": iso(now - timedelta(hours=4))},
            {"id": "demo-rep-3", "target_type": "event_photo", "target_id": "demo-ep-4", "reporter_id": users["ben"]["user_id"],
             "reason": "Not from this event.", "read": True, "archived": False, "created_at": iso(now - timedelta(days=1))},
        ])
        lm_note = await self.landmarks(users)
        await db[META].update_one({"_id": "media"}, {"$addToSet": {"urls": {"$each": self.media}}}, upsert=True)
        print(lm_note)
        print(f"planted: {len(MEMBERS)} demo members, {len(cars)} vehicles, {len(entries)} encyclopedia entries, {len(routes)} routes, "
              f"{len(events)} events, {len(photos)} event photos, {len(comments)} comments, {len(hearts)} hearts, {len(self.media)} images")


    async def landmarks(self, users):
        """Check-ins, photos, hearts and comments on real landmarks, then the real reward path (stamp XP + badges)."""
        from core.filters import search_words
        from services.gamification import apply_badges
        from services.landmarks import checkin_copy, is_private
        import services.notifications as notices
        notices.fire_push = lambda *a, **k: None  # in-app notices only: never push to real devices
        db, now = self.db, self.now
        docs = {d["id"]: d async for d in db.landmarks.find({"id": {"$in": list(LM.values())}}, {"_id": 0})}
        missing = [k for k, v in LM.items() if v not in docs]
        if missing:
            sys.exit(f"demo_seed: landmarks not imported yet: {missing}")
        t0 = iso(now)
        await db[META].update_one({"_id": "landmarks"}, {"$set": {"ids": list(LM.values())}}, upsert=True)
        checkins = []
        for key, visits in VISITS.items():
            u = users[key]
            for n, (k, ago) in enumerate(visits):
                lm = docs[LM[k]]
                at = now - timedelta(days=ago, hours=(n * 5) % 11, minutes=(n * 17) % 60)
                checkins.append({"id": f"demo-lmci-{key}-{k}", "landmark_id": lm["id"], **self.person(u), "user_private": is_private(u),
                                 "name": lm["name"], "category": lm["category"], "country": lm.get("country"),
                                 "continent": lm.get("continent"), "lat": lm["lat"], "lng": lm["lng"], "accuracy": 8,
                                 "distance_m": 0, "checked_in_at": iso(at), "name_words": search_words(lm["name"]), **checkin_copy(lm)})
        await self.put("landmark_checkins", checkins)
        when = {(c["user_id"], c["landmark_id"]): datetime.fromisoformat(c["checked_in_at"]) for c in checkins}
        photos = []
        for i, (key, k, sky, ground, body, car) in enumerate(LM_PHOTOS):
            u, lid = users[key], LM[k]
            photos.append({"id": f"demo-lmp-{i}", "landmark_id": lid, **self.person(u), "user_private": is_private(u),
                           "image": self.upload("landmarks", img.landmark_photo(i, sky, ground, body, car)),
                           "created_at": iso(when[(u["user_id"], lid)] + timedelta(minutes=12))})
        await self.put("landmark_photos", photos)
        hearts = [{"target_type": "landmark", "target_id": LM[k], "user_id": users[f]["user_id"], "reaction": "heart",
                   "created_at": iso(now - timedelta(hours=6 + i)), "updated_at": iso(now - timedelta(hours=6 + i))}
                  for k, fans in LM_HEARTS.items() for i, f in enumerate(fans)]
        await self.put("reactions", hearts)
        await self.put("comments", [{"id": f"demo-lmc-{i}", "target_type": "landmark", "target_id": LM[k], **self.person(users[f]),
                                     "text": txt, "mentions": [], "heart_count": 0, "created_at": iso(now - timedelta(hours=20 - i * 3)),
                                     "edited_at": None, "pinned": False, "status": "visible"} for i, (k, f, txt) in enumerate(LM_TALK)])
        await recount_landmarks(db, list(LM.values()))
        for key, visits in VISITS.items():  # stamp XP and landmark badges exactly as a real check-in does
            uid = users[key]["user_id"]
            await db.users.update_one({"user_id": uid}, {"$addToSet": {"landmark_stamps": {"$each": [LM[k] for k, _ in visits]}}})
            await apply_badges({"user_id": uid})
        test_ids = [users[k]["user_id"] for k in ("member", "admin")]  # their reward notices go with the demo data
        await db.notifications.update_many({"user_id": {"$in": test_ids}, "created_at": {"$gte": t0}}, {"$set": D})
        await db.notification_log.update_many({"user_id": {"$in": test_ids}, "first_sent_at": {"$gte": t0}}, {"$set": D})
        return f"landmarks: {len(checkins)} check-ins, {len(photos)} photos, {len(hearts)} hearts, {len(LM_TALK)} comments"


async def recount_landmarks(db, ids):
    """Stored landmark counters from what's left (check-ins, hearts), copied onto check-ins; boards and map rebuild."""
    from services.landmarks import sync_checkins
    for lid in ids:
        last = await db.landmark_checkins.find({"landmark_id": lid}, {"_id": 0, "checked_in_at": 1}).sort("checked_in_at", -1).limit(1).to_list(1)
        await db.landmarks.update_one({"id": lid}, {"$set": {
            "checkin_count": await db.landmark_checkins.count_documents({"landmark_id": lid}),
            "last_checkin_at": last[0]["checked_in_at"] if last else None,
            "heart_count": await db.reactions.count_documents({"target_type": "landmark", "target_id": lid, "reaction": "heart"})}})
        await sync_checkins(lid)
    await db.precomputed.delete_many({"_id": {"$in": ["community:boards", "community:stats", "community:seasonal", "map:cells"]}})


async def remove(db, restore):
    ids = [u["user_id"] for u in await db.users.find({"demo": True}, {"user_id": 1}).to_list(100)]
    emails = [u["email"] for u in await db.users.find({"demo": True}, {"email": 1}).to_list(100)]
    totals = {}
    lm_meta = await db[META].find_one({"_id": "landmarks"}) or {}
    lm_ids = set(lm_meta.get("ids") or [])
    for c, f in (("landmark_checkins", "landmark_id"), ("landmark_photos", "landmark_id")):
        lm_ids |= set(await db[c].distinct(f, {"$or": [{"demo": True}, {"user_id": {"$in": ids}}]}))
    lm_ids |= set(await db.reactions.distinct("target_id", {"target_type": "landmark", "$or": [{"demo": True}, {"user_id": {"$in": ids}}]}))
    async for c in db.landmark_checkins.find({"demo": True, "user_id": {"$nin": ids}}, {"user_id": 1, "landmark_id": 1}):
        await db.users.update_one({"user_id": c["user_id"]}, {"$pull": {"landmark_stamps": c["landmark_id"]}})  # test accounts' demo stamps
    for c in COLLECTIONS:
        totals[c] = (await db[c].delete_many({"demo": True})).deleted_count
    for c in USER_ROWS:  # rows the app made for demo users, and on demo content
        q = {"$or": [{"user_id": {"$in": ids}}, {"follower_id": {"$in": ids}}, {"following_id": {"$in": ids}},
                     {"target_id": {"$regex": "^demo-"}}, {"event_id": {"$regex": "^demo-"}}, {"photo_id": {"$regex": "^demo-"}},
                     {"comment_id": {"$regex": "^demo-"}}, {"link": {"$regex": "demo-"}}]}
        n = (await db[c].delete_many(q)).deleted_count
        if n:
            totals[c] = totals.get(c, 0) + n
    totals["notification_log"] = totals.get("notification_log", 0) + (await db.notification_log.delete_many({"demo": True})).deleted_count
    for c in ("security_events", "login_attempts"):
        totals[c] = (await db[c].delete_many({"email": {"$in": emails}})).deleted_count
    if lm_ids:
        await recount_landmarks(db, sorted(lm_ids))
        totals["landmarks recounted"] = len(lm_ids)
    await db[META].delete_one({"_id": "landmarks"})
    media = await db[META].find_one({"_id": "media"}) or {}
    urls = [u for u in media.get("urls", []) if "/demo/" in u]
    if urls:
        from services.storage import delete_values_sync
        delete_values_sync(urls)
    await db[META].delete_one({"_id": "media"})
    print("removed", {k: v for k, v in totals.items() if v}, "| images", len(urls))
    snap = await db[META].find_one({"_id": "snapshot"})
    if restore and snap:
        for key, fields in snap["users"].items():
            u = await db.users.find_one({"email": f"{key}.test@example.com"})
            if not u:
                continue
            unset = {f: "" for f in u if f not in KEEP_FIELDS and f not in fields}
            await db.users.update_one({"_id": u["_id"]}, {"$set": fields, **({"$unset": unset} if unset else {})})
            print("restored", f"{key}.test@example.com")
        await db[META].delete_one({"_id": "snapshot"})


async def main(cmd):
    _check_preview()
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    if cmd == "clean":
        await remove(db, restore=True)
        await db[META].drop()
        return
    await remove(db, restore=False)  # idempotent: replace any previous copy, keep the original snapshot
    await Seed(db).run()
    # Phase 19 stored fields (heart_count, make_lc, mm_key, route start): same idempotent backfill as scripts/p19.
    import subprocess
    subprocess.run([sys.executable, os.path.join(ROOT, "p19", "backfill.py")], check=True, cwd=os.path.join(ROOT, "..", "backend"))


if __name__ == "__main__":
    if sys.argv[1:] not in (["plant"], ["clean"]):
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1]))
