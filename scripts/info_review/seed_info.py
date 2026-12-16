"""Seed / clean temporary info-page review data (tag tscheck-). Usage: seed_info.py plant|clean"""
import asyncio, base64, io, json, math, os, sys, urllib.request
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient
from PIL import Image

SNAP = "/tmp/info_snapshot.json"
IMG = {
    "sprite": "https://static.prod-images.emergentagent.com/jobs/ab32ff96-188d-4d4c-a4bd-62765e95795f/images/977c12454a096515e800a509fb8e7cbf218c90434a0ab02893a796fbe8585b72.jpeg",
    "cover": "https://static.prod-images.emergentagent.com/jobs/ab32ff96-188d-4d4c-a4bd-62765e95795f/images/5a45794bfb48e1e17f4fdb0bb2472e8b040eaa7ded994984898cd4af3a05a3a5.jpeg",
    "att1": "https://static.prod-images.emergentagent.com/jobs/ab32ff96-188d-4d4c-a4bd-62765e95795f/images/c398c66dfad42e5fafbe0504911b029f537e377695bf19f3635c5e13df64ca39.jpeg",
    "att2": "https://static.prod-images.emergentagent.com/jobs/ab32ff96-188d-4d4c-a4bd-62765e95795f/images/ba5d5fb5b66d5df1a01b8d1bcda225a1f208d09b8b1f749ec6ea512e97df2a59.jpeg",
    "photo911": "https://static.prod-images.emergentagent.com/jobs/ab32ff96-188d-4d4c-a4bd-62765e95795f/images/c88341f073823927278aa86fd191f58e650f300212e4a9928aa1a601a264f014.jpeg",
    "beetle": "https://static.prod-images.emergentagent.com/jobs/ab32ff96-188d-4d4c-a4bd-62765e95795f/images/0773a286b58d6d110f754a2a352dc9e11d53a42ab97e6cb94c27b0298102918c.jpeg",
}
USER_FIELDS = ["xp", "level", "earned_badges", "badge_earned_at", "badge_source", "quest_state", "quest_streak",
               "quest_streak_best", "timezone", "stats_cache", "rarity_points"]
COLS = ["car_records", "vehicle_info", "routes", "events", "event_photos", "event_interest", "event_checkins",
        "comments", "comment_hearts", "reactions", "event_photo_hearts"]


def data_url(url, max_w=1024):
    raw = urllib.request.urlopen(url, timeout=30).read()
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def iso(dt):
    return dt.isoformat()


OTHER_ID, OTHER_EMAIL = "user_tscheckother", "tscheck-other@example.com"


async def clean(db, users):
    await db.users.delete_many({"tscheck": True})
    for c in ("user_sessions", "notifications", "alert_tokens", "known_devices", "notification_log"):
        await db[c].delete_many({"user_id": OTHER_ID})
    for c in COLS:
        r = await db[c].delete_many({"tscheck": True})
        if r.deleted_count:
            print("deleted", c, r.deleted_count)
    for c, f in (("event_interest", "event_id"), ("reactions", "target_id"), ("comments", "target_id"), ("content_reports", "target_id"),
                 ("event_photo_hearts", "photo_id")):  # rows created through the UI during checks
        await db[c].delete_many({f: {"$regex": "tscheck"}})
    if os.path.exists(SNAP):
        snap = json.load(open(SNAP))
        since = snap.pop("_started")
        for email, fields in snap.items():
            uid = users[email]["user_id"]
            sets = {k: v for k, v in fields.items() if v is not None}
            unsets = {k: "" for k, v in fields.items() if v is None}
            await db.users.update_one({"user_id": uid}, {"$set": sets, **({"$unset": unsets} if unsets else {})})
            n = await db.notifications.delete_many({"user_id": uid, "created_at": {"$gte": since}, "demo": {"$ne": True}})
            print("restored", email, "notifications removed", n.deleted_count)
        os.remove(SNAP)


async def main(mode):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    users = {e: await db.users.find_one({"email": e}) for e in ("member.test@example.com", "admin.test@example.com")}
    await clean(db, users)
    if mode == "clean":
        return
    now = datetime.now(timezone.utc)
    json.dump({"_started": iso(now), **{e: {f: u.get(f) for f in USER_FIELDS} for e, u in users.items()}},
              open(SNAP, "w"), default=str)
    m, a = users["member.test@example.com"], users["admin.test@example.com"]
    # A plain (non-admin) second member for the "other member" views; same password as the test accounts.
    import bcrypt
    other = {k: v for k, v in m.items() if k != "_id"}
    other.update({"tscheck": True, "user_id": OTHER_ID, "email": OTHER_EMAIL, "name": "Other Driver", "earned_badges": [], "xp": 0, "level": 1,
                  "badge_earned_at": {}, "badge_source": {}, "quest_state": {}, "secret_progress": {},
                  "password_hash": bcrypt.hashpw(b"Velvet-Piston-48z", bcrypt.gensalt()).decode()})
    await db.users.insert_one(other)
    who = lambda u: {"user_id": u["user_id"], "user_name": u.get("name"), "user_picture": u.get("picture"),  # noqa: E731
                     "user_avatar_frame": u.get("avatar_frame")}
    T = {"tscheck": True}
    sprite, photo, beetle = data_url(IMG["sprite"]), data_url(IMG["photo911"]), data_url(IMG["beetle"])
    cover, att1, att2 = data_url(IMG["cover"]), data_url(IMG["att1"]), data_url(IMG["att2"])
    lat, lng = 37.7793, -122.4192
    veh_id, beetle_id = "tscheck-veh-911", "tscheck-veh-beetle"
    created = iso(now - timedelta(days=2))
    await db.car_records.insert_many([{
        **T, "id": veh_id, **who(m), "vehicle_type": "Car", "is_toy": False, "is_fictional": False, "visibility": "public",
        "make": "Porsche", "model": "911", "trim": "Carrera", "year": "1987", "color": "Guards Red",
        "body_type": "Coupe", "confidence": "high", "generation": "G-model", "year_range": "1974-1989",
        "description": "A Guards Red G-model 911 Carrera coupe with Fuchs wheels.",
        "vehicle_blurb": "This Carrera wears the classic Guards Red paint and period Fuchs wheels, parked on a quiet street.",
        "original_image": photo, "sprite_image": sprite, "sprite_status": "ok", "scanned": True, "bg_mode": "default",
        "art_style": "pixel_art", "rarity_score": 62, "rarity_reason": "Well-kept air-cooled 911s are getting scarce on the street.",
        "lat": lat, "lng": lng, "location_precision": "exact", "place_name": "San Francisco, CA", "geo": {"type": "Point", "coordinates": [lng, lat]},
        "collected": True, "owned": False, "notes": "Spotted outside the bakery on Hayes St. Owner said it's a 1987 with the G50 gearbox.",
        "traits": ["Classic", "Air-cooled"], "share_id": "tscheckshare911", "shared": True, "created_at": created, "spotted_at": created, "spot_sort_at": created,
        "owner_private": False,
    }, {
        **T, "id": beetle_id, **who(m), "vehicle_type": "Car", "visibility": "public", "make": "Volkswagen",
        "model": "Beetle", "year": "1972", "color": "Yellow", "original_image": beetle, "sprite_status": "skipped",
        "scanned": False, "lat": lat + 0.01, "lng": lng - 0.01, "location_precision": "obscured", "place_name": "San Francisco, CA", "collected": True,
"created_at": iso(now - timedelta(days=1)), "spot_sort_at": iso(now - timedelta(days=1)),
        "owner_private": False,
    }])
    await db.vehicle_info.insert_one({
        **T, "key": "porsche|911|1974-1989|g-model|carrera|", "make_model_key": "porsche|911", "trim": "Carrera",
        "trim_key": "carrera", "gen_key": "g-model", "type_key": "", "is_fictional": False, "year_range": "1974-1989",
        "generation": "G-model", "year_start": 1974, "year_end": 1989, "make": "Porsche", "model": "911",
        "vehicle_type": "Car",
        "specs": [{"label": "Engine", "value": "3.2 L flat-six", "estimated": False},
                  {"label": "Power", "value": "231 hp", "estimated": False},
                  {"label": "0-100 km/h", "value": "5.6 s", "estimated": False},
                  {"label": "Top speed", "value": "245 km/h", "estimated": False},
                  {"label": "Weight", "value": "1,210 kg", "estimated": False},
                  {"label": "Value today", "value": "$70,000–$95,000", "estimated": True}],
        "summary": "The G-model 911 Carrera is the last of the classic impact-bumper 911s, with a 3.2-litre air-cooled flat-six and a reputation for reliability.",
        "fun_facts": ["The 3.2 Carrera was the first 911 to get the G50 five-speed gearbox in 1987.",
                      "Guards Red was one of Porsche's most popular colours of the 1980s.",
                      "Porsche built around 76,000 Carreras between 1984 and 1989."],
        "created_at": iso(now - timedelta(days=30)),
    })
    await db.reactions.insert_many([{**T, "target_type": "vehicle", "target_id": veh_id, "user_id": a["user_id"],
                                     "reaction": "heart", "created_at": iso(now - timedelta(hours=30))}])
    cmt = lambda tt, tid, u, text, h, **kw: {**T, "id": f"cmt_tscheck{abs(hash((tid, text))) % 10**8}", "target_type": tt,  # noqa: E731
                                             "target_id": tid, "user_id": u["user_id"], "user_name": u.get("name"),
                                             "user_picture": u.get("picture"), "user_avatar_frame": u.get("avatar_frame"),
                                             "text": text, "mentions": [], "heart_count": kw.get("hearts", 0),
                                             "created_at": iso(now - timedelta(hours=h)), "edited_at": None,
                                             "pinned": kw.get("pinned", False), "status": "visible"}
    # Route around Golden Gate Park, linked to the 911.
    pts = [{"lat": 37.7694 + 0.004 * math.sin(i / 6), "lng": -122.4862 + 0.0016 * i} for i in range(40)]
    route_id = "tscheck-route-ggp"
    await db.routes.insert_one({
        **T, "id": route_id, **who(m), "name": "Sunday loop through Golden Gate Park",
        "description": "Easy morning drive past the windmills and down to Ocean Beach.",
        "points": pts, "distance_km": 6.4, "duration_sec": 1260, "source": "manual",
        "vehicle": {"id": veh_id, "make": "Porsche", "model": "911", "vehicle_type": "Car", "color": "Guards Red", "sprite_image": sprite},
        "vehicle_private": False, "weather": {"temp_c": 16.5, "code": 1, "label": "Mainly clear", "icon": "CloudSun"},
        "visibility": "public", "owner_private": False, "driven_at": iso(now - timedelta(days=1, hours=3)),
        "driven_local_hour": 9, "tags": ["scenic", "coastal"], "created_at": iso(now - timedelta(days=1)),
    })
    await db.reactions.insert_one({**T, "target_type": "route", "target_id": route_id, "user_id": a["user_id"],
                                   "reaction": "heart", "created_at": iso(now - timedelta(hours=20))})
    up_id, past_id = "evt_tscheckupcoming", "evt_tscheckpast"
    loc = {"name": "Ferry Building Plaza", "lat": 37.7955, "lng": -122.3937,
           "address": "1 Ferry Building, San Francisco, CA 94111", "precision": "exact"}
    start = (now + timedelta(days=5)).replace(hour=17, minute=0, second=0, microsecond=0)
    pstart = (now - timedelta(days=9)).replace(hour=17, minute=0, second=0, microsecond=0)
    ev = lambda eid, title, desc, s: {**T, "id": eid, "creator_id": m["user_id"], "creator_name": m.get("name"),  # noqa: E731
                                      "creator_picture": m.get("picture"), "creator_avatar_frame": m.get("avatar_frame"),
                                      "title": title, "description": desc, "type": "Meet", "location": loc,
                                      "event_tz": "America/Los_Angeles", "start_at": iso(s), "end_at": iso(s + timedelta(hours=3)),
                                      "url": None, "cover_image": cover, "recurrence": "none", "recurrence_until": None,
                                      "status": "active", "visibility": "public", "created_at": iso(now - timedelta(days=12)),
                                      "updated_at": iso(now - timedelta(days=2))}
    await db.events.insert_many([
        ev(up_id, "Golden Hour Classics Meet", "Bring your classic or your daily. We'll park along the plaza from 5 pm, coffee carts on site.", start),
        ev(past_id, "Autumn Air-cooled Meetup", "A relaxed evening for air-cooled Porsches and VWs by the bay.", pstart),
    ])
    await db.event_interest.insert_many([{**T, "event_id": up_id, "user_id": a["user_id"], "created_at": iso(now - timedelta(days=1))},
                                         {**T, "event_id": past_id, "user_id": a["user_id"], "created_at": iso(now - timedelta(days=11))}])
    photos = [
        {**T, "id": "evp_tscheck1", "event_id": up_id, **who(a), "image": att1, "created_at": iso(now - timedelta(hours=10))},
        {**T, "id": "evp_tscheck2", "event_id": past_id, **who(a), "image": att1, "created_at": iso(pstart + timedelta(hours=1))},
        {**T, "id": "evp_tscheck3", "event_id": past_id, **who(m), "image": att2, "created_at": iso(pstart + timedelta(hours=2))},
    ]
    await db.event_photos.insert_many(photos)
    await db.event_photo_hearts.insert_one({**T, "photo_id": "evp_tscheck2", "user_id": m["user_id"], "created_at": iso(now - timedelta(days=8))})
    await db.comments.insert_many([
        cmt("vehicle", veh_id, a, "That Guards Red is stunning. Is it the G50 gearbox?", 26, hearts=1),
        cmt("vehicle", veh_id, m, "Yes — the owner said it's a 1987, so G50.", 25),
        cmt("route", route_id, a, "Great loop! The windmill stretch is my favourite.", 18),
        cmt("event", up_id, m, "Update: coffee carts confirmed, and parking opens at 4:30.", 6, pinned=True),
        cmt("event", up_id, a, "Count me in, bringing the roadster.", 5),
        cmt("event_photo", "evp_tscheck1", m, "Love that grille!", 4),
        cmt("event", past_id, a, "Thanks for hosting, great turnout!", 24 * 8),
        cmt("event_photo", "evp_tscheck2", m, "What a beauty.", 24 * 8),
    ])
    first = (await db.comments.find_one({"tscheck": True, "target_type": "vehicle", "user_id": a["user_id"]}))["id"]
    await db.comment_hearts.insert_one({**T, "comment_id": first, "user_id": m["user_id"], "created_at": iso(now - timedelta(hours=24))})
    print("planted", veh_id, beetle_id, route_id, up_id, past_id)

asyncio.run(main(sys.argv[1]))
