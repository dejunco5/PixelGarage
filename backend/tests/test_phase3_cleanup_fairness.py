"""Phase 3 backend: legacy private-note store removed, notes live on the vehicle,
signed-out cached specs, estimated spec flags, Gemini timeout, Garage encyclopedia flag,
admin delete recomputes the OWNER's XP/badges."""
import asyncio
import json
import time
import uuid

import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

from tests.conftest import BASE_URL, MONGO_URL, DB_NAME
from tests.test_vehicle_comment_cleanup import _db_run, _seed_user, _seed_vehicle, _cleanup


@pytest.fixture()
def members():
    a, admin = _seed_user(), _seed_user(admin=True)
    yield a, admin
    _cleanup(a.user_id, admin.user_id)


def _plant_info(make, model, specs):
    key = f"{make}|{model}".lower()
    _db_run(lambda db: db.vehicle_info.insert_one({
        "key": f"{key}|0-9999|||", "make_model_key": key, "trim_key": "", "gen_key": "", "type_key": "",
        "year_start": 0, "year_end": 9999, "make": make, "model": model, "vehicle_type": "Car",
        "specs": specs, "summary": "Planted summary.", "fun_facts": ["Planted fact."], "qa_phase3": True}))
    return key


def _drop_info(key):
    _db_run(lambda db: db.vehicle_info.delete_many({"make_model_key": key, "qa_phase3": True}))


def test_legacy_note_endpoint_gone_and_note_on_record(members):
    a, _ = members
    vid = _seed_vehicle(a.user_id)
    assert a.get(f"{BASE_URL}/api/garage/{vid}/legacy-note").status_code in (404, 405)
    r = a.put(f"{BASE_URL}/api/garage/{vid}/notes", json={"notes": "Spotted at the harbour car meet"})
    assert r.status_code == 200, r.text
    rec = _db_run(lambda db: db.car_records.find_one({"id": vid}))
    assert rec["notes"] == "Spotted at the harbour car meet" and "legacy_note" not in rec
    names = _db_run(lambda db: db.list_collection_names())
    assert "vehicle_private_notes" not in names


def test_startup_drops_empty_private_note_store_only():
    import server

    async def go(seed):
        server.db = AsyncIOMotorClient(MONGO_URL)[DB_NAME]
        if seed:
            await server.db.vehicle_private_notes.insert_one({"record_id": "qa-p3", "user_id": "qa-p3", "notes": "x"})
        else:
            await server.db.create_collection("vehicle_private_notes")
        await server._drop_private_vehicle_notes()
        await server._drop_private_vehicle_notes()  # idempotent
        present = "vehicle_private_notes" in await server.db.list_collection_names()
        await server.db.vehicle_private_notes.drop()
        return present
    assert asyncio.run(go(False)) is False
    assert asyncio.run(go(True)) is True  # never drops a non-empty store


def test_signed_out_sees_cached_specs_with_estimated_flags():
    make, model = "QaP3Make", f"Cached{uuid.uuid4().hex[:6]}"
    key = _plant_info(make, model, [{"label": "Engine", "value": "2.0L I4"},
                                    {"label": "Top speed", "value": "140 mph", "estimated": True}])
    try:
        r = requests.post(f"{BASE_URL}/api/vehicle-info", json={"make": make, "model": model, "vehicle_type": "Car"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["from_cache"] is True and d["fun_facts"] == ["Planted fact."]
        assert d["specs"][0].get("estimated") is None and d["specs"][1]["estimated"] is True
        miss = requests.post(f"{BASE_URL}/api/vehicle-info", json={"make": make, "model": "Nope", "vehicle_type": "Car"})
        assert miss.status_code == 200 and miss.json().get("guest_locked") is True
    finally:
        _drop_info(key)


def test_parser_marks_estimated(monkeypatch):
    import services.ai as ai
    seen = {}

    async def fake_text(**kw):
        seen["timeout"] = kw.get("timeout")
        return json.dumps({"specs": [{"label": "Engine", "value": "V8", "estimated": False},
                                     {"label": "Price", "value": "$50k", "estimated": "true"},
                                     {"label": "Weight", "value": "1,500 kg"}],
                           "summary": "s", "fun_facts": ["f"], "year_range": "2020", "generation": ""})
    monkeypatch.setattr(ai, "generate_text", fake_text)
    out = asyncio.run(ai.generate_vehicle_info("Make", "Model", "2020", "Car", api_key="k"))
    flags = {s["label"]: s.get("estimated") for s in out["specs"]}
    assert flags == {"Engine": None, "Price": True, "Weight": None}
    assert seen["timeout"] and seen["timeout"] <= 30


def test_prompts_ask_for_estimated_flag(monkeypatch):
    import services.ai as ai
    prompts = []

    async def fake_text(**kw):
        prompts.append(kw["prompt"])
        return "{}"
    monkeypatch.setattr(ai, "generate_text", fake_text)
    for kind in ("", "toy", "fictional"):
        asyncio.run(ai.generate_vehicle_info("Make", "Model", "", "Car", api_key="k", kind=kind))
    assert len(prompts) == 3 and all("estimated" in p for p in prompts)


def test_gemini_call_times_out(monkeypatch):
    import services.gemini_client as gc

    class _Models:
        def generate_content(self, **kw):
            time.sleep(6)

    class _Client:
        models = _Models()
    monkeypatch.setattr(gc, "FAKE_AI", False)
    monkeypatch.setattr(gc, "_client_for", lambda key: _Client())

    async def go():
        t0 = time.monotonic()
        with pytest.raises(asyncio.TimeoutError):
            await gc.generate_text(model_google="m", system="", prompt="p", api_key="k", timeout=0.5)
        return time.monotonic() - t0
    assert asyncio.run(go()) < 4  # the request stops waiting; the stuck worker thread is abandoned


def test_garage_list_flags_encyclopedia(members):
    a, _ = members
    vid = _seed_vehicle(a.user_id)  # make "Test", model "Cleanup"
    key = _plant_info("Test", "Cleanup", [{"label": "Engine", "value": "x"}])
    try:
        items = a.get(f"{BASE_URL}/api/garage").json()
        mine = next(i for i in items if i["id"] == vid)
        assert mine["has_encyclopedia"] is True
    finally:
        _drop_info(key)


def test_admin_delete_recomputes_owner_not_admin(members):
    a, admin = members
    vid = _seed_vehicle(a.user_id)
    _seed_vehicle(a.user_id)

    async def mark(db):
        await db.users.update_one({"user_id": a.user_id}, {"$set": {"xp": 999999}})
        await db.users.update_one({"user_id": admin.user_id}, {"$set": {"xp": 777777}})
    _db_run(mark)
    assert admin.delete(f"{BASE_URL}/api/garage/{vid}").status_code == 200
    owner = _db_run(lambda db: db.users.find_one({"user_id": a.user_id}))
    adm = _db_run(lambda db: db.users.find_one({"user_id": admin.user_id}))
    assert owner["xp"] != 999999  # recomputed from the owner's remaining vehicle
    assert adm["xp"] == 777777  # admin untouched
