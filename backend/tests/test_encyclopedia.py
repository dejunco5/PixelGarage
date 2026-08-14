"""Backend tests for the Vehicle Encyclopedia (routes/encyclopedia.py).

Hits the live running server via `requests` — every endpoint is a guest/
public read (no auth required to browse/search), except that representative
images are scoped to the viewer's own scanned vehicles, so the image tests
use the shared `demo_client` fixture (conftest.py) for a real signed-in
session. Seeds db.vehicle_info / db.car_records directly via Motor, same
convention as conftest.py's _seed_car_record and test_news.py's
_seed_news_sources.

IMPORTANT: db.vehicle_info already holds real data from actual dev-session
scans (not a throwaway collection like news_sources was pre-launch) — every
seeded doc here uses a QA-namespaced make/key so cleanup only ever removes
exactly what this file inserted, never touching real entries.
"""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone, timedelta

import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import MONGO_URL, DB_NAME  # noqa: E402

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


def _run(coro):
    return asyncio.run(coro)


async def _seed_vehicle_info(docs: list):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        await c[DB_NAME].vehicle_info.insert_many(docs)
    finally:
        c.close()


async def _seed_car_record_image(make: str, model: str, sprite_image: str, user_id: str, created_at=None):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        await c[DB_NAME].car_records.insert_one({
            "id": str(uuid.uuid4()), "user_id": user_id, "make": make, "model": model,
            "vehicle_type": "Car", "color": "Blue", "owned": True, "collected": True,
            "sprite_image": sprite_image,
            "created_at": (created_at or datetime.now(timezone.utc)).isoformat(),
        })
    finally:
        c.close()


async def _cleanup(keys: list, makes: list, user_id: str = None):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        d = c[DB_NAME]
        if keys:
            await d.vehicle_info.delete_many({"key": {"$in": keys}})
        if makes and user_id:
            await d.car_records.delete_many({"make": {"$in": makes}, "user_id": user_id})
    finally:
        c.close()


def _mk_entry(make, model, vehicle_type="Car", trim_key="", gen_key="", created_at=None, fun_facts=None):
    key = f"qa|{make.lower()}|{model.lower()}|{trim_key}|{gen_key}|{uuid.uuid4().hex[:6]}"
    return {
        "key": key,
        "make_model_key": f"{make}|{model}".lower(),
        "trim_key": trim_key, "gen_key": gen_key,
        "year_range": "2020-2024", "generation": gen_key, "year_start": 2020, "year_end": 2024,
        "make": make, "model": model, "vehicle_type": vehicle_type,
        "specs": [{"label": "Horsepower", "value": "300 hp"}],
        "summary": f"A QA test summary for {make} {model}.",
        "fun_facts": fun_facts or [f"QA fun fact about the {make} {model}."],
        "created_at": (created_at or datetime.now(timezone.utc)).isoformat(),
    }


@pytest.fixture()
def qa_make():
    return f"QAMake{uuid.uuid4().hex[:8]}"


class TestEncyclopediaList:
    def test_list_includes_seeded_entry_and_search_matches_substring(self, qa_make):
        entry = _mk_entry(qa_make, "Testmobile")
        _run(_seed_vehicle_info([entry]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia", params={"q": qa_make[:6].lower()}, timeout=15)
            assert r.status_code == 200, r.text
            makes = {d["make"] for d in r.json()}
            assert qa_make in makes
        finally:
            _run(_cleanup([entry["key"]], [qa_make]))

    def test_type_filter(self, qa_make):
        car = _mk_entry(qa_make, "CarModel", vehicle_type="Car")
        truck = _mk_entry(qa_make, "TruckModel", vehicle_type="Truck")
        _run(_seed_vehicle_info([car, truck]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia", params={"q": qa_make, "type": "Truck"}, timeout=15)
            assert r.status_code == 200, r.text
            models = {d["model"] for d in r.json()}
            assert models == {"TruckModel"}
        finally:
            _run(_cleanup([car["key"], truck["key"]], [qa_make]))

    def test_make_filter(self, qa_make):
        other_make = f"QAOther{uuid.uuid4().hex[:8]}"
        mine = _mk_entry(qa_make, "SharedModel")
        other = _mk_entry(other_make, "SharedModel")
        _run(_seed_vehicle_info([mine, other]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia", params={"make": qa_make}, timeout=15)
            assert r.status_code == 200, r.text
            makes = {d["make"] for d in r.json()}
            assert makes == {qa_make}
        finally:
            _run(_cleanup([mine["key"], other["key"]], [qa_make, other_make]))

    def test_sort_name_vs_newest(self, qa_make):
        older = _mk_entry(qa_make, "AAAOlder", created_at=datetime.now(timezone.utc) - timedelta(days=2))
        newer = _mk_entry(qa_make, "ZZZNewer", created_at=datetime.now(timezone.utc))
        _run(_seed_vehicle_info([older, newer]))
        try:
            r_name = requests.get(f"{BASE_URL}/api/encyclopedia", params={"q": qa_make, "sort": "name"}, timeout=15)
            models_by_name = [d["model"] for d in r_name.json()]
            assert models_by_name.index("AAAOlder") < models_by_name.index("ZZZNewer")

            r_new = requests.get(f"{BASE_URL}/api/encyclopedia", params={"q": qa_make, "sort": "newest"}, timeout=15)
            models_by_new = [d["model"] for d in r_new.json()]
            assert models_by_new.index("ZZZNewer") < models_by_new.index("AAAOlder")
        finally:
            _run(_cleanup([older["key"], newer["key"]], [qa_make]))

    def test_limit_is_clamped(self, qa_make):
        r = requests.get(f"{BASE_URL}/api/encyclopedia", params={"limit": 500}, timeout=15)
        assert r.status_code == 200, r.text
        assert len(r.json()) <= 50


class TestEncyclopediaDetail:
    def test_detail_matches_list_entry(self, qa_make):
        entry = _mk_entry(qa_make, "DetailModel", fun_facts=["First fact.", "Second fact."])
        _run(_seed_vehicle_info([entry]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia/{entry['key']}", timeout=15)
            assert r.status_code == 200, r.text
            doc = r.json()
            assert doc["make"] == qa_make
            assert doc["summary"] == entry["summary"]
            assert doc["fun_facts"] == entry["fun_facts"]
        finally:
            _run(_cleanup([entry["key"]], [qa_make]))

    def test_unknown_key_404s(self):
        r = requests.get(f"{BASE_URL}/api/encyclopedia/does-not-exist-{uuid.uuid4().hex}", timeout=15)
        assert r.status_code == 404

    def test_trim_prefers_properly_cased_field_over_legacy_key(self, qa_make):
        entry = _mk_entry(qa_make, "TrimModel", trim_key="gt")
        entry["trim"] = "GT"  # what routes/vehicle.py now persists going forward
        _run(_seed_vehicle_info([entry]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia/{entry['key']}", timeout=15)
            assert r.status_code == 200, r.text
            assert r.json()["trim"] == "GT"
            assert "trim_key" not in r.json()
        finally:
            _run(_cleanup([entry["key"]], [qa_make]))

    def test_trim_falls_back_to_formatted_key_for_legacy_entries(self, qa_make):
        # No "trim" field at all — mirrors entries written before that field existed.
        entry = _mk_entry(qa_make, "LegacyTrimModel", trim_key="trd off-road")
        _run(_seed_vehicle_info([entry]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia/{entry['key']}", timeout=15)
            assert r.status_code == 200, r.text
            assert r.json()["trim"] == "Trd Off-Road"
        finally:
            _run(_cleanup([entry["key"]], [qa_make]))


class TestEncyclopediaCounts:
    def test_type_counts_reflects_seeded_data(self, qa_make):
        a = _mk_entry(qa_make, "TypeCountA", vehicle_type="Boat")
        b = _mk_entry(qa_make, "TypeCountB", vehicle_type="Boat")
        _run(_seed_vehicle_info([a, b]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia/type-counts", params={"q": qa_make}, timeout=15)
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["counts"].get("Boat") == 2
            assert body["total"] == 2
        finally:
            _run(_cleanup([a["key"], b["key"]], [qa_make]))

    def test_make_counts_reflects_seeded_data(self, qa_make):
        a = _mk_entry(qa_make, "MakeCountA")
        b = _mk_entry(qa_make, "MakeCountB")
        _run(_seed_vehicle_info([a, b]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia/make-counts", params={"q": qa_make}, timeout=15)
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["counts"].get(qa_make) == 2
        finally:
            _run(_cleanup([a["key"], b["key"]], [qa_make]))

    def test_suggest_matches_seeded_make(self, qa_make):
        entry = _mk_entry(qa_make, "SuggestModel")
        _run(_seed_vehicle_info([entry]))
        try:
            r = requests.get(f"{BASE_URL}/api/encyclopedia/suggest", params={"q": qa_make[:8]}, timeout=15)
            assert r.status_code == 200, r.text
            assert any(qa_make in s for s in r.json())
        finally:
            _run(_cleanup([entry["key"]], [qa_make]))


class TestEncyclopediaImages:
    """Sprites are personal — an entry's image must reflect whether THIS
    viewer has scanned a matching vehicle, never any other user's. Uses the
    shared, session-scoped demo_client fixture (conftest.py) for a real
    authenticated user_id rather than each test registering its own account,
    since the registration endpoint is rate-limited per-IP in this dev env."""

    def test_owning_user_sees_their_own_representative_image(self, qa_make, demo_client):
        entry = _mk_entry(qa_make, "ImagedModel")
        _run(_seed_vehicle_info([entry]))
        _run(_seed_car_record_image(qa_make, "ImagedModel", "data:image/png;base64,iVBORw0KGgo=", demo_client.user_id))
        try:
            r = demo_client.get(f"{BASE_URL}/api/encyclopedia/{entry['key']}", timeout=15)
            assert r.status_code == 200, r.text
            assert r.json()["image"] == "data:image/png;base64,iVBORw0KGgo="
        finally:
            _run(_cleanup([entry["key"]], [qa_make], demo_client.user_id))

    def test_guest_never_sees_another_users_image(self, qa_make, demo_client):
        entry = _mk_entry(qa_make, "OtherUsersModel")
        _run(_seed_vehicle_info([entry]))
        _run(_seed_car_record_image(qa_make, "OtherUsersModel", "data:image/png;base64,iVBORw0KGgo=", demo_client.user_id))
        try:
            # Plain unauthenticated request — same car_records data exists,
            # but it belongs to demo_client, not this (guest) viewer.
            r = requests.get(f"{BASE_URL}/api/encyclopedia/{entry['key']}", timeout=15)
            assert r.status_code == 200, r.text
            assert r.json()["image"] is None
        finally:
            _run(_cleanup([entry["key"]], [qa_make], demo_client.user_id))

    def test_image_is_none_when_no_matching_car_record(self, qa_make, demo_client):
        entry = _mk_entry(qa_make, "UnimagedModel")
        _run(_seed_vehicle_info([entry]))
        try:
            r = demo_client.get(f"{BASE_URL}/api/encyclopedia/{entry['key']}", timeout=15)
            assert r.status_code == 200, r.text
            assert r.json()["image"] is None
        finally:
            _run(_cleanup([entry["key"]], [qa_make]))


class TestEncyclopediaSmoke:
    def test_public_read_no_auth_required(self):
        # Plain requests.get with no session/cookies at all — confirms guest/
        # public readability end-to-end, not just via a mocked optional_user.
        for path in ("/api/encyclopedia", "/api/encyclopedia/type-counts", "/api/encyclopedia/make-counts"):
            r = requests.get(f"{BASE_URL}{path}", timeout=15)
            assert r.status_code == 200, f"{path}: {r.status_code} {r.text}"
