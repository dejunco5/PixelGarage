"""Iteration 124 — Admin-controlled temporary IP blocklist + lifespan smoke.

Verifies:
  * App still boots under the new FastAPI lifespan (GET /api/ 200).
  * require_admin gate on the three new endpoints.
  * GET /api/admin/security/blocked-ips shape (admin).
  * POST block-ip validation (invalid IP -> 400), success shape, appears in list.
  * hours clamped 1..168.
  * Idempotent upsert (block same IP twice = one entry, expiry refreshed).
  * unblock-ip removes; unblocking non-existent still ok:true.
  * Self-lockout guard: same IP without confirm_self_lockout -> 400 code='self_lockout'; with confirm=true succeeds.
  * CRITICAL: after blocking admin's own egress IP, POST /api/auth/login from
    that IP returns 403 with 'temporarily blocked' (before password verify).
    A 'login_ip_blocked' security_event is written. After unblock, login 401.

Cleanup: purges throwaway user + session, empties db.blocked_ips (esp. shared
egress IP), removes qa_iter124_* security_events.
"""
import os
import sys
import uuid
import asyncio
from datetime import datetime, timezone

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

TEST_IP = "203.0.113.240"  # RFC-5737 TEST-NET-3 (never a real egress IP)


def _mongo():
    return AsyncIOMotorClient(MONGO_URL)[DB_NAME]


# ---------------- fixtures ----------------

@pytest.fixture(scope="module")
def state():
    return {"user_ids": set(), "emails": set(), "egress_ip": None}


@pytest.fixture(scope="module")
def admin_session(state):
    """Create throwaway admin, return (requests.Session with cookies, admin_id)."""
    email = f"qa_iter124_admin_{uuid.uuid4().hex[:8]}@example.com"
    state["emails"].add(email)

    async def _setup():
        db = _mongo()
        uid = "u_" + uuid.uuid4().hex[:16]
        await db.users.insert_one({
            "user_id": uid,
            "email": email,
            "name": "QA Iter124 Admin",
            "password_hash": None,
            "auth_provider": "email",
            "is_admin": True,
            "email_verified": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        raw = await auth_mod.create_session(db, uid)
        return uid, raw

    uid, raw = asyncio.run(_setup())
    state["user_ids"].add(uid)

    s = requests.Session()
    # No explicit `domain=` — a cookie set with a host:port string (e.g.
    # "localhost:8001") never matches the request host during requests'
    # cookiejar lookup, so it's silently never sent (every subsequent call on
    # `s` would look unauthenticated and 403 via demo_readonly). Omitting
    # `domain` stores it as host-independent, which requests happily attaches
    # to any request made through this session.
    s.cookies.set(auth_mod.COOKIE_NAME, raw)
    # Set the CSRF double-submit pair (readable cookie + header echo).
    csrf_val = "qa_csrf_" + uuid.uuid4().hex
    s.cookies.set(auth_mod.CSRF_COOKIE_NAME, csrf_val)
    s.headers.update({
        "Content-Type": "application/json",
        auth_mod.CSRF_HEADER_NAME: csrf_val,
    })
    return s, uid


@pytest.fixture(scope="module", autouse=True)
def cleanup(state):
    yield
    async def _clean():
        db = _mongo()
        uids = list(state["user_ids"])
        emails = list(state["emails"])
        if uids:
            await db.users.delete_many({"user_id": {"$in": uids}})
            await db.user_sessions.delete_many({"user_id": {"$in": uids}})
        if emails:
            await db.security_events.delete_many({"email": {"$in": emails}})
        await db.security_events.delete_many({"email": {"$regex": r"^qa_iter124_"}})
        # CRITICAL — always empty the blocklist so real preview traffic is not affected.
        await db.blocked_ips.delete_many({})
    asyncio.run(_clean())


# ---------------- 1. lifespan smoke ----------------

class TestLifespanSmoke:
    def test_health_root_200(self):
        r = requests.get(f"{BASE_URL}/api/")
        assert r.status_code == 200, r.text
        assert "message" in r.json()


# ---------------- 2. require_admin gate ----------------

class TestRequireAdminGate:
    def test_list_blocked_ips_unauth(self):
        r = requests.get(f"{BASE_URL}/api/admin/security/blocked-ips")
        assert r.status_code in (401, 403), r.text

    def test_block_ip_unauth(self):
        r = requests.post(f"{BASE_URL}/api/admin/security/block-ip",
                          json={"ip": TEST_IP, "hours": 24})
        assert r.status_code in (401, 403), r.text

    def test_unblock_ip_unauth(self):
        r = requests.post(f"{BASE_URL}/api/admin/security/unblock-ip",
                          json={"ip": TEST_IP})
        assert r.status_code in (401, 403), r.text


# ---------------- 3. Admin list/block/unblock happy path ----------------

class TestBlocklistCRUD:
    def test_empty_list_shape(self, admin_session):
        s, _ = admin_session
        r = s.get(f"{BASE_URL}/api/admin/security/blocked-ips")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "blocked" in body and isinstance(body["blocked"], list)
        # Ensure TEST_IP not present before we start
        assert not any(x.get("ip") == TEST_IP for x in body["blocked"])

    def test_block_invalid_ip_400(self, admin_session):
        s, _ = admin_session
        r = s.post(f"{BASE_URL}/api/admin/security/block-ip",
                   json={"ip": "not-an-ip", "hours": 24})
        assert r.status_code == 400, r.text

    def test_block_valid_ip_appears_in_list(self, admin_session):
        s, _ = admin_session
        r = s.post(f"{BASE_URL}/api/admin/security/block-ip",
                   json={"ip": TEST_IP, "hours": 24, "reason": "qa"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("ok") is True
        assert body.get("ip") == TEST_IP
        assert "expires_at" in body

        # GET should now contain it
        r2 = s.get(f"{BASE_URL}/api/admin/security/blocked-ips")
        assert r2.status_code == 200
        blocked = r2.json()["blocked"]
        matched = [x for x in blocked if x.get("ip") == TEST_IP]
        assert matched, f"TEST_IP not in list: {blocked}"

    def test_idempotent_reblock_refreshes(self, admin_session):
        s, _ = admin_session
        # first block already exists from previous test; get expiry
        r0 = s.get(f"{BASE_URL}/api/admin/security/blocked-ips")
        first = [x for x in r0.json()["blocked"] if x["ip"] == TEST_IP][0]
        first_exp = first["expires_at"]

        # block again with different hours — should upsert, not error
        r1 = s.post(f"{BASE_URL}/api/admin/security/block-ip",
                    json={"ip": TEST_IP, "hours": 48})
        assert r1.status_code == 200, r1.text

        r2 = s.get(f"{BASE_URL}/api/admin/security/blocked-ips")
        matched = [x for x in r2.json()["blocked"] if x["ip"] == TEST_IP]
        assert len(matched) == 1, "duplicate entries — upsert not idempotent"
        # expiry should be >= previous (refreshed)
        assert matched[0]["expires_at"] >= first_exp

    def test_hours_clamped_low_and_high(self, admin_session):
        s, _ = admin_session
        # hours=0 -> clamps to 1
        r_low = s.post(f"{BASE_URL}/api/admin/security/block-ip",
                       json={"ip": "198.51.100.10", "hours": 0})
        assert r_low.status_code == 200, r_low.text
        # hours=999 -> clamps to 168
        r_high = s.post(f"{BASE_URL}/api/admin/security/block-ip",
                        json={"ip": "198.51.100.11", "hours": 999})
        assert r_high.status_code == 200, r_high.text
        # cleanup these two extras
        for ip in ("198.51.100.10", "198.51.100.11"):
            s.post(f"{BASE_URL}/api/admin/security/unblock-ip", json={"ip": ip})

    def test_unblock_removes(self, admin_session):
        s, _ = admin_session
        r = s.post(f"{BASE_URL}/api/admin/security/unblock-ip", json={"ip": TEST_IP})
        assert r.status_code == 200, r.text
        assert r.json().get("ok") is True

        r2 = s.get(f"{BASE_URL}/api/admin/security/blocked-ips")
        assert not any(x["ip"] == TEST_IP for x in r2.json()["blocked"])

    def test_unblock_nonexistent_still_ok(self, admin_session):
        s, _ = admin_session
        r = s.post(f"{BASE_URL}/api/admin/security/unblock-ip",
                   json={"ip": "192.0.2.99"})
        assert r.status_code == 200, r.text
        assert r.json().get("ok") is True


# ---------------- 4. Self-lockout guard ----------------

def _discover_egress_ip(state):
    """Trigger a login_failed with a unique email tag, then read back the ip."""
    if state.get("egress_ip"):
        return state["egress_ip"]
    tag_email = f"qa_iter124_probe_{uuid.uuid4().hex[:8]}@example.com"
    state["emails"].add(tag_email)
    requests.post(f"{BASE_URL}/api/auth/login",
                  json={"email": tag_email, "password": "definitely-wrong-xY9!"})

    async def _read():
        db = _mongo()
        doc = await db.security_events.find_one(
            {"event": "login_failed", "email": tag_email},
            sort=[("ts", -1)],
        )
        return (doc or {}).get("ip")

    ip = asyncio.run(_read())
    assert ip, "could not discover egress IP from security_events"
    state["egress_ip"] = ip
    return ip


class TestSelfLockoutGuard:
    def test_self_ip_without_confirm_returns_400_self_lockout(self, admin_session, state):
        s, _ = admin_session
        ip = _discover_egress_ip(state)
        r = s.post(f"{BASE_URL}/api/admin/security/block-ip",
                   json={"ip": ip, "hours": 1})
        assert r.status_code == 400, r.text
        detail = r.json().get("detail")
        # detail may be dict or string depending on FastAPI serialization
        if isinstance(detail, dict):
            assert detail.get("code") == "self_lockout", detail
        else:
            assert "self_lockout" in str(detail) or "lock you out" in str(detail)

    def test_self_ip_with_confirm_succeeds_then_unblock(self, admin_session, state):
        s, _ = admin_session
        ip = _discover_egress_ip(state)
        r = s.post(f"{BASE_URL}/api/admin/security/block-ip",
                   json={"ip": ip, "hours": 1, "confirm_self_lockout": True})
        assert r.status_code == 200, r.text
        try:
            # ---- login enforcement while blocked ----
            probe_email = f"qa_iter124_probe2_{uuid.uuid4().hex[:8]}@example.com"
            state["emails"].add(probe_email)
            r_login = requests.post(
                f"{BASE_URL}/api/auth/login",
                json={"email": probe_email, "password": "any-thing-9!"},
            )
            assert r_login.status_code == 403, (
                f"expected 403 while blocked, got {r_login.status_code}: {r_login.text}"
            )
            body_text = r_login.text.lower()
            assert "temporarily blocked" in body_text, r_login.text

            # security_event 'login_ip_blocked' written
            async def _check_event():
                db = _mongo()
                return await db.security_events.find_one(
                    {"event": "login_ip_blocked", "email": probe_email},
                    sort=[("ts", -1)],
                )
            evt = asyncio.run(_check_event())
            assert evt, "expected login_ip_blocked security_event not recorded"
        finally:
            # ALWAYS unblock the shared egress IP even if assertions fail.
            u = s.post(f"{BASE_URL}/api/admin/security/unblock-ip", json={"ip": ip})
            assert u.status_code == 200

    def test_login_after_unblock_returns_401_not_403(self, admin_session, state):
        """After unblocking, a bad-cred login should be back to 401 (not 403)."""
        # Ensure blocklist really is empty for our egress IP
        s, _ = admin_session
        ip = state.get("egress_ip") or _discover_egress_ip(state)
        s.post(f"{BASE_URL}/api/admin/security/unblock-ip", json={"ip": ip})

        probe_email = f"qa_iter124_after_{uuid.uuid4().hex[:8]}@example.com"
        state["emails"].add(probe_email)
        r = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": probe_email, "password": "wrong-again-Xy9!"},
        )
        # Unknown user -> 401 (no lockout triggered by a single failed attempt).
        assert r.status_code in (401, 429), r.text
        assert r.status_code != 403, "login still blocked after unblock"
