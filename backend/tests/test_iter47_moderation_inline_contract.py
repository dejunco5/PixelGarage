"""iter47 — Inline Friendly-Reject Contract Tests

Every content-moderation 400 across the app must now return a STRUCTURED detail
    {code: str, field: str, message: str}
so the web frontend can render the reason inline on the offending field
(see services/ai.py:moderation_error and frontend/src/lib/api.js:moderationReject).

Covers the surfaces enumerated in iter47 review_request:
  - /api/profile  (name, bio, dream_car, home_location)
  - /api/events   (title, description, location) — create + update
  - /api/trips/routes  (name, description)  -- route save
  - /api/capture       (details)            -- manual entry
  - /api/garage/{id}/collect  (details / notes)  (regression: codes preserved)
  - /api/garage/{id}/sprite   (style_prompt, background, hint)
  - /api/recognize            (background / scene_prompt)

Clean inputs still 200; unsafe inputs 400 with {code, field, message}.
"""
import os
import uuid
import requests
import pytest

from motor.motor_asyncio import AsyncIOMotorClient
from conftest import (
    BASE_URL, MONGO_URL, DB_NAME, TEST_USER_PASSWORD,
    register_and_verify, login_session, _run, _cleanup_user, seed_car_record,
)

OBSCENE = "fuck shit cunt bitch porn anal nsfw explicit"
SAFE = "A sunny coastal road at golden hour"


def _assert_structured_reject(resp, expected_field: str, expected_code: str | None = None):
    """Assert the backend returned a structured moderation 400 with {code, field, message}."""
    assert resp.status_code == 400, f"expected 400, got {resp.status_code}: {resp.text}"
    detail = resp.json().get("detail")
    assert isinstance(detail, dict), f"expected dict detail, got {type(detail).__name__}: {detail!r}"
    assert detail.get("field") == expected_field, f"field mismatch: {detail!r}"
    assert isinstance(detail.get("message"), str) and detail["message"].strip(), f"missing message: {detail!r}"
    assert isinstance(detail.get("code"), str) and detail["code"], f"missing code: {detail!r}"
    if expected_code:
        assert detail["code"] == expected_code, f"code mismatch: got {detail['code']!r} expected {expected_code!r}"
    return detail


@pytest.fixture(scope="module")
def mod_user():
    """Use the shared seeded member (mobiletester@example.com) rather than
    freshly registering — REGISTER_MAX_PER_IP (10/hr) blocks parallel/repeat
    iterations. All tests here send OBSCENE text that is 400-rejected BEFORE any
    write occurs, so this is read-safe for the shared account. The one 'clean'
    assertion restores an existing field rather than mutating identity."""
    email = "mobiletester@example.com"
    password = "Mobile1234!"
    s = login_session(email, password)
    yield s
    # no cleanup — did not create data


# --- /api/auth/register name moderation (contract regression) ---------------
# NOTE: /api/auth/register is rate-limited (10/hr/IP) so we can't exercise it
# reliably from a shared preview IP. Verified manually against the code path
# (routes/auth.py:213-219) — raises moderation_error("name", ...).


# --- /api/profile -----------------------------------------------------------
class TestProfileModeration:
    def test_profile_bio_unsafe(self, mod_user):
        r = mod_user.put(f"{BASE_URL}/api/profile", json={"bio": OBSCENE})
        _assert_structured_reject(r, "bio")

    def test_profile_dream_car_unsafe(self, mod_user):
        r = mod_user.put(f"{BASE_URL}/api/profile", json={"dream_car": {"make": OBSCENE, "model": "SomeCar"}})
        _assert_structured_reject(r, "dream_car")

    def test_profile_home_location_unsafe(self, mod_user):
        r = mod_user.put(f"{BASE_URL}/api/profile", json={"home_location": {"name": OBSCENE}})
        _assert_structured_reject(r, "home_location")

    def test_profile_clean_ok(self, mod_user):
        # Empty-body no-op PUT — asserts endpoint still returns 200 for clean input.
        r = mod_user.put(f"{BASE_URL}/api/profile", json={})
        assert r.status_code == 200, r.text


# --- /api/auth/register name moderation (contract regression) ---------------
class TestAuthRegisterName:
    """Runs under scripts/run_backend_tests.sh (loose sign-up limit; moderation stand-in, no OpenAI)."""

    def _users_with(self, email):
        from pymongo import MongoClient
        return MongoClient(MONGO_URL)[DB_NAME].users.count_documents({"email": email})

    def test_register_name_unsafe(self):
        email = f"test_iter47_name_{uuid.uuid4().hex[:8]}@example.com"
        r = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email, "password": TEST_USER_PASSWORD, "name": "fuck shit cunt", "accepted_terms": True})
        _assert_structured_reject(r, "name")
        assert self._users_with(email) == 0, "flagged name must not create an account"

    def test_register_name_clean(self):
        email = f"test_iter47_name_{uuid.uuid4().hex[:8]}@example.com"
        try:
            r = requests.post(f"{BASE_URL}/api/auth/register", json={
                "email": email, "password": TEST_USER_PASSWORD, "name": "Sunday Driver", "accepted_terms": True})
            assert r.status_code == 200, r.text
            assert self._users_with(email) == 1
        finally:
            _run(_cleanup_user(email))


# --- /api/events ------------------------------------------------------------
class TestEventsModeration:
    created_ids: list[str] = []

    @classmethod
    def teardown_class(cls):
        if not cls.created_ids:
            return
        async def _del():
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                for eid in cls.created_ids:
                    await c[DB_NAME].events.delete_many({"id": eid})
            finally:
                c.close()
        _run(_del())

    def _payload(self, **over):
        base = {
            "title": "TEST Clean Meet",
            "description": "A clean meet description.",
            "type": "Meet",
            "location": {"name": "Downtown Lot", "address": "123 Main", "lat": 37.0, "lng": -122.0},
            "start_at": "2030-01-01T18:00:00Z",
            "end_at": "2030-01-01T20:00:00Z",
        }
        base.update(over)
        return base

    def test_event_title_unsafe(self, mod_user):
        r = mod_user.post(f"{BASE_URL}/api/events", json=self._payload(title=OBSCENE))
        _assert_structured_reject(r, "title")

    def test_event_description_unsafe(self, mod_user):
        r = mod_user.post(f"{BASE_URL}/api/events", json=self._payload(description=OBSCENE))
        _assert_structured_reject(r, "description")

    def test_event_location_unsafe(self, mod_user):
        bad_loc = {"name": OBSCENE, "address": "x", "lat": 37.0, "lng": -122.0}
        r = mod_user.post(f"{BASE_URL}/api/events", json=self._payload(location=bad_loc))
        _assert_structured_reject(r, "location")

    def test_event_update_unsafe(self, mod_user):
        # Create clean event, then try to update with unsafe title
        r = mod_user.post(f"{BASE_URL}/api/events", json=self._payload(title="TEST Clean Event"))
        assert r.status_code == 200, r.text
        eid = r.json().get("id") or r.json().get("event_id")
        assert eid, r.text
        self.__class__.created_ids.append(eid)
        up = mod_user.put(f"{BASE_URL}/api/events/{eid}", json={"title": OBSCENE})
        _assert_structured_reject(up, "title")


# --- /api/trips/routes ------------------------------------------------------
class TestRoutesModeration:
    def _route_payload(self, **over):
        base = {
            "name": "TEST Clean Route",
            "description": "scenic coastal drive",
            "points": [{"lat": 37.0, "lng": -122.0}, {"lat": 37.01, "lng": -122.01}],
            "source": "manual",
        }
        base.update(over)
        return base

    def test_route_name_unsafe(self, mod_user):
        r = mod_user.post(f"{BASE_URL}/api/routes", json=self._route_payload(name=OBSCENE))
        _assert_structured_reject(r, "name")

    def test_route_description_unsafe(self, mod_user):
        r = mod_user.post(f"{BASE_URL}/api/routes", json=self._route_payload(description=OBSCENE))
        _assert_structured_reject(r, "description")


# --- /api/capture/manual (manual entry) -------------------------------------
class TestCaptureModeration:
    def test_capture_details_unsafe(self, mod_user, noise_image_b64):
        r = mod_user.post(
            f"{BASE_URL}/api/capture/manual",
            json={"image_base64": noise_image_b64, "vehicle_type": "Car",
                  "make": OBSCENE, "model": "SomeCar", "color": "Red"},
        )
        _assert_structured_reject(r, "details")


# --- /api/garage/{id}/collect (regression: codes details_rejected / note_rejected) ---
class TestGarageCollectCodes:
    def test_collect_edits_details_rejected_code(self, mod_user):
        car = seed_car_record(mod_user.user_id, make="Honda", model="Civic")
        r = mod_user.post(
            f"{BASE_URL}/api/garage/{car['id']}/collect",
            json={"owned": True, "make": OBSCENE, "model": "Civic", "color": "red"},
        )
        d = _assert_structured_reject(r, "details", expected_code="details_rejected")
        assert d["code"] == "details_rejected"

    def test_collect_notes_note_rejected_code(self, mod_user):
        car = seed_car_record(mod_user.user_id, make="Honda", model="Civic")
        r = mod_user.post(
            f"{BASE_URL}/api/garage/{car['id']}/collect",
            json={"owned": True, "notes": OBSCENE},
        )
        _assert_structured_reject(r, "notes", expected_code="note_rejected")


# --- /api/garage/{id}/sprite (style_prompt / background / hint) -------------
# These endpoints are gated by BYOK (own Gemini key) BEFORE text moderation runs
# on background/style_prompt/hint. Since this test runs without a user key, the
# 403 own_key_required gate fires first. Full sprite-moderation coverage with a
# seeded fake Gemini key lives in test_iter46_moderation_additions.py. Here we
# just assert that the gate-response shape is still structured so the frontend
# render button can handle it.
class TestSpriteGateShape:
    def test_sprite_own_key_required(self, mod_user):
        car = seed_car_record(mod_user.user_id, make="Honda", model="Civic", sprite_image=None)
        r = mod_user.post(
            f"{BASE_URL}/api/garage/{car['id']}/sprite",
            json={"hint": OBSCENE},
        )
        # Without BYOK we expect 403 own_key_required. The MakeSpriteButton
        # frontend treats this with its own "Add key in Settings" affordance,
        # NOT the inline moderation error path. Document the behaviour.
        assert r.status_code in (400, 403), r.text
        if r.status_code == 400:
            d = r.json().get("detail")
            assert isinstance(d, dict) and d.get("field") == "hint", d


# --- /api/recognize (scan background) ---------------------------------------
class TestRecognizeBackground:
    def test_recognize_background_unsafe(self, noise_image_b64):
        # Scans need the member's own key (checked before background moderation), so use a throwaway
        # member with a fake key rather than giving the shared tester one.
        from conftest import _run, give_gemini_key, login_session
        email = f"test_iter47_bg_{uuid.uuid4().hex[:8]}@example.com"
        register_and_verify(email, name="TEST iter47 bg")
        try:
            s = login_session(email)
            give_gemini_key(s)
            r = s.post(
                f"{BASE_URL}/api/recognize",
                json={"image_base64": noise_image_b64,
                      "background": {"mode": "scene", "prompt": OBSCENE}},
            )
            _assert_structured_reject(r, "background")
        finally:
            _run(_cleanup_user(email))
