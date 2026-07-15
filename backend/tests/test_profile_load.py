"""Targeted tests for the 'Failed to load profile' bug-fix verification.

Covers:
- GET /api/profile for the seeded demo user returns 200 with the expected shape.
- GET /api/profile for a freshly-registered user returns 200 with total_scans=0
  and 11 badges (all locked).
- GET /api/garage for a freshly-registered user returns 200 with [].
- 401 handling: unauthenticated (no cookie) and invalid session_token cookie both
  return 401 for /api/profile and /api/garage — this is what the frontend uses
  to redirect to /login instead of a dead-end error screen.
"""
import uuid
import requests


# ---------------- helpers ----------------
def _fresh_user_session(base_url):
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"proftest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    r = s.post(f"{base_url}/api/auth/register",
               json={"email": email, "password": "Prof1234!",
                     "name": "TEST Profile"})
    assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
    return s, email


# ---------------- demo user profile ----------------
class TestDemoProfileLoads:
    def test_demo_profile_200_and_shape(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/profile")
        assert r.status_code == 200, r.text
        data = r.json()

        # top-level shape
        for k in ("user", "stats", "badges"):
            assert k in data, f"missing key {k}"

        # user block
        assert data["user"]["email"] == "demo@pixelgarage.app"
        assert data["user"]["name"] == "Demo Driver"

        # stats block
        stats = data["stats"]
        for k in ("total_scans", "unique_makes", "unique_models",
                  "badges_earned", "badges_total"):
            assert k in stats
        assert stats["badges_total"] == 11
        assert isinstance(stats["total_scans"], int)

        # badges block: 11 items, each with id + earned flag
        badges = data["badges"]
        assert isinstance(badges, list) and len(badges) == 11
        for b in badges:
            assert "id" in b and "earned" in b

        # No mongo internals leaking
        assert "_id" not in data["user"]


# ---------------- fresh user profile ----------------
class TestFreshUserProfileLoads:
    def test_fresh_profile_200_zero_scans_all_locked(self, base_url):
        s, email = _fresh_user_session(base_url)
        r = s.get(f"{base_url}/api/profile")
        assert r.status_code == 200, r.text
        data = r.json()

        assert data["user"]["email"] == email
        assert data["stats"]["total_scans"] == 0
        assert data["stats"]["unique_makes"] == 0
        assert data["stats"]["unique_models"] == 0
        assert data["stats"]["badges_earned"] == 0
        assert data["stats"]["badges_total"] == 11

        assert len(data["badges"]) == 11
        # all locked for a brand-new user
        for b in data["badges"]:
            assert b["earned"] is False, f"badge {b['id']} unexpectedly earned"

    def test_fresh_garage_200_empty(self, base_url):
        s, _ = _fresh_user_session(base_url)
        r = s.get(f"{base_url}/api/garage")
        assert r.status_code == 200
        assert r.json() == []


# ---------------- 401 handling (drives frontend redirect to /login) ----------------
class Test401Handling:
    def test_profile_no_cookie_401(self, api, base_url):
        r = api.get(f"{base_url}/api/profile")
        assert r.status_code == 401

    def test_garage_no_cookie_401(self, api, base_url):
        r = api.get(f"{base_url}/api/garage")
        assert r.status_code == 401

    def test_profile_invalid_cookie_401(self, base_url):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        s.cookies.set("session_token", "not-a-real-token-xyz")
        r = s.get(f"{base_url}/api/profile")
        assert r.status_code == 401

    def test_garage_invalid_cookie_401(self, base_url):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        s.cookies.set("session_token", "not-a-real-token-xyz")
        r = s.get(f"{base_url}/api/garage")
        assert r.status_code == 401

    def test_profile_invalid_bearer_401(self, base_url):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json",
                          "Authorization": "Bearer not-a-real-token-xyz"})
        r = s.get(f"{base_url}/api/profile")
        assert r.status_code == 401
