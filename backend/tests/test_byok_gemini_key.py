"""Bring-your-own Gemini API key (BYOK): encryption round-trip, save-time
validation, the /profile/gemini-key save/remove HTTP flow, non-leakage, and
that a stored key actually exempts a user from the monthly scan ceiling.

AI-cost note: like the rest of this suite, assumes FAKE_AI=1 on both the test
process and the server under test (see .github/workflows/backend-tests.yml).
services.byok.validate_gemini_key respects FAKE_AI and skips the real Gemini
call it would otherwise make on every /profile/gemini-key save, so running
this file costs zero real API calls under that convention.

/profile/gemini-key itself only exists when BYOK_FERNET_KEY is configured
(backend/.env locally, a throwaway CI-only key in backend-tests.yml) — the
HTTP-level tests skip gracefully (501) if it isn't, matching this feature's
documented degrade-safely behavior.
"""
import os
import uuid
import base64
import io
from datetime import datetime, timezone

import pytest
import requests
from pymongo import MongoClient
from PIL import Image

from conftest import register_and_verify, login_session, _run, _cleanup_user
from services.byok import ByokService, validate_gemini_key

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
def fresh_user():
    email = f"test_byok_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST BYOK")
    s = login_session(email)
    yield s, s.user_id, email
    _run(_cleanup_user(email))


def tiny_png_b64() -> str:
    img = Image.new("RGB", (8, 8), (90, 140, 200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=60)
    return base64.b64encode(buf.getvalue()).decode()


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


# --------- Fernet round-trip (self-contained, no env dependency) ---------
class TestByokServiceEncryption:
    def test_encrypt_decrypt_roundtrip(self):
        from cryptography.fernet import Fernet
        svc = ByokService(Fernet.generate_key().decode())
        enc = svc.encrypt("my-personal-gemini-key")
        assert enc != "my-personal-gemini-key"
        assert svc.decrypt(enc) == "my-personal-gemini-key"

    def test_a_different_key_cannot_decrypt(self):
        from cryptography.fernet import Fernet
        a = ByokService(Fernet.generate_key().decode())
        b = ByokService(Fernet.generate_key().decode())
        enc = a.encrypt("secret")
        with pytest.raises(Exception):
            b.decrypt(enc)


# --------- validate_gemini_key: in-process, mocked google.genai.Client ---------
def _fake_client_cls(exc_to_raise=None):
    """Builds a stand-in for google.genai.Client whose .aio.models.generate_content
    either raises exc_to_raise or returns a trivial success response."""
    class _FakeModels:
        async def generate_content(self, **kwargs):
            if exc_to_raise is not None:
                raise exc_to_raise
            return type("Resp", (), {"text": "ok"})()

    class _FakeAio:
        def __init__(self):
            self.models = _FakeModels()

    class _FakeClient:
        def __init__(self, api_key=None):
            self.api_key = api_key
            self.aio = _FakeAio()

    return _FakeClient


class TestValidateGeminiKey:
    def test_fake_ai_short_circuits_no_network_call(self, monkeypatch):
        monkeypatch.setattr("services.gemini_client.FAKE_AI", True)

        def _boom(*a, **k):
            raise AssertionError("must not construct a real client under FAKE_AI")
        monkeypatch.setattr("google.genai.Client", _boom)

        _run(validate_gemini_key("anything"))  # must not raise

    def test_client_error_rejects_with_400(self, monkeypatch):
        from fastapi import HTTPException
        from google.genai import errors as genai_errors

        monkeypatch.setattr("services.gemini_client.FAKE_AI", False)
        exc = genai_errors.ClientError(401, {"message": "API key not valid", "status": "UNAUTHENTICATED"})
        monkeypatch.setattr("google.genai.Client", _fake_client_cls(exc))

        with pytest.raises(HTTPException) as ei:
            _run(validate_gemini_key("bad-key"))
        assert ei.value.status_code == 400

    def test_ambiguous_failure_allows_save(self, monkeypatch):
        """A timeout/5xx/network hiccup must NOT block the save — only a clear
        client-error rejection should (see services/byok.py's docstring)."""
        monkeypatch.setattr("services.gemini_client.FAKE_AI", False)
        monkeypatch.setattr("google.genai.Client", _fake_client_cls(TimeoutError("slow network")))

        _run(validate_gemini_key("maybe-fine-key"))  # must not raise

    def test_success_allows_save(self, monkeypatch):
        monkeypatch.setattr("services.gemini_client.FAKE_AI", False)
        monkeypatch.setattr("google.genai.Client", _fake_client_cls(None))

        _run(validate_gemini_key("a-working-key"))  # must not raise


# --------- api_key threading: generate_text picks the right client ---------
class TestApiKeyThreading:
    def test_byok_key_builds_a_fresh_client(self, monkeypatch):
        import services.gemini_client as gc

        captured = {}

        class _FakeModels:
            def generate_content(self, **kwargs):
                return type("Resp", (), {"text": "byok-response"})()

        class _FakeClient:
            def __init__(self, api_key=None):
                captured["api_key"] = api_key
                self.models = _FakeModels()

        monkeypatch.setattr(gc, "FAKE_AI", False)
        # A BYOK key always takes the google path (never the Emergent key).
        monkeypatch.setattr("google.genai.Client", _FakeClient)

        result = _run(gc.generate_text(
            model_google="gemini-flash-latest", system="", prompt="hi", api_key="user-supplied-key",
        ))
        assert result == "byok-response"
        assert captured["api_key"] == "user-supplied-key"

    def test_no_api_key_uses_shared_singleton(self, monkeypatch):
        """Without a BYOK key AND without the Emergent universal key, generate_text
        reuses the shared google singleton (_google()) — constructed once, not per
        call. (When EMERGENT_LLM_KEY is set the shared path uses that instead.)"""
        import services.gemini_client as gc

        construct_count = {"n": 0}

        class _FakeModels:
            def generate_content(self, **kwargs):
                return type("Resp", (), {"text": "shared-response"})()

        class _FakeClient:
            def __init__(self, api_key=None):
                construct_count["n"] += 1
                self.models = _FakeModels()

        monkeypatch.setattr(gc, "FAKE_AI", False)
        # Force the google shared-singleton path: no Emergent key, and a stub
        # GEMINI_API_KEY so _google() constructs the (faked) client.
        monkeypatch.setattr(gc, "EMERGENT_LLM_KEY", None)
        monkeypatch.setattr(gc, "GEMINI_API_KEY", "shared-key")
        monkeypatch.setattr(gc, "_google_client", None)
        monkeypatch.setattr("google.genai.Client", _FakeClient)

        r1 = _run(gc.generate_text(model_google="gemini-flash-latest", system="", prompt="a"))
        r2 = _run(gc.generate_text(model_google="gemini-flash-latest", system="", prompt="b"))
        assert r1 == "shared-response" and r2 == "shared-response"
        assert construct_count["n"] == 1, "shared client must only be constructed once, not per call"


# --------- /profile/gemini-key HTTP flow ---------
class TestGeminiKeyEndpoints:
    def test_save_then_remove_key(self, fresh_user, mongo):
        session, user_id, email = fresh_user
        r = session.post(f"{BASE_URL}/api/profile/gemini-key", json={"api_key": "test-key-value"})
        if r.status_code == 501:
            pytest.skip("BYOK_FERNET_KEY not configured in this environment")
        assert r.status_code == 200, r.text
        assert r.json() == {"ok": True}

        me = session.get(f"{BASE_URL}/api/auth/me").json()
        assert me["has_gemini_key"] is True
        assert me["scan_limit"] is None

        # Never echoed back under any field name. GET /profile nests the user
        # under "user" (alongside "level"/"badges"/etc.), unlike /auth/me.
        prof = session.get(f"{BASE_URL}/api/profile").json()
        assert "gemini_api_key_enc" not in str(prof)
        assert "test-key-value" not in str(prof)
        assert prof["user"].get("has_gemini_key") is True

        dr = session.delete(f"{BASE_URL}/api/profile/gemini-key")
        assert dr.status_code == 200
        me2 = session.get(f"{BASE_URL}/api/auth/me").json()
        assert me2["has_gemini_key"] is False
        assert me2["scan_limit"] == 0

    def test_guest_cannot_save_key(self):
        """The app-wide demo_readonly middleware blocks every state-changing
        request from a guest session before it reaches the route handler, so
        this never even reaches the route's own is_guest check below."""
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/demo")
        assert r.status_code == 200, r.text
        csrf = s.cookies.get("csrf_token")
        if csrf:
            s.headers.update({"X-CSRF-Token": csrf})
        gr = s.post(f"{BASE_URL}/api/profile/gemini-key", json={"api_key": "whatever"})
        assert gr.status_code == 403, gr.text
        assert gr.json().get("code") == "demo_readonly"


# --------- BYOK key sets an unlimited scan_limit; no key = can't scan ---------
class TestByokScanExemption:
    def test_gemini_key_sets_unlimited_scan_limit(self, fresh_user, mongo):
        session, user_id, email = fresh_user
        # No key: scanning is gated (scan_limit 0 — can't scan).
        me0 = session.get(f"{BASE_URL}/api/auth/me").json()
        assert me0["has_gemini_key"] is False
        assert me0["scan_limit"] == 0
        # With a key: scan_limit is None (unlimited) — everyone brings their own
        # key, Owner included; only background jobs use the shared app key.
        mongo.users.update_one({"user_id": user_id}, {"$set": {"gemini_api_key_enc": "seeded-not-real"}})
        try:
            me1 = session.get(f"{BASE_URL}/api/auth/me").json()
            assert me1["has_gemini_key"] is True
            assert me1["scan_limit"] is None
        finally:
            mongo.users.update_one({"user_id": user_id}, {"$unset": {"gemini_api_key_enc": ""}})
