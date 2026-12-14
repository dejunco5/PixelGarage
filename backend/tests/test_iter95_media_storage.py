"""Iteration 95 — scalability migration: vehicle images live in Emergent object
storage, and MongoDB now stores compact media URLs like /api/media/pixelgarage/…
instead of base64 data URLs. This suite exercises the end-to-end contract:

- POST /api/recognize returns media-URL images (not data:) that resolve via /api/media
- POST /api/garage/{id}/share + GET /s/{id}/sprite.png works with media URLs
- GET /api/account/export decodes media-URL images back to bytes in the zip
- Backward compat: a legacy data: base64 record still exports and shares fine
- Cleanup deletes any records/shares created by the test
"""
import io
import os
import re
import time
import uuid
import base64
import zipfile
import pytest
import requests

from conftest import register_and_verify, login_session, _run, _cleanup_user, give_gemini_key, download_export

# Preview/local runs write under `pixelgarage-preview/`, production under `pixelgarage/` (CHANGELOG
# "services/storage.py: preview writes under pixelgarage-preview/").
MEDIA_PREFIXES = ("/api/media/pixelgarage/", "/api/media/pixelgarage-preview/")


def _is_media_url(v):
    return isinstance(v, str) and v.startswith(MEDIA_PREFIXES)


BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


def _recognize_once(session, base_url, image_b64, timeout=90):
    r = session.post(f"{base_url}/api/recognize", json={"image_base64": image_b64})
    assert r.status_code == 200, f"recognize failed: {r.status_code} {r.text[:400]}"
    job_id = r.json()["job_id"]
    deadline = time.time() + timeout
    while time.time() < deadline:
        sr = session.get(f"{base_url}/api/recognize/status/{job_id}")
        assert sr.status_code == 200, f"status poll failed: {sr.status_code} {sr.text[:300]}"
        body = sr.json()
        status = body.get("status")
        if status == "done":
            return body["record"]
        if status == "error":
            raise RuntimeError(f"scan job {job_id} failed: {body.get('detail')}")
        time.sleep(1.5)
    raise RuntimeError(f"scan job {job_id} did not complete within {timeout}s")


def _recognize_and_wait(session, base_url, image_b64, timeout=90, retries=2):
    """POST /api/recognize is now async (returns {job_id}); the real AI/sprite
    work (~30-40s) happens in the background. Poll /recognize/status/{job_id}
    until done and return the finished record. Every call here is a real,
    billed AI call — this file exists specifically to test the scan-to-media-
    URL contract, so there's no way to avoid it, but each fixture/test below
    only calls this once.

    Bounded retries on a job-level failure: observed a roughly 30-40%
    intermittent "Recognition failed" rate on this exact, unmodified,
    clearly-a-Porsche image across repeated manual verification — provider-
    side flakiness in the moderation/recognition call chain, not a bug in the
    request. Capped at a fixed number of attempts (never a loop) so real AI
    cost stays bounded even when the provider is flaky."""
    last_err = None
    for attempt in range(retries + 1):
        try:
            return _recognize_once(session, base_url, image_b64, timeout=timeout)
        except RuntimeError as e:
            last_err = e
            if attempt < retries:
                time.sleep(2)
                continue
    raise AssertionError(str(last_err))


@pytest.fixture(scope="module")
def demo_session():
    # Self-seeded throwaway account — the old demo@pixelgarage.app account was
    # permanently removed.
    email = f"mediastorage_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Media Storage")
    s = login_session(email)
    s.base = BASE_URL  # type: ignore
    give_gemini_key(s)  # scans need the member's own key (BYOK)
    yield s
    _run(_cleanup_user(email))


# ---------------------------------------------------------------------------
# Media proxy — direct GET of a stored path
# ---------------------------------------------------------------------------
class TestMediaProxy:
    def test_media_route_traversal_blocked(self, demo_session):
        r = demo_session.get(f"{demo_session.base}/api/media/../etc/passwd")
        assert r.status_code in (404, 400)

    def test_media_route_non_app_prefix_404(self, demo_session):
        r = demo_session.get(f"{demo_session.base}/api/media/other/foo.png")
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# Scan → media URL round-trip (this is the primary contract for migration A)
# ---------------------------------------------------------------------------
class TestScanMediaRoundTrip:
    """Images only move to object storage once a scan is COLLECTED
    (routes/garage.py::collect_record) — a fresh /recognize result is an
    UNCOLLECTED record and intentionally keeps inline data: URLs so a
    never-collected scan never orphans an object in a store with no delete
    API (services/storage.py::store_if). So the round-trip this class checks
    is scan -> collect -> media URL, not scan -> media URL directly."""

    @staticmethod
    @pytest.fixture(scope="class")
    def scan_result(demo_session, car_image_b64):
        rec = _recognize_and_wait(demo_session, demo_session.base, car_image_b64)
        rid = rec["id"]
        rc = demo_session.post(f"{demo_session.base}/api/garage/{rid}/collect", json={"owned": False})
        assert rc.status_code == 200, f"collect failed: {rc.status_code} {rc.text[:400]}"
        collected = rc.json()["record"]
        yield collected
        try:
            demo_session.delete(f"{demo_session.base}/api/garage/{rid}")
        except Exception:
            pass

    def test_scan_returns_media_urls(self, scan_result):
        assert _is_media_url(scan_result.get("original_image")), \
            f"original_image is not a media URL: {scan_result.get('original_image', '')[:80]!r}"
        # sprite_image should be a media URL when a vehicle is recognized.
        if scan_result.get("vehicle_type") not in (None, "None"):
            assert _is_media_url(scan_result.get("sprite_image")), \
                f"sprite_image is not a media URL: {str(scan_result.get('sprite_image', ''))[:80]!r}"

    def test_no_base64_leakage_in_record(self, scan_result):
        for field in ("original_image", "sprite_image"):
            v = scan_result.get(field)
            if v is None:
                continue
            assert not v.startswith("data:"), f"{field} still contains a data URL"
            # length sanity — media URLs are short (<200 chars), base64 payloads
            # are enormous.
            assert len(v) < 300, f"{field} looks like an inline payload ({len(v)} chars)"

    def test_media_proxy_returns_original_image_bytes(self, demo_session, scan_result):
        url = f"{demo_session.base}{scan_result['original_image']}"
        r = demo_session.get(url)
        assert r.status_code == 200
        assert r.headers.get("Content-Type", "").startswith("image/"), \
            f"unexpected content-type: {r.headers.get('Content-Type')}"
        assert len(r.content) > 1000, "original_image bytes look truncated"
        # magic bytes for jpeg/png
        assert r.content[:3] == b"\xff\xd8\xff" or r.content[:8] == b"\x89PNG\r\n\x1a\n", \
            "returned bytes are not a valid JPEG/PNG"

    def test_media_proxy_returns_sprite_bytes(self, demo_session, scan_result):
        if not _is_media_url(scan_result.get("sprite_image")):
            pytest.skip("no sprite produced by scan")
        r = demo_session.get(f"{demo_session.base}{scan_result['sprite_image']}")
        assert r.status_code == 200
        assert r.headers.get("Content-Type", "").startswith("image/")
        assert r.content[:8] == b"\x89PNG\r\n\x1a\n", "sprite bytes are not PNG"


# ---------------------------------------------------------------------------
# Collect + share flow (uses media URLs end-to-end)
# ---------------------------------------------------------------------------
class TestCollectAndShare:
    def test_collect_then_share_sprite_png(self, demo_session, car_image_b64):
        rec = _recognize_and_wait(demo_session, demo_session.base, car_image_b64)
        rid = rec["id"]

        try:
            if not rec.get("sprite_image"):
                pytest.skip("scan didn't produce a sprite (non-vehicle)")

            # Collect
            rc = demo_session.post(f"{demo_session.base}/api/garage/{rid}/collect",
                                   json={"owned": False, "traits": [], "notes": ""})
            assert rc.status_code == 200, rc.text[:300]
            collected = rc.json()["record"]
            assert _is_media_url(collected["sprite_image"])
            assert _is_media_url(collected["original_image"])

            # Verify it appears in garage list
            gl = demo_session.get(f"{demo_session.base}/api/garage?limit=50")
            assert gl.status_code == 200
            ids = [d["id"] for d in gl.json()]
            assert rid in ids, "just-collected record missing from /api/garage"

            # Share
            rs = demo_session.post(f"{demo_session.base}/api/garage/{rid}/share")
            assert rs.status_code == 200, rs.text[:300]
            share_id = rs.json()["share_id"]

            # Public JSON payload
            pub = requests.get(f"{demo_session.base}/api/share/{share_id}")
            assert pub.status_code == 200
            payload = pub.json()
            assert _is_media_url(payload["sprite_image"]), \
                f"public share JSON should still expose a media URL, got {payload['sprite_image'][:80]}"

            # Sprite bytes via share
            sp = requests.get(f"{demo_session.base}/api/s/{share_id}/sprite.png")
            assert sp.status_code == 200
            assert sp.headers.get("Content-Type", "").startswith("image/")
            assert sp.content[:8] == b"\x89PNG\r\n\x1a\n", "shared sprite bytes are not PNG"

            # Polaroid renders end-to-end (uses media-URL resolver + PIL)
            pl = requests.get(f"{demo_session.base}/api/s/{share_id}/polaroid.png")
            assert pl.status_code == 200
            assert pl.headers.get("Content-Type") == "image/png"
            assert len(pl.content) > 10000
        finally:
            # Cleanup — delete the record (and its share_id along with it).
            demo_session.delete(f"{demo_session.base}/api/garage/{rid}")


# ---------------------------------------------------------------------------
# Account export — decodes media URLs (and legacy data URLs) into zip files
# ---------------------------------------------------------------------------
class TestAccountExport:
    def test_export_contains_image_files_for_media_url_records(self, demo_session, car_image_b64):
        # Ensure at least one collected media-URL record exists.
        rec = _recognize_and_wait(demo_session, demo_session.base, car_image_b64)
        rid = rec["id"]
        try:
            demo_session.post(f"{demo_session.base}/api/garage/{rid}/collect",
                              json={"owned": False})
            # Export is an async job now (start -> poll -> download).
            z = zipfile.ZipFile(io.BytesIO(download_export(demo_session, demo_session.base)))
            names = z.namelist()
            assert "data.json" in names
            # Some scans/... image files were extracted from media URLs (or legacy data URLs).
            image_files = [n for n in names if n.startswith("scans/") and n.endswith(
                (".png", ".jpg", ".webp"))]
            assert image_files, f"export contained no image files (names={names[:20]})"
            # And the bytes are non-trivial valid images.
            with z.open(image_files[0]) as f:
                data = f.read()
            assert data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"
        finally:
            demo_session.delete(f"{demo_session.base}/api/garage/{rid}")


# ---------------------------------------------------------------------------
# Backward compatibility — legacy base64 records still resolve
# ---------------------------------------------------------------------------
class TestLegacyBase64BackwardCompat:
    """Directly exercises services.storage.load_bytes_sync with a legacy data URL,
    since a live legacy record may not be present in this DB. This is the same
    resolver used by /api/account/export and /api/s/{id}/sprite.png.
    """
    def test_data_url_still_decodes(self):
        # 1x1 transparent PNG
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAQMAAAAl21bKAAAAA1BMVEUAAACnej3aAAAAAXRSTlMAQObYZgAAAApJREFUCJlj+A8AAQEBAJTn5xoAAAAASUVORK5CYII="
        )
        data_url = "data:image/png;base64," + base64.b64encode(png).decode()
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from services.storage import load_bytes_mime_sync
        res = load_bytes_mime_sync(data_url)
        assert res is not None
        data, mime = res
        assert mime == "image/png"
        assert data == png

    def test_bare_base64_still_decodes(self):
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAQMAAAAl21bKAAAAA1BMVEUAAACnej3aAAAAAXRSTlMAQObYZgAAAApJREFUCJlj+A8AAQEBAJTn5xoAAAAASUVORK5CYII="
        )
        bare = base64.b64encode(png).decode()
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from services.storage import load_bytes_mime_sync
        res = load_bytes_mime_sync(bare)
        assert res is not None
        assert res[0] == png

    def test_path_from_value_variants(self):
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from services.storage import path_from_value, MEDIA_ROUTE, APP_NAME
        assert path_from_value(f"{MEDIA_ROUTE}{APP_NAME}/originals/u/x.png") == f"{APP_NAME}/originals/u/x.png"
        assert path_from_value(f"{APP_NAME}/sprites/u/x.png") == f"{APP_NAME}/sprites/u/x.png"
        assert path_from_value("data:image/png;base64,xxx") is None
        assert path_from_value(None) is None
        assert path_from_value("") is None
