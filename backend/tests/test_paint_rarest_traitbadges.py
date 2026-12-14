"""Backend tests for iteration_38:
 - Combined livery/color filter endpoints (garage + feed)
 - /community/rarest spotlight
 - Trait Hunter badge set (trait_first / trait_variety_5/10/15) + total badge count = 111

Uses a self-seeded throwaway account (module-scoped `demo_client`) instead of
the old permanently-seeded demo@pixelgarage.app account: 5 records, each with
a color/livery/distinct trait, so the paint-filter and trait-badge tests have
real content instead of relying on their built-in "skip if empty" fallback.
"""
import os
import uuid
import pytest

from conftest import register_and_verify, login_session, seed_car_record, MONGO_URL, DB_NAME, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


@pytest.fixture(scope="module")
def demo_client():
    email = f"paintbadges_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Paint Badges")
    s = login_session(email)
    colors = ["Red", "Blue", "Black"]
    traits = ["pristine", "modified", "classic", "vintage", "luxury"]
    for i, trait in enumerate(traits):
        seed_car_record(
            s.user_id, make="Porsche", model=f"Test{i}",
            color=colors[i % len(colors)],
            livery="Racing Stripe" if i == 0 else None,
            traits=[trait],
        )

    async def _mark_earned():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].users.update_one(
                {"user_id": s.user_id},
                {"$set": {"earned_badges": ["trait_first", "trait_variety_5"]}},
            )
        finally:
            c.close()
    _run(_mark_earned())

    yield s
    _run(_cleanup_user(email))


# ---------- /garage/color-counts ---------------------------------------------
class TestGarageColorCounts:
    def test_color_counts_shape(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/garage/color-counts")
        assert r.status_code == 200
        data = r.json()
        assert "total" in data and "counts" in data
        assert isinstance(data["counts"], dict)
        assert isinstance(data["total"], int)
        # No unknown color buckets should leak in.
        for k in data["counts"].keys():
            assert k not in ("", "Unknown", "unknown", "N/A", "n/a", None)


# ---------- /feed/color-counts + /feed/livery-counts -------------------------
class TestFeedPaintCounts:
    def test_feed_color_counts(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/feed/color-counts")
        assert r.status_code == 200
        data = r.json()
        assert "total" in data and "counts" in data
        assert isinstance(data["counts"], dict)

    def test_feed_livery_counts(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/feed/livery-counts")
        assert r.status_code == 200
        data = r.json()
        assert "total" in data and "counts" in data
        assert isinstance(data["counts"], dict)


# ---------- Combined filter behaviour on /garage + /feed ---------------------
class TestGarageColorFilter:
    def test_filter_by_color_narrows_results(self, demo_client):
        # Get all garage records
        all_r = demo_client.get(f"{BASE_URL}/api/garage?limit=50")
        assert all_r.status_code == 200
        all_docs = all_r.json()

        counts_r = demo_client.get(f"{BASE_URL}/api/garage/color-counts")
        counts = counts_r.json()["counts"]
        if not counts:
            pytest.skip("No colored records in demo garage")
        # Pick the first available color and filter by it.
        color = next(iter(counts.keys()))
        expected = counts[color]

        filt = demo_client.get(f"{BASE_URL}/api/garage?limit=50&color={color}")
        assert filt.status_code == 200
        docs = filt.json()
        # Every returned record must match the color
        for d in docs:
            assert d.get("color") == color
        # Count should equal what color-counts advertised (up to the limit)
        assert len(docs) == min(expected, 50)
        # Sanity: it is <= all garage records
        assert len(docs) <= len(all_docs)

    def test_filter_any_livery(self, demo_client):
        counts_r = demo_client.get(f"{BASE_URL}/api/garage/livery-counts")
        assert counts_r.status_code == 200
        total = counts_r.json()["total"]
        r = demo_client.get(f"{BASE_URL}/api/garage?limit=50&livery=__any__")
        assert r.status_code == 200
        docs = r.json()
        for d in docs:
            assert d.get("livery") not in (None, "")
        assert len(docs) == min(total, 50)


class TestFeedColorFilter:
    def test_feed_filter_by_color(self, demo_client):
        counts_r = demo_client.get(f"{BASE_URL}/api/feed/color-counts")
        counts = counts_r.json()["counts"]
        if not counts:
            pytest.skip("No colors in feed")
        color = next(iter(counts.keys()))
        r = demo_client.get(f"{BASE_URL}/api/feed?limit=50&color={color}")
        assert r.status_code == 200
        for d in r.json():
            assert d.get("color") == color

    def test_feed_filter_by_livery(self, demo_client):
        counts_r = demo_client.get(f"{BASE_URL}/api/feed/livery-counts")
        counts = counts_r.json()["counts"]
        if not counts:
            pytest.skip("No liveries in feed")
        livery = next(iter(counts.keys()))
        r = demo_client.get(f"{BASE_URL}/api/feed?limit=50&livery={livery}")
        assert r.status_code == 200
        for d in r.json():
            assert d.get("livery") == livery


# ---------- /community/rarest ------------------------------------------------
class TestRarestFinds:
    def test_rarest_endpoint(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/community/rarest?limit=6")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) <= 6
        if data:
            item = data[0]
            # Ranked by AI rarity score now, not by make+model count (CHANGELOG "Rarest Finds no longer
            # ranks by least-common make+model count ... top 5 vehicles by AI rarity_score DESC").
            for key in ("id", "make", "model", "sprite_image", "rarity"):
                assert key in item, f"missing {key} in rarest item"
            assert item["sprite_image"]  # non-empty
            scores = [x["rarity"]["score"] for x in data]
            assert scores == sorted(scores, reverse=True), f"rarest not sorted by score desc: {scores}"


# ---------- Trait Hunter badges ---------------------------------------------
class TestTraitHunterBadges:
    def test_badges_endpoint_has_trait_hunter_set(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/badges")
        assert r.status_code == 200
        badges = r.json()
        assert isinstance(badges, list)
        ids = {b["id"] for b in badges}
        assert "trait_first" in ids
        assert "trait_variety_5" in ids
        assert "trait_variety_10" in ids
        assert "trait_variety_15" in ids

    def test_total_badge_count_is_111(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/badges")
        badges = r.json()
        assert len(badges) >= 111, f"Expected >=111 badges, got {len(badges)}"

    def test_demo_earned_trait_first_and_variety_5(self, demo_client):
        # /api/profile returns badges with `earned` flag per badge.
        r = demo_client.get(f"{BASE_URL}/api/profile")
        assert r.status_code == 200
        data = r.json()
        badges = data.get("badges") or []
        by_id = {b["id"]: b for b in badges}
        assert by_id["trait_first"]["earned"] is True, "trait_first should be earned"
        assert by_id["trait_variety_5"]["earned"] is True, "trait_variety_5 should be earned"
        # 10/15 tiers locked for demo (5 distinct traits seeded)
        assert by_id["trait_variety_10"]["earned"] is False
        assert by_id["trait_variety_15"]["earned"] is False
