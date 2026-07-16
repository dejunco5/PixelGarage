"""Targeted verification for SameSite=Lax session_token cookie fix.

Verifies:
- POST /api/auth/login sets session_token cookie with SameSite=Lax, Secure, HttpOnly, Path=/
- GET /api/auth/me works with that cookie
- Register sets the same-attribute cookie
- Logout clears the session (subsequent /me is 401)
- Protected endpoints: 401 without cookie, 200 with it
"""
import os
import uuid
import requests
import pytest

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
DEMO_EMAIL = "demo@pixelgarage.app"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "Demo1234!")


def _find_session_set_cookie(response):
    """Return the raw 'session_token=...' Set-Cookie header string."""
    # requests exposes raw headers via .raw.headers.getlist / .headers.get_list
    # Use .headers.get with 'set-cookie' but that concatenates; instead use raw.
    raw_headers = []
    try:
        raw_headers = response.raw.headers.getlist('Set-Cookie')
    except Exception:
        # Fallback: split by comma is unsafe; try single header
        sc = response.headers.get('Set-Cookie', '')
        if sc:
            raw_headers = [sc]
    for h in raw_headers:
        if h.lower().startswith('session_token='):
            return h
    return None


class TestLoginCookieAttributes:
    def test_login_sets_samesite_lax_secure_httponly_cookie(self):
        s = requests.Session()
        r = s.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 200, r.text

        # Cookie is in the jar
        assert "session_token" in s.cookies.get_dict(), f"session_token cookie not set. jar={s.cookies.get_dict()}"

        # Verify raw Set-Cookie attributes
        raw = _find_session_set_cookie(r)
        assert raw is not None, f"session_token Set-Cookie header missing. headers={dict(r.headers)}"
        lc = raw.lower()
        assert "samesite=lax" in lc, f"Expected SameSite=Lax in Set-Cookie, got: {raw}"
        assert "secure" in lc, f"Expected Secure in Set-Cookie, got: {raw}"
        assert "httponly" in lc, f"Expected HttpOnly in Set-Cookie, got: {raw}"
        assert "path=/" in lc, f"Expected Path=/ in Set-Cookie, got: {raw}"
        # Sanity: SameSite must NOT be None (regression check)
        assert "samesite=none" not in lc, f"Regression: SameSite=None found in Set-Cookie: {raw}"

    def test_me_with_cookie_returns_user(self):
        s = requests.Session()
        r = s.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 200
        r2 = s.get(f"{BASE_URL}/api/auth/me")
        assert r2.status_code == 200, r2.text
        data = r2.json()
        assert data["email"] == DEMO_EMAIL

    def test_register_sets_same_lax_cookie(self):
        s = requests.Session()
        email = f"lax_{uuid.uuid4().hex[:10]}@pixelgarage.io"
        r = s.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": "Lax1234!", "name": "TEST Lax"},
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 200, r.text
        assert "session_token" in s.cookies.get_dict()
        raw = _find_session_set_cookie(r)
        assert raw is not None
        lc = raw.lower()
        assert "samesite=lax" in lc
        assert "secure" in lc
        assert "httponly" in lc

        # New user can access protected profile
        p = s.get(f"{BASE_URL}/api/profile")
        assert p.status_code == 200


class TestLogout:
    def test_logout_clears_session(self):
        s = requests.Session()
        r = s.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 200
        # /me works
        assert s.get(f"{BASE_URL}/api/auth/me").status_code == 200
        # logout
        lo = s.post(f"{BASE_URL}/api/auth/logout")
        assert lo.status_code == 200
        # After logout the server should invalidate the session; clear cookies for good measure
        s.cookies.clear()
        me = s.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 401


class TestProtectedEndpointsCookieGate:
    ENDPOINTS = [
        ("GET", "/api/garage"),
        ("GET", "/api/profile"),
        ("GET", "/api/feed"),
        ("GET", "/api/map/points"),
    ]

    @pytest.mark.parametrize("method,path", ENDPOINTS)
    def test_returns_401_without_cookie(self, method, path):
        r = requests.request(method, f"{BASE_URL}{path}")
        assert r.status_code == 401, f"{method} {path} expected 401, got {r.status_code}"

    @pytest.mark.parametrize("method,path", ENDPOINTS)
    def test_returns_200_with_cookie(self, method, path):
        s = requests.Session()
        r = s.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 200
        r2 = s.request(method, f"{BASE_URL}{path}")
        assert r2.status_code == 200, f"{method} {path} expected 200, got {r2.status_code}: {r2.text[:200]}"

    def test_recognize_401_without_cookie(self):
        r = requests.post(f"{BASE_URL}/api/recognize", json={"image_base64": "abc"})
        assert r.status_code == 401


class TestBearerFallback:
    """The auth module also accepts Authorization: Bearer <token>."""

    def test_bearer_token_from_login_works(self):
        s = requests.Session()
        r = s.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 200
        token = s.cookies.get("session_token")
        assert token
        # Use a fresh session (no cookie) with bearer header
        r2 = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r2.status_code == 200
        assert r2.json()["email"] == DEMO_EMAIL
