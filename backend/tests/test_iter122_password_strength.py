"""Iter 122 — Server-authoritative weak-password gate on register / reset /
change-password. Frontend meter is UX only; here we exercise the API directly.

Coverage:
  1) Register weak-password gate: common / all-same / sequence / email-substring
     all return 400; strong password returns 200 {status:'verification_sent'}.
     Weak attempts MUST NOT create a user (check runs before existence step),
     so the same email can be reused across all weak attempts.
  2) Reset-password weak gate does NOT burn the single-use token: weak
     new_password → 400 AND token remains unconsumed; then same token + strong
     → 200 {ok:true}, token consumed, login succeeds with new password.
  3) Change-password weak gate: authenticated cookie+CSRF session, weak
     new_password → 400 (policy message); strong → 200; other sessions revoked.
  4) Regression: normal register → verify → login end-to-end still works.

Runs -n 0 (serial). Clears db.register_attempts around the suite.
"""
import os
import sys
import uuid
import asyncio
import secrets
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


# ---------- helpers ----------
def _run(coro):
    return asyncio.run(coro)


async def _cleanup_email(email: str):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        db = c[DB_NAME]
        u = await db.users.find_one({"email": email})
        uid = u.get("user_id") if u else None
        if uid:
            await db.user_sessions.delete_many({"user_id": uid})
            await db.known_devices.delete_many({"user_id": uid})
            await db.alert_tokens.delete_many({"user_id": uid})
            await db.password_resets.delete_many({"user_id": uid})
            await db.email_verifications.delete_many({"user_id": uid})
            await db.login_attempts.delete_many({})
        await db.users.delete_many({"email": email})
        await db.email_verifications.delete_many({"email": email})
        await db.password_resets.delete_many({"email": email})
    finally:
        c.close()


async def _mark_verified(email: str):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        await c[DB_NAME].users.update_one(
            {"email": email}, {"$set": {"email_verified": True}}
        )
    finally:
        c.close()


async def _find_user(email: str):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        return await c[DB_NAME].users.find_one({"email": email})
    finally:
        c.close()


async def _count_users(email: str) -> int:
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        return await c[DB_NAME].users.count_documents({"email": email})
    finally:
        c.close()


@pytest.fixture(autouse=True, scope="module")
def _reset_throttle():
    async def _wipe():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].register_attempts.delete_many({})
        finally:
            c.close()
    _run(_wipe())
    yield
    _run(_wipe())


# ==================================================================
# 1) Register weak-password gate
# ==================================================================
WEAK_CASES = [
    ("common", "password"),
    ("all_same", "aaaaaaaa"),
    ("sequence", "abcdefgh"),
]


def test_register_rejects_weak_passwords_and_creates_no_user():
    email = f"qa_pw_reg_{uuid.uuid4().hex[:10]}@example.com"
    try:
        # Weak attempts, all against the same email. None should create a user.
        for label, pw in WEAK_CASES:
            r = requests.post(
                f"{BASE_URL}/api/auth/register",
                json={"email": email, "password": pw, "name": "QaPwReg", "accepted_terms": True},
            )
            assert r.status_code == 400, f"[{label}] expected 400, got {r.status_code}: {r.text}"
            body = r.json()
            detail = body.get("detail") or ""
            assert isinstance(detail, str) and len(detail) > 0, body
            # policy message shouldn't leak email existence
            assert "already" not in detail.lower(), f"[{label}] leaked existence: {detail}"
            assert _run(_count_users(email)) == 0, f"[{label}] weak reg must NOT create a user"

        # Email-substring case (email local-part inside password)
        local = "johnsmith"
        js_email = f"{local}_{uuid.uuid4().hex[:6]}@example.com"
        try:
            r = requests.post(
                f"{BASE_URL}/api/auth/register",
                json={"email": js_email, "password": f"{local}99xY", "name": "John", "accepted_terms": True},
            )
            # johnsmith99xY — contains local-part → weak
            assert r.status_code == 400, r.text
            assert _run(_count_users(js_email)) == 0
        finally:
            _run(_cleanup_email(js_email))

        # Strong password → 200 (still same email — no user created yet, so this
        # is the first successful registration for that email).
        strong = "Tr0ub4dour&Spark"
        r = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": strong, "name": "QaPwReg", "accepted_terms": True},
        )
        assert r.status_code == 200, r.text
        assert r.json() == {"status": "verification_sent", "email": email}
        assert _run(_count_users(email)) == 1
    finally:
        _run(_cleanup_email(email))


# ==================================================================
# 2) Reset-password weak gate does NOT burn the token
# ==================================================================
def test_reset_password_weak_gate_does_not_consume_token():
    email = f"qa_pw_reset_{uuid.uuid4().hex[:10]}@example.com"
    initial_pw = "Tr0ub4dour&Spark"
    strong_new = "N0v3lStr0ng!Phrase"
    try:
        # Create + verify
        r = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": initial_pw, "name": "QaPwReset", "accepted_terms": True},
        )
        assert r.status_code == 200, r.text
        _run(_mark_verified(email))
        user = _run(_find_user(email))
        uid = user["user_id"]

        # Inject a fresh password_resets doc
        raw = "reset_" + secrets.token_urlsafe(16)
        now = datetime.now(timezone.utc)

        async def _inject():
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                await c[DB_NAME].password_resets.insert_one({
                    "user_id": uid, "email": email,
                    "token_hash": auth_mod.hash_token(raw),
                    "created_at": now.isoformat(),
                    "expires_at_ts": now + timedelta(hours=1),
                    "consumed_at": None,
                })
            finally:
                c.close()
        _run(_inject())

        # Weak attempt: token must NOT be consumed
        r_weak = requests.post(
            f"{BASE_URL}/api/auth/reset-password",
            json={"token": raw, "new_password": "password"},
        )
        assert r_weak.status_code == 400, r_weak.text

        async def _peek():
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                return await c[DB_NAME].password_resets.find_one(
                    {"token_hash": auth_mod.hash_token(raw)}
                )
            finally:
                c.close()
        doc = _run(_peek())
        assert doc is not None, "reset doc must still exist"
        assert doc.get("consumed_at") is None, "weak reset must NOT consume the token"

        # Now the SAME token + strong password → 200, consumed, login works
        r_strong = requests.post(
            f"{BASE_URL}/api/auth/reset-password",
            json={"token": raw, "new_password": strong_new},
        )
        assert r_strong.status_code == 200, r_strong.text
        assert r_strong.json() == {"ok": True}

        # After success the handler deletes ALL password_resets for that user,
        # so doc should be gone (or consumed_at set); either satisfies "consumed".
        doc2 = _run(_peek())
        assert doc2 is None or doc2.get("consumed_at") is not None

        # Login with new password
        s = requests.Session()
        rlog = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": strong_new})
        assert rlog.status_code == 200, rlog.text
        assert "session_token" in s.cookies.keys()
    finally:
        _run(_cleanup_email(email))


# ==================================================================
# 3) Change-password weak gate (cookie+CSRF authenticated)
# ==================================================================
def _login_session(email: str, password: str) -> requests.Session:
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    csrf = s.cookies.get("csrf_token")
    assert csrf, f"csrf_token cookie missing. cookies={list(s.cookies.keys())}"
    s.headers.update({"X-CSRF-Token": csrf})
    return s


def test_change_password_weak_and_strong_paths():
    email = f"qa_pw_chg_{uuid.uuid4().hex[:10]}@example.com"
    initial_pw = "Tr0ub4dour&Spark"
    strong_new = "An0ther$trongOne!"
    try:
        r = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": initial_pw, "name": "QaPwChg", "accepted_terms": True},
        )
        assert r.status_code == 200, r.text
        _run(_mark_verified(email))

        # Log in twice (two sessions) so we can prove that a successful
        # change-password revokes the OTHER session.
        s_main = _login_session(email, initial_pw)
        s_other = _login_session(email, initial_pw)

        # Sanity: /auth/me works on both
        assert s_main.get(f"{BASE_URL}/api/auth/me").status_code == 200
        assert s_other.get(f"{BASE_URL}/api/auth/me").status_code == 200

        # Weak attempt with correct current_password → 400 with policy msg
        r_weak = s_main.post(
            f"{BASE_URL}/api/profile/change-password",
            json={"current_password": initial_pw, "new_password": "password"},
        )
        assert r_weak.status_code == 400, r_weak.text
        detail = (r_weak.json() or {}).get("detail") or ""
        assert "common" in detail.lower() or "guessable" in detail.lower(), detail

        # Sequence weak
        r_seq = s_main.post(
            f"{BASE_URL}/api/profile/change-password",
            json={"current_password": initial_pw, "new_password": "abcdefgh"},
        )
        assert r_seq.status_code == 400, r_seq.text

        # Email-substring weak — local-part inside password
        local = email.split("@", 1)[0]
        r_sub = s_main.post(
            f"{BASE_URL}/api/profile/change-password",
            json={"current_password": initial_pw, "new_password": local + "Xy1"},
        )
        assert r_sub.status_code == 400, r_sub.text

        # Strong → 200, and s_main gets a fresh session cookie (rotated)
        r_ok = s_main.post(
            f"{BASE_URL}/api/profile/change-password",
            json={"current_password": initial_pw, "new_password": strong_new},
        )
        assert r_ok.status_code == 200, r_ok.text
        assert r_ok.json() == {"ok": True}

        # The OTHER session must be revoked
        r_me_other = s_other.get(f"{BASE_URL}/api/auth/me")
        assert r_me_other.status_code == 401, (
            f"expected other session revoked (401), got {r_me_other.status_code}"
        )

        # Log in with new strong password
        r_login = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": email, "password": strong_new},
        )
        assert r_login.status_code == 200, r_login.text
    finally:
        _run(_cleanup_email(email))


# ==================================================================
# 4) Regression: strong register → verify → login still works
# ==================================================================
def test_regression_register_verify_login_still_works():
    email = f"qa_pw_reg2_{uuid.uuid4().hex[:10]}@example.com"
    pw = "Tr0ub4dour&Spark"
    try:
        r = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={"email": email, "password": pw, "name": "QaPwReg2", "accepted_terms": True},
        )
        assert r.status_code == 200, r.text
        assert r.json() == {"status": "verification_sent", "email": email}

        # Inject an email_verifications token to complete verify
        raw = "verify_" + secrets.token_urlsafe(12)
        now = datetime.now(timezone.utc)

        async def _inject():
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                db = c[DB_NAME]
                u = await db.users.find_one({"email": email})
                await db.email_verifications.insert_one({
                    "user_id": u["user_id"], "email": email,
                    "token_hash": auth_mod.hash_token(raw),
                    "created_at": now.isoformat(),
                    "expires_at": (now + timedelta(hours=24)).isoformat(),
                    "expires_at_ts": now + timedelta(hours=24),
                })
            finally:
                c.close()
        _run(_inject())

        s = requests.Session()
        r_v = s.post(f"{BASE_URL}/api/auth/verify-email", json={"token": raw})
        assert r_v.status_code == 200, r_v.text
        assert "session_token" in s.cookies.keys()

        # Fresh login (new session) with the strong pw
        s2 = requests.Session()
        r_l = s2.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw})
        assert r_l.status_code == 200, r_l.text
        assert "session_token" in s2.cookies.keys()
    finally:
        _run(_cleanup_email(email))
