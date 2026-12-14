from conftest import mk_route, plant, state, tsuser
def test_owner_delete_route():
    a, b = tsuser(), tsuser()
    rid, other = mk_route(a.user_id), mk_route(a.user_id)
    cid = plant("route", rid, b.user_id, owner=a.user_id, mention=b.user_id, link=f"/routes/{rid}")
    keep = plant("route", other, b.user_id)
    r = a.delete(f"/routes/{rid}"); assert r.status_code == 200, r.text
    s = state([cid]); assert s["comments"] == s["hearts"] == s["alerts"] == 0, s
    assert state([keep])["comments"] == 1 and state([keep])["hearts"] == 1
def test_admin_delete_route_archives_report():
    a, b, adm = tsuser(), tsuser(), tsuser(admin=True)
    rid = mk_route(a.user_id); cid = plant("route", rid, b.user_id, reporter=b.user_id)
    r = adm.delete(f"/routes/{rid}"); assert r.status_code == 200, r.text
    s = state([cid]); assert s["comments"] == 0 and s["open_reports"] == 0 and s["archived_reports"] == 1, s
