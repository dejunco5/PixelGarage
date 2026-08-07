"""Tests for the autocomplete/suggest endpoints:
  GET /api/garage/suggest?q=...  (user-scoped substring suggestions)
  GET /api/feed/suggest?q=...    (global feed substring suggestions)

Also verifies /api/garage/suggest is not shadowed by /api/garage/{id}
and that empty q returns an empty list.

Most of these tests assert against a specific make/model mix (Porsche 911 +
Panamera, Audi, Boeing) that used to live permanently on the old seeded demo
account. The local `seeded_client` fixture below self-seeds the same mix on a
fresh throwaway account instead (conftest.py's `demo_client` is a truly empty
account now).
"""

import os
import uuid

import pytest

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


def _get(client, path, **params):
    return client.get(f"{BASE}/api{path}", params=params or None)


@pytest.fixture(scope="module")
def seeded_client():
    """One throwaway account, seeded once with the make/model mix these tests
    expect, reused across the module (also keeps registration count down —
    REGISTER_MAX_PER_IP is a real constraint when many tests each need auth)."""
    email = f"suggesttest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Suggest")
    s = login_session(email)
    seed_car_record(s.user_id, make="Porsche", model="911")
    seed_car_record(s.user_id, make="Porsche", model="Panamera")
    seed_car_record(s.user_id, make="Audi", model="A4")
    seed_car_record(s.user_id, make="Boeing", model="787", vehicle_type="Airplane")
    yield s
    _run(_cleanup_user(email))


# ------------------------------------------------------------------ garage suggest
class TestGarageSuggest:
    def test_partial_porsch_returns_porsche_suggestions(self, seeded_client):
        r = _get(seeded_client, "/garage/suggest", q="porsch")
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) > 0, "expected at least 'Porsche' plus model combos"
        # every suggestion should contain the substring 'porsch' (case-insensitive)
        for s in data:
            assert isinstance(s, str)
            assert "porsch" in s.lower(), f"suggestion missing substring: {s!r}"
        # 'Porsche' (bare make) should be first because make dedup + rank
        assert data[0].lower() == "porsche"
        # Should also include at least one 'Porsche <model>' combo
        combos = [s for s in data if " " in s and s.lower().startswith("porsche ")]
        assert len(combos) >= 1, f"expected at least one 'Porsche <model>' combo, got: {data}"

    def test_shorter_prefix_por_returns_porsche(self, seeded_client):
        r = _get(seeded_client, "/garage/suggest", q="por")
        assert r.status_code == 200
        data = r.json()
        assert any(s.lower() == "porsche" for s in data), f"'Porsche' missing from {data}"

    def test_empty_q_returns_empty_list(self, seeded_client):
        r = _get(seeded_client, "/garage/suggest", q="")
        assert r.status_code == 200
        assert r.json() == []

    def test_no_q_param_returns_empty_list(self, seeded_client):
        r = seeded_client.get(f"{BASE}/api/garage/suggest")
        assert r.status_code == 200
        assert r.json() == []

    def test_nomatch_returns_empty_list(self, seeded_client):
        r = _get(seeded_client, "/garage/suggest", q="zzznotarealthing")
        assert r.status_code == 200
        assert r.json() == []

    def test_case_insensitive(self, seeded_client):
        low = _get(seeded_client, "/garage/suggest", q="porsch").json()
        up = _get(seeded_client, "/garage/suggest", q="PORSCH").json()
        mixed = _get(seeded_client, "/garage/suggest", q="PoRsCh").json()
        # order among equal-count items may vary; compare as sets
        assert set(low) == set(up) == set(mixed), (
            f"case sensitivity mismatch: {low} vs {up} vs {mixed}"
        )
        assert len(low) == len(up) == len(mixed)

    def test_suggest_is_not_shadowed_by_record_route(self, seeded_client):
        """Ensure /api/garage/suggest hits the suggest route, not /garage/{record_id}."""
        r = _get(seeded_client, "/garage/suggest", q="por")
        assert r.status_code == 200
        # If it were shadowed by /garage/{id}, we'd get 404 "Record not found"
        # or the response would be a single record object, not a list.
        assert isinstance(r.json(), list)

    def test_suggest_requires_auth(self, api):
        r = api.get(f"{BASE}/api/garage/suggest?q=porsche")
        assert r.status_code == 401

    def test_user_scoped_fresh_user_has_no_suggestions(self, fresh_user_client):
        """A brand-new user with an empty garage should get no suggestions."""
        r = _get(fresh_user_client, "/garage/suggest", q="porsch")
        assert r.status_code == 200
        assert r.json() == [], "fresh user should not see demo user's suggestions"

    def test_audi_partial_returns_audi(self, seeded_client):
        r = _get(seeded_client, "/garage/suggest", q="aud")
        assert r.status_code == 200
        data = r.json()
        assert any(s.lower() == "audi" for s in data), f"'Audi' missing: {data}"

    def test_boeing_partial_returns_boeing(self, seeded_client):
        r = _get(seeded_client, "/garage/suggest", q="boe")
        assert r.status_code == 200
        data = r.json()
        assert any(s.lower() == "boeing" for s in data), f"'Boeing' missing: {data}"

    def test_model_fragment_matches(self, seeded_client):
        """Typing part of a model ('panamera') should return a Porsche combo."""
        r = _get(seeded_client, "/garage/suggest", q="panamer")
        assert r.status_code == 200
        data = r.json()
        assert len(data) > 0
        assert any("panamera" in s.lower() for s in data), f"panamera combo missing: {data}"


# ------------------------------------------------------------------ feed suggest
class TestFeedSuggest:
    def test_por_returns_porsche_suggestions_from_feed(self, seeded_client):
        r = _get(seeded_client, "/feed/suggest", q="por")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert any(s.lower() == "porsche" for s in data), f"'Porsche' missing: {data}"
        for s in data:
            assert "por" in s.lower()

    def test_empty_q_returns_empty_list(self, seeded_client):
        r = _get(seeded_client, "/feed/suggest", q="")
        assert r.status_code == 200
        assert r.json() == []

    def test_nomatch_returns_empty_list(self, seeded_client):
        r = _get(seeded_client, "/feed/suggest", q="zzznotarealthing")
        assert r.status_code == 200
        assert r.json() == []

    def test_suggest_is_guest_readable(self, api):
        """/api/feed/suggest is global community data — guest-readable by
        design, unlike /api/garage/suggest (owner-scoped)."""
        r = api.get(f"{BASE}/api/feed/suggest?q=por")
        assert r.status_code == 200

    def test_case_insensitive(self, seeded_client):
        low = _get(seeded_client, "/feed/suggest", q="por").json()
        up = _get(seeded_client, "/feed/suggest", q="POR").json()
        # order among equal-count items may vary; compare as sets
        assert set(low) == set(up)


# ------------------------------------------------------------------ integration: suggest picked term => $text search hits
class TestSuggestFeedsSearch:
    def test_picking_porsche_suggestion_returns_results_in_garage(self, seeded_client):
        # 1) Get suggestions for partial 'porsch'
        sug = _get(seeded_client, "/garage/suggest", q="porsch").json()
        assert sug, "expected suggestions"
        picked = sug[0]  # 'Porsche'
        # 2) Use the picked term against the $text-backed search
        r = _get(seeded_client, "/garage", q=picked, limit=50)
        assert r.status_code == 200
        docs = r.json()
        assert len(docs) > 0
        # every doc must actually match the picked make
        for d in docs:
            hay = " ".join(str(d.get(k, "")) for k in ("make", "model")).lower()
            assert picked.lower() in hay, f"row {d} does not match {picked}"

    def test_picking_feed_suggestion_returns_results(self, seeded_client):
        sug = _get(seeded_client, "/feed/suggest", q="por").json()
        assert sug
        picked = sug[0]
        r = _get(seeded_client, "/feed", q=picked, limit=50)
        assert r.status_code == 200
        docs = r.json()
        assert len(docs) > 0
        for d in docs:
            hay = " ".join(str(d.get(k, "")) for k in ("make", "model")).lower()
            assert picked.lower() in hay


# ------------------------------------------------------------------ regression: unrelated endpoints
class TestRegressionUnaffected:
    def test_root(self, api):
        r = api.get(f"{BASE}/api/")
        assert r.status_code == 200

    def test_badges_still_12(self, seeded_client):
        r = _get(seeded_client, "/badges")
        assert r.status_code == 200
        assert len(r.json()) >= 12

    def test_routes_still_ok(self, seeded_client):
        r = _get(seeded_client, "/routes")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_text_search_still_works(self, seeded_client):
        for term, must_have in [("porsche", "porsche"), ("audi", "audi"), ("boeing", "boeing")]:
            r = _get(seeded_client, "/garage", q=term, limit=50)
            assert r.status_code == 200
            docs = r.json()
            assert len(docs) > 0, f"expected {term} results"
            for d in docs:
                hay = " ".join(str(d.get(k, "")) for k in ("make", "model")).lower()
                assert must_have in hay

    def test_text_search_no_match(self, seeded_client):
        r = _get(seeded_client, "/garage", q="zzznotarealthing")
        assert r.status_code == 200
        assert r.json() == []
