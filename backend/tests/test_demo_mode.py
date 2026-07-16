"""Backend tests for Demo Mode (guest sessions)."""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://pixelcar-detect.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

DEMO_EMAIL = "demo@pixelgarage.app"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "Demo1234!")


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


class TestDemoAuth:
    def test_demo_login_returns_is_guest(self):
        s, u = _guest_session()
        assert u.get("is_guest") == True
        assert u.get("user_id", "").startswith("guest_")
        assert u.get("email", "").endswith("@demo.pixelgarage.app")

        # /auth/me should also show is_guest
        r = s.get(f"{API}/auth/me")
        assert r.status_code == 200
        me = r.json()
        assert me.get("is_guest") == True

    def test_two_demo_sessions_are_isolated(self):
        s1, u1 = _guest_session()
        s2, u2 = _guest_session()
        assert u1["user_id"] != u2["user_id"]


class TestGuestSeeding:
    def test_guest_garage_seeded_with_vehicles(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/garage")
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        # Should be pre-seeded (up to 8 cars)
        assert len(items) >= 3, f"Guest garage under-seeded: {len(items)}"
        # Every card should have a sprite (no live AI needed)
        with_sprites = [x for x in items if x.get("sprite_image")]
        assert len(with_sprites) == len(items)

    def test_guest_routes_seeded(self):
        s, _ = _guest_session()
        r = s.get(f"{API}/routes")
        assert r.status_code == 200
        routes = r.json()
        # Up to 3 routes cloned
        assert isinstance(routes, list)
        assert len(routes) >= 1, "Guest should have at least 1 seeded route"


class TestReadOnlyEnforcement:
    """Any write attempt by a guest must return 403 code=demo_readonly."""

    def test_guest_cannot_delete_garage_item(self):
        s, _ = _guest_session()
        items = s.get(f"{API}/garage").json()
        assert items, "guest garage empty"
        vid = items[0]["id"]
        r = s.delete(f"{API}/garage/{vid}")
        assert r.status_code == 403
        body = r.json()
        assert body.get("code") == "demo_readonly", body

    def test_guest_cannot_put_notes_on_vehicle(self):
        s, _ = _guest_session()
        items = s.get(f"{API}/garage").json()
        vid = items[0]["id"]
        r = s.put(f"{API}/garage/{vid}/notes", json={"notes": "hack"})
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_toggle_owned(self):
        s, _ = _guest_session()
        items = s.get(f"{API}/garage").json()
        vid = items[0]["id"]
        r = s.put(f"{API}/garage/{vid}/owned", json={"owned": True})
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_recognize_scan(self):
        s, _ = _guest_session()
        # 1x1 transparent PNG base64
        pixel = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
        r = s.post(f"{API}/recognize", json={"image_base64": pixel})
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_create_route(self):
        s, _ = _guest_session()
        r = s.post(f"{API}/routes", json={
            "name": "HackRoute", "source": "manual",
            "points": [{"lat": 40.0, "lng": -74.0}, {"lat": 40.01, "lng": -74.01}],
        })
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_delete_route(self):
        s, _ = _guest_session()
        routes = s.get(f"{API}/routes").json()
        assert routes, "guest routes empty"
        rid = routes[0]["id"]
        r = s.delete(f"{API}/routes/{rid}")
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_cannot_put_route_notes(self):
        s, _ = _guest_session()
        routes = s.get(f"{API}/routes").json()
        rid = routes[0]["id"]
        r = s.put(f"{API}/routes/{rid}/notes", json={"notes": "hack", "tags": []})
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"

    def test_guest_write_endpoints_still_allow_auth_ops(self):
        """POST /auth/logout must NOT be blocked for guest."""
        s, _ = _guest_session()
        r = s.post(f"{API}/auth/logout")
        assert r.status_code == 200


class TestCommunityIsolation:
    """Guest-cloned cars/routes must NOT show up in real users' community feeds."""

    def test_no_demo_explorer_in_feed(self):
        s, _ = _real_session()
        # Ensure guest data exists first
        gs, gu = _guest_session()
        items = gs.get(f"{API}/garage").json()
        assert items, "guest wasn't seeded"

        # Real user's community feed should have zero 'Demo Explorer' entries
        r = s.get(f"{API}/feed", params={"limit": 200})
        assert r.status_code == 200
        payload = r.json()
        entries = payload if isinstance(payload, list) else payload.get("items", [])
        demo_explorer = [e for e in entries if (e.get("user_name") or "").lower() == "demo explorer"]
        assert not demo_explorer, f"Feed leaked demo guest data: {len(demo_explorer)} entries"

    def test_no_guest_routes_in_public_routes_feed(self):
        s, _ = _real_session()
        gs, _ = _guest_session()
        assert gs.get(f"{API}/routes").json()

        r = s.get(f"{API}/routes/feed", params={"limit": 200})
        assert r.status_code == 200
        payload = r.json()
        routes = payload if isinstance(payload, list) else payload.get("items", [])
        demo_explorer = [rt for rt in routes if (rt.get("user_name") or "").lower() == "demo explorer"]
        assert not demo_explorer, "Public routes feed leaked guest routes"

    def test_no_guest_data_on_map(self):
        s, _ = _real_session()
        gs, _ = _guest_session()

        r = s.get(f"{API}/map/points")
        assert r.status_code == 200
        payload = r.json()
        pins = payload if isinstance(payload, list) else payload.get("items", [])
        demo_explorer = [p for p in pins if (p.get("user_name") or "").lower() == "demo explorer"]
        assert not demo_explorer

    def test_no_guest_in_leaderboards(self):
        s, _ = _real_session()
        # Ensure guest exists
        gs, gu = _guest_session()

        r = s.get(f"{API}/community/leaderboards")
        assert r.status_code == 200
        data = r.json()
        for board_name, entries in data.items() if isinstance(data, dict) else []:
            if not isinstance(entries, list):
                continue
            for e in entries:
                if isinstance(e, dict):
                    name = (e.get("user_name") or e.get("name") or "").lower()
                    assert name != "demo explorer", f"Leaderboard '{board_name}' leaked guest user"


class TestRealUserRegression:
    """Real login must remain unaffected: writes allowed."""

    def test_real_user_can_login_and_write_garage_notes(self):
        s, _ = _real_session()
        items = s.get(f"{API}/garage").json()
        assert items, "real demo account garage empty"
        vid = items[0]["id"]
        original = items[0].get("notes", "") or ""

        marker = f"TEST_notes_{uuid.uuid4().hex[:6]}"
        r = s.put(f"{API}/garage/{vid}/notes", json={"notes": marker})
        assert r.status_code == 200, r.text
        assert r.json().get("notes") == marker

        # Verify persistence
        r2 = s.get(f"{API}/garage")
        found = next((x for x in r2.json() if x["id"] == vid), None)
        assert found and found.get("notes") == marker

        # Revert
        s.put(f"{API}/garage/{vid}/notes", json={"notes": original})

    def test_real_user_auth_me_not_guest(self):
        s, _ = _real_session()
        me = s.get(f"{API}/auth/me").json()
        assert not me.get("is_guest"), "real demo should not be marked guest"
