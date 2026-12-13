"""Toy and Fictional are labels on top of a real vehicle type (owner 2026-12-13).

- normalize_vehicle_type never returns Diecast; looks_toy spots legacy toy strings
- rarity: toys rated on the toy itself (kind "toy"), fictional kind "fictional"
- badges: toy/fictional own tracks, excluded from type/diversity/real rarity badges
- XP: toy rarity bonus halved; toy/fictional makes don't earn the make bonus
- quests / spotlights / weekly challenge stages: real vehicles only
"""
import pytest

from badges import BADGES, evaluate_badges
from services.challenge import _scan_criteria_stages
from services.leveling import compute_xp
from services.quests import _check_scan
from services.rarity import rarity_from_record
from services.vehicle_types import CANONICAL_TYPES, looks_toy, normalize_vehicle_type
from spotlights import matches_spotlight


def _rar(recs):
    return [rarity_from_record(r) for r in recs]


class TestTypes:
    def test_diecast_not_a_type(self):
        assert "Diecast" not in CANONICAL_TYPES
        assert len(CANONICAL_TYPES) == 15

    @pytest.mark.parametrize("raw", ["Diecast", "die-cast", "Hot Wheels", "toy car", "1:64 scale model"])
    def test_legacy_toy_strings(self, raw):
        assert looks_toy(raw)
        assert normalize_vehicle_type(raw) != "Diecast"

    def test_real_type_not_toy(self):
        assert not looks_toy("Car") and not looks_toy("Spacecraft")


class TestRarityKinds:
    def test_toy_rated_with_kind(self):
        r = rarity_from_record({"rarity_score": 90, "is_toy": True})
        assert r["tier"] == "legendary" and r["kind"] == "toy"

    def test_fictional_and_real_kind(self):
        assert rarity_from_record({"rarity_score": 50, "is_fictional": True})["kind"] == "fictional"
        assert rarity_from_record({"rarity_score": 50})["kind"] == ""


class TestBadges:
    def test_toys_earn_toy_track_not_type_track(self):
        recs = [{"make": "Chevrolet", "model": f"M{i}", "vehicle_type": "Car", "is_toy": True} for i in range(5)]
        earned = evaluate_badges(recs, rarities=_rar(recs))
        assert {"type_diecast_1", "type_diecast_5"} <= earned
        assert "type_car_1" not in earned and "makes_5" not in earned

    def test_fictional_track_and_no_master(self):
        recs = [{"make": "Star Wars", "model": m, "vehicle_type": "Spacecraft", "is_fictional": True}
                for m in ("X-wing", "TIE fighter", "Millennium Falcon")]
        earned = evaluate_badges(recs, rarities=_rar(recs))
        assert {"type_fictional_1", "type_fictional_3"} <= earned
        assert "type_spacecraft_1" not in earned

    def test_toy_and_fictional_rarity_not_real_rarity(self):
        recs = [{"make": "A", "model": "B", "vehicle_type": "Car", "is_toy": True, "rarity_score": 97},
                {"make": "C", "model": "D", "vehicle_type": "Car", "is_fictional": True, "rarity_score": 97}]
        earned = evaluate_badges(recs, rarities=_rar(recs))
        assert {"toy_rarity_epic_1", "toy_rarity_legendary_1"} <= earned
        assert not {"rarity_legendary_1", "rarity_only_one"} & earned

    def test_catalogue(self):
        by_id = {b["id"]: b for b in BADGES}
        assert by_id["type_diecast_1"]["name"] == "Toy Spotter"
        assert by_id["type_fictional_3"]["icon"] == "Clapperboard"
        assert "15" in by_id["types_all"]["description"]


class TestXp:
    def test_toy_rarity_half_and_no_make_bonus(self):
        toy = [{"make": "Ferrari", "vehicle_type": "Car", "is_toy": True, "rarity_score": 90}]
        real = [{"make": "Ferrari", "vehicle_type": "Car", "rarity_score": 90}]
        assert compute_xp(toy, [], 0, 0, 0, _rar(toy)) == 20 + 25
        assert compute_xp(real, [], 0, 0, 0, _rar(real)) == 20 + 15 + 50


class TestRealOnlyEconomy:
    def test_quests(self):
        toy = {"vehicle_type": "Car", "is_toy": True, "color": "Red"}
        assert _check_scan("scan_type:diecast", toy)
        assert not _check_scan("scan_type:car", toy)
        assert not _check_scan("scan_color:red", toy)
        assert _check_scan("scan_any", toy)
        assert not _check_scan("scan_type:car", {"vehicle_type": "Car", "is_fictional": True})

    def test_spotlight_and_challenge(self):
        assert not matches_spotlight({"vehicle_type": "Car", "is_toy": True})
        assert _scan_criteria_stages({})[0] == {"$match": {"is_toy": {"$ne": True}, "is_fictional": {"$ne": True}}}
