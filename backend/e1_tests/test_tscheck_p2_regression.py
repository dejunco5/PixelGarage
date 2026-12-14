from conftest import make_vehicle, mk_event, mk_route, plant, state, tsuser
def test_plain_deletes_and_vehicle_cascade():
    a, b = tsuser(), tsuser()
    assert a.delete(f"/routes/{mk_route(a.user_id)}").status_code == 200
    assert a.delete(f"/events/{mk_event(a.user_id)}").status_code == 200
    vid = make_vehicle("p2reg", a.user_id); cid = plant("vehicle", vid, b.user_id, owner=a.user_id)
    r = a.delete(f"/garage/{vid}"); assert r.status_code == 200, r.text
    assert state([cid])["comments"] == 0 and state([cid])["alerts"] == 0
