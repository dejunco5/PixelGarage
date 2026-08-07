"""Backend regression tests after infrastructure/scaling changes.

Covers:
- Health check (DB pool)
- Timing-safe auth (login on nonexistent vs wrong password)
- Anti-enumeration registration
- Forgot-password generic response
- Paddle webhook signature guard
- Authenticated read via /api/auth/me
- Cached/public community read
"""
import os
import time
import asyncio
import secrets
import pytest
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "frontend", ".env"))

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

RAND = secrets.token_hex(4)
THROWAWAY_EMAIL = f"qa_scale_{RAND}@example.com"
THROWAWAY_PASS = "TestPass9!xQwerty"


@pytest.fixture(scope="module")
def s():
    return requests.Session()


# ---- Health ----
def test_health_root():
    r = requests.get(f"{API}/")
    assert r.status_code == 200, r.text


# ---- Timing-safe login ----
def test_login_nonexistent_email_generic_401():
    r = requests.post(f"{API}/auth/login", json={
        "email": f"nobody_{secrets.token_hex(4)}@example.com",
        "password": "AnyPassword1!",
    })
    assert r.status_code == 401, r.text
    body = r.json()
    assert body.get("detail") == "Invalid email or password."


def test_login_existing_email_wrong_password_generic_401():
    # A wrong-password attempt against a real (throwaway) account, not the
    # user's own real account — login.py tracks a failed-attempt counter
    # keyed by account email ACROSS ALL IPs (not just per-IP), so repeatedly
    # probing the real founder's email here would risk eventually locking the
    # user out of their own account.
    email = f"qa_scale_wp_{secrets.token_hex(4)}@example.com"
    r0 = requests.post(f"{API}/auth/register", json={
        "email": email, "password": THROWAWAY_PASS, "name": "QA WrongPw",
        "accepted_terms": True,
    })
    assert r0.status_code == 200, r0.text
    try:
        r = requests.post(f"{API}/auth/login", json={
            "email": email,
            "password": "definitely_wrong_" + secrets.token_hex(6),
        })
        # Should be identical body to nonexistent path
        assert r.status_code == 401, r.text
        assert r.json().get("detail") == "Invalid email or password."
    finally:
        async def _cleanup():
            from motor.motor_asyncio import AsyncIOMotorClient
            db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
            await db.users.delete_many({"email": email})
            await db.login_attempts.delete_many({"identifier": {"$regex": f":{email}$"}})
            await db.login_attempts.delete_many({"identifier": f"acct:{email}"})
        asyncio.run(_cleanup())


# ---- Registration anti-enumeration ----
def test_register_new_and_duplicate_generic_response():
    payload = {
        "email": THROWAWAY_EMAIL,
        "password": THROWAWAY_PASS,
        "name": "QA Scale",
        "accepted_terms": True,
    }
    r1 = requests.post(f"{API}/auth/register", json=payload)
    assert r1.status_code == 200, r1.text
    j1 = r1.json()
    assert j1.get("status") == "verification_sent"
    assert j1.get("email", "").lower() == THROWAWAY_EMAIL.lower()

    # Duplicate register — must NOT leak existence
    r2 = requests.post(f"{API}/auth/register", json=payload)
    assert r2.status_code == 200, r2.text
    j2 = r2.json()
    assert j2.get("status") == "verification_sent", j2
    # No 'already registered' language
    assert "already" not in str(j2).lower()


# ---- Forgot-password generic ----
def test_forgot_password_generic_ok_existing():
    r = requests.post(f"{API}/auth/forgot-password", json={"email": THROWAWAY_EMAIL})
    assert r.status_code == 200, r.text
    assert r.json().get("ok") is True


def test_forgot_password_generic_ok_unknown():
    r = requests.post(f"{API}/auth/forgot-password", json={
        "email": f"nobody_{secrets.token_hex(4)}@example.com"
    })
    assert r.status_code == 200, r.text
    assert r.json().get("ok") is True


# ---- Paddle webhook signature guard ----
def test_paddle_webhook_bad_signature_401():
    ts = str(int(time.time()))
    r = requests.post(
        f"{API}/webhook/paddle",
        headers={"Paddle-Signature": f"ts={ts};h1=deadbeef",
                 "Content-Type": "application/json"},
        data='{"event_type":"transaction.completed","data":{}}',
    )
    assert r.status_code == 401, r.text
    assert r.json().get("detail") == "Invalid signature"


def test_paddle_webhook_missing_signature_401():
    r = requests.post(
        f"{API}/webhook/paddle",
        headers={"Content-Type": "application/json"},
        data='{"event_type":"transaction.completed","data":{}}',
    )
    assert r.status_code == 401, r.text


# ---- Authenticated read via /api/auth/me ----
@pytest.fixture(scope="module")
def verified_session():
    """Register a throwaway, inject verification token, verify, login, return session+csrf."""
    email = f"qa_me_{secrets.token_hex(4)}@example.com"
    password = "TestPass9!xQwerty"
    reg = requests.post(f"{API}/auth/register", json={
        "email": email, "password": password, "name": "QA ME", "accepted_terms": True,
    })
    assert reg.status_code == 200, reg.text

    # Inject verification token via Mongo
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from motor.motor_asyncio import AsyncIOMotorClient
    import auth as auth_mod
    from datetime import datetime, timezone, timedelta

    RAW = "qa_" + secrets.token_urlsafe(12)

    async def inject():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        u = await db.users.find_one({"email": email})
        assert u, "user not found after register"
        now = datetime.now(timezone.utc)
        await db.email_verifications.insert_one({
            "user_id": u["user_id"],
            "email": email,
            "token_hash": auth_mod.hash_token(RAW),
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=24)).isoformat(),
            "expires_at_ts": now + timedelta(hours=24),
        })
        return u["user_id"]

    uid = asyncio.run(inject())

    # Verify email
    sess = requests.Session()
    vr = sess.post(f"{API}/auth/verify-email", json={"token": RAW})
    assert vr.status_code == 200, vr.text

    # verify-email may or may not create session. Login to be safe.
    lr = sess.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert lr.status_code == 200, lr.text

    csrf = sess.cookies.get("csrf_token") or sess.cookies.get("csrftoken") or ""
    yield {"session": sess, "csrf": csrf, "email": email, "user_id": uid}

    # Cleanup
    async def cleanup():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        await db.users.delete_many({"email": email})
        await db.email_verifications.delete_many({"email": email})
        await db.sessions.delete_many({"user_id": uid})
    try:
        asyncio.run(cleanup())
    except Exception:
        pass


def test_auth_me_returns_user(verified_session):
    sess = verified_session["session"]
    r = sess.get(f"{API}/auth/me")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data.get("email", "").lower() == verified_session["email"].lower()
    assert "user_id" in data or "id" in data


# ---- Cached public community read ----
def test_community_stats_public_200():
    r = requests.get(f"{API}/community/stats")
    assert r.status_code == 200, r.text
    # Should return some JSON dict/list
    data = r.json()
    assert data is not None


def test_community_leaderboards_public_200():
    r = requests.get(f"{API}/community/leaderboards")
    assert r.status_code == 200, r.text
