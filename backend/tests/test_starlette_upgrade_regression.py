"""Regression tests for the Starlette 0.37 -> 1.3 major upgrade (FastAPI 0.140, uvicorn 0.51).

Covers the areas most likely to regress with the middleware/response-handling churn:
  * public health + anon session
  * security response headers (HSTS etc.) via the security_headers middleware
  * cookie auth lifecycle (register -> verify-email via token injection -> me -> logout)
  * Set-Cookie attributes on session_token (HttpOnly) and csrf_token (readable)
  * CSRF double-submit enforcement on state-changing endpoints
  * public community reads (anonymous)
  * admin security-events endpoint + top_ips aggregation
  * payments/status IDOR defense (401 unauth, 404 for non-owned session_id)
  * demo_readonly middleware still blocks guest writes with code 'demo_readonly'

Cleanup: any TEST_ / qa_starlette_ user, session, security_event, throwaway registration
attempts, email_verifications, password_resets, known_devices, and payment_transactions
we create are removed in fixtures.
"""
import os
import sys
import uuid
import secrets
import asyncio
from datetime import datetime, timezone, timedelta
from http.cookies import SimpleCookie

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402
import auth as auth_mod  # noqa: E402

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

STRONG_PW = "Tr0ub4dour&Spark"

# Cookie 'Secure' is dropped in local dev (core.config.COOKIE_SECURE) since a
# browser never stores a Secure cookie over plain HTTP — see test_auth_cookie.py.
EXPECT_SECURE = not (
    "localhost" in BASE_URL or "127.0.0.1" in BASE_URL or ".preview.emergentagent.com" in BASE_URL
)


# ---------------- helpers ----------------

def _mongo():
    return AsyncIOMotorClient(MONGO_URL)[DB_NAME]


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro) if False else asyncio.run(coro)


def _set_cookie_headers(resp: requests.Response):
    """Return list of raw Set-Cookie header values (requests concatenates them)."""
    raw = resp.raw.headers.getlist("Set-Cookie") if hasattr(resp.raw, "headers") else []
    if not raw:
        # Fallback for HTTPS via urllib3: split by comma is unsafe; use headers['Set-Cookie']
        v = resp.headers.get("Set-Cookie")
        raw = [v] if v else []
    return raw


# ---------------- fixtures ----------------

@pytest.fixture(scope="module")
def created_state():
    return {
        "emails": set(),
        "user_ids": set(),
        "session_ids": set(),
    }


@pytest.fixture(scope="module", autouse=True)
def cleanup(created_state):
    yield
    async def _clean():
        db = _mongo()
        emails = list(created_state["emails"])
        uids = list(created_state["user_ids"])
        if emails:
            await db.users.delete_many({"email": {"$in": emails}})
            await db.email_verifications.delete_many({"email": {"$in": emails}})
        if uids:
            await db.users.delete_many({"user_id": {"$in": uids}})
            await db.user_sessions.delete_many({"user_id": {"$in": uids}})
            await db.email_verifications.delete_many({"user_id": {"$in": uids}})
            await db.password_resets.delete_many({"user_id": {"$in": uids}})
            await db.known_devices.delete_many({"user_id": {"$in": uids}})
            await db.alert_tokens.delete_many({"user_id": {"$in": uids}})
            await db.payment_transactions.delete_many({"user_id": {"$in": uids}})
        await db.security_events.delete_many({"email": {"$regex": r"^qa_starlette_"}})
        await db.security_events.delete_many({"ip": "203.0.113.77"})
        await db.register_attempts.delete_many({})
    asyncio.run(_clean())


# ---------------- 1. Health / anon-safe endpoints ----------------

class TestHealthAndAnon:
    def test_health_root(self):
        r = requests.get(f"{BASE_URL}/api/")
        assert r.status_code == 200
        assert "message" in r.json()

    def test_auth_session_anonymous_200(self):
        r = requests.get(f"{BASE_URL}/api/auth/session")
        assert r.status_code == 200, r.text

    def test_auth_me_unauth_401(self):
        r = requests.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 401

    def test_security_headers_present(self):
        r = requests.get(f"{BASE_URL}/api/")
        assert r.status_code == 200
        # Middleware execution order under Starlette 1.3 must still run.
        assert r.headers.get("Strict-Transport-Security", "").startswith("max-age=")
        assert r.headers.get("X-Content-Type-Options") == "nosniff"
        assert r.headers.get("X-Frame-Options") == "DENY"
        assert "Content-Security-Policy" in r.headers


# ---------------- 2. Public community reads ----------------

class TestPublicReads:
    def test_public_feed_anonymous(self):
        r = requests.get(f"{BASE_URL}/api/feed?limit=3")
        assert r.status_code == 200, r.text
        data = r.json()
        # feed returns list or {items:[]}; accept either
        assert isinstance(data, (list, dict))


# ---------------- 3. Cookie auth lifecycle ----------------

class TestCookieAuthLifecycle:
    def test_full_cycle_register_verify_me_logout(self, created_state):
        email = f"qa_starlette_{uuid.uuid4().hex[:10]}@example.com"
        created_state["emails"].add(email)

        s = requests.Session()
        # 1) Register — should NOT create a session (email verification hard-gate)
        r = s.post(f"{BASE_URL}/api/auth/register", json={
            "email": email, "password": STRONG_PW, "name": "TEST Starlette",
            "accepted_terms": True,
        })
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("status") == "verification_sent", body
        assert not any(c.name == auth_mod.COOKIE_NAME for c in s.cookies)

        # 2) Inject an email verification token via Mongo, then POST verify-email
        raw_token = "test_" + secrets.token_urlsafe(8)

        async def _inject():
            db = _mongo()
            u = await db.users.find_one({"email": email})
            assert u, "user not created by register"
            created_state["user_ids"].add(u["user_id"])
            now = datetime.now(timezone.utc)
            await db.email_verifications.insert_one({
                "user_id": u["user_id"],
                "email": email,
                "token_hash": auth_mod.hash_token(raw_token),
                "created_at": now.isoformat(),
                "expires_at": (now + timedelta(hours=1)).isoformat(),
                "expires_at_ts": now + timedelta(hours=1),
            })
        asyncio.run(_inject())

        r = s.post(f"{BASE_URL}/api/auth/verify-email", json={"token": raw_token})
        assert r.status_code == 200, r.text
        user = r.json()
        assert user.get("email") == email

        # 3) Set-Cookie attributes: session_token HttpOnly; csrf_token readable
        raw_set_cookies = r.headers.get("Set-Cookie", "")
        # Use requests' cookiejar for value presence
        assert auth_mod.COOKIE_NAME in {c.name for c in s.cookies}
        assert auth_mod.CSRF_COOKIE_NAME in {c.name for c in s.cookies}
        # Inspect raw header string for attribute hints
        # (single header string joined by requests: contains multiple cookies)
        assert "HttpOnly" in raw_set_cookies
        assert "SameSite=lax" in raw_set_cookies.lower() or "samesite=lax" in raw_set_cookies.lower()
        assert ("Secure" in raw_set_cookies) == EXPECT_SECURE, \
            f"Expected secure={EXPECT_SECURE} in Set-Cookie, got: {raw_set_cookies}"

        # 4) /auth/me with cookie -> 200
        r = s.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 200, r.text
        assert r.json().get("email") == email

        # 5) logout -> 200; subsequent /me -> 401
        # logout is a state-changing POST, but path is in _GUEST_WRITE_ALLOW list,
        # AND cookie auth still needs CSRF? No — the demo_readonly path allow-list
        # short-circuits BEFORE the CSRF check. So plain POST works.
        r = s.post(f"{BASE_URL}/api/auth/logout")
        assert r.status_code == 200, r.text

        s2 = requests.Session()  # cookies were cleared server-side; also try clean session
        r = s.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 401


# ---------------- 4. CSRF enforcement on authed state-changing endpoint ----------------

class TestCSRFDoubleSubmit:
    def _auth_session(self, created_state):
        """Return a requests.Session authenticated via the register->verify path."""
        email = f"qa_starlette_{uuid.uuid4().hex[:10]}@example.com"
        created_state["emails"].add(email)
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/register", json={
            "email": email, "password": STRONG_PW, "name": "CSRF User",
            "accepted_terms": True,
        })
        assert r.status_code == 200, r.text
        raw_token = "test_" + secrets.token_urlsafe(8)

        async def _inject():
            db = _mongo()
            u = await db.users.find_one({"email": email})
            created_state["user_ids"].add(u["user_id"])
            now = datetime.now(timezone.utc)
            await db.email_verifications.insert_one({
                "user_id": u["user_id"], "email": email,
                "token_hash": auth_mod.hash_token(raw_token),
                "created_at": now.isoformat(),
                "expires_at": (now + timedelta(hours=1)).isoformat(),
                "expires_at_ts": now + timedelta(hours=1),
            })
            return u["user_id"]
        uid = asyncio.run(_inject())
        r = s.post(f"{BASE_URL}/api/auth/verify-email", json={"token": raw_token})
        assert r.status_code == 200
        return s, email, uid

    def test_csrf_missing_header_rejected(self, created_state):
        s, email, _ = self._auth_session(created_state)
        # PUT /api/profile (authenticated state-changing) with cookie but NO CSRF header
        r = s.put(f"{BASE_URL}/api/profile", json={"name": "NoCSRF Update"})
        assert r.status_code == 403, r.text
        assert r.json().get("code") == "csrf_failed"

    def test_csrf_mismatched_header_rejected(self, created_state):
        s, email, _ = self._auth_session(created_state)
        r = s.put(
            f"{BASE_URL}/api/profile",
            json={"name": "Wrong CSRF"},
            headers={auth_mod.CSRF_HEADER_NAME: "not-the-real-token"},
        )
        assert r.status_code == 403
        assert r.json().get("code") == "csrf_failed"

    def test_csrf_matched_accepted(self, created_state):
        s, email, uid = self._auth_session(created_state)
        csrf = s.cookies.get(auth_mod.CSRF_COOKIE_NAME)
        assert csrf, "csrf_token cookie not set after verify-email"
        new_name = f"CSRF OK {uuid.uuid4().hex[:4]}"
        r = s.put(
            f"{BASE_URL}/api/profile",
            json={"name": new_name},
            headers={auth_mod.CSRF_HEADER_NAME: csrf},
        )
        assert r.status_code == 200, r.text
        # verify persistence via GET
        r2 = s.get(f"{BASE_URL}/api/auth/me")
        assert r2.status_code == 200
        assert r2.json().get("name") == new_name


# ---------------- 5. Admin security-events endpoint ----------------

class TestAdminSecurityEvents:
    def test_unauth_401(self):
        r = requests.get(f"{BASE_URL}/api/admin/security-events")
        assert r.status_code == 401

    def _make_admin(self, created_state):
        email = f"qa_starlette_admin_{uuid.uuid4().hex[:8]}@example.com"
        created_state["emails"].add(email)

        async def _setup():
            db = _mongo()
            uid = "u_" + uuid.uuid4().hex[:16]
            await db.users.insert_one({
                "user_id": uid, "email": email, "name": "QA Admin",
                "password_hash": None, "auth_provider": "email",
                "is_admin": True, "email_verified": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
            created_state["user_ids"].add(uid)
            # Seed a few security_events with the same IP so top_ips has ordering to verify
            ip = "203.0.113.77"
            now = datetime.now(timezone.utc)
            docs = []
            for i in range(3):
                docs.append({
                    "event": "login_failed", "email": "victim@example.com",
                    "ip": ip, "ts": now, "created_at": now,
                })
            docs.append({
                "event": "login_lockout", "email": "victim@example.com",
                "ip": ip, "ts": now, "created_at": now,
            })
            docs.append({
                "event": "password_change", "email": email,
                "ip": ip, "ts": now, "created_at": now,
            })
            await db.security_events.insert_many(docs)
            # Create a session for this admin
            token = await auth_mod.create_session(db, uid)
            return uid, token
        uid, token = asyncio.run(_setup())
        s = requests.Session()
        # No explicit `domain=` — a cookie set with a host:port string never
        # matches the request host during requests' cookiejar lookup, so it's
        # silently never sent (see test_iter124_ip_blocklist.py for the same
        # bug and a fuller explanation).
        s.cookies.set(auth_mod.COOKIE_NAME, token)
        return s, uid

    def test_admin_lists_events_and_top_ips(self, created_state):
        s, uid = self._make_admin(created_state)
        r = s.get(f"{BASE_URL}/api/admin/security-events?limit=50")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "events" in body and isinstance(body["events"], list)
        assert "summary" in body and isinstance(body["summary"], dict)
        assert "total" in body
        assert "top_ips" in body and isinstance(body["top_ips"], list)
        # Our seeded IP should surface with failed>=3 and lockouts>=1
        seeded = [x for x in body["top_ips"] if x.get("ip") == "203.0.113.77"]
        assert seeded, f"seeded IP not in top_ips: {body['top_ips']}"
        row = seeded[0]
        assert row["failed"] >= 3
        assert row["lockouts"] >= 1

    def test_admin_filter_event_login_failed(self, created_state):
        s, uid = self._make_admin(created_state)
        r = s.get(f"{BASE_URL}/api/admin/security-events?event=login_failed&limit=50")
        assert r.status_code == 200
        events = r.json().get("events", [])
        if events:
            assert all(e.get("event") == "login_failed" for e in events)


# ---------------- 6. Payments IDOR ----------------

class TestPaymentsIDOR:
    def test_status_unauth_401(self):
        r = requests.get(f"{BASE_URL}/api/payments/status/cs_bogus_123")
        assert r.status_code == 401

    def test_status_non_owned_returns_404(self, created_state):
        # register + verify a throwaway user
        email = f"qa_starlette_{uuid.uuid4().hex[:10]}@example.com"
        created_state["emails"].add(email)
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/register", json={
            "email": email, "password": STRONG_PW, "name": "Pay User",
            "accepted_terms": True,
        })
        assert r.status_code == 200
        raw_token = "test_" + secrets.token_urlsafe(8)

        async def _inject():
            db = _mongo()
            u = await db.users.find_one({"email": email})
            created_state["user_ids"].add(u["user_id"])
            now = datetime.now(timezone.utc)
            await db.email_verifications.insert_one({
                "user_id": u["user_id"], "email": email,
                "token_hash": auth_mod.hash_token(raw_token),
                "created_at": now.isoformat(),
                "expires_at": (now + timedelta(hours=1)).isoformat(),
                "expires_at_ts": now + timedelta(hours=1),
            })
        asyncio.run(_inject())
        r = s.post(f"{BASE_URL}/api/auth/verify-email", json={"token": raw_token})
        assert r.status_code == 200

        # Non-owned/bogus session id — must be 404 (never reveals another user's session)
        r = s.get(f"{BASE_URL}/api/payments/status/cs_test_bogus_{uuid.uuid4().hex[:12]}")
        assert r.status_code == 404, r.text


# ---------------- 7. demo_readonly middleware ----------------

class TestDemoReadonly:
    def test_guest_write_blocked_403(self):
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/demo")
        assert r.status_code == 200, r.text
        # Any authenticated write not in the allow-list should get demo_readonly.
        # Use /api/profile PUT (state-changing, requires auth) with CSRF echoed so
        # that we specifically hit demo_readonly and NOT csrf_failed.
        csrf = s.cookies.get(auth_mod.CSRF_COOKIE_NAME)
        r = s.put(
            f"{BASE_URL}/api/profile",
            json={"name": "GuestTry"},
            headers={auth_mod.CSRF_HEADER_NAME: csrf or ""},
        )
        assert r.status_code == 403, r.text
        assert r.json().get("code") == "demo_readonly"

    def test_guest_read_allowed(self):
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/demo")
        assert r.status_code == 200
        r = s.get(f"{BASE_URL}/api/feed?limit=3")
        assert r.status_code == 200
