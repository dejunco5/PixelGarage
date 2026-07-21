"""Tests for Web Push (F), Per-vehicle Rarity (C), and Weekly Challenge (G)."""
import os
import uuid
from datetime import datetime, timezone

import pytest
import requests
from pymongo import MongoClient


MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]


@pytest.fixture(scope="module")
def mongo():
    client = MongoClient(MONGO_URL)
    yield client[DB_NAME]
    client.close()


@pytest.fixture(scope="module")
def demo_user_id(mongo):
    u = mongo.users.find_one({"email": "demo@pixelgarage.app"}, {"user_id": 1, "_id": 0})
    assert u, "demo user must exist"
    return u["user_id"]


# ---- Web Push ---------------------------------------------------------------

class TestPushBackend:
    def test_vapid_public_key_no_auth(self, api, base_url):
        r = api.get(f"{base_url}/api/push/vapid-public-key")
        assert r.status_code == 200
        d = r.json()
        assert d.get("publicKey"), f"expected non-empty publicKey, got {d}"
        assert isinstance(d["publicKey"], str)
        assert len(d["publicKey"]) > 20

    def test_push_status_requires_auth(self, api, base_url):
        r = api.get(f"{base_url}/api/push/status")
        assert r.status_code in (401, 403), f"expected 401/403 unauth, got {r.status_code}"

    def test_push_subscribe_requires_auth(self, api, base_url):
        payload = {"endpoint": "https://example.com/x", "keys": {"p256dh": "a", "auth": "b"}}
        r = api.post(f"{base_url}/api/push/subscribe", json=payload)
        assert r.status_code in (401, 403)

    def test_push_full_lifecycle(self, demo_client, base_url):
        # Unique endpoint per run
        endpoint = f"https://fcm.googleapis.com/fcm/send/TEST_{uuid.uuid4().hex}"
        payload = {
            "endpoint": endpoint,
            "keys": {
                "p256dh": "BNc1H8Q2n1EU9r8CzB7zJZ0dOJfPnzsGjWq8QYw9k6y4x3vJm1p2h4z6iA9L3nMfCkV4h5w2Q7Xj0T-Z1uK9R8Q",
                "auth": "0123456789ABCDEF0123456789ABCDEF"[:22],
            },
        }
        # Subscribe
        r = demo_client.post(f"{base_url}/api/push/subscribe", json=payload)
        assert r.status_code == 200, r.text
        assert r.json() == {"ok": True}

        # Status shows subscribed
        r = demo_client.get(f"{base_url}/api/push/status")
        assert r.status_code == 200
        d = r.json()
        assert d.get("subscribed") is True
        assert d.get("enabled") is True

        # Push test must NOT 500 even with invalid endpoint
        r = demo_client.post(f"{base_url}/api/push/test")
        assert r.status_code == 200, f"push/test should not 500: {r.status_code} {r.text}"
        assert r.json() == {"ok": True}

        # Unsubscribe
        r = demo_client.post(f"{base_url}/api/push/unsubscribe",
                             params={"endpoint": endpoint})
        assert r.status_code == 200

        # Status shows unsubscribed (only if this was the only sub; ensure cleanup)
        # After unsubscribe of specific endpoint, only affects that one
        r = demo_client.get(f"{base_url}/api/push/status")
        assert r.status_code == 200


# ---- Rarity -----------------------------------------------------------------

@pytest.fixture()
def seeded_civics(mongo, demo_user_id):
    """Seed 6 identical Honda Civic car_records and yield the ids; cleanup after."""
    ids = []
    now = datetime.now(timezone.utc).isoformat()
    for i in range(6):
        cid = str(uuid.uuid4())
        ids.append(cid)
        mongo.car_records.insert_one({
            "id": cid,
            "user_id": demo_user_id,
            "make": "Honda",
            "model": "Civic",
            "vehicle_type": "Car",
            "color": "blue",
            "sprite_image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAQMAAAAl21bKAAAAA1BMVEUAAACnej3aAAAAAXRSTlMAQObYZgAAAAtJREFUCJljYAAAAAIAAeIhvDMAAAAASUVORK5CYII=",
            "collected": True,
            "created_at": now,
        })
    yield ids
    mongo.car_records.delete_many({"id": {"$in": ids}})


class TestRarity:
    def test_rarity_lookup_exotic(self, demo_client, base_url):
        r = demo_client.get(
            f"{base_url}/api/community/rarity-lookup",
            params={"make": "Ferrari", "model": "488", "vehicle_type": "Car"},
        )
        assert r.status_code == 200
        rarity = r.json().get("rarity")
        assert rarity is not None
        assert rarity["tier"] in ("epic", "legendary"), f"Ferrari should be epic/legendary, got {rarity}"
        assert isinstance(rarity["score"], int)
        assert rarity["score"] >= 62

    def test_rarity_lookup_common_marque(self, demo_client, base_url):
        r = demo_client.get(
            f"{base_url}/api/community/rarity-lookup",
            params={"make": "Toyota", "model": "Corolla", "vehicle_type": "Car"},
        )
        assert r.status_code == 200
        rarity = r.json().get("rarity")
        assert rarity is not None
        assert "tier" in rarity and "score" in rarity and "count" in rarity

    def test_rarity_lookup_empty_make(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/community/rarity-lookup", params={"make": ""})
        assert r.status_code == 200
        assert r.json() == {"rarity": None}

    def test_rarity_lookup_seeded_common(self, demo_client, base_url, seeded_civics):
        # After seeding 6 Civics they should not be legendary
        r = demo_client.get(
            f"{base_url}/api/community/rarity-lookup",
            params={"make": "Honda", "model": "Civic", "vehicle_type": "Car"},
        )
        assert r.status_code == 200
        rarity = r.json().get("rarity")
        assert rarity is not None
        assert rarity["count"] >= 6
        # 6 items -> base 24 (uncommon), Honda gets JDM boost +10 -> 34 rare
        assert rarity["tier"] in ("common", "uncommon", "rare"), f"got {rarity}"

    def test_spotlight_flags_returns_rarity(self, demo_client, base_url, seeded_civics):
        ids_csv = ",".join(seeded_civics)
        r = demo_client.get(f"{base_url}/api/community/spotlight-flags", params={"ids": ids_csv})
        assert r.status_code == 200
        data = r.json()
        for cid in seeded_civics:
            assert cid in data, f"missing id {cid} in spotlight-flags response"
            entry = data[cid]
            assert "rarity" in entry and entry["rarity"] is not None
            assert entry["rarity"]["count"] >= 6
            assert entry["rarity"]["tier"] in ("common", "uncommon", "rare")


# ---- Weekly Challenge -------------------------------------------------------

class TestChallenge:
    def test_challenge_shape_authenticated(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/community/challenge")
        assert r.status_code == 200
        d = r.json()
        for k in ("id", "title", "description", "icon", "unit", "kind", "target",
                  "total", "me", "percent", "completed", "contributors", "ends_at"):
            assert k in d, f"missing key {k} in {list(d.keys())}"
        assert isinstance(d["contributors"], list)
        assert d["kind"] in ("scan", "route")

    def test_challenge_guest_readable(self, api, base_url):
        # Guest (demo) login
        r = api.post(f"{base_url}/api/auth/demo")
        assert r.status_code == 200
        r = api.get(f"{base_url}/api/community/challenge")
        assert r.status_code == 200, f"guest should be able to read challenge: {r.status_code}"
        d = r.json()
        assert "total" in d and "target" in d

    def test_challenge_seeded_progress(self, demo_client, base_url, mongo, demo_user_id):
        # Read the active challenge first, then seed matching data
        r = demo_client.get(f"{base_url}/api/community/challenge")
        assert r.status_code == 200
        before = r.json()

        from datetime import datetime as _dt, timezone as _tz
        now = _dt.now(_tz.utc)
        now_iso = now.isoformat()
        active_id = before["id"]
        kind = before["kind"]
        seeded_car_ids = []
        seeded_route_ids = []

        try:
            if kind == "scan":
                # Determine what to seed based on challenge id
                # We'll seed 5 records matching. Determine make/vehicle_type/color.
                match_maker = None
                make = None
                vtype = "Car"
                color = "blue"
                if active_id == "exotic_hunt":
                    make = "Ferrari"
                elif active_id == "go_green":
                    make = "Tesla"
                elif active_id == "two_wheels":
                    make = "Honda"; vtype = "Motorcycle"
                elif active_id == "red_alert":
                    make = "Toyota"; color = "red"
                elif active_id == "keep_trucking":
                    make = "Ford"; vtype = "Truck"
                elif active_id == "jdm_week":
                    make = "Toyota"
                elif active_id == "german_week":
                    make = "BMW"
                else:
                    make = "Toyota"

                for _ in range(5):
                    cid = str(uuid.uuid4())
                    seeded_car_ids.append(cid)
                    mongo.car_records.insert_one({
                        "id": cid,
                        "user_id": demo_user_id,
                        "make": make,
                        "model": "Test",
                        "vehicle_type": vtype,
                        "color": color,
                        "sprite_image": "data:image/png;base64,iVBOR",
                        "collected": True,
                        "created_at": now_iso,
                    })
            else:  # route
                # Seed 5 routes for the demo user in the current week
                tag_needed = None
                if active_id == "scenic_week":
                    tag_needed = "scenic"
                for _ in range(5):
                    rid = str(uuid.uuid4())
                    seeded_route_ids.append(rid)
                    doc = {
                        "id": rid,
                        "user_id": demo_user_id,
                        "name": "TEST Route",
                        "distance_km": 20.0,
                        "created_at": now_iso,
                        "points": [],
                    }
                    if tag_needed:
                        doc["tags"] = [tag_needed]
                    mongo.routes.insert_one(doc)

            # Fetch again and verify total went up
            r = demo_client.get(f"{base_url}/api/community/challenge")
            assert r.status_code == 200
            after = r.json()
            # It's the same challenge id (deterministic ISO week)
            assert after["id"] == active_id
            assert after["total"] > before["total"], f"total should increase: before {before['total']} after {after['total']}"
            # me reflects demo user's contribution
            assert after["me"] >= before.get("me", 0)
            # demo user should show up in contributors
            demo_ids = [c["user_id"] for c in after["contributors"]]
            assert demo_user_id in demo_ids, f"demo user missing from contributors {demo_ids}"
        finally:
            if seeded_car_ids:
                mongo.car_records.delete_many({"id": {"$in": seeded_car_ids}})
            if seeded_route_ids:
                mongo.routes.delete_many({"id": {"$in": seeded_route_ids}})
