"""Backend tests for the new Traits feature + Brand Spotters leaderboard (iter 36).

Uses a self-seeded throwaway account (module-scoped `demo_client`) instead of
the old permanently-seeded demo@pixelgarage.app account — one garage record,
with traits pre-set, so the notes/collect/feed trait checks have something to
operate on.
"""
import os
import uuid
import pytest

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


@pytest.fixture(scope="module")
def demo_client():
    email = f"traitstest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Traits")
    s = login_session(email)
    seed_car_record(s.user_id, make="Porsche", model="911", traits=["pristine"])
    yield s
    _run(_cleanup_user(email))


# ---------- Brand Spotters leaderboard ---------- #
class TestSpottersLeaderboard:
    def test_leaderboards_returns_spotters(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/community/leaderboards")
        assert r.status_code == 200
        data = r.json()
        # New spotters board must be present alongside the existing 4
        for k in ("collectors", "explorers", "diverse", "badges", "spotters"):
            assert k in data, f"missing board: {k}"
        assert isinstance(data["spotters"], list)
        # me.spotters key present
        assert "spotters" in data.get("me", {}), "me.spotters missing"

    def test_spotters_value_matches_liveried_count(self, demo_client):
        """Demo user's spotters value must equal their number of liveried garage vehicles."""
        me = demo_client.get(f"{BASE_URL}/api/auth/me").json()
        uid = me.get("user_id")
        liveried = demo_client.get(f"{BASE_URL}/api/garage?livery=__any__&limit=50").json()
        expected = len(liveried)
        boards = demo_client.get(f"{BASE_URL}/api/community/leaderboards").json()
        row = next((r for r in boards["spotters"] if r["user_id"] == uid), None)
        me_field = boards["me"]["spotters"]
        val = (row and row["value"]) or (me_field and me_field["value"]) or 0
        assert val == expected, f"spotters value {val} != liveried garage count {expected}"


# ---------- Traits on notes endpoint ---------- #
class TestNotesTraits:
    def _first_record_id(self, client):
        r = client.get(f"{BASE_URL}/api/garage?limit=1")
        assert r.status_code == 200
        docs = r.json()
        assert docs, "demo user must have at least one garage record"
        return docs[0]

    def test_traits_save_and_clear_preserves_notes(self, demo_client):
        rec = self._first_record_id(demo_client)
        rid = rec["id"]
        original_notes = rec.get("notes")

        # Save 3 valid traits
        r = demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes",
                            json={"traits": ["pristine", "modified", "classic"]})
        assert r.status_code == 200
        assert r.json()["traits"] == ["pristine", "modified", "classic"]

        # Verify persistence + notes unchanged
        got = demo_client.get(f"{BASE_URL}/api/garage/{rid}").json()
        assert got.get("traits") == ["pristine", "modified", "classic"]
        assert got.get("notes") == original_notes, "notes must not be wiped by traits-only update"

        # Clear traits with []
        r = demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes", json={"traits": []})
        assert r.status_code == 200
        assert r.json()["traits"] == []
        got = demo_client.get(f"{BASE_URL}/api/garage/{rid}").json()
        assert got.get("traits") == []
        assert got.get("notes") == original_notes, "notes still preserved after traits clear"

    def test_traits_cleaned_max5_and_invalid_dropped(self, demo_client):
        rec = self._first_record_id(demo_client)
        rid = rec["id"]
        payload = {
            "traits": [
                "pristine", "MODIFIED", "  classic  ", "modified",  # dup case-insensitive after strip/lower
                "bad space", "invalid!!", "vintage", "luxury", "rare-spec", "weathered", "extra"
            ]
        }
        r = demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes", json=payload)
        assert r.status_code == 200
        cleaned = r.json()["traits"]
        assert len(cleaned) <= 5, f"expected <=5 traits, got {cleaned}"
        # invalid ones with spaces/punctuation should be dropped
        for bad in ("bad space", "invalid!!", "BAD SPACE"):
            assert bad.lower() not in cleaned
        # duplicates de-duped
        assert len(cleaned) == len(set(cleaned))

    def test_notes_only_update_does_not_wipe_traits(self, demo_client):
        rec = self._first_record_id(demo_client)
        rid = rec["id"]
        # Seed some traits
        demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes", json={"traits": ["pristine", "classic"]})
        # Update notes only
        demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes", json={"notes": "TEST notes for iter36"})
        got = demo_client.get(f"{BASE_URL}/api/garage/{rid}").json()
        assert got.get("traits") == ["pristine", "classic"], "traits must survive a notes-only update"
        assert got.get("notes") == "TEST notes for iter36"
        # cleanup
        demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes", json={"traits": [], "notes": ""})


# ---------- Traits on collect endpoint ---------- #
class TestCollectTraits:
    def test_collect_accepts_traits_field(self, demo_client):
        """POST /garage/{id}/collect must accept a traits field (schema level)."""
        rec = demo_client.get(f"{BASE_URL}/api/garage?limit=1").json()[0]
        rid = rec["id"]
        # Already collected. Endpoint must still accept the field and (per code)
        # write the traits regardless of collected state.
        r = demo_client.post(
            f"{BASE_URL}/api/garage/{rid}/collect",
            json={"owned": bool(rec.get("owned")), "notes": rec.get("notes"),
                  "traits": ["luxury", "rare-spec"]},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert "record" in body
        # verify persisted
        got = demo_client.get(f"{BASE_URL}/api/garage/{rid}").json()
        assert got.get("traits") == ["luxury", "rare-spec"]
        # cleanup
        demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes", json={"traits": []})


# ---------- Feed includes traits ---------- #
class TestFeedTraits:
    def test_feed_records_expose_traits(self, demo_client):
        # Filter directly by the seeded trait rather than scanning the newest
        # 30 global feed items — the global feed is shared across every test
        # in the suite, so a fixed-size unfiltered page is not reliable.
        r = demo_client.get(f"{BASE_URL}/api/feed?limit=30&trait=pristine")
        assert r.status_code == 200
        docs = r.json()
        # At least one seeded record has traits per PRD
        with_traits = [d for d in docs if d.get("traits")]
        assert with_traits, "expected at least one feed record with traits (seeded data)"
        # ids must be kebab-case-y strings
        for d in with_traits:
            assert isinstance(d["traits"], list)
            for t in d["traits"]:
                assert isinstance(t, str) and t == t.lower()
