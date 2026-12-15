"""Iter55 focused checks:
- GET /api/community/spotlight-flags returns {id: {rarest, top_liked}}
- GET /api/routes/trending returns {routes:[<=3], route}
"""
import os
import uuid
import pytest
import requests

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


@pytest.fixture(scope="module")
def demo_client():
    # Self-seeded: the global /api/feed this file exercises is empty for a
    # bare freshly-registered account (no public car_records anywhere from
    # this account), unlike the old always-populated demo@pixelgarage.app.
    email = f"spotlighttrend_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Spotlight Trending")
    s = login_session(email)
    seed_car_record(s.user_id, make="Porsche", model="911")
    yield s
    _run(_cleanup_user(email))


# --- /api/community/spotlight-flags -----------------------------------------
class TestSpotlightFlags:
    def test_shape_empty(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/community/spotlight-flags?ids=")
        assert r.status_code == 200
        assert r.json() == {}

    def test_shape_populated(self, demo_client):
        # gather some real vehicle ids from the feed
        feed = demo_client.get(f"{BASE_URL}/api/feed?limit=6").json()
        assert isinstance(feed, list) and len(feed) > 0, "feed empty — cannot test"
        ids = [x["id"] for x in feed[:5]]
        r = demo_client.get(
            f"{BASE_URL}/api/community/spotlight-flags?ids={','.join(ids)}"
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, dict)
        for i in ids:
            assert i in data, f"missing {i} in response"
            row = data[i]
            # iter56 added rarest_count, loved_rank, hearts to the row
            assert {"rarest", "top_liked"}.issubset(set(row.keys()))
            assert isinstance(row["rarest"], bool)
            assert isinstance(row["top_liked"], bool)

    def test_flags_match_rarest_and_loved(self, demo_client):
        """Sanity: at least one vehicle from /community/rarest and
        /community/top-hearts should be flagged True by spotlight-flags."""
        rare = demo_client.get(f"{BASE_URL}/api/community/rarest?limit=6").json() or []
        loved = demo_client.get(f"{BASE_URL}/api/community/top-hearts?limit=6").json() or []
        loved_vehicles = [x for x in loved if x.get("kind") == "vehicle"]
        ids = [x["id"] for x in rare[:3]] + [x["id"] for x in loved_vehicles[:3]]
        if not ids:
            pytest.skip("no rarest/loved data")
        r = demo_client.get(
            f"{BASE_URL}/api/community/spotlight-flags?ids={','.join(ids)}"
        )
        assert r.status_code == 200
        data = r.json()
        # At least one rarest flag true
        if rare:
            assert any(data.get(x["id"], {}).get("rarest") for x in rare[:3])
        if loved_vehicles:
            assert any(data.get(x["id"], {}).get("top_liked") for x in loved_vehicles[:3])

    def test_guest_readable(self, api):
        # optional_user-gated: anonymous callers get 200, not 401/403.
        r = api.get(f"{BASE_URL}/api/community/spotlight-flags?ids=x,y")
        assert r.status_code == 200


# --- /api/routes/trending ---------------------------------------------------
class TestRoutesTrending:
    def test_shape(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/routes/trending")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "routes" in data
        assert "route" in data
        assert isinstance(data["routes"], list)
        assert len(data["routes"]) <= 3
        if data["routes"]:
            assert data["route"] is not None
            assert data["route"]["id"] == data["routes"][0]["id"]
