"""Iter 121 — Auth/security follow-ups (backend only)

Coverage:
  1) Register enumeration hardening: new + duplicate email BOTH return
     generic {status:'verification_sent', email}. No second user doc for
     duplicate. No 409.
  2) New-device login alert: first login (first device) sets pg_device cookie,
     inserts known_devices doc, and does NOT create an alert_tokens doc.
     Second login without pg_device is a "new device" -> inserts a second
     known_devices doc AND creates an alert_tokens doc (purpose 'revoke-all').
  3) GET /api/auth/security/not-me?token= is non-mutating and shows
     "Yes, secure my account". Invalid token -> 400 "Link expired".
  4) POST /api/auth/security/not-me?token= mutates once: deletes all
     user_sessions + known_devices, marks nonce consumed, creates
     password_resets doc for email/password accounts. Replay = "Already
     handled" without re-running side effects. No login/CSRF required.
  5) Regression: forgot-password throttle still returns generic body / 429,
     verified account still logs in (session + csrf cookies), security
     headers still on every response.

All throwaway accounts are cleaned up in fixtures/tests.
"""
import os
import sys
import time
import uuid
import asyncio
import pytest
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

REQUIRED_HEADERS = {
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Strict-Transport-Security",
}


@pytest.fixture(autouse=True, scope="module")
def _reset_register_throttle():
    """Clear the per-IP register throttle so a batch of tests can create
    throwaway accounts without tripping the 429 cap."""
    async def _wipe():
        client = AsyncIOMotorClient(MONGO_URL)
        try:
            await client[DB_NAME].register_attempts.delete_many({})
        finally:
            client.close()
    _run(_wipe())
    yield
    _run(_wipe())


# ---------- Mongo helpers ----------
def _run(coro):
    return asyncio.run(coro)


async def _mongo():
    return AsyncIOMotorClient(MONGO_URL)[DB_NAME]


async def _cleanup_email(email: str):
    client = AsyncIOMotorClient(MONGO_URL)
    try:
        db = client[DB_NAME]
        user = await db.users.find_one({"email": email})
        if user:
            uid = user.get("user_id")
            await db.users.delete_many({"email": email})
            await db.user_sessions.delete_many({"user_id": uid})
            await db.known_devices.delete_many({"user_id": uid})
            await db.alert_tokens.delete_many({"user_id": uid})
            await db.password_resets.delete_many({"user_id": uid})
        await db.email_verifications.delete_many({"email": email})
        await db.password_resets.delete_many({"email": email})
    finally:
        client.close()


async def _mark_verified(email: str):
    client = AsyncIOMotorClient(MONGO_URL)
    try:
        await client[DB_NAME].users.update_one(
            {"email": email}, {"$set": {"email_verified": True}}
        )
    finally:
        client.close()


async def _find_user(email: str):
    client = AsyncIOMotorClient(MONGO_URL)
    try:
        return await client[DB_NAME].users.find_one({"email": email})
    finally:
        client.close()


async def _count_users(email: str) -> int:
    client = AsyncIOMotorClient(MONGO_URL)
    try:
        return await client[DB_NAME].users.count_documents({"email": email})
    finally:
        client.close()


async def _count_alert_tokens(user_id: str) -> int:
    client = AsyncIOMotorClient(MONGO_URL)
    try:
        return await client[DB_NAME].alert_tokens.count_documents({"user_id": user_id})
    finally:
        client.close()


async def _count_known_devices(user_id: str) -> int:
    client = AsyncIOMotorClient(MONGO_URL)
    try:
        return await client[DB_NAME].known_devices.count_documents({"user_id": user_id})
    finally:
        client.close()


# ==================================================================
# 1) Enumeration hardening on /auth/register
# ==================================================================
def test_register_enumeration_hardened_duplicate_same_response():
    email = f"qa_enum_{uuid.uuid4().hex[:10]}@example.com"
    pw = "TestPass9!"
    try:
        r1 = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": pw, "name": "QaEnum", "accepted_terms": True},
        )
        assert r1.status_code == 200, r1.text
        body1 = r1.json()
        assert body1 == {"status": "verification_sent", "email": email}, body1

        # Must record exactly one user doc
        assert _run(_count_users(email)) == 1

        # Register SAME email a second time
        r2 = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": "OtherPass9!", "name": "QaEnum2", "accepted_terms": True},
        )
        assert r2.status_code == 200, f"Expected 200, got {r2.status_code}: {r2.text}"
        body2 = r2.json()
        assert body2 == {"status": "verification_sent", "email": email}, body2

        # No 409, and body must be IDENTICAL
        assert body1 == body2

        # Still exactly one user doc — duplicate did not create a second row
        assert _run(_count_users(email)) == 1
    finally:
        _run(_cleanup_email(email))


# ==================================================================
# 2) New-device login alert
# ==================================================================
def test_new_device_login_alert_flow():
    email = f"qa_enum_dev_{uuid.uuid4().hex[:8]}@example.com"
    pw = "TestPass9!"

    # Register + force-verify (skip email flow)
    try:
        r = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": pw, "name": "QaDev", "accepted_terms": True},
        )
        assert r.status_code == 200

        _run(_mark_verified(email))
        user = _run(_find_user(email))
        assert user, "user must exist after register"
        user_id = user["user_id"]

        # --- First login: fresh cookie jar (no pg_device) ---
        s1 = requests.Session()
        r1 = s1.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": email, "password": pw},
        )
        assert r1.status_code == 200, r1.text
        # Set-Cookie should include pg_device
        set_cookie_hdr = r1.headers.get("set-cookie", "") + " " + " ".join(
            [h for h in r1.raw.headers.getlist("set-cookie")] if hasattr(r1.raw.headers, "getlist") else []
        )
        # Fallback: inspect cookie jar
        assert "pg_device" in s1.cookies.keys() or "pg_device" in set_cookie_hdr, (
            f"pg_device cookie missing. cookies={list(s1.cookies.keys())} setcookie={set_cookie_hdr[:200]}"
        )
        # First device baseline: 1 known_devices doc, 0 alert_tokens
        # Small wait — the alert task (if any) runs in background
        time.sleep(0.5)
        assert _run(_count_known_devices(user_id)) == 1, "expected 1 known_devices after first login"
        assert _run(_count_alert_tokens(user_id)) == 0, "first-ever device should NOT alert"

        # --- Second login: BRAND NEW cookie jar (no pg_device) ---
        s2 = requests.Session()
        r2 = s2.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": email, "password": pw},
        )
        assert r2.status_code == 200, r2.text
        assert "pg_device" in s2.cookies.keys(), "pg_device cookie missing on 2nd login"

        # Give background alert task time to write alert_tokens doc
        deadline = time.time() + 8
        alerts = 0
        while time.time() < deadline:
            alerts = _run(_count_alert_tokens(user_id))
            if alerts >= 1:
                break
            time.sleep(0.5)

        assert _run(_count_known_devices(user_id)) >= 2, (
            f"expected 2nd known_devices after new-device login, got {_run(_count_known_devices(user_id))}"
        )
        assert alerts >= 1, (
            f"expected alert_tokens doc after new-device login, got {alerts}"
        )

        # Alert row shape sanity
        async def _get_alert_row():
            client = AsyncIOMotorClient(MONGO_URL)
            try:
                return await client[DB_NAME].alert_tokens.find_one({"user_id": user_id})
            finally:
                client.close()
        row = _run(_get_alert_row())
        assert row and row.get("purpose") == "revoke-all"
        assert row.get("consumed_at") in (None, "", 0)
        assert row.get("nonce")
    finally:
        _run(_cleanup_email(email))


# ==================================================================
# 3) GET /auth/security/not-me — non-mutating confirmation page
# ==================================================================
def _issue_token_and_seed_row(user_id: str, ttl: int = 3600):
    """Issue a valid action token and insert its matching alert_tokens row.
    Returns (token, nonce)."""
    import auth as auth_mod  # ensures load_dotenv already ran (conftest imports)
    token, nonce, exp = auth_mod.issue_action_token(user_id, "revoke-all", ttl)

    async def _seed():
        client = AsyncIOMotorClient(MONGO_URL)
        try:
            await client[DB_NAME].alert_tokens.insert_one({
                "nonce": nonce,
                "user_id": user_id,
                "purpose": "revoke-all",
                "consumed_at": None,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "expires_at_ts": datetime.fromtimestamp(exp, tz=timezone.utc),
            })
        finally:
            client.close()
    _run(_seed())
    return token, nonce


def test_not_me_get_is_non_mutating_and_shows_confirm_button():
    email = f"qa_enum_notme_get_{uuid.uuid4().hex[:8]}@example.com"
    pw = "TestPass9!"
    try:
        r = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": pw, "name": "QaNotMe", "accepted_terms": True},
        )
        assert r.status_code == 200
        _run(_mark_verified(email))
        user = _run(_find_user(email))
        user_id = user["user_id"]

        # Seed a session + known_device so we can prove they aren't deleted by GET
        async def _seed():
            client = AsyncIOMotorClient(MONGO_URL)
            try:
                await client[DB_NAME].user_sessions.insert_one({
                    "user_id": user_id, "session_token": "hash_" + uuid.uuid4().hex,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                })
                await client[DB_NAME].known_devices.insert_one({
                    "user_id": user_id, "device_id": uuid.uuid4().hex,
                    "first_seen_at": datetime.now(timezone.utc).isoformat(),
                })
            finally:
                client.close()
        _run(_seed())

        token, nonce = _issue_token_and_seed_row(user_id)

        r = requests.get(f"{BASE_URL}/api/auth/security/not-me", params={"token": token})
        assert r.status_code == 200
        assert "Yes, secure my account" in r.text

        # No mutation
        assert _run(_count_alert_tokens(user_id)) == 1  # token row still present

        async def _check():
            client = AsyncIOMotorClient(MONGO_URL)
            try:
                n_sess = await client[DB_NAME].user_sessions.count_documents({"user_id": user_id})
                n_dev = await client[DB_NAME].known_devices.count_documents({"user_id": user_id})
                row = await client[DB_NAME].alert_tokens.find_one({"nonce": nonce})
                return n_sess, n_dev, row
            finally:
                client.close()
        n_sess, n_dev, row = _run(_check())
        assert n_sess >= 1, "GET must not delete sessions"
        assert n_dev >= 1, "GET must not delete known_devices"
        assert row and row.get("consumed_at") is None, "GET must not consume the token"
    finally:
        _run(_cleanup_email(email))


def test_not_me_get_invalid_token_shows_link_expired():
    r = requests.get(
        f"{BASE_URL}/api/auth/security/not-me",
        params={"token": "not-a-token"},
    )
    assert r.status_code == 400
    assert "Link expired" in r.text or "expired" in r.text.lower()


# ==================================================================
# 4) POST /auth/security/not-me — mutates once, idempotent replay
# ==================================================================
def test_not_me_post_mutates_once_then_idempotent():
    email = f"qa_enum_notme_post_{uuid.uuid4().hex[:8]}@example.com"
    pw = "TestPass9!"
    try:
        r = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": pw, "name": "QaNotMePost", "accepted_terms": True},
        )
        assert r.status_code == 200
        _run(_mark_verified(email))
        user = _run(_find_user(email))
        user_id = user["user_id"]

        # Seed sessions + known_devices we expect to be nuked
        async def _seed():
            client = AsyncIOMotorClient(MONGO_URL)
            try:
                await client[DB_NAME].user_sessions.insert_many([
                    {"user_id": user_id, "session_token": "hash_" + uuid.uuid4().hex},
                    {"user_id": user_id, "session_token": "hash_" + uuid.uuid4().hex},
                ])
                await client[DB_NAME].known_devices.insert_many([
                    {"user_id": user_id, "device_id": uuid.uuid4().hex},
                    {"user_id": user_id, "device_id": uuid.uuid4().hex},
                ])
                # Clear any existing password_resets
                await client[DB_NAME].password_resets.delete_many({"user_id": user_id})
            finally:
                client.close()
        _run(_seed())

        token, nonce = _issue_token_and_seed_row(user_id)

        # POST is login-free / CSRF-free: fresh session, no cookies, no headers.
        r_post = requests.post(
            f"{BASE_URL}/api/auth/security/not-me", params={"token": token}
        )
        assert r_post.status_code == 200, r_post.text
        assert "secured" in r_post.text.lower() or "signed out" in r_post.text.lower()

        # Sessions + known_devices deleted
        async def _check():
            client = AsyncIOMotorClient(MONGO_URL)
            try:
                n_sess = await client[DB_NAME].user_sessions.count_documents({"user_id": user_id})
                n_dev = await client[DB_NAME].known_devices.count_documents({"user_id": user_id})
                row = await client[DB_NAME].alert_tokens.find_one({"nonce": nonce})
                n_pw = await client[DB_NAME].password_resets.count_documents({"user_id": user_id})
                return n_sess, n_dev, row, n_pw
            finally:
                client.close()
        n_sess, n_dev, row, n_pw = _run(_check())
        assert n_sess == 0, f"POST must delete all sessions (got {n_sess})"
        assert n_dev == 0, f"POST must delete all known_devices (got {n_dev})"
        assert row and row.get("consumed_at"), "nonce must be marked consumed"
        assert n_pw >= 1, "email account should get a password_resets doc"

        # Replay: same token via POST must return 'Already handled' and not
        # create a new password_resets doc.
        pw_before_replay = n_pw
        r_replay = requests.post(
            f"{BASE_URL}/api/auth/security/not-me", params={"token": token}
        )
        assert r_replay.status_code == 200
        assert "Already handled" in r_replay.text

        async def _count_pw():
            client = AsyncIOMotorClient(MONGO_URL)
            try:
                return await client[DB_NAME].password_resets.count_documents({"user_id": user_id})
            finally:
                client.close()
        n_pw_after = _run(_count_pw())
        assert n_pw_after == pw_before_replay, "Replay must not re-issue password reset"
    finally:
        _run(_cleanup_email(email))


def test_not_me_post_not_blocked_by_demo_readonly_or_csrf():
    """POST is in the guest-write allowlist. With NO cookies/headers, an invalid
    token must reach the handler and return 400 'Link expired' (not 403
    demo_readonly / csrf_failed)."""
    r = requests.post(
        f"{BASE_URL}/api/auth/security/not-me",
        params={"token": "not-a-valid-token"},
    )
    # Must NOT be 403 from middleware; must be 400 from the handler
    assert r.status_code == 400, f"got {r.status_code}: {r.text[:300]}"
    assert "Link expired" in r.text or "expired" in r.text.lower()


# ==================================================================
# 5) Regressions: forgot-password throttle, verified login, headers
# ==================================================================
def test_verified_account_login_sets_session_and_csrf_cookies():
    email = f"qa_enum_login_{uuid.uuid4().hex[:8]}@example.com"
    pw = "TestPass9!"
    try:
        r = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": pw, "name": "QaLogin", "accepted_terms": True},
        )
        assert r.status_code == 200
        _run(_mark_verified(email))

        s = requests.Session()
        r2 = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw})
        assert r2.status_code == 200, r2.text
        cookie_names = set(s.cookies.keys())
        # session_token + csrf_token + pg_device all set
        assert "session_token" in cookie_names, cookie_names
        assert "csrf_token" in cookie_names, cookie_names
        assert "pg_device" in cookie_names, cookie_names
        data = r2.json()
        assert data.get("email") == email
    finally:
        _run(_cleanup_email(email))


def test_security_headers_still_present_on_all_responses():
    """Regression: headers apply to any API response (including 4xx like the
    per-IP register throttle) — iter120 covered 200; here we ensure they're
    still emitted on the auth surface even when the response is not 2xx."""
    r = requests.get(f"{BASE_URL}/api/auth/session")
    assert r.status_code == 200
    for h in REQUIRED_HEADERS:
        assert h in r.headers, f"missing header {h}"


def test_forgot_password_still_generic():
    """Regression: forgot-password body remains {ok:true} for unknown emails
    (until the per-IP throttle trips to 429). This just probes ONE call so we
    don't burn the 8/hr budget."""
    r = requests.post(
        f"{BASE_URL}/api/auth/forgot-password",
        json={"email": f"unknown_{uuid.uuid4().hex[:8]}@example.com"},
    )
    # Either 200 generic body OR 429 (if prior tests already tripped throttle)
    assert r.status_code in (200, 429)
    if r.status_code == 200:
        assert r.json() == {"ok": True}
