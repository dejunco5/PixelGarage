"""Backend tests for Demo persona isolation and demo-only features (batch of 8)."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

DEMO_EMAIL = "demo@pixelgarage.app"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "Demo1234!")

PERSONAS = {"Pixel Pete", "Turbo Tanya", "Cruise Carlos", "Neon Nadia", "Drift Dan"}


def _guest_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/demo", timeout=30)
    assert r.status_code == 200, r.text
    return s, r.json()


def _real_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}, timeout=30)
    assert r.status_code == 200, r.text
    return s, r.json()


def _names_from_payload(payload):
    entries = payload if isinstance(payload, list) else (payload.get("items") if isinstance(payload, dict) else [])
    names = set()
    for e in entries or []:
        if not isinstance(e, dict):
            continue
        for k in ("user_name", "name", "author_name", "display_name"):
            v = e.get(k)
            if v:
                names.add(v)
                break
    return names, entries


# ---------- ITEM 8: DEMO PERSONA ISOLATION (GUEST-VIEW) ----------

class TestGuestSeesOnlyPersonas:
    def test_guest_feed_shows_only_personas(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/feed", params={"limit": 200})
        assert r.status_code == 200
        names, entries = _names_from_payload(r.json())
        assert entries, "Guest feed should contain persona entries"
        # Every author must be one of the 5 personas
        leaked = names - PERSONAS
        assert not leaked, f"Guest feed leaked non-persona users: {leaked}"
        # At least a few personas should be represented
        assert names & PERSONAS, f"No personas found in guest feed. names={names}"

    def test_guest_routes_feed_only_personas(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/routes/feed", params={"limit": 200})
        assert r.status_code == 200
        names, entries = _names_from_payload(r.json())
        # allow empty but if present, must be personas
        leaked = names - PERSONAS
        assert not leaked, f"Guest routes feed leaked non-personas: {leaked}"

    def test_guest_map_only_personas(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/map/points")
        assert r.status_code == 200
        names, _ = _names_from_payload(r.json())
        leaked = names - PERSONAS
        assert not leaked, f"Guest map leaked non-personas: {leaked}"

    def test_guest_leaderboards_only_personas(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/community/leaderboards")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, dict)
        for board_name, entries in data.items():
            if not isinstance(entries, list):
                continue
            for e in entries:
                if not isinstance(e, dict):
                    continue
                name = e.get("user_name") or e.get("name") or e.get("display_name")
                if name:
                    assert name in PERSONAS, f"Leaderboard '{board_name}' has non-persona: {name}"


# ---------- ITEM 8: REAL USER MUST NOT SEE PERSONAS ----------

class TestRealUserExcludesPersonas:
    def test_real_feed_no_persona_leak(self):
        s, _ = _real_session()
        r = s.get(f"{API}/feed", params={"limit": 200})
        assert r.status_code == 200
        names, _ = _names_from_payload(r.json())
        leaked = names & PERSONAS
        assert not leaked, f"Real user feed contains personas: {leaked}"

    def test_real_routes_feed_no_persona_leak(self):
        s, _ = _real_session()
        r = s.get(f"{API}/routes/feed", params={"limit": 200})
        assert r.status_code == 200
        names, _ = _names_from_payload(r.json())
        leaked = names & PERSONAS
        assert not leaked, f"Real routes feed contains personas: {leaked}"

    def test_real_map_no_persona_leak(self):
        s, _ = _real_session()
        r = s.get(f"{API}/map/points")
        assert r.status_code == 200
        names, _ = _names_from_payload(r.json())
        leaked = names & PERSONAS
        assert not leaked, f"Real map contains personas: {leaked}"

    def test_real_leaderboards_no_persona_leak(self):
        s, _ = _real_session()
        r = s.get(f"{API}/community/leaderboards")
        assert r.status_code == 200
        data = r.json()
        for board_name, entries in (data.items() if isinstance(data, dict) else []):
            if not isinstance(entries, list):
                continue
            for e in entries:
                if not isinstance(e, dict):
                    continue
                name = e.get("user_name") or e.get("name") or e.get("display_name")
                if name:
                    assert name not in PERSONAS, f"Real leaderboard '{board_name}' leaked persona: {name}"


# ---------- ITEM 2/3: DEMO SCAN FIXED CAR ----------

class TestDemoScan:
    def test_demo_recognize_returns_sunset_cruiser(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/demo/recognize")
        assert r.status_code == 200, r.text
        data = r.json()
        assert (data.get("make") or "").lower() == "sunset", f"make={data.get('make')}"
        assert (data.get("model") or "").lower() == "cruiser", f"model={data.get('model')}"


# ---------- ITEM 5: VEHICLE INFO 200 FOR GUEST ----------

class TestGuestVehicleInfo:
    def test_guest_vehicle_info_returns_200_with_content(self):
        s, _ = _guest_session()
        items = s.get(f"{API}/garage").json()
        assert items, "guest garage empty"
        v = items[0]
        payload = {
            "make": v.get("make") or "Sunset",
            "model": v.get("model") or "Cruiser",
            "year": v.get("year") or "",
            "vehicle_type": v.get("vehicle_type") or "Car",
        }
        r = s.post(f"{API}/vehicle-info", json=payload, timeout=60)
        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
        data = r.json()
        # At least one of specs / summary / fun_facts should be populated
        has_content = any([
            data.get("specs"),
            data.get("summary"),
            data.get("fun_facts"),
        ])
        assert has_content, f"Vehicle info empty for guest: {data}"


# ---------- ITEM 4: ZZ TEST ROUTE DELETED ----------

class TestNoZZTestRoute:
    def test_no_zz_route_in_public_feed(self):
        s, _ = _real_session()
        r = s.get(f"{API}/routes/feed", params={"limit": 500})
        assert r.status_code == 200
        payload = r.json()
        entries = payload if isinstance(payload, list) else payload.get("items", [])
        zz = [e for e in entries if "zz test route delete" in (e.get("name", "") or "").lower()]
        assert not zz, f"ZZ Test Route Delete still present: {zz}"

    def test_no_zz_route_in_guest_feed(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/routes/feed", params={"limit": 500})
        assert r.status_code == 200
        payload = r.json()
        entries = payload if isinstance(payload, list) else payload.get("items", [])
        zz = [e for e in entries if "zz test route delete" in (e.get("name", "") or "").lower()]
        assert not zz, f"ZZ Test Route in guest feed: {zz}"
