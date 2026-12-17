import io
import uuid

from conftest import _track, mdb, now

CAT_NAMES = {"race_tracks": "Race Tracks", "space": "Space Centres & Launch Sites", "heritage_rail": "Heritage Railways & Stations"}


def mk_landmark(slug, lat=52.075, lng=-1.016667, category="race_tracks", mode="point", radius=1500, waypoints=None,
                country="United Kingdom", continent="Europe", photo=True):
    lid = _track("landmarks", "id", f"tscheck-{slug}-{uuid.uuid4().hex[:8]}")
    _track("landmark_checkins", "landmark_id", lid)
    _track("landmark_photos", "landmark_id", lid)
    _track("comments", "target_id", lid)
    _track("reactions", "target_id", lid)
    mdb.landmarks.insert_one({
        "id": lid, "name": f"tscheck {slug}", "category": category, "categories": [category], "lat": lat, "lng": lng,
        "geo": {"type": "Point", "coordinates": [lng, lat]}, "city": "Tscheckville", "country": country,
        "continent": continent, "heritage": False, "about": "tscheck landmark",
        "photo": {"thumb": "https://upload.wikimedia.org/x.jpg", "page": "https://commons.wikimedia.org/wiki/File:x.jpg",
                  "artist": "Tscheck", "licence": "CC BY 2.0"} if photo else None,
        "checkin": {"mode": mode, "radius_m": radius, "accuracy_cap_m": 100, "waypoints": waypoints or []},
        "heart_count": 0, "checkin_count": 0, "last_checkin_at": None, "created_at": now()})
    return lid


def png_bytes():
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (64, 64), (200, 30, 30)).save(b, "PNG")
    return b.getvalue()
