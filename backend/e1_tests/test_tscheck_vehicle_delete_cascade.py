import uuid

from conftest import ADMIN, API, MEMBER, make_comment, make_vehicle, mdb, now  # noqa: F401


def _state(vid, cid):
    return (mdb.comments.count_documents({"target_id": vid}), mdb.comment_hearts.count_documents({"comment_id": cid}))

def test_owner_delete_purges_comments_hearts_notifications(member):
    vid = make_vehicle("own", MEMBER); cid = make_comment("own", "vehicle", vid, ADMIN)
    nid = f"tscheck-own-n-{uuid.uuid4().hex[:8]}"
    mdb.notifications.insert_one({"id": nid, "user_id": ADMIN, "type": "mention", "title": "tscheck",
        "link": f"/feed?focus={vid}&comments=1", "read": False, "created_at": now()})
    assert member.get("/comments", params={"target_type": "vehicle", "target_id": vid}).status_code == 200
    r = member.delete(f"/garage/{vid}")
    assert r.status_code == 200 and r.json()["deleted"], r.text
    assert _state(vid, cid) == (0, 0)
    assert mdb.notifications.count_documents({"id": nid}) == 0
    r = member.get("/comments", params={"target_type": "vehicle", "target_id": vid})
    assert r.status_code == 404 or not r.json().get("comments"), r.text

def test_admin_delete_archives_reports(admin):
    vid = make_vehicle("adm", MEMBER); cid = make_comment("adm", "vehicle", vid, MEMBER)
    rid = f"tscheck-adm-r-{uuid.uuid4().hex[:8]}"
    mdb.content_reports.insert_one({"id": rid, "target_type": "comment", "target_id": cid, "reporter_id": ADMIN,
        "reason": "tscheck", "archived": False, "created_at": now()})
    r = admin.delete(f"/garage/{vid}")
    assert r.status_code == 200, r.text
    assert _state(vid, cid) == (0, 0)
    assert mdb.content_reports.find_one({"id": rid})["archived"] is True
    active = admin.get("/admin/reports", params={"archived": "false"})
    assert active.status_code == 200 and rid not in active.text

def test_failed_delete_keeps_comments_and_route_comments_untouched(member):
    vid = make_vehicle("fail", ADMIN); cid = make_comment("fail", "vehicle", vid, ADMIN)
    rcid = make_comment("fail", "route", f"tscheck-fail-route-{uuid.uuid4().hex[:6]}", ADMIN)
    r = member.delete(f"/garage/{vid}")  # not owner, not admin
    assert r.status_code == 404
    assert _state(vid, cid) == (1, 1)
    plain = make_vehicle("plain", MEMBER)
    assert member.delete(f"/garage/{plain}").status_code == 200
    assert mdb.comments.count_documents({"id": rcid}) == 1
