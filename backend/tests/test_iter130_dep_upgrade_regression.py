"""
Iteration 130: Tier-1 dependency upgrade regression tests.
Covers:
 - bcrypt 5.0 upgrade (esp. >72-byte password path in auth.py)
 - motor 3.7 / pymongo 4.17 read+aggregate paths (feed + admin endpoints)
 - Radix bumps are covered via frontend tests separately.

Uses external REACT_APP_BACKEND_URL. Creates throwaway users and cleans them up.
"""
import os
import asyncio
import secrets
import string
from datetime import datetime, timezone, timedelta

import pytest
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]


def _rand(n=6):
    return "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(n))


def _mk_email():
    return f"qa_dep+{_rand()}@example.com"


async def _inject_verify(email: str, raw_token: str):
    from motor.motor_asyncio import AsyncIOMotorClient
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import auth as auth_mod  # type: ignore

    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    u = await db.users.find_one({"email": email})
    assert u, f"user {email} not found for verify injection"
    now = datetime.now(timezone.utc)
    await db.email_verifications.insert_one({
        "user_id": u["user_id"],
        "email": email,
        "token_hash": auth_mod.hash_token(raw_token),
        "created_at": now.isoformat(),
        "expires_at": (now + timedelta(hours=24)).isoformat(),
        "expires_at_ts": now + timedelta(hours=24),
    })
    client.close()
    return u["user_id"]


async def _make_admin(user_id: str, on: bool):
    from motor.motor_asyncio import AsyncIOMotorClient
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    await db.users.update_one({"user_id": user_id}, {"$set": {"is_admin": on}})
    client.close()


async def _cleanup(user_id: str, email: str):
    from motor.motor_asyncio import AsyncIOMotorClient
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    # Only own sessions (never delete_many({}) — logs out preview users)
    await db.user_sessions.delete_many({"user_id": user_id})
    await db.email_verifications.delete_many({"user_id": user_id})
    await db.password_resets.delete_many({"user_id": user_id})
    await db.users.delete_one({"user_id": user_id})
    client.close()


def _register(email: str, password: str):
    return requests.post(
        f"{API}/auth/register",
        json={"email": email, "password": password, "accepted_terms": True, "name": "QA Dep"},
        timeout=30,
    )


def _verify(raw_token: str):
    return requests.post(f"{API}/auth/verify-email", json={"token": raw_token}, timeout=30)


def _login(email: str, password: str):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    return s, r


# ---------------------- Auth: normal password flow ----------------------
class TestAuthNormalPassword:
    def test_register_verify_login_wrongpw(self):
        email = _mk_email()
        pw = "GoodPass9!" + _rand()
        r = _register(email, pw)
        assert r.status_code == 200, r.text
        assert r.json().get("status") == "verification_sent"

        raw = "test_" + secrets.token_urlsafe(8)
        user_id = asyncio.run(_inject_verify(email, raw))
        try:
            vr = _verify(raw)
            assert vr.status_code == 200, vr.text

            _, lr = _login(email, pw)
            assert lr.status_code == 200, lr.text

            _, wr = _login(email, "WrongPass!!!")
            assert wr.status_code == 401
        finally:
            asyncio.run(_cleanup(user_id, email))


# ---------------------- Auth: bcrypt-5 >72-byte password ----------------------
class TestBcrypt5LongPassword:
    def test_long_password_register_and_login_no_500(self):
        email = _mk_email()
        # 98 bytes
        pw = "Aa1!" + ("x" * 94)
        assert len(pw.encode()) > 72

        r = _register(email, pw)
        assert r.status_code == 200, f"register with long pw failed: {r.status_code} {r.text}"
        assert r.json().get("status") == "verification_sent"

        raw = "test_" + secrets.token_urlsafe(8)
        user_id = asyncio.run(_inject_verify(email, raw))
        try:
            vr = _verify(raw)
            assert vr.status_code == 200, vr.text

            # Login with the same long pw MUST succeed (no 500)
            _, lr = _login(email, pw)
            assert lr.status_code == 200, f"long pw login failed: {lr.status_code} {lr.text}"
            assert "session" in "".join(lr.cookies.keys()).lower() or lr.cookies, "no cookie set"

            # Truncation-equivalence: a password sharing the first 72 bytes should also authenticate
            pw_same72 = pw.encode()[:72].decode() + "DIFFERENT_TAIL"
            _, lr2 = _login(email, pw_same72)
            assert lr2.status_code == 200, "bcrypt truncation-equivalence broken"

            # A password that differs in first 72 bytes must fail
            _, lr3 = _login(email, "Bb2@" + ("x" * 94))
            assert lr3.status_code == 401
        finally:
            asyncio.run(_cleanup(user_id, email))


# ---------------------- Feed (motor/pymongo read) ----------------------
class TestFeedRead:
    def test_feed_public_200(self):
        r = requests.get(f"{API}/feed?limit=10", timeout=30)
        assert r.status_code == 200, r.text
        j = r.json()
        # accept list or object w/ items
        if isinstance(j, dict):
            assert "items" in j or "feed" in j or "results" in j
        else:
            assert isinstance(j, list)


# ---------------------- Admin endpoints (aggregations) ----------------------
class TestAdminEndpoints:
    def test_admin_endpoints_all_200(self):
        email = _mk_email()
        pw = "AdmPass9!" + _rand()
        r = _register(email, pw)
        assert r.status_code == 200, r.text

        raw = "test_" + secrets.token_urlsafe(8)
        user_id = asyncio.run(_inject_verify(email, raw))
        try:
            assert _verify(raw).status_code == 200
            asyncio.run(_make_admin(user_id, True))

            s, lr = _login(email, pw)
            assert lr.status_code == 200

            for path in [
                "/admin/counts",
                "/admin/user-stats",
                "/admin/storage",
                "/admin/system-health",
                "/admin/scan-usage",
            ]:
                rr = s.get(f"{API}{path}", timeout=30)
                assert rr.status_code == 200, f"{path} -> {rr.status_code} {rr.text[:300]}"
        finally:
            asyncio.run(_make_admin(user_id, False))
            asyncio.run(_cleanup(user_id, email))
