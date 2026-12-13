"""Iteration 28 — Community 'Rarest Finds' switched from count-based to AI
rarity_score-based ranking.

Scope:
- GET /api/community/rarest returns at most 5 rows, each with
  {id, make, model, year, sprite_image, rarity:{tier,score,reason}} and NO 'count'.
  Ordering is rarity.score DESC (ties → created_at DESC). Toys, fictional + unrated excluded.
- GET /api/community/spotlight-flags returns per-vehicle
  {rarest, rarest_rank, top_liked, loved_rank, hearts, rarity}; no 'rarest_count'.
- GET /api/community/standings/{id}.spotlights.rarest rows carry {rarity, rank},
  NOT count.
- Regression: /api/community/leaderboards + /api/community/stats still render.
"""
import os
import time
import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"
EMAIL = "mobiletester@example.com"
PASSWORD = "Mobile1234!"

VALID_TIERS = {"common", "uncommon", "rare", "epic", "legendary", "mythic"}


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=15)
    if r.status_code != 200:
        pytest.skip(f"Login failed: {r.status_code} {r.text[:200]}")
    # set csrf header for subsequent writes (not strictly required for GETs)
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    return s


# ---------- /api/community/rarest ----------

class TestCommunityRarest:
    def test_returns_list_of_up_to_5(self, session):
        r = session.get(f"{API}/community/rarest", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) <= 5, f"Expected <=5 rows, got {len(data)}"

    def test_rows_have_expected_shape_and_no_count(self, session):
        r = session.get(f"{API}/community/rarest", timeout=15)
        data = r.json()
        if not data:
            pytest.skip("No rated public vehicles in the community right now.")
        for row in data:
            # Required keys
            for k in ("id", "make", "model", "year", "sprite_image", "rarity"):
                assert k in row, f"Missing '{k}' in rarest row: {row}"
            # 'count' MUST be gone (that was the old count-based schema)
            assert "count" not in row, f"Unexpected 'count' key present: {row}"
            # Rarity block shape
            rar = row["rarity"]
            assert isinstance(rar, dict), f"rarity not a dict: {rar}"
            for k in ("tier", "score", "reason"):
                assert k in rar, f"Missing rarity.{k}: {rar}"
            assert rar["tier"] in VALID_TIERS, f"Unknown rarity tier: {rar['tier']}"
            assert isinstance(rar["score"], (int, float))
            assert 0 <= rar["score"] <= 100

    def test_rows_ordered_by_rarity_score_desc(self, session):
        r = session.get(f"{API}/community/rarest", timeout=15)
        data = r.json()
        if len(data) < 2:
            pytest.skip("Need >=2 rows to verify ordering.")
        scores = [row["rarity"]["score"] for row in data]
        assert scores == sorted(scores, reverse=True), (
            f"Rows not sorted by rarity.score DESC: {scores}"
        )

    def test_limit_param_caps_rows(self, session):
        # Server internally clamps to max 12 but default/explicit=5 should cap to 5.
        r = session.get(f"{API}/community/rarest?limit=5", timeout=15)
        assert r.status_code == 200
        assert len(r.json()) <= 5


# ---------- /api/community/spotlight-flags ----------

class TestSpotlightFlags:
    def test_flags_for_top_rarest_ids(self, session):
        rare = session.get(f"{API}/community/rarest?limit=5", timeout=15).json()
        if not rare:
            pytest.skip("No rarest rows to flag.")
        ids = [r["id"] for r in rare]
        # Include a bogus id that must NOT be rarest.
        bogus = "TEST_bogus_id_not_in_rarest"
        r = session.get(
            f"{API}/community/spotlight-flags",
            params={"ids": ",".join(ids + [bogus])},
            timeout=15,
        )
        assert r.status_code == 200, r.text
        flags = r.json()
        assert isinstance(flags, dict)

        # Each flag entry must have the new shape and NO 'rarest_count'.
        for vid in ids:
            entry = flags.get(vid)
            assert entry is not None, f"Missing flag entry for {vid}"
            for k in ("rarest", "rarest_rank", "top_liked", "loved_rank", "hearts", "rarity"):
                assert k in entry, f"Missing '{k}' in flag entry: {entry}"
            assert "rarest_count" not in entry, (
                f"Legacy 'rarest_count' key present: {entry}"
            )
            assert entry["rarest"] is True, f"Expected rarest=True for top-5 id {vid}"
            assert isinstance(entry["rarest_rank"], int)
            assert 1 <= entry["rarest_rank"] <= 5

        # rarest_rank ordering matches the /rarest list.
        ranks_in_order = [flags[vid]["rarest_rank"] for vid in ids]
        assert ranks_in_order == list(range(1, len(ids) + 1)), (
            f"rarest_rank doesn't match /rarest order: {ranks_in_order}"
        )

        # Bogus id: rarest should be False, rarest_rank None, no rarest_count.
        bentry = flags.get(bogus)
        assert bentry is not None
        assert bentry["rarest"] is False
        assert bentry["rarest_rank"] is None
        assert "rarest_count" not in bentry


# ---------- /api/community/standings/{id} ----------

class TestStandingsRarestSpotlight:
    def test_my_standings_rarest_rows_have_rarity_and_rank_no_count(self, session):
        prof = session.get(f"{API}/profile", timeout=15).json()
        uid = prof.get("user", {}).get("user_id") or prof.get("user_id")
        assert uid, f"Could not resolve my user_id: {prof}"
        r = session.get(f"{API}/community/standings/{uid}", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "spotlights" in data and "rarest" in data["spotlights"]
        rarest = data["spotlights"]["rarest"]
        # May be empty (member may not be in the top 5) — accept that but
        # still validate structure when present.
        for row in rarest:
            assert "count" not in row, f"Legacy 'count' present: {row}"
            assert "rarity" in row and isinstance(row["rarity"], dict), row
            assert row["rarity"].get("tier") in VALID_TIERS
            assert "rank" in row
            if row["rank"] is not None:
                assert 1 <= row["rank"] <= 5


# ---------- Regression: other community endpoints still work ----------

class TestCommunityRegression:
    def test_leaderboards_ok(self, session):
        r = session.get(f"{API}/community/leaderboards", timeout=15)
        assert r.status_code == 200
        data = r.json()
        for k in ("collectors", "explorers", "diverse", "spotters", "badges", "quests", "me"):
            assert k in data

    def test_stats_ok(self, session):
        r = session.get(f"{API}/community/stats", timeout=15)
        assert r.status_code == 200
        d = r.json()
        for k in ("total_scans", "drivers"):
            assert k in d

    def test_top_hearts_ok(self, session):
        r = session.get(f"{API}/community/top-hearts?limit=6", timeout=15)
        assert r.status_code == 200
        assert isinstance(r.json(), list)
