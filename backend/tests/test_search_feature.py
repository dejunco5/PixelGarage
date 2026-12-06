"""Tests for the search/q feature on /api/garage, /api/garage/type-counts, and /api/feed.

Also runs a regression pass on the previously working endpoints:
  /api/, /api/badges (12), /api/auth/me, /api/profile, /api/routes, /api/routes/feed
"""

import os
import uuid
import pytest

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


@pytest.fixture(scope="module")
def demo_client():
    # Self-seeded: this file's search/type-counts assertions need a known
    # Porsche (Car) and Boeing (Airplane) in the garage — the old always-seeded
    # demo@pixelgarage.app account had these; a bare fresh account has neither.
    email = f"searchtest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Search")
    s = login_session(email)
    seed_car_record(s.user_id, make="Porsche", model="911", vehicle_type="Car")
    seed_car_record(s.user_id, make="Boeing", model="747", vehicle_type="Airplane")
    yield s
    _run(_cleanup_user(email))


# ------------------------------------------------------------------ helpers
def _get(client, path, **params):
    return client.get(f"{BASE}/api{path}", params=params or None)


# ------------------------------------------------------------------ garage search
class TestGarageSearch:
    def test_search_porsche_matches_all_porsches(self, demo_client):
        r = _get(demo_client, "/garage", q="porsche", limit=50)
        assert r.status_code == 200
        docs = r.json()
        assert len(docs) > 0, "demo garage must have Porsche records"
        # every returned doc must actually match 'porsche' (case-insensitive) somewhere
        for d in docs:
            hay = " ".join(str(d.get(k, "")) for k in ("make", "model", "year", "color", "body_type")).lower()
            assert "porsche" in hay, f"row without porsche: {d}"

    def test_search_is_case_insensitive(self, demo_client):
        lo = _get(demo_client, "/garage", q="porsche", limit=50).json()
        up = _get(demo_client, "/garage", q="PORSCHE", limit=50).json()
        mixed = _get(demo_client, "/garage", q="PoRsChE", limit=50).json()
        assert len(lo) == len(up) == len(mixed)

    def test_search_no_match_returns_empty(self, demo_client):
        r = _get(demo_client, "/garage", q="zzz-no-such-vehicle-xyz")
        assert r.status_code == 200
        assert r.json() == []

    def test_search_and_type_filter_combine(self, demo_client):
        # q=boeing AND type=Airplane => at most only the Boeing airplane
        r = _get(demo_client, "/garage", q="boeing", type="Airplane", limit=50)
        assert r.status_code == 200
        docs = r.json()
        assert len(docs) >= 1
        for d in docs:
            assert d.get("vehicle_type") == "Airplane"
            hay = " ".join(str(d.get(k, "")) for k in ("make", "model")).lower()
            assert "boeing" in hay

    def test_search_and_wrong_type_returns_empty(self, demo_client):
        # boeing exists only as an Airplane; filtering by Car should yield nothing
        r = _get(demo_client, "/garage", q="boeing", type="Car", limit=50)
        assert r.status_code == 200
        assert r.json() == []

    def test_search_scoped_to_current_user(self, fresh_user_client):
        # a brand-new user's garage is empty regardless of search term
        r = _get(fresh_user_client, "/garage", q="porsche")
        assert r.status_code == 200
        assert r.json() == []

    def test_pagination_with_search(self, demo_client):
        # limit=2 must return at most 2 rows (still Porsche)
        r = _get(demo_client, "/garage", q="porsche", limit=2)
        assert r.status_code == 200
        docs = r.json()
        assert len(docs) <= 2

    def test_limit_capped_at_50(self, demo_client):
        # limit=999 must be silently clamped to 50 (still 200)
        r = _get(demo_client, "/garage", q="", limit=999)
        assert r.status_code == 200
        assert len(r.json()) <= 50

    def test_sort_make_case_insensitive_with_search(self, demo_client):
        r = _get(demo_client, "/garage", q="", sort="make", limit=50)
        assert r.status_code == 200
        makes = [d.get("make", "").lower() for d in r.json()]
        assert makes == sorted(makes), "make sort should be case-insensitive A→Z"


# ------------------------------------------------------------------ type-counts search
class TestGarageTypeCountsSearch:
    def test_type_counts_no_q_equals_grand_total(self, demo_client):
        r = _get(demo_client, "/garage/type-counts", q="")
        assert r.status_code == 200
        body = r.json()
        assert "total" in body and "counts" in body
        assert body["total"] == sum(body["counts"].values())
        assert body["total"] >= 1

    def test_type_counts_porsche_only_car_bucket(self, demo_client):
        r = _get(demo_client, "/garage/type-counts", q="porsche")
        assert r.status_code == 200
        body = r.json()
        # all porsches in the seed garage are cars
        assert body["total"] == sum(body["counts"].values())
        assert set(body["counts"].keys()) == {"Car"}, body
        # sanity: matches the same count returned by /garage?q=porsche
        garage_docs = _get(demo_client, "/garage", q="porsche", limit=50).json()
        assert body["total"] == len(garage_docs)

    def test_type_counts_boeing_only_airplane_bucket(self, demo_client):
        r = _get(demo_client, "/garage/type-counts", q="boeing")
        assert r.status_code == 200
        body = r.json()
        assert set(body["counts"].keys()) == {"Airplane"}, body
        assert body["total"] == body["counts"]["Airplane"]

    def test_type_counts_no_match(self, demo_client):
        r = _get(demo_client, "/garage/type-counts", q="zzz-nope")
        assert r.status_code == 200
        assert r.json() == {"total": 0, "counts": {}}


# ------------------------------------------------------------------ feed search
class TestFeedSearch:
    def test_feed_no_q_returns_full_feed(self, demo_client):
        r = _get(demo_client, "/feed", limit=50)
        assert r.status_code == 200
        assert isinstance(r.json(), list)
        assert len(r.json()) >= 1

    def test_feed_search_porsche(self, demo_client):
        r = _get(demo_client, "/feed", q="porsche", limit=50)
        assert r.status_code == 200
        docs = r.json()
        assert len(docs) >= 1
        for d in docs:
            hay = " ".join(str(d.get(k, "")) for k in ("make", "model", "year", "color", "user_name")).lower()
            assert "porsche" in hay, f"non-matching feed item: {d}"

    def test_feed_search_no_match(self, demo_client):
        r = _get(demo_client, "/feed", q="zzz-no-such-vehicle-xyz")
        assert r.status_code == 200
        assert r.json() == []

    def test_feed_search_case_insensitive(self, demo_client):
        a = _get(demo_client, "/feed", q="porsche", limit=50).json()
        b = _get(demo_client, "/feed", q="PORSCHE", limit=50).json()
        assert len(a) == len(b)


# ------------------------------------------------------------------ regressions
class TestExistingEndpointRegressions:
    def test_root(self, demo_client):
        r = _get(demo_client, "/")
        assert r.status_code == 200

    def test_badges_12(self, demo_client):
        r = _get(demo_client, "/badges")
        assert r.status_code == 200
        assert len(r.json()) >= 12

    def test_auth_me(self, demo_client):
        r = _get(demo_client, "/auth/me")
        assert r.status_code == 200
        me = r.json()
        assert me.get("email") == demo_client.email

    def test_profile(self, demo_client):
        r = _get(demo_client, "/profile")
        assert r.status_code == 200
        body = r.json()
        # profile is {user, stats, badges}
        assert "user" in body and body["user"].get("email") == demo_client.email
        assert "stats" in body

    def test_routes_mine(self, demo_client):
        r = _get(demo_client, "/routes")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_routes_feed(self, demo_client):
        r = _get(demo_client, "/routes/feed")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_unauth_search_rejected(self, api):
        # /garage requires auth even with a q
        r = api.get(f"{BASE}/api/garage", params={"q": "porsche"})
        assert r.status_code == 401
