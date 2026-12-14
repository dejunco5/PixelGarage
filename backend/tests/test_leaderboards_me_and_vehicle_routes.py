# Tests for the two new PixelGarage additions:
# (A) GET /api/community/leaderboards -> `me` object with rank/value per board
# (B) GET /api/routes/for-vehicle/{vehicle_id} -> user's routes attached to a vehicle
#
# Uses a self-seeded throwaway account (module-scoped `demo_client`) instead of
# the old permanently-seeded demo@pixelgarage.app account — including a car
# record with a fixed id and a route linked to it ("Coastal Cruise"), which
# used to be part of that account's permanent seed data.

import os
import uuid
import pytest
import requests

from conftest import register_and_verify, login_session, seed_car_record, MONGO_URL, DB_NAME, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
BOARDS = ["collectors", "explorers", "diverse", "badges"]


@pytest.fixture(scope="class")
def demo_client(base_url):
    # class-scoped (not module) + a freshly-generated vehicle id per instance —
    # TestLeaderboardsMe and TestRoutesForVehicle each get their own isolated
    # account/seed rather than sharing one, and a fixed shared PORSCHE_ID would
    # risk a duplicate-key collision across the two classes' car_records.
    porsche_id = str(uuid.uuid4())
    email = f"leaderboardtest_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Leaderboards")
    s = login_session(email)
    s.porsche_id = porsche_id  # type: ignore[attr-defined]
    seed_car_record(s.user_id, id=porsche_id, make="Porsche", model="911")

    # Create the route through the real endpoint (correct shape/distance_km),
    # then attach it to the vehicle directly (there's no public API to link an
    # existing route to a vehicle after the fact).
    r = s.post(f"{BASE_URL}/api/routes", json={
        "name": "Coastal Cruise",
        "description": "TEST route for vehicle-linkage coverage",
        "points": [{"lat": 36.60, "lng": -121.90}, {"lat": 36.62, "lng": -121.92}],
        "source": "manual",
        "visibility": "private",
    })
    assert r.status_code == 200, r.text
    route_id = r.json()["id"]

    async def _attach_vehicle():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].routes.update_one(
                {"id": route_id}, {"$set": {"vehicle": {"id": porsche_id, "make": "Porsche", "model": "911"}}}
            )
        finally:
            c.close()
    _run(_attach_vehicle())

    yield s
    _run(_cleanup_user(email))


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

    def test_demo_has_collector_standing(self, community_collector, base_url):
        """Regression guard for the rank/value mechanism itself. NOT asserting
        rank==1 anymore — that was only ever true against a static, single-
        tenant seeded DB; this suite now shares the DB with every other test's
        own throwaway accounts, so "must be #1 globally" is not a meaningful
        invariant."""
        # A self-seeded collector (conftest community_baseline): boards are cached for 60s
        # (Phase 4 stale-while-revalidate), so the account must exist before the first board build.
        data = community_collector.get(f"{base_url}/api/community/leaderboards").json()
        collectors_me = data["me"]["collectors"]
        assert collectors_me is not None, "demo should have a collectors standing"
        assert isinstance(collectors_me["rank"], int) and collectors_me["rank"] >= 1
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
            # Boards list the top 5 (routes/community.py `ranked[:5]`); ranks inside the shown rows must match.
            if me["rank"] <= len(data[b]):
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
    def test_guest_sees_no_routes(self, demo_client, api, base_url):
        """optional_user-gated (guest-readable) — an anonymous caller gets an
        empty (owner-scoped-to-nobody) list, not a 401."""
        r = api.get(f"{base_url}/api/routes/for-vehicle/{demo_client.porsche_id}")
        assert r.status_code == 200
        assert r.json() == []

    def test_porsche_has_coastal_cruise(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/routes/for-vehicle/{demo_client.porsche_id}")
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
        assert route.get("vehicle", {}).get("id") == demo_client.porsche_id
        assert "_id" not in route  # mongodb _id must be excluded

    def test_vehicle_with_no_routes_returns_empty(self, demo_client, base_url):
        # a random non-existent vehicle id -> empty list, still 200
        r = demo_client.get(f"{base_url}/api/routes/for-vehicle/nonexistent-vehicle-xyz")
        assert r.status_code == 200
        assert r.json() == []

    def test_endpoint_is_user_scoped(self, demo_client, fresh_user_client, base_url):
        """A fresh user must not see the demo user's Coastal Cruise even for the same vehicle id."""
        r = fresh_user_client.get(f"{base_url}/api/routes/for-vehicle/{demo_client.porsche_id}")
        assert r.status_code == 200
        assert r.json() == [], "endpoint leaked another user's routes"

    def test_route_still_fetchable_by_id(self, demo_client, base_url):
        """Regression: /api/routes/{route_id} must still work after adding /routes/for-vehicle/{...}."""
        rows = demo_client.get(f"{base_url}/api/routes/for-vehicle/{demo_client.porsche_id}").json()
        assert rows
        rid = rows[0]["id"]
        r = demo_client.get(f"{base_url}/api/routes/{rid}")
        assert r.status_code == 200
        assert r.json()["id"] == rid
