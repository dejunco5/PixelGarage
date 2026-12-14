from conftest import mk_event, mk_photo, mk_route, plant, state, tsuser
def test_non_owner_delete_rejected():
    a, b = tsuser(), tsuser()
    rid, eid = mk_route(a.user_id), mk_event(a.user_id); pid = mk_photo(eid, a.user_id)
    cids = [plant("route", rid, b.user_id), plant("event", eid, b.user_id), plant("event_photo", pid, b.user_id)]
    assert b.delete(f"/routes/{rid}").status_code == 404
    assert b.delete(f"/events/{eid}").status_code == 403
    assert b.delete(f"/event-photos/{pid}").status_code == 403
    s = state(cids); assert s["comments"] == 3 and s["hearts"] == 3, s
