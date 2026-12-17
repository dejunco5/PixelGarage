"""Timezone-local evaluation for time-based badges (iter 134).

Verifies the fix made in `badges.py` — `evaluate_badges(..., tz=...)` now
converts each record's `created_at` to the user's local IANA zone before
reading hour / weekday / month / date, so pre-midnight scans in NY local time
don't wrongly earn `night_owl` when their UTC hour is after midnight.

Also smoke-checks that `services/gamification.apply_badges` reads the user's
`timezone` field from the DB and forwards it to `evaluate_badges`.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from conftest import run_app_coro  # noqa: E402

import badges  # noqa: E402  pure-Python module; safe to import directly
from badges import evaluate_badges  # noqa: E402


# ---- Helpers ----------------------------------------------------------------

def _rec(created_at, make="honda", model="civic", vehicle_type="car", **extra):
    base = {
        "make": make,
        "model": model,
        "vehicle_type": vehicle_type,
        "created_at": created_at,
    }
    base.update(extra)
    return base


# =============================================================================
# night_owl — local hour < 5
# =============================================================================

class TestNightOwlLocal:
    def test_premidnight_ny_utc_after_midnight_does_not_earn_night_owl(self):
        # 2026-06-16T03:30:00Z = 2026-06-15 23:30 America/New_York (EDT -04:00)
        # Before the fix this wrongly awarded night_owl; now it must NOT.
        records = [_rec("2026-06-16T03:30:00+00:00")]
        earned = evaluate_badges(records, tz="America/New_York")
        assert "night_owl" not in earned, "pre-midnight local scan must not earn Night Owl"

    def test_same_record_still_earns_night_owl_under_utc(self):
        # Backward-compat / sanity: under UTC fallback, 03:30 UTC == night_owl.
        records = [_rec("2026-06-16T03:30:00+00:00")]
        earned = evaluate_badges(records)  # tz=None -> UTC
        assert "night_owl" in earned

    def test_local_after_midnight_earns_night_owl(self):
        # 2026-06-16T05:30:00Z = 2026-06-16 01:30 America/New_York -> night_owl.
        records = [_rec("2026-06-16T05:30:00+00:00")]
        earned = evaluate_badges(records, tz="America/New_York")
        assert "night_owl" in earned

    def test_invalid_timezone_falls_back_to_utc(self):
        # Garbage tz value should not crash; must fall back to UTC.
        records = [_rec("2026-06-16T03:30:00+00:00")]
        earned = evaluate_badges(records, tz="Not/AReal_Zone")
        assert "night_owl" in earned  # UTC hour=3 -> night_owl under fallback

    def test_no_timezone_falls_back_to_utc(self):
        records = [_rec("2026-06-16T03:30:00+00:00")]
        earned = evaluate_badges(records, tz=None)
        assert "night_owl" in earned


# =============================================================================
# early_bird — 5 <= local hour < 8
# =============================================================================

class TestEarlyBirdLocal:
    def test_utc_1030_equals_0630_ny_earns_early_bird(self):
        # 10:30 UTC == 06:30 America/New_York (EDT) -> early_bird.
        records = [_rec("2026-06-16T10:30:00+00:00")]
        earned = evaluate_badges(records, tz="America/New_York")
        assert "early_bird" in earned
        assert "night_owl" not in earned

    def test_utc_0630_is_not_early_bird_in_ny(self):
        # 06:30 UTC == 02:30 America/New_York -> night_owl, NOT early_bird.
        records = [_rec("2026-06-16T06:30:00+00:00")]
        earned = evaluate_badges(records, tz="America/New_York")
        assert "early_bird" not in earned
        assert "night_owl" in earned


# =============================================================================
# weekend_warrior / holiday_spirit / new_year_rides — local weekday & month
# =============================================================================

class TestWeekendAndMonthLocal:
    def test_sunday_night_tokyo_is_not_monday_utc(self):
        # 2026-06-14 (Sun) 23:30 Asia/Tokyo == 2026-06-14T14:30:00Z (still Sun)
        # Sanity: Sunday local must still be weekend_warrior.
        records = [_rec("2026-06-14T14:30:00+00:00")]
        earned = evaluate_badges(records, tz="Asia/Tokyo")
        assert "weekend_warrior" in earned

    def test_sunday_evening_ny_is_still_weekend_under_ny(self):
        # 2026-06-14 (Sun) 23:00 NY (EDT) == 2026-06-15T03:00Z (Mon UTC).
        # Under UTC this wrongly reads Monday; under NY it stays Sunday.
        records = [_rec("2026-06-15T03:00:00+00:00")]
        earned_utc = evaluate_badges(records)
        earned_ny = evaluate_badges(records, tz="America/New_York")
        assert "weekend_warrior" not in earned_utc  # UTC Monday
        assert "weekend_warrior" in earned_ny

    def test_december_local_earns_holiday_spirit(self):
        # 2027-01-01T02:00Z == 2026-12-31 21:00 NY -> local month=12.
        records = [_rec("2027-01-01T02:00:00+00:00")]
        earned_ny = evaluate_badges(records, tz="America/New_York")
        earned_utc = evaluate_badges(records)
        assert "holiday_spirit" in earned_ny and "new_year_rides" not in earned_ny
        assert "new_year_rides" in earned_utc and "holiday_spirit" not in earned_utc

    def test_january_local_earns_new_year_rides(self):
        # 2026-12-01T02:00Z == 2026-11-30 21:00 NY (local Nov) -> neither badge.
        # Choose an unambiguous Jan local date instead.
        records = [_rec("2026-01-15T12:00:00+00:00")]
        earned = evaluate_badges(records, tz="America/New_York")
        assert "new_year_rides" in earned
        assert "holiday_spirit" not in earned


# =============================================================================
# Regression — non-time badges unaffected by tz
# =============================================================================

class TestNonTimeBadgesUnaffected:
    def _build_records(self):
        # 5 unique models across 5 makes, mixed types; one located scan.
        return [
            _rec("2026-06-16T15:00:00+00:00", make="ferrari", model="488",
                 vehicle_type="car", color="red", lat=40.7, lng=-74.0),
            _rec("2026-06-16T15:05:00+00:00", make="bmw", model="m3",
                 vehicle_type="car", color="blue"),
            _rec("2026-06-16T15:10:00+00:00", make="toyota", model="supra",
                 vehicle_type="car", color="white"),
            _rec("2026-06-16T15:15:00+00:00", make="tesla", model="model s",
                 vehicle_type="car", color="black"),
            _rec("2026-06-16T15:20:00+00:00", make="ford", model="mustang",
                 vehicle_type="car", color="yellow"),
        ]

    def test_scan_and_make_and_diversity_badges_same_across_tz(self):
        recs = self._build_records()
        earned_utc = evaluate_badges(recs)
        earned_ny = evaluate_badges(recs, tz="America/New_York")
        earned_tokyo = evaluate_badges(recs, tz="Asia/Tokyo")
        # Non-time badges that MUST match across timezones.
        non_time = {"first_scan", "scans_5", "unique_5", "makes_5",
                    "exotic_hunter", "italian_stallion", "electric_pioneer",
                    "american_muscle", "first_located", "rainbow_5"}
        for b in non_time:
            assert (b in earned_utc) == (b in earned_ny) == (b in earned_tokyo), \
                f"{b} differs across tz: utc={b in earned_utc}, ny={b in earned_ny}, tokyo={b in earned_tokyo}"

    def test_quest_streak_best_still_awarded(self):
        earned = evaluate_badges([], quest_streak_best=7, tz="America/New_York")
        assert "quest_streak_7" in earned
        earned30 = evaluate_badges([], quest_streak_best=30, tz="America/New_York")
        assert "quest_streak_30" in earned30

    def test_routes_badges_still_awarded(self):
        routes = [{"distance_km": 120, "source": "live"}]
        earned = evaluate_badges([], routes=routes, tz="America/New_York")
        assert "first_route" in earned
        assert "road_tripper" in earned
        assert "route_recorded" in earned


# =============================================================================
# Streak — counted on LOCAL dates
# =============================================================================

class TestStreakLocalDates:
    def test_two_utc_dates_collapse_to_one_local_day_in_ny(self):
        # Two scans on 2026-06-15 America/New_York local, which span two UTC dates.
        #   2026-06-15T15:00Z  == 11:00 NY (Mon 2026-06-15)
        #   2026-06-16T03:00Z  == 23:00 NY (Mon 2026-06-15)
        recs = [
            _rec("2026-06-15T15:00:00+00:00"),
            _rec("2026-06-16T03:00:00+00:00"),
        ]
        earned_utc = evaluate_badges(recs)
        earned_ny = evaluate_badges(recs, tz="America/New_York")
        # Under UTC these are two consecutive days -> no streak_3 either way.
        # The point: under NY they're the same local day. Neither should earn
        # streak_3 (needs 3 days). Both should at least be non-crashing.
        assert "streak_3" not in earned_utc
        assert "streak_3" not in earned_ny

    def test_three_consecutive_local_days_earns_streak_3(self):
        recs = [
            _rec("2026-06-15T15:00:00+00:00"),
            _rec("2026-06-16T15:00:00+00:00"),
            _rec("2026-06-17T15:00:00+00:00"),
        ]
        earned = evaluate_badges(recs, tz="America/New_York")
        assert "streak_3" in earned


# =============================================================================
# Wiring check — evaluate_badges accepts tz kwarg; helpers behave
# =============================================================================

class TestWiring:
    def test_resolve_zone_valid(self):
        from zoneinfo import ZoneInfo
        assert badges._resolve_zone("America/New_York") == ZoneInfo("America/New_York")

    def test_resolve_zone_invalid_falls_back_to_utc(self):
        from datetime import timezone as _tz
        assert badges._resolve_zone("Bogus/Zone") == _tz.utc
        assert badges._resolve_zone(None) == _tz.utc
        assert badges._resolve_zone("") == _tz.utc

    def test_to_local_treats_naive_as_utc(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        naive = datetime(2026, 6, 16, 3, 30)  # naive — treated as UTC
        local = badges._to_local(naive, ZoneInfo("America/New_York"))
        # 03:30 UTC -> 23:30 prev day NY
        assert local.hour == 23
        assert local.day == 15

    def test_evaluate_badges_signature_accepts_tz(self):
        import inspect
        sig = inspect.signature(evaluate_badges)
        assert "tz" in sig.parameters
        assert sig.parameters["tz"].default is None


# =============================================================================
# apply_badges reads & forwards the timezone field
# =============================================================================

class TestApplyBadgesForwardsTimezone:
    def test_apply_badges_passes_user_timezone_to_evaluate(self, monkeypatch):
        """apply_badges must read `timezone` from the user doc and pass it as tz=."""
        import asyncio
        import services.gamification as gam

        captured = {}

        # Stub DB layer on the module gam actually uses.
        class _Cursor:
            def __init__(self, items):
                self._items = items
            async def to_list(self, _n):
                return self._items

        class _Coll:
            def __init__(self, user_doc):
                self._user_doc = user_doc
            async def find_one(self, *a, **kw):
                return self._user_doc
            def find(self, *a, **kw):
                return _Cursor([])  # empty records / routes
            async def count_documents(self, *a, **kw):
                return 0
            async def update_one(self, *a, **kw):
                return None
            def aggregate(self, *a, **kw):
                return _Cursor([])
            async def distinct(self, *a, **kw):
                return []

        class _DB:
            def __init__(self, user_doc):
                self.users = _Coll(user_doc)
                self.car_records = _Coll(user_doc)
                self.routes = _Coll(user_doc)
                self.events = _Coll(user_doc)
                self.event_checkins = _Coll(user_doc)
                self.event_photos = _Coll(user_doc)  # photo badges read event photos too
                self.landmark_checkins = _Coll(user_doc)  # Phase 27 landmark badges read the member's stamps
                self.landmarks = _Coll(user_doc)  # Phase 28: hidden landmarks adjust collection targets

        user_doc = {
            "earned_badges": [],
            "total_quests_completed": 0,
            "xp": 0,
            "timezone": "America/New_York",
        }
        monkeypatch.setattr(gam, "db", _DB(user_doc))

        async def _fake_notify_badges(*a, **kw): return None
        async def _fake_notify_level_up(*a, **kw): return None
        monkeypatch.setattr(gam, "notify_badges", _fake_notify_badges)
        monkeypatch.setattr(gam, "notify_level_up", _fake_notify_level_up)

        orig_eval = gam.evaluate_badges
        def _spy(*args, **kwargs):
            captured["tz"] = kwargs.get("tz")
            return orig_eval(*args, **kwargs)
        monkeypatch.setattr(gam, "evaluate_badges", _spy)

        run_app_coro(lambda: gam.apply_badges({"user_id": "TEST_tz_user"}))  # fresh loop-safe app db handles

        assert captured.get("tz") == "America/New_York", \
            f"apply_badges did not forward timezone; captured={captured}"

    def test_apply_badges_handles_missing_timezone(self, monkeypatch):
        """If user has no `timezone` field, apply_badges forwards tz=None (UTC)."""
        import asyncio
        import services.gamification as gam

        captured = {}

        class _Cursor:
            def __init__(self, items): self._items = items
            async def to_list(self, _n): return self._items

        class _Coll:
            def __init__(self, user_doc): self._user_doc = user_doc
            async def find_one(self, *a, **kw): return self._user_doc
            def find(self, *a, **kw): return _Cursor([])
            async def count_documents(self, *a, **kw): return 0
            async def update_one(self, *a, **kw): return None
            def aggregate(self, *a, **kw): return _Cursor([])
            async def distinct(self, *a, **kw): return []

        class _DB:
            def __init__(self, user_doc):
                self.users = _Coll(user_doc)
                self.car_records = _Coll(user_doc)
                self.routes = _Coll(user_doc)
                self.events = _Coll(user_doc)
                self.event_checkins = _Coll(user_doc)
                self.event_photos = _Coll(user_doc)  # photo badges read event photos too
                self.landmark_checkins = _Coll(user_doc)  # Phase 27 landmark badges read the member's stamps
                self.landmarks = _Coll(user_doc)  # Phase 28: hidden landmarks adjust collection targets

        user_doc = {"earned_badges": [], "total_quests_completed": 0, "xp": 0}
        monkeypatch.setattr(gam, "db", _DB(user_doc))

        async def _noop(*a, **kw): return None
        monkeypatch.setattr(gam, "notify_badges", _noop)
        monkeypatch.setattr(gam, "notify_level_up", _noop)

        orig_eval = gam.evaluate_badges
        def _spy(*args, **kwargs):
            captured["tz"] = kwargs.get("tz")
            return orig_eval(*args, **kwargs)
        monkeypatch.setattr(gam, "evaluate_badges", _spy)

        run_app_coro(lambda: gam.apply_badges({"user_id": "TEST_tz_user_missing"}))  # fresh loop-safe app db handles
        assert captured.get("tz") is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
