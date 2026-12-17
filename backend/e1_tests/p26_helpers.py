import uuid

from conftest import _track, mdb, tsuser

SILVERSTONE = (52.0733, -1.0147)


def lvl5_user():
    c = tsuser()
    mdb.users.update_one({"user_id": c.user_id}, {"$set": {"xp": 1300}})
    _track("landmark_suggestions", "user_id", c.user_id)
    return c


def suggest(c, slug, lat=51.2001, lng=-0.5001, reason="tscheck reason that is long enough to pass", category="car_culture"):
    r = c.post("/landmark-suggestions", data={"name": f"tscheck-{slug}-{uuid.uuid4().hex[:6]}", "category": category,
                                              "reason": reason, "lat": str(lat), "lng": str(lng)})
    if r.status_code == 200:
        _track("landmark_suggestions", "id", r.json()["id"])
    return r


def track_landmark(lid):
    _track("landmarks", "id", lid)
    _track("landmark_checkins", "landmark_id", lid)
