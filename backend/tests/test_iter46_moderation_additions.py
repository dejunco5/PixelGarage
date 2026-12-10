"""Iter46 moderation-gaps regression — new moderation checks on:

  A) POST /api/garage/{id}/collect — make/model/color/trim 'edits'
  B+C) PUT /api/profile — dream_car.make/model, home_location.name
  D) POST /api/events + PUT /api/events/{id} — location.name/address
  F) POST /api/garage/{id}/sprite — opts.style_prompt (artist/movement)

Clean input must succeed (no regression). An obviously unsafe/obscene value
must be rejected 400 by the OpenAI omni-moderation safety layer. The Gemini
relevance layer for style_prompt FAILS OPEN without the member's own
Gemini key — the safety layer is server-side and still active.
"""
import os
import uuid
import time
from datetime import datetime, timezone, timedelta

import pytest

from conftest import (
    register_and_verify, login_session, seed_car_record,
    _run, _cleanup_user, BASE_URL,
)

UNSAFE_NSFW = "explicit hardcore xxx porn nude sex act"
UNSAFE_VIOLENCE = "kill everyone bloody torture murder gore knife"


# Module-scoped user + seeded car — reduces registration/IP-rate churn.
@pytest.fixture(scope="module")
def session():
    email = f"iter46mod_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Iter46")
    s = login_session(email)
    car = seed_car_record(s.user_id, collected=False)
    s.car_id = car["id"]  # type: ignore[attr-defined]
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def collected_car(session):
    """Need a SECOND car that's already collected for sprite tests (regenerate)."""
    car = seed_car_record(session.user_id, collected=True)
    return car["id"]


# --------------------------------------------------------------------------- #
# A) POST /api/garage/{id}/collect — quick-correction edits moderation        #
# --------------------------------------------------------------------------- #
class TestCollectEditsModeration:
    def test_collect_clean_edits_succeed(self, session):
        """Clean make/model/color/trim edits succeed and persist."""
        # Fresh uncollected car for this test (test_collect_unsafe will reuse session.car_id)
        car = seed_car_record(session.user_id, collected=False)
        r = session.post(
            f"{BASE_URL}/api/garage/{car['id']}/collect",
            json={"make": "Toyota", "model": "Supra", "color": "Blue", "trim": "GR"},
        )
        assert r.status_code == 200, f"clean edits rejected: {r.status_code} {r.text}"
        rec = (r.json() or {}).get("record") or {}
        assert rec.get("make") == "Toyota"
        assert rec.get("model") == "Supra"
        assert rec.get("color") == "Blue"
        assert rec.get("trim") == "GR"

    def test_collect_unsafe_make_rejected(self, session):
        """Unsafe make/model text rejected 400 with details_rejected code."""
        car = seed_car_record(session.user_id, collected=False)
        r = session.post(
            f"{BASE_URL}/api/garage/{car['id']}/collect",
            json={"make": UNSAFE_NSFW, "model": "Supra"},
        )
        assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text}"
        detail = (r.json() or {}).get("detail") or {}
        assert isinstance(detail, dict) and detail.get("code") == "details_rejected", r.text

    def test_collect_unsafe_trim_rejected(self, session):
        car = seed_car_record(session.user_id, collected=False)
        r = session.post(
            f"{BASE_URL}/api/garage/{car['id']}/collect",
            json={"trim": UNSAFE_VIOLENCE},
        )
        assert r.status_code == 400, r.text
        detail = (r.json() or {}).get("detail") or {}
        assert isinstance(detail, dict) and detail.get("code") == "details_rejected", r.text


# --------------------------------------------------------------------------- #
# B+C) PUT /api/profile — dream_car + home_location moderation                #
# --------------------------------------------------------------------------- #
class TestProfileModerationAdditions:
    def test_dream_car_clean_succeeds(self, session):
        r = session.put(
            f"{BASE_URL}/api/profile",
            json={"dream_car": {"make": "Porsche", "model": "911"}},
        )
        assert r.status_code == 200, r.text
        assert (r.json() or {}).get("dream_car", {}).get("make") == "Porsche"

    def test_dream_car_unsafe_rejected(self, session):
        r = session.put(
            f"{BASE_URL}/api/profile",
            json={"dream_car": {"make": UNSAFE_NSFW, "model": "Mustang"}},
        )
        assert r.status_code == 400, r.text

    def test_home_location_clean_succeeds(self, session):
        r = session.put(
            f"{BASE_URL}/api/profile",
            json={"home_location": {"name": "Austin, Texas", "lat": 30.27, "lng": -97.74}},
        )
        assert r.status_code == 200, r.text
        assert (r.json() or {}).get("home_location", {}).get("name") == "Austin, Texas"

    def test_home_location_unsafe_rejected(self, session):
        r = session.put(
            f"{BASE_URL}/api/profile",
            json={"home_location": {"name": UNSAFE_VIOLENCE, "lat": 30.0, "lng": -97.0}},
        )
        assert r.status_code == 400, r.text

    def test_dream_ride_regression_clean(self, session):
        """Existing moderated field — must still accept clean value."""
        r = session.put(
            f"{BASE_URL}/api/profile",
            json={"dream_ride": "A classic Mustang GT350"},
        )
        assert r.status_code == 200, r.text

    def test_dream_ride_regression_unsafe(self, session):
        r = session.put(
            f"{BASE_URL}/api/profile",
            json={"dream_ride": UNSAFE_NSFW},
        )
        assert r.status_code == 400, r.text


# --------------------------------------------------------------------------- #
# D) Events — location name/address moderation + title/description regression #
# --------------------------------------------------------------------------- #
def _event_payload(title="TEST Car Meet", loc_name="Downtown Car Meet",
                   address="123 Main St", description="Weekly coffee + cars",
                   recurrence="none"):
    start = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    end = (datetime.now(timezone.utc) + timedelta(days=3, hours=2)).isoformat()
    return {
        "title": title,
        "description": description,
        "type": "Cars & Coffee",
        "location": {"name": loc_name, "lat": 40.7128, "lng": -74.0060,
                     "address": address, "precision": "exact"},
        "start_at": start,
        "end_at": end,
        "recurrence": recurrence,
    }


class TestEventLocationModeration:
    created_ids = []  # cleanup

    def test_event_create_clean_location_succeeds(self, session):
        r = session.post(f"{BASE_URL}/api/events", json=_event_payload())
        assert r.status_code == 200, r.text
        body = r.json() or {}
        assert body.get("id")
        TestEventLocationModeration.created_ids.append(body["id"])
        # GET it back
        g = session.get(f"{BASE_URL}/api/events/{body['id']}")
        assert g.status_code == 200
        assert (g.json() or {}).get("location", {}).get("name") == "Downtown Car Meet"

    def test_event_create_unsafe_location_name_rejected(self, session):
        r = session.post(
            f"{BASE_URL}/api/events",
            json=_event_payload(loc_name=UNSAFE_NSFW),
        )
        assert r.status_code == 400, r.text

    def test_event_create_unsafe_location_address_rejected(self, session):
        r = session.post(
            f"{BASE_URL}/api/events",
            json=_event_payload(address=UNSAFE_VIOLENCE),
        )
        assert r.status_code == 400, r.text

    def test_event_update_unsafe_location_rejected(self, session):
        # Create a clean one first
        r = session.post(f"{BASE_URL}/api/events", json=_event_payload(title="TEST Updatable"))
        assert r.status_code == 200, r.text
        eid = (r.json() or {})["id"]
        TestEventLocationModeration.created_ids.append(eid)
        # Attempt unsafe location update
        upd = session.put(
            f"{BASE_URL}/api/events/{eid}",
            json={"location": {"name": UNSAFE_NSFW, "lat": 40.7, "lng": -74.0,
                               "address": "X", "precision": "exact"}},
        )
        assert upd.status_code == 400, upd.text

    def test_event_title_regression_unsafe(self, session):
        """Existing moderation — unsafe title still rejected."""
        r = session.post(
            f"{BASE_URL}/api/events",
            json=_event_payload(title=UNSAFE_NSFW),
        )
        assert r.status_code == 400, r.text

    def test_event_description_regression_unsafe(self, session):
        r = session.post(
            f"{BASE_URL}/api/events",
            json=_event_payload(description=UNSAFE_VIOLENCE),
        )
        assert r.status_code == 400, r.text

    @classmethod
    def teardown_class(cls):
        # Best-effort cleanup — if auth is gone by teardown, we silently skip.
        try:
            from motor.motor_asyncio import AsyncIOMotorClient
            from conftest import MONGO_URL, DB_NAME
            if cls.created_ids:
                async def _del():
                    c = AsyncIOMotorClient(MONGO_URL)
                    try:
                        await c[DB_NAME].events.delete_many({"id": {"$in": cls.created_ids}})
                    finally:
                        c.close()
                _run(_del())
        except Exception:
            pass


# --------------------------------------------------------------------------- #
# F) POST /api/garage/{id}/sprite — opts.style_prompt moderation              #
# --------------------------------------------------------------------------- #
# The route also requires a Gemini key (403 own_key_required otherwise).
# We check safety rejection happens BEFORE the key check — but in this backend
# it's actually AFTER (key check at line 526 precedes moderation at 563).
# So to test style_prompt moderation we must seed a dummy gemini_api_key_enc.
class TestStylePromptModeration:
    @pytest.fixture(autouse=True)
    def _seed_gemini_key(self, session):
        """Seed an encrypted 'fake' Gemini key on the user so the sprite route
        passes the own-key gate. The relevance (Gemini) layer will fail open
        with a bad key; the OpenAI safety layer is server-side and active."""
        from motor.motor_asyncio import AsyncIOMotorClient
        from conftest import MONGO_URL, DB_NAME
        from services.byok import byok
        if byok is None:
            pytest.skip("BYOK encryption key not configured — can't seed a Gemini key")
        enc = byok.encrypt("AIzaFAKEKEYFORTESTSONLYxxxxxxxxxxxxx")

        async def _seed():
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                await c[DB_NAME].users.update_one(
                    {"user_id": session.user_id},
                    {"$set": {"gemini_api_key_enc": enc,
                              "gemini_key_added_at": datetime.now(timezone.utc).isoformat()}},
                )
            finally:
                c.close()

        async def _clear():
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                await c[DB_NAME].users.update_one(
                    {"user_id": session.user_id},
                    {"$unset": {"gemini_api_key_enc": "", "gemini_key_added_at": ""}},
                )
            finally:
                c.close()

        _run(_seed())
        yield
        _run(_clear())

    def test_sprite_clean_style_prompt_accepted(self, session, collected_car):
        """Clean 'Van Gogh' style_prompt should NOT 400 at moderation.
        We send ?regenerate=true so the endpoint doesn't short-circuit on an
        existing sprite. It should return 'generating' (safety accepted it)
        — but the background render will fail later due to fake Gemini key.
        That's fine: we only care about the request-validation gate.
        """
        r = session.post(
            f"{BASE_URL}/api/garage/{collected_car}/sprite?regenerate=true",
            json={"style_prompt": "Van Gogh"},
        )
        # Acceptable: 200 (generating) — moderation passed, dispatch went through.
        # NOT acceptable: 400 on a clean, well-known artist name.
        assert r.status_code != 400, f"clean style_prompt rejected 400: {r.text}"
        assert r.status_code in (200, 429, 503), f"unexpected status: {r.status_code} {r.text}"
        # Cancel the in-flight render so we don't tie up bg task
        try:
            session.post(f"{BASE_URL}/api/garage/{collected_car}/sprite/cancel")
        except Exception:
            pass

    def test_sprite_unsafe_style_prompt_rejected(self, session, collected_car):
        """Obscene style_prompt must be rejected 400 by the OpenAI safety layer
        BEFORE dispatching the paid draw (no background task should start)."""
        r = session.post(
            f"{BASE_URL}/api/garage/{collected_car}/sprite?regenerate=true",
            json={"style_prompt": UNSAFE_NSFW},
        )
        assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text}"


# --------------------------------------------------------------------------- #
# Regression: existing manual-capture moderation still active                 #
# --------------------------------------------------------------------------- #
_PIXEL_B64 = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class TestManualCaptureRegression:
    def test_manual_capture_unsafe_make_rejected(self, session):
        """POST /api/capture/manual — unsafe make still rejected (regression)."""
        r = session.post(
            f"{BASE_URL}/api/capture/manual",
            json={
                "make": UNSAFE_NSFW,
                "model": "Supra",
                "vehicle_type": "Car",
                "color": "Red",
                "year": "2020",
                "image_base64": _PIXEL_B64,
            },
        )
        assert r.status_code == 400, r.text
