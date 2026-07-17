"""
Backend tests for the new Routes feature and regression checks after the
server.py modularization refactor.

Uses the session-cookie auth (POST /api/auth/login) — see fixtures in conftest.py.
"""
import os
import uuid
import requests
import pytest

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


# ---------- REGRESSION: existing endpoints still register/respond ----------

class TestRegression:
    def test_health(self, api):
        r = api.get(f"{BASE_URL}/api/")
        assert r.status_code == 200
        assert "message" in r.json()

    def test_badges_returns_12(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/badges")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 12

    def test_auth_me(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 200
        me = r.json()
        assert me["email"] == "demo@pixelgarage.app"
        assert "user_id" in me
        assert "is_pro" in me
        assert "scans_used" in me

    def test_garage_list(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/garage")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_profile(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/profile")
        assert r.status_code == 200
        data = r.json()
        # /api/profile returns { user: {...}, stats: {...}, badges: [...] }
        assert data["user"]["email"] == "demo@pixelgarage.app"

    def test_feed(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/feed")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# ---------- WEATHER ----------

class TestWeather:
    def test_weather_requires_auth(self, api):
        r = api.get(f"{BASE_URL}/api/weather", params={"lat": 51.5, "lng": -0.12})
        # cookie-based auth -> unauthenticated should get 401
        assert r.status_code == 401

    def test_weather_ok(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/weather", params={"lat": 51.5, "lng": -0.12})
        # Weather is best-effort: 200 with expected keys OR 502 if Open-Meteo is unreachable
        assert r.status_code in (200, 502)
        if r.status_code == 200:
            d = r.json()
            for k in ("temp_c", "code", "label", "icon"):
                assert k in d


# ---------- ROUTES CRUD ----------

@pytest.fixture()
def sample_points():
    # Two clearly separated London points -> non-zero distance
    return [
        {"lat": 51.5074, "lng": -0.1278},
        {"lat": 51.5155, "lng": -0.0922},
    ]


class TestRoutesCreate:
    def test_create_requires_two_points(self, demo_client, base_url):
        r = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_short", "points": [{"lat": 51.5, "lng": -0.12}]},
        )
        # Pydantic v2 -> 422 for min_length violation
        assert r.status_code == 422

    def test_create_route_ok(self, demo_client, base_url, sample_points):
        payload = {
            "name": "TEST_route_ok",
            "description": "Automated pytest route",
            "points": sample_points,
            "source": "manual",
            "visibility": "unlisted",
            "duration_sec": 1234,
        }
        r = demo_client.post(f"{base_url}/api/routes", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "id" in data
        assert data["name"] == "TEST_route_ok"
        assert data["visibility"] == "unlisted"
        assert data["source"] == "manual"
        assert data["distance_km"] > 0
        assert data["duration_sec"] == 1234
        # weather is best-effort — may be null or a dict
        assert ("weather" in data) and (data["weather"] is None or isinstance(data["weather"], dict))
        assert data["vehicle"] is None
        assert "driven_at" in data
        assert "created_at" in data
        # cleanup
        demo_client.delete(f"{base_url}/api/routes/{data['id']}")

    def test_create_route_with_bogus_vehicle(self, demo_client, base_url, sample_points):
        r = demo_client.post(
            f"{base_url}/api/routes",
            json={
                "name": "TEST_bogus_vehicle",
                "points": sample_points,
                "vehicle_id": "does-not-exist-" + uuid.uuid4().hex,
                "visibility": "unlisted",
                "source": "live",
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data["vehicle"] is None
        demo_client.delete(f"{base_url}/api/routes/{data['id']}")

    def test_create_route_with_owned_vehicle_denormalizes(self, demo_client, base_url, sample_points):
        garage = demo_client.get(f"{base_url}/api/garage").json()
        if not garage:
            pytest.skip("demo garage has no vehicles to attach")
        v = garage[0]
        r = demo_client.post(
            f"{base_url}/api/routes",
            json={
                "name": "TEST_with_vehicle",
                "points": sample_points,
                "vehicle_id": v["id"],
                "visibility": "unlisted",
                "source": "manual",
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data["vehicle"] is not None
        assert data["vehicle"]["make"] == v["make"]
        assert data["vehicle"]["model"] == v["model"]
        # sprite_image should be included even if null
        assert "sprite_image" in data["vehicle"]
        demo_client.delete(f"{base_url}/api/routes/{data['id']}")


class TestRoutesListing:
    def test_my_routes_user_scoped(self, demo_client, fresh_user_client, base_url, sample_points):
        # Demo user creates a route
        cr = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_scope", "points": sample_points, "visibility": "unlisted"},
        )
        assert cr.status_code == 200
        rid = cr.json()["id"]

        # Fresh user's list must NOT contain demo's route
        r2 = fresh_user_client.get(f"{base_url}/api/routes")
        assert r2.status_code == 200
        ids = [x["id"] for x in r2.json()]
        assert rid not in ids

        # Demo's own list contains it
        r1 = demo_client.get(f"{base_url}/api/routes")
        assert r1.status_code == 200
        assert rid in [x["id"] for x in r1.json()]
        # points omitted in list
        item = next(x for x in r1.json() if x["id"] == rid)
        assert "points" not in item

        demo_client.delete(f"{base_url}/api/routes/{rid}")

    def test_feed_only_public(self, demo_client, base_url, sample_points):
        # Create one public + one unlisted
        pub = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_feed_pub", "points": sample_points, "visibility": "public"},
        ).json()
        unl = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_feed_unl", "points": sample_points, "visibility": "unlisted"},
        ).json()
        try:
            r = demo_client.get(f"{base_url}/api/routes/feed")
            assert r.status_code == 200
            data = r.json()
            ids = {x["id"] for x in data}
            assert pub["id"] in ids
            assert unl["id"] not in ids
            for x in data:
                assert x["visibility"] == "public"
        finally:
            demo_client.delete(f"{base_url}/api/routes/{pub['id']}")
            demo_client.delete(f"{base_url}/api/routes/{unl['id']}")


class TestRouteDetail:
    def test_get_route_by_id_any_authed_user(self, demo_client, fresh_user_client, base_url, sample_points):
        cr = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_detail_unlisted", "points": sample_points, "visibility": "unlisted"},
        ).json()
        try:
            # Owner can read
            r = demo_client.get(f"{base_url}/api/routes/{cr['id']}")
            assert r.status_code == 200
            d = r.json()
            assert d["id"] == cr["id"]
            assert "points" in d and len(d["points"]) == 2

            # Other authed user can also read (unlisted = viewable by link)
            r2 = fresh_user_client.get(f"{base_url}/api/routes/{cr['id']}")
            assert r2.status_code == 200
            assert r2.json()["id"] == cr["id"]
        finally:
            demo_client.delete(f"{base_url}/api/routes/{cr['id']}")

    def test_get_route_404(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/routes/does-not-exist-{uuid.uuid4().hex}")
        assert r.status_code == 404


class TestRouteDelete:
    def test_delete_owner_only(self, demo_client, fresh_user_client, base_url, sample_points):
        cr = demo_client.post(
            f"{base_url}/api/routes",
            json={"name": "TEST_delete", "points": sample_points, "visibility": "unlisted"},
        ).json()
        rid = cr["id"]

        # Non-owner delete -> 404, route still exists
        r_fake = fresh_user_client.delete(f"{base_url}/api/routes/{rid}")
        assert r_fake.status_code == 404
        assert demo_client.get(f"{base_url}/api/routes/{rid}").status_code == 200

        # Owner delete works
        r_ok = demo_client.delete(f"{base_url}/api/routes/{rid}")
        assert r_ok.status_code == 200
        assert r_ok.json().get("deleted") is True

        # Now 404
        assert demo_client.get(f"{base_url}/api/routes/{rid}").status_code == 404
