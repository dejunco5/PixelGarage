"""Iteration 93 tests: verify the expanded daily-quest catalogue (28 scan + 22
route = 50 total) and weekly community challenge catalogue (30 items) plus the
two public endpoints /api/quests/today and /api/community/challenge behave
correctly for real users AND guests. No DB write-tests that would leave seeded
records behind — the challenge aggregations are trusted per the main agent's
own unit tests; we only assert the wire contract here."""
import os
import re
import pytest
import requests

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


# ---- Catalogue sanity ----------------------------------------------------
# These are pure-Python assertions against the shipping modules to lock in the
# advertised counts and shapes.

class TestCataloguesShipCorrectly:
    def test_scan_and_route_catalogue_sizes(self):
        from services.quests import SCAN_QUESTS, ROUTE_QUESTS
        # 29 since the Toy/diecast scan quest was added (CHANGELOG 2026-12-13 "Diecast type replaced by Toy...").
        assert len(SCAN_QUESTS) == 29, f"expected 29 scan quests, got {len(SCAN_QUESTS)}: {[q['id'] for q in SCAN_QUESTS]}"
        assert len(ROUTE_QUESTS) == 22, f"expected 22 route quests, got {len(ROUTE_QUESTS)}: {[q['id'] for q in ROUTE_QUESTS]}"

    def test_all_quest_defs_have_required_fields(self):
        from services.quests import SCAN_QUESTS, ROUTE_QUESTS
        for q in SCAN_QUESTS + ROUTE_QUESTS:
            assert q.get("id"), f"quest missing id: {q}"
            assert q.get("text"), f"quest missing text: {q}"
            assert q.get("icon"), f"quest missing icon: {q}"
        # All IDs unique
        ids = [q["id"] for q in SCAN_QUESTS + ROUTE_QUESTS]
        assert len(ids) == len(set(ids)), "duplicate quest ids in catalogue"

    def test_new_quest_ids_present(self):
        """The 15 new quest IDs the main agent added must exist."""
        from services.quests import SCAN_QUESTS, ROUTE_QUESTS
        ids = {q["id"] for q in SCAN_QUESTS + ROUTE_QUESTS}
        expected_new = {
            # scan
            "scan_color:yellow", "scan_color:orange",
            "scan_marque:british", "scan_marque:korean",
            "scan_body:suv", "scan_body:convertible",
            "scan_age:classic", "scan_ev",
            # route
            "route_distance:50", "route_distance:100",
            "route_loop", "route_weekend", "route_dawn",
            "route_notes", "route_duration",
        }
        missing = expected_new - ids
        assert not missing, f"missing new quest ids: {missing}"

    def test_challenge_catalogue_size_and_shape(self):
        from services.challenge import CHALLENGES
        assert len(CHALLENGES) == 32, f"expected 32 challenges (Phase 27 added 2 landmark goals), got {len(CHALLENGES)}"
        for ch in CHALLENGES:
            for k in ("id", "kind", "title", "desc", "icon", "unit", "target"):
                assert ch.get(k) not in (None, ""), f"challenge missing {k}: {ch}"
            assert ch["kind"] in ("scan", "route", "landmark")
            assert isinstance(ch["target"], (int, float)) and ch["target"] > 0
            if ch["kind"] == "route":
                assert ch.get("metric") in ("count", "distance"), f"route challenge without metric: {ch}"
        ids = [ch["id"] for ch in CHALLENGES]
        assert len(ids) == len(set(ids)), f"duplicate challenge ids: {ids}"

    def test_new_challenge_ids_present(self):
        from services.challenge import CHALLENGES
        ids = {c["id"] for c in CHALLENGES}
        # 20 new IDs listed by main agent (13 scan + 7 route). At minimum these
        # five call out new aggregation matchers — assert all 20 explicitly.
        expected_new = {
            "supercharged", "kei_craze", "british_invasion", "bonjour", "k_wave",
            "scandi_style", "muscle_up", "set_sail", "sky_high", "suv_surge",
            "long_roof_love", "vintage_vault", "livery_hunt",
            "coastal_cruise", "summit_seekers", "city_sprints", "marathon_miles",
            "gpx_gurus", "scenic_society", "live_direct",
        }
        missing = expected_new - ids
        assert not missing, f"missing new challenge ids: {missing}"


# ---- /api/quests/today contract -----------------------------------------

class TestQuestsTodayEndpoint:
    def test_returns_two_quests_scan_and_route(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/quests/today")
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        data = r.json()
        assert set(data) >= {"date", "quests", "total_completed", "streak"}
        assert re.match(r"^\d{4}-\d{2}-\d{2}$", data["date"])
        quests = data["quests"]
        assert isinstance(quests, list) and len(quests) == 2
        assert {q["cat"] for q in quests} == {"scan", "route"}
        # Each quest must carry the display fields the frontend renders.
        for q in quests:
            assert q.get("id") and q.get("text") and q.get("icon") and q.get("cat")
            assert q.get("done") in (True, False)
        # Icons are the two the frontend maps for the tile hero.
        icons = {q["icon"] for q in quests}
        assert icons <= {"ImagePlus", "Milestone"}, f"unexpected icons: {icons}"

    def test_deterministic_same_day(self, demo_client):
        d1 = demo_client.get(f"{BASE_URL}/api/quests/today").json()
        d2 = demo_client.get(f"{BASE_URL}/api/quests/today").json()
        assert d1["date"] == d2["date"]
        assert [q["id"] for q in d1["quests"]] == [q["id"] for q in d2["quests"]]

    def test_returned_ids_are_from_current_catalogue(self, demo_client):
        from services.quests import QUEST_BY_ID
        d = demo_client.get(f"{BASE_URL}/api/quests/today").json()
        for q in d["quests"]:
            assert q["id"] in QUEST_BY_ID, f"quest id not in catalogue: {q['id']}"


# ---- /api/community/challenge contract ----------------------------------

class TestCommunityChallengeEndpoint:
    def test_shape_authenticated(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/community/challenge")
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        d = r.json()
        for k in ("id", "title", "description", "icon", "unit", "kind",
                  "target", "total", "me", "percent", "completed",
                  "contributors", "ends_at"):
            assert k in d, f"challenge payload missing key: {k}"
        assert d["kind"] in ("scan", "route")
        assert isinstance(d["target"], (int, float)) and d["target"] > 0
        assert isinstance(d["total"], (int, float)) and d["total"] >= 0
        assert 0 <= d["percent"] <= 100
        assert isinstance(d["completed"], bool)
        assert isinstance(d["contributors"], list) and len(d["contributors"]) <= 5
        for c in d["contributors"]:
            assert "user_id" in c and "name" in c and "value" in c

    def test_icon_is_from_shipping_catalogue(self, demo_client):
        from services.challenge import CHALLENGES
        catalogue_icons = {c["icon"] for c in CHALLENGES}
        d = demo_client.get(f"{BASE_URL}/api/community/challenge").json()
        assert d["icon"] in catalogue_icons, f"icon '{d['icon']}' not in catalogue"

    def test_id_matches_active_challenge_rotation(self, demo_client):
        """Server-side active_challenge() is deterministic by ISO week — endpoint
        must return that same id (or a member of the catalogue at least)."""
        from services.challenge import CHALLENGES, active_challenge
        ids = {c["id"] for c in CHALLENGES}
        d = demo_client.get(f"{BASE_URL}/api/community/challenge").json()
        assert d["id"] in ids
        assert d["id"] == active_challenge()["id"]

    def test_ends_at_is_iso_and_future_within_a_week(self, demo_client):
        from datetime import datetime, timezone, timedelta
        d = demo_client.get(f"{BASE_URL}/api/community/challenge").json()
        ends = datetime.fromisoformat(d["ends_at"])
        now = datetime.now(timezone.utc)
        delta = ends - now
        # Within [-1h, 7d+1h] — accommodates end-of-week ticks and clock skew.
        assert -3600 < delta.total_seconds() < 7 * 86400 + 3600, \
            f"ends_at out of expected range: {d['ends_at']}"

    def test_percent_matches_total_over_target(self, demo_client):
        d = demo_client.get(f"{BASE_URL}/api/community/challenge").json()
        expected = min(100, round((d["total"] or 0) / d["target"] * 100)) if d["target"] else 0
        assert d["percent"] == expected


# ---- Guest / demo mode --------------------------------------------------

class TestGuestReadOnly:
    @pytest.fixture()
    def guest_client(self, base_url):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        r = s.post(f"{base_url}/api/auth/demo")
        assert r.status_code == 200, f"demo login failed: {r.status_code} {r.text}"
        return s

    def test_guest_can_read_challenge(self, guest_client):
        r = guest_client.get(f"{BASE_URL}/api/community/challenge")
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        d = r.json()
        # Guests are NOT contributors and me should be 0.
        assert d.get("me") == 0, f"guest 'me' should be 0, got {d.get('me')}"
        assert "id" in d and "title" in d and "icon" in d

    def test_guest_evaluate_quests_returns_empty(self):
        """evaluate_quests(user) short-circuits for guests — returns
        {'completed': [], 'streak_milestone': None} (contract expanded in
        iter94; previously returned a bare [])."""
        import asyncio
        from services.quests import evaluate_quests
        result = asyncio.run(evaluate_quests({"is_guest": True, "user_id": "g"}, "scan", {"make": "toyota"}))
        assert result == {"completed": [], "streak_milestone": None}

    def test_guest_quests_today_endpoint_returns_200_or_401(self, guest_client):
        r = guest_client.get(f"{BASE_URL}/api/quests/today")
        # Guests may see quests (read-only) or the endpoint may 401; both fine,
        # never 500.
        assert r.status_code in (200, 401, 403), f"{r.status_code} {r.text}"


# ---- Regression: existing scan/route quests still evaluate --------------

class TestQuestMatchersRegression:
    def test_check_scan_covers_new_ids(self):
        from services.quests import _check_scan
        # scan_color:yellow — via a scan record with yellow color string.
        assert _check_scan("scan_color:yellow", {"color": "Bright Yellow", "vehicle_type": "Car"})
        assert not _check_scan("scan_color:yellow", {"color": "red", "vehicle_type": "Car"})
        # scan_marque:british — anything in BRITISH set. Pick a well-known member.
        from badges import BRITISH
        sample_british = next(iter(BRITISH))
        assert _check_scan("scan_marque:british", {"make": sample_british, "vehicle_type": "Car"})
        # scan_marque:korean
        from badges import KOREAN
        sample_korean = next(iter(KOREAN))
        assert _check_scan("scan_marque:korean", {"make": sample_korean, "vehicle_type": "Car"})
        # scan_body:suv — body_type contains an SUV keyword.
        from spotlights import _BODY_KEYWORDS
        suv_kw = _BODY_KEYWORDS["suv"][0]
        assert _check_scan("scan_body:suv", {"body_type": suv_kw, "vehicle_type": "Car"})
        # scan_body:convertible
        conv_kw = _BODY_KEYWORDS["convertible"][0]
        assert _check_scan("scan_body:convertible", {"body_type": conv_kw, "vehicle_type": "Car"})
        # scan_ev — EV make.
        from badges import EV
        sample_ev = next(iter(EV))
        assert _check_scan("scan_ev", {"make": sample_ev, "vehicle_type": "Car"})
        # scan_age:classic — 25+ years old.
        assert _check_scan("scan_age:classic", {"year": "1980"})
        assert not _check_scan("scan_age:classic", {"year": "2023"})

    def test_check_route_covers_new_ids(self):
        from services.quests import _check_route
        # route_distance:50
        assert _check_route("route_distance:50", {"distance_km": 51.0})
        assert not _check_route("route_distance:50", {"distance_km": 10.0})
        # route_distance:100
        assert _check_route("route_distance:100", {"distance_km": 250.0})
        # route_loop
        assert _check_route("route_loop", {"points": [{"lat": 40.0, "lng": -73.0}, {"lat": 40.0001, "lng": -73.0001}]})
        assert not _check_route("route_loop", {"points": [{"lat": 40.0, "lng": -73.0}, {"lat": 40.5, "lng": -73.5}]})
        # route_weekend — pick a Saturday
        assert _check_route("route_weekend", {"driven_at": "2026-01-03T10:00:00Z"})  # Saturday
        assert not _check_route("route_weekend", {"driven_at": "2026-01-05T10:00:00Z"})  # Monday
        # route_dawn — before 9am UTC
        assert _check_route("route_dawn", {"driven_at": "2026-01-05T05:00:00Z"})
        assert not _check_route("route_dawn", {"driven_at": "2026-01-05T14:00:00Z"})
        # route_notes
        assert _check_route("route_notes", {"description": "morning drive"})
        assert not _check_route("route_notes", {"description": ""})
        assert not _check_route("route_notes", {})
        # route_duration >= 1800s
        assert _check_route("route_duration", {"duration_sec": 1800})
        assert _check_route("route_duration", {"duration_sec": 3600})
        assert not _check_route("route_duration", {"duration_sec": 900})
