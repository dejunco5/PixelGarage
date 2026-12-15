"""Iteration 135 — Badge Earned Detail + timezone audit follow-ups.

Covers:
  * GET /api/profile returns an `earned_at` key on every badge (ISO UTC for
    badges earned after this change; null for pre-existing badges) — exercised
    via the seeded mobiletester account (no fresh registration, keeps us
    clear of REGISTER_MAX_PER_IP).
  * services.gamification.apply_badges() stamps badge_earned_at only for
    NEWLY earned badges and leaves existing stamps alone — exercised by
    seeding a throwaway user doc straight into mongo (no HTTP register).
  * services.notifications.notify_streak_risk() no longer says "midnight UTC"
    (copy change to "before the day ends").
  * services.quests._check_route("route_weekend") judges by the user's LOCAL
    weekday, not UTC.
"""
import os
import sys
import uuid
import asyncio
from datetime import datetime, timezone

import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import run_app_coro  # noqa: E402

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

TINY_PNG = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAA"
    "C0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


def _run(coro):
    return asyncio.run(coro)


@pytest.fixture()
def seeded_user():
    """Insert a bare user document directly in mongo, yield its user_id, then
    clean up. Avoids hitting the public /register rate limit (REGISTER_MAX_PER_IP)."""
    uid = f"TEST_iter135_{uuid.uuid4().hex[:10]}"
    email = f"iter135_{uid}@example.com"

    async def _setup():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].users.insert_one({
                "user_id": uid,
                "email": email,
                "name": "TEST Iter135",
                "auth_provider": "email",
                "email_verified": True,
                "earned_badges": [],
                "badge_earned_at": {},
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        finally:
            c.close()

    async def _teardown():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            dbh = c[DB_NAME]
            await dbh.car_records.delete_many({"user_id": uid})
            await dbh.routes.delete_many({"user_id": uid})
            await dbh.notifications.delete_many({"user_id": uid})
            await dbh.notification_log.delete_many({"user_id": uid})
            await dbh.users.delete_one({"user_id": uid})
        finally:
            c.close()

    _run(_setup())
    yield uid
    _run(_teardown())


# ---------- 1. GET /api/profile returns earned_at on each badge ----------
class TestProfileEarnedAtShape:
    def test_profile_badges_include_earned_at_key(self):
        """Use seeded mobiletester (10 pre-existing earned badges, all null
        earned_at) — perfect for exercising the serialization contract on both
        earned+null and unearned rows."""
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        r = s.post(f"{BASE_URL}/api/auth/login",
                   json={"email": "mobiletester@example.com", "password": "Mobile1234!"})
        assert r.status_code == 200, f"seeded login failed: {r.status_code} {r.text}"
        csrf = s.cookies.get("csrf_token")
        if csrf:
            s.headers.update({"X-CSRF-Token": csrf})
        pr = s.get(f"{BASE_URL}/api/profile")
        assert pr.status_code == 200, pr.text
        data = pr.json()
        assert "badges" in data and isinstance(data["badges"], list) and data["badges"]
        earned = [b for b in data["badges"] if b.get("earned")]
        unearned = [b for b in data["badges"] if not b.get("earned")]
        # Contract: key is present on every row (including unearned).
        for b in data["badges"]:
            assert "earned_at" in b, f"earned_at missing on {b.get('id')}"
            v = b["earned_at"]
            assert v is None or isinstance(v, str)
            if isinstance(v, str):
                datetime.fromisoformat(v.replace("Z", "+00:00"))
        # Mobiletester's legacy earned badges were pre-feature, so their
        # earned_at should be null.
        assert earned, "mobiletester expected to have earned badges"
        legacy_nulls = sum(1 for b in earned if b["earned_at"] is None)
        assert legacy_nulls >= 1, (
            f"expected at least one legacy earned badge with null earned_at; got {earned}"
        )


# ---------- 2. apply_badges stamps NEW badges only, preserves existing ----------
class TestApplyBadgesStamps:
    def test_new_badge_gets_stamp_existing_kept(self, seeded_user):
        async def _scenario():
            from services.gamification import apply_badges
            uid = seeded_user
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                dbh = c[DB_NAME]
                legacy_badge = "first_scan"
                # Pre-seed: already earned (no stamp) + a collected vehicle so
                # evaluate_badges returns at least first_scan and type_cars.
                await dbh.users.update_one(
                    {"user_id": uid},
                    {"$set": {"earned_badges": [legacy_badge], "badge_earned_at": {}}},
                )
                now_iso = datetime.now(timezone.utc).isoformat()
                await dbh.car_records.insert_one({
                    "id": str(uuid.uuid4()), "user_id": uid, "make": "Porsche",
                    "model": "911", "vehicle_type": "Car", "color": "Red",
                    "owned": True, "collected": True, "created_at": now_iso,
                    "original_image": TINY_PNG, "sprite_image": TINY_PNG,
                })
                user_doc = await dbh.users.find_one({"user_id": uid})
                await apply_badges(user_doc)
                after = await dbh.users.find_one(
                    {"user_id": uid},
                    {"_id": 0, "earned_badges": 1, "badge_earned_at": 1},
                )
                earned = set(after.get("earned_badges") or [])
                stamps = after.get("badge_earned_at") or {}
                # Legacy badge still earned but STILL unstamped.
                assert legacy_badge in earned
                assert legacy_badge not in stamps, (
                    f"existing-without-stamp badge got a retroactive stamp: {stamps}"
                )
                # At least one NEW badge was earned and all new ones carry a stamp.
                new_ids = earned - {legacy_badge}
                assert new_ids, f"expected new badges, got only {earned}"
                for bid in new_ids:
                    assert bid in stamps, f"new badge {bid} missing stamp: {stamps}"
                    datetime.fromisoformat(stamps[bid].replace("Z", "+00:00"))
            finally:
                c.close()

        run_app_coro(_scenario)

    def test_existing_stamp_is_not_overwritten(self, seeded_user):
        async def _scenario():
            from services.gamification import apply_badges
            uid = seeded_user
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                dbh = c[DB_NAME]
                frozen = "2024-01-01T00:00:00+00:00"
                await dbh.users.update_one(
                    {"user_id": uid},
                    {"$set": {
                        "earned_badges": ["first_scan"],
                        "badge_earned_at": {"first_scan": frozen},
                    }},
                )
                now_iso = datetime.now(timezone.utc).isoformat()
                await dbh.car_records.insert_one({
                    "id": str(uuid.uuid4()), "user_id": uid, "make": "Ferrari",
                    "model": "F40", "vehicle_type": "Car", "color": "Red",
                    "owned": True, "collected": True, "created_at": now_iso,
                    "original_image": TINY_PNG, "sprite_image": TINY_PNG,
                })
                user_doc = await dbh.users.find_one({"user_id": uid})
                await apply_badges(user_doc)
                after = await dbh.users.find_one(
                    {"user_id": uid}, {"_id": 0, "badge_earned_at": 1}
                )
                stamps = after.get("badge_earned_at") or {}
                assert stamps.get("first_scan") == frozen, (
                    f"existing stamp was overwritten: {stamps.get('first_scan')!r} vs {frozen!r}"
                )
            finally:
                c.close()

        run_app_coro(_scenario)


# ---------- 3. Streak-risk notification copy no longer says "midnight UTC" ----------
class TestStreakRiskCopy:
    def test_body_uses_day_ends_wording(self, seeded_user):
        async def _scenario():
            from services.notifications import notify_streak_risk
            uid = seeded_user
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                dbh = c[DB_NAME]
                await notify_streak_risk(uid, "2026-12-09", ["quest"], 0, 5)
                doc = await dbh.notifications.find_one({"user_id": uid, "type": "streak_risk"})
                assert doc is not None, "streak_risk notification not written"
                body = doc.get("body") or ""
                assert "midnight UTC" not in body, f"Old copy still present: {body!r}"
                assert "before the day ends" in body, f"Expected new copy, got: {body!r}"
            finally:
                c.close()

        run_app_coro(_scenario)

    def test_zero_streak_variant_also_updated(self, seeded_user):
        async def _scenario():
            from services.notifications import notify_streak_risk
            uid = seeded_user
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                dbh = c[DB_NAME]
                await notify_streak_risk(uid, "2026-12-10", [])
                doc = await dbh.notifications.find_one({"user_id": uid, "type": "streak_risk"})
                assert doc is not None
                body = doc.get("body") or ""
                assert "midnight UTC" not in body
                assert "before the day ends" in body
            finally:
                c.close()

        run_app_coro(_scenario)


# ---------- 4. _check_route("route_weekend") uses LOCAL weekday ----------
class TestWeekendRouteLocal:
    """Anchor dates (verified):
      * 2026-12-04 = Fri, 2026-12-05 = Sat, 2026-12-06 = Sun, 2026-12-07 = Mon.
    """

    def test_fri_night_local_in_america_is_not_weekend(self):
        """Fri 22:00 Los Angeles = Sat 06:00 UTC. Under UTC this was weekend;
        the local-aware fix returns False."""
        from services.quests import _check_route
        route = {"driven_at": "2026-12-05T06:00:00+00:00"}
        user = {"timezone": "America/Los_Angeles"}
        assert _check_route("route_weekend", route, user) is False

    def test_mon_early_local_in_tokyo_is_not_weekend(self):
        """Mon 00:30 Tokyo = Sun 15:30 UTC. UTC would say weekend; local is
        Monday => False."""
        from services.quests import _check_route
        route = {"driven_at": "2026-12-06T15:30:00+00:00"}
        user = {"timezone": "Asia/Tokyo"}
        assert _check_route("route_weekend", route, user) is False

    def test_actual_saturday_local_is_weekend(self):
        from services.quests import _check_route
        # Sat 12:00 LA == Sat 20:00 UTC.
        route = {"driven_at": "2026-12-05T20:00:00+00:00"}
        user = {"timezone": "America/Los_Angeles"}
        assert _check_route("route_weekend", route, user) is True

    def test_missing_timezone_falls_back_to_utc(self):
        from services.quests import _check_route
        route = {"driven_at": "2026-12-05T12:00:00+00:00"}  # Sat UTC
        assert _check_route("route_weekend", route, {}) is True
