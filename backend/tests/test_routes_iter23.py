"""Tests for the new Routes feature endpoints added in iteration 23:
- List/feed sort & source filter
- Downsampled 'path' in list/feed responses
- GET /api/map/view + /api/map/route-path/{id} (public routes on the map)
"""
import os
import pytest
from conftest import map_pins

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


@pytest.fixture()
def sample_points_short():
    return [
        {"lat": 51.5074, "lng": -0.1278},
        {"lat": 51.5155, "lng": -0.0922},
    ]


@pytest.fixture()
def sample_points_long():
    # 120 densely-packed points to exercise the _downsample -> path (<= 50)
    return [{"lat": 51.5 + i * 0.001, "lng": -0.12 + i * 0.001} for i in range(120)]


class TestRoutesListPath:
    def test_my_routes_returns_path_not_points(self, demo_client, base_url, sample_points_long):
        cr = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_iter23_path", "points": sample_points_long, "visibility": "private"},
        ).json()
        try:
            r = demo_client.get(f"{base_url}/api/routes")
            assert r.status_code == 200
            item = next(x for x in r.json() if x["id"] == cr["id"])
            assert "points" not in item, "list must NOT include full points"
            assert "path" in item, "list must include downsampled path"
            assert isinstance(item["path"], list)
            assert 2 <= len(item["path"]) <= 50, f"path length {len(item['path'])} outside [2,50]"
            # each element has lat/lng
            for p in item["path"]:
                assert "lat" in p and "lng" in p
        finally:
            demo_client.delete(f"{base_url}/api/routes/{cr['id']}")

    def test_feed_returns_path(self, demo_client, base_url, sample_points_long):
        cr = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_iter23_feed_path", "points": sample_points_long, "visibility": "public"},
        ).json()
        try:
            r = demo_client.get(f"{base_url}/api/routes/feed")
            assert r.status_code == 200
            item = next(x for x in r.json() if x["id"] == cr["id"])
            assert "path" in item
            assert 2 <= len(item["path"]) <= 50
            assert "points" not in item
        finally:
            demo_client.delete(f"{base_url}/api/routes/{cr['id']}")


class TestRoutesSortSource:
    def test_sort_and_source_filter(self, demo_client, base_url, sample_points_short):
        # Create three routes with distinct distances and sources
        pts_short = sample_points_short
        pts_long = [{"lat": 51.5, "lng": -0.12}, {"lat": 52.0, "lng": -0.12}]  # ~55km
        pts_mid = [{"lat": 51.5, "lng": -0.12}, {"lat": 51.6, "lng": -0.12}]  # ~11km
        created = []
        try:
            for name, pts, source in [
                ("TEST_it23_short", pts_short, "live"),
                ("TEST_it23_long", pts_long, "manual"),
                ("TEST_it23_mid", pts_mid, "gpx"),
            ]:
                r = demo_client.post(
                    f"{base_url}/api/routes",
                    json={"name": name, "points": pts, "visibility": "private", "source": source},
                )
                assert r.status_code == 200
                created.append(r.json()["id"])

            # sort=longest -> long comes before mid comes before short
            r = demo_client.get(f"{base_url}/api/routes?sort=longest&limit=50")
            assert r.status_code == 200
            listing = r.json()
            names_in_order = [x["name"] for x in listing if x["name"].startswith("TEST_it23_")]
            assert names_in_order.index("TEST_it23_long") < names_in_order.index("TEST_it23_mid")
            assert names_in_order.index("TEST_it23_mid") < names_in_order.index("TEST_it23_short")

            # sort=shortest -> reverse
            r = demo_client.get(f"{base_url}/api/routes?sort=shortest&limit=50")
            names_in_order = [x["name"] for x in r.json() if x["name"].startswith("TEST_it23_")]
            assert names_in_order.index("TEST_it23_short") < names_in_order.index("TEST_it23_long")

            # source=live -> only the live one
            r = demo_client.get(f"{base_url}/api/routes?source=live&limit=50")
            names = [x["name"] for x in r.json() if x["name"].startswith("TEST_it23_")]
            assert "TEST_it23_short" in names
            assert "TEST_it23_long" not in names
            assert "TEST_it23_mid" not in names

            # source=manual
            r = demo_client.get(f"{base_url}/api/routes?source=manual&limit=50")
            names = [x["name"] for x in r.json() if x["name"].startswith("TEST_it23_")]
            assert names == ["TEST_it23_long"]

            # source=gpx
            r = demo_client.get(f"{base_url}/api/routes?source=gpx&limit=50")
            names = [x["name"] for x in r.json() if x["name"].startswith("TEST_it23_")]
            assert names == ["TEST_it23_mid"]

            # source=all -> at least all three
            r = demo_client.get(f"{base_url}/api/routes?source=all&limit=50")
            names = [x["name"] for x in r.json() if x["name"].startswith("TEST_it23_")]
            assert set(names) == {"TEST_it23_short", "TEST_it23_long", "TEST_it23_mid"}
        finally:
            for rid in created:
                demo_client.delete(f"{base_url}/api/routes/{rid}")


class TestMapRoutes:
    def test_map_routes_guest_readable(self, api, base_url):
        # optional_user-gated: anonymous callers get 200, not 401.
        r = api.get(f"{base_url}/api/map/view", params={"w": -180, "s": -85, "e": 180, "n": 85, "zoom": 3})
        assert r.status_code == 200

    def test_map_routes_returns_public_only_with_start_and_path(
        self, demo_client, base_url, sample_points_long
    ):
        pub = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_it23_map_pub", "points": sample_points_long, "visibility": "public"},
        ).json()
        unl = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_it23_map_unl", "points": sample_points_long, "visibility": "private"},
        ).json()
        try:
            data = map_pins(demo_client, base_url)["routes"]
            ids = {x["id"] for x in data}
            assert pub["id"] in ids
            assert unl["id"] not in ids, "unlisted route must NOT appear on map"

            item = next(x for x in data if x["id"] == pub["id"])
            # required fields on the pin
            for k in ("id", "name", "distance_km", "lat", "lng", "user_id", "user_name"):
                assert k in item, f"missing field on map route: {k}"
            assert isinstance(item["lat"], (int, float))
            assert isinstance(item["lng"], (int, float))
            # The preview line loads with the popup, not with the pins.
            assert "path" not in item
            path = demo_client.get(f"{base_url}/api/map/route-path/{pub['id']}").json()["path"]
            assert isinstance(path, list) and 2 <= len(path) <= 50
            # start lat/lng equals first point
            assert abs(item["lat"] - sample_points_long[0]["lat"]) < 1e-6
            assert abs(item["lng"] - sample_points_long[0]["lng"]) < 1e-6
            # points array must NOT be included (only path)
            assert "points" not in item
        finally:
            demo_client.delete(f"{base_url}/api/routes/{pub['id']}")
            demo_client.delete(f"{base_url}/api/routes/{unl['id']}")


class TestCoastalCruiseDemo:
    """Coastal Cruise used to be a permanently-seeded route on the old
    demo@pixelgarage.app account (permanently removed). Self-seed an
    equivalent public route here instead of assuming pre-existing content."""

    @pytest.fixture()
    def coastal_cruise(self, demo_client, base_url):
        r = demo_client.post(f"{base_url}/api/routes", json={
            "name": "Coastal Cruise",
            "description": "TEST route for iter23 map/visibility coverage",
            "points": [{"lat": 36.60, "lng": -121.90}, {"lat": 36.62, "lng": -121.92}],
            "source": "manual",
            "visibility": "public",
        })
        assert r.status_code == 200, r.text
        route = r.json()
        yield route
        demo_client.delete(f"{base_url}/api/routes/{route['id']}")

    def test_coastal_cruise_visible_in_my_routes(self, demo_client, base_url, coastal_cruise):
        r = demo_client.get(f"{base_url}/api/routes?limit=50")
        assert r.status_code == 200
        names = [x["name"] for x in r.json()]
        assert any("Coastal Cruise" in n for n in names), \
            f"Coastal Cruise route not found in demo user's routes: {names}"

    def test_coastal_cruise_appears_on_map_if_public(self, demo_client, base_url, coastal_cruise):
        # Find it in my routes
        r = demo_client.get(f"{base_url}/api/routes?limit=50")
        mine = r.json()
        cc = next((x for x in mine if "Coastal Cruise" in x["name"]), None)
        assert cc is not None
        # If it's public, it must be on the map
        if cc.get("visibility") == "public":
            ids = {x["id"] for x in map_pins(demo_client, base_url)["routes"]}
            assert cc["id"] in ids, "public Coastal Cruise route missing from the map"
