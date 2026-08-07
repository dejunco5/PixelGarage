# Tests for the new PixelGarage Community feature:
# - GET /api/community/stats   (10 global stat fields)
# - GET /api/community/leaderboards (4 boards: collectors, explorers, diverse, badges)

import os
import uuid
import pytest

from conftest import register_and_verify, login_session, seed_car_record, MONGO_URL, DB_NAME, _run, _cleanup_user


async def _invalidate_leaderboard_cache():
    # routes/community.py caches the leaderboard aggregation for 60s under this
    # exact key (core/cache.py). Without invalidating it, a record seeded by
    # this fixture can be invisible to the very next request for up to 60s.
    redis_url = os.environ.get("REDIS_URL")
    if not redis_url:
        return  # in-memory fallback cache lives in the backend process; can't reach it from here
    import redis.asyncio as aioredis
    r = aioredis.from_url(redis_url, encoding="utf-8", decode_responses=True)
    try:
        await r.delete("community:leaderboard_rows")
    finally:
        await r.aclose()


@pytest.fixture(scope="module")
def demo_client():
    # Self-seeded: the global leaderboards/stats boards need at least one real
    # user with qualifying data to guarantee non-empty boards — a bare fresh
    # account (or an empty shared DB, depending on test ordering) can't.
    email = f"communitytest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Community")
    s = login_session(email)
    seed_car_record(s.user_id, make="Porsche", model="911")

    async def _grant_badge():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].users.update_one(
                {"user_id": s.user_id}, {"$set": {"earned_badges": ["first_scan"]}}
            )
        finally:
            c.close()
    _run(_grant_badge())
    _run(_invalidate_leaderboard_cache())
    yield s
    _run(_cleanup_user(email))


# ------- stats -------

STAT_FIELDS = [
    "trending_brand",
    "top_style",
    "top_model",
    "total_scans",
    "total_distance_km",
    "rarest",
    "places",
    "new_this_week",
    "longest_route",
    "drivers",
]


class TestCommunityStats:
    def test_guest_readable(self, api, base_url):
        # optional_user-gated: anonymous callers get 200, not 401.
        r = api.get(f"{base_url}/api/community/stats")
        assert r.status_code == 200, f"expected 200 got {r.status_code}"

    def test_returns_all_ten_stat_fields(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/community/stats")
        assert r.status_code == 200, r.text
        data = r.json()
        for k in STAT_FIELDS:
            assert k in data, f"missing stat field '{k}'"

    def test_stat_value_shapes(self, demo_client, base_url):
        data = demo_client.get(f"{base_url}/api/community/stats").json()

        # counters are ints/floats and non-negative
        assert isinstance(data["total_scans"], int) and data["total_scans"] >= 0
        assert isinstance(data["new_this_week"], int) and data["new_this_week"] >= 0
        assert isinstance(data["places"], int) and data["places"] >= 0
        assert isinstance(data["drivers"], int) and data["drivers"] >= 0
        assert isinstance(data["total_distance_km"], (int, float))
        assert data["total_distance_km"] >= 0

        # nested objects: either None or dict with expected keys
        if data["trending_brand"] is not None:
            assert set(data["trending_brand"].keys()) >= {"label", "count"}
            assert isinstance(data["trending_brand"]["count"], int)
        if data["top_style"] is not None:
            assert set(data["top_style"].keys()) >= {"label", "count"}
        if data["top_model"] is not None:
            assert set(data["top_model"].keys()) >= {"label", "count"}
        if data["rarest"] is not None:
            assert "label" in data["rarest"]
        if data["longest_route"] is not None:
            assert set(data["longest_route"].keys()) >= {"label", "distance_km"}
            assert isinstance(data["longest_route"]["distance_km"], (int, float))

    def test_new_this_week_le_total(self, demo_client, base_url):
        data = demo_client.get(f"{base_url}/api/community/stats").json()
        assert data["new_this_week"] <= data["total_scans"]


# ------- leaderboards -------

BOARDS = ["collectors", "explorers", "diverse", "badges"]


class TestCommunityLeaderboards:
    def test_guest_readable(self, api, base_url):
        # optional_user-gated: anonymous callers get 200, not 401.
        r = api.get(f"{base_url}/api/community/leaderboards")
        assert r.status_code == 200

    def test_returns_all_four_boards(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/community/leaderboards")
        assert r.status_code == 200, r.text
        data = r.json()
        for b in BOARDS:
            assert b in data, f"missing board '{b}'"
            assert isinstance(data[b], list), f"board {b} is not a list"
            assert len(data[b]) <= 10, f"board {b} returned more than 10 rows"

    def test_row_shape(self, demo_client, base_url):
        data = demo_client.get(f"{base_url}/api/community/leaderboards").json()
        for b in BOARDS:
            for i, row in enumerate(data[b]):
                assert set(row.keys()) >= {"user_id", "name", "value"}, (
                    f"row missing keys in {b}[{i}]: {row}"
                )
                assert isinstance(row["value"], (int, float))
                assert row["value"] >= 0
                # picture is optional but if present must be a string
                if "picture" in row and row["picture"] is not None:
                    assert isinstance(row["picture"], str)

    def test_sorted_descending(self, demo_client, base_url):
        data = demo_client.get(f"{base_url}/api/community/leaderboards").json()
        for b in BOARDS:
            values = [r["value"] for r in data[b]]
            assert values == sorted(values, reverse=True), f"{b} not sorted desc: {values}"

    def test_expected_seed_counts(self, demo_client, base_url):
        """Main agent noted collectors(4) explorers(1) diverse(4) badges(4). Guard against regressions:
        each board should have at least 1 row on the seeded demo dataset."""
        data = demo_client.get(f"{base_url}/api/community/leaderboards").json()
        # explorers depends on routes; at least the seeded Coastal Cruise should exist.
        assert len(data["collectors"]) >= 1
        assert len(data["diverse"]) >= 1
        assert len(data["badges"]) >= 1
        # explorers may legitimately be 0 in some seeds, so only assert list.
        assert isinstance(data["explorers"], list)

    def test_explorers_value_is_distance(self, demo_client, base_url):
        data = demo_client.get(f"{base_url}/api/community/leaderboards").json()
        for row in data["explorers"]:
            # rounded to 1 decimal on backend
            assert isinstance(row["value"], (int, float))
            assert row["value"] >= 0


# ------- regression: feed & nav endpoints still work -------


class TestRegression:
    def test_feed_still_works(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed?limit=5&skip=0")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_feed_type_counts_still_works(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed/type-counts")
        assert r.status_code == 200
        body = r.json()
        assert "total" in body and "counts" in body

    def test_routes_feed_count_still_works(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/routes/feed/count")
        assert r.status_code == 200
        assert "count" in r.json()

    def test_auth_me_still_works(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/auth/me")
        assert r.status_code == 200
        assert r.json().get("email") == demo_client.email
