"""Tests for the per-render 'render_mode' (faithful | painted) toggle.

Verifies:
 * POST /api/garage/{id}/sprite accepts optional render_mode in body without 422/500.
 * Combined with style and style_ref.
 * Omitted render_mode still works (defaults to faithful).
 * 403 own_key_required is the expected outcome for member without Gemini key.
"""
import os
import requests
import pytest

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASS = "Mobile1234!"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers["Content-Type"] = "application/json"
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": MEMBER_EMAIL, "password": MEMBER_PASS})
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    # web uses HttpOnly session_token cookie + csrf_token double-submit
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers["X-CSRF-Token"] = csrf
    return s


@pytest.fixture(scope="module")
def photo_only_record_id(session):
    r = session.get(f"{BASE_URL}/api/garage?limit=50")
    assert r.status_code == 200
    rows = r.json()
    # pick a vehicle with an original_image that we can regenerate from
    for row in rows:
        if row.get("original_image"):
            return row["id"]
    pytest.skip("No vehicle with original_image available for mobiletester@example.com")


def _assert_not_schema_or_server_error(resp):
    assert resp.status_code != 422, f"schema rejected render_mode: {resp.status_code} {resp.text}"
    assert resp.status_code != 500, f"server error: {resp.status_code} {resp.text}"


def test_sprite_accepts_render_mode_painted(session, photo_only_record_id):
    """render_mode='painted' must NOT 422/500. Expect 403 own_key_required."""
    r = session.post(
        f"{BASE_URL}/api/garage/{photo_only_record_id}/sprite",
        json={"render_mode": "painted", "style": "pixel_art"},
    )
    _assert_not_schema_or_server_error(r)
    # expected: 403 own_key_required (no Gemini key) OR 200/202 generating
    assert r.status_code in (200, 202, 403), f"unexpected status: {r.status_code} {r.text}"
    if r.status_code == 403:
        body = r.json()
        d = body.get("detail", {})
        if isinstance(d, dict):
            assert d.get("code") == "own_key_required", f"unexpected 403 payload: {body}"


def test_sprite_accepts_render_mode_faithful(session, photo_only_record_id):
    r = session.post(
        f"{BASE_URL}/api/garage/{photo_only_record_id}/sprite",
        json={"render_mode": "faithful", "style": "watercolour"},
    )
    _assert_not_schema_or_server_error(r)
    assert r.status_code in (200, 202, 403)


def test_sprite_render_mode_default_omitted(session, photo_only_record_id):
    """Omitting render_mode must still work (defaults to faithful)."""
    r = session.post(
        f"{BASE_URL}/api/garage/{photo_only_record_id}/sprite",
        json={"style": "comic_ink"},
    )
    _assert_not_schema_or_server_error(r)
    assert r.status_code in (200, 202, 403)


def test_sprite_render_mode_with_style_ref(session, photo_only_record_id):
    """render_mode combined with a custom style_ref must not 422/500."""
    tiny_jpeg_b64 = (
        "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsL"
        "DBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwh"
        "MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIA"
        "AhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAn/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAA"
        "AAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwA/8A/9k="
    )
    r = session.post(
        f"{BASE_URL}/api/garage/{photo_only_record_id}/sprite",
        json={"render_mode": "painted", "style_ref": tiny_jpeg_b64},
    )
    _assert_not_schema_or_server_error(r)
    assert r.status_code in (200, 202, 403)


def test_sprite_render_mode_invalid_value_tolerated(session, photo_only_record_id):
    """Unknown render_mode values should be tolerated (fall back to faithful) — not 422."""
    r = session.post(
        f"{BASE_URL}/api/garage/{photo_only_record_id}/sprite",
        json={"render_mode": "bogus", "style": "pixel_art"},
    )
    _assert_not_schema_or_server_error(r)
    assert r.status_code in (200, 202, 403)
