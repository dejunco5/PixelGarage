"""Iteration 117 — password reset (forgot + reset), welcome, digest preview, reply-to.

Covers:
- POST /api/auth/forgot-password -> generic 200 {ok:true} for unknown / google / real emails (no enumeration)
- POST /api/auth/reset-password with garbage/expired token -> 400
- Reset happy path via token injection: new password works, old password fails,
  reset token is single-use, all sessions invalidated.
- POST /api/profile/digest-preview -> 200 (sent:false OK for @example.com), CSRF required.
- Regression: guest write blocked, verified-user write with CSRF works, register verification_sent.
"""
import os
import sys
import secrets
import asyncio
from datetime import datetime, timezone, timedelta

import pytest
import requests
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import auth as auth_mod  # noqa: E402

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]


def _rand_email():
    return f"qa_iter117_{secrets.token_hex(6)}@example.com"


@pytest.fixture(scope="module")
def created_emails():
    emails = []
    yield emails

    async def _cleanup():
        c = AsyncIOMotorClient(MONGO_URL)
        db = c[DB_NAME]
        users = await db.users.find({"email": {"$in": emails}}, {"user_id": 1}).to_list(100)
        uids = [u["user_id"] for u in users]
        if uids:
            await db.user_sessions.delete_many({"user_id": {"$in": uids}})
            await db.email_verifications.delete_many({"user_id": {"$in": uids}})
            await db.password_resets.delete_many({"user_id": {"$in": uids}})
            await db.notifications.delete_many({"user_id": {"$in": uids}})
            await db.users.delete_many({"user_id": {"$in": uids}})
        c.close()
    asyncio.run(_cleanup())


def _new_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json", "Origin": BASE_URL})
    return s


def _register_and_verify(email, password="TestPass9!"):
    """Register + verify a fresh user via token injection. Returns an authed session."""
    s = _new_session()
    r = s.post(f"{BASE_URL}/api/auth/register",
               json={"name": "QA117", "email": email, "password": password, "accepted_terms": True})
    assert r.status_code == 200, r.text
    assert r.json().get("status") == "verification_sent"

    async def _inject():
        c = AsyncIOMotorClient(MONGO_URL); db = c[DB_NAME]
        u = await db.users.find_one({"email": email})
        raw = "test_" + secrets.token_urlsafe(16)
        now = datetime.now(timezone.utc)
        await db.email_verifications.insert_one({
            "user_id": u["user_id"], "email": email,
            "token_hash": auth_mod.hash_token(raw),
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=24)).isoformat(),
            "expires_at_ts": now + timedelta(hours=24),
        })
        c.close()
        return raw, u["user_id"]

    raw, uid = asyncio.run(_inject())
    r = s.post(f"{BASE_URL}/api/auth/verify-email", json={"token": raw})
    assert r.status_code == 200, r.text
    csrf = s.cookies.get("csrf_token")
    assert csrf
    s.headers.update({"X-CSRF-Token": csrf})
    return s, uid


def _inject_reset_token(user_id, email, ttl_sec=3600, consumed=False):
    async def _do():
        c = AsyncIOMotorClient(MONGO_URL); db = c[DB_NAME]
        raw = "reset_" + secrets.token_urlsafe(16)
        now = datetime.now(timezone.utc)
        await db.password_resets.insert_one({
            "user_id": user_id, "email": email,
            "token_hash": auth_mod.hash_token(raw),
            "created_at": now.isoformat(),
            "expires_at_ts": now + timedelta(seconds=ttl_sec),
            "consumed_at": now if consumed else None,
        })
        c.close()
        return raw
    return asyncio.run(_do())


# ---------- forgot-password: generic ----------

def test_forgot_password_unknown_email_generic_ok():
    s = _new_session()
    r = s.post(f"{BASE_URL}/api/auth/forgot-password",
               json={"email": f"no_such_{secrets.token_hex(4)}@example.com"})
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_forgot_password_real_email_generic_ok(created_emails):
    email = _rand_email()
    created_emails.append(email)
    s, uid = _register_and_verify(email)
    r = _new_session().post(f"{BASE_URL}/api/auth/forgot-password", json={"email": email})
    assert r.status_code == 200
    assert r.json() == {"ok": True}


# ---------- reset-password: bad/expired token ----------

def test_reset_password_garbage_token_400():
    r = _new_session().post(f"{BASE_URL}/api/auth/reset-password",
                            json={"token": "garbage123", "new_password": "NewPass9!"})
    assert r.status_code == 400


def test_reset_password_short_password_422():
    r = _new_session().post(f"{BASE_URL}/api/auth/reset-password",
                            json={"token": "abc", "new_password": "short"})
    # Pydantic min_length=8 -> 422
    assert r.status_code == 422


def test_reset_password_expired_token_400(created_emails):
    email = _rand_email()
    created_emails.append(email)
    _, uid = _register_and_verify(email)
    # ttl_sec negative => already expired
    async def _do():
        c = AsyncIOMotorClient(MONGO_URL); db = c[DB_NAME]
        raw = "reset_" + secrets.token_urlsafe(16)
        now = datetime.now(timezone.utc)
        await db.password_resets.insert_one({
            "user_id": uid, "email": email,
            "token_hash": auth_mod.hash_token(raw),
            "created_at": now.isoformat(),
            "expires_at_ts": now - timedelta(seconds=10),
            "consumed_at": None,
        })
        c.close()
        return raw
    raw = asyncio.run(_do())
    r = _new_session().post(f"{BASE_URL}/api/auth/reset-password",
                            json={"token": raw, "new_password": "NewPass9!"})
    assert r.status_code == 400


# ---------- reset-password: happy path ----------

def test_reset_password_happy_path_and_single_use(created_emails):
    email = _rand_email()
    created_emails.append(email)
    old_pw = "TestPass9!"
    new_pw = "NewPass9!Reset"
    old_session, uid = _register_and_verify(email, old_pw)

    # inject reset token
    raw = _inject_reset_token(uid, email)

    # reset
    r = _new_session().post(f"{BASE_URL}/api/auth/reset-password",
                            json={"token": raw, "new_password": new_pw})
    assert r.status_code == 200, r.text
    assert r.json() == {"ok": True}

    # single-use: reusing token fails
    r2 = _new_session().post(f"{BASE_URL}/api/auth/reset-password",
                             json={"token": raw, "new_password": "Another9!"})
    assert r2.status_code == 400

    # old password FAILS
    r3 = _new_session().post(f"{BASE_URL}/api/auth/login",
                             json={"email": email, "password": old_pw})
    assert r3.status_code == 401

    # new password WORKS
    s = _new_session()
    r4 = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": new_pw})
    assert r4.status_code == 200, r4.text
    assert "session_token" in {c.name for c in s.cookies}

    # old session invalidated (cookies from _register_and_verify)
    me_old = old_session.get(f"{BASE_URL}/api/auth/me")
    assert me_old.status_code == 401, f"expected old session invalidated, got {me_old.status_code}"


# ---------- digest-preview ----------

def test_digest_preview_requires_auth():
    r = _new_session().post(f"{BASE_URL}/api/profile/digest-preview")
    # 401 (no session) or 403 (CSRF middleware fires first) both indicate the
    # endpoint is properly gated — the important thing is it's NOT 200.
    assert r.status_code in (401, 403)


def test_digest_preview_requires_csrf(created_emails):
    email = _rand_email()
    created_emails.append(email)
    s, _ = _register_and_verify(email)
    # strip CSRF header
    s2 = requests.Session()
    s2.cookies.update(s.cookies)
    s2.headers.update({"Content-Type": "application/json", "Origin": BASE_URL})
    r = s2.post(f"{BASE_URL}/api/profile/digest-preview")
    assert r.status_code == 403, r.text


def test_digest_preview_returns_200_with_csrf(created_emails):
    email = _rand_email()
    created_emails.append(email)
    s, _ = _register_and_verify(email)
    r = s.post(f"{BASE_URL}/api/profile/digest-preview")
    assert r.status_code == 200, r.text
    body = r.json()
    assert "sent" in body and "email" in body
    assert body["email"] == email
    # For @example.com throwaway, sent is likely False — that's expected.
    assert isinstance(body["sent"], bool)


# ---------- regression ----------

def test_register_still_returns_verification_sent(created_emails):
    email = _rand_email()
    created_emails.append(email)
    r = _new_session().post(f"{BASE_URL}/api/auth/register",
                            json={"name": "QA117R", "email": email, "password": "TestPass9!",
                                  "accepted_terms": True})
    assert r.status_code == 200
    assert r.json().get("status") == "verification_sent"


def test_guest_write_blocked_verified_write_ok(created_emails):
    # Reuse the verified user from an earlier test to avoid the per-IP register
    # throttle. We look up the last created email and re-login instead.
    if not created_emails:
        pytest.skip("no verified user available")
    email = created_emails[0]
    # login as an already-verified user
    s = _new_session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": "TestPass9!"})
    if r.status_code != 200:
        # this user may have had its password reset in an earlier test; try new pw
        r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": "NewPass9!Reset"})
    assert r.status_code == 200, r.text
    csrf = s.cookies.get("csrf_token")
    assert csrf
    s.headers.update({"X-CSRF-Token": csrf})
    r = s.put(f"{BASE_URL}/api/profile", json={"name": "Renamed QA117"})
    assert r.status_code == 200, r.text
    assert r.json().get("name") == "Renamed QA117"

    # guest write blocked -> demo session then try to write
    g = _new_session()
    r = g.post(f"{BASE_URL}/api/auth/demo")
    assert r.status_code == 200
    csrf = g.cookies.get("csrf_token")
    if csrf:
        g.headers.update({"X-CSRF-Token": csrf})
    r = g.put(f"{BASE_URL}/api/profile", json={"name": "guest hack"})
    assert r.status_code == 403
