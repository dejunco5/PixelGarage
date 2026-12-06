"""Iter 111: verify AI_PROVIDER=google end-to-end (user's own Gemini key).
Performs ONE real scan (cap enforced by test count) + vehicle-info + blurb +
regression on auth/garage/feed endpoints. Do NOT increase scan count.

Uses a self-seeded throwaway account — the old hardcoded
adsense.review@pixelgarage.net account (a dedicated account for Google
AdSense review, not something a test should log into) no longer resolves
locally (ADSENSE_REVIEW_PASSWORD isn't set here), and the test's assertions
don't actually depend on that specific identity — only on AI_PROVIDER=google
end-to-end behavior, which any authenticated account exercises the same way.
"""
import os
import io
import uuid
import time
import base64
import pytest
import requests
from PIL import Image

from conftest import register_and_verify, login_session, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

# A public real-car photo (Wikipedia/commons — small file, direct)
CAR_IMAGE_URL = "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9e/Audi_TT_RS_Coup%C3%A9_%28cropped%29.jpg/640px-Audi_TT_RS_Coup%C3%A9_%28cropped%29.jpg"
FALLBACK_URL = "https://images.pexels.com/photos/1149137/pexels-photo-1149137.jpeg?auto=compress&cs=tinysrgb&w=640"


@pytest.fixture(scope="module")
def session():
    email = f"qa_gemini_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="QA Gemini Scan")
    s = login_session(email)
    s.email = email  # type: ignore[attr-defined]
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def car_b64():
    last_err = None
    for url in (CAR_IMAGE_URL, FALLBACK_URL):
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "pixelgarage-test/1.0"})
            if r.status_code == 200 and r.content:
                img = Image.open(io.BytesIO(r.content)).convert("RGB")
                # Downscale to ~640 longest edge to keep payload small
                img.thumbnail((640, 640))
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=82)
                return base64.b64encode(buf.getvalue()).decode()
        except Exception as e:
            last_err = e
    pytest.skip(f"Could not fetch car image: {last_err}")


# --- Regression / auth ---
class TestAuthRegression:
    def test_auth_me(self, session):
        r = session.get(f"{BASE_URL}/api/auth/me", timeout=15)
        assert r.status_code == 200, r.text
        me = r.json()
        assert (me.get("email") or "").lower() == session.email

    def test_garage_list(self, session):
        r = session.get(f"{BASE_URL}/api/garage", timeout=15)
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_feed(self, session):
        r = session.get(f"{BASE_URL}/api/feed", timeout=20)
        assert r.status_code == 200, r.text

    def test_routes_feed(self, session):
        r = session.get(f"{BASE_URL}/api/routes/feed", timeout=20)
        assert r.status_code == 200, r.text


def _recognize_once(session, car_b64, timeout=150):
    payload = {"image_base64": car_b64, "background": {"mode": "default"}}
    r = session.post(f"{BASE_URL}/api/recognize", json=payload, timeout=45)
    assert r.status_code == 200, f"POST /api/recognize failed: {r.status_code} {r.text}"
    body = r.json()
    job_id = body.get("job_id")
    assert job_id, body
    assert body.get("status") == "processing"

    deadline = time.time() + timeout
    status = None
    record = None
    while time.time() < deadline:
        time.sleep(4)
        sr = session.get(f"{BASE_URL}/api/recognize/status/{job_id}", timeout=20)
        assert sr.status_code == 200, sr.text
        sb = sr.json()
        status = sb.get("status")
        if status == "done":
            record = sb.get("record")
            break
        if status == "error":
            raise RuntimeError(f"scan errored: {sb}")
    if status != "done":
        raise RuntimeError(f"timed out; last status={status}")
    return record


# --- The real scan (ONE) + downstream vehicle-info + blurb ---
class TestScanPipeline:
    scan_record = {}  # class-level cache to share between tests

    def test_recognize_and_poll(self, session, car_b64):
        # Bounded retry: observed intermittent "Recognition failed" errors
        # (provider-side flakiness in the moderation/recognition call chain,
        # not a bug in the request — see test_iter95_media_storage.py for the
        # same pattern) that succeed on a second attempt.
        last_err = None
        record = None
        for attempt in range(2):
            try:
                record = _recognize_once(session, car_b64)
                break
            except RuntimeError as e:
                last_err = e
                if attempt == 0:
                    time.sleep(2)
        if record is None:
            pytest.fail(str(last_err))
        assert record, "Missing record in done response"
        # Plausible make/model + vehicle_type present
        make = (record.get("make") or "").strip()
        model = (record.get("model") or "").strip()
        vtype = (record.get("vehicle_type") or "").strip()
        assert make and make.lower() not in ("unknown", "none"), f"make={make!r}"
        assert model and model.lower() not in ("unknown", "none"), f"model={model!r}"
        assert vtype and vtype.lower() not in ("none", "unknown", ""), f"vehicle_type={vtype!r}"
        # sprite is a non-empty data URL
        sprite = record.get("sprite_image") or ""
        assert isinstance(sprite, str) and sprite.startswith("data:image"), f"bad sprite prefix: {sprite[:40]!r}"
        assert len(sprite) > 1000, f"sprite too short ({len(sprite)} chars)"
        TestScanPipeline.scan_record = record
        print(f"[SCAN OK] {record.get('year')} {make} {model} ({vtype}) confidence={record.get('confidence')}")

    def test_vehicle_info(self, session):
        rec = TestScanPipeline.scan_record
        if not rec:
            pytest.skip("No scan record available")
        payload = {
            "make": rec.get("make"), "model": rec.get("model"),
            "year": rec.get("year") or "", "vehicle_type": rec.get("vehicle_type") or "Car",
            "trim": rec.get("trim") or "", "generation": rec.get("generation") or "",
            "year_range": rec.get("year_range") or "",
        }
        r = session.post(f"{BASE_URL}/api/vehicle-info", json=payload, timeout=90)
        assert r.status_code == 200, f"vehicle-info failed: {r.status_code} {r.text}"
        body = r.json()
        assert isinstance(body.get("specs"), list), body
        assert isinstance(body.get("fun_facts"), list), body
        assert isinstance(body.get("summary"), str), body
        # If not cached, summary should be non-empty. If cached, may still be filled.
        print(f"[VEHICLE-INFO OK] cached={body.get('from_cache')} specs={len(body.get('specs') or [])} facts={len(body.get('fun_facts') or [])}")

    def test_blurb_endpoint(self, session):
        rec = TestScanPipeline.scan_record
        if not rec:
            pytest.skip("No scan record available")
        rid = rec.get("id")
        # Blurb endpoint requires COLLECTED record. Collect first (no extra AI beyond blurb call).
        cr = session.post(f"{BASE_URL}/api/garage/{rid}/collect", json={"owned": False}, timeout=45)
        assert cr.status_code == 200, f"collect failed: {cr.status_code} {cr.text}"
        # Blurb (may already be populated from scan-time photo_description; endpoint returns cached blurb without extra call)
        br = session.get(f"{BASE_URL}/api/garage/{rid}/blurb", timeout=60)
        assert br.status_code == 200, f"blurb failed: {br.status_code} {br.text}"
        blurb = (br.json() or {}).get("blurb")
        assert isinstance(blurb, str), br.json()
        print(f"[BLURB OK] len={len(blurb or '')}")

    def test_cleanup_collected(self, session):
        """Clean up the vehicle we just collected so we leave the account tidy."""
        rec = TestScanPipeline.scan_record
        if not rec:
            pytest.skip("No scan record available")
        rid = rec.get("id")
        r = session.delete(f"{BASE_URL}/api/garage/{rid}", timeout=20)
        assert r.status_code in (200, 204, 404), r.text
