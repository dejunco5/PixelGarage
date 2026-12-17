"""Phase 25 landmarks: the one-time import of the approved set (Phase 24c `final_set.jsonl`) and the check-in range
rule. Place names come from the data (city · country), never reverse geocoding."""
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from core.db import db

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "landmarks" / "final_set.jsonl"
ROUTE66_FILE = DATA_FILE.with_name("route66_additions.jsonl")  # Phase 27: verified Route 66 stops

CATEGORIES = {
    "race_tracks": "Race Tracks", "roads_passes": "Famous Roads & Passes", "car_culture": "Car-Culture Spots",
    "garages": "Historic Garages & Factories", "transport_museums": "Transport Museums",
    "airports": "Airports & Airfields", "marinas_harbours": "Marinas & Harbours",
    "heritage_rail": "Heritage Railways & Stations", "space": "Space Centres & Launch Sites",
    "cycling": "Velodromes & Cycling Landmarks", "offroad": "Off-Road & Trail Parks",
}
ACCURACY_CAP_M = 100
# Display-label corrections for source typos, applied on import and by an idempotent migration (Phase 27).
LABEL_FIXES = {"Q172851": "Circuit de Spa-Francorchamps"}  # Wikidata label "Spa-Francochamps Circuit"


def landmark_id(row: dict) -> str:
    if row.get("qid"):
        return f"lm_{row['qid']}"
    import hashlib
    return "lm_" + hashlib.md5(f"{row['label']}|{row['lat']:.4f}|{row['lng']:.4f}".encode()).hexdigest()[:12]


def _about(row: dict) -> str:
    if row.get("reason"):
        return row["reason"].rstrip(".") + "."
    cls = (row.get("class") or "").strip()
    where = row.get("country")
    if cls and cls != "curated":
        return f"{cls[0].upper()}{cls[1:]}{f' in {where}' if where else ''}."
    return f"{CATEGORIES[row['category']].rstrip('s')} in {where}." if where else ""


def doc_from_row(row: dict) -> dict:
    """The stored landmark (data fields only; counters are set once on insert)."""
    ci = row.get("checkin") or {}
    wps = [[float(p["lat"]), float(p["lng"])] for p in (row.get("waypoints") or [])
           if p.get("lat") is not None and p.get("lng") is not None]
    photo = row.get("photo") or None
    return {
        "id": landmark_id(row), "qid": row.get("qid"), "name": LABEL_FIXES.get(row.get("qid"), row["label"]),
        "category": row["category"],
        "categories": row.get("categories") or [row["category"]], "class": row.get("class"),
        "lat": float(row["lat"]), "lng": float(row["lng"]),
        "geo": {"type": "Point", "coordinates": [float(row["lng"]), float(row["lat"])]},
        "city": row.get("city"), "country": row.get("country"), "continent": row.get("continent"),
        "heritage": bool(row.get("heritage")), "enwiki": row.get("enwiki"), "about": _about(row),
        "photo": {k: photo.get(k) for k in ("thumb", "page", "artist", "licence")} if photo else None,
        "checkin": {"mode": ci.get("mode") or "point", "radius_m": int(ci.get("radius_m") or 300),
                    "accuracy_cap_m": int(ci.get("accuracy_cap_m") or ACCURACY_CAP_M), "waypoints": wps},
    }


async def import_landmarks(path: Path = DATA_FILE) -> dict:
    """Idempotent: upsert every row by id; counters and created_at only on first insert."""
    from pymongo import UpdateOne
    now = datetime.now(timezone.utc).isoformat()
    ops, seen = [], set()
    with open(path) as f:
        for line in f:
            if not line.strip():
                continue
            d = doc_from_row(json.loads(line))
            if d["id"] in seen:
                continue
            seen.add(d["id"])
            ops.append(UpdateOne({"id": d["id"]}, {"$set": d, "$setOnInsert": {
                "heart_count": 0, "checkin_count": 0, "last_checkin_at": None, "created_at": now}}, upsert=True))
    for i in range(0, len(ops), 500):
        await db.landmarks.bulk_write(ops[i:i + 500], ordered=False)
    await db.precomputed.delete_one({"_id": "map:cells"})  # the map pyramid picks the new layer up
    return {"landmarks": len(ops)}


async def ensure_indexes():
    await db.landmarks.create_index("id", unique=True)
    await db.landmarks.create_index([("geo", "2dsphere")], name="landmarks_geo")
    for field in ("heart_count", "checkin_count", "last_checkin_at"):
        await db.landmarks.create_index([(field, -1), ("id", 1)], name=f"lm_{field}")
        await db.landmarks.create_index([("category", 1), (field, -1), ("id", 1)], name=f"lm_cat_{field}")
    await db.landmark_checkins.create_index([("landmark_id", 1), ("user_id", 1)], unique=True, name="lmci_once")
    await db.landmark_checkins.create_index([("user_id", 1), ("checked_in_at", -1)], name="lmci_user")
    await db.landmark_checkins.create_index([("landmark_id", 1), ("checked_in_at", -1)], name="lmci_landmark")
    await db.landmark_photos.create_index([("landmark_id", 1), ("created_at", -1)], name="lmp_landmark")
    await db.landmark_photos.create_index("id", unique=True)
    await db.landmark_photos.create_index("user_id")
    await db.landmarks.create_index("creator_id", sparse=True)
    await db.landmark_suggestions.create_index("id", unique=True)
    await db.landmark_suggestions.create_index([("geo", "2dsphere")], name="lms_geo")
    await db.landmark_suggestions.create_index([("status", 1), ("created_at", 1)], name="lms_queue")
    await db.landmark_suggestions.create_index([("user_id", 1), ("created_at", -1)], name="lms_user")


async def apply_label_fixes() -> int:
    """Idempotent: set the corrected names on landmarks and the copies kept on check-ins."""
    n = 0
    for qid, name in LABEL_FIXES.items():
        lid = f"lm_{qid}"
        n += (await db.landmarks.update_one({"id": lid, "name": {"$ne": name}}, {"$set": {"name": name}})).modified_count
        await db.landmark_checkins.update_many({"landmark_id": lid, "name": {"$ne": name}}, {"$set": {"name": name}})
    return n


def haversine_m(lat1, lng1, lat2, lng2) -> float:
    r1, r2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((r2 - r1) / 2) ** 2 + math.cos(r1) * math.cos(r2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(a))


def range_check(lm: dict, lat: float, lng: float, accuracy) -> tuple[bool, float]:
    """(in range, metres to the nearest check-in point). Reach = radius + GPS accuracy capped at 100 m;
    for lines any waypoint counts. Only the server decides; a client "in range" claim is ignored."""
    ci = lm.get("checkin") or {}
    acc = min(max(float(accuracy or 0), 0.0), float(ci.get("accuracy_cap_m") or ACCURACY_CAP_M))
    points = [(lm["lat"], lm["lng"])] + [tuple(p) for p in ci.get("waypoints") or []]
    dist = min(haversine_m(lat, lng, p[0], p[1]) for p in points)
    return dist <= float(ci.get("radius_m") or 0) + acc, dist


def is_private(user: dict) -> bool:
    return (user.get("preferences") or {}).get("profileVisibility") == "private"


async def drop_member_landmarks(uid: str):
    """Account deletion: remove the member's check-ins and photos (files too) and fix the landmark counters."""
    ids = await db.landmark_checkins.distinct("landmark_id", {"user_id": uid})
    photos = await db.landmark_photos.find({"user_id": uid}, {"_id": 0, "image": 1}).to_list(5000)
    await db.landmark_checkins.delete_many({"user_id": uid})
    await db.landmark_photos.delete_many({"user_id": uid})
    if photos:
        from services.storage import delete_values
        await delete_values([p.get("image") for p in photos])
    for lid in ids:
        last = await db.landmark_checkins.find({"landmark_id": lid}, {"_id": 0, "checked_in_at": 1}) \
            .sort("checked_in_at", -1).limit(1).to_list(1)
        await db.landmarks.update_one({"id": lid}, {"$set": {
            "checkin_count": await db.landmark_checkins.count_documents({"landmark_id": lid}),
            "last_checkin_at": last[0]["checked_in_at"] if last else None}})
