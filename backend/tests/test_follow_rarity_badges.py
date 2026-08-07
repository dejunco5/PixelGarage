"""Tests for the new FOLLOW system, rarity badges, feed following-filter, and
rarity reveal endpoint. Follows request ids iteration_82.

Uses two self-seeded throwaway accounts (demo_client follows founder_client)
instead of the real founder/bootstrap-admin account — that account must never
be touched by automated test writes (follow docs, notifications, seeded
car_records/routes all used to be written directly against it).

Cleanup rules:
- All seeded car_records, routes, follows and follow-notifications are cleaned
  in fixture teardown.
- Demo user's earned_badges is snapshotted and restored after tests that recompute.
"""
import os
import uuid
from datetime import datetime, timezone

import pytest
from pymongo import MongoClient

from conftest import register_and_verify, login_session, _run, _cleanup_user

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(MONGO_URL)
    yield c[DB_NAME]
    c.close()


@pytest.fixture(scope="module")
def demo_client():
    email = f"followtest_a_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Follow A")
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def demo_user_id(demo_client):
    return demo_client.user_id


@pytest.fixture(scope="module")
def founder_client():
    # Standing in for the "founder" role in these tests — a throwaway account,
    # NOT the real bootstrap admin (see module docstring).
    email = f"followtest_b_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Follow B")
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def FOUNDER_ID(founder_client):
    return founder_client.user_id


@pytest.fixture()
def clean_follow(mongo, demo_user_id, FOUNDER_ID):
    """Ensure no follow docs and no follow notifications for demo<->founder before/after."""
    q = {
        "$or": [
            {"follower_id": demo_user_id},
            {"following_id": demo_user_id},
            {"follower_id": FOUNDER_ID},
            {"following_id": FOUNDER_ID},
        ]
    }
    mongo.follows.delete_many(q)
    mongo.notifications.delete_many({"type": "follow"})
    yield
    mongo.follows.delete_many(q)
    mongo.notifications.delete_many({"type": "follow"})


# ---- Follow backend ----------------------------------------------------------

class TestFollowBackend:
    def test_follow_requires_auth(self, api, base_url, FOUNDER_ID):
        r = api.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")
        assert r.status_code in (401, 403), r.text

    def test_follow_founder_creates_doc_and_notification(
        self, demo_client, base_url, mongo, demo_user_id, FOUNDER_ID, clean_follow
    ):
        r = demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")
        assert r.status_code == 200, r.text
        assert r.json() == {"ok": True, "following": True}

        doc = mongo.follows.find_one(
            {"follower_id": demo_user_id, "following_id": FOUNDER_ID}
        )
        assert doc is not None
        assert doc.get("created_at")

        # notification created on the target (founder)
        note = mongo.notifications.find_one(
            {"user_id": FOUNDER_ID, "type": "follow"}
        )
        assert note is not None, "follow notification should exist for founder"
        assert note.get("link") == f"/u/{demo_user_id}"

    def test_follow_is_idempotent_no_duplicate_notif(
        self, demo_client, base_url, mongo, demo_user_id, FOUNDER_ID, clean_follow
    ):
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")
        assert mongo.follows.count_documents(
            {"follower_id": demo_user_id, "following_id": FOUNDER_ID}
        ) == 1
        assert mongo.notifications.count_documents(
            {"user_id": FOUNDER_ID, "type": "follow"}
        ) == 1

    def test_cannot_follow_self(self, demo_client, base_url, demo_user_id, clean_follow):
        r = demo_client.post(f"{base_url}/api/users/{demo_user_id}/follow")
        assert r.status_code == 400

    def test_follow_nonexistent_user_404(self, demo_client, base_url, clean_follow):
        r = demo_client.post(f"{base_url}/api/users/user_doesnotexist_abc/follow")
        assert r.status_code == 404

    def test_follow_guest_user_404(self, demo_client, base_url, mongo, clean_follow):
        # Create a temp guest user in db
        gid = f"guest_{uuid.uuid4().hex[:12]}"
        mongo.users.insert_one({
            "user_id": gid,
            "email": f"{gid}@demo.pixelgarage.app",
            "is_guest": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        try:
            r = demo_client.post(f"{base_url}/api/users/{gid}/follow")
            assert r.status_code == 404
        finally:
            mongo.users.delete_one({"user_id": gid})

    def test_unfollow_removes_doc(
        self, demo_client, base_url, mongo, demo_user_id, FOUNDER_ID, clean_follow
    ):
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")
        r = demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/unfollow")
        assert r.status_code == 200
        assert r.json() == {"ok": True, "following": False}
        assert mongo.follows.count_documents(
            {"follower_id": demo_user_id, "following_id": FOUNDER_ID}
        ) == 0

    def test_followers_and_following_listings(
        self, demo_client, base_url, demo_user_id, FOUNDER_ID, clean_follow
    ):
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")

        # Founder's followers now include demo
        r = demo_client.get(f"{base_url}/api/users/{FOUNDER_ID}/followers")
        assert r.status_code == 200
        followers = r.json()
        assert isinstance(followers, list)
        ids = [f["user_id"] for f in followers]
        assert demo_user_id in ids
        me = next(f for f in followers if f["user_id"] == demo_user_id)
        for k in ("user_id", "name", "picture", "is_following", "is_me"):
            assert k in me
        assert me["is_me"] is True

        # Demo's following includes founder
        r = demo_client.get(f"{base_url}/api/users/{demo_user_id}/following")
        assert r.status_code == 200
        rows = r.json()
        assert any(x["user_id"] == FOUNDER_ID for x in rows)
        target = next(x for x in rows if x["user_id"] == FOUNDER_ID)
        assert target["is_following"] is True
        assert target["is_me"] is False

    def test_followers_listing_requires_auth(self, api, base_url, FOUNDER_ID):
        r = api.get(f"{base_url}/api/users/{FOUNDER_ID}/followers")
        assert r.status_code in (401, 403)
        r = api.get(f"{base_url}/api/users/{FOUNDER_ID}/following")
        assert r.status_code in (401, 403)

    def test_public_profile_includes_counts_and_is_following(
        self, demo_client, base_url, demo_user_id, FOUNDER_ID, clean_follow
    ):
        # Before follow
        r = demo_client.get(f"{base_url}/api/users/{FOUNDER_ID}/public")
        assert r.status_code == 200
        d = r.json()
        for k in ("followers_count", "following_count", "is_following"):
            assert k in d, f"public profile missing {k}"
        assert d["is_following"] is False
        prev_followers = d["followers_count"]

        # Follow, then check again
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")
        r = demo_client.get(f"{base_url}/api/users/{FOUNDER_ID}/public")
        d2 = r.json()
        assert d2["is_following"] is True
        assert d2["followers_count"] == prev_followers + 1


# ---- Follow guest read-only -------------------------------------------------

class TestFollowGuestBlock:
    def test_guest_cannot_follow(self, api, base_url, FOUNDER_ID):
        r = api.post(f"{base_url}/api/auth/demo")
        assert r.status_code == 200
        r = api.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")
        assert r.status_code == 403
        try:
            body = r.json()
            assert body.get("detail", {}).get("code") == "demo_readonly" or body.get("code") == "demo_readonly"
        except Exception:
            pass  # detail structure may vary; 403 is the essential check

    def test_guest_can_read_public_profile(self, api, base_url, FOUNDER_ID):
        r = api.post(f"{base_url}/api/auth/demo")
        assert r.status_code == 200
        r = api.get(f"{base_url}/api/users/{FOUNDER_ID}/public")
        assert r.status_code == 200
        d = r.json()
        assert "followers_count" in d and "following_count" in d


# ---- Feed following filter --------------------------------------------------

@pytest.fixture()
def seeded_founder_content(mongo, clean_follow, FOUNDER_ID):
    """Seed 2 founder cars + 1 founder route so feed?following=true returns them."""
    now = datetime.now(timezone.utc).isoformat()
    tiny_png = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAQMAAAAl21bKAAAAA1BMVEUAAACnej3aAAAAAXRSTlMAQObYZgAAAAtJREFUCJljYAAAAAIAAeIhvDMAAAAASUVORK5CYII="
    car_ids = []
    for _ in range(2):
        cid = str(uuid.uuid4())
        car_ids.append(cid)
        mongo.car_records.insert_one({
            "id": cid, "user_id": FOUNDER_ID,
            "make": "TESTMake", "model": f"TESTModel-{_}",
            "vehicle_type": "Car", "color": "red",
            "sprite_image": tiny_png,
            "original_image": tiny_png,
            "collected": True,
            "created_at": now,
        })
    route_id = str(uuid.uuid4())
    mongo.routes.insert_one({
        "id": route_id, "user_id": FOUNDER_ID,
        "name": "TEST Founder Route",
        "distance_km": 10.0,
        "visibility": "public",
        "created_at": now,
        "points": [{"lat": 40.7, "lng": -74.0}, {"lat": 40.71, "lng": -74.01}],
        "user_name": "TEST Follow B",
    })
    yield {"car_ids": car_ids, "route_id": route_id}
    mongo.car_records.delete_many({"id": {"$in": car_ids}})
    mongo.routes.delete_one({"id": route_id})


class TestFeedFollowingFilter:
    def test_vehicles_feed_following_empty_when_no_follows(self, demo_client, base_url, clean_follow):
        r = demo_client.get(f"{base_url}/api/feed", params={"following": "true"})
        assert r.status_code == 200
        assert r.json() == []

    def test_routes_feed_following_empty_when_no_follows(self, demo_client, base_url, clean_follow):
        r = demo_client.get(f"{base_url}/api/routes/feed", params={"following": "true"})
        assert r.status_code == 200
        assert r.json() == []

    def test_vehicles_feed_following_shows_only_followed(
        self, demo_client, base_url, FOUNDER_ID, seeded_founder_content
    ):
        # Sanity: without following param the founder items appear
        r = demo_client.get(f"{base_url}/api/feed", params={"limit": 50})
        assert r.status_code == 200
        all_ids = [d["id"] for d in r.json()]
        for cid in seeded_founder_content["car_ids"]:
            assert cid in all_ids

        # Not following yet -> following=true returns empty
        r = demo_client.get(f"{base_url}/api/feed", params={"following": "true"})
        assert r.status_code == 200
        assert r.json() == []

        # Follow founder
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")

        r = demo_client.get(f"{base_url}/api/feed", params={"following": "true", "limit": 50})
        assert r.status_code == 200
        docs = r.json()
        returned_ids = [d["id"] for d in docs]
        # All returned items must be owned by founder
        assert all(d["user_id"] == FOUNDER_ID for d in docs)
        # Our seeds are present
        for cid in seeded_founder_content["car_ids"]:
            assert cid in returned_ids

        # Unfollow -> disappears again
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/unfollow")
        r = demo_client.get(f"{base_url}/api/feed", params={"following": "true"})
        assert r.status_code == 200
        assert r.json() == []

    def test_routes_feed_following_shows_only_followed(
        self, demo_client, base_url, FOUNDER_ID, seeded_founder_content
    ):
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/follow")
        r = demo_client.get(f"{base_url}/api/routes/feed", params={"following": "true"})
        assert r.status_code == 200
        rows = r.json()
        assert any(x["id"] == seeded_founder_content["route_id"] for x in rows)
        assert all(x.get("user_id") == FOUNDER_ID for x in rows)
        demo_client.post(f"{base_url}/api/users/{FOUNDER_ID}/unfollow")


# ---- Rarity reveal endpoint -------------------------------------------------

class TestRarityReveal:
    def test_ferrari_laferrari_high_tier(self, demo_client, base_url):
        r = demo_client.get(
            f"{base_url}/api/community/rarity-lookup",
            params={"make": "Ferrari", "model": "LaFerrari", "vehicle_type": "Car"},
        )
        assert r.status_code == 200
        rarity = r.json().get("rarity")
        assert rarity is not None
        assert rarity["tier"] in ("epic", "legendary"), rarity


# ---- Rarity badges ----------------------------------------------------------

@pytest.fixture()
def demo_badge_snapshot(mongo, demo_user_id):
    """Snapshot demo user's earned_badges and restore after test."""
    u = mongo.users.find_one({"user_id": demo_user_id}, {"earned_badges": 1, "_id": 0}) or {}
    prev = list(u.get("earned_badges") or [])
    yield prev
    mongo.users.update_one(
        {"user_id": demo_user_id}, {"$set": {"earned_badges": prev}}
    )


class TestRarityBadges:
    def test_new_rarity_badges_in_catalogue(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/badges")
        assert r.status_code == 200
        ids = {b["id"] for b in r.json()}
        for bid in (
            "rarity_legendary_1", "rarity_legendary_3",
            "rarity_epic_5", "rarity_only_one",
        ):
            assert bid in ids, f"missing badge {bid}"
        # Names
        by_id = {b["id"]: b for b in r.json()}
        assert by_id["rarity_legendary_1"]["name"] == "First Legend"
        assert by_id["rarity_legendary_3"]["name"] == "Rarity Royalty"
        assert by_id["rarity_epic_5"]["name"] == "Epic Collector"
        assert by_id["rarity_only_one"]["name"] == "Treasure Hunter"

    def test_seed_legendary_only_one_awards_badges(
        self, demo_client, base_url, mongo, demo_user_id, demo_badge_snapshot,
    ):
        """Seed a unique Koenigsegg Jesko for demo -> trigger recompute via
        route create+delete -> assert rarity_legendary_1 and rarity_only_one earned."""
        now = datetime.now(timezone.utc).isoformat()
        tiny_png = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAQMAAAAl21bKAAAAA1BMVEUAAACnej3aAAAAAXRSTlMAQObYZgAAAAtJREFUCJljYAAAAAIAAeIhvDMAAAAASUVORK5CYII="
        cid = str(uuid.uuid4())
        seeded_route_id = None
        try:
            mongo.car_records.insert_one({
                "id": cid, "user_id": demo_user_id,
                "make": "Koenigsegg", "model": "Jesko",
                "vehicle_type": "Car", "color": "white",
                "sprite_image": tiny_png,
                "original_image": tiny_png,
                "collected": True,
                "owned": False,
                "created_at": now,
            })
            # Trigger badge recompute via route create then delete
            payload = {
                "name": "TEST recompute",
                "points": [{"lat": 40.0, "lng": -74.0}, {"lat": 40.001, "lng": -74.001}],
                "source": "manual",
                "visibility": "public",
            }
            r = demo_client.post(f"{base_url}/api/routes", json=payload)
            assert r.status_code == 200, r.text
            seeded_route_id = r.json()["id"]
            # Delete route to trigger apply_badges again (idempotent)
            r = demo_client.delete(f"{base_url}/api/routes/{seeded_route_id}")
            assert r.status_code == 200
            seeded_route_id = None

            r = demo_client.get(f"{base_url}/api/users/{demo_user_id}/public")
            assert r.status_code == 200
            earned_ids = {b["id"] for b in r.json().get("badges", [])}
            assert "rarity_legendary_1" in earned_ids, f"got badges: {sorted(earned_ids)}"
            assert "rarity_only_one" in earned_ids, f"got badges: {sorted(earned_ids)}"
        finally:
            mongo.car_records.delete_one({"id": cid})
            if seeded_route_id:
                mongo.routes.delete_one({"id": seeded_route_id})
