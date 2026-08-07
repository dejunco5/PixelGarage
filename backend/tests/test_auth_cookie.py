"""Targeted verification of the session_token cookie's attributes, including
the env-conditional Secure fix (core.config.COOKIE_SECURE — Secure is dropped
only when the backend is NOT running against a local/preview APP_URL, since a
browser will never store a Secure cookie over plain HTTP; see auth.py).

Uses a freshly-registered, DB-marked-verified throwaway user rather than the
old seeded demo account (permanently removed 2026-07-23; see server.py) —
register() no longer issues a session at all (routes/auth.py: "Hard gate: no
session/cookies until the email is verified"), so a cookie can only be
observed after login, and login requires email_verified=True first.

Verifies:
- POST /api/auth/login sets session_token/csrf_token/pg_device cookies with
  SameSite=Lax, HttpOnly (session + device only), Path=/, and Secure iff
  EXPECT_SECURE.
- POST /api/auth/register does NOT set a session cookie (hard email-verify gate).
- GET /api/auth/me works with the login cookie; logout clears the session.
- Owner-scoped endpoints (garage, profile): 401 without a cookie, 200 with one.
- Guest-readable endpoints (feed, map points) are intentionally PUBLIC by
  design — 200 with no cookie at all. Regression guard for that model.
- POST /api/recognize with no cookie is blocked by the demo_readonly
  middleware (server.py) — 403 {code: "demo_readonly"}, not a generic 401.
  That middleware runs before any route-level auth dependency for every
  /api/* write not on its small allowlist.
- The auth module's Authorization: Bearer <token> fallback works.
"""
import os
import sys
import uuid
import asyncio

import pytest
import requests
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

EXPECT_SECURE = not (
    "localhost" in BASE_URL or "127.0.0.1" in BASE_URL or ".preview.emergentagent.com" in BASE_URL
)

TEST_PASSWORD = "Qz7" + uuid.uuid4().hex[:14] + "!9"


def _run(coro):
    # asyncio.run() (not get_event_loop()) — other test modules in this suite
    # call asyncio.run() themselves, which clears the thread's "current" event
    # loop on exit; when running serially (single process/thread, not one
    # xdist worker per module) a later get_event_loop().run_until_complete()
    # here then raises "There is no current event loop". Same fix as
    # conftest.py's own _run() helper.
    return asyncio.run(coro)


async def _mark_verified(email: str):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        await c[DB_NAME].users.update_one({"email": email}, {"$set": {"email_verified": True}})
    finally:
        c.close()


async def _cleanup(email: str):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        db = c[DB_NAME]
        u = await db.users.find_one({"email": email})
        uid = u.get("user_id") if u else None
        if uid:
            await db.user_sessions.delete_many({"user_id": uid})
            await db.known_devices.delete_many({"user_id": uid})
        await db.users.delete_many({"email": email})
        await db.email_verifications.delete_many({"email": email})
    finally:
        c.close()


async def _wipe_register_attempts():
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        await c[DB_NAME].register_attempts.delete_many({})
    finally:
        c.close()


@pytest.fixture(autouse=True, scope="module")
def _reset_register_throttle():
    # This module registers several throwaway users; don't let unrelated
    # earlier activity on this IP push it over REGISTER_MAX_PER_IP.
    _run(_wipe_register_attempts())
    yield


def _find_set_cookie(response, name: str):
    """Return the raw '<name>=...' Set-Cookie header string."""
    raw_headers = []
    try:
        raw_headers = response.raw.headers.getlist("Set-Cookie")
    except Exception:
        sc = response.headers.get("Set-Cookie", "")
        if sc:
            raw_headers = [sc]
    for h in raw_headers:
        if h.lower().startswith(f"{name.lower()}="):
            return h
    return None


def _register(email: str, password: str, name: str = "Cookie Fixture"):
    r = requests.post(
        f"{BASE_URL}/api/auth/register",
        json={"email": email, "password": password, "name": name, "accepted_terms": True},
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
    return r


def _login(session: requests.Session, email: str, password: str):
    return session.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": email, "password": password},
        headers={"Content-Type": "application/json"},
    )


@pytest.fixture()
def verified_user():
    """Register + DB-verify a disposable throwaway user; yield (email, password); clean up after."""
    email = f"cookietest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    _register(email, TEST_PASSWORD)
    _run(_mark_verified(email))
    yield email, TEST_PASSWORD
    _run(_cleanup(email))


class TestLoginCookieAttributes:
    def test_login_sets_samesite_lax_httponly_cookie(self, verified_user):
        email, password = verified_user
        s = requests.Session()
        r = _login(s, email, password)
        assert r.status_code == 200, r.text

        assert "session_token" in s.cookies.get_dict(), f"session_token cookie not set. jar={s.cookies.get_dict()}"

        raw = _find_set_cookie(r, "session_token")
        assert raw is not None, f"session_token Set-Cookie header missing. headers={dict(r.headers)}"
        lc = raw.lower()
        assert "samesite=lax" in lc, f"Expected SameSite=Lax in Set-Cookie, got: {raw}"
        assert ("secure" in lc) == EXPECT_SECURE, f"Expected secure={EXPECT_SECURE} in Set-Cookie, got: {raw}"
        assert "httponly" in lc, f"Expected HttpOnly in Set-Cookie, got: {raw}"
        assert "path=/" in lc, f"Expected Path=/ in Set-Cookie, got: {raw}"
        # Sanity: SameSite must NOT be None (regression check)
        assert "samesite=none" not in lc, f"Regression: SameSite=None found in Set-Cookie: {raw}"

    def test_csrf_and_device_cookies_match_secure_policy(self, verified_user):
        email, password = verified_user
        s = requests.Session()
        r = _login(s, email, password)
        assert r.status_code == 200, r.text
        for name, expect_httponly in (("csrf_token", False), ("pg_device", True)):
            raw = _find_set_cookie(r, name)
            assert raw is not None, f"{name} Set-Cookie header missing. headers={dict(r.headers)}"
            lc = raw.lower()
            assert ("secure" in lc) == EXPECT_SECURE, f"Expected secure={EXPECT_SECURE} on {name}, got: {raw}"
            assert ("httponly" in lc) == expect_httponly, f"Expected httponly={expect_httponly} on {name}, got: {raw}"

    def test_me_with_cookie_returns_user(self, verified_user):
        email, password = verified_user
        s = requests.Session()
        r = _login(s, email, password)
        assert r.status_code == 200
        r2 = s.get(f"{BASE_URL}/api/auth/me")
        assert r2.status_code == 200, r2.text
        assert r2.json()["email"] == email


class TestRegisterHardGate:
    def test_register_does_not_issue_a_session(self):
        """Registration only sends a verification email — no cookie until the
        link is used (routes/auth.py: 'Hard gate: no session/cookies until the
        email is verified')."""
        email = f"reggate_{uuid.uuid4().hex[:10]}@pixelgarage.io"
        try:
            s = requests.Session()
            r = s.post(
                f"{BASE_URL}/api/auth/register",
                json={"email": email, "password": TEST_PASSWORD, "name": "Reg Gate", "accepted_terms": True},
                headers={"Content-Type": "application/json"},
            )
            assert r.status_code == 200, r.text
            assert r.json() == {"status": "verification_sent", "email": email}
            assert "session_token" not in s.cookies.get_dict(), "register must not issue a session cookie"

            # Verify + login: the same-attribute cookie only shows up here.
            _run(_mark_verified(email))
            r2 = _login(s, email, TEST_PASSWORD)
            assert r2.status_code == 200, r2.text
            assert "session_token" in s.cookies.get_dict()

            p = s.get(f"{BASE_URL}/api/profile")
            assert p.status_code == 200
        finally:
            _run(_cleanup(email))


class TestLogout:
    def test_logout_clears_session(self, verified_user):
        email, password = verified_user
        s = requests.Session()
        r = _login(s, email, password)
        assert r.status_code == 200
        assert s.get(f"{BASE_URL}/api/auth/me").status_code == 200
        lo = s.post(f"{BASE_URL}/api/auth/logout")
        assert lo.status_code == 200
        # After logout the server should invalidate the session; clear cookies for good measure
        s.cookies.clear()
        me = s.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 401


class TestProtectedEndpointsCookieGate:
    """Owner-scoped endpoints: must 401 without a session, 200 with one."""

    ENDPOINTS = [
        ("GET", "/api/garage"),
        ("GET", "/api/profile"),
    ]

    @pytest.mark.parametrize("method,path", ENDPOINTS)
    def test_returns_401_without_cookie(self, method, path):
        r = requests.request(method, f"{BASE_URL}{path}")
        assert r.status_code == 401, f"{method} {path} expected 401, got {r.status_code}"

    @pytest.mark.parametrize("method,path", ENDPOINTS)
    def test_returns_200_with_cookie(self, method, path, verified_user):
        email, password = verified_user
        s = requests.Session()
        r = _login(s, email, password)
        assert r.status_code == 200
        r2 = s.request(method, f"{BASE_URL}{path}")
        assert r2.status_code == 200, f"{method} {path} expected 200, got {r2.status_code}: {r2.text[:200]}"

    def test_recognize_blocked_without_cookie(self):
        r = requests.post(f"{BASE_URL}/api/recognize", json={"image_base64": "abc"})
        assert r.status_code == 403, r.text
        assert r.json().get("code") == "demo_readonly", r.text


class TestGuestReadableEndpoints:
    """Guest browsing is a first-class read-only experience (optional_user) —
    these must stay public with NO cookie at all. Regression guard for that
    design decision, not a cookie-gate test."""

    ENDPOINTS = [
        ("GET", "/api/feed"),
        ("GET", "/api/map/points"),
    ]

    @pytest.mark.parametrize("method,path", ENDPOINTS)
    def test_returns_200_without_cookie(self, method, path):
        r = requests.request(method, f"{BASE_URL}{path}")
        assert r.status_code == 200, f"{method} {path} expected 200 (guest-readable), got {r.status_code}"


class TestBearerFallback:
    """The auth module also accepts Authorization: Bearer <token>."""

    def test_bearer_token_from_login_works(self, verified_user):
        email, password = verified_user
        s = requests.Session()
        r = _login(s, email, password)
        assert r.status_code == 200
        token = s.cookies.get("session_token")
        assert token
        # Use a fresh session (no cookie) with bearer header
        r2 = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r2.status_code == 200
        assert r2.json()["email"] == email
