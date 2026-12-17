"""Phase 19 scalability round A (REQ-222..230): stored heart_count, route start points + $geoNear nearest,
make_lc filter, background-job leases (two processes), the shared Nominatim limiter (burst), Redis-down fail-safe."""
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

from conftest import MONGO_URL, DB_NAME, seed_car_record
from test_phase12 import API, _db, _users, _run, _cleanup_user

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _hc(coll, i):
    return _db(lambda db: db[coll].find_one({"id": i}, {"_id": 0, "heart_count": 1})).get("heart_count")


def test_heart_count_tracks_heart_unheart_and_account_deletion():
    emails, (owner, fan, fan2) = _users(3)
    try:
        oid = owner.get(f"{API}/auth/me").json()["user_id"]
        car = seed_car_record(oid, visibility="public", heart_count=0)
        heart = lambda s: s.post(f"{API}/community/react", json={"target_type": "vehicle", "target_id": car["id"], "reaction": "heart"})  # noqa: E731
        assert heart(fan).status_code == 200 and _hc("car_records", car["id"]) == 1
        assert heart(fan2).status_code == 200 and _hc("car_records", car["id"]) == 2
        assert heart(fan).status_code == 200 and _hc("car_records", car["id"]) == 1  # toggle off
        heart(fan)
        assert _hc("car_records", car["id"]) == 2
        assert fan.delete(f"{API}/account", json={"confirm": "DELETE"}).status_code in (200, 204)
        assert _hc("car_records", car["id"]) == 1  # the deleted member's heart is gone from the count
    finally:
        for e in emails:
            _run(_cleanup_user(e))


def test_most_loved_uses_stored_count_and_newest_on_ties():
    emails, (s,) = _users(1)
    try:
        uid = s.get(f"{API}/auth/me").json()["user_id"]
        now = datetime.now(timezone.utc)
        cars = [seed_car_record(uid, visibility="public", collected=True, heart_count=hc,
                                created_at=(now - timedelta(minutes=m)).isoformat()) for hc, m in ((1, 3), (5, 2), (1, 1), (0, 0))]
        got = [r["id"] for r in s.get(f"{API}/garage", params={"sort": "hearted"}).json() if r["id"] in {c["id"] for c in cars}]
        assert got == [cars[1]["id"], cars[2]["id"], cars[0]["id"], cars[3]["id"]]
    finally:
        for e in emails:
            _run(_cleanup_user(e))


def test_routes_nearest_uses_start_point():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    try:
        ids = []
        for name, lat in ((f"far {tag}", 40.0), (f"near {tag}", 37.78), (f"mid {tag}", 38.5)):
            r = s.post(f"{API}/routes", json={"name": name, "source": "manual", "visibility": "public",
                                             "points": [{"lat": lat, "lng": -122.4}, {"lat": lat + 0.01, "lng": -122.39}]})
            assert r.status_code == 200, r.text
            ids.append(r.json()["id"])
        doc = _db(lambda db: db.routes.find_one({"id": ids[1]}, {"_id": 0, "start": 1}))
        assert doc["start"] == {"type": "Point", "coordinates": [-122.4, 37.78]}
        rows = s.get(f"{API}/routes/feed", params={"sort": "nearest", "lat": 37.77, "lng": -122.42, "q": tag, "limit": 10}).json()
        assert [r["id"] for r in rows if r["id"] in ids] == [ids[1], ids[2], ids[0]]
        assert all("start" not in r for r in rows)
    finally:
        for e in emails:
            _run(_cleanup_user(e))


def test_make_filter_is_case_insensitive_via_make_lc():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    try:
        uid = s.get(f"{API}/auth/me").json()["user_id"]
        car = seed_car_record(uid, visibility="public", collected=True, make=f"McLaren{tag}", make_lc=f"mclaren{tag}")
        legacy = seed_car_record(uid, visibility="public", collected=True, make=f"McLaren{tag}")  # not backfilled yet
        for q in (f"mclaren{tag}", f"MCLAREN{tag}", f"McLaren{tag}"):
            got = s.get(f"{API}/feed", params={"make": q, "limit": 50}).json()
            got = got.get("items", got) if isinstance(got, dict) else got
            assert {r["id"] for r in got} == {car["id"], legacy["id"]}, q
    finally:
        for e in emails:
            _run(_cleanup_user(e))


_CHILD = """
import asyncio, json, os, sys, time
sys.path.insert(0, {backend!r})
os.environ.update(MONGO_URL={mongo!r}, DB_NAME={db!r}, REDIS_URL={redis!r})
from core import leases
from routes import geo
async def main():
    won = await leases.acquire({name!r}, 30)
    stamps = []
    for _ in range(3):
        assert await geo._slot(20)
        stamps.append(time.time())
    print(json.dumps({{"won": won, "stamps": stamps}}))
asyncio.run(main())
"""


def _two_processes(redis_url):
    name = f"p19-lease-{uuid.uuid4().hex[:6]}"
    code = _CHILD.format(backend=BACKEND, mongo=MONGO_URL, db=DB_NAME, redis=redis_url, name=name)
    procs = [subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
    outs = []
    for p in procs:
        out, err = p.communicate(timeout=90)
        assert p.returncode == 0, err[-800:]
        outs.append(json.loads(out.strip().splitlines()[-1]))
    return outs


def test_two_process_lease_and_geo_burst_share_one_slot_per_second():
    outs = _two_processes(os.environ.get("REDIS_URL", ""))
    assert sorted(o["won"] for o in outs) == [False, True]  # exactly one process runs the job
    stamps = sorted(t for o in outs for t in o["stamps"])
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    assert len(stamps) == 6 and min(gaps) >= 0.9, gaps  # 6 Nominatim slots across 2 processes: >= 1s apart


def test_redis_down_fails_safe_to_mongo():
    outs = _two_processes("redis://127.0.0.1:1/0")  # nothing listens there
    assert sorted(o["won"] for o in outs) == [False, True]
    stamps = sorted(t for o in outs for t in o["stamps"])
    assert min(b - a for a, b in zip(stamps, stamps[1:])) >= 0.9


def test_outbox_claim_is_atomic():
    jid = f"p19-mail-{uuid.uuid4().hex[:6]}"
    now = datetime.now(timezone.utc)
    _db(lambda db: db.email_outbox.insert_one({"id": jid, "status": "queued", "next_attempt_ts": now - timedelta(seconds=1), "to": "x@example.com"}))
    try:
        async def claim(db):
            from pymongo import ReturnDocument
            import asyncio
            q = {"id": jid, "status": "queued", "next_attempt_ts": {"$lte": datetime.now(timezone.utc)}}
            res = await asyncio.gather(*[db.email_outbox.find_one_and_update(q, {"$set": {"status": "sending"}}, return_document=ReturnDocument.AFTER) for _ in range(8)])
            return sum(1 for r in res if r)
        assert _db(claim) == 1
    finally:
        _db(lambda db: db.email_outbox.delete_many({"id": jid}))
    time.sleep(0)
