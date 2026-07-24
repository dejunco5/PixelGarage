"""Iter 112 — No-Login-Wall: anon read + hardened writes.

Verifies:
- Anonymous (no cookie) can GET public feed/map/community/routes endpoints (200).
- /api/auth/me strictly 401 for anonymous.
- Anonymous writes to /api/community/react and /api/recognize -> 403 code=demo_readonly.
- /api/auth/login with bad creds -> 401 (allowlist works; not 403).
- Register a throwaway account, then a real write (react) works, then DELETE /api/account cleanup.
"""

import os
import time
import uuid
import requests
import pytest

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE}/api"


@pytest.fixture(scope="module")
def anon():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def throwaway():
    """Register a throwaway account. Cleaned up in the final test."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"qa_nowall+{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPass9!"
    r = s.post(f"{API}/auth/register", json={
        "email": email, "password": password, "name": "QA NoWall"
    })
    if r.status_code != 200:
        # rate-limit fallback: skip auth-required tests but still allow anon tests
        pytest.skip(f"register failed {r.status_code}: {r.text[:200]}")
    s.email = email
    return s


# ---------- Anonymous READ access ----------

@pytest.mark.parametrize("path", [
    "/feed",
    "/map/points",
    "/community/stats",
    "/community/leaderboards",
    "/routes/feed",
])
def test_anon_public_reads_200(anon, path):
    r = anon.get(f"{API}{path}", timeout=15)
    assert r.status_code == 200, f"{path} -> {r.status_code}: {r.text[:200]}"
    # Should be JSON
    r.json()


def test_anon_auth_me_is_401(anon):
    r = anon.get(f"{API}/auth/me")
    assert r.status_code == 401, f"/auth/me should be 401 for anon, got {r.status_code}"


# ---------- Anonymous WRITES hard-blocked ----------

def test_anon_community_react_403_demo_readonly(anon):
    r = anon.post(f"{API}/community/react", json={"target_type": "vehicle", "target_id": "nonexistent", "reaction": "heart"})
    assert r.status_code == 403, f"expected 403, got {r.status_code}: {r.text[:200]}"
    body = r.json()
    assert body.get("code") == "demo_readonly", body


def test_anon_recognize_403_demo_readonly(anon):
    r = anon.post(f"{API}/recognize", json={"image_base64": "dummy"})
    assert r.status_code == 403, f"expected 403, got {r.status_code}: {r.text[:200]}"
    body = r.json()
    assert body.get("code") == "demo_readonly", body


def test_login_bad_creds_401_not_403(anon):
    r = anon.post(f"{API}/auth/login", json={
        "email": f"nobody+{uuid.uuid4().hex[:6]}@example.com", "password": "wrongpass"
    })
    assert r.status_code == 401, f"login should 401 (allowlisted), got {r.status_code}: {r.text[:200]}"


# ---------- Real-user writes still work ----------

def test_real_user_authenticated_state(throwaway):
    r = throwaway.get(f"{API}/auth/me")
    assert r.status_code == 200
    me = r.json()
    assert me.get("email") == throwaway.email
    assert not me.get("is_guest")


def test_real_user_write_not_blocked(throwaway):
    """Grab a real community record id from /api/feed and react to it."""
    feed = requests.get(f"{API}/feed", timeout=15).json()
    items = feed if isinstance(feed, list) else feed.get("items") or feed.get("records") or []
    if not items:
        pytest.skip("no items in /feed to react to")
    rid = items[0].get("id") or items[0].get("record_id") or items[0].get("_id")
    if not rid:
        pytest.skip("no id field on feed item")
    r = throwaway.post(f"{API}/community/react", json={"target_type": "vehicle", "target_id": rid, "reaction": "heart"})
    # Accept 200 (toggle on/off both valid); must NOT be 403 demo_readonly
    assert r.status_code != 403, f"real user write got 403: {r.text[:200]}"
    assert r.status_code in (200, 201, 204), f"unexpected {r.status_code}: {r.text[:200]}"


# ---------- Cleanup: DELETE the throwaway account ----------

def test_zz_cleanup_delete_account(throwaway):
    r = throwaway.delete(f"{API}/account")
    assert r.status_code in (200, 204), f"account delete failed: {r.status_code} {r.text[:200]}"
    # Should now be logged out; /auth/me -> 401
    me = throwaway.get(f"{API}/auth/me")
    assert me.status_code == 401
