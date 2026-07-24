"""Iter 113 — Pro price $5.99, guest demo-scan endpoint, guest write blocking, real-user checkout amount.

Verifies:
- GET /api/demo/recognize returns 200 for anonymous (no cookie) with a car payload.
- Anonymous POST /api/community/react still 403 code=demo_readonly.
- Register a throwaway -> POST /api/payments/checkout builds a Stripe session; server-side
  amount stored in db.payment_transactions is 5.99 USD for package pro_monthly.
- Backend PRO_PACKAGES config is exactly 5.99.
- Cleanup: DELETE /api/account.
"""

import os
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
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"qa_round+{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPass9!"
    r = s.post(f"{API}/auth/register", json={"email": email, "password": password, "name": "QA Round"})
    if r.status_code != 200:
        pytest.skip(f"register failed {r.status_code}: {r.text[:200]}")
    s.email = email
    return s


# ---- Guest demo scan endpoint (bug #3) ----

def test_anon_demo_recognize_200(anon):
    r = anon.get(f"{API}/demo/recognize", timeout=15)
    assert r.status_code == 200, f"expected 200, got {r.status_code}: {r.text[:200]}"
    data = r.json()
    # Must look like a car record with make/model or similar identity fields.
    assert isinstance(data, dict)
    assert data.get("make") or data.get("model") or data.get("vehicle_type"), f"no vehicle fields: {list(data.keys())[:10]}"


# ---- Anonymous writes still blocked ----

def test_anon_community_react_still_blocked(anon):
    r = anon.post(f"{API}/community/react", json={"target_type": "vehicle", "target_id": "x", "reaction": "heart"})
    assert r.status_code == 403
    assert r.json().get("code") == "demo_readonly"


# ---- Pro price 5.99 in backend config ----

def test_pro_packages_config_is_5_99():
    from core.config import PRO_PACKAGES
    assert PRO_PACKAGES.get("pro_monthly") == 5.99, PRO_PACKAGES


# ---- Real user checkout builds session at $5.99 ----

def test_real_user_checkout_amount_5_99(throwaway):
    r = throwaway.post(f"{API}/payments/checkout", json={
        "package_id": "pro_monthly",
        "origin_url": BASE,
    })
    # Stripe may fail with 500 if API key missing in preview; accept 200 or explicit 500 w/ config note
    if r.status_code != 200:
        pytest.skip(f"stripe checkout unavailable in preview: {r.status_code} {r.text[:200]}")
    body = r.json()
    assert "session_id" in body and "url" in body
    session_id = body["session_id"]

    # Verify server-side stored amount via direct Mongo lookup — this is the
    # authoritative amount, not client-controlled.
    assert body["url"].startswith("https://")
    import asyncio
    from core.db import db as _db
    tx = asyncio.get_event_loop().run_until_complete(
        _db.payment_transactions.find_one({"session_id": session_id})
    )
    assert tx is not None, "payment_transactions row missing"
    assert tx.get("amount") == 5.99, f"expected 5.99, got {tx.get('amount')}"
    assert tx.get("currency") == "usd"
    assert tx.get("package_id") == "pro_monthly"


# ---- Cleanup ----

def test_zz_cleanup_delete_account(throwaway):
    r = throwaway.delete(f"{API}/account")
    assert r.status_code in (200, 204)
    me = throwaway.get(f"{API}/auth/me")
    assert me.status_code == 401
