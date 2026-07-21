"""Iteration 95 — scalability migration: vehicle images live in Emergent object
storage, and MongoDB now stores compact media URLs like /api/media/pixelgarage/…
instead of base64 data URLs. This suite exercises the end-to-end contract:

- POST /api/recognize returns media-URL images (not data:) that resolve via /api/media
- POST /api/garage/{id}/shuffle-bg returns a fresh media-URL sprite
- POST /api/garage/{id}/share + GET /s/{id}/sprite.png works with media URLs
- GET /api/account/export decodes media-URL images back to bytes in the zip
- Backward compat: a legacy data: base64 record still exports and shares fine
- Cleanup deletes any records/shares created by the test
"""
import io
import os
import re
import base64
import zipfile
import pytest
import requests

MEDIA_PREFIX = "/api/media/pixelgarage/"


def _is_media_url(v):
    return isinstance(v, str) and v.startswith(MEDIA_PREFIX)


BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


@pytest.fixture(scope="module")
def demo_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": os.getenv("DEMO_EMAIL", "demo@pixelgarage.app"),
                     "password": os.getenv("DEMO_PASSWORD", "Demo1234!")})
    assert r.status_code == 200, f"demo login failed: {r.status_code} {r.text}"
    s.base = BASE_URL  # type: ignore
    return s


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
    @pytest.fixture(scope="class")
    def scan_result(self, demo_session, car_image_b64):
        # Clear any uncollected leftover for this user first.
        r = demo_session.post(f"{demo_session.base}/api/recognize",
                              json={"image_base64": car_image_b64})
        assert r.status_code == 200, f"recognize failed: {r.status_code} {r.text[:400]}"
        rec = r.json()["record"]
        yield rec
        # Teardown: delete the scan record (uncollected records are auto-cleaned
        # on next scan, but be explicit to avoid stale garage state).
        try:
            demo_session.delete(f"{demo_session.base}/api/garage/{rec['id']}")
        except Exception:
            pass

    def test_scan_returns_media_urls(self, scan_result):
        assert _is_media_url(scan_result.get("original_image")), \
            f"original_image is not a media URL: {scan_result.get('original_image', '')[:80]!r}"
        # sprite_image / sprite_transparent should be media URLs when vehicle recognized.
        if scan_result.get("vehicle_type") not in (None, "None"):
            assert _is_media_url(scan_result.get("sprite_image")), \
                f"sprite_image is not a media URL: {str(scan_result.get('sprite_image', ''))[:80]!r}"
            assert _is_media_url(scan_result.get("sprite_transparent")), \
                f"sprite_transparent is not a media URL: {str(scan_result.get('sprite_transparent', ''))[:80]!r}"

    def test_no_base64_leakage_in_record(self, scan_result):
        for field in ("original_image", "sprite_image", "sprite_transparent"):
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
# Shuffle background — no AI, just re-composite from transparent cutout
# ---------------------------------------------------------------------------
class TestShuffleBackground:
    def test_shuffle_bg_returns_new_media_url(self, demo_session, car_image_b64):
        # Fresh scan to work with (deleted after).
        r = demo_session.post(f"{demo_session.base}/api/recognize",
                              json={"image_base64": car_image_b64})
        assert r.status_code == 200
        rec = r.json()["record"]
        if not _is_media_url(rec.get("sprite_transparent")):
            demo_session.delete(f"{demo_session.base}/api/garage/{rec['id']}")
            pytest.skip("scan didn't produce a transparent cutout")

        try:
            original_sprite = rec["sprite_image"]
            r2 = demo_session.post(f"{demo_session.base}/api/garage/{rec['id']}/shuffle-bg")
            assert r2.status_code == 200, f"shuffle-bg failed: {r2.status_code} {r2.text[:300]}"
            body = r2.json()
            new_sprite = body.get("sprite_image")
            assert _is_media_url(new_sprite), f"shuffle-bg didn't return a media URL: {new_sprite!r}"
            assert new_sprite != original_sprite, "shuffle-bg returned the same URL"

            # And the new sprite is fetchable.
            r3 = demo_session.get(f"{demo_session.base}{new_sprite}")
            assert r3.status_code == 200
            assert r3.headers.get("Content-Type", "").startswith("image/")
            assert r3.content[:8] == b"\x89PNG\r\n\x1a\n"
        finally:
            demo_session.delete(f"{demo_session.base}/api/garage/{rec['id']}")


# ---------------------------------------------------------------------------
# Collect + share flow (uses media URLs end-to-end)
# ---------------------------------------------------------------------------
class TestCollectAndShare:
    def test_collect_then_share_sprite_png(self, demo_session, car_image_b64):
        r = demo_session.post(f"{demo_session.base}/api/recognize",
                              json={"image_base64": car_image_b64})
        assert r.status_code == 200
        rec = r.json()["record"]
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
            rs = demo_session.post(f"{demo_session.base}/api/garage/{rid}/share",
                                   json={"no_bg": False})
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
        r = demo_session.post(f"{demo_session.base}/api/recognize",
                              json={"image_base64": car_image_b64})
        assert r.status_code == 200
        rec = r.json()["record"]
        rid = rec["id"]
        try:
            demo_session.post(f"{demo_session.base}/api/garage/{rid}/collect",
                              json={"owned": False})
            r = demo_session.get(f"{demo_session.base}/api/account/export")
            assert r.status_code == 200
            assert r.headers.get("Content-Type") == "application/zip"
            z = zipfile.ZipFile(io.BytesIO(r.content))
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
    resolver used by /api/account/export, /api/s/{id}/sprite.png, and shuffle-bg.
    """
    def test_data_url_still_decodes(self):
        # 1x1 transparent PNG
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAQMAAAAl21bKAAAAA1BMVEUAAACnej3aAAAAAXRSTlMAQObYZgAAAApJREFUCJlj+A8AAQEBAJTn5xoAAAAASUVORK5CYII="
        )
        data_url = "data:image/png;base64," + base64.b64encode(png).decode()
        import sys
        sys.path.insert(0, "/app/backend")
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
        sys.path.insert(0, "/app/backend")
        from services.storage import load_bytes_mime_sync
        res = load_bytes_mime_sync(bare)
        assert res is not None
        assert res[0] == png

    def test_path_from_value_variants(self):
        import sys
        sys.path.insert(0, "/app/backend")
        from services.storage import path_from_value, MEDIA_ROUTE, APP_NAME
        assert path_from_value(f"{MEDIA_ROUTE}{APP_NAME}/originals/u/x.png") == f"{APP_NAME}/originals/u/x.png"
        assert path_from_value(f"{APP_NAME}/sprites/u/x.png") == f"{APP_NAME}/sprites/u/x.png"
        assert path_from_value("data:image/png;base64,xxx") is None
        assert path_from_value(None) is None
        assert path_from_value("") is None
