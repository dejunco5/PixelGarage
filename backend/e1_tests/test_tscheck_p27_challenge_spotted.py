import datetime, uuid
from conftest import tsuser, mdb, _track, now
from p25_helpers import mk_landmark

def test_current_week_live_and_direct_and_rotation():
    import httpx; from conftest import API
    r = httpx.get(f"{API}/community/challenge"); assert r.status_code == 200
    print(r.text[:300])
    assert "Live & Direct" in r.text
    import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from services.challenge import CHALLENGES, active_challenge
    titles = {c["title"] for c in CHALLENGES}; assert {"Heritage Run", "Landmark Week"} <= titles
    d = datetime.datetime(2026, 1, 5, tzinfo=datetime.timezone.utc)
    hit = [d + datetime.timedelta(weeks=w) for w in range(200) if active_challenge(d + datetime.timedelta(weeks=w))["title"] in ("Landmark Week", "Heritage Run")]
    assert hit, "landmark goals never scheduled in rotation"

def _veh(owner, lat, lng, prec):
    vid = _track("car_records", "id", f"tscheck-p27v-{uuid.uuid4().hex[:8]}")
    mdb.car_records.insert_one({"id": vid, "user_id": owner, "make": "tscheck", "model": "p27", "collected": True,
        "visibility": "public", "lat": lat, "lng": lng, "location_precision": prec, "created_at": now()})
    return vid

def test_spotted_at_exact_vs_approx():
    c = tsuser(); lid = mk_landmark("p27spot", lat=10.5, lng=10.5, radius=1500)
    r = c.get(f"/spotted/vehicle/{_veh(c.user_id, 10.5005, 10.5005, 'exact')}"); assert r.status_code == 200
    assert [i["id"] for i in r.json()["items"]] == [lid]
    r = c.get(f"/spotted/vehicle/{_veh(c.user_id, 10.5005, 10.5005, 'approx')}"); assert r.json()["items"] == []

def test_route_max_three_in_order():
    c = tsuser(); lids = [mk_landmark(f"p27r{i}", lat=11.0, lng=11.0 + i * 0.05, radius=500) for i in range(5)]
    rid = _track("routes", "id", f"tscheck-p27route-{uuid.uuid4().hex[:8]}")
    path = [[11.0, 11.0 + k * 0.001] for k in range(0, 260)]
    mdb.routes.insert_one({"id": rid, "user_id": c.user_id, "name": "tscheck", "visibility": "public", "path": path, "created_at": now()})
    r = c.get(f"/spotted/route/{rid}"); assert r.status_code == 200, r.text
    assert [i["id"] for i in r.json()["items"]] == lids[:3]

def test_data_fixes():
    c = tsuser()
    d = c.get("/landmarks/lm_Q172851"); assert d.status_code == 200 and d.json()["name"] == "Circuit de Spa-Francorchamps", d.text[:200]
    assert mdb.landmarks.find_one({"name": {"$regex": "Blue Whale of Catoosa"}}), "Blue Whale missing"
