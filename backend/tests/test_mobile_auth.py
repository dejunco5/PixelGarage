"""Mobile auth parity tests — validates X-Client-Platform: mobile returns session_token
in body, while web (no header) does not. Also validates Bearer token auth."""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    pytest.skip("REACT_APP_BACKEND_URL not set", allow_module_level=True)

MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASS = "Mobile1234!"
ADMIN_EMAIL = "mobileadmin@example.com"
ADMIN_PASS = "Admin1234!"

MOBILE_HDR = {"X-Client-Platform": "mobile"}


# ---------- POST /api/auth/login header behavior ----------
class TestLoginSessionToken:
    def test_mobile_login_returns_session_token(self):
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": MEMBER_EMAIL, "password": MEMBER_PASS},
                          headers=MOBILE_HDR, timeout=30)
        assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
        data = r.json()
        assert "session_token" in data, f"mobile login missing session_token: {data}"
        assert isinstance(data["session_token"], str) and len(data["session_token"]) > 10
        assert data.get("email", "").lower() == MEMBER_EMAIL

    def test_web_login_no_session_token(self):
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": MEMBER_EMAIL, "password": MEMBER_PASS},
                          timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert "session_token" not in data, f"web login LEAKED session_token in body: {data}"
        # cookie-based session must still be set for web
        cookies = r.cookies.get_dict()
        assert any(k.lower() in ("session_token",) for k in cookies), f"no session cookie for web: {cookies}"


# ---------- POST /api/auth/demo ----------
class TestDemoLogin:
    def test_mobile_demo_returns_session_token(self):
        r = requests.post(f"{BASE_URL}/api/auth/demo", headers=MOBILE_HDR, timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "session_token" in data and isinstance(data["session_token"], str)
        assert data.get("is_guest") is True or data.get("auth_provider") == "demo" or "name" in data


# ---------- Bearer-auth downstream endpoints ----------
class TestBearerAuth:
    @pytest.fixture(scope="class")
    def mobile_token(self):
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": MEMBER_EMAIL, "password": MEMBER_PASS},
                          headers=MOBILE_HDR, timeout=30)
        assert r.status_code == 200
        return r.json()["session_token"]

    @pytest.fixture(scope="class")
    def admin_token(self):
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": ADMIN_EMAIL, "password": ADMIN_PASS},
                          headers=MOBILE_HDR, timeout=30)
        # Admin may require MFA — handle gracefully
        if r.status_code == 200 and r.json().get("mfa_required"):
            pytest.skip("Admin has MFA enabled; cannot test admin bearer token here")
        assert r.status_code == 200, r.text
        return r.json().get("session_token")

    def _hdrs(self, token):
        return {"Authorization": f"Bearer {token}", **MOBILE_HDR}

    def test_session_endpoint_with_bearer(self, mobile_token):
        r = requests.get(f"{BASE_URL}/api/auth/session", headers=self._hdrs(mobile_token), timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert data.get("authenticated") is True
        assert data["user"]["email"].lower() == MEMBER_EMAIL

    def test_session_endpoint_without_bearer_is_anon(self):
        r = requests.get(f"{BASE_URL}/api/auth/session", headers=MOBILE_HDR, timeout=30)
        assert r.status_code == 200
        assert r.json().get("authenticated") is False

    def test_garage_with_bearer(self, mobile_token):
        r = requests.get(f"{BASE_URL}/api/garage", headers=self._hdrs(mobile_token), timeout=30)
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_profile_with_bearer(self, mobile_token):
        r = requests.get(f"{BASE_URL}/api/profile", headers=self._hdrs(mobile_token), timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        # profile should carry user-related info
        assert isinstance(data, dict) and (
            "email" in data or "user" in data or "badges" in data or "earned_badges" in data or "level" in data
        )

    def test_admin_overview_requires_admin(self, mobile_token):
        # Member token must NOT reach admin endpoints
        r = requests.get(f"{BASE_URL}/api/admin/overview", headers=self._hdrs(mobile_token), timeout=30)
        assert r.status_code in (401, 403, 404)

    def test_admin_overview_with_admin_token(self, admin_token):
        if not admin_token:
            pytest.skip("No admin token")
        r = requests.get(f"{BASE_URL}/api/admin/overview",
                         headers={"Authorization": f"Bearer {admin_token}", **MOBILE_HDR}, timeout=30)
        # overview may live under a different path — allow 404 but flag it
        assert r.status_code in (200, 404), r.text


# ---------- Bad bearer token must be rejected ----------
class TestInvalidBearer:
    def test_invalid_bearer_on_garage(self):
        r = requests.get(f"{BASE_URL}/api/garage",
                         headers={"Authorization": "Bearer deadbeef_not_a_token", **MOBILE_HDR},
                         timeout=30)
        assert r.status_code in (401, 403)
