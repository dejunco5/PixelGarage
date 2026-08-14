"""Monetization backend tests: /auth/me pro fields, and the tiered monthly
scan ceiling (429). LLM spend is avoided by pre-seeding scan_events via Mongo
to hit the ceiling gate BEFORE any LLM call.

Uses freshly-registered, verified throwaway users (see conftest.py) rather
than the old seeded demo@pixelgarage.app account (permanently removed
2026-07-23).

Product note: scanning is now a real tiered benefit (services/users.py
scan_limit_for): Free=10/mo, Pro=100/mo, Supporter=Admin=165/mo, and only the
Owner (bootstrap-email account) or a user with their own Gemini key (BYOK) is
unlimited. Pure-function coverage of the Owner/BYOK branches lives in
test_scan_limit_for (no HTTP, no real bootstrap account touched) since the
real BOOTSTRAP_ADMIN_EMAIL in this env belongs to an actual account.
"""
import os
import uuid
import base64
import io
from datetime import datetime, timezone, timedelta

import pytest
from pymongo import MongoClient
from PIL import Image

from conftest import register_and_verify, login_session, _run, _cleanup_user
from core.config import FREE_SCAN_LIMIT, PRO_SCAN_LIMIT, SUPPORTER_SCAN_LIMIT

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(MONGO_URL)
    db = c[DB_NAME]
    yield db
    c.close()


@pytest.fixture()
def demo_session():
    email = f"montest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Monetization")
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


@pytest.fixture()
def fresh_user():
    """Register+verify+login a brand-new user for isolation. Returns (session, user_id, email)."""
    email = f"test_mon_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Monetization")
    s = login_session(email)
    yield s, s.user_id, email
    _run(_cleanup_user(email))


def tiny_png_b64() -> str:
    img = Image.new("RGB", (8, 8), (120, 120, 120))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=60)
    return base64.b64encode(buf.getvalue()).decode()


# --------- Pure-function coverage of the tier-priority resolver ---------
class TestScanLimitFor:
    """Owner/BYOK branches are exercised as pure-function calls rather than
    over HTTP: the real BOOTSTRAP_ADMIN_EMAIL configured in this environment
    belongs to an actual account, so tests must never create/mutate a user
    with that email."""

    def test_free_user(self):
        from services.users import scan_limit_for
        assert scan_limit_for({}) == FREE_SCAN_LIMIT

    def test_pro_user(self):
        from services.users import scan_limit_for
        future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
        assert scan_limit_for({"pro_until": future}) == PRO_SCAN_LIMIT

    def test_supporter_user(self):
        from services.users import scan_limit_for
        future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
        assert scan_limit_for({"supporter_until": future}) == SUPPORTER_SCAN_LIMIT

    def test_admin_gets_supporter_limit_not_unlimited(self):
        """Admin explicitly gets the same numeric cap as Supporter (165), NOT
        None/unlimited — a distinct branch from Owner."""
        from services.users import scan_limit_for
        assert scan_limit_for({"is_admin": True}) == SUPPORTER_SCAN_LIMIT

    def test_admin_priority_over_pro(self):
        """user_is_pro() is a superset check (true for admin too) — the
        resolver must check admin/supporter BEFORE pro, or an admin would
        wrongly get the lower Pro number."""
        from services.users import scan_limit_for
        future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
        assert scan_limit_for({"is_admin": True, "pro_until": future}) == SUPPORTER_SCAN_LIMIT

    def test_owner_is_unlimited(self, monkeypatch):
        from services import users as users_mod
        monkeypatch.setattr(users_mod, "BOOTSTRAP_ADMIN_EMAIL", "owner@example.test")
        assert users_mod.scan_limit_for({"email": "owner@example.test"}) is None

    def test_byok_is_unlimited_even_for_free_tier(self):
        from services.users import scan_limit_for
        assert scan_limit_for({"gemini_api_key_enc": "encrypted-blob"}) is None

    def test_byok_takes_priority_over_paid_tiers(self):
        """BYOK short-circuits before the tier branches; a paid user with a
        personal key is unlimited too, not capped at their tier's number."""
        from services.users import scan_limit_for
        future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
        assert scan_limit_for({"supporter_until": future, "gemini_api_key_enc": "x"}) is None


# --------- /auth/me tiered scan_limit field ---------
class TestAuthMeScanLimit:
    def test_me_free_user_scan_limit(self, demo_session, mongo):
        r = demo_session.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 200
        data = r.json()
        assert data["email"] == demo_session.email
        assert data["is_pro"] == False
        assert isinstance(data["scans_used"], int)
        assert data["scans_used"] >= 0
        assert data["scan_limit"] == FREE_SCAN_LIMIT
        assert data["has_gemini_key"] is False

    def test_me_pro_user_scan_limit(self, demo_session, mongo):
        future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
        mongo.users.update_one({"email": demo_session.email}, {"$set": {"pro_until": future}})
        try:
            r = demo_session.get(f"{BASE_URL}/api/auth/me")
            assert r.status_code == 200
            data = r.json()
            assert data["is_pro"] == True
            assert data["pro_until"] is not None
            assert data["scan_limit"] == PRO_SCAN_LIMIT
        finally:
            mongo.users.update_one({"email": demo_session.email}, {"$unset": {"pro_until": ""}})

    def test_me_supporter_user_scan_limit(self, demo_session, mongo):
        future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
        mongo.users.update_one({"email": demo_session.email}, {"$set": {"supporter_until": future}})
        try:
            r = demo_session.get(f"{BASE_URL}/api/auth/me")
            assert r.status_code == 200
            data = r.json()
            assert data["is_supporter"] == True
            assert data["scan_limit"] == SUPPORTER_SCAN_LIMIT
        finally:
            mongo.users.update_one({"email": demo_session.email}, {"$unset": {"supporter_until": ""}})


# --------- Tiered monthly scan ceiling (per-tier 429 boundary) ---------
def _seed_scan_events(mongo, user_id: str, count: int):
    now = datetime.now(timezone.utc)
    docs = [{
        "user_id": user_id,
        "created_at": now.isoformat(),
        "ts": now,
        "job_id": f"seed_{user_id}_{i}",
    } for i in range(count)]
    if docs:
        mongo.scan_events.insert_many(docs)


class TestScanLimit:
    def test_429_after_free_ceiling_scans_this_month(self, fresh_user, mongo):
        session, user_id, email = fresh_user
        _seed_scan_events(mongo, user_id, FREE_SCAN_LIMIT)

        try:
            me = session.get(f"{BASE_URL}/api/auth/me").json()
            assert me["is_pro"] == False
            assert me["scans_used"] >= FREE_SCAN_LIMIT
            assert me["scan_limit"] == FREE_SCAN_LIMIT

            # /api/recognize must reject with 429 BEFORE any LLM call.
            r = session.post(f"{BASE_URL}/api/recognize",
                             json={"image_base64": tiny_png_b64()})
            assert r.status_code == 429, f"expected 429 got {r.status_code}: {r.text}"
            assert "scan limit" in r.json().get("detail", "").lower()
        finally:
            mongo.scan_events.delete_many({"user_id": user_id})

    def test_pro_user_has_higher_ceiling_not_free_ceiling(self, fresh_user, mongo):
        """A Pro user with scans exceeding the FREE ceiling but under their own
        100/mo limit is NOT gated — regression guard against re-collapsing the
        tiers back into one flat ceiling."""
        session, user_id, email = fresh_user
        _seed_scan_events(mongo, user_id, FREE_SCAN_LIMIT + 5)
        future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        mongo.users.update_one({"user_id": user_id}, {"$set": {"pro_until": future}})

        try:
            me = session.get(f"{BASE_URL}/api/auth/me").json()
            assert me["is_pro"] == True
            assert me["scan_limit"] == PRO_SCAN_LIMIT
            assert FREE_SCAN_LIMIT < me["scans_used"] < PRO_SCAN_LIMIT

            r = session.post(f"{BASE_URL}/api/recognize",
                             json={"image_base64": tiny_png_b64()})
            assert r.status_code != 429, f"Pro user was wrongly gated by the free ceiling: {r.status_code} {r.text}"
        finally:
            mongo.scan_events.delete_many({"user_id": user_id})
            mongo.users.update_one({"user_id": user_id}, {"$unset": {"pro_until": ""}})

    def test_429_after_pro_ceiling_scans_this_month(self, fresh_user, mongo):
        session, user_id, email = fresh_user
        _seed_scan_events(mongo, user_id, PRO_SCAN_LIMIT)
        future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        mongo.users.update_one({"user_id": user_id}, {"$set": {"pro_until": future}})

        try:
            me = session.get(f"{BASE_URL}/api/auth/me").json()
            assert me["scan_limit"] == PRO_SCAN_LIMIT
            assert me["scans_used"] >= PRO_SCAN_LIMIT

            r = session.post(f"{BASE_URL}/api/recognize",
                             json={"image_base64": tiny_png_b64()})
            assert r.status_code == 429, f"Pro user at their own ceiling was NOT gated: {r.status_code} {r.text}"
        finally:
            mongo.scan_events.delete_many({"user_id": user_id})
            mongo.users.update_one({"user_id": user_id}, {"$unset": {"pro_until": ""}})
