"""Small batch 2: "Most loved" sort (sort=hearted) for vehicles (Garage + Community feed) and routes (mine + feed)."""
import uuid
from datetime import datetime, timedelta, timezone

from conftest import recount_hearts
from test_phase12 import API, _db, _users, _run, _cleanup_user


def _hearts(target_type, ids_counts, tag):
    now = datetime.now(timezone.utc).isoformat()
    docs = [{"target_type": target_type, "target_id": tid, "user_id": f"ml-fan-{tag}-{tid}-{k}", "reaction": "heart",
             "created_at": now, "updated_at": now} for tid, n in ids_counts for k in range(n)]
    if docs:
        _db(lambda db: db.reactions.insert_many(docs))
        _db(lambda db: recount_hearts(db, [(target_type, tid) for tid, _ in ids_counts]))


def _cleanup(tag, ids):
    _db(lambda db: db.reactions.delete_many({"user_id": {"$regex": f"^ml-fan-{tag}"}}))
    _db(lambda db: db.routes.delete_many({"id": {"$in": ids}}))
    _db(lambda db: db.car_records.delete_many({"id": {"$in": ids}}))


def test_vehicles_most_loved_sort_garage_and_feed():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    base = datetime.now(timezone.utc)
    ids = [f"ml-v-{tag}-{i}" for i in range(4)]
    recs = [{"id": rid, "user_id": s.user_id, "user_name": "ML", "make": "Mlmake", "model": f"M{tag}{i}", "vehicle_type": "Car",
             "collected": True, "visibility": "public", "original_image": "x.jpg",
             "created_at": (base - timedelta(minutes=i)).isoformat(), "spotted_at": (base - timedelta(minutes=i)).isoformat()}
            for i, rid in enumerate(ids)]
    _db(lambda db: db.car_records.insert_many([dict(r) for r in recs]))
    _hearts("vehicle", [(ids[2], 5), (ids[3], 2), (ids[1], 2)], tag)  # ids[0] has none
    try:
        g = [r["id"] for r in s.get(f"{API}/garage", params={"sort": "hearted", "limit": 50}).json() if r["id"] in ids]
        # Most hearts first; ties (ids[1], ids[3] with 2) newest first; no hearts last.
        assert g == [ids[2], ids[1], ids[3], ids[0]], g
        p2 = s.get(f"{API}/garage", params={"sort": "hearted", "limit": 2, "skip": 2}).json()
        assert [r["id"] for r in p2] == [ids[3], ids[0]]
        assert p2[0]["reactions"]["heart"] == 2  # heart totals still attached
        f = [r["id"] for r in s.get(f"{API}/feed", params={"sort": "hearted", "limit": 50, "q": "Mlmake"}).json() if r["id"] in ids]
        assert f[:1] == [ids[2]] and f.index(ids[1]) < f.index(ids[3]), f
    finally:
        _cleanup(tag, ids)
        for e in emails:
            _run(_cleanup_user(e))


def test_routes_most_loved_sort_mine_and_feed():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    base = datetime.now(timezone.utc)
    pts = [{"lat": 37.77, "lng": -122.45}, {"lat": 37.771, "lng": -122.46}]
    ids = [f"ml-r-{tag}-{i}" for i in range(3)]
    routes = [{"id": rid, "user_id": s.user_id, "user_name": "ML", "name": f"ML {tag} {i}", "points": pts, "distance_km": 2.0,
               "duration_sec": 600, "source": "manual", "visibility": "public", "created_at": (base - timedelta(minutes=i)).isoformat()}
              for i, rid in enumerate(ids)]
    _db(lambda db: db.routes.insert_many([dict(r) for r in routes]))
    _hearts("route", [(ids[2], 4), (ids[1], 1)], tag)
    try:
        mine = [r["id"] for r in s.get(f"{API}/routes", params={"sort": "hearted", "q": f"ML {tag}"}).json()]
        assert mine == [ids[2], ids[1], ids[0]], mine
        feed = s.get(f"{API}/routes/feed", params={"sort": "hearted", "q": f"ML {tag}"}).json()
        assert [r["id"] for r in feed] == [ids[2], ids[1], ids[0]]
        assert feed[0]["reactions"]["heart"] == 4 and feed[0]["path"]
        # Other sorts unchanged.
        assert [r["id"] for r in s.get(f"{API}/routes/feed", params={"sort": "newest", "q": f"ML {tag}"}).json()] == ids
    finally:
        _cleanup(tag, ids)
        for e in emails:
            _run(_cleanup_user(e))
