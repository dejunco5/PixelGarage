from conftest import mk_event, mk_photo, plant, state, tsuser
def test_delete_one_photo():
    a, b = tsuser(), tsuser()
    eid = mk_event(a.user_id); p1, p2 = mk_photo(eid, b.user_id), mk_photo(eid, b.user_id)
    c1 = plant("event_photo", p1, a.user_id, owner=b.user_id); c2 = plant("event_photo", p2, a.user_id)
    ce = plant("event", eid, b.user_id)
    r = b.delete(f"/event-photos/{p1}"); assert r.status_code == 200, r.text
    assert state([c1])["comments"] == 0 and state([c1])["hearts"] == 0 and state([c1])["alerts"] == 0
    s = state([c2, ce]); assert s["comments"] == 2 and s["hearts"] == 2, s
