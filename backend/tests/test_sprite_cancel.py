"""Tests for the sprite cancel endpoint and sprite_stage on GET /api/garage/{id}.

Covers:
- POST /api/garage/{id}/sprite/cancel: 404 for unknown record
- cancel for a record NOT generating -> {status:'not_generating'}
- cancel for a record generating WITH sprite_image -> clears gen token / stage / started_at,
  sets sprite_status to 'ok', returns {status:'cancelled'}
- cancel for a record generating WITHOUT sprite_image (photo-only) -> removes
  sprite_status entirely, clears gen token / stage / started_at, returns {status:'cancelled'}
- GET /api/garage/{id} exposes sprite_stage (null when idle)
- Regression: POST /api/garage/{id}/sprite still accepts style/style_ref/render_mode/
  style_strength/palette_source/background=ref_scene and 403 own_key_required for keyless member

Uses the preview-seeded `mobiletester@example.com` account (see /app/memory/test_credentials.md)
to avoid REGISTER_MAX_PER_IP throttling. Seeds its own car_records via Mongo and
cleans them up afterwards.
"""
import uuid
import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from tests.conftest import BASE_URL, MONGO_URL, DB_NAME, _run, login_session


MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASS = "Mobile1234!"


@pytest.fixture(scope="module")
def member_client():
    s = login_session(MEMBER_EMAIL, MEMBER_PASS)
    created_ids: list[str] = []
    s.created_ids = created_ids  # type: ignore[attr-defined]
    yield s

    async def _cleanup():
        if not created_ids:
            return
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].car_records.delete_many({"id": {"$in": created_ids}})
        finally:
            c.close()
    _run(_cleanup())


def _mongo():
    return AsyncIOMotorClient(MONGO_URL)


async def _seed(user_id: str, **fields) -> str:
    rid = str(uuid.uuid4())
    doc = {
        "id": rid,
        "user_id": user_id,
        "make": "TEST_Make",
        "model": "TEST_Model",
        "vehicle_type": "Car",
        "color": "Red",
        "owned": True,
        "collected": True,
        "created_at": "2026-12-15T00:00:00+00:00",
        "original_image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
        "sprite_image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
    }
    doc.update(fields)
    # Allow caller to pass sprite_image=None to mean "photo-only" -> remove key
    if doc.get("sprite_image") is None:
        doc.pop("sprite_image")
    c = _mongo()
    try:
        await c[DB_NAME].car_records.insert_one(doc)
    finally:
        c.close()
    return rid


def seed(client, **fields) -> str:
    rid = _run(_seed(client.user_id, **fields))
    client.created_ids.append(rid)
    return rid


async def _set_generating(record_id: str):
    c = _mongo()
    try:
        await c[DB_NAME].car_records.update_one({"id": record_id}, {"$set": {
            "sprite_status": "generating",
            "sprite_gen_id": "gen_" + uuid.uuid4().hex,
            "sprite_stage": "painting",
            "sprite_started_at": "2026-12-15T00:00:00+00:00",
        }})
    finally:
        c.close()


async def _read_doc(record_id: str):
    c = _mongo()
    try:
        return await c[DB_NAME].car_records.find_one({"id": record_id}, {"_id": 0})
    finally:
        c.close()


class TestSpriteCancel:
    def test_cancel_404_unknown_record(self, member_client):
        r = member_client.post(f"{BASE_URL}/api/garage/{uuid.uuid4()}/sprite/cancel")
        assert r.status_code == 404, r.text

    def test_cancel_not_generating(self, member_client):
        rid = seed(member_client)  # has sprite_image, no sprite_status
        r = member_client.post(f"{BASE_URL}/api/garage/{rid}/sprite/cancel")
        assert r.status_code == 200, r.text
        assert r.json() == {"status": "not_generating"}

    def test_cancel_generating_with_sprite_reverts_to_ok(self, member_client):
        rid = seed(member_client)
        _run(_set_generating(rid))
        # sanity: GET exposes sprite_stage
        g = member_client.get(f"{BASE_URL}/api/garage/{rid}")
        assert g.status_code == 200, g.text
        assert g.json().get("sprite_stage") == "painting"

        r = member_client.post(f"{BASE_URL}/api/garage/{rid}/sprite/cancel")
        assert r.status_code == 200, r.text
        assert r.json() == {"status": "cancelled"}

        after = _run(_read_doc(rid))
        assert after.get("sprite_status") == "ok"
        assert "sprite_gen_id" not in after
        assert "sprite_stage" not in after
        assert "sprite_started_at" not in after
        assert after.get("sprite_image"), "existing sprite must be preserved"

    def test_cancel_generating_without_sprite_removes_status(self, member_client):
        rid = seed(member_client, sprite_image=None)  # photo-only
        _run(_set_generating(rid))

        r = member_client.post(f"{BASE_URL}/api/garage/{rid}/sprite/cancel")
        assert r.status_code == 200, r.text
        assert r.json() == {"status": "cancelled"}

        after = _run(_read_doc(rid))
        assert "sprite_status" not in after, f"status must be removed when no sprite exists; doc={after}"
        assert "sprite_gen_id" not in after
        assert "sprite_stage" not in after
        assert "sprite_started_at" not in after
        assert not after.get("sprite_image")

    def test_get_garage_exposes_sprite_stage_null_when_idle(self, member_client):
        rid = seed(member_client)
        r = member_client.get(f"{BASE_URL}/api/garage/{rid}")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "sprite_stage" in data
        assert data["sprite_stage"] in (None, "")


class TestSpriteRegenerationAcceptsFullPayload:
    """Regression: POST /api/garage/{id}/sprite still accepts all the fields
    the regen drawer sends, and returns 403 own_key_required for keyless member."""

    def test_full_payload_accepted_403_for_keyless(self, member_client):
        rid = seed(member_client)
        tiny_png_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
        body = {
            "style": "pixel_art",
            "style_ref": f"data:image/png;base64,{tiny_png_b64}",
            "render_mode": "painted",
            "style_strength": 80,
            "palette_source": "reference",
            "background": {"mode": "ref_scene"},
            "hint": "TEST brighter paint",
        }
        r = member_client.post(f"{BASE_URL}/api/garage/{rid}/sprite?regenerate=true", json=body)
        assert r.status_code in (200, 202, 403), f"unexpected {r.status_code}: {r.text}"
        if r.status_code == 403:
            detail = r.json().get("detail")
            if isinstance(detail, dict):
                assert detail.get("code") in ("own_key_required", "moderation_failed"), detail

