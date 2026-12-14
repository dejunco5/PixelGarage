from conftest import mdb, mk_event, mk_photo, plant, state, tsuser
def test_host_deletes_event():
    a, b = tsuser(), tsuser()
    eid = mk_event(a.user_id); p1, p2 = mk_photo(eid, b.user_id), mk_photo(eid, b.user_id)
    cids = [plant("event", eid, b.user_id, owner=a.user_id, mention=b.user_id, link=f"/events/{eid}"),
            plant("event", eid, a.user_id, host_update=b.user_id, link=f"/events/{eid}")] + \
           [plant("event_photo", p, a.user_id, owner=b.user_id, mention=b.user_id, link=f"/events/{eid}?photo={p}") for p in (p1, p2)]
    r = a.delete(f"/events/{eid}"); assert r.status_code == 200, r.text
    assert mdb.events.count_documents({"id": eid}) == 0 and mdb.event_photos.count_documents({"id": {"$in": [p1, p2]}}) == 0
    s = state(cids); assert s["comments"] == s["hearts"] == s["alerts"] == 0, s
