"""Backend tests: verify 'trim' and 'vehicle_blurb' are surfaced correctly.
Covers:
 - Demo recognize endpoint returns {trim:'GT', vehicle_blurb:<paragraph>}
 - GET /api/garage tolerates records with/without trim (CarRecord schema)
"""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')


@pytest.fixture
def demo_client():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/demo")
    assert r.status_code == 200, f"demo auth failed: {r.status_code} {r.text}"
    return s


# --- Demo recognize endpoint (guest-friendly, no AI call) ---
class TestDemoRecognize:
    def test_demo_recognize_returns_trim_and_blurb(self, demo_client):
        # Router mounted at /api (scan router has no prefix) -> /api/demo/recognize
        r = demo_client.get(f"{BASE_URL}/api/demo/recognize")
        assert r.status_code == 200, r.text
        data = r.json()
        # trim
        assert data.get("trim") == "GT", f"expected trim='GT', got {data.get('trim')!r}"
        # vehicle_blurb
        blurb = data.get("vehicle_blurb")
        assert isinstance(blurb, str) and len(blurb) > 30, f"blurb too short: {blurb!r}"


# --- Garage schema tolerates optional trim ---
class TestGarageTrim:
    def test_garage_list_ok(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/garage")
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        for rec in data:
            trim_val = rec.get("trim", None)
            assert trim_val is None or isinstance(trim_val, str), f"bad trim type: {trim_val!r}"
