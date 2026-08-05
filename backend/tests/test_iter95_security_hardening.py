"""Security hardening pass (SEC-001, SEC-002, SEC-003, admin regex, XFF lockout, profile picture)."""
import os
import io
import re
import time
import base64
import uuid
import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pytest
import requests
from PIL import Image
from pymongo import MongoClient
from dotenv import load_dotenv

# --- config ------------------------------------------------------------------
BACKEND_ENV = Path(__file__).resolve().parent.parent.parent / "frontend" / ".env"
load_dotenv(BACKEND_ENV)
BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

DEMO_EMAIL = "demo@pixelgarage.app"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "")
FREE_SCAN_LIMIT = 20

mongo_client = MongoClient(MONGO_URL)
mdb = mongo_client[DB_NAME]


# --- helpers -----------------------------------------------------------------
def _tiny_png_b64(w=32, h=32) -> str:
    img = Image.new("RGB", (w, h), (128, 96, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _demo_session() -> requests.Session:
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}, timeout=15)
    assert r.status_code == 200, f"demo login failed: {r.status_code} {r.text[:200]}"
    return s


def _guest_session() -> requests.Session:
    s = requests.Session()
    r = s.post(f"{API}/auth/demo", timeout=15)
    assert r.status_code == 200, f"guest login failed: {r.status_code} {r.text[:200]}"
    return s


def _clear_lockout():
    mdb.login_attempts.delete_many({})


# --- SEC-001: vehicle-info guest lock ---------------------------------------
class TestSEC001VehicleInfoGuestLock:
    """Guest gets a locked response (no AI); signed-in user is NOT tested here to save AI cost;
    main agent already verified. We only assert the guest lock + that no cache row was created."""

    OBSCURE = {"make": "ZzyTest", "model": "Nonexistent9000", "vehicle_type": "Car"}
    CACHE_KEY = "zzytest|nonexistent9000"

    def test_guest_locked_response_no_ai(self):
        # Ensure the cache is empty for this key
        mdb.vehicle_info.delete_many({"make_model_key": self.CACHE_KEY})

        guest = _guest_session()
        r = guest.post(f"{API}/vehicle-info", json=self.OBSCURE, timeout=15)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("guest_locked") is True, f"expected guest_locked=true, got {body}"
        assert body.get("specs") in ([], None), f"expected empty specs, got {body.get('specs')}"
        assert body.get("summary", "") == ""
        assert body.get("fun_facts") in ([], None)
        # And no cache row was written by the guest path
        cached = mdb.vehicle_info.find_one({"make_model_key": self.CACHE_KEY})
        assert cached is None, "guest path must not persist any cache entry"


# --- SEC-003: image ingestion bounds ----------------------------------------
class TestSEC003ImageValidation:
    def setup_method(self):
        self.sess = _demo_session()
        me = self.sess.get(f"{API}/auth/me", timeout=10).json()
        self.uid = me["user_id"]

    def teardown_method(self):
        mdb.car_records.delete_many({"user_id": self.uid, "collected": False})
        mdb.scan_jobs.delete_many({"user_id": self.uid})
        # Only clear the scan_events created by *this* test's jobs
        mdb.scan_events.delete_many({"user_id": self.uid, "job_id": {"$exists": True}})

    def test_valid_tiny_png_accepted(self):
        r = self.sess.post(f"{API}/recognize", json={"image_base64": _tiny_png_b64()}, timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "job_id" in data and data.get("status") == "processing"

    def test_non_image_base64_rejected(self):
        garbage_b64 = base64.b64encode(b"AAAAAAAAAAAAAAA").decode()
        r = self.sess.post(f"{API}/recognize", json={"image_base64": garbage_b64}, timeout=15)
        assert r.status_code == 400, f"expected 400, got {r.status_code} {r.text}"

    def test_non_base64_garbage_rejected(self):
        r = self.sess.post(f"{API}/recognize", json={"image_base64": "!!!notbase64!!!"}, timeout=15)
        assert r.status_code == 400, f"expected 400, got {r.status_code} {r.text}"


# --- SEC-002: free-scan quota race ------------------------------------------
class TestSEC002ConcurrencyRace:
    """The critical regression: burst N>1 recognize requests when priming is at
    FREE_SCAN_LIMIT-1 (=19). Exactly ONE should return 200/job_id, others 402,
    AND scan_events count for the user must be EXACTLY 20 (no over-count)."""

    def setup_method(self):
        # Fresh isolated user
        self.email = f"test_sec002_{uuid.uuid4().hex[:8]}@example.com"
        self.password = os.getenv("TEST_USER_PASSWORD") or ("Qa" + uuid.uuid4().hex[:12] + "!7")
        self.sess = requests.Session()
        r = self.sess.post(
            f"{API}/auth/register",
            json={"email": self.email, "password": self.password, "name": "Sec002 Tester"},
            timeout=15,
        )
        assert r.status_code == 200, r.text
        me = self.sess.get(f"{API}/auth/me", timeout=10).json()
        self.uid = me["user_id"]
        assert me.get("scan_limit") == FREE_SCAN_LIMIT

        # Prime 19 fake scan_events for this month
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        docs = [
            {
                "user_id": self.uid,
                "created_at": now.isoformat(),
                "ts": now,
                # No job_id — these are "past" completed scans
            }
            for _ in range(19)
        ]
        mdb.scan_events.insert_many(docs)
        assert mdb.scan_events.count_documents({"user_id": self.uid}) == 19

    def teardown_method(self):
        mdb.scan_events.delete_many({"user_id": self.uid})
        mdb.scan_jobs.delete_many({"user_id": self.uid})
        mdb.car_records.delete_many({"user_id": self.uid})
        mdb.user_sessions.delete_many({"user_id": self.uid})
        mdb.users.delete_one({"user_id": self.uid})

    def test_concurrent_burst_only_one_admitted(self):
        # Fire 8 parallel requests
        img = _tiny_png_b64()
        cookies = self.sess.cookies

        def fire(i):
            try:
                r = requests.post(
                    f"{API}/recognize",
                    json={"image_base64": img},
                    cookies=cookies,
                    timeout=20,
                )
                return (i, r.status_code, r.text[:200])
            except Exception as e:
                return (i, "ERR", str(e))

        results = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = [ex.submit(fire, i) for i in range(8)]
            for f in as_completed(futs):
                results.append(f.result())

        codes = [r[1] for r in results]
        print(f"[SEC-002] response codes: {codes}")

        ok_count = sum(1 for c in codes if c == 200)
        over_count = sum(1 for c in codes if c == 402)

        # Give the worker a moment to record any refunds on failed jobs
        time.sleep(2)

        events_count = mdb.scan_events.count_documents({"user_id": self.uid})
        print(f"[SEC-002] ok={ok_count} over={over_count} scan_events={events_count}")

        assert ok_count == 1, f"expected exactly 1 admitted request, got {ok_count}. codes={codes}"
        assert over_count == 7, f"expected 7 quota-exceeded, got {over_count}. codes={codes}"
        assert events_count == 20, (
            f"scan_events must converge to EXACTLY 20 (prime 19 + 1 admitted), got {events_count}"
        )


# --- Admin regex escaping (P3) ----------------------------------------------
class TestAdminRegexEscape:
    def setup_method(self):
        # Elevate demo to admin
        mdb.users.update_one({"email": DEMO_EMAIL}, {"$set": {"is_admin": True}})
        self.sess = _demo_session()

    def teardown_method(self):
        mdb.users.update_one({"email": DEMO_EMAIL}, {"$unset": {"is_admin": ""}})

    def test_regex_wildcard_literal_zero_matches(self):
        # '.*' url-encoded — must return 0 users since escaped
        r = self.sess.get(f"{API}/admin/users", params={"search": ".*"}, timeout=15)
        assert r.status_code == 200, r.text
        users = r.json().get("users", [])
        assert len(users) == 0, f"'.*' literal should match 0 users, got {len(users)}"

    def test_regex_normal_search_still_matches(self):
        r = self.sess.get(f"{API}/admin/users", params={"search": "demo"}, timeout=15)
        assert r.status_code == 200, r.text
        users = r.json().get("users", [])
        assert any(u.get("email") == DEMO_EMAIL for u in users), "demo account should match 'demo'"

    def test_redos_input_returns_fast(self):
        t0 = time.time()
        r = self.sess.get(f"{API}/admin/users", params={"search": "(a+)+$"}, timeout=5)
        elapsed = time.time() - t0
        assert r.status_code == 200, r.text
        assert elapsed < 1.5, f"ReDoS-style input should return quickly, took {elapsed:.2f}s"


# --- Login lockout XFF spoofing (P3) ----------------------------------------
class TestLoginLockoutXFF:
    def setup_method(self):
        _clear_lockout()

    def teardown_method(self):
        _clear_lockout()

    def test_lockout_triggers_and_xff_spoof_cannot_bypass(self):
        s = requests.Session()
        # 5 wrong-password attempts
        for i in range(5):
            r = s.post(
                f"{API}/auth/login",
                json={"email": DEMO_EMAIL, "password": f"WrongPass{i}!"},
                timeout=10,
            )
            assert r.status_code == 401, f"attempt {i+1}: expected 401, got {r.status_code}"

        # 6th attempt -> 429
        r6 = s.post(
            f"{API}/auth/login",
            json={"email": DEMO_EMAIL, "password": "WrongAgain!"},
            timeout=10,
        )
        assert r6.status_code == 429, f"6th attempt expected 429, got {r6.status_code} {r6.text[:200]}"

        # Try to bypass with spoofed leftmost X-Forwarded-For header
        r7 = s.post(
            f"{API}/auth/login",
            json={"email": DEMO_EMAIL, "password": "WrongOnceMore!"},
            headers={"X-Forwarded-For": "1.2.3.4"},
            timeout=10,
        )
        assert r7.status_code == 429, (
            f"spoofed XFF must NOT reset lockout; expected 429, got {r7.status_code} {r7.text[:200]}"
        )


# --- Profile picture validation (P3) ----------------------------------------
class TestProfilePictureValidation:
    def setup_method(self):
        self.sess = _demo_session()
        # Save the original picture to restore after
        me = self.sess.get(f"{API}/auth/me", timeout=10).json()
        self.original_pic = me.get("picture")

    def teardown_method(self):
        # Restore avatar to null via empty string
        self.sess.put(f"{API}/profile", json={"picture": ""}, timeout=10)

    def test_external_url_rejected(self):
        r = self.sess.put(
            f"{API}/profile",
            json={"picture": "https://evil.example.com/x.png"},
            timeout=10,
        )
        assert r.status_code == 400, f"external URL should be 400, got {r.status_code} {r.text[:200]}"

    def test_non_image_data_url_rejected(self):
        # Small base64 that's not a valid image
        r = self.sess.put(
            f"{API}/profile",
            json={"picture": "data:image/png;base64,QUFBQUFBQUFBQUE="},
            timeout=10,
        )
        assert r.status_code == 400, f"bad data URL should be 400, got {r.status_code} {r.text[:200]}"

    def test_preset_avatar_accepted(self):
        r = self.sess.put(f"{API}/profile", json={"picture": "/avatars/av1.png"}, timeout=10)
        assert r.status_code == 200, f"preset avatar should be 200, got {r.status_code} {r.text[:200]}"
        body = r.json()
        assert body.get("picture") == "/avatars/av1.png"


# --- Regression: normal auth + core reads -----------------------------------
class TestRegressionCoreReads:
    def test_badges_public(self):
        r = requests.get(f"{API}/badges", timeout=10)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_demo_login_and_me(self):
        s = _demo_session()
        me = s.get(f"{API}/auth/me", timeout=10)
        assert me.status_code == 200
        data = me.json()
        assert data.get("email") == DEMO_EMAIL
        assert "scans_used" in data
        assert "scan_limit" in data

    def test_events_list(self):
        r = requests.get(f"{API}/events", timeout=10)
        assert r.status_code == 200
