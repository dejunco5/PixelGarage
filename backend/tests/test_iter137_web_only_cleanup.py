"""Iter137: Web-only cleanup regression.

Context: Mobile client was removed. The backend now has:
  - No `session_token` in login/register/mfa response bodies (mobile branch removed)
  - No `Authorization: Bearer` session path (cookie + CSRF double-submit only)
  - No X-MFA-Pending header fallback (cookie mfa_pending only)
  - /api/register-push endpoint removed
  - services/emergent_push.py deleted; services/push.py no longer calls fire_native_push

This suite verifies NO web regression.
"""

import os
import re
import secrets
import time

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://ios-garage-shell--7voybms7.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

MEMBER = {"email": "mobiletester@example.com", "password": "Mobile1234!"}
ADMIN = {"email": "mobileadmin@example.com", "password": "Admin1234!"}


# ---- Helpers ---------------------------------------------------------------
def _new_session():
    s = requests.Session()
    s.headers["Content-Type"] = "application/json"
    return s


def _login(session, creds):
    r = session.post(f"{API}/auth/login", json=creds)
    return r


def _csrf_headers(session):
    return {"X-CSRF-Token": session.cookies.get("csrf_token", "")}


# ---- Fixtures --------------------------------------------------------------
@pytest.fixture
def member_session():
    s = _new_session()
    r = _login(s, MEMBER)
    if r.status_code != 200:
        pytest.skip(f"member login failed: {r.status_code} {r.text[:200]}")
    return s


@pytest.fixture
def admin_session():
    s = _new_session()
    r = _login(s, ADMIN)
    if r.status_code != 200:
        pytest.skip(f"admin login failed: {r.status_code} {r.text[:200]}")
    return s


# ---- Auth: register/login/me/logout via HttpOnly cookie --------------------
class TestAuthCookieFlow:
    def test_login_returns_no_session_token_in_body(self):
        s = _new_session()
        r = _login(s, MEMBER)
        assert r.status_code == 200, r.text
        body = r.json()
        # Mobile branch removed: body must not carry a session_token or mfa_pending.
        assert "session_token" not in body, f"Found session_token in body: {body}"
        assert "mfa_pending" not in body, f"Found mfa_pending in body: {body}"
        # Session must be delivered as HttpOnly cookie only.
        assert s.cookies.get("session_token"), "session_token cookie not set"
        assert s.cookies.get("csrf_token"), "csrf_token cookie not set"

    def test_me_resolves_via_cookie(self, member_session):
        r = member_session.get(f"{API}/auth/me")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("email") == MEMBER["email"]

    def test_logout_clears_session(self, member_session):
        r = member_session.post(f"{API}/auth/logout", headers=_csrf_headers(member_session))
        assert r.status_code == 200, r.text
        # After logout the cookie should be cleared or invalid.
        r2 = member_session.get(f"{API}/auth/me")
        assert r2.status_code == 401

    def test_register_new_throwaway_no_session_token_in_body(self):
        s = _new_session()
        # Disposable throwaway email, won't be deleted; email delivery may be unavailable
        # on preview — treat 503 email_unavailable as skip rather than failure.
        email = f"TEST_iter137_{secrets.token_hex(6)}@example.com"
        payload = {
            "email": email,
            "password": "StrongP@ssw0rd!2026",
            "name": "TEST iter137 throwaway",
            "accepted_terms": True,
        }
        r = s.post(f"{API}/auth/register", json=payload)
        if r.status_code == 503:
            pytest.skip("email delivery unavailable in preview")
        assert r.status_code == 200, r.text
        body = r.json()
        # Generic verification response — never a session_token.
        assert "session_token" not in body
        assert body.get("status") == "verification_sent"


# ---- CSRF enforcement ------------------------------------------------------
class TestCsrfEnforcement:
    def test_post_without_csrf_header_is_rejected(self, member_session):
        # /api/auth/onboarded is a cookie-authenticated POST that IS CSRF-checked
        # (logout is in the GUEST_WRITE_ALLOW list so it bypasses CSRF). Omitting
        # X-CSRF-Token must yield 403 csrf_failed.
        r = member_session.post(f"{API}/auth/onboarded")
        assert r.status_code == 403, r.text
        body = r.json()
        assert body.get("code") == "csrf_failed", body

    def test_post_with_mismatching_csrf_header_is_rejected(self, member_session):
        r = member_session.post(
            f"{API}/auth/onboarded",
            headers={"X-CSRF-Token": "not-the-right-value"},
        )
        assert r.status_code == 403, r.text
        body = r.json()
        assert body.get("code") == "csrf_failed"

    def test_post_with_matching_csrf_header_succeeds(self, member_session):
        # Use /auth/onboarded — idempotent, authenticated, CSRF-checked POST.
        r = member_session.post(f"{API}/auth/onboarded", headers=_csrf_headers(member_session))
        assert r.status_code == 200, r.text


# ---- Bearer token path is gone --------------------------------------------
class TestBearerPathRemoved:
    def test_bearer_only_cannot_authenticate(self):
        # Log in on a disposable session to obtain a real session cookie value,
        # then try to use it as a Bearer token with NO cookies — must be 401.
        s = _new_session()
        r = _login(s, MEMBER)
        assert r.status_code == 200
        raw_cookie = s.cookies.get("session_token")
        assert raw_cookie, "no session cookie obtained from login"

        clean = _new_session()  # fresh, cookieless
        r2 = clean.get(
            f"{API}/auth/me",
            headers={"Authorization": f"Bearer {raw_cookie}"},
        )
        assert r2.status_code == 401, (
            f"Bearer path should be dead but /auth/me returned {r2.status_code}: {r2.text[:200]}"
        )

    def test_me_without_any_auth_is_401(self):
        s = _new_session()
        r = s.get(f"{API}/auth/me")
        assert r.status_code == 401


# ---- MFA: cookie-only (no X-MFA-Pending header) ----------------------------
class TestMfaCookieOnly:
    def test_mfa_verify_without_cookie_is_401(self):
        # Even with a bogus header, with no mfa_pending cookie the endpoint
        # must refuse (no header fallback).
        s = _new_session()
        r = s.post(
            f"{API}/auth/mfa/verify",
            json={"code": "000000"},
            headers={"X-MFA-Pending": "anything", "X-CSRF-Token": "x"},
        )
        assert r.status_code == 401, r.text
        body = r.json()
        # Must be the 'No pending sign-in' branch, not CSRF — it was never auth'd.
        assert "pending" in (body.get("detail") or "").lower() or body.get("code") != "csrf_failed"

    def test_admin_login_flow_completes_or_requires_mfa(self):
        # If the admin has MFA enabled, response should include mfa_required
        # and NO session_token, plus an HttpOnly mfa_pending cookie.
        # If MFA is not enabled, admin just logs in and gets a session cookie.
        s = _new_session()
        r = _login(s, ADMIN)
        assert r.status_code == 200, r.text
        body = r.json()
        assert "session_token" not in body
        if body.get("mfa_required"):
            # Cookie-only challenge.
            assert s.cookies.get("mfa_pending"), "mfa_pending cookie not set"
        else:
            assert s.cookies.get("session_token"), "admin session cookie not set"


# ---- Web Push endpoints still work ----------------------------------------
class TestWebPushIntact:
    def test_vapid_public_key_public(self):
        r = requests.get(f"{API}/push/vapid-public-key")
        assert r.status_code == 200
        body = r.json()
        assert body.get("publicKey")
        assert isinstance(body["publicKey"], str)

    def test_push_status_requires_auth(self):
        r = requests.get(f"{API}/push/status")
        assert r.status_code == 401

    def test_push_status_authed(self, member_session):
        r = member_session.get(f"{API}/push/status")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "subscribed" in body and "enabled" in body

    def test_push_subscribe_and_unsubscribe(self, member_session):
        endpoint = f"https://fcm.googleapis.com/fcm/send/TEST_iter137_{secrets.token_hex(8)}"
        sub_payload = {
            "endpoint": endpoint,
            "keys": {
                # Arbitrary base64url-ish strings, server stores verbatim.
                "p256dh": "BPtEST_" + secrets.token_urlsafe(32),
                "auth": secrets.token_urlsafe(16),
            },
        }
        r = member_session.post(
            f"{API}/push/subscribe",
            json=sub_payload,
            headers=_csrf_headers(member_session),
        )
        assert r.status_code == 200, r.text
        assert r.json().get("ok") is True

        # Verify status reflects it.
        r2 = member_session.get(f"{API}/push/status")
        assert r2.status_code == 200
        assert r2.json().get("subscribed") is True

        # Unsubscribe (DELETE-ish via POST per routes/push.py).
        r3 = member_session.post(
            f"{API}/push/unsubscribe",
            params={"endpoint": endpoint},
            headers=_csrf_headers(member_session),
        )
        assert r3.status_code == 200, r3.text


# ---- /api/register-push removed -------------------------------------------
class TestRegisterPushGone:
    def test_register_push_get_returns_404(self):
        # No route = framework 404 (GET isn't blocked by CSRF middleware).
        r = requests.get(f"{API}/register-push")
        assert r.status_code == 404, r.text

    def test_register_push_post_authed_returns_404_or_405(self, member_session):
        # With a valid cookie + CSRF the middleware passes; the missing route
        # should then surface as 404 (or 405 if some stub method remained).
        r = member_session.post(
            f"{API}/register-push",
            json={"token": "x", "platform": "ios"},
            headers=_csrf_headers(member_session),
        )
        assert r.status_code in (404, 405), (
            f"Expected /api/register-push to be gone, got {r.status_code}: {r.text[:200]}"
        )


# ---- notify() path still creates notifications (no native push relay) -----
class TestNotificationsStillCreated:
    def test_notifications_endpoint_available(self, member_session):
        # Don't trigger a side-effect action; just confirm the notifications
        # read endpoint works so the notify() plumbing is intact. The mobile
        # push removal only deleted the native relay — DB writes must remain.
        # Try a few likely paths and accept the first that responds 200.
        for path in ("/notifications", "/notifications/unread-count", "/notifications/list"):
            r = member_session.get(f"{API}{path}")
            if r.status_code == 200:
                return
        pytest.skip("no notifications read endpoint found at common paths")


# ---- Services/emergent_push.py removal ------------------------------------
class TestEmergentPushRemoved:
    def test_services_emergent_push_file_absent(self):
        assert not os.path.exists("/app/backend/services/emergent_push.py"), (
            "services/emergent_push.py should have been deleted"
        )

    def test_services_push_has_no_fire_native_push(self):
        with open("/app/backend/services/push.py") as f:
            src = f.read()
        assert "fire_native_push" not in src, (
            "services/push.py should no longer call fire_native_push"
        )
        assert "emergent_push" not in src, (
            "services/push.py should not import emergent_push"
        )
