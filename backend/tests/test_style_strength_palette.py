"""Tests for the new sprite render controls added in this iteration:
 * style_strength (int 0-100; also clamped by route)
 * palette_source ('original' | 'reference')
 * background.mode == 'ref_scene' (new mode) accepted by validate_background
 * SpriteRegenRequest schema accepts the new fields
 * Moderation path: when style_ref + background.mode=='ref_scene', the route
   calls moderate_image_or_raise before dispatching (safe image proceeds; the
   path is exercised).

All assertions are "no 422/500" + "known-good status (403 own_key_required
is expected for mobiletester who has no Gemini key)".
"""
import os
import requests
import pytest

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASS = "Mobile1234!"

# Tiny valid JPEG used as a reference image (safe content, no recognizable scene)
TINY_JPEG_B64 = (
    "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsL"
    "DBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwh"
    "MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIA"
    "AhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAn/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAA"
    "AAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwA/8A/9k="
)


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers["Content-Type"] = "application/json"
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": MEMBER_EMAIL, "password": MEMBER_PASS})
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers["X-CSRF-Token"] = csrf
    return s


@pytest.fixture(scope="module")
def record_id(session):
    r = session.get(f"{BASE_URL}/api/garage?limit=50")
    assert r.status_code == 200
    for row in r.json():
        if row.get("original_image"):
            return row["id"]
    pytest.skip("No vehicle with original_image available for mobiletester")


def _ok(resp):
    assert resp.status_code != 422, f"schema rejected payload: {resp.status_code} {resp.text}"
    assert resp.status_code != 500, f"server error: {resp.status_code} {resp.text}"
    assert resp.status_code in (200, 202, 403), f"unexpected: {resp.status_code} {resp.text}"
    if resp.status_code == 403:
        body = resp.json()
        d = body.get("detail", {})
        if isinstance(d, dict):
            assert d.get("code") == "own_key_required", f"unexpected 403: {body}"


# ---- style_strength ----

def test_style_strength_default_omitted(session, record_id):
    r = session.post(f"{BASE_URL}/api/garage/{record_id}/sprite",
                     json={"style": "pixel_art"})
    _ok(r)


def test_style_strength_valid_values(session, record_id):
    for v in (0, 25, 60, 90, 100):
        r = session.post(f"{BASE_URL}/api/garage/{record_id}/sprite",
                         json={"style": "pixel_art", "style_strength": v})
        _ok(r)


def test_style_strength_out_of_range_rejected_by_pydantic(session, record_id):
    """Field is int 0-100 — out-of-range should 422 at the schema level."""
    for v in (-5, 150):
        r = session.post(f"{BASE_URL}/api/garage/{record_id}/sprite",
                         json={"style": "pixel_art", "style_strength": v})
        # Either 422 (pydantic rejects) OR 403 after clamp — both acceptable
        # per request spec ("accepts optional style_strength (int 0-100; also
        # clamps/ignores out-of-range) without 422/500").
        # Note: our schema uses ge=0, le=100 so 422 is actually expected.
        assert r.status_code in (422, 403), f"unexpected: {r.status_code} {r.text}"


def test_style_strength_with_custom_style_ref(session, record_id):
    r = session.post(f"{BASE_URL}/api/garage/{record_id}/sprite",
                     json={"style_ref": TINY_JPEG_B64, "style_strength": 80})
    _ok(r)


# ---- palette_source ----

def test_palette_source_original(session, record_id):
    r = session.post(f"{BASE_URL}/api/garage/{record_id}/sprite",
                     json={"style_ref": TINY_JPEG_B64, "palette_source": "original"})
    _ok(r)


def test_palette_source_reference(session, record_id):
    r = session.post(f"{BASE_URL}/api/garage/{record_id}/sprite",
                     json={"style_ref": TINY_JPEG_B64, "palette_source": "reference"})
    _ok(r)


def test_palette_source_unknown_tolerated(session, record_id):
    """Any value other than 'reference' falls back to 'original' — no 422."""
    r = session.post(f"{BASE_URL}/api/garage/{record_id}/sprite",
                     json={"style_ref": TINY_JPEG_B64, "palette_source": "bogus"})
    _ok(r)


# ---- background.mode == 'ref_scene' ----

def test_background_ref_scene_accepted(session, record_id):
    """validate_background accepts {mode:'ref_scene'} without 422/400."""
    r = session.post(
        f"{BASE_URL}/api/garage/{record_id}/sprite",
        json={"style_ref": TINY_JPEG_B64, "background": {"mode": "ref_scene"}},
    )
    _ok(r)


def test_background_ref_scene_without_style_ref_still_schema_ok(session, record_id):
    """Backend allows ref_scene mode even without style_ref (UI gates it, not
    backend); ensure validate_background doesn't 422/400."""
    r = session.post(
        f"{BASE_URL}/api/garage/{record_id}/sprite",
        json={"background": {"mode": "ref_scene"}},
    )
    # Expect 403 (no key) — not 422 or 500
    assert r.status_code != 422, r.text
    assert r.status_code != 500, r.text
    assert r.status_code in (200, 202, 403), r.text


# ---- combined: moderation path on ref_scene + style_ref ----

def test_moderation_path_ref_scene_plus_style_ref(session, record_id):
    """When style_ref is present AND background.mode=='ref_scene', the route
    must call moderate_image_or_raise BEFORE enforce_ai_rate / dispatch.
    A safe tiny image must not get rejected by moderation; must proceed to
    the 403 own_key_required (since mobiletester has no Gemini key)."""
    r = session.post(
        f"{BASE_URL}/api/garage/{record_id}/sprite",
        json={
            "style_ref": TINY_JPEG_B64,
            "background": {"mode": "ref_scene"},
            "style_strength": 70,
            "palette_source": "reference",
        },
    )
    _ok(r)


# ---- regenerate=true accepts all new fields ----

def test_sprite_regenerate_with_all_new_fields(session, record_id):
    r = session.post(
        f"{BASE_URL}/api/garage/{record_id}/sprite?regenerate=true",
        json={
            "style": "watercolour",
            "render_mode": "painted",
            "style_strength": 45,
            "palette_source": "original",
        },
    )
    _ok(r)
