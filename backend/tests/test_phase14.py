"""Phase 14: place name stored once at save (REQ-169..172) and "#N trending" in the route list (REQ-173).
The isolated test server stubs the reverse lookup (scripts/backend_test_server.py): lat/lng 0,0 = failed lookup."""
import base64
import io
import uuid
from datetime import datetime, timezone

from PIL import Image

from test_phase12 import API, _db, _users, _run, _cleanup_user


def _img():
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), (180, 30, 30)).save(buf, "JPEG")
    return base64.b64encode(buf.getvalue()).decode()


def test_place_name_stored_once_at_save():
    emails, (s,) = _users(1)
    try:
        base = {"image_base64": _img(), "vehicle_type": "Car", "make": "Volvo", "model": "240"}

        def save(**extra):  # capture + keep (each capture replaces the previous uncollected draft)
            r = s.post(f"{API}/capture/manual", json={**base, **extra})
            assert r.status_code == 200, r.text
            assert s.post(f"{API}/garage/{r.json()['record']['id']}/collect", json={}).status_code == 200
            return r.json()["record"]

        exact = save(lat=37.7793, lng=-122.4192)
        assert exact["place_name"] == "Testville 37.78, TS" and exact["location_precision"] == "exact"
        obsc = save(lat=37.7793, lng=-122.4192, location_precision="obscured")
        # Looked up from the fuzzed coordinates (what the info page reverse-geocodes), never the exact spot.
        assert obsc["location_precision"] == "obscured" and obsc["place_name"] == f"Testville {obsc['lat']:.2f}, TS"
        assert save(lat=0.0, lng=0.0)["place_name"] is None  # lookup failed: saved normally, no place
        assert save()["place_name"] is None
        garage = {r["id"]: r for r in s.get(f"{API}/garage").json()}  # stored on the vehicle; cards need no lookup
        assert garage[exact["id"]]["place_name"] == "Testville 37.78, TS" and garage[obsc["id"]]["place_name"] == obsc["place_name"]
    finally:
        for e in emails:
            _run(_cleanup_user(e))


def test_route_feed_trending_rank_matches_info_page():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    now = datetime.now(timezone.utc).isoformat()
    pts = [{"lat": 37.77, "lng": -122.45}, {"lat": 37.771, "lng": -122.46}]
    ids = [f"p14-{tag}-{i}" for i in range(3)]
    routes = [{"id": rid, "user_id": f"p14-owner-{tag}", "user_name": "P14", "name": f"P14 {tag} {i}", "points": pts,
               "distance_km": 2.0, "duration_sec": 600, "source": "manual", "visibility": "public", "created_at": now}
              for i, rid in enumerate(ids)]
    hearts = [{"target_type": "route", "target_id": ids[i], "user_id": f"p14-fan-{tag}-{i}-{k}", "reaction": "heart",
               "created_at": now, "updated_at": now} for i, n in ((0, 90), (1, 80)) for k in range(n)]
    _db(lambda db: db.routes.insert_many([dict(r) for r in routes]))
    _db(lambda db: db.reactions.insert_many(hearts))
    try:
        feed = {r["id"]: r for r in s.get(f"{API}/routes/feed", params={"q": f"P14 {tag}", "limit": 10}).json()}
        assert set(feed) == set(ids)
        for rid in ids:
            info = s.get(f"{API}/routes/{rid}").json()
            assert feed[rid]["trending_rank"] == info["trending_rank"]
        assert feed[ids[0]]["trending_rank"] == 1 and feed[ids[1]]["trending_rank"] == 2 and feed[ids[2]]["trending_rank"] is None
    finally:
        _db(lambda db: db.routes.delete_many({"id": {"$in": ids}}))
        _db(lambda db: db.reactions.delete_many({"target_id": {"$in": ids}}))
        for e in emails:
            _run(_cleanup_user(e))
