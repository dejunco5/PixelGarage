# Tests for the two new PixelGarage additions:
# (A) GET /api/community/leaderboards -> `me` object with rank/value per board
# (B) GET /api/routes/for-vehicle/{vehicle_id} -> user's routes attached to a vehicle

import pytest

PORSCHE_ID = "d7f3a41b-ff16-41e8-814f-96cec19896df"
BOARDS = ["collectors", "explorers", "diverse", "badges"]


class TestLeaderboardsMe:
    def test_me_object_present_with_all_boards(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/community/leaderboards")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "me" in data, "response missing top-level 'me'"
        me = data["me"]
        for b in BOARDS:
            assert b in me, f"me missing board '{b}'"
            v = me[b]
            assert v is None or (isinstance(v, dict) and set(v.keys()) >= {"rank", "value"})

    def test_demo_is_top_collector(self, demo_client, base_url):
        """Main agent stated demo is #1 collector on the seeded DB."""
        data = demo_client.get(f"{base_url}/api/community/leaderboards").json()
        collectors_me = data["me"]["collectors"]
        assert collectors_me is not None, "demo should have a collectors standing"
        assert collectors_me["rank"] == 1, f"expected rank 1, got {collectors_me}"
        assert isinstance(collectors_me["value"], int)
        assert collectors_me["value"] > 0

    def test_me_matches_top_row_when_in_top_10(self, demo_client, base_url):
        """If me.rank <= 10 then a row for the current user must exist in the visible board
        with the same value."""
        data = demo_client.get(f"{base_url}/api/community/leaderboards").json()
        me_res = demo_client.get(f"{base_url}/api/auth/me").json()
        uid = me_res["user_id"]
        for b in BOARDS:
            me = data["me"][b]
            if me is None:
                continue
            if me["rank"] <= 10:
                match = [r for r in data[b] if r["user_id"] == uid]
                assert match, f"me claims rank {me['rank']} on {b} but no matching row in top-10"
                assert match[0]["value"] == me["value"], (
                    f"me.value {me['value']} != row.value {match[0]['value']} on {b}"
                )

    def test_fresh_user_me_is_null_everywhere(self, fresh_user_client, base_url):
        """A brand-new user has no scans/routes/badges -> me.<board> should be null."""
        data = fresh_user_client.get(f"{base_url}/api/community/leaderboards").json()
        for b in BOARDS:
            assert data["me"][b] is None, f"expected null me for fresh user on {b}, got {data['me'][b]}"


class TestRoutesForVehicle:
    def test_requires_auth(self, api, base_url):
        r = api.get(f"{base_url}/api/routes/for-vehicle/{PORSCHE_ID}")
        assert r.status_code == 401

    def test_porsche_has_coastal_cruise(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/routes/for-vehicle/{PORSCHE_ID}")
        assert r.status_code == 200, r.text
        rows = r.json()
        assert isinstance(rows, list)
        assert len(rows) >= 1, "expected Coastal Cruise attached to Porsche"
        names = [x.get("name") for x in rows]
        assert "Coastal Cruise" in names, f"expected 'Coastal Cruise' in {names}"
        # shape assertions on the matching row
        route = next(x for x in rows if x.get("name") == "Coastal Cruise")
        assert "id" in route
        assert "distance_km" in route and isinstance(route["distance_km"], (int, float))
        assert "path" in route  # downsampled path
        assert route.get("vehicle", {}).get("id") == PORSCHE_ID
        assert "_id" not in route  # mongodb _id must be excluded

    def test_vehicle_with_no_routes_returns_empty(self, demo_client, base_url):
        # a random non-existent vehicle id -> empty list, still 200
        r = demo_client.get(f"{base_url}/api/routes/for-vehicle/nonexistent-vehicle-xyz")
        assert r.status_code == 200
        assert r.json() == []

    def test_endpoint_is_user_scoped(self, fresh_user_client, base_url):
        """A fresh user must not see the demo user's Coastal Cruise even for the same vehicle id."""
        r = fresh_user_client.get(f"{base_url}/api/routes/for-vehicle/{PORSCHE_ID}")
        assert r.status_code == 200
        assert r.json() == [], "endpoint leaked another user's routes"

    def test_route_still_fetchable_by_id(self, demo_client, base_url):
        """Regression: /api/routes/{route_id} must still work after adding /routes/for-vehicle/{...}."""
        rows = demo_client.get(f"{base_url}/api/routes/for-vehicle/{PORSCHE_ID}").json()
        assert rows
        rid = rows[0]["id"]
        r = demo_client.get(f"{base_url}/api/routes/{rid}")
        assert r.status_code == 200
        assert r.json()["id"] == rid
