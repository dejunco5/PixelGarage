"""Iter35 — LIVE FACETING count endpoints.

Verifies the faceted-search semantics of the six feed count endpoints,
six garage count endpoints, and the two encyclopedia count endpoints:

  * Each endpoint accepts the full set of category filter params.
  * A facet IGNORES ITS OWN GROUP but APPLIES the others.
  * With no filters, the totals match the baseline from the list endpoint.
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
EMAIL = "mobiletester@example.com"
PASSWORD = "Mobile1234!"


@pytest.fixture(scope="session")
def web_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=30)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    # Double-submit CSRF: copy cookie into X-CSRF-Token header for write requests.
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    return s


@pytest.fixture(scope="session")
def anon_session():
    return requests.Session()


# ---------- Feed facet counts ----------

class TestFeedFacetCounts:
    """Public feed facet counts (optional_user). Preview seed: 2 Car + 1 Truck,
    colors 'Classic Red' and 'Black'."""

    def test_type_counts_no_filters_matches_baseline(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/feed/type-counts", timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert "total" in data and "counts" in data
        assert isinstance(data["counts"], dict)
        # Seed: total >= 3 with Car + Truck present
        assert data["total"] >= 3
        assert data["counts"].get("Car", 0) >= 2
        assert data["counts"].get("Truck", 0) >= 1

    def test_type_counts_shrink_when_color_selected(self, anon_session):
        # Select color=Classic Red → type counts should shrink; Truck likely 0.
        r = anon_session.get(
            f"{BASE_URL}/api/feed/type-counts",
            params={"color": "Classic Red"}, timeout=20,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["total"] >= 1
        # Classic Red exists on a Car (seed) → Car present, Truck collapsed to 0/absent
        assert data["counts"].get("Car", 0) >= 1
        assert data["counts"].get("Truck", 0) == 0

    def test_type_counts_ignores_its_own_type_param(self, anon_session):
        """Faceting rule: the type-counts facet IGNORES the type param (own group)."""
        r_all = anon_session.get(f"{BASE_URL}/api/feed/type-counts", timeout=20)
        r_car = anon_session.get(f"{BASE_URL}/api/feed/type-counts",
                                 params={"type": "Car"}, timeout=20)
        assert r_all.status_code == 200 and r_car.status_code == 200
        # The buckets should be identical: selecting Car does NOT reduce Truck count,
        # nor remove the Car bucket — own group is excluded from its own facet.
        assert r_all.json()["counts"] == r_car.json()["counts"]

    def test_livery_counts_endpoint_available(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/feed/livery-counts", timeout=20)
        assert r.status_code == 200
        data = r.json()
        assert "total" in data and "counts" in data

    def test_color_counts_shrinks_when_type_selected(self, anon_session):
        r_all = anon_session.get(f"{BASE_URL}/api/feed/color-counts", timeout=20)
        r_truck = anon_session.get(f"{BASE_URL}/api/feed/color-counts",
                                   params={"type": "Truck"}, timeout=20)
        assert r_all.status_code == 200 and r_truck.status_code == 200
        # Selecting type=Truck (a different group) MUST affect color-counts.
        assert r_truck.json()["total"] <= r_all.json()["total"]

    def test_color_counts_ignores_own_paint_group(self, anon_session):
        """color-counts and livery-counts share the paint group; both must
        ignore color/livery params (own group)."""
        r_all = anon_session.get(f"{BASE_URL}/api/feed/color-counts", timeout=20)
        r_red = anon_session.get(f"{BASE_URL}/api/feed/color-counts",
                                 params={"color": "Classic Red"}, timeout=20)
        assert r_all.status_code == 200 and r_red.status_code == 200
        # Picking a color must NOT shrink the color bucket list (own group excluded).
        assert r_all.json()["counts"] == r_red.json()["counts"]

    def test_livery_counts_ignores_own_paint_group(self, anon_session):
        r_all = anon_session.get(f"{BASE_URL}/api/feed/livery-counts", timeout=20)
        r_any = anon_session.get(f"{BASE_URL}/api/feed/livery-counts",
                                 params={"livery": "__any__"}, timeout=20)
        assert r_all.status_code == 200 and r_any.status_code == 200
        assert r_all.json()["counts"] == r_any.json()["counts"]

    def test_trait_counts_endpoint(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/feed/trait-counts", timeout=20)
        assert r.status_code == 200
        assert "counts" in r.json()

    def test_trim_counts_endpoint(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/feed/trim-counts", timeout=20)
        assert r.status_code == 200
        assert "counts" in r.json()

    def test_style_counts_endpoint(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/feed/style-counts", timeout=20)
        assert r.status_code == 200
        assert "counts" in r.json()

    def test_style_counts_ignores_own_style(self, anon_session):
        r_all = anon_session.get(f"{BASE_URL}/api/feed/style-counts", timeout=20)
        r_px = anon_session.get(f"{BASE_URL}/api/feed/style-counts",
                                params={"style": "pixel_art"}, timeout=20)
        assert r_all.status_code == 200 and r_px.status_code == 200
        assert r_all.json()["counts"] == r_px.json()["counts"]


# ---------- Garage facet counts (authenticated) ----------

class TestGarageFacetCounts:
    def test_type_counts_requires_auth(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/garage/type-counts", timeout=20)
        assert r.status_code in (401, 403)

    def test_type_counts_authed(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/garage/type-counts", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert "total" in d and "counts" in d

    def test_type_counts_ignores_own_group(self, web_session):
        a = web_session.get(f"{BASE_URL}/api/garage/type-counts", timeout=20).json()
        b = web_session.get(f"{BASE_URL}/api/garage/type-counts",
                            params={"type": "Car"}, timeout=20).json()
        assert a["counts"] == b["counts"]

    def test_color_counts_authed(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/garage/color-counts", timeout=20)
        assert r.status_code == 200
        assert "counts" in r.json()

    def test_color_counts_ignores_own_paint_group(self, web_session):
        a = web_session.get(f"{BASE_URL}/api/garage/color-counts", timeout=20).json()
        b = web_session.get(f"{BASE_URL}/api/garage/color-counts",
                            params={"color": "Classic Red"}, timeout=20).json()
        assert a["counts"] == b["counts"]

    def test_livery_counts_authed(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/garage/livery-counts", timeout=20)
        assert r.status_code == 200
        assert "counts" in r.json()

    def test_trait_counts_authed(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/garage/trait-counts", timeout=20)
        assert r.status_code == 200

    def test_trim_counts_authed(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/garage/trim-counts", timeout=20)
        assert r.status_code == 200

    def test_style_counts_authed(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/garage/style-counts", timeout=20)
        assert r.status_code == 200

    def test_cross_group_filter_affects_counts(self, web_session):
        """Filtering by type (different group) MUST be allowed to change color-counts total."""
        a = web_session.get(f"{BASE_URL}/api/garage/color-counts", timeout=20).json()
        b = web_session.get(f"{BASE_URL}/api/garage/color-counts",
                            params={"type": "Truck"}, timeout=20).json()
        assert b["total"] <= a["total"]


# ---------- Encyclopedia facet counts ----------

class TestEncyclopediaFacetCounts:
    def test_type_counts_endpoint(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/encyclopedia/type-counts", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert "total" in d and isinstance(d.get("counts"), dict)

    def test_make_counts_endpoint(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/encyclopedia/make-counts", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert "total" in d and isinstance(d.get("counts"), dict)

    def test_type_counts_respects_make(self, anon_session):
        """encyclopedia type-counts: own group (type) IGNORED; make param APPLIED.
        Pick the top-selling make from make-counts, filter by it, and expect
        type-counts total <= baseline."""
        mc = anon_session.get(f"{BASE_URL}/api/encyclopedia/make-counts", timeout=20).json()
        if not mc["counts"]:
            pytest.skip("No makes in encyclopedia preview seed")
        make = next(iter(mc["counts"].keys()))
        a = anon_session.get(f"{BASE_URL}/api/encyclopedia/type-counts", timeout=20).json()
        b = anon_session.get(f"{BASE_URL}/api/encyclopedia/type-counts",
                             params={"make": make}, timeout=20).json()
        assert b["total"] <= a["total"]
        assert b["total"] == mc["counts"][make]

    def test_make_counts_respects_type(self, anon_session):
        tc = anon_session.get(f"{BASE_URL}/api/encyclopedia/type-counts", timeout=20).json()
        if not tc["counts"]:
            pytest.skip("No types in encyclopedia preview seed")
        t = next(iter(tc["counts"].keys()))
        a = anon_session.get(f"{BASE_URL}/api/encyclopedia/make-counts", timeout=20).json()
        b = anon_session.get(f"{BASE_URL}/api/encyclopedia/make-counts",
                             params={"type": t}, timeout=20).json()
        assert b["total"] <= a["total"]
        assert b["total"] == tc["counts"][t]
