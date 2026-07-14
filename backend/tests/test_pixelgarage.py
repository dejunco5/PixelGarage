"""Backend tests for PixelGarage: /api/recognize, /api/history, /api/history/{id}."""
import time
import pytest


# ---- Health ----
def test_root(api, base_url):
    r = api.get(f"{base_url}/api/")
    assert r.status_code == 200
    assert "message" in r.json()


# ---- /api/recognize errors ----
def test_recognize_invalid_base64(api, base_url):
    r = api.post(f"{base_url}/api/recognize", json={"image_base64": "!!!not-base64!!!"})
    assert r.status_code == 400, r.text


def test_recognize_missing_field(api, base_url):
    r = api.post(f"{base_url}/api/recognize", json={})
    assert r.status_code == 422


# ---- /api/recognize with real car ----
@pytest.fixture(scope="module")
def recognize_result(car_image_b64):
    import os, requests
    base = os.environ.get('REACT_APP_BACKEND_URL', 'https://pixelcar-detect.preview.emergentagent.com').rstrip('/')
    r = requests.post(f"{base}/api/recognize", json={"image_base64": car_image_b64}, timeout=180)
    return r


def test_recognize_car_status(recognize_result):
    assert recognize_result.status_code == 200, recognize_result.text


def test_recognize_car_payload(recognize_result):
    data = recognize_result.json()
    for key in ("id", "make", "model", "original_image", "created_at"):
        assert key in data, f"missing {key}"
    assert data["original_image"].startswith("data:image/")
    # For a real car photo, make should not be Unknown
    assert data["make"].lower() != "unknown", f"Expected car, got {data['make']} {data['model']}"
    # Sprite generated for a recognized car
    assert data.get("sprite_image"), "sprite_image missing for recognized car"
    assert data["sprite_image"].startswith("data:image/")


# ---- /api/recognize with non-car noise image ----
def test_recognize_no_car(api, base_url, noise_image_b64):
    r = api.post(f"{base_url}/api/recognize", json={"image_base64": noise_image_b64}, timeout=120)
    # It should return 200 with Unknown OR possibly 502 if model refuses.
    assert r.status_code in (200, 502), r.text
    if r.status_code == 200:
        data = r.json()
        assert data["make"].lower() == "unknown" or data["model"].lower() == "unknown"
        assert data.get("sprite_image") is None


# ---- /api/history ----
def test_history_list_contains_created(api, base_url, recognize_result):
    assert recognize_result.status_code == 200
    created_id = recognize_result.json()["id"]
    r = api.get(f"{base_url}/api/history")
    assert r.status_code == 200
    lst = r.json()
    assert isinstance(lst, list)
    ids = [x["id"] for x in lst]
    assert created_id in ids
    # Sorted by created_at desc
    ts = [x["created_at"] for x in lst]
    assert ts == sorted(ts, reverse=True)


def test_history_get_by_id(api, base_url, recognize_result):
    created_id = recognize_result.json()["id"]
    r = api.get(f"{base_url}/api/history/{created_id}")
    assert r.status_code == 200
    assert r.json()["id"] == created_id


def test_history_get_not_found(api, base_url):
    r = api.get(f"{base_url}/api/history/nonexistent-id-xyz-123")
    assert r.status_code == 404


# ---- DELETE ----
def test_history_delete(api, base_url, recognize_result):
    created_id = recognize_result.json()["id"]
    r = api.delete(f"{base_url}/api/history/{created_id}")
    assert r.status_code == 200
    assert r.json().get("deleted") is True
    # Verify gone
    r2 = api.get(f"{base_url}/api/history/{created_id}")
    assert r2.status_code == 404


def test_history_delete_not_found(api, base_url):
    r = api.delete(f"{base_url}/api/history/does-not-exist-xyz")
    assert r.status_code == 404
