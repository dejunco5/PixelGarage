"""
Backend tests for the 10-style registry + custom style reference feature.

Covers:
- services/styles.py STYLES registry (10 ids incl 'custom')
- normalize_style_id / resolve_style
- POST /api/garage/{id}/sprite accepts style_ref and returns 403 own_key_required (BYOK gate)
- /api/garage style-counts + /api/feed style-counts work
- ?style= filter on /api/garage and /api/feed accepts style=custom and style=pop_art
"""

import os
import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

EXPECTED_STYLE_IDS = {
    "pixel_art", "watercolour", "comic_ink", "oil_painting", "synthwave",
    "pencil_sketch", "papercraft", "low_poly", "pop_art", "custom",
    # Technical looks added as separate style ids (CHANGELOG 2026-12-11 "Looks (separate style ids,
    # "group": "technical" ...)").
    "blueprint", "technical_cutaway", "exploded_view", "xray_view", "patent_drawing",
    # Phase 22 looks.
    "travel_poster", "graffiti", "sunday_funnies", "tattoo_flash", "woodcut_print", "vintage_brochure",
    "stained_glass", "embroidered_patch", "claymation", "brick_build", "diecast_toy", "wood_burn",
    "scrimshaw", "stone_relief",
}

MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASS = "Mobile1234!"


# ------------------- styles registry (module-level) -------------------

class TestStylesRegistry:
    def test_registry_has_exact_ids(self):
        from services.styles import STYLES, STYLE_IDS
        assert set(STYLES.keys()) == EXPECTED_STYLE_IDS
        assert len(STYLE_IDS) == len(EXPECTED_STYLE_IDS)

    def test_normalize_known_ids_passthrough(self):
        from services.styles import normalize_style_id
        for sid in EXPECTED_STYLE_IDS:
            assert normalize_style_id(sid) == sid

    def test_normalize_unknown_falls_back_to_pixel_art(self):
        from services.styles import normalize_style_id, DEFAULT_STYLE
        assert DEFAULT_STYLE == "pixel_art"
        assert normalize_style_id("not_a_style") == "pixel_art"
        assert normalize_style_id(None) == "pixel_art"
        assert normalize_style_id("") == "pixel_art"

    def test_resolve_style_returns_full_config(self):
        from services.styles import resolve_style
        for sid in EXPECTED_STYLE_IDS:
            cfg = resolve_style(sid)
            assert cfg["id"] == sid
            for key in ("label", "noun", "short", "persona", "bg_style", "style_clause"):
                assert key in cfg and cfg[key], f"{sid} missing {key}"

    def test_resolve_style_unknown_falls_back(self):
        from services.styles import resolve_style
        assert resolve_style("bogus")["id"] == "pixel_art"


# ------------------- shared session fixture -------------------

@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    resp = s.post(f"{BASE_URL}/api/auth/login", json={
        "email": MEMBER_EMAIL, "password": MEMBER_PASS,
    })
    if resp.status_code != 200:
        pytest.skip(f"Login failed: {resp.status_code} {resp.text[:200]}")
    # CSRF double-submit for mutations
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    return s


# ------------------- style-counts endpoints -------------------

class TestStyleCounts:
    def test_garage_style_counts_ok(self, session):
        r = session.get(f"{BASE_URL}/api/garage/style-counts")
        assert r.status_code == 200
        data = r.json()
        # Shape should be a dict-like mapping style_id -> count OR list of objects
        assert isinstance(data, (dict, list))

    def test_feed_style_counts_ok(self, session):
        r = session.get(f"{BASE_URL}/api/feed/style-counts")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, (dict, list))


# ------------------- ?style= filter accepts new ids -------------------

class TestStyleFilter:
    @pytest.mark.parametrize("style_id", ["custom", "pop_art", "synthwave", "papercraft", "low_poly"])
    def test_garage_filter_accepts_new_style(self, session, style_id):
        r = session.get(f"{BASE_URL}/api/garage", params={"style": style_id})
        assert r.status_code == 200, f"{style_id} -> {r.status_code} {r.text[:200]}"
        body = r.json()
        # list or {items: [...]}
        items = body if isinstance(body, list) else body.get("items", body.get("records", []))
        assert isinstance(items, list)

    @pytest.mark.parametrize("style_id", ["custom", "pop_art"])
    def test_feed_filter_accepts_new_style(self, session, style_id):
        r = session.get(f"{BASE_URL}/api/feed", params={"style": style_id})
        assert r.status_code == 200, f"{style_id} -> {r.status_code} {r.text[:200]}"
        body = r.json()
        items = body if isinstance(body, list) else body.get("items", body.get("records", []))
        assert isinstance(items, list)


# ------------------- POST /garage/{id}/sprite accepts style_ref -------------------

class TestSpriteEndpointAcceptsStyleRef:
    """For a user without a Gemini key, the endpoint should return 403
    own_key_required (gate) — NOT a 422 schema error nor a 500 — when style_ref
    is provided. This confirms SpriteRegenRequest accepts style_ref."""

    def _pick_record_id(self, session):
        r = session.get(f"{BASE_URL}/api/garage")
        assert r.status_code == 200, r.text[:200]
        body = r.json()
        items = body if isinstance(body, list) else body.get("items", body.get("records", []))
        if not items:
            pytest.skip("No garage records available for sprite test")
        return items[0]["id"]

    def test_sprite_with_style_ref_no_schema_error(self, session):
        rid = self._pick_record_id(session)
        # tiny 1x1 PNG data URL
        tiny_png = ("data:image/png;base64,"
                    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII=")
        payload = {
            "style_ref": tiny_png,
            "background": {"mode": "default"},
            "hint": "TEST style ref smoke",
        }
        r = session.post(f"{BASE_URL}/api/garage/{rid}/sprite", json=payload)
        # Must NOT be a schema error (422) or server error (500)
        assert r.status_code not in (422, 500), (
            f"Unexpected error accepting style_ref: {r.status_code} {r.text[:300]}"
        )
        # For a user without Gemini key expect 403 own_key_required
        if r.status_code == 403:
            body = r.json()
            detail = body.get("detail", body)
            if isinstance(detail, dict):
                assert detail.get("code") == "own_key_required", detail
        else:
            # If user DOES have a key or sprite already exists, accept 200/202/409
            assert r.status_code in (200, 202, 409), f"Unexpected status: {r.status_code} {r.text[:200]}"

    def test_sprite_with_only_style_accepts_pop_art(self, session):
        rid = self._pick_record_id(session)
        r = session.post(f"{BASE_URL}/api/garage/{rid}/sprite", json={"style": "pop_art"})
        assert r.status_code not in (422, 500), f"{r.status_code} {r.text[:300]}"

    def test_sprite_with_style_custom_but_no_ref(self, session):
        """style=custom alone (no ref) should still parse; backend falls back to pixel_art internally."""
        rid = self._pick_record_id(session)
        r = session.post(f"{BASE_URL}/api/garage/{rid}/sprite", json={"style": "custom"})
        assert r.status_code not in (422, 500), f"{r.status_code} {r.text[:300]}"
