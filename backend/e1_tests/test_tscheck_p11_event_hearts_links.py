"""Phase 11 API: event hearts (+ one rolled-up notification, host rejected), host visibility save,
route linked to a missing vehicle, encyclopedia community list."""
import uuid
from conftest import mdb, login, now, MEMBER, MEMBER_EMAIL, ADMIN_EMAIL, _track, _seed_user

S = uuid.uuid4().hex[:6]
PLAIN_EMAIL = f"tscheck-p11-plain-{S}@example.com"
_seed_user(f"tscheck-p11-plain-{S}", PLAIN_EMAIL)


def _event(eid):
    _track("events", "id", eid)
    mdb.events.insert_one({"id": eid, "tscheck": True, "creator_id": MEMBER, "creator_name": "tscheck user",
        "title": f"tscheck-p11-{S}", "description": "x", "type": "Meet", "status": "active", "visibility": "public",
        "location": {"name": "x", "lat": 37.79, "lng": -122.39, "precision": "exact"}, "event_tz": "UTC",
        "start_at": "2099-01-01T17:00:00+00:00", "end_at": "2099-01-01T20:00:00+00:00", "recurrence": "none",
        "created_at": now()})


def test_event_heart_toggle_and_notification():
    eid = f"evt_tscheckp11{S}"
    _event(eid)
    host, other = login(MEMBER_EMAIL), login(ADMIN_EMAIL)
    r = host.post("/community/react", json={"target_type": "event", "target_id": eid, "reaction": "heart"})
    assert r.status_code == 403, r.text
    r = other.post("/community/react", json={"target_type": "event", "target_id": eid, "reaction": "heart"})
    assert r.status_code == 200, r.text
    assert other.get(f"/events/{eid}").json()["reactions"].get("heart") == 1
    notes = list(mdb.notifications.find({"user_id": MEMBER, "dedupe_key": f"reaction:event:{eid}"}))
    assert len(notes) == 1
    r = other.post("/community/react", json={"target_type": "event", "target_id": eid, "reaction": "heart"})
    assert r.status_code == 200
    assert (other.get(f"/events/{eid}").json()["reactions"] or {}).get("heart", 0) == 0
    mdb.reactions.delete_many({"target_id": eid}); mdb.notifications.delete_many({"dedupe_key": f"reaction:event:{eid}"})


def test_host_visibility_save():
    eid = f"evt_tscheckp11v{S}"
    _event(eid)
    host = login(MEMBER_EMAIL)
    r = host.put(f"/events/{eid}", json={"visibility": "private"})
    assert r.status_code == 200, r.text
    assert mdb.events.find_one({"id": eid})["visibility"] == "private"
    r = login(PLAIN_EMAIL).put(f"/events/{eid}", json={"visibility": "public"})
    assert r.status_code in (403, 404), r.text


def test_route_missing_vehicle_and_encyclopedia_community():
    rid = f"tscheck-p11-rt-{S}"
    _track("routes", "id", rid)
    mdb.routes.insert_one({"id": rid, "tscheck": True, "user_id": MEMBER, "name": rid, "points": [{"lat": 1, "lng": 1}, {"lat": 1.01, "lng": 1.01}],
        "distance_km": 1, "visibility": "public", "vehicle": {"id": f"tscheck-gone-{S}", "make": "X", "model": "Y"}, "vehicle_private": True,
        "created_at": now()})
    d = login(ADMIN_EMAIL).get(f"/routes/{rid}").json()
    assert d.get("vehicle_unavailable") is True and not d.get("vehicle"), d  # owner-private vehicle hidden from others
    vid = f"tscheck-p11-cv-{S}"
    _track("car_records", "id", vid)
    mdb.car_records.insert_one({"id": vid, "tscheck": True, "user_id": MEMBER, "make": f"Tsc{S}", "model": "Mod", "vehicle_type": "Car",
        "year": "1995", "visibility": "public", "collected": True, "created_at": now()})
    c = login(ADMIN_EMAIL).get("/encyclopedia/community", params={"make": f"Tsc{S}", "model": "Mod"})
    assert c.status_code == 200, c.text
    body = c.json(); items = body if isinstance(body, list) else body.get("items") or body.get("vehicles")
    assert [i["id"] for i in items] == [vid]
