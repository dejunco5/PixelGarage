"""Phase 11: event hearts (REQ-118..120), Garage record extras (REQ-123), community list for
encyclopedia entries (REQ-124), private "Driven in" vehicle flag (REQ-122)."""
import uuid
from datetime import datetime, timedelta, timezone

from motor.motor_asyncio import AsyncIOMotorClient

from conftest import BASE_URL, MONGO_URL, DB_NAME, register_and_verify, login_session, seed_car_record, _run, _cleanup_user

API = f"{BASE_URL}/api"


def _db_op(fn):
    async def go():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            return await fn(c[DB_NAME])
        finally:
            c.close()
    return _run(go())


def _users():
    a, b = (f"p11_{k}_{uuid.uuid4().hex[:8]}@example.com" for k in "ab")
    register_and_verify(a, name="P11 Host")
    register_and_verify(b, name="P11 Fan")
    return a, b, login_session(a), login_session(b)


def _seed_event(creator_id, **extra):
    now = datetime.now(timezone.utc)
    ev = {"id": f"evt_p11{uuid.uuid4().hex[:8]}", "creator_id": creator_id, "creator_name": "P11 Host", "title": "P11 Meet",
          "type": "meet", "status": "active", "visibility": "public", "event_tz": "UTC",
          "start_at": (now + timedelta(days=3)).isoformat(), "end_at": (now + timedelta(days=3, hours=2)).isoformat(),
          "location": {"name": "Lot", "lat": 37.7, "lng": -122.4, "address": "1 Lot St"}, "created_at": now.isoformat(), **extra}
    _db_op(lambda db: db.events.insert_one(dict(ev)))
    return ev


def test_event_hearts_toggle_counts_and_notification():
    a, b, sa, sb = _users()
    try:
        ev = _seed_event(sa.user_id)
        heart = {"target_type": "event", "target_id": ev["id"], "reaction": "heart"}
        r = sb.post(f"{API}/community/react", json=heart)
        assert r.status_code == 200 and r.json()["counts"]["heart"] == 1 and r.json()["my_reaction"] == "heart"
        d = sb.get(f"{API}/events/{ev['id']}").json()
        assert d["reactions"]["heart"] == 1 and d["my_reaction"] == "heart"
        listed = [e for e in sb.get(f"{API}/events").json()["events"] if e["id"] == ev["id"]]
        assert listed and listed[0]["reactions"]["heart"] == 1
        notes = _db_op(lambda db: db.notifications.find({"user_id": sa.user_id, "type": "reaction"}).to_list(10))
        assert len(notes) == 1 and notes[0]["link"] == f"/events/{ev['id']}" and "P11 Meet" in notes[0]["body"]
        # Second tap removes it; no extra notification.
        r = sb.post(f"{API}/community/react", json=heart)
        assert r.json()["counts"]["heart"] == 0 and r.json()["my_reaction"] is None
        assert _db_op(lambda db: db.notifications.count_documents({"user_id": sa.user_id, "type": "reaction"})) == 1
        # Hosts can't heart their own event.
        assert sa.post(f"{API}/community/react", json=heart).status_code == 403
        # Deleting the event removes its hearts.
        sb.post(f"{API}/community/react", json=heart)
        assert sa.delete(f"{API}/events/{ev['id']}").status_code == 200
        assert _db_op(lambda db: db.reactions.count_documents({"target_type": "event", "target_id": ev["id"]})) == 0
    finally:
        _run(_cleanup_user(a))
        _run(_cleanup_user(b))


def test_event_hearts_hidden_event_404():
    a, b, sa, sb = _users()
    try:
        ev = _seed_event(sa.user_id, status="hidden")
        r = sb.post(f"{API}/community/react", json={"target_type": "event", "target_id": ev["id"], "reaction": "heart"})
        assert r.status_code == 404
    finally:
        _run(_cleanup_user(a))
        _run(_cleanup_user(b))


def test_garage_record_has_hearts_and_encyclopedia_flag():
    a, b, sa, sb = _users()
    try:
        rec = seed_car_record(sa.user_id, make="Porsche", model="P11Model")
        _db_op(lambda db: db.vehicle_info.insert_one({"key": f"p11-{uuid.uuid4().hex[:6]}", "make": "Porsche", "model": "P11Model",
                                                      "make_model_key": "porsche|p11model"}))
        d = sa.get(f"{API}/garage/{rec['id']}").json()
        assert d["has_encyclopedia"] is True and d["reactions"] == {"heart": 0}
    finally:
        _db_op(lambda db: db.vehicle_info.delete_many({"make_model_key": "porsche|p11model"}))
        _run(_cleanup_user(a))
        _run(_cleanup_user(b))


def test_encyclopedia_community_lists_public_matching_vehicles():
    a, b, sa, sb = _users()
    try:
        older = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        v1 = seed_car_record(sa.user_id, make="Datsun", model="P11Z", year="1972", created_at=older)
        v2 = seed_car_record(sa.user_id, make="datsun", model="p11z", year="1978")
        seed_car_record(sa.user_id, make="Datsun", model="P11Z", year="1990")  # outside the range
        seed_car_record(sa.user_id, make="Datsun", model="P11Z", year="1975", visibility="private")
        seed_car_record(sa.user_id, make="Datsun", model="P11Zed", year="1975")  # other model
        r = sb.get(f"{API}/encyclopedia/community", params={"make": "Datsun", "model": "P11Z", "year_range": "1969–1978"})
        assert r.status_code == 200
        ids = [v["id"] for v in r.json()["vehicles"]]
        assert ids == [v2["id"], v1["id"]] and r.json()["total"] == 2
        all_years = sb.get(f"{API}/encyclopedia/community", params={"make": "Datsun", "model": "P11Z"}).json()
        assert all_years["total"] == 3
        assert requests_get_guest(f"{API}/encyclopedia/community?make=Datsun&model=P11Z")["total"] == 3
    finally:
        _run(_cleanup_user(a))
        _run(_cleanup_user(b))


def requests_get_guest(url):
    import requests
    return requests.get(url).json()


def test_route_with_private_vehicle_is_flagged_unavailable():
    a, b, sa, sb = _users()
    try:
        rec = seed_car_record(sa.user_id, visibility="private")
        rid = str(uuid.uuid4())
        _db_op(lambda db: db.routes.insert_one({
            "id": rid, "user_id": sa.user_id, "name": "P11 loop", "visibility": "public", "source": "manual",
            "points": [{"lat": 37.7, "lng": -122.4}, {"lat": 37.71, "lng": -122.41}], "created_at": datetime.now(timezone.utc).isoformat(),
            "vehicle": {"id": rec["id"], "make": "Porsche", "model": "911"}, "vehicle_private": True}))
        other = sb.get(f"{API}/routes/{rid}").json()
        assert other["vehicle"] is None and other["vehicle_unavailable"] is True
        own = sa.get(f"{API}/routes/{rid}").json()
        assert own["vehicle"]["id"] == rec["id"] and not own.get("vehicle_unavailable")
        # Deleted vehicle: flagged for everyone (owner too), snapshot name kept.
        _db_op(lambda db: db.car_records.delete_one({"id": rec["id"]}))
        _db_op(lambda db: db.routes.update_one({"id": rid}, {"$unset": {"vehicle_private": ""}}))
        for s in (sa, sb):
            d = s.get(f"{API}/routes/{rid}").json()
            assert d["vehicle_unavailable"] is True and d["vehicle"]["make"] == "Porsche"
    finally:
        _run(_cleanup_user(a))
        _run(_cleanup_user(b))
