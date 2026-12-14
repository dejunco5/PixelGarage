from conftest import ADMIN, make_vehicle, mdb, tsuser


def test_admin_delete_recomputes_owner_not_admin(admin):
    b = tsuser()
    vid = make_vehicle("p3xp", b.user_id)
    mdb.users.update_one({"user_id": b.user_id}, {"$set": {"xp": 99999}})
    a0 = mdb.users.find_one({"user_id": ADMIN}, {"xp": 1, "earned_badges": 1})
    r = admin.delete(f"/garage/{vid}")
    assert r.status_code == 200 and r.json()["deleted"], r.text
    bu = mdb.users.find_one({"user_id": b.user_id})
    assert bu.get("xp") != 99999, bu.get("xp")
    a1 = mdb.users.find_one({"user_id": ADMIN}, {"xp": 1, "earned_badges": 1})
    assert a1.get("xp") == a0.get("xp") and sorted(a1.get("earned_badges") or []) == sorted(a0.get("earned_badges") or [])


def test_non_admin_cannot_delete_others(member):
    b = tsuser(); vid = make_vehicle("p3xp-deny", b.user_id)
    assert member.delete(f"/garage/{vid}").status_code == 404
    assert mdb.car_records.count_documents({"id": vid}) == 1
