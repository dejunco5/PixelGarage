"""Security hardening pass (SEC-001, SEC-002, SEC-003, admin regex, XFF lockout, profile picture).

AI-cost note: /api/recognize triggers a real background Gemini call on any
request that passes validation and the monthly-ceiling gate, regardless of
whether the caller polls for the result. Only test_valid_tiny_png_accepted
below is allowed to reach that point (one real call); every other test either
fails validation before dispatch or is rejected by the ceiling gate before
any AI work is scheduled.
"""
import os
import io
import time
import base64
import uuid
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pytest
import requests
from PIL import Image
from pymongo import MongoClient
from dotenv import load_dotenv

from conftest import register_and_verify, login_session, _run, _cleanup_user
from core.config import SCAN_MONTHLY_CEILING, TRUSTED_PROXY_HOPS

# --- config ------------------------------------------------------------------
BACKEND_ENV = Path(__file__).resolve().parent.parent.parent / "frontend" / ".env"
load_dotenv(BACKEND_ENV)
BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

mongo_client = MongoClient(MONGO_URL)
mdb = mongo_client[DB_NAME]


# --- helpers -----------------------------------------------------------------
def _tiny_png_b64(w=32, h=32) -> str:
    img = Image.new("RGB", (w, h), (128, 96, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _new_session(name="TEST Security"):
    """Self-seeded throwaway account — the old demo@pixelgarage.app account
    was permanently removed. Returns (session, email)."""
    email = f"sechardening_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name=name)
    s = login_session(email)
    return s, email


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
    # setup_class/teardown_class (not setup_method): one registration shared
    # across this class's 3 tests, not one per test — REGISTER_MAX_PER_IP is a
    # real per-hour constraint and this file already registers several
    # throwaway accounts across its other classes.
    @classmethod
    def setup_class(cls):
        cls.sess, cls.email = _new_session()
        me = cls.sess.get(f"{API}/auth/me", timeout=10).json()
        cls.uid = me["user_id"]

    @classmethod
    def teardown_class(cls):
        mdb.car_records.delete_many({"user_id": cls.uid, "collected": False})
        mdb.scan_jobs.delete_many({"user_id": cls.uid})
        mdb.scan_events.delete_many({"user_id": cls.uid, "job_id": {"$exists": True}})
        _run(_cleanup_user(cls.email))

    def test_valid_tiny_png_accepted(self):
        # The only test in this file that reaches real AI dispatch (1 call).
        r = self.sess.post(f"{API}/recognize", json={"image_base64": _tiny_png_b64()}, timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "job_id" in data and data.get("status") == "processing"

    def test_non_image_base64_rejected(self):
        # Fails validate_image() before any AI dispatch -> no AI cost.
        garbage_b64 = base64.b64encode(b"AAAAAAAAAAAAAAA").decode()
        r = self.sess.post(f"{API}/recognize", json={"image_base64": garbage_b64}, timeout=15)
        assert r.status_code == 400, f"expected 400, got {r.status_code} {r.text}"

    def test_non_base64_garbage_rejected(self):
        # Fails validate_image() before any AI dispatch -> no AI cost.
        r = self.sess.post(f"{API}/recognize", json={"image_base64": "!!!notbase64!!!"}, timeout=15)
        assert r.status_code == 400, f"expected 400, got {r.status_code} {r.text}"


# --- SEC-002: monthly scan ceiling -------------------------------------------
class TestSEC002MonthlyCeiling:
    """Scanning itself is now unlimited (routes/scan.py: 'Scanning is unlimited
    for all users — Pro's only benefit is removing ads'); the old FREE_SCAN_LIMIT
    exactly-one-admitted concurrency race this class used to test no longer
    exists as a mechanism — there is no per-request quota reservation to race
    below the ceiling. What remains, and is still worth testing, is the
    per-user monthly cost-backstop (SCAN_MONTHLY_CEILING): once a user is AT
    the ceiling, /recognize must reject with 429 BEFORE image validation or AI
    dispatch, so this test costs zero real AI calls — the ceiling check
    (routes/scan.py) runs before validate_image()."""

    @classmethod
    def setup_class(cls):
        cls.sess, cls.email = _new_session()
        me = cls.sess.get(f"{API}/auth/me", timeout=10).json()
        cls.uid = me["user_id"]
        # scan_limit is no longer surfaced per-user (uniform ceiling applies to everyone).
        assert me.get("scan_limit") is None

    @classmethod
    def teardown_class(cls):
        mdb.scan_events.delete_many({"user_id": cls.uid})
        mdb.scan_jobs.delete_many({"user_id": cls.uid})
        mdb.car_records.delete_many({"user_id": cls.uid})
        _run(_cleanup_user(cls.email))

    def setup_method(self):
        # Prime scan_events to exactly the ceiling for this month, fresh per test.
        mdb.scan_events.delete_many({"user_id": self.uid})
        now = datetime.now(timezone.utc)
        docs = [{"user_id": self.uid, "created_at": now.isoformat(), "ts": now}
                for _ in range(SCAN_MONTHLY_CEILING)]
        mdb.scan_events.insert_many(docs)
        assert mdb.scan_events.count_documents({"user_id": self.uid}) == SCAN_MONTHLY_CEILING

    def test_at_ceiling_rejected_before_ai_dispatch(self):
        # Garbage payload on purpose: if the ceiling gate is ever reordered
        # after image validation, this would 400 instead of 429 and the test
        # would fail loudly rather than silently spending an AI call.
        r = self.sess.post(f"{API}/recognize", json={"image_base64": "not-a-real-image"}, timeout=15)
        assert r.status_code == 429, f"expected 429 at ceiling, got {r.status_code} {r.text}"

        events_count = mdb.scan_events.count_documents({"user_id": self.uid})
        assert events_count == SCAN_MONTHLY_CEILING, (
            f"a rejected-at-ceiling request must not reserve a scan_event, "
            f"got {events_count} (expected {SCAN_MONTHLY_CEILING})"
        )

    def test_concurrent_burst_at_ceiling_all_rejected(self):
        # No per-request reservation exists below the ceiling anymore, so the
        # only concurrency property left to verify is that a burst AT the
        # ceiling is uniformly rejected (no request slips through), still
        # without spending any real AI calls (garbage image, same as above).
        csrf = self.sess.headers.get("X-CSRF-Token", "")

        def fire(i):
            try:
                r = requests.post(
                    f"{API}/recognize",
                    json={"image_base64": "not-a-real-image"},
                    cookies=self.sess.cookies,
                    headers={"X-CSRF-Token": csrf},
                    timeout=20,
                )
                return (i, r.status_code)
            except Exception as e:
                return (i, "ERR")

        results = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = [ex.submit(fire, i) for i in range(8)]
            for f in as_completed(futs):
                results.append(f.result())

        codes = [r[1] for r in results]
        assert all(c == 429 for c in codes), f"expected all 429 at ceiling, got {codes}"


# --- Admin regex escaping (P3) ----------------------------------------------
class TestAdminRegexEscape:
    @classmethod
    def setup_class(cls):
        cls.sess, cls.email = _new_session(name="TEST Admin Regex")
        mdb.users.update_one({"email": cls.email}, {"$set": {"is_admin": True}})
        # Re-login so /auth/me and downstream admin checks see the fresh flag.
        cls.sess = login_session(cls.email)

    @classmethod
    def teardown_class(cls):
        _run(_cleanup_user(cls.email))

    def test_regex_wildcard_literal_zero_matches(self):
        # '.*' url-encoded — must return 0 users since escaped
        r = self.sess.get(f"{API}/admin/users", params={"search": ".*"}, timeout=15)
        assert r.status_code == 200, r.text
        users = r.json().get("users", [])
        assert len(users) == 0, f"'.*' literal should match 0 users, got {len(users)}"

    def test_regex_normal_search_still_matches(self):
        term = self.email.split("@")[0][:12]
        r = self.sess.get(f"{API}/admin/users", params={"search": term}, timeout=15)
        assert r.status_code == 200, r.text
        users = r.json().get("users", [])
        assert any(u.get("email") == self.email for u in users), f"own account should match '{term}'"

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
        self.email = f"sechardening_{uuid.uuid4().hex[:10]}@pixelgarage.io"
        register_and_verify(self.email, name="TEST Lockout XFF")

    def teardown_method(self):
        _clear_lockout()
        _run(_cleanup_user(self.email))

    def test_lockout_triggers_and_xff_spoof_cannot_bypass(self):
        # _client_ip() (routes/auth.py) reads the entry TRUSTED_PROXY_HOPS from
        # the RIGHT of X-Forwarded-For — i.e. only the value a real trusted
        # proxy appended, never a client-supplied leftmost value. Locally
        # there's no real proxy prepending those trusted hops, so a bare
        # "X-Forwarded-For: 1.2.3.4" with too few segments falls through to
        # index 0 and IS trusted (len(parts) - TRUSTED_PROXY_HOPS clamps to 0)
        # — that's an artifact of not having a real ingress in front of this
        # test run, not a bypass of the actual protection. To exercise the
        # real code path, every request (baseline AND the "spoof" attempt)
        # carries a full TRUSTED_PROXY_HOPS-deep chain with the SAME trusted
        # segment; only the untrusted leftmost, client-supplied value differs.
        trusted_hops = [f"203.0.113.{i}" for i in range(10, 10 + TRUSTED_PROXY_HOPS)]

        def xff(claimed_client_ip):
            return ", ".join([claimed_client_ip] + trusted_hops)

        s = requests.Session()
        # 5 wrong-password attempts, all behind the same trusted hop chain.
        for i in range(5):
            r = s.post(
                f"{API}/auth/login",
                json={"email": self.email, "password": f"WrongPass{i}!"},
                headers={"X-Forwarded-For": xff("9.9.9.9")},
                timeout=10,
            )
            assert r.status_code == 401, f"attempt {i+1}: expected 401, got {r.status_code}"

        # 6th attempt -> 429
        r6 = s.post(
            f"{API}/auth/login",
            json={"email": self.email, "password": "WrongAgain!"},
            headers={"X-Forwarded-For": xff("9.9.9.9")},
            timeout=10,
        )
        assert r6.status_code == 429, f"6th attempt expected 429, got {r6.status_code} {r6.text[:200]}"

        # Try to bypass by changing only the untrusted leftmost segment —
        # the trusted hops (and therefore the computed real IP) are unchanged.
        r7 = s.post(
            f"{API}/auth/login",
            json={"email": self.email, "password": "WrongOnceMore!"},
            headers={"X-Forwarded-For": xff("1.2.3.4")},
            timeout=10,
        )
        assert r7.status_code == 429, (
            f"spoofed leftmost XFF must NOT reset lockout; expected 429, got {r7.status_code} {r7.text[:200]}"
        )


# --- Profile picture validation (P3) ----------------------------------------
class TestProfilePictureValidation:
    @classmethod
    def setup_class(cls):
        cls.sess, cls.email = _new_session(name="TEST Profile Picture")

    @classmethod
    def teardown_class(cls):
        _run(_cleanup_user(cls.email))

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

    def test_login_and_me(self):
        s, email = _new_session(name="TEST Regression")
        try:
            me = s.get(f"{API}/auth/me", timeout=10)
            assert me.status_code == 200
            data = me.json()
            assert data.get("email") == email
            assert "scans_used" in data
            assert "scan_limit" in data
        finally:
            _run(_cleanup_user(email))

    def test_events_list(self):
        r = requests.get(f"{API}/events", timeout=10)
        assert r.status_code == 200
