"""Phase 25 core landmarks (REQ-292–314): idempotent import, server-side range checks (spoofed coordinates,
accuracy cap, waypoints), once-only check-in, privacy, sorts, counts, credit line / placeholder, map layer, erasure.
Isolated DB (scripts/run_backend_tests.sh); test landmarks use `lm_QTEST*` ids; Commons is mocked."""
import json
import os
import sys
import uuid

import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "landmarks"))
from conftest import BASE_URL, login_session, register_and_verify, run_app_coro, upload_photo  # noqa: E402

from services.landmarks import doc_from_row, import_landmarks, range_check  # noqa: E402

API = f"{BASE_URL}/api"
MONGO_URL, DB_NAME = os.environ["MONGO_URL"], os.environ["DB_NAME"]
_http = requests.Session()  # keep-alive: the test box has a small ephemeral port range


def _row(qid, lat, lng, category="space", radius=300, waypoints=None, **extra):
    return {"qid": qid, "label": f"Test {qid}", "category": category, "class": "spaceport", "lat": lat, "lng": lng,
            "country": "Testland", "continent": "Europe", "city": "Testville", "image": None, "photo": None,
            "checkin": {"mode": "waypoints" if waypoints else "point", "radius_m": radius, "accuracy_cap_m": 100},
            "waypoints": waypoints or [], **extra}


ROWS = [
    _row("QTEST1", 10.0, 10.0),
    _row("QTEST2", 10.01, 10.0),
    _row("QTEST3", 10.02, 10.0),
    _row("QTESTL", 20.0, 20.0, category="heritage_rail",
         waypoints=[{"lat": 20.0, "lng": 20.0, "role": "point"}, {"lat": 20.5, "lng": 20.5, "role": "terminus"}]),
    _row("QTESTP", 30.0, 30.0, category="race_tracks",
         photo={"file": "X.jpg", "thumb": "https://upload.wikimedia.org/x/500px-X.jpg",
                "page": "https://commons.wikimedia.org/wiki/File:X.jpg", "artist": "Jane Doe", "licence": "CC BY-SA 4.0"}),
]


def _db_call(fn):
    async def run():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            return await fn(c[DB_NAME])
        finally:
            c.close()
    return run_app_coro(run)


@pytest.fixture(scope="module", autouse=True)
def seeded(tmp_path_factory):
    path = tmp_path_factory.mktemp("lm") / "set.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in ROWS) + "\n")

    async def go(db):
        await db.landmarks.delete_many({"id": {"$regex": "^lm_QTEST"}})
        await db.landmark_checkins.delete_many({"landmark_id": {"$regex": "^lm_QTEST"}})
    _db_call(go)
    run_app_coro(lambda: import_landmarks(path))
    yield path
    _db_call(go)


def _member(private=False):
    email = f"lm-{uuid.uuid4().hex[:8]}@example.com"
    register_and_verify(email)
    s = login_session(email)
    if private:
        assert s.put(f"{API}/settings", json={"profileVisibility": "private"}).status_code == 200
    return s


# ---------- import ----------

def test_import_is_idempotent_and_keeps_counters(seeded):
    async def bump(db):
        await db.landmarks.update_one({"id": "lm_QTEST3"}, {"$set": {"checkin_count": 7, "heart_count": 4}})
    _db_call(bump)
    run_app_coro(lambda: import_landmarks(seeded))
    run_app_coro(lambda: import_landmarks(seeded))

    async def check(db):
        return (await db.landmarks.count_documents({"id": {"$regex": "^lm_QTEST"}}),
                await db.landmarks.find_one({"id": "lm_QTEST3"}, {"_id": 0}),
                await db.landmarks.count_documents({}))
    n, doc, total = _db_call(check)
    assert n == len(ROWS), "running the import again adds nothing"
    assert doc["checkin_count"] == 7 and doc["heart_count"] == 4, "counters only set on first insert"
    assert doc["geo"] == {"type": "Point", "coordinates": [10.0, 10.02]}
    assert total >= len(ROWS)


def test_real_set_rows_parse():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "landmarks", "final_set.jsonl")
    rows = [json.loads(line) for line in open(path)]
    docs = [doc_from_row(r) for r in rows]
    assert len({d["id"] for d in docs}) == len(rows) == 6483
    assert any(len(d["checkin"]["waypoints"]) >= 2 for d in docs)
    sample = [d for d in docs if d["photo"]][:50]
    assert len(sample) == 50 and all(d["photo"]["artist"] and d["photo"]["licence"] and d["photo"]["page"] for d in sample), \
        "Q-260: no Commons photo without its credit"


# ---------- range rule ----------

def test_range_check_radius_accuracy_cap_and_waypoints():
    lm = doc_from_row(ROWS[0])
    assert range_check(lm, 10.0, 10.0, 5)[0]
    assert not range_check(lm, 10.0035, 10.0, 0)[0], "about 390 m is outside a 300 m radius"
    assert range_check(lm, 10.0035, 10.0, 100)[0], "radius + accuracy"
    assert not range_check(lm, 10.0045, 10.0, 5000)[0], "accuracy is capped at 100 m"
    line = doc_from_row(ROWS[3])
    assert range_check(line, 20.5005, 20.5, 0)[0], "any waypoint counts"
    assert not range_check(line, 20.25, 20.25, 100)[0]


# ---------- check-in API ----------

def test_checkin_out_of_range_spoofed_then_once_only():
    s = _member()
    far = s.post(f"{API}/landmarks/lm_QTEST1/checkin", json={"lat": 10.045, "lng": 10.0, "accuracy": 10, "in_range": True})
    assert far.status_code == 403 and far.json()["detail"] == "You need to be at Test QTEST1 to check in"
    spoof = s.post(f"{API}/landmarks/lm_QTEST1/checkin", json={"lat": 40.0, "lng": -3.0, "accuracy": 0, "verified": True, "distance": 0})
    assert spoof.status_code == 403, "Q-259: the client's claim is ignored"
    ok = s.post(f"{API}/landmarks/lm_QTEST1/checkin", json={"lat": 10.0005, "lng": 10.0, "accuracy": 8})
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["is_checked_in"] and body["checkin_count"] == 1 and body["stamp"]["name"] == "Test QTEST1"
    again = s.post(f"{API}/landmarks/lm_QTEST1/checkin", json={"lat": 10.0, "lng": 10.0, "accuracy": 8})
    assert again.status_code == 409 and again.json()["detail"] == "Already in your passport"
    d = s.get(f"{API}/landmarks/lm_QTEST1").json()
    assert d["checkin_count"] == 1 and d["is_checked_in"] and d["my_checkin_at"]
    assert s.delete(f"{API}/landmarks/lm_QTEST1/checkin").status_code in (404, 405), "no undo"
    passport = s.get(f"{API}/landmarks/passport").json()
    assert passport["totals"] == {"stamps": 1, "countries": 1, "continents": 1}
    assert passport["stamps"][0]["landmark_id"] == "lm_QTEST1"


def test_checkin_at_a_line_waypoint():
    s = _member()
    r = s.post(f"{API}/landmarks/lm_QTESTL/checkin", json={"lat": 20.5004, "lng": 20.5, "accuracy": 10})
    assert r.status_code == 200, r.text


def test_guest_reads_but_cannot_check_in():
    anon = requests.Session()
    d = anon.get(f"{API}/landmarks/lm_QTESTP")
    assert d.status_code == 200 and d.json()["is_checked_in"] is False
    r = anon.post(f"{API}/landmarks/lm_QTESTP/checkin", json={"lat": 30.0, "lng": 30.0})
    assert r.status_code in (401, 403)


def test_private_member_counted_not_named():
    priv, pub, viewer = _member(private=True), _member(), _member()
    for s in (priv, pub):
        assert s.post(f"{API}/landmarks/lm_QTEST2/checkin", json={"lat": 10.01, "lng": 10.0}).status_code == 200
    d = viewer.get(f"{API}/landmarks/lm_QTEST2").json()
    named = {c["user_id"] for c in d["checkins"]}
    assert d["checkin_count"] == 2 and pub.user_id in named and priv.user_id not in named


def test_credit_and_placeholder_fields():
    d = _http.get(f"{API}/landmarks/lm_QTESTP").json()
    assert d["photo"]["artist"] == "Jane Doe" and d["photo"]["licence"] == "CC BY-SA 4.0"
    assert d["photo"]["page"].startswith("https://commons.wikimedia.org/wiki/File:")
    assert _http.get(f"{API}/landmarks/lm_QTEST1").json()["photo"] is None, "no photo: the UI shows the placeholder"


def test_commons_credit_parsing_is_mocked():
    import enrich

    class Fake:
        def get_json(self, url, params):
            assert "commons.wikimedia.org" in url and len(params["titles"].split("|")) <= 50
            return {"query": {"pages": {
                "1": {"title": "File:Good.jpg", "imageinfo": [{"thumburl": "https://upload.wikimedia.org/t/500px-Good.jpg?utm=1",
                      "descriptionurl": "https://commons.wikimedia.org/wiki/File:Good.jpg",
                      "extmetadata": {"Artist": {"value": "<a href='x'>Ann</a>"}, "LicenseShortName": {"value": "CC BY 4.0"}}}]},
                "2": {"title": "File:Bad.jpg", "imageinfo": [{"thumburl": "https://upload.wikimedia.org/t/500px-Bad.jpg",
                      "extmetadata": {"LicenseShortName": {"value": "All rights reserved"}}}]}}}}
    out = enrich.fetch_photos(Fake(), ["Good.jpg", "Bad.jpg"])
    assert out["Good.jpg"] == {"file": "Good.jpg", "thumb": "https://upload.wikimedia.org/t/500px-Good.jpg",
                               "page": "https://commons.wikimedia.org/wiki/File:Good.jpg", "artist": "Ann", "licence": "CC BY 4.0"}
    assert "Bad.jpg" not in out, "no usable credit: the category placeholder is shown"


# ---------- feed sorts, map, photos, hearts, erasure ----------

def test_sorts_and_category_filter():
    async def seed(db):
        await db.landmarks.update_one({"id": "lm_QTEST1"}, {"$set": {"heart_count": 900, "checkin_count": 1, "last_checkin_at": "2099-01-01"}})
        await db.landmarks.update_one({"id": "lm_QTEST2"}, {"$set": {"heart_count": 800, "checkin_count": 950}})
    _db_call(seed)
    ids = lambda sort, **kw: [i["id"] for i in _http.get(f"{API}/landmarks", params={"category": "space", "sort": sort, **kw}).json()["items"]]  # noqa: E731
    assert ids("loved")[:2] == ["lm_QTEST1", "lm_QTEST2"]
    assert ids("visited")[:2] == ["lm_QTEST2", "lm_QTEST3"]
    assert ids("recent")[0] == "lm_QTEST1"
    near = _http.get(f"{API}/landmarks", params={"category": "space", "sort": "nearest", "lat": 10.019, "lng": 10.0}).json()["items"]
    assert near[0]["id"] == "lm_QTEST3" and near[0]["distance_km"] < 1
    cats = {i["category"] for i in _http.get(f"{API}/landmarks", params={"category": "space", "limit": 48}).json()["items"]}
    assert cats == {"space"}


def test_map_layer_pins_and_toggle():
    box = {"w": 9.9, "e": 10.1, "s": 9.9, "n": 10.1, "zoom": 18}
    on = _http.get(f"{API}/map/view", params={**box, "layers": "scans,landmarks"}).json()
    assert {p["id"] for p in on["pins"]["landmarks"]} >= {"lm_QTEST1", "lm_QTEST2", "lm_QTEST3"}
    off = _http.get(f"{API}/map/view", params={**box, "layers": "scans"}).json()
    assert "landmarks" not in off["pins"]
    low = _http.get(f"{API}/map/view", params={"w": 0, "e": 40, "s": 0, "n": 40, "zoom": 3, "layers": "landmarks"}).json()
    assert any(c["kinds"].get("landmarks") for c in low["clusters"]) or low["pins"]["landmarks"]


def test_heart_comment_and_photo(car_image_b64):
    s, other = _member(), _member()
    h = s.post(f"{API}/community/react", json={"target_type": "landmark", "target_id": "lm_QTESTP", "reaction": "heart"})
    assert h.status_code == 200 and h.json()["counts"]["heart"] >= 1
    c = s.post(f"{API}/comments", json={"target_type": "landmark", "target_id": "lm_QTESTP", "text": "Great track"})
    assert c.status_code == 200, c.text
    blocked = upload_photo(other, "/landmarks/lm_QTESTP/photos", car_image_b64)
    assert blocked.status_code == 403, "only members who checked in add photos"
    assert s.post(f"{API}/landmarks/lm_QTESTP/checkin", json={"lat": 30.0, "lng": 30.0}).status_code == 200
    up = upload_photo(s, "/landmarks/lm_QTESTP/photos", car_image_b64)
    assert up.status_code == 200, up.text
    assert not up.json()["image"].startswith("data:"), "stored in object storage, not base64 in Mongo"
    listed = _http.get(f"{API}/landmarks/lm_QTESTP/photos").json()["photos"]
    assert any(p["id"] == up.json()["id"] for p in listed)


def test_account_deletion_removes_checkins_and_fixes_counts():
    s = _member()
    before = _http.get(f"{API}/landmarks/lm_QTEST3").json()["checkin_count"]
    assert s.post(f"{API}/landmarks/lm_QTEST3/checkin", json={"lat": 10.02, "lng": 10.0}).status_code == 200
    assert _http.get(f"{API}/landmarks/lm_QTEST3").json()["checkin_count"] == before + 1
    assert s.delete(f"{API}/account").status_code in (200, 204)

    async def left(db):
        return await db.landmark_checkins.count_documents({"user_id": s.user_id})
    assert _db_call(left) == 0
    assert _http.get(f"{API}/landmarks/lm_QTEST3").json()["checkin_count"] == 0, "re-synced to the real count"
