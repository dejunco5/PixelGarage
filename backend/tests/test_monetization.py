"""Monetization backend tests: Stripe checkout, /auth/me pro fields, free scan
limit (402), and Pro unlimited scans. LLM spend is avoided by pre-seeding
car_records via Mongo to hit the free-limit gate BEFORE any LLM call.
"""
import os
import uuid
import base64
import io
from datetime import datetime, timezone, timedelta

import pytest
import requests
from pymongo import MongoClient
from PIL import Image

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

DEMO_EMAIL = "demo@pixelgarage.app"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "")


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(MONGO_URL)
    db = c[DB_NAME]
    yield db
    c.close()


@pytest.fixture()
def demo_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert r.status_code == 200, f"demo login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture()
def fresh_user():
    """Register a brand-new user for isolation. Returns (session, user_id, email)."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"test_mon_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    r = s.post(f"{BASE_URL}/api/auth/register",
               json={"email": email, "password": os.getenv("TEST_USER_PASSWORD") or ("Qa" + uuid.uuid4().hex[:12] + "!7"), "name": "TEST Monetization"})
    assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
    user_id = r.json()["user_id"]
    return s, user_id, email


def tiny_png_b64() -> str:
    img = Image.new("RGB", (8, 8), (120, 120, 120))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=60)
    return base64.b64encode(buf.getvalue()).decode()


# --------- /auth/me pro fields ---------
class TestAuthMeProFields:
    def test_me_free_user_has_pro_fields(self, demo_session, mongo):
        # Ensure demo is NOT pro for this test
        mongo.users.update_one({"email": DEMO_EMAIL}, {"$unset": {"pro_until": ""}})
        r = demo_session.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 200
        data = r.json()
        assert data["email"] == DEMO_EMAIL
        assert data["is_pro"] == False
        assert data["pro_until"] in (None, "", None) or data.get("pro_until") is None
        assert isinstance(data["scans_used"], int)
        assert data["scans_used"] >= 0
        assert data["scan_limit"] == 20  # FREE_SCAN_LIMIT

    def test_me_pro_user_scan_limit_null(self, demo_session, mongo):
        future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
        mongo.users.update_one({"email": DEMO_EMAIL}, {"$set": {"pro_until": future}})
        try:
            r = demo_session.get(f"{BASE_URL}/api/auth/me")
            assert r.status_code == 200
            data = r.json()
            assert data["is_pro"] == True
            assert data["pro_until"] is not None
            assert data["scan_limit"] is None
            assert isinstance(data["scans_used"], int)
        finally:
            mongo.users.update_one({"email": DEMO_EMAIL}, {"$unset": {"pro_until": ""}})


# --------- Stripe checkout ---------
class TestStripeCheckout:
    def test_checkout_requires_auth(self):
        r = requests.post(f"{BASE_URL}/api/payments/checkout",
                          json={"package_id": "pro_monthly",
                                "origin_url": "https://example.com"})
        assert r.status_code == 401

    def test_checkout_invalid_package_returns_400(self, demo_session):
        r = demo_session.post(f"{BASE_URL}/api/payments/checkout",
                              json={"package_id": "pro_yearly_bogus",
                                    "origin_url": "https://example.com"})
        assert r.status_code == 400
        data = r.json()
        assert "detail" in data
        assert "invalid" in data["detail"].lower() or "package" in data["detail"].lower()

    def test_checkout_creates_session_and_transaction(self, demo_session, mongo):
        r = demo_session.post(f"{BASE_URL}/api/payments/checkout",
                              json={"package_id": "pro_monthly",
                                    "origin_url": "https://garage-demo.preview.emergentagent.com"})
        assert r.status_code == 200, f"checkout failed: {r.status_code} {r.text}"
        data = r.json()
        assert "url" in data and "session_id" in data
        # Stripe checkout URL
        assert "checkout.stripe.com" in data["url"], f"unexpected url: {data['url']}"
        session_id = data["session_id"]
        assert isinstance(session_id, str) and len(session_id) > 0

        # Verify persisted transaction with SERVER-defined amount
        txn = mongo.payment_transactions.find_one({"session_id": session_id})
        assert txn is not None, "payment_transactions doc not created"
        assert txn["amount"] == 3.99  # server-defined, client can't override
        assert txn["currency"] == "usd"
        assert txn["package_id"] == "pro_monthly"
        assert txn["payment_status"] == "pending"
        assert txn["status"] == "initiated"
        assert txn.get("user_id")

    def test_checkout_amount_cannot_be_overridden(self, demo_session, mongo):
        """Server ignores any 'amount' field from client — extra fields dropped by Pydantic."""
        r = demo_session.post(f"{BASE_URL}/api/payments/checkout",
                              json={"package_id": "pro_monthly",
                                    "origin_url": "https://garage-demo.preview.emergentagent.com",
                                    "amount": 0.01})  # try to inject
        assert r.status_code == 200
        session_id = r.json()["session_id"]
        txn = mongo.payment_transactions.find_one({"session_id": session_id})
        assert txn["amount"] == 3.99  # server-defined price wins

    def test_status_returns_unpaid_for_fresh_session(self, demo_session):
        # Create a session, then poll its status. It should be unpaid/open (not paid).
        r = demo_session.post(f"{BASE_URL}/api/payments/checkout",
                              json={"package_id": "pro_monthly",
                                    "origin_url": "https://garage-demo.preview.emergentagent.com"})
        assert r.status_code == 200
        session_id = r.json()["session_id"]

        r2 = demo_session.get(f"{BASE_URL}/api/payments/status/{session_id}")
        assert r2.status_code == 200, f"status failed: {r2.status_code} {r2.text}"
        data = r2.json()
        assert "status" in data and "payment_status" in data
        assert "is_pro" in data and "pro_until" in data
        # Freshly created (no card entered) — must NOT be paid
        assert data["payment_status"] != "paid"
        # Common Stripe values: 'open' status, 'unpaid' payment_status
        assert data["payment_status"] in ("unpaid", "no_payment_required", "open")


# --------- Scan limit enforcement (no real LLM calls) ---------
class TestScanLimit:
    def test_free_user_402_after_20_scans_this_month(self, fresh_user, mongo):
        session, user_id, email = fresh_user
        # Inject 20 lightweight car_records for this user in the current month.
        now_iso = datetime.now(timezone.utc).isoformat()
        docs = [{
            "id": f"seed_{user_id}_{i}",
            "user_id": user_id,
            "user_name": "TEST",
            "vehicle_type": "Car",
            "make": "Seed",
            "model": f"M{i}",
            "original_image": "data:image/jpeg;base64,AAAA",
            "sprite_image": None,
            "created_at": now_iso,
        } for i in range(20)]
        mongo.car_records.insert_many(docs)

        try:
            # /auth/me should report scans_used >= 20
            me = session.get(f"{BASE_URL}/api/auth/me").json()
            assert me["is_pro"] == False
            assert me["scans_used"] >= 20
            assert me["scan_limit"] == 20

            # Now /api/recognize must reject with 402 BEFORE any LLM call.
            r = session.post(f"{BASE_URL}/api/recognize",
                             json={"image_base64": tiny_png_b64()})
            assert r.status_code == 402, f"expected 402 got {r.status_code}: {r.text}"
            detail = r.json().get("detail", "").lower()
            assert "pro" in detail or "upgrade" in detail or "scan" in detail
        finally:
            mongo.car_records.delete_many({"user_id": user_id})

    def test_pro_user_bypasses_free_limit(self, fresh_user, mongo):
        session, user_id, email = fresh_user
        # Seed 25 records AND flip user to Pro. Expect: no 402 on the limit gate.
        now_iso = datetime.now(timezone.utc).isoformat()
        docs = [{
            "id": f"seed_{user_id}_{i}",
            "user_id": user_id,
            "user_name": "TEST",
            "vehicle_type": "Car",
            "make": "Seed",
            "model": f"M{i}",
            "original_image": "data:image/jpeg;base64,AAAA",
            "sprite_image": None,
            "created_at": now_iso,
        } for i in range(25)]
        mongo.car_records.insert_many(docs)
        future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        mongo.users.update_one({"user_id": user_id}, {"$set": {"pro_until": future}})

        try:
            me = session.get(f"{BASE_URL}/api/auth/me").json()
            assert me["is_pro"] == True
            assert me["scan_limit"] is None
            assert me["scans_used"] >= 25

            # Send a deliberately invalid base64 payload so the LLM is NEVER called
            # (limit-check passes for Pro, base64.b64decode(validate=True) fails
            # with 400 in the /recognize handler). That proves the free-limit
            # gate did NOT block the Pro user.
            r = session.post(f"{BASE_URL}/api/recognize",
                             json={"image_base64": "!!not_base64!!"})
            # If Pro was denied by the free-limit gate, we'd see 402. We must NOT.
            assert r.status_code != 402, f"Pro user incorrectly gated: {r.text}"
            # Should be 400 (invalid image) — proves handler passed the gate.
            assert r.status_code == 400, f"unexpected: {r.status_code} {r.text}"
        finally:
            mongo.car_records.delete_many({"user_id": user_id})
            mongo.users.update_one({"user_id": user_id}, {"$unset": {"pro_until": ""}})
