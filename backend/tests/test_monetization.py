"""Monetization backend tests: /auth/me pro fields, and the monthly scan
ceiling (429). LLM spend is avoided by pre-seeding car_records via Mongo to
hit the ceiling gate BEFORE any LLM call.

Uses freshly-registered, verified throwaway users (see conftest.py) rather
than the old seeded demo@pixelgarage.app account (permanently removed
2026-07-23).

Product note: scanning is no longer capped for free users specifically —
"Scanning is unlimited for everyone now (Pro only removes ads)" (routes/auth.py
/auth/me: scan_limit is always null). The old FREE_SCAN_LIMIT=20/402 paywall
this file originally tested has been replaced by SCAN_MONTHLY_CEILING (165,
env-tunable) — a cost/abuse backstop that applies EQUALLY to free and Pro
users (routes/scan.py), not a monetization gate. Rewritten to test that.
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
from core.config import SCAN_MONTHLY_CEILING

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


# --------- /auth/me pro fields ---------
class TestAuthMeProFields:
    def test_me_free_user_has_pro_fields(self, demo_session, mongo):
        r = demo_session.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 200
        data = r.json()
        assert data["email"] == demo_session.email
        assert data["is_pro"] == False
        assert data["pro_until"] in (None, "", None) or data.get("pro_until") is None
        assert isinstance(data["scans_used"], int)
        assert data["scans_used"] >= 0
        # Scanning is unlimited for everyone now (Pro only removes ads) —
        # scan_limit is always null, not a free-tier cap.
        assert data["scan_limit"] is None

    def test_me_pro_user_scan_limit_null(self, demo_session, mongo):
        future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
        mongo.users.update_one({"email": demo_session.email}, {"$set": {"pro_until": future}})
        try:
            r = demo_session.get(f"{BASE_URL}/api/auth/me")
            assert r.status_code == 200
            data = r.json()
            assert data["is_pro"] == True
            assert data["pro_until"] is not None
            assert data["scan_limit"] is None
            assert isinstance(data["scans_used"], int)
        finally:
            mongo.users.update_one({"email": demo_session.email}, {"$unset": {"pro_until": ""}})


# --------- Monthly scan ceiling: a cost/abuse backstop, NOT a paywall ---------
# routes/scan.py counts db.scan_events (NOT car_records — a common trap; that
# collection tracks garage content, not scan attempts) against
# SCAN_MONTHLY_CEILING before any AI work. It applies identically regardless
# of is_pro — there is no free/Pro distinction here anymore.
def _seed_scan_events(mongo, user_id: str, count: int):
    now = datetime.now(timezone.utc)
    docs = [{
        "user_id": user_id,
        "created_at": now.isoformat(),
        "ts": now,
        "job_id": f"seed_{user_id}_{i}",
    } for i in range(count)]
    mongo.scan_events.insert_many(docs)


class TestScanLimit:
    def test_429_after_ceiling_scans_this_month(self, fresh_user, mongo):
        session, user_id, email = fresh_user
        _seed_scan_events(mongo, user_id, SCAN_MONTHLY_CEILING)

        try:
            me = session.get(f"{BASE_URL}/api/auth/me").json()
            assert me["is_pro"] == False
            assert me["scans_used"] >= SCAN_MONTHLY_CEILING
            assert me["scan_limit"] is None  # not a tier-based cap — see note above

            # /api/recognize must reject with 429 BEFORE any LLM call.
            r = session.post(f"{BASE_URL}/api/recognize",
                             json={"image_base64": tiny_png_b64()})
            assert r.status_code == 429, f"expected 429 got {r.status_code}: {r.text}"
            assert "scan limit" in r.json().get("detail", "").lower()
        finally:
            mongo.scan_events.delete_many({"user_id": user_id})

    def test_pro_user_is_equally_gated_by_ceiling(self, fresh_user, mongo):
        """Pro does NOT bypass the ceiling — it's a cost backstop, not a
        monetization gate. Regression guard against re-introducing a
        Pro-bypass (which would defeat the abuse protection SEC-003 exists for)."""
        session, user_id, email = fresh_user
        _seed_scan_events(mongo, user_id, SCAN_MONTHLY_CEILING)
        future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        mongo.users.update_one({"user_id": user_id}, {"$set": {"pro_until": future}})

        try:
            me = session.get(f"{BASE_URL}/api/auth/me").json()
            assert me["is_pro"] == True
            assert me["scan_limit"] is None
            assert me["scans_used"] >= SCAN_MONTHLY_CEILING

            r = session.post(f"{BASE_URL}/api/recognize",
                             json={"image_base64": tiny_png_b64()})
            assert r.status_code == 429, f"Pro user was NOT gated by the ceiling: {r.status_code} {r.text}"
        finally:
            mongo.scan_events.delete_many({"user_id": user_id})
            mongo.users.update_one({"user_id": user_id}, {"$unset": {"pro_until": ""}})
