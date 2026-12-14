"""Iteration 96 — verify the sprite background system was successfully removed.

Covers:
- Guest demo /api/demo/recognize returns sprite_image and does NOT include
  sprite_bg or sprite_transparent (or those keys are null/absent).
- Removed endpoints (GET /api/demo/shuffle-bg, POST /api/garage/{id}/shuffle-bg)
  no longer routable (404/405).
- Real signed-in scan (ONE only) produces sprite_image with sprite_transparent
  and sprite_bg absent/null. Cleans up scan artifacts afterwards.
- Regenerate-sprite (against the real scan above) returns {sprite_image} only.
- Share flows: POST /api/garage/{id}/share works without needing a no_bg body,
  and POST /api/garage/share-collage works without a no_bg body.
- Regression smoke: /api/badges, garage, feed all 200.
"""
import os
import time
import uuid
import base64
import pytest
import requests
from pymongo import MongoClient

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user, give_gemini_key

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(MONGO_URL)
    yield c[DB_NAME]
    c.close()


@pytest.fixture()
def guest_client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/demo")
    assert r.status_code == 200, f"guest auth failed: {r.status_code} {r.text[:300]}"
    return s


@pytest.fixture(scope="module")
def demo_client():
    # Self-seeded throwaway account — the old demo@pixelgarage.app account was
    # permanently removed. Module-scoped (not per-test) to conserve the
    # REGISTER_MAX_PER_IP budget across this file's several classes.
    email = f"spritebg_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Sprite BG")
    s = login_session(email)
    give_gemini_key(s)  # scans need the member's own key (BYOK)
    s.email = email  # type: ignore[attr-defined]
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def collected_records(demo_client):
    """Two collected garage records for this account, seeded directly (no AI
    cost) so TestShareFlows gets real coverage instead of always skipping on
    an empty garage — this file's demo_client otherwise starts with none of
    the pre-existing content the old always-seeded demo account had."""
    return [
        seed_car_record(demo_client.user_id, make="Porsche", model="911"),
        seed_car_record(demo_client.user_id, make="Ferrari", model="488"),
    ]


# ---------------------------------------------------------------------------
# 1. Guest demo scan flow
# ---------------------------------------------------------------------------
class TestGuestDemoScan:
    def test_demo_recognize_returns_sprite_only(self, guest_client):
        r = guest_client.get(f"{BASE_URL}/api/demo/recognize")
        assert r.status_code == 200, r.text[:300]
        car = r.json()
        # Must have sprite_image, and NOT expose sprite_bg / sprite_transparent
        # populated. Absence (or explicit null) both acceptable.
        assert car.get("sprite_image"), "sprite_image missing on demo car"
        assert isinstance(car["sprite_image"], str)
        assert car["sprite_image"].startswith("data:") or car["sprite_image"].startswith("http") or car["sprite_image"].startswith("/"), \
            f"unexpected sprite_image scheme: {car['sprite_image'][:60]}"
        assert not car.get("sprite_bg"), f"sprite_bg still present: {car.get('sprite_bg')!r}"
        assert not car.get("sprite_transparent"), \
            f"sprite_transparent still present: {str(car.get('sprite_transparent'))[:80]}"
        # sanity — regular fields still there
        assert car.get("make"), "make missing"
        assert car.get("model"), "model missing"


# ---------------------------------------------------------------------------
# 2. Removed endpoints
# ---------------------------------------------------------------------------
class TestRemovedEndpoints:
    def test_demo_shuffle_bg_gone(self, guest_client):
        r = guest_client.get(f"{BASE_URL}/api/demo/shuffle-bg")
        assert r.status_code in (404, 405), \
            f"/api/demo/shuffle-bg still routable: {r.status_code} {r.text[:200]}"

    def test_garage_shuffle_bg_gone(self, demo_client):
        # Use a random id — endpoint should 404/405 at ROUTING, not because of the id.
        r = demo_client.post(f"{BASE_URL}/api/garage/nonexistent-id/shuffle-bg")
        assert r.status_code in (404, 405), \
            f"/api/garage/.../shuffle-bg still routable: {r.status_code} {r.text[:200]}"
        # Extra: a 404 with detail=='Record not found' would mean the route STILL
        # exists — verify it's the routing-level 404 (either Method Not Allowed or
        # Starlette 404 "Not Found").
        if r.status_code == 404:
            body = (r.text or "").lower()
            assert "record not found" not in body, \
                "shuffle-bg endpoint still exists; got app-level 404 not routing 404"


# ---------------------------------------------------------------------------
# 3. Real signed-in scan pipeline — ONE scan, ~30-60s, module-scoped so the
#    same real result is reused by TestRegenerateSprite below (a real
#    regenerate-sprite call needs an already-real photo to work on, and this
#    is the one real scan this file performs — sharing it avoids forcing a
#    second unrelated recognize call just to get regenerate-sprite coverage).
#    Collects (rather than deletes) the record so it's real garage content.
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def real_scan_record(demo_client, mongo):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "car.jpg"), "rb") as f:
        b64 = base64.b64encode(f.read()).decode()

    r = demo_client.post(f"{BASE_URL}/api/recognize", json={"image_base64": b64})
    assert r.status_code == 200, f"recognize kick-off failed: {r.status_code} {r.text[:300]}"
    job_id = r.json().get("job_id")
    assert job_id, "no job_id returned"

    record = None
    deadline = time.time() + 130   # poll up to ~130s
    while time.time() < deadline:
        time.sleep(4)
        s = demo_client.get(f"{BASE_URL}/api/recognize/status/{job_id}")
        assert s.status_code == 200, s.text[:200]
        body = s.json()
        if body.get("status") == "done":
            record = body.get("record")
            break
        if body.get("status") == "error":
            pytest.fail(f"scan errored: {body.get('detail')}")
    assert record is not None, "scan job did not complete within 130s"

    rc = demo_client.post(f"{BASE_URL}/api/garage/{record['id']}/collect", json={"owned": False})
    assert rc.status_code == 200, f"collect failed: {rc.status_code} {rc.text[:300]}"
    collected = rc.json()["record"]
    yield collected
    try:
        demo_client.delete(f"{BASE_URL}/api/garage/{collected['id']}")
        mongo.scan_jobs.delete_many({"id": job_id})
    except Exception as e:
        print(f"cleanup warning: {e}")


class TestRealScanPipeline:
    def test_real_scan_no_bg_fields(self, real_scan_record):
        record = real_scan_record
        assert record.get("sprite_image"), "sprite_image not populated after real scan"
        assert not record.get("sprite_bg"), f"sprite_bg leaked: {record.get('sprite_bg')!r}"
        assert not record.get("sprite_transparent"), \
            f"sprite_transparent leaked: {str(record.get('sprite_transparent'))[:80]}"
        # If it's a vehicle, vehicle_type should be a normalized string; if not, it's 'None'.
        assert record.get("vehicle_type") is not None


# ---------------------------------------------------------------------------
# 4. Regenerate-sprite — real AI call against the real scan from above.
# ---------------------------------------------------------------------------
class TestRegenerateSprite:
    def test_regenerate_sprite_endpoint_removed(self, demo_client, real_scan_record):
        # regenerate-sprite doesn't exist anywhere in routes/ anymore — it was
        # a background-swap feature for the sprite-bg system this whole file
        # is verifying got removed. This is a routing 404 (no AI dispatch),
        # so confirming it costs nothing beyond the real_scan_record fixture's
        # one recognize call (already needed by TestRealScanPipeline above).
        rec_id = real_scan_record["id"]
        r = demo_client.post(f"{BASE_URL}/api/garage/{rec_id}/regenerate-sprite", timeout=15)
        assert r.status_code in (404, 405), \
            f"/garage/.../regenerate-sprite still routable: {r.status_code} {r.text[:200]}"


# ---------------------------------------------------------------------------
# 5. Share flows — no no_bg required
# ---------------------------------------------------------------------------
class TestShareFlows:
    def test_share_sprite_no_body(self, demo_client, collected_records):
        rec_id = collected_records[0]["id"]

        # POST WITHOUT no_bg body
        r = demo_client.post(f"{BASE_URL}/api/garage/{rec_id}/share")
        assert r.status_code == 200, f"share (no body) failed: {r.status_code} {r.text[:300]}"
        body = r.json()
        assert body.get("page_url"), "page_url missing"
        assert body.get("share_id"), "share_id missing"

    def test_share_collage_no_bg_absent(self, demo_client, collected_records):
        ids = [d["id"] for d in collected_records]

        # Body has ONLY record_ids — no_bg is not required
        r = demo_client.post(f"{BASE_URL}/api/garage/share-collage",
                             json={"record_ids": ids})
        assert r.status_code == 200, f"collage failed: {r.status_code} {r.text[:300]}"
        body = r.json()
        assert body.get("page_url"), "page_url missing"
        assert body.get("share_id"), "share_id missing"
        assert body.get("count", 0) >= 1


# ---------------------------------------------------------------------------
# 6. Regression smoke
# ---------------------------------------------------------------------------
class TestRegressionSmoke:
    def test_badges_route(self):
        s = requests.Session()
        r = s.get(f"{BASE_URL}/api/badges")
        assert r.status_code == 200, r.text[:200]
        assert isinstance(r.json(), list)

    def test_signed_in_garage_and_feed(self, demo_client):
        r1 = demo_client.get(f"{BASE_URL}/api/garage")
        assert r1.status_code == 200
        r2 = demo_client.get(f"{BASE_URL}/api/feed?limit=6")
        assert r2.status_code == 200

    def test_auth_me(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 200
        me = r.json()
        assert me.get("email") == demo_client.email
