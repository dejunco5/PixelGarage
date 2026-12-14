import uuid
"""Iteration 80 — /api/vehicle-info trim & generation aware caching.

Validates:
- POST /api/vehicle-info accepts the new optional fields (trim, generation,
  year_range) alongside make/model/year/vehicle_type.
- Response shape includes specs, summary, fun_facts, year_range, generation,
  from_cache.
- Cache is trim-aware AND generation-aware: same make/model/year with a
  different trim/generation produces DISTINCT cache entries. Repeating the
  same key returns from_cache: true.

These tests hit live Gemini (small number of calls) so are kept minimal.
"""
import pytest

from conftest import give_gemini_key


def _post_info(client, base_url, **payload):
    r = client.post(f"{base_url}/api/vehicle-info", json=payload, timeout=120)
    assert r.status_code == 200, f"unexpected {r.status_code}: {r.text[:400]}"
    return r.json()


def _assert_shape(data):
    assert isinstance(data, dict)
    for key in ("specs", "summary", "fun_facts", "year_range", "generation", "from_cache"):
        assert key in data, f"missing key {key} in {list(data.keys())}"
    assert isinstance(data["specs"], list)
    assert isinstance(data["fun_facts"], list)
    assert isinstance(data["from_cache"], bool)


@pytest.fixture(scope="module", autouse=True)
def _own_key(demo_client):
    give_gemini_key(demo_client)  # generating specs needs the member's own key (BYOK)


class TestVehicleInfoTrimGen:
    def test_accepts_new_optional_fields_and_returns_shape(self, demo_client, base_url):
        # Use an unusual pairing to avoid pre-existing cache collisions.
        data = _post_info(
            demo_client, base_url,
            make="Ford", model="Mustang", year="2016", vehicle_type="Car",
            trim="GT", generation="S550", year_range="2015-2023",
        )
        _assert_shape(data)
        # Specs must not include a generic Body Style / Body type tile (prompt
        # was updated to drop it — recognized body_type is now authoritative).
        labels = {str(s.get("label", "")).strip().lower() for s in data["specs"]}
        assert not (labels & {"body style", "body type", "bodystyle"}), (
            f"encyclopedia specs must not include generic body style; got {labels}"
        )

    def test_repeat_same_key_hits_cache(self, demo_client, base_url):
        payload = dict(
            make="Ford", model="Mustang", year="2016", vehicle_type="Car",
            trim="GT", generation="S550", year_range="2015-2023",
        )
        first = _post_info(demo_client, base_url, **payload)
        _assert_shape(first)
        second = _post_info(demo_client, base_url, **payload)
        _assert_shape(second)
        # After the first call the entry is cached; second call must be a hit.
        assert second["from_cache"] is True, (
            f"expected from_cache=True on repeat, got {second['from_cache']}"
        )

    def test_distinct_trim_produces_distinct_cache_entries(self, demo_client, base_url):
        # Prime GT (may or may not already be cached from prior tests — that's fine).
        _post_info(
            demo_client, base_url,
            make="Ford", model="Mustang", year="2016", vehicle_type="Car",
            trim="GT", generation="S550", year_range="2015-2023",
        )
        # EcoBoost trim for the SAME make/model/year/gen/range must be a MISS.
        ecoboost = _post_info(
            demo_client, base_url,
            make="Ford", model="Mustang", year="2016", vehicle_type="Car",
            trim="EcoBoost", generation="S550", year_range="2015-2023",
        )
        _assert_shape(ecoboost)
        assert ecoboost["from_cache"] is False, (
            "different trim must be a fresh (uncached) entry"
        )
        # And repeating EcoBoost is now cached.
        ecoboost2 = _post_info(
            demo_client, base_url,
            make="Ford", model="Mustang", year="2016", vehicle_type="Car",
            trim="EcoBoost", generation="S550", year_range="2015-2023",
        )
        assert ecoboost2["from_cache"] is True

    def test_distinct_generation_produces_distinct_cache_entries(self, demo_client, base_url):
        # A different generation with the same make/model must also miss cache
        # (using an old Mustang generation that fits its own year range).
        older = _post_info(
            demo_client, base_url,
            make="Ford", model="Mustang", year="1967", vehicle_type="Car",
            trim="", generation="1st generation", year_range="1965-1973",
        )
        _assert_shape(older)
        assert older["from_cache"] is False, (
            "different generation/year_range must be a fresh cache entry"
        )

    def test_signed_out_never_generates(self, api, base_url):
        # Signed-out visitors read cached entries only (2026-12-14); an uncached
        # vehicle returns the locked shape, never an AI call.
        r = api.post(
            f"{base_url}/api/vehicle-info",
            json={"make": "Ford", "model": f"Uncached{uuid.uuid4().hex[:6]}", "year": "2016"},
            timeout=30,
        )
        assert r.status_code == 200, r.text
        assert r.json().get("guest_locked") is True and r.json()["specs"] == []
