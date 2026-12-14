import uuid
from conftest import ADMIN_EMAIL, MEMBER, MEMBER_EMAIL, login, make_vehicle, mdb, now
def test_vehicle_routes_list_loads(member):
    vid = make_vehicle("p4routes", MEMBER); rids = []
    for i in range(30):
        rid = f"tscheck-p4route-{uuid.uuid4().hex[:8]}"; rids.append(rid)
        mdb.routes.insert_one({"id": rid, "user_id": MEMBER, "name": f"tscheck r{i}", "visibility": "public",
            "vehicle": {"id": vid}, "driven_at": now(), "path": [[52.5, 13.4], [52.51, 13.41]], "created_at": now()})
    try:
        r = member.get(f"/routes/for-vehicle/{vid}", timeout=30)
        assert r.status_code == 200, r.text[:200]
        body = r.json(); items = body if isinstance(body, list) else (body.get("routes") or body.get("items") or [])
        assert len(items) == 30, str(body)[:300]
        idx = mdb.routes.index_information(); print(list(idx))
    finally:
        mdb.routes.delete_many({"id": {"$in": rids}}); mdb.car_records.delete_one({"id": vid})
def test_no_qa_seed_and_accounts_sign_in():
    for c in ("car_records", "routes", "users", "events"):
        assert mdb[c].count_documents({"qa_seed": True}) == 0, c
    login(MEMBER_EMAIL); login(ADMIN_EMAIL)
