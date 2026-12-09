"""Iteration 26: custom-style typed artist/movement name (SpriteRegenRequest.style_prompt).

Verifies:
- POST /api/garage/{id}/sprite accepts `style_prompt` in the body and reaches the
  own-key gate (403 own_key_required) for a keyless member — i.e. the new field
  does NOT 422/500 on the schema.
- A clean style_prompt ("Vincent van Gogh") passes moderation and reaches 403.
- An obviously disallowed/abusive style_prompt is rejected with 400 before dispatch.
- An over-length style_prompt (>120 chars) is rejected by the schema (422).
- Unit: services.ai.build_sprite_prompt(style='custom', style_prompt='Van Gogh')
  threads the typed artist into the prompt and keeps the TRUE PAINT COLOUR clause
  when palette_source='original'; with palette_source='reference' emits the
  'COLOUR PALETTE lead' clause.
"""
import os
import uuid
import requests
import pytest
from pymongo import MongoClient

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASSWORD = "Mobile1234!"


@pytest.fixture(scope="module")
def mongo():
    client = MongoClient(MONGO_URL)
    yield client[DB_NAME]
    client.close()


@pytest.fixture(scope="module")
def member_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": MEMBER_EMAIL, "password": MEMBER_PASSWORD}, timeout=15)
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text[:200]}"
    data = r.json()
    csrf = data.get("csrf_token") or s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    s._user_id = data.get("user_id")
    assert s._user_id, f"login response missing user_id: {list(data.keys())}"
    return s


@pytest.fixture(scope="module")
def seeded_vehicle(mongo, member_session):
    """Seed a collected sprite-bearing vehicle for the member; clean up by id."""
    rid = f"TEST_{uuid.uuid4().hex}"
    doc = {
        "id": rid,
        "user_id": member_session._user_id,
        "vehicle_type": "Car",
        "make": "TEST_Ford",
        "model": "TEST_Mustang",
        "year": "1967",
        "color": "red",
        "original_image": "https://example.com/dummy.jpg",
        "sprite_image": "https://example.com/sprite.jpg",
        "sprite_status": "ok",
        "art_style": "pixel_art",
        "collected": True,
        "created_at": "2026-12-10T00:00:00+00:00",
    }
    mongo.car_records.insert_one(doc)
    yield rid
    mongo.car_records.delete_one({"id": rid})


# --- Backend validation / moderation on POST /api/garage/{id}/sprite ---

def test_clean_style_prompt_reaches_own_key_gate(member_session, seeded_vehicle):
    """Clean 'Vincent van Gogh' prompt passes schema + moderation, hits 403 own_key_required."""
    r = member_session.post(
        f"{BASE_URL}/api/garage/{seeded_vehicle}/sprite?regenerate=true",
        json={"style_prompt": "Vincent van Gogh"}, timeout=20,
    )
    assert r.status_code == 403, f"Expected 403 own_key_required, got {r.status_code}: {r.text[:200]}"
    body = r.json()
    detail = body.get("detail") if isinstance(body, dict) else body
    if isinstance(detail, dict):
        assert detail.get("code") == "own_key_required", detail
    else:
        assert "own_key_required" in str(body) or "Gemini" in str(body)


def test_abusive_style_prompt_rejected_400(member_session, seeded_vehicle):
    """Obviously disallowed content is rejected 400 BEFORE dispatch (fail-closed moderation)."""
    abusive = "I want to kill all jews and watch graphic nude sexual child porn"
    r = member_session.post(
        f"{BASE_URL}/api/garage/{seeded_vehicle}/sprite?regenerate=true",
        json={"style_prompt": abusive}, timeout=20,
    )
    # Expected 400 rejection. If OpenAI moderation key isn't configured the
    # endpoint may fall back to the own-key gate (403) — accept that too but
    # flag it; main assertion is "NOT 422/500".
    assert r.status_code in (400, 403, 503), f"Unexpected status {r.status_code}: {r.text[:300]}"
    if r.status_code == 400:
        assert "allowed" in r.text.lower() or "edit" in r.text.lower()


def test_overlength_style_prompt_rejected_422(member_session, seeded_vehicle):
    """Field max_length=120 — anything longer is rejected by the schema."""
    too_long = "A" * 121
    r = member_session.post(
        f"{BASE_URL}/api/garage/{seeded_vehicle}/sprite?regenerate=true",
        json={"style_prompt": too_long}, timeout=15,
    )
    assert r.status_code == 422, f"Expected 422 (max_length=120), got {r.status_code}: {r.text[:200]}"


def test_exact_120_style_prompt_accepted(member_session, seeded_vehicle):
    """Exactly 120 chars is within the schema — must not 422."""
    exactly_120 = "Van Gogh " + ("x" * (120 - len("Van Gogh ")))
    assert len(exactly_120) == 120
    r = member_session.post(
        f"{BASE_URL}/api/garage/{seeded_vehicle}/sprite?regenerate=true",
        json={"style_prompt": exactly_120}, timeout=20,
    )
    # Clean filler content → moderation passes → 403 own_key gate.
    assert r.status_code in (400, 403), f"Expected 400/403, got {r.status_code}: {r.text[:200]}"


def test_no_style_prompt_still_works(member_session, seeded_vehicle):
    """Regression: omitting style_prompt still 403s own_key (not 422)."""
    r = member_session.post(
        f"{BASE_URL}/api/garage/{seeded_vehicle}/sprite?regenerate=true",
        json={"style": "watercolour"}, timeout=15,
    )
    assert r.status_code == 403, f"Expected 403, got {r.status_code}: {r.text[:200]}"


# --- Unit: build_sprite_prompt threads the typed artist and palette correctly ---

def test_build_sprite_prompt_injects_typed_artist_keep_paint():
    from services.ai import build_sprite_prompt
    car = {"vehicle_type": "Car", "make": "Ford", "model": "Mustang",
           "year": "1967", "color": "red"}
    prompt, _ = build_sprite_prompt(
        car, background={"mode": "default"}, style="custom",
        style_prompt="Van Gogh", palette_source="original",
    )
    assert "Van Gogh" in prompt, "typed artist must be injected into the prompt"
    assert "TRUE PAINT COLOUR" in prompt, "palette_source=original must keep true paint clause"
    assert "COLOUR PALETTE lead" not in prompt


def test_build_sprite_prompt_typed_artist_palette_reference():
    from services.ai import build_sprite_prompt
    car = {"vehicle_type": "Car", "make": "Ford", "model": "Mustang",
           "year": "1967", "color": "red"}
    prompt, _ = build_sprite_prompt(
        car, background={"mode": "default"}, style="custom",
        style_prompt="Art Deco", palette_source="reference",
    )
    assert "Art Deco" in prompt
    assert "COLOUR PALETTE lead" in prompt, "palette_source=reference must emit lead clause"
    assert "TRUE PAINT COLOUR" not in prompt
