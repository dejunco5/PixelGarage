"""Iteration 94 — Quest Reroll endpoint, Streak Milestone badges, rare-quest XP,
Holiday Hunts (8 total incl. lunar/oktoberfest/nye), and native-camera regression
checks. Aligned with review-request contract."""
import os
import uuid
import pytest
import requests
from datetime import datetime, timezone

from services.quests import (
    ensure_today, reroll_quest, evaluate_quests, SCAN_QUESTS, ROUTE_QUESTS,
    RARE_QUEST_IDS, QUEST_BY_ID,
)
from services.leveling import compute_xp
from badges import BADGES, evaluate_badges, badge_progress
from hunts import HUNT_DEFS
from holidays import active_holiday
from pymongo import MongoClient

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

# Sync mongo handle for direct state manipulation in tests (avoids motor's
# thread-executor tied to a closed event loop when we call asyncio.run inline).
_sync_db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


# ----------------------------- Unit-level tests -------------------------------
class TestHuntCatalogue:
    def test_eight_hunts_defined(self):
        expected = {"halloween", "christmas", "stpatricks", "holi", "diwali",
                    "lunar", "oktoberfest", "nye"}
        assert set(HUNT_DEFS.keys()) == expected
        assert len(HUNT_DEFS) == 8

    def test_new_hunts_have_correct_titles(self):
        assert HUNT_DEFS["lunar"]["title"] == "Lunar Parade"
        assert HUNT_DEFS["oktoberfest"]["title"] == "Autobahn Fest"
        assert HUNT_DEFS["nye"]["title"] == "Countdown Cruise"

    def test_new_hunts_have_steps(self):
        for hid in ("lunar", "oktoberfest", "nye"):
            steps = HUNT_DEFS[hid]["steps"]
            assert len(steps) >= 1
            for s in steps:
                assert {"id", "text", "kind", "params", "target"} <= s.keys()
                assert isinstance(s["target"], int) and s["target"] >= 1

    def test_pg_holiday_override_not_set(self):
        assert not os.environ.get("PG_HOLIDAY_OVERRIDE", "").strip(), \
            "PG_HOLIDAY_OVERRIDE must NOT be set on the running server"


class TestStreakBadgeCatalogue:
    def test_streak_badges_defined(self):
        ids = {b["id"] for b in BADGES}
        assert "quest_streak_7" in ids
        assert "quest_streak_30" in ids

    def test_streak_badge_definitions(self):
        by_id = {b["id"]: b for b in BADGES}
        assert by_id["quest_streak_7"]["name"] == "Streak Keeper"
        assert by_id["quest_streak_7"]["tier"] == "gold"
        assert by_id["quest_streak_30"]["name"] == "Streak Legend"
        assert by_id["quest_streak_30"]["tier"] == "diamond"

    def test_streak_badges_awarded_by_evaluate_badges(self):
        # No records/routes; just streak-best drives keepsake badges.
        earned7 = evaluate_badges([], [], quest_streak_best=7)
        assert "quest_streak_7" in earned7
        assert "quest_streak_30" not in earned7
        earned30 = evaluate_badges([], [], quest_streak_best=30)
        assert "quest_streak_7" in earned30
        assert "quest_streak_30" in earned30
        earned6 = evaluate_badges([], [], quest_streak_best=6)
        assert "quest_streak_7" not in earned6

    def test_streak_badge_progress(self):
        prog = badge_progress([], [], 0, 0, 0, [], quest_streak_best=3)
        assert prog["quest_streak_7"] == {"current": 3, "target": 7}
        assert prog["quest_streak_30"] == {"current": 3, "target": 30}


class TestRareQuestXP:
    def test_rare_quest_ids_count(self):
        assert len(RARE_QUEST_IDS) == 13

    def test_all_rare_ids_exist_in_catalogue(self):
        for qid in RARE_QUEST_IDS:
            assert qid in QUEST_BY_ID, f"RARE_QUEST_IDS references missing quest {qid}"

    def test_compute_xp_adds_15_per_rare(self):
        base = compute_xp([], [], quests_completed=0, events_created=0,
                          checkins=0, rarities=[], rare_quests_completed=0)
        with_rares = compute_xp([], [], quests_completed=0, events_created=0,
                                checkins=0, rarities=[], rare_quests_completed=3)
        assert with_rares - base == 45  # 15 * 3


# ------------------------- HTTP endpoint contract tests -----------------------
class TestQuestsTodayEndpoint:
    def test_quests_today_has_reroll_used(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/quests/today")
        assert r.status_code == 200
        data = r.json()
        assert "reroll_used" in data
        assert isinstance(data["reroll_used"], bool)
        assert "quests" in data and len(data["quests"]) == 2
        assert {q["cat"] for q in data["quests"]} == {"scan", "route"}


class TestRerollEndpoint:
    """Reroll happy-path + edge cases on a fresh throwaway user."""

    def _reset_state(self, session):
        """Force today's quest state to a fresh un-done pair so we can reroll."""
        r = session.get(f"{BASE_URL}/api/quests/today")
        assert r.status_code == 200
        me = session.get(f"{BASE_URL}/api/auth/me").json()
        uid = me.get("user_id") or me.get("id")
        _sync_db.users.update_one({"user_id": uid}, {"$unset": {"quest_state": ""}})
        r2 = session.get(f"{BASE_URL}/api/quests/today")
        assert r2.status_code == 200
        return r2.json(), uid

    def test_reroll_happy_path(self, fresh_user_client):
        data, uid = self._reset_state(fresh_user_client)
        scan_before = next(q for q in data["quests"] if q["cat"] == "scan")
        assert data["reroll_used"] is False

        r = fresh_user_client.post(f"{BASE_URL}/api/quests/reroll",
                                    json={"cat": "scan"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["reroll_used"] is False  # route quest still has its own reroll
        assert "date" in body
        assert len(body["quests"]) == 2
        scan_after = next(q for q in body["quests"] if q["cat"] == "scan")
        assert scan_after["id"] != scan_before["id"]

        r2 = fresh_user_client.get(f"{BASE_URL}/api/quests/today")
        assert r2.status_code == 200
        scan_final = next(q for q in r2.json()["quests"] if q["cat"] == "scan")
        assert scan_final["id"] == scan_after["id"]

    def test_reroll_once_per_quest(self, fresh_user_client):
        self._reset_state(fresh_user_client)
        r1 = fresh_user_client.post(f"{BASE_URL}/api/quests/reroll", json={"cat": "route"})
        assert r1.status_code == 200
        again = fresh_user_client.post(f"{BASE_URL}/api/quests/reroll", json={"cat": "route"})
        assert again.status_code == 400
        assert "already" in again.json()["detail"].lower()
        r2 = fresh_user_client.post(f"{BASE_URL}/api/quests/reroll", json={"cat": "scan"})
        assert r2.status_code == 200
        assert r2.json()["reroll_used"] is True

    def test_reroll_bad_cat_400(self, fresh_user_client):
        self._reset_state(fresh_user_client)
        r = fresh_user_client.post(f"{BASE_URL}/api/quests/reroll",
                                    json={"cat": "bogus"})
        assert r.status_code == 400
        assert "invalid" in r.json()["detail"].lower()

    def test_reroll_completed_quest_400(self, fresh_user_client):
        """Force-mark the scan quest done, then try to reroll it -> 400."""
        _, uid = self._reset_state(fresh_user_client)
        u = _sync_db.users.find_one({"user_id": uid}, {"_id": 0, "quest_state": 1})
        state = u["quest_state"]
        for q in state["quests"]:
            if q["cat"] == "scan":
                q["done"] = True
        _sync_db.users.update_one({"user_id": uid}, {"$set": {"quest_state": state}})

        r = fresh_user_client.post(f"{BASE_URL}/api/quests/reroll",
                                    json={"cat": "scan"})
        assert r.status_code == 400
        assert "completed" in r.json()["detail"].lower()

    def test_reroll_guest_400(self, base_url):
        """Demo/guest session must be blocked (guest branch returns 400 msg)."""
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        r = s.post(f"{base_url}/api/auth/demo")
        assert r.status_code == 200, r.text
        # The demo_readonly middleware short-circuits guest POST/PUT/DELETE with
        # 403 {code:demo_readonly}, EXCEPT auth endpoints. /api/quests/reroll
        # is NOT an auth endpoint, so the middleware runs first -> 403.
        # Either 400 (guest branch) or 403 (readonly) is acceptable per spec —
        # both correctly deny the guest. Verify it is NOT 200.
        r2 = s.post(f"{base_url}/api/quests/reroll", json={"cat": "scan"})
        assert r2.status_code in (400, 403), r2.text


class TestHuntsActiveEndpoint:
    def test_hunts_active_reflects_current_holiday(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/hunts/active")
        assert r.status_code == 200
        data = r.json()
        assert "active" in data
        # July 2026 has no active holiday -> null. If any test env has one,
        # verify it matches the current active holiday's hunt (if defined).
        now_holiday = active_holiday()
        if now_holiday and now_holiday["id"] in HUNT_DEFS:
            assert data["active"] is not None
            assert data["active"]["id"] == now_holiday["id"]
            assert data["active"]["title"] == HUNT_DEFS[now_holiday["id"]]["title"]
        else:
            assert data["active"] is None
