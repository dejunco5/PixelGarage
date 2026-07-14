"""Backend tests for PixelGarage (post-credit-topup, post-downscale).

Verifies:
- /api/recognize happy path returns 200 with make/model (non-Unknown) and non-null sprite_image
- Downscaled LLM input still preserves make/model detection quality
- No-car image returns Unknown with sprite_image=None
- Invalid base64 -> 400, missing field -> 422
- /api/history CRUD (list, get, get-404, delete, delete-404)
- New record persists in /api/history after successful /api/recognize
- MongoDB _id excluded from all responses
"""
import pytest


# ---- Health ----
def test_root(api, base_url):
    r = api.get(f"{base_url}/api/")
    assert r.status_code == 200
    data = r.json()
    assert "message" in data
    assert isinstance(data["message"], str)


# ---- /api/recognize input validation ----
def test_recognize_invalid_base64_returns_400(api, base_url):
    r = api.post(f"{base_url}/api/recognize", json={"image_base64": "!!!not-base64!!!"})
    assert r.status_code == 400, r.text
    body = r.json()
    assert "detail" in body
    assert "invalid" in body["detail"].lower()


def test_recognize_missing_field_returns_422(api, base_url):
    r = api.post(f"{base_url}/api/recognize", json={})
    assert r.status_code == 422


# ---- Happy path: real car image ----
@pytest.fixture(scope="session")
def recognized_car(api, base_url, car_image_b64):
    """Session-scoped: run POST /api/recognize once; reuse result across tests."""
    r = api.post(
        f"{base_url}/api/recognize",
        json={"image_base64": car_image_b64},
        timeout=180,
    )
    assert r.status_code == 200, (
        f"Expected 200 (credits topped up); got {r.status_code}: {r.text[:500]}"
    )
    return r.json()


def test_recognize_returns_expected_shape(recognized_car):
    data = recognized_car
    for key in ("id", "make", "model", "year", "color", "body_type",
                "confidence", "description", "original_image",
                "sprite_image", "created_at"):
        assert key in data, f"missing key: {key}"
    assert isinstance(data["id"], str) and len(data["id"]) > 0


def test_recognize_makes_meaningful_detection(recognized_car):
    """Real car photo (Porsche) must yield non-Unknown make/model even after 512px downscale."""
    data = recognized_car
    make = str(data["make"]).strip().lower()
    model = str(data["model"]).strip().lower()
    assert make and make != "unknown", f"make should not be Unknown: {data['make']}"
    assert model and model != "unknown", f"model should not be Unknown: {data['model']}"


def test_recognize_original_image_is_data_url(recognized_car):
    orig = recognized_car["original_image"]
    assert isinstance(orig, str) and orig.startswith("data:image/"), \
        "original_image must be a data URL"
    assert "base64," in orig


def test_recognize_sprite_image_is_present_non_null(recognized_car):
    """Sprite must be generated for a recognized (non-Unknown) car."""
    sprite = recognized_car["sprite_image"]
    assert sprite is not None, "sprite_image should not be None for a recognized car"
    assert isinstance(sprite, str) and sprite.startswith("data:image/"), \
        f"sprite_image must be a data URL, got: {str(sprite)[:60]}"


# ---- /api/history ----
def test_history_list_returns_200_and_list(api, base_url):
    r = api.get(f"{base_url}/api/history")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list)
    for item in body[:5]:
        assert "id" in item
        assert "created_at" in item
        assert "_id" not in item, "MongoDB _id must be excluded from responses"


def test_new_record_appears_in_history(api, base_url, recognized_car):
    r = api.get(f"{base_url}/api/history")
    assert r.status_code == 200
    items = r.json()
    ids = [it["id"] for it in items]
    assert recognized_car["id"] in ids, "newly recognized record should appear in history"
    # Confirm sort desc by created_at (first record is newest)
    if len(items) >= 2:
        assert items[0]["created_at"] >= items[-1]["created_at"]


def test_history_get_by_id_returns_record(api, base_url, recognized_car):
    rid = recognized_car["id"]
    r = api.get(f"{base_url}/api/history/{rid}")
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == rid
    assert data["make"] == recognized_car["make"]
    assert "_id" not in data


def test_history_get_by_unknown_id_returns_404(api, base_url):
    r = api.get(f"{base_url}/api/history/nonexistent-id-xyz-123")
    assert r.status_code == 404
    assert "detail" in r.json()


# ---- No car scenario ----
def test_recognize_no_car_returns_unknown_and_null_sprite(api, base_url, noise_image_b64):
    r = api.post(
        f"{base_url}/api/recognize",
        json={"image_base64": noise_image_b64},
        timeout=180,
    )
    assert r.status_code == 200, f"Expected 200 for no-car image; got {r.status_code}: {r.text[:300]}"
    data = r.json()
    assert str(data["make"]).lower() == "unknown", f"make should be Unknown for no-car image: {data['make']}"
    assert data["sprite_image"] is None, "sprite_image must be None when no car detected"


# ---- DELETE ----
def test_history_delete_unknown_id_returns_404(api, base_url):
    r = api.delete(f"{base_url}/api/history/does-not-exist-xyz-abc")
    assert r.status_code == 404
    assert "detail" in r.json()


def test_history_delete_success_removes_record(api, base_url, car_image_b64):
    """Create -> Delete -> verify 404 on subsequent GET."""
    # Create a fresh record so we don't delete the session-scoped one used by other tests
    r = api.post(f"{base_url}/api/recognize", json={"image_base64": car_image_b64}, timeout=180)
    assert r.status_code == 200, r.text[:300]
    rid = r.json()["id"]

    d = api.delete(f"{base_url}/api/history/{rid}")
    assert d.status_code == 200
    body = d.json()
    assert body.get("deleted") is True

    g = api.get(f"{base_url}/api/history/{rid}")
    assert g.status_code == 404
