import uuid
from conftest import mdb, now
def test_60_cached_views_no_429(member):
    mk = f"tscheck-p4make-{uuid.uuid4().hex[:6]}"
    key = f"{mk}|cached".lower()
    mdb.vehicle_info.insert_one({"key": f"tscheck-{key}", "make": mk, "model": "Cached", "make_model_key": key,
        "trim_key": "", "gen_key": "", "type_key": "", "year_start": 2000, "year_end": 2030,
        "specs": [{"label": "HP", "value": "100"}], "summary": "tscheck", "fun_facts": [], "created_at": now()})
    try:
        codes = []
        for _ in range(60):
            r = member.post("/vehicle-info", json={"make": mk, "model": "Cached", "year": "2020"}, timeout=30)
            codes.append(r.status_code)
            assert r.status_code == 200, r.text[:200]
            assert r.json()["from_cache"] is True and r.json()["specs"]
        assert 429 not in codes
    finally:
        mdb.vehicle_info.delete_one({"key": f"tscheck-{key}"})
