import uuid
from conftest import _track, mdb, now

def seed_ci(uid, lid, category="race_tracks", country="United Kingdom", continent="Europe", private=False, when=None):
    cid = _track("landmark_checkins", "id", f"tscheck-p27ci-{uuid.uuid4().hex[:10]}")
    mdb.landmark_checkins.insert_one({"id": cid, "landmark_id": lid, "user_id": uid, "user_name": "tscheck user",
        "user_private": private, "name": f"tscheck {lid}", "category": category, "country": country,
        "continent": continent, "lat": 0, "lng": 0, "checked_in_at": when or now()})
    return cid

def badges(c):
    p = c.get("/profile"); assert p.status_code == 200, p.text
    return {b["id"]: b for b in p.json()["badges"]}, p.json()
