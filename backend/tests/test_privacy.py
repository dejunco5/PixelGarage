"""Backend tests: Profile Visibility (Privacy) - registration, verify, PUT /settings, GET /users/{id}/public"""
import os, secrets, asyncio
import requests, pytest
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import auth as auth_mod  # for hash_token

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

PW = "TestPass9!"


def _rand_email(prefix="qa_priv"):
    return f"{prefix}+{secrets.token_hex(4)}@example.com"


async def _inject_verify(email):
    db = AsyncIOMotorClient(MONGO_URL)[DB_NAME]
    u = await db.users.find_one({"email": email})
    assert u, f"user {email} missing"
    raw = "tok_" + secrets.token_urlsafe(8)
    now = datetime.now(timezone.utc)
    await db.email_verifications.insert_one({
        "user_id": u["user_id"], "email": email,
        "token_hash": auth_mod.hash_token(raw),
        "created_at": now.isoformat(),
        "expires_at": (now + timedelta(hours=24)).isoformat(),
        "expires_at_ts": now + timedelta(hours=24),
    })
    return raw, u["user_id"]


def register_and_verify(email):
    s = requests.Session()
    r = s.post(f"{BASE}/api/auth/register", json={"email": email, "password": PW, "name": "Priv Tester"})
    assert r.status_code == 200, r.text
    raw, uid = asyncio.get_event_loop().run_until_complete(_inject_verify(email))
    r = s.post(f"{BASE}/api/auth/verify-email", json={"token": raw})
    assert r.status_code == 200, r.text
    return s, uid


@pytest.fixture(scope="module")
def accounts():
    email_a = _rand_email("qa_priv_a")
    sess_a, uid_a = register_and_verify(email_a)
    yield {"a": (sess_a, uid_a, email_a)}
    # cleanup
    async def _cleanup():
        db = AsyncIOMotorClient(MONGO_URL)[DB_NAME]
        for _, _uid, em in [accounts_data for accounts_data in [(sess_a, uid_a, email_a)]]:
            await db.users.delete_many({"email": em})
            await db.user_sessions.delete_many({"user_id": _uid})
            await db.email_verifications.delete_many({"email": em})
    try:
        asyncio.get_event_loop().run_until_complete(_cleanup())
    except Exception as e:
        print("cleanup error:", e)


def _csrf(session):
    # trigger a GET to seed cookies then get csrf
    session.get(f"{BASE}/api/auth/me")
    ct = session.cookies.get("csrf_token") or session.cookies.get("XSRF-TOKEN")
    return ct


def test_me_ok(accounts):
    s, uid, _ = accounts["a"]
    r = s.get(f"{BASE}/api/auth/me")
    assert r.status_code == 200
    assert r.json().get("user_id") == uid


def test_public_default_is_public(accounts):
    s, uid, _ = accounts["a"]
    r = requests.get(f"{BASE}/api/users/{uid}/public")
    assert r.status_code == 200
    d = r.json()
    assert d.get("is_private") is False
    assert "bio" in d and "badges" in d


def test_set_private(accounts):
    s, uid, _ = accounts["a"]
    csrf = _csrf(s)
    headers = {"X-CSRF-Token": csrf} if csrf else {}
    r = s.put(f"{BASE}/api/settings", json={"profileVisibility": "private"}, headers=headers)
    assert r.status_code == 200, r.text
    # verify persistence via /auth/me (settings echoed in preferences)
    me = s.get(f"{BASE}/api/auth/me").json()
    prefs = me.get("preferences") or {}
    assert prefs.get("profileVisibility") == "private", me


def test_anonymous_sees_private_card(accounts):
    _, uid, _ = accounts["a"]
    r = requests.get(f"{BASE}/api/users/{uid}/public")
    assert r.status_code == 200
    d = r.json()
    assert d.get("is_private") is True
    assert "bio" not in d
    assert "badges" not in d
    assert "owned_vehicles" not in d
    assert "followers_count" not in d
    assert d.get("name") is not None


def test_owner_still_sees_full(accounts):
    s, uid, _ = accounts["a"]
    r = s.get(f"{BASE}/api/users/{uid}/public")
    assert r.status_code == 200
    d = r.json()
    assert d.get("is_private") is False
    assert "badges" in d


def test_flip_back_public(accounts):
    s, uid, _ = accounts["a"]
    csrf = _csrf(s)
    headers = {"X-CSRF-Token": csrf} if csrf else {}
    r = s.put(f"{BASE}/api/settings", json={"profileVisibility": "public"}, headers=headers)
    assert r.status_code == 200, r.text
    r2 = requests.get(f"{BASE}/api/users/{uid}/public")
    d = r2.json()
    assert d.get("is_private") is False
    assert "bio" in d
