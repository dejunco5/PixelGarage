"""Web regression tests after additive mobile-support backend changes.

Confirms that adding the mobile token-return path (gated by X-Client-Platform:
mobile) and the new /api/register-push route did NOT regress existing web
behavior: HttpOnly cookie login, no session_token leak in body for web,
CSRF enforcement, settings persistence, push endpoints, logout.
"""
import os
import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

WEB_MEMBER_EMAIL = "mobiletester@example.com"
WEB_MEMBER_PASSWORD = "Mobile1234!"


# ---------- fixtures ----------

@pytest.fixture
def web_session():
    """Fresh requests.Session representing a browser (NO X-Client-Platform header)."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture
def mobile_session():
    """Fresh requests.Session simulating the native mobile app."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json", "X-Client-Platform": "mobile"})
    return s


@pytest.fixture
def web_logged_in(web_session):
    """Perform browser-style login and return the authenticated session."""
    r = web_session.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": WEB_MEMBER_EMAIL, "password": WEB_MEMBER_PASSWORD},
    )
    if r.status_code != 200:
        pytest.skip(f"Web login failed: {r.status_code} {r.text}")
    return web_session


# ---------- 1. cookie login + no token leak on web ----------

class TestWebLoginNoTokenLeak:
    def test_web_login_sets_httponly_cookie_no_token_in_body(self, web_session):
        r = web_session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": WEB_MEMBER_EMAIL, "password": WEB_MEMBER_PASSWORD},
        )
        assert r.status_code == 200, r.text
        body = r.json()

        # CRITICAL regression: web (no X-Client-Platform) must NOT receive session_token in body
        assert "session_token" not in body, \
            f"SECURITY REGRESSION: session_token leaked in web login body: {list(body.keys())}"
        assert "mfa_pending" not in body  # also only mobile-only for mfa

        # Cookies must be set
        cookies = {c.name: c for c in web_session.cookies}
        assert "session_token" in cookies, "HttpOnly session cookie not set on web login"
        assert "csrf_token" in cookies, "CSRF double-submit cookie not set on web login"

        # Response body still returns the public user shape
        assert body.get("email") == WEB_MEMBER_EMAIL
        assert "user_id" in body

    def test_mobile_login_still_returns_session_token_in_body(self, mobile_session):
        """Control case: with X-Client-Platform:mobile header, token IS in body."""
        r = mobile_session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": WEB_MEMBER_EMAIL, "password": WEB_MEMBER_PASSWORD},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert "session_token" in body, \
            "Mobile client header should get session_token in body (regression broke mobile)"
        assert isinstance(body["session_token"], str) and len(body["session_token"]) > 10


# ---------- 2. authenticated session probe ----------

class TestAuthSession:
    def test_session_returns_authenticated_user(self, web_logged_in):
        r = web_logged_in.get(f"{BASE_URL}/api/auth/session")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("authenticated") is True
        assert data.get("user") is not None
        assert data["user"].get("email") == WEB_MEMBER_EMAIL

    def test_session_anonymous_returns_200_false(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/auth/session")
        assert r.status_code == 200
        assert r.json().get("authenticated") is False


# ---------- 3. CSRF enforcement on cookie sessions ----------

class TestCSRFEnforcement:
    def test_put_without_csrf_header_rejected(self, web_logged_in):
        """PUT /api/settings without X-CSRF-Token header must 403 (csrf_failed)."""
        r = web_logged_in.put(
            f"{BASE_URL}/api/settings",
            json={"reducedMotion": True},
        )
        assert r.status_code == 403, f"Expected 403 csrf_failed, got {r.status_code}: {r.text}"
        body = r.json()
        assert body.get("code") == "csrf_failed", f"Expected code=csrf_failed, got {body}"

    def test_put_with_wrong_csrf_header_rejected(self, web_logged_in):
        r = web_logged_in.put(
            f"{BASE_URL}/api/settings",
            json={"reducedMotion": True},
            headers={"X-CSRF-Token": "not-the-real-token"},
        )
        assert r.status_code == 403
        assert r.json().get("code") == "csrf_failed"


# ---------- 4. notifPrefs save + persist ----------

class TestNotifPrefsPersistence:
    def test_notif_prefs_save_and_persist(self, web_logged_in):
        csrf = web_logged_in.cookies.get("csrf_token")
        assert csrf, "csrf_token cookie must be present after login"
        headers = {"X-CSRF-Token": csrf}

        desired = {
            "reactions": True,
            "follows": False,
            "spotlight": True,
            "leaderboard": False,
            "badges": True,
            "quests": False,
            "streaks": True,
            "digest": False,
            "pro": True,
        }
        r = web_logged_in.put(
            f"{BASE_URL}/api/settings",
            json={"notifPrefs": desired},
            headers=headers,
        )
        assert r.status_code == 200, r.text
        prefs_echo = r.json().get("preferences", {})
        assert prefs_echo.get("notifPrefs") == desired, f"PUT echo mismatch: {prefs_echo.get('notifPrefs')}"

        # GET session reflects it
        s = web_logged_in.get(f"{BASE_URL}/api/auth/session")
        assert s.status_code == 200
        user = s.json().get("user", {})
        stored = (user.get("preferences") or {}).get("notifPrefs") or user.get("notifPrefs")
        assert stored == desired, f"Session preferences did not reflect saved notifPrefs. Got: {stored}"

    def test_notif_prefs_filters_unknown_keys(self, web_logged_in):
        csrf = web_logged_in.cookies.get("csrf_token")
        headers = {"X-CSRF-Token": csrf}
        r = web_logged_in.put(
            f"{BASE_URL}/api/settings",
            json={"notifPrefs": {"reactions": True, "evil.$key": True, "hacker": False}},
            headers=headers,
        )
        assert r.status_code == 200
        stored = r.json().get("preferences", {}).get("notifPrefs", {})
        assert "evil.$key" not in stored
        assert "hacker" not in stored
        assert stored.get("reactions") is True


# ---------- 5. Push endpoints ----------

class TestWebPushEndpoints:
    def test_vapid_public_key_endpoint(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/push/vapid-public-key")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "publicKey" in body  # may be empty string in preview, but key must exist

    def test_push_status_requires_auth(self, web_session):
        r = web_session.get(f"{BASE_URL}/api/push/status")
        assert r.status_code == 401, f"Unauth should be rejected, got {r.status_code}"

    def test_push_status_authenticated(self, web_logged_in):
        r = web_logged_in.get(f"{BASE_URL}/api/push/status")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "subscribed" in body and "enabled" in body
        assert isinstance(body["subscribed"], bool)
        assert isinstance(body["enabled"], bool)


# ---------- 6. Logout clears cookie ----------

class TestLogout:
    def test_logout_clears_session(self, web_logged_in):
        csrf = web_logged_in.cookies.get("csrf_token")
        r = web_logged_in.post(
            f"{BASE_URL}/api/auth/logout",
            headers={"X-CSRF-Token": csrf} if csrf else {},
        )
        assert r.status_code == 200, r.text
        # After logout, session cookie should either be cleared OR server rejects session check
        s = web_logged_in.get(f"{BASE_URL}/api/auth/session")
        assert s.status_code == 200
        assert s.json().get("authenticated") is False, \
            f"Session should be invalidated after logout; got {s.json()}"


# ---------- 7. New register-push route exists and requires auth ----------

class TestRegisterPushRoute:
    def test_register_push_requires_auth(self, web_session):
        r = web_session.post(
            f"{BASE_URL}/api/register-push",
            json={"platform": "ios", "device_token": "TEST_dummy_token"},
        )
        assert r.status_code in (401, 403), f"Expected auth-required, got {r.status_code}: {r.text}"

    def test_register_push_authenticated_mobile(self):
        # Login mobile-style to get bearer token
        login_sess = requests.Session()
        login_sess.headers.update({"Content-Type": "application/json",
                                    "X-Client-Platform": "mobile"})
        r = login_sess.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": WEB_MEMBER_EMAIL, "password": WEB_MEMBER_PASSWORD},
        )
        assert r.status_code == 200
        token = r.json().get("session_token")
        assert token

        # Simulate native app: NO cookies, Bearer only (so CSRF exemption applies)
        native = requests.Session()
        native.headers.update({
            "Content-Type": "application/json",
            "X-Client-Platform": "mobile",
            "Authorization": f"Bearer {token}",
        })
        r = native.post(
            f"{BASE_URL}/api/register-push",
            json={"platform": "ios", "device_token": "TEST_dummy_token_abc123"},
        )
        assert r.status_code == 201, r.text
        assert r.json().get("status") == "registered"
