"""Iter56 focused checks:
- GET /api/community/spotlight-flags now returns per-id
  {rarest, rarest_rank, top_liked, loved_rank, hearts}.
- rarest_rank is int (1..5) for flagged rarest items; None for non-rarest.
- loved_rank / hearts are int for flagged top_liked; None for non-liked.
"""
import os
import uuid
import pytest
import requests

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


@pytest.fixture(scope="module")
def demo_client():
    # Self-seeded: see test_iter55_spotlight_and_trending.py for why the
    # global /api/feed needs a seeded record for a fresh throwaway account.
    email = f"spotlightpills_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Spotlight Pills")
    s = login_session(email)
    seed_car_record(s.user_id, make="Porsche", model="911")
    yield s
    _run(_cleanup_user(email))


class TestSpotlightFlagsNewSchema:
    def test_empty_ids(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/community/spotlight-flags?ids=")
        assert r.status_code == 200
        assert r.json() == {}

    def test_new_keys_present(self, demo_client):
        feed = demo_client.get(f"{BASE_URL}/api/feed?limit=6").json()
        assert isinstance(feed, list) and len(feed) > 0
        ids = [x["id"] for x in feed[:5]]
        r = demo_client.get(
            f"{BASE_URL}/api/community/spotlight-flags?ids={','.join(ids)}"
        )
        assert r.status_code == 200, r.text
        data = r.json()
        # "rarity" (a per-vehicle rarity tier) was added after this test was
        # written — see routes/community.py::spotlight_flags.
        # rarest_count -> rarest_rank (CHANGELOG: "/community/spotlight-flags now returns rarest + rarest_rank").
        expected_keys = {"rarest", "rarest_rank", "top_liked", "loved_rank", "hearts", "rarity"}
        for i in ids:
            assert i in data
            row = data[i]
            assert set(row.keys()) == expected_keys, f"got keys {set(row.keys())}"
            assert isinstance(row["rarest"], bool)
            assert isinstance(row["top_liked"], bool)

    def test_rarest_row_has_count(self, demo_client):
        rare = demo_client.get(f"{BASE_URL}/api/community/rarest?limit=6").json() or []
        if not rare:
            pytest.skip("no rarest data")
        ids = [x["id"] for x in rare[:3]]
        r = demo_client.get(
            f"{BASE_URL}/api/community/spotlight-flags?ids={','.join(ids)}"
        )
        assert r.status_code == 200
        data = r.json()
        # At least one flagged rarest with a numeric count
        flagged = [data[i] for i in ids if data[i]["rarest"]]
        assert flagged, "expected at least one rarest to be flagged"
        for row in flagged:
            assert isinstance(row["rarest_rank"], int)
            assert row["rarest_rank"] >= 1

    def test_loved_row_has_rank_and_hearts(self, demo_client):
        loved = demo_client.get(f"{BASE_URL}/api/community/top-hearts?limit=6").json() or []
        vehicles = [x for x in loved if x.get("kind") == "vehicle"]
        if not vehicles:
            pytest.skip("no loved vehicles")
        ids = [x["id"] for x in vehicles[:3]]
        r = demo_client.get(
            f"{BASE_URL}/api/community/spotlight-flags?ids={','.join(ids)}"
        )
        assert r.status_code == 200
        data = r.json()
        flagged = [data[i] for i in ids if data[i]["top_liked"]]
        assert flagged, "expected at least one loved vehicle to be flagged"
        for row in flagged:
            assert isinstance(row["loved_rank"], int) and row["loved_rank"] >= 1
            assert isinstance(row["hearts"], int) and row["hearts"] >= 1

    def test_non_spotlight_ids_have_none(self, demo_client):
        # Fabricated ids should return all-False + None counts
        r = demo_client.get(
            f"{BASE_URL}/api/community/spotlight-flags?ids=nope-abc,nope-def"
        )
        assert r.status_code == 200
        data = r.json()
        for i in ("nope-abc", "nope-def"):
            row = data[i]
            assert row["rarest"] is False
            assert row["top_liked"] is False
            assert row["rarest_rank"] is None
            assert row["loved_rank"] is None
            assert row["hearts"] is None

    def test_guest_readable(self, api):
        # optional_user-gated: anonymous callers get 200, not 401/403.
        r = api.get(f"{BASE_URL}/api/community/spotlight-flags?ids=x,y")
        assert r.status_code == 200
