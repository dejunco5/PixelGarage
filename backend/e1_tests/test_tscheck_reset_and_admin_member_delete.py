from conftest import make_vehicle, mk_event, mk_photo, mk_route, plant, state, tsuser
def _setup(a, b):
    rid, eid = mk_route(a.user_id), mk_event(a.user_id); pid = mk_photo(eid, b.user_id)
    mine = [plant("route", rid, b.user_id), plant("event", eid, b.user_id), plant("event_photo", pid, b.user_id)]
    keep = [plant("route", mk_route(b.user_id), b.user_id), plant("vehicle", make_vehicle("p2keep", b.user_id), b.user_id)]
    return mine, keep
def test_reset_data():
    a, b = tsuser(), tsuser(); mine, keep = _setup(a, b)
    r = a.post("/account/reset-data"); assert r.status_code == 200, r.text
    assert state(mine)["comments"] == 0 and state(mine)["hearts"] == 0
    assert state(keep)["comments"] == 2 and state(keep)["hearts"] == 2
def test_admin_deletes_member():
    a, b, adm = tsuser(), tsuser(), tsuser(admin=True); mine, keep = _setup(a, b)
    r = adm.post("/admin/users/delete", json={"email": a.email}); assert r.status_code == 200, r.text
    assert state(mine)["comments"] == 0 and state(mine)["hearts"] == 0
    assert state(keep)["comments"] == 2
