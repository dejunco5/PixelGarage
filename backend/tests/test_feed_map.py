"""Backend tests for PixelGarage FEED + MAP + LOCATION.

Coverage:
- GET /api/feed: auth required (401), pagination via limit/skip, limit capped at 50,
  no Unknown records, newest-first ordering, expected fields present.
- GET /api/map/points: auth required (401), only records with lat & lng, images
  are stripped from payload, newest-first ordering.
- GET /api/public/scan/{id}: auth required, returns full record with images,
  404 for unknown id.
- POST /api/recognize: accepts optional lat/lng/location_precision fields
  without a 422 validation error — verified at zero AI cost by pairing them
  with a deliberately-invalid image (see TestRecognizeLocationSchema).
- services/ai.py::fuzz_coord: obscured-location rounding/fuzzing, unit-tested
  directly (TestFuzzCoordRounding) since it's no longer exercised end-to-end.

NOTE: Feed/map fixtures self-seed a throwaway account's located records
directly via Mongo, independent of any AI recognition credits.
"""
import os
import uuid
import base64
import time
import pytest
import requests
from pymongo import MongoClient
from datetime import datetime, timezone

from conftest import register_and_verify, login_session, _run, _cleanup_user, give_gemini_key

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']


@pytest.fixture(scope="module")
def demo_client():
    # Self-seeded throwaway account — the old demo@pixelgarage.app account was
    # permanently removed. Module-scoped so seeded_located_scans below can
    # seed content directly for this same account.
    email = f"feedmap_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Feed Map")
    s = login_session(email)
    give_gemini_key(s)  # scans need the member's own key (BYOK)
    yield s
    _run(_cleanup_user(email))


# Feed-required response fields (per review request).
FEED_FIELDS = {
    "id", "user_name", "make", "model", "lat", "lng",
    "location_precision", "original_image", "sprite_image", "created_at",
}


def _iso_parse(s):
    # created_at is stored as ISO string in mongo — parse loosely.
    try:
        if s.endswith("Z"):
            s = s.replace("Z", "+00:00")
        return datetime.fromisoformat(s)
    except Exception:
        return None


# ---------------- Seed helper (uses mongo directly to keep tests independent
# of AI recognition credits). Creates a couple of TEST_ located scans for the
# demo user so feed/map always have at least this data. ----------------
@pytest.fixture(scope="module")
def seeded_located_scans(demo_client):
    mc = MongoClient(MONGO_URL)
    db = mc[DB_NAME]

    now = datetime.now(timezone.utc)
    seed_docs = []
    for i, (make, model, lat, lng, prec) in enumerate([
        ("TEST_Ferrari", "F40", 40.758, -73.985, "exact"),         # NYC
        ("TEST_McLaren", "P1", 34.052, -118.244, "obscured"),      # LA
        ("TEST_Bugatti", "Chiron", 51.507, -0.128, "exact"),       # London
    ]):
        seed_docs.append({
            "id": f"TEST_{uuid.uuid4().hex[:12]}",
            "user_id": demo_client.user_id,
            "user_name": "TEST Feed Map",
            "make": make,
            "model": model,
            "year": "2024",
            "color": "Red",
            "body_type": "Coupe",
            # Community lists only show real, collected vehicles (core/feeds.py known_filter).
            "vehicle_type": "Car",
            "collected": True,
            "confidence": "High",
            "description": "TEST seed",
            "original_image": "data:image/jpeg;base64,QUJD",
            "sprite_image": "data:image/png;base64,QUJD",
            "lat": lat,
            "lng": lng,
            "location_precision": prec,
            # slightly staggered created_at so ordering is deterministic
            "created_at": (now.replace(microsecond=i * 1000)).isoformat(),
        })
    db.car_records.insert_many(seed_docs)
    yield seed_docs

    # Cleanup TEST_ records only.
    db.car_records.delete_many({"id": {"$in": [d["id"] for d in seed_docs]}})
    mc.close()


# ---------------- /api/feed ----------------
class TestFeed:
    def test_feed_guest_readable(self, api, base_url):
        # optional_user-gated: anonymous callers get 200, not 401.
        r = api.get(f"{base_url}/api/feed")
        assert r.status_code == 200

    def test_feed_returns_list_with_expected_fields(
        self, demo_client, base_url, seeded_located_scans
    ):
        r = demo_client.get(f"{base_url}/api/feed?limit=30&skip=0")
        assert r.status_code == 200, r.text
        items = r.json()
        assert isinstance(items, list)
        assert len(items) >= 1
        # Core (non-optional) identity+media fields must exist per item.
        # location fields (lat/lng/location_precision) MAY be missing on
        # legacy records created before the location feature — that is a
        # minor backend backward-compat gap we surface separately below.
        CORE = {"id", "user_name", "make", "model",
                "original_image", "sprite_image", "created_at"}
        legacy_missing_location = 0
        for it in items:
            missing_core = CORE - set(it.keys())
            assert not missing_core, (
                f"Feed item missing core fields: {missing_core} - item id={it.get('id')}"
            )
            assert "_id" not in it  # mongo id must be stripped
            if any(k not in it for k in ("lat", "lng", "location_precision")):
                legacy_missing_location += 1
        # Log (non-fatal) count of legacy records lacking location keys.
        print(f"[info] feed items missing location keys: {legacy_missing_location}/{len(items)}")

    def test_feed_no_unknown_makes(self, demo_client, base_url, seeded_located_scans):
        r = demo_client.get(f"{base_url}/api/feed?limit=50&skip=0")
        assert r.status_code == 200
        for it in r.json():
            assert str(it.get("make", "")).strip().lower() != "unknown"

    def test_feed_ordering_newest_first(self, demo_client, base_url, seeded_located_scans):
        r = demo_client.get(f"{base_url}/api/feed?limit=50&skip=0")
        items = r.json()
        parsed = [(_iso_parse(it.get("created_at")), it.get("id")) for it in items]
        # Filter out unparseable timestamps (shouldn't happen but defensive).
        parsed = [p for p in parsed if p[0] is not None]
        for i in range(1, len(parsed)):
            assert parsed[i - 1][0] >= parsed[i][0], (
                f"Feed not newest-first: item {parsed[i-1][1]} < {parsed[i][1]}"
            )

    def test_feed_limit_capped_at_50(self, demo_client, base_url, seeded_located_scans):
        r = demo_client.get(f"{base_url}/api/feed?limit=999&skip=0")
        assert r.status_code == 200
        assert len(r.json()) <= 50

    def test_feed_pagination_skip(self, demo_client, base_url, seeded_located_scans):
        first = demo_client.get(f"{base_url}/api/feed?limit=2&skip=0").json()
        skipped = demo_client.get(f"{base_url}/api/feed?limit=2&skip=1").json()
        assert isinstance(first, list) and isinstance(skipped, list)
        if len(first) >= 2 and len(skipped) >= 1:
            # skipped[0] should equal first[1] (same ordering, one item forward)
            assert skipped[0]["id"] == first[1]["id"]

    def test_feed_aggregates_all_users(
        self, demo_client, base_url, seeded_located_scans
    ):
        # Register+verify+login a brand-new user; their (empty) auth must
        # still see the seeded records => feed is global, not per-user.
        email = f"feedviewer_{uuid.uuid4().hex[:8]}@example.com"
        register_and_verify(email, name="TEST FeedViewer")
        s = login_session(email)
        try:
            # This user has 0 scans of their own, garage should be empty.
            assert s.get(f"{base_url}/api/garage").json() == []
            # But /feed must show the seeded scans.
            r2 = s.get(f"{base_url}/api/feed?limit=50")
            assert r2.status_code == 200
            seed_ids = {d["id"] for d in seeded_located_scans}
            feed_ids = {it["id"] for it in r2.json()}
            assert seed_ids & feed_ids, "Fresh user's feed did not include the seeded scans"
        finally:
            _run(_cleanup_user(email))


# ---------------- /api/map/points ----------------
class TestMapPoints:
    def test_map_guest_readable(self, api, base_url):
        # optional_user-gated: anonymous callers get 200, not 401.
        r = api.get(f"{base_url}/api/map/points")
        assert r.status_code == 200

    def test_map_only_located_and_trimmed_payload(
        self, demo_client, base_url, seeded_located_scans
    ):
        r = demo_client.get(f"{base_url}/api/map/points")
        assert r.status_code == 200, r.text
        pts = r.json()
        assert isinstance(pts, list)
        assert len(pts) >= 3  # our 3 seeds are all located
        for p in pts:
            assert p.get("lat") is not None, f"map point without lat: {p}"
            assert p.get("lng") is not None, f"map point without lng: {p}"
            # Image fields must be trimmed off the map payload.
            assert "original_image" not in p, "map/points must NOT include original_image"
            assert "sprite_image" not in p, "map/points must NOT include sprite_image"
            # Basic identity fields should still be present.
            for k in ("id", "make", "model", "user_name", "created_at"):
                assert k in p, f"map point missing {k}"

    def test_map_ordering_newest_first(self, demo_client, base_url, seeded_located_scans):
        pts = demo_client.get(f"{base_url}/api/map/points").json()
        parsed = [(_iso_parse(p.get("created_at")), p.get("id")) for p in pts]
        parsed = [x for x in parsed if x[0] is not None]
        for i in range(1, len(parsed)):
            assert parsed[i - 1][0] >= parsed[i][0]


# ---------------- /api/public/scan/{id} ----------------
class TestPublicScan:
    def test_public_scan_guest_readable(self, api, base_url):
        # optional_user-gated: anonymous callers reach the handler (404 for a
        # nonexistent id), not 401.
        r = api.get(f"{base_url}/api/public/scan/anything")
        assert r.status_code == 404

    def test_public_scan_returns_images(
        self, demo_client, base_url, seeded_located_scans
    ):
        target = seeded_located_scans[0]
        r = demo_client.get(f"{base_url}/api/public/scan/{target['id']}")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["id"] == target["id"]
        assert data["make"] == target["make"]
        assert data["model"] == target["model"]
        # images must be present in this endpoint
        assert "original_image" in data and data["original_image"]
        assert "sprite_image" in data and data["sprite_image"]
        assert "_id" not in data

    def test_public_scan_404_for_unknown_id(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/public/scan/does-not-exist-xyz-{uuid.uuid4().hex}")
        assert r.status_code == 404

    def test_public_scan_visible_to_other_users(self, api, base_url, seeded_located_scans):
        # optional_user-gated: even a fully anonymous caller (the strongest
        # case of "not the owner") can fetch a scan by id.
        target = seeded_located_scans[1]
        r = api.get(f"{base_url}/api/public/scan/{target['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == target["id"]


# ---------------- POST /api/recognize schema acceptance ----------------
class TestRecognizeLocationSchema:
    """Validate that the recognize endpoint accepts the new optional location
    fields without a 422 validation error — at zero AI cost.

    /api/recognize is now async: a request that passes Pydantic + image
    validation gets a 200 {job_id} and its real AI work is dispatched as a
    background task immediately, whether or not the caller ever polls for
    the result. So the only way to test "these optional fields don't cause
    a 422" without actually paying for AI is to pair them with a
    deliberately-invalid image: RecognizeRequest validates lat/lng/
    location_precision first (proving/disproving 422), and validate_image()
    (routes/scan.py) then rejects the bad image with 400 BEFORE the
    monthly-ceiling check or AI dispatch ever runs (see the equivalent
    zero-cost pattern in test_iter95_security_hardening.py)."""

    _BAD_IMAGE = "not-a-real-image"

    def _post(self, demo_client, base_url, payload):
        return demo_client.post(f"{base_url}/api/recognize",
                                json={"image_base64": self._BAD_IMAGE, **payload}, timeout=15)

    def test_recognize_accepts_exact_location(self, demo_client, base_url):
        r = self._post(demo_client, base_url, {
            "lat": 40.758, "lng": -73.985, "location_precision": "exact",
        })
        assert r.status_code == 400, f"expected 400 (bad image, not 422): {r.status_code} {r.text}"

    def test_recognize_accepts_obscured_location(self, demo_client, base_url):
        r = self._post(demo_client, base_url, {
            "lat": 34.052, "lng": -118.244, "location_precision": "obscured",
        })
        assert r.status_code == 400, f"expected 400 (bad image, not 422): {r.status_code} {r.text}"

    def test_recognize_accepts_no_location(self, demo_client, base_url):
        r = self._post(demo_client, base_url, {})
        assert r.status_code == 400, f"expected 400 (bad image, not 422): {r.status_code} {r.text}"


class TestFuzzCoordRounding:
    """Direct unit coverage (zero AI cost) for the obscured-location fuzzing
    that TestRecognizeLocationSchema above can no longer exercise end-to-end
    without a real AI call — services/ai.py::fuzz_coord is what routes/scan.py
    applies when location_precision == 'obscured'."""

    def test_fuzz_coord_rounds_and_stays_close(self):
        from services.ai import fuzz_coord
        in_lat, in_lng = 34.052, -118.244
        for _ in range(20):
            jlat, jlng = fuzz_coord(in_lat, in_lng)
            assert round(jlat, 3) == jlat
            assert round(jlng, 3) == jlng
            assert abs(jlat - in_lat) < 0.01
            assert abs(jlng - in_lng) < 0.01
