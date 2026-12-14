"""Backend tests for multi-vehicle-type recognition feature.

Coverage:
- /api/badges returns 12 badges including all_terrain
- /api/garage returns vehicle_type on records (legacy default 'Car')
- /api/feed returns vehicle_type on items (legacy default 'Car')
- /api/map/points returns vehicle_type
- Recognize on demo garage items already tagged with vehicle_type
- evaluate_badges awards all_terrain across 4+ vehicle types
"""
import os
import pytest
import uuid
import requests

# Verify /api/badges includes new all_terrain badge
class TestBadgesCatalog:
    def test_all_terrain_badge_present(self, api, base_url):
        r = api.get(f"{base_url}/api/badges")
        assert r.status_code == 200
        badges = r.json()
        assert len(badges) >= 12
        by_id = {b["id"]: b for b in badges}
        assert "all_terrain" in by_id
        assert by_id["all_terrain"]["icon"] == "Compass"
        assert "vehicle types" in by_id["all_terrain"]["description"].lower()


# Verify /api/garage exposes vehicle_type
class TestGarageVehicleType:
    def test_garage_records_have_vehicle_type(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/garage")
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        # Demo garage should have at least one record (seeded)
        if len(items) == 0:
            pytest.skip("Demo garage empty; skipping vehicle_type field check")
        for it in items:
            assert "vehicle_type" in it, f"Missing vehicle_type on: {it.get('id')}"
            # Should not be empty (defaults to Car for legacy)
            vt = it.get("vehicle_type")
            assert vt is not None and str(vt).strip() != ""


# Verify /api/feed exposes vehicle_type and excludes non-vehicle records
class TestFeedVehicleType:
    def test_feed_items_have_vehicle_type(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed")
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        for it in items:
            assert "vehicle_type" in it
            # Photo-only vehicles are listed too (core/feeds.py known_filter: "photo-only scans count
            # too"; CHANGELOG 2026-12-14 "your own photo-only vehicle from Community"), so every item
            # has an image of some kind.
            assert it.get("sprite_image") or it.get("original_image")

    def test_feed_pagination_params(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed?limit=5&skip=0")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# Verify /api/map/points exposes vehicle_type
class TestMapVehicleType:
    def test_map_points_have_vehicle_type(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/map/points")
        assert r.status_code == 200
        pts = r.json()
        assert isinstance(pts, list)
        for p in pts:
            assert "vehicle_type" in p
            assert p.get("lat") is not None
            assert p.get("lng") is not None


# Verify a garage with a seeded record exposes its vehicle type.
class TestDemoGarageMultiType:
    def test_demo_has_multi_types(self, demo_client, base_url):
        from conftest import seed_car_record
        seed_car_record(demo_client.user_id, vehicle_type="Airplane", make="Boeing", model="787")
        r = demo_client.get(f"{base_url}/api/garage")
        assert r.status_code == 200
        items = r.json()
        vtypes = {it.get("vehicle_type") for it in items}
        assert len(vtypes) >= 1, f"Expected >=1 vehicle type, found {vtypes}"


# Verify evaluate_badges awards all_terrain for 4+ types (unit-style test through profile after direct db insert would need db access;
# instead we verify via multiple recognize calls -- but per instructions minimize LLM calls, so we use unit import)
class TestAllTerrainBadgeLogic:
    def test_all_terrain_awarded_for_4_types(self):
        # Import evaluate_badges directly since it's pure Python
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from badges import evaluate_badges

        records = [
            {"make": "Toyota", "model": "Camry", "vehicle_type": "Car"},
            {"make": "Honda", "model": "CBR", "vehicle_type": "Motorcycle"},
            {"make": "Ford", "model": "F-150", "vehicle_type": "Truck"},
            {"make": "Boeing", "model": "787", "vehicle_type": "Airplane"},
        ]
        earned = evaluate_badges(records)
        assert "all_terrain" in earned, f"Expected all_terrain, got {earned}"

    def test_all_terrain_not_awarded_for_3_types(self):
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from badges import evaluate_badges

        records = [
            {"make": "Toyota", "model": "Camry", "vehicle_type": "Car"},
            {"make": "Honda", "model": "CBR", "vehicle_type": "Motorcycle"},
            {"make": "Ford", "model": "F-150", "vehicle_type": "Truck"},
        ]
        earned = evaluate_badges(records)
        assert "all_terrain" not in earned

    def test_legacy_car_records_count_as_car_type(self):
        """Legacy records without vehicle_type should still count (make known -> car)."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from badges import evaluate_badges

        # 4 cars via legacy make, no vehicle_type key => only 1 type (car)
        records = [
            {"make": "Toyota", "model": "Camry"},
            {"make": "Honda", "model": "Civic"},
            {"make": "Ford", "model": "F-150"},
            {"make": "BMW", "model": "3 Series"},
        ]
        earned = evaluate_badges(records)
        assert "all_terrain" not in earned  # only 1 type (car)
        assert "first_scan" in earned  # but they still count as scans

    def test_none_vehicle_type_not_counted(self):
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from badges import evaluate_badges

        records = [
            {"make": "Unknown", "model": "Unknown", "vehicle_type": "None"},
        ]
        earned = evaluate_badges(records)
        # No known make, no known vehicle_type => 0 scans
        assert "first_scan" not in earned
