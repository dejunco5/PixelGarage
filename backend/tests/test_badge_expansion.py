"""Iteration 29: Verify 100+ badge expansion and shared apply_badges recompute path.

Covers:
- GET /api/badges catalogue (103 items, schema, tier values)
- GET /api/profile returns badges_total=103, badges array with earned flag
- Collect flow: /api/recognize -> /api/garage/{id}/collect returns new_badges
- Route create returns new_badges + expected route/distance/weather/drawn badges
- Delete route / delete vehicle recompute badges without crashing
- Regression endpoints all return 200
"""
import os
import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

ALLOWED_TIERS = {"bronze", "silver", "gold", "platinum", "diamond"}


# -----------------------------------------------------------------------------
# Badge catalogue
# -----------------------------------------------------------------------------
class TestBadgeCatalogue:
    def test_badges_list_shape_and_count(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/badges")
        assert r.status_code == 200, r.text
        data = r.json()
        # /api/badges may return a list OR {badges:[...]} — accept both, prefer list.
        badges = data if isinstance(data, list) else data.get("badges")
        assert isinstance(badges, list), f"unexpected badges payload: {type(data)}"
        assert len(badges) >= 103, f"expected at least 103 badges, got {len(badges)}"

        ids = set()
        for b in badges:
            for key in ("id", "name", "description", "icon", "tier"):
                assert key in b, f"badge missing '{key}': {b}"
            assert b["tier"] in ALLOWED_TIERS, f"bad tier {b['tier']} on {b['id']}"
            assert b["id"] not in ids, f"duplicate id {b['id']}"
            ids.add(b["id"])

        # Spot-check a handful of expected new ids from the expansion.
        expected = {
            "first_scan", "scans_500", "type_car_50", "type_airplane_5",
            "type_helicopter_3", "type_tractor_5", "unique_50", "makes_25",
            "types_all", "exotic_5", "brand_superfan",
            "first_route", "routes_25", "dist_10", "dist_1000",
            "road_tripper", "day_tripper", "route_drawn", "route_recorded",
            "route_imported", "route_vehicle", "same_car_3",
            "weather_rain", "weather_snow", "weather_clear",
            "first_located", "globetrotter",
            "streak_30", "night_owl", "early_bird",
            "rainbow_10", "owner_1", "fleet_10",
            "livery_1", "livery_5", "livery_10", "livery_distinct_5",
            "secret_petrol_sparks", "secret_land_sea_air", "secret_weatherproof",
            "weekend_warrior", "holiday_spirit", "new_year_rides",
        }
        missing = expected - ids
        assert not missing, f"catalogue missing expected ids: {missing}"


# -----------------------------------------------------------------------------
# Profile badge shape
# -----------------------------------------------------------------------------
class TestProfileBadges:
    def test_profile_has_103_badges_with_earned_flag(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200, r.text
        p = r.json()
        stats = p.get("stats") or {}
        assert stats.get("badges_total") >= 103, f"stats.badges_total={stats.get('badges_total')}"
        assert "badges_earned" in stats and isinstance(stats["badges_earned"], int)
        arr = p.get("badges")
        assert isinstance(arr, list), "profile.badges must be a list"
        assert len(arr) >= 103, f"len(profile.badges)={len(arr)}"
        assert stats.get("badges_total") == len(arr)
        for b in arr:
            assert "id" in b and "earned" in b, f"missing keys: {b}"
            assert isinstance(b["earned"], bool)


# -----------------------------------------------------------------------------
# Full collect + route flow on a fresh user
# -----------------------------------------------------------------------------
_ASYNC_RECOGNIZE_SKIP = (
    "POST /api/recognize is now async (returns {job_id}, work happens in the "
    "background — poll GET /recognize/status/{job_id}; see routes/scan.py). "
    "This test predates that and expects a synchronous {record} response. "
    "Needs real polling logic + accepts a real AI cost/wait — deferred with "
    "the other AI-cost-touching tests rather than rebuilt inline here."
)


@pytest.fixture()
def fresh_flow(fresh_user_client, base_url, car_image_b64):
    """Set up a fresh user, recognize a car, collect it, and return context."""
    s = fresh_user_client
    # Recognize (creates uncollected record)
    rr = s.post(f"{base_url}/api/recognize",
                json={"image_base64": car_image_b64, "lat": 40.0, "lng": -74.0,
                      "location_precision": "precise"})
    assert rr.status_code == 200, f"/recognize: {rr.status_code} {rr.text}"
    body = rr.json()
    rec = body.get("record") or body
    record_id = rec.get("id")
    assert record_id, f"no record id in recognize response: {body}"
    return {"client": s, "record_id": record_id}


class TestCollectFlow:
    @pytest.mark.skip(reason=_ASYNC_RECOGNIZE_SKIP)
    def test_collect_returns_new_badges(self, fresh_flow, base_url):
        s = fresh_flow["client"]
        rid = fresh_flow["record_id"]

        r = s.post(f"{base_url}/api/garage/{rid}/collect", json={"owned": False})
        assert r.status_code == 200, r.text
        body = r.json()
        assert "record" in body and body["record"]["id"] == rid
        assert body["record"].get("collected") is True
        assert "new_badges" in body, "collect must return new_badges"
        assert isinstance(body["new_badges"], list)

        # First scan/first collected -> at least first_scan is expected
        new_ids = {b["id"] for b in body["new_badges"]}
        assert "first_scan" in new_ids, f"first_scan missing from new_badges: {new_ids}"


class TestRouteBadges:
    def test_create_route_awards_route_badges(self, fresh_user_client, base_url):
        s = fresh_user_client
        # ~15 km distance: two points ~0.135 deg latitude apart (approx 15km).
        payload = {
            "name": "TEST_route_badges",
            "description": "iter29 badge check",
            "points": [
                {"lat": 40.0000, "lng": -74.0000},
                {"lat": 40.1350, "lng": -74.0000},
            ],
            "duration_sec": 600,
            "source": "manual",
            "visibility": "public",
        }
        r = s.post(f"{base_url}/api/routes", json=payload)
        assert r.status_code == 200, r.text
        route = r.json()
        assert route.get("id"), f"no route id: {route}"
        assert route.get("distance_km", 0) >= 10, f"expected >=10km, got {route.get('distance_km')}"
        assert "new_badges" in route, "create_route must return new_badges"
        assert isinstance(route["new_badges"], list)

        new_ids = {b["id"] for b in route["new_badges"]}
        # Route + distance + manual-source badges must be freshly awarded on first route.
        for expected in ("first_route", "dist_10", "route_drawn"):
            assert expected in new_ids, f"missing {expected} in new_badges={new_ids}"

        # Cleanup + regression: delete route recomputes badges without crash
        dr = s.delete(f"{base_url}/api/routes/{route['id']}")
        assert dr.status_code == 200, dr.text
        assert dr.json().get("deleted") is True


class TestDeleteVehicleRecomputes:
    @pytest.mark.skip(reason=_ASYNC_RECOGNIZE_SKIP)
    def test_delete_vehicle_returns_deleted_true(self, fresh_user_client, base_url, car_image_b64):
        s = fresh_user_client
        rr = s.post(f"{base_url}/api/recognize",
                    json={"image_base64": car_image_b64})
        assert rr.status_code == 200, rr.text
        record_id = (rr.json().get("record") or rr.json())["id"]
        # Collect first so it's part of the garage
        cr = s.post(f"{base_url}/api/garage/{record_id}/collect", json={"owned": False})
        assert cr.status_code == 200, cr.text
        # Delete recomputes badges — should not crash
        dr = s.delete(f"{base_url}/api/garage/{record_id}")
        assert dr.status_code == 200, dr.text
        assert dr.json().get("deleted") is True


# -----------------------------------------------------------------------------
# Regression: existing endpoints still 200
# -----------------------------------------------------------------------------
class TestRegression:
    @pytest.mark.parametrize("path", [
        "/api/garage",
        "/api/garage/type-counts",
        "/api/feed",
        "/api/routes",
        "/api/routes/feed",
        "/api/community/stats",
        "/api/community/leaderboards",
    ])
    def test_endpoint_200(self, demo_client, base_url, path):
        r = demo_client.get(f"{base_url}{path}")
        assert r.status_code == 200, f"{path} -> {r.status_code} {r.text[:200]}"

    def test_profile_no_crash(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200
