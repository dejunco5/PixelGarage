"""Backend tests for PixelGarage bug-fix verification.

Context: EMERGENT_LLM_KEY budget is EXCEEDED. These tests verify the graceful
error handling fix (HTTP 402 with a clear top-up message) instead of a 500 crash.
Happy-path 200 recognition is NOT expected until credits are topped up.
"""
import pytest


# ---- Health ----
def test_root(api, base_url):
    r = api.get(f"{base_url}/api/")
    assert r.status_code == 200
    data = r.json()
    assert "message" in data
    assert isinstance(data["message"], str)


# ---- /api/recognize input validation (must happen BEFORE the LLM call) ----
def test_recognize_invalid_base64_returns_400(api, base_url):
    r = api.post(f"{base_url}/api/recognize", json={"image_base64": "!!!not-base64!!!"})
    assert r.status_code == 400, r.text
    body = r.json()
    assert "detail" in body
    assert "Invalid image" in body["detail"] or "invalid" in body["detail"].lower()


def test_recognize_missing_field_returns_422(api, base_url):
    r = api.post(f"{base_url}/api/recognize", json={})
    assert r.status_code == 422


# ---- /api/recognize graceful budget-exceeded handling (main bug-fix check) ----
def test_recognize_valid_car_returns_402_when_budget_exceeded(api, base_url, car_image_b64):
    """With a real base64-encoded car photo the LLM call is attempted but the
    Universal Key budget is exhausted. The endpoint must respond with 402 and a
    friendly, actionable message (mentioning credits / Universal Key top-up),
    NOT a generic 500. If credits get topped up, 200 would also be acceptable.
    """
    r = api.post(
        f"{base_url}/api/recognize",
        json={"image_base64": car_image_b64},
        timeout=180,
    )
    # Accept 200 (credits topped up) OR 402 (expected budget-exhausted graceful handling)
    assert r.status_code in (200, 402), (
        f"Expected 402 (budget exhausted) or 200 (topped up); got {r.status_code}: {r.text[:500]}"
    )
    if r.status_code == 402:
        body = r.json()
        assert "detail" in body
        detail = body["detail"].lower()
        # Message must be user-friendly and mention credits / top up / universal key
        assert any(kw in detail for kw in ("credit", "top up", "universal key", "budget")), (
            f"402 detail message not user-friendly: {body['detail']}"
        )
    else:
        # If credits were topped up, sanity-check the happy-path shape
        data = r.json()
        for key in ("id", "make", "model", "original_image", "created_at"):
            assert key in data, f"missing {key}"


# ---- /api/history read access still works ----
def test_history_list_returns_200_and_list(api, base_url):
    r = api.get(f"{base_url}/api/history")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list)
    # Any previously stored records should have the expected shape
    for item in body[:5]:
        assert "id" in item
        assert "created_at" in item
        assert "_id" not in item, "MongoDB _id must be excluded from responses"


def test_history_get_by_unknown_id_returns_404(api, base_url):
    r = api.get(f"{base_url}/api/history/nonexistent-id-xyz-123")
    assert r.status_code == 404
    assert "detail" in r.json()


# ---- DELETE ----
def test_history_delete_unknown_id_returns_404(api, base_url):
    r = api.delete(f"{base_url}/api/history/does-not-exist-xyz-abc")
    assert r.status_code == 404
    assert "detail" in r.json()
