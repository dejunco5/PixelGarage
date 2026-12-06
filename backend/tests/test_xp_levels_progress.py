"""Tests for Driver XP + Level progression system and badge progress bars.

Covers iteration 83 acceptance criteria:
- XP-BACKFILL on /profile
- Deterministic XP recompute + idempotency
- level_up field on POST /api/garage/{id}/collect and POST /api/routes
- BADGE-PROGRESS API on /profile
- Public-profile level object
- Level-up notification with had_xp guard

Cleanup: All seeded car_records/routes are deleted after the tests; demo user
xp/level/earned_badges is snapshotted and restored so subsequent runs stay stable.
"""
import os
import uuid
from datetime import datetime, timezone

import pytest
from pymongo import MongoClient

from conftest import register_and_verify, login_session, _run, _cleanup_user

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

TINY_PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAQMAAAAl21bKAAAAA1BMVEUAAACnej3aAAAAAXRSTlMAQObYZgAAAAtJREFUCJljYAAAAAIAAeIhvDMAAAAASUVORK5CYII="


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(MONGO_URL)
    yield c[DB_NAME]
    c.close()


@pytest.fixture(scope="module")
def demo_client():
    # This file directly force-writes xp/level/earned_badges to a canonical
    # baseline via Mongo — a dedicated self-seeded throwaway account (not the
    # shared session-scoped conftest demo_client) so those destructive resets
    # can never race with or clobber other test files sharing that fixture.
    email = f"xplevels_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST XP Levels")
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def demo_user_id(demo_client):
    return demo_client.user_id


def _restore_demo_baseline(mongo, demo_user_id):
    """Force demo to the canonical baseline described in the task spec:
    earned_badges=['host_1'], total_quests_completed=1, xp=65, level=1,
    no seeded records/routes, no level notifications."""
    mongo.car_records.delete_many({"user_id": demo_user_id})
    mongo.routes.delete_many({"user_id": demo_user_id})
    mongo.users.update_one(
        {"user_id": demo_user_id},
        {"$set": {
            "earned_badges": ["host_1"],
            "total_quests_completed": 1,
            "xp": 65,
            "level": 1,
        }},
    )
    mongo.notifications.delete_many({"user_id": demo_user_id, "type": "level"})


@pytest.fixture()
def demo_snapshot(mongo, demo_user_id):
    """Reset demo to canonical baseline BEFORE and AFTER each test — this is the
    only reliable way to keep XP tests deterministic when prior tests may have
    seeded records/routes or ended in the middle of a recompute."""
    _restore_demo_baseline(mongo, demo_user_id)
    yield
    _restore_demo_baseline(mongo, demo_user_id)


@pytest.fixture()
def seeded_cars_cleanup(mongo, demo_user_id):
    """Track and delete any TEST_ seeded car_records for demo user."""
    ids = []
    yield ids
    if ids:
        mongo.car_records.delete_many({"id": {"$in": ids}})


@pytest.fixture()
def seeded_routes_cleanup(mongo, demo_user_id):
    ids = []
    yield ids
    if ids:
        mongo.routes.delete_many({"id": {"$in": ids}})


def _reset_demo_for_backfill(mongo, demo_user_id):
    """Force demo user back to baseline: unset xp/level so /profile backfills."""
    mongo.users.update_one(
        {"user_id": demo_user_id},
        {"$set": {"earned_badges": ["host_1"], "total_quests_completed": 1},
         "$unset": {"xp": "", "level": ""}},
    )
    mongo.notifications.delete_many({"user_id": demo_user_id, "type": "level"})


# ---- XP backfill on /profile -------------------------------------------------

class TestXpBackfill:
    def test_profile_returns_level_object_with_expected_baseline(
        self, demo_client, base_url, mongo, demo_user_id, demo_snapshot
    ):
        # Force xp/level to be unset so the backfill code path fires.
        mongo.users.update_one(
            {"user_id": demo_user_id},
            {"$unset": {"xp": "", "level": ""}},
        )

        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "level" in data, "profile must include level object"
        lvl = data["level"]
        for k in ("xp", "level", "title", "xp_into_level", "xp_for_next",
                  "xp_to_next", "percent", "next_title"):
            assert k in lvl, f"level object missing '{k}'"

        # host_1 (bronze=40) + total_quests_completed=1 (25) = 65
        assert lvl["xp"] == 65, f"expected xp=65 for baseline demo, got {lvl['xp']}"
        assert lvl["level"] == 1
        assert lvl["title"] == "Rookie"
        assert lvl["percent"] in (32, 33), f"expected ~32%, got {lvl['percent']}"
        assert lvl["next_title"] and lvl["next_title"]["title"] == "Enthusiast"

    def test_profile_persists_xp_and_level_after_backfill(
        self, demo_client, base_url, mongo, demo_user_id, demo_snapshot
    ):
        mongo.users.update_one(
            {"user_id": demo_user_id},
            {"$unset": {"xp": "", "level": ""}},
        )
        # Sanity: xp is unset
        u = mongo.users.find_one({"user_id": demo_user_id}, {"_id": 0, "xp": 1, "level": 1})
        assert "xp" not in u, "precondition: xp should be unset before backfill"

        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200

        u = mongo.users.find_one({"user_id": demo_user_id}, {"_id": 0, "xp": 1, "level": 1})
        assert u.get("xp") == 65, f"xp not persisted, got {u}"
        assert u.get("level") == 1

    def test_backfill_does_not_create_level_notification(
        self, demo_client, base_url, mongo, demo_user_id, demo_snapshot
    ):
        """had_xp guard: initial backfill must NOT fire a level-up notification,
        even if the newly-computed level is >1. We simulate a fresh user by
        unsetting the xp field entirely and then trigger apply_badges via a
        recompute path — the FIRST apply_badges call must skip the notification."""
        # Force xp to be absent (fresh-user simulation) while keeping baseline data
        # that would otherwise result in xp>=65 (level 1) after recompute.
        mongo.users.update_one(
            {"user_id": demo_user_id},
            {"$unset": {"xp": "", "level": ""}},
        )
        mongo.notifications.delete_many({"user_id": demo_user_id, "type": "level"})

        # Trigger the FIRST apply_badges (should hit the had_xp=False path).
        r = demo_client.post(f"{base_url}/api/routes", json={
            "name": "TEST_backfill_no_notif",
            "points": [{"lat": 40.0, "lng": -74.0}, {"lat": 40.001, "lng": -74.001}],
            "source": "manual", "visibility": "public",
        })
        assert r.status_code == 200, r.text
        rid = r.json()["id"]
        # level_up field in response must be None on this first recompute
        assert r.json().get("level_up") is None, (
            f"had_xp guard failed — level_up returned on initial recompute: {r.json().get('level_up')}"
        )
        demo_client.delete(f"{base_url}/api/routes/{rid}")

        n_notif = mongo.notifications.count_documents(
            {"user_id": demo_user_id, "type": "level"}
        )
        assert n_notif == 0, (
            f"had_xp guard failed — expected 0 level notifications on first "
            f"recompute of a user with no xp field, got {n_notif}"
        )


# ---- level_up field on collect / route endpoints ----------------------------

class TestLevelUpResponseField:
    def test_route_create_response_includes_level_up_key(
        self, demo_client, base_url, mongo, demo_user_id,
        demo_snapshot, seeded_routes_cleanup,
    ):
        r = demo_client.post(f"{base_url}/api/routes", json={
            "name": "TEST_response_shape",
            "points": [{"lat": 40.0, "lng": -74.0}, {"lat": 40.001, "lng": -74.001}],
            "source": "manual", "visibility": "public",
        })
        assert r.status_code == 200, r.text
        body = r.json()
        assert "level_up" in body, "route response must include 'level_up' key"
        # level_up is None or a dict {level, title}
        if body["level_up"] is not None:
            assert "level" in body["level_up"] and "title" in body["level_up"]
        seeded_routes_cleanup.append(body["id"])

    def test_collect_response_includes_level_up_key(
        self, demo_client, base_url, mongo, demo_user_id,
        demo_snapshot, seeded_cars_cleanup,
    ):
        # Seed an UNcollected record so we can call collect on it
        now = datetime.now(timezone.utc).isoformat()
        cid = str(uuid.uuid4())
        mongo.car_records.insert_one({
            "id": cid, "user_id": demo_user_id,
            "make": "TESTMake", "model": "TESTModel",
            "vehicle_type": "Car", "color": "red",
            "sprite_image": TINY_PNG, "original_image": TINY_PNG,
            "collected": False, "created_at": now,
        })
        seeded_cars_cleanup.append(cid)

        r = demo_client.post(f"{base_url}/api/garage/{cid}/collect", json={})
        assert r.status_code == 200, r.text
        body = r.json()
        assert "level_up" in body, "collect response must include 'level_up' key"
        if body["level_up"] is not None:
            assert "level" in body["level_up"] and "title" in body["level_up"]


# ---- Idempotency: XP is deterministic --------------------------------------

class TestXpIdempotency:
    def test_xp_stable_across_repeated_recomputes(
        self, demo_client, base_url, mongo, demo_user_id,
        demo_snapshot, seeded_cars_cleanup, seeded_routes_cleanup,
    ):
        # Seed 3 fixed records
        now = datetime.now(timezone.utc).isoformat()
        for i, (make, model) in enumerate([("Toyota", "Corolla"), ("Honda", "Civic"), ("Ford", "Focus")]):
            cid = str(uuid.uuid4())
            seeded_cars_cleanup.append(cid)
            mongo.car_records.insert_one({
                "id": cid, "user_id": demo_user_id,
                "make": make, "model": model, "vehicle_type": "Car",
                "color": "blue", "sprite_image": TINY_PNG, "original_image": TINY_PNG,
                "collected": True, "created_at": now,
            })

        def _trigger_recompute():
            r = demo_client.post(f"{base_url}/api/routes", json={
                "name": f"TEST_recompute_{uuid.uuid4().hex[:6]}",
                "points": [{"lat": 40.0, "lng": -74.0}, {"lat": 40.001, "lng": -74.001}],
                "source": "manual", "visibility": "public",
            })
            assert r.status_code == 200, r.text
            rid = r.json()["id"]
            demo_client.delete(f"{base_url}/api/routes/{rid}")

        _trigger_recompute()
        xp1 = demo_client.get(f"{base_url}/api/profile").json()["level"]["xp"]

        _trigger_recompute()
        xp2 = demo_client.get(f"{base_url}/api/profile").json()["level"]["xp"]

        assert xp1 == xp2, f"XP not deterministic across recomputes: {xp1} vs {xp2}"


# ---- Level-up crossing threshold + notification -----------------------------

class TestLevelUpCrossing:
    def test_seeding_exotics_crosses_level_2_and_creates_notification(
        self, demo_client, base_url, mongo, demo_user_id,
        demo_snapshot, seeded_cars_cleanup, seeded_routes_cleanup,
    ):
        # Ensure xp is set (not the initial backfill) so had_xp guard is satisfied.
        # First call /profile to backfill.
        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200
        starting_xp = r.json()["level"]["xp"]
        assert starting_xp == 65, f"baseline xp expected 65, got {starting_xp}"

        # Seed 10 varied vehicles from different exotic/EV makes to gain a lot of XP.
        # 10 records = 200 XP, 10 different makes = 150 XP, +rarity/exotic bonuses.
        now = datetime.now(timezone.utc).isoformat()
        seeds = [
            ("Ferrari", "F40"), ("Lamborghini", "Aventador"),
            ("McLaren", "P1"), ("Bugatti", "Chiron"),
            ("Porsche", "911"), ("Tesla", "Model S"),
            ("Aston Martin", "DB11"), ("Bentley", "Continental"),
            ("Maserati", "MC20"), ("Koenigsegg", "Regera"),
        ]
        for make, model in seeds:
            cid = str(uuid.uuid4())
            seeded_cars_cleanup.append(cid)
            mongo.car_records.insert_one({
                "id": cid, "user_id": demo_user_id,
                "make": make, "model": model,
                "vehicle_type": "Car", "color": "red",
                "sprite_image": TINY_PNG, "original_image": TINY_PNG,
                "collected": True, "created_at": now,
            })

        # Trigger apply_badges via a route create (which now returns level_up).
        r = demo_client.post(f"{base_url}/api/routes", json={
            "name": "TEST_levelup_trigger",
            "points": [{"lat": 40.0, "lng": -74.0}, {"lat": 40.001, "lng": -74.001}],
            "source": "manual", "visibility": "public",
        })
        assert r.status_code == 200, r.text
        body = r.json()
        seeded_routes_cleanup.append(body["id"])

        # Read profile again -> confirm level increased
        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200
        lvl = r.json()["level"]
        assert lvl["xp"] > starting_xp, f"xp didn't grow: {lvl['xp']} <= {starting_xp}"
        assert lvl["xp"] >= 200, f"expected >=200 xp after seeding, got {lvl['xp']}"
        assert lvl["level"] >= 2, f"expected level>=2, got {lvl['level']}"
        # title should reflect level 2 (still Rookie until level 5). Just verify present.
        assert isinstance(lvl["title"], str) and lvl["title"]

        # level_up should be reported on the route response too
        assert body.get("level_up") is not None, (
            f"expected level_up dict when crossing level, got {body.get('level_up')}"
        )
        assert body["level_up"]["level"] == lvl["level"]

        # A level-type notification should have been created (had_xp guard is on).
        n = mongo.notifications.count_documents(
            {"user_id": demo_user_id, "type": "level"}
        )
        assert n >= 1, f"expected at least 1 level notification after level-up, got {n}"


# ---- Public profile includes level ------------------------------------------

class TestPublicProfileLevel:
    def test_public_profile_has_level_object(self, demo_client, base_url, demo_user_id):
        r = demo_client.get(f"{base_url}/api/users/{demo_user_id}/public")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "level" in data, "public profile missing 'level' object"
        lvl = data["level"]
        for k in ("xp", "level", "title"):
            assert k in lvl, f"public level missing '{k}'"
        assert isinstance(lvl["level"], int)
        assert lvl["level"] >= 1


# ---- Badge progress bars on /profile ---------------------------------------

class TestBadgeProgress:
    def test_profile_badges_include_progress_field(
        self, demo_client, base_url, mongo, demo_user_id, demo_snapshot,
    ):
        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200
        badges = r.json().get("badges", [])
        assert isinstance(badges, list) and len(badges) > 0

        # Every badge dict has a 'progress' key (None OR {current,target})
        for b in badges:
            assert "progress" in b, f"badge {b.get('id')} missing 'progress' field"
            p = b["progress"]
            if p is not None:
                assert "current" in p and "target" in p, f"bad progress shape: {p}"
                assert isinstance(p["current"], int) and isinstance(p["target"], int)

        # Progress present for at least a handful of expected count-based badges
        by_id = {b["id"]: b for b in badges}
        for bid in ("scans_5", "makes_5", "first_route", "dist_100",
                    "quest_10", "streak_3", "host_1"):
            assert bid in by_id, f"badge {bid} missing"
            assert by_id[bid].get("progress") is not None, (
                f"count-based badge {bid} should have progress"
            )
            assert by_id[bid]["progress"]["target"] > 0

    def test_progress_reflects_seeded_metrics(
        self, demo_client, base_url, mongo, demo_user_id,
        demo_snapshot, seeded_cars_cleanup, seeded_routes_cleanup,
    ):
        # Seed 3 collected records (< 5, so scans_5 stays locked with progress=3/5)
        now = datetime.now(timezone.utc).isoformat()
        for i, make in enumerate(["Toyota", "Honda", "Ford"]):
            cid = str(uuid.uuid4())
            seeded_cars_cleanup.append(cid)
            mongo.car_records.insert_one({
                "id": cid, "user_id": demo_user_id,
                "make": make, "model": f"TEST_Model{i}",
                "vehicle_type": "Car", "color": "blue",
                "sprite_image": TINY_PNG, "original_image": TINY_PNG,
                "collected": True, "created_at": now,
            })

        # Trigger a recompute
        rc = demo_client.post(f"{base_url}/api/routes", json={
            "name": "TEST_prog",
            "points": [{"lat": 40.0, "lng": -74.0}, {"lat": 40.001, "lng": -74.001}],
            "source": "manual", "visibility": "public",
        })
        assert rc.status_code == 200
        seeded_routes_cleanup.append(rc.json()["id"])

        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200
        by_id = {b["id"]: b for b in r.json().get("badges", [])}
        p = by_id["scans_5"]["progress"]
        assert p is not None
        assert p["current"] == 3, f"scans_5.current should be 3, got {p}"
        assert p["target"] == 5
        assert by_id["scans_5"]["earned"] is False, "scans_5 should not be earned yet"

    def test_quest1_progress_matches_completed(
        self, demo_client, base_url, mongo, demo_user_id, demo_snapshot,
    ):
        """quest_1 is 1/1 for baseline demo (total_quests_completed=1)."""
        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200
        by_id = {b["id"]: b for b in r.json().get("badges", [])}
        p = by_id["quest_1"]["progress"]
        assert p is not None
        assert p["current"] >= 1, f"quest_1 progress should reflect completed quests, got {p}"
        assert p["target"] == 1
