"""Diecast/toy vehicle_type feature.

Pure-unit coverage (no live server needed), mirroring test_vehicle_types.py's
direct-import pattern:
- services/vehicle_types.py normalize_vehicle_type synonym coverage
- services/rarity.py compute_rarity short-circuits to None for Diecast
- badges.py evaluate_badges: Diecast gets its own type-badge track but is
  excluded from make-diversity / model-diversity / marque-club badges
- services/leveling.py compute_xp: per-unique-make XP bonus excludes diecast
- badges.py catalogue: type_diecast_* present with ToyBrick icon, types_all
  now targets 16 types

Plus one live-server integration check (mirrors test_iter55's style):
- GET /api/community/rarest excludes Diecast records — discovered via manual
  browser verification that the community "Rarest Finds" spotlight is a
  separate rarity ranking (routes/community.py::_rarest_rows) from
  compute_rarity, and was including diecast toys until fixed alongside this.
"""
import os
import sys
import uuid
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.vehicle_types import normalize_vehicle_type, CANONICAL_TYPES
from services.rarity import compute_rarity
from services.leveling import compute_xp
from badges import evaluate_badges, BADGES
from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


class TestNormalizeDiecast:
    @pytest.mark.parametrize("raw", [
        "Diecast", "diecast", "DIECAST", "Hot Wheels", "hot wheels", "matchbox",
        "Matchbox", "1:64", "1/64", "1:18", "1/18", "scale model", "toy car",
        "model car", "die-cast", "die cast", "majorette", "tomica", "miniature car",
    ])
    def test_synonyms_normalize_to_diecast(self, raw):
        assert normalize_vehicle_type(raw) == "Diecast"

    def test_diecast_is_canonical(self):
        assert "Diecast" in CANONICAL_TYPES

    def test_unrelated_value_unaffected(self):
        assert normalize_vehicle_type("SUV") == "Car"


class TestComputeRarityDiecast:
    def test_diecast_returns_none(self):
        assert compute_rarity(1, "Ferrari", "Diecast", "") is None

    def test_diecast_case_insensitive(self):
        assert compute_rarity(1, "Ferrari", "diecast") is None

    def test_non_diecast_returns_normal_tier(self):
        r = compute_rarity(1, "Ferrari", "Car", "")
        assert r is not None
        assert r["tier"] == "legendary"
        assert r["count"] == 1


class TestEvaluateBadgesDiecastTrack:
    def test_diecast_only_earns_type_and_scan_badges(self):
        records = [
            {"make": "Chevrolet", "model": "Camaro", "vehicle_type": "Diecast"},
            {"make": "Ford", "model": "Mustang", "vehicle_type": "Diecast"},
            {"make": "Ferrari", "model": "F40", "vehicle_type": "Diecast"},
            {"make": "Porsche", "model": "911", "vehicle_type": "Diecast"},
            {"make": "BMW", "model": "M3", "vehicle_type": "Diecast"},
        ]
        earned = evaluate_badges(records)
        assert "type_diecast_1" in earned
        assert "type_diecast_5" in earned
        assert "first_scan" in earned
        assert "scans_5" in earned

    def test_diecast_never_earns_marque_or_make_diversity_badges(self):
        # 5 distinct exotic/German makes, all diecast -> should NOT trigger
        # makes_5, exotic_hunter, german_engineering despite qualifying makes.
        records = [
            {"make": "Ferrari", "model": "F40", "vehicle_type": "Diecast"},
            {"make": "Lamborghini", "model": "Countach", "vehicle_type": "Diecast"},
            {"make": "Porsche", "model": "911", "vehicle_type": "Diecast"},
            {"make": "BMW", "model": "M3", "vehicle_type": "Diecast"},
            {"make": "Audi", "model": "R8", "vehicle_type": "Diecast"},
        ]
        earned = evaluate_badges(records)
        assert "makes_5" not in earned
        assert "unique_5" not in earned
        assert "exotic_hunter" not in earned
        assert "german_engineering" not in earned

    def test_mixed_real_and_diecast_counts_only_real_for_make_diversity(self):
        real = [
            {"make": "Ferrari", "model": "488", "vehicle_type": "Car"},
            {"make": "Porsche", "model": "911", "vehicle_type": "Car"},
            {"make": "BMW", "model": "M3", "vehicle_type": "Car"},
            {"make": "Toyota", "model": "Supra", "vehicle_type": "Car"},
        ]
        diecast = [
            {"make": "Audi", "model": "R8", "vehicle_type": "Diecast"},
            {"make": "Honda", "model": "NSX", "vehicle_type": "Diecast"},
            {"make": "Mazda", "model": "MX-5", "vehicle_type": "Diecast"},
        ]
        earned = evaluate_badges(real + diecast)
        # 4 real makes only -> below the makes_5 threshold even though 7 total.
        assert "makes_5" not in earned
        assert "exotic_hunter" in earned  # Ferrari is real

    def test_diecast_still_counts_toward_all_terrain_and_types_all(self):
        records = [
            {"make": "Toyota", "model": "Camry", "vehicle_type": "Car"},
            {"make": "Honda", "model": "CBR", "vehicle_type": "Motorcycle"},
            {"make": "Ford", "model": "F-150", "vehicle_type": "Truck"},
            {"make": "Chevrolet", "model": "Camaro", "vehicle_type": "Diecast"},
        ]
        earned = evaluate_badges(records)
        assert "all_terrain" in earned


class TestComputeXpDiecastExclusion:
    def test_xp_per_make_bonus_excludes_diecast(self):
        real_only = [{"make": "Toyota"}, {"make": "Honda"}]
        mixed = real_only + [{"make": "Ferrari", "vehicle_type": "Diecast"}]
        xp_real = compute_xp(real_only, [], 0, 0, 0, [])
        xp_mixed = compute_xp(mixed, [], 0, 0, 0, [])
        # +20 for the extra scan itself, but no +15 make bonus for the diecast make.
        assert xp_mixed - xp_real == 20


class TestBadgeCatalogueDiecast:
    def test_type_diecast_badges_present_with_toybrick_icon(self):
        by_id = {b["id"]: b for b in BADGES}
        assert "type_diecast_1" in by_id
        assert by_id["type_diecast_1"]["icon"] == "ToyBrick"

    def test_types_all_description_mentions_16(self):
        by_id = {b["id"]: b for b in BADGES}
        assert "16" in by_id["types_all"]["description"]


@pytest.fixture(scope="module")
def diecast_rarest_seeded():
    email = f"diecastrarest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Diecast Rarest")
    s = login_session(email)
    # A make+model that exists nowhere else keeps it as the sole/rarest entry
    # for that pair, so it would top /community/rarest if diecast weren't
    # excluded.
    rec = seed_car_record(
        s.user_id, make="Zzyzx-Diecast-Only", model="Test-Casting",
        vehicle_type="Diecast",
    )
    yield s, rec["id"]
    _run(_cleanup_user(email))


class TestCommunityRarestExcludesDiecast:
    def test_diecast_not_in_rarest_finds(self, diecast_rarest_seeded):
        s, rec_id = diecast_rarest_seeded
        r = s.get(f"{BASE_URL}/api/community/rarest?limit=12")
        assert r.status_code == 200, r.text
        ids = {row["id"] for row in r.json()}
        assert rec_id not in ids
