"""Tests for the sprite-share feature (backend/routes/share.py).

Covers:
  - Owner-only mint (POST /api/garage/{record_id}/share) — idempotent, 400 on missing sprite.
  - Public sprite JSON (GET /api/share/{share_id}) — sprite-only, NO original_image.
  - Public OG image bytes (GET /api/s/{share_id}/sprite.png).
  - Public OG HTML page (GET /api/s/{share_id}) — required OG/Twitter meta tags.
  - Guest gating — POST /api/garage/{id}/share returns 403 code=demo_readonly for guests.
"""

import io
import os
import re
import uuid
import base64

import pytest
import requests
from PIL import Image

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


def _fake_sprite_data_url(size=64):
    # A real (non-AI) PNG bigger than conftest's 1x1 placeholder, so the OG
    # image size sanity-check has something non-trivial to check against.
    img = Image.new("RGBA", (size, size), (200, 40, 40, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


# -------- Fixtures --------

@pytest.fixture(scope="module")
def demo_session():
    # Self-seeded throwaway account — the old demo@pixelgarage.app account was
    # permanently removed.
    email = f"sharefeature_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Share Feature")
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def sprite_record(demo_session):
    # Directly seeded (no AI cost), collected=True so it shows up via /api/garage.
    return seed_car_record(demo_session.user_id, make="Porsche", model="911",
                            sprite_image=_fake_sprite_data_url())


@pytest.fixture(scope="module")
def guest_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/demo", timeout=20)
    assert r.status_code == 200, r.text[:200]
    return s


# -------- Mint (owner-only) --------

class TestShareMint:
    def test_mint_returns_share_ids_and_urls(self, demo_session, sprite_record):
        r = demo_session.post(f"{BASE_URL}/api/garage/{sprite_record['id']}/share", timeout=20)
        assert r.status_code == 200, r.text[:200]
        data = r.json()
        assert "share_id" in data and isinstance(data["share_id"], str) and len(data["share_id"]) >= 6
        assert data["share_url"].endswith(f"/api/s/{data['share_id']}")
        assert data["page_url"].endswith(f"/s/{data['share_id']}")
        # Absolute URL matching this environment's real scheme (https in a
        # deployed environment behind a proxy; plain http in local dev).
        assert data["share_url"].startswith(("http://", "https://")), data["share_url"]
        assert data["page_url"].startswith(("http://", "https://")), data["page_url"]

    def test_mint_is_idempotent(self, demo_session, sprite_record):
        r1 = demo_session.post(f"{BASE_URL}/api/garage/{sprite_record['id']}/share", timeout=20)
        r2 = demo_session.post(f"{BASE_URL}/api/garage/{sprite_record['id']}/share", timeout=20)
        assert r1.status_code == 200 and r2.status_code == 200
        assert r1.json()["share_id"] == r2.json()["share_id"]

    def test_mint_400_when_no_sprite(self, demo_session):
        # Explicitly seed a spriteless record rather than hoping one exists.
        no_sprite = seed_car_record(demo_session.user_id, make="Toyota", model="Corolla", sprite_image=None)
        rr = demo_session.post(f"{BASE_URL}/api/garage/{no_sprite['id']}/share", timeout=20)
        assert rr.status_code == 400

    def test_mint_404_for_unknown_record(self, demo_session):
        r = demo_session.post(f"{BASE_URL}/api/garage/does-not-exist-xyz/share", timeout=20)
        assert r.status_code == 404


# -------- Public share JSON --------

class TestPublicShareJson:
    def test_public_json_hides_original_image(self, demo_session, sprite_record):
        # Mint first (idempotent)
        mint = demo_session.post(f"{BASE_URL}/api/garage/{sprite_record['id']}/share", timeout=20).json()
        share_id = mint["share_id"]

        # Anonymous session — no cookies
        r = requests.get(f"{BASE_URL}/api/share/{share_id}", timeout=20)
        assert r.status_code == 200, r.text[:200]
        data = r.json()
        # Sprite-only payload
        assert "original_image" not in data, "CRITICAL: source photo leaked via /api/share/{id}"
        assert data.get("sprite_image"), "sprite_image should be present"
        for k in ("make", "model", "year", "color", "vehicle_type", "owner_name"):
            assert k in data, f"missing key: {k}"

    def test_public_json_404_unknown(self):
        r = requests.get(f"{BASE_URL}/api/share/deadbeef-not-a-share", timeout=20)
        assert r.status_code == 404


# -------- OG image bytes --------

class TestOgImage:
    def test_og_image_bytes(self, demo_session, sprite_record):
        mint = demo_session.post(f"{BASE_URL}/api/garage/{sprite_record['id']}/share", timeout=20).json()
        share_id = mint["share_id"]
        r = requests.get(f"{BASE_URL}/api/s/{share_id}/sprite.png", timeout=20)
        assert r.status_code == 200, r.text[:200]
        assert r.headers.get("content-type", "").startswith("image/"), r.headers
        assert len(r.content) > 100, "image bytes look too small"

    def test_og_image_404_unknown(self):
        r = requests.get(f"{BASE_URL}/api/s/nope-xxx/sprite.png", timeout=20)
        assert r.status_code == 404


# -------- OG HTML page --------

class TestOgHtml:
    def test_og_html_contains_required_meta(self, demo_session, sprite_record):
        mint = demo_session.post(f"{BASE_URL}/api/garage/{sprite_record['id']}/share", timeout=20).json()
        share_id = mint["share_id"]
        r = requests.get(f"{BASE_URL}/api/s/{share_id}", timeout=20)
        assert r.status_code == 200, r.text[:200]
        ctype = r.headers.get("content-type", "")
        assert "text/html" in ctype, ctype
        body = r.text
        # og:title / og:image / og:url
        assert re.search(r'property="og:title"', body), "missing og:title"
        og_img_m = re.search(r'property="og:image"\s+content="([^"]+)"', body)
        assert og_img_m, "missing og:image"
        og_img = og_img_m.group(1)
        assert og_img.startswith(("http://", "https://")), f"og:image must be an absolute URL: {og_img}"
        # og:image now renders the nicer "polaroid" composite (routes/share.py)
        # rather than the bare sprite that plain /sprite.png still serves.
        assert og_img.endswith(f"/api/s/{share_id}/polaroid.png"), og_img
        assert re.search(r'property="og:url"', body), "missing og:url"
        # Twitter card
        assert re.search(r'name="twitter:card"\s+content="summary_large_image"', body), "missing twitter:card"
        # meta http-equiv=refresh -> /s/{id}
        refresh_m = re.search(r'http-equiv="refresh"\s+content="0;\s*url=([^"]+)"', body)
        assert refresh_m, "missing meta refresh"
        assert refresh_m.group(1).endswith(f"/s/{share_id}"), refresh_m.group(1)

    def test_og_html_404_unknown(self):
        r = requests.get(f"{BASE_URL}/api/s/unknown-xxx", timeout=20)
        assert r.status_code == 404


# -------- Guest gating --------

class TestGuestGating:
    def test_guest_cannot_mint(self, guest_session):
        # Guests hold no data of their own (see test_demo_mode.py) and the
        # demo_readonly middleware blocks every guest write before the route
        # handler runs — a placeholder record id is sufficient here, same as
        # the equivalent tests in test_demo_mode.py.
        rr = guest_session.post(f"{BASE_URL}/api/garage/any-id/share", timeout=20)
        assert rr.status_code == 403, rr.text[:200]
        data = rr.json()
        code = data.get("code") or data.get("detail", {}).get("code") if isinstance(data.get("detail"), dict) else data.get("code")
        # Accept either {code: demo_readonly} or {detail: {code: demo_readonly}}
        as_text = str(data)
        assert "demo_readonly" in as_text, f"expected demo_readonly gating, got: {as_text[:200]}"
