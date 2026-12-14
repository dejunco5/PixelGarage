"""Phase 2: deleting a route, event or attendee photo (owner/host/uploader/admin, Reset data,
account deletion, admin member deletion) removes the comments on it with their hearts,
comment/mention/host-update alerts, and archives open reports; startup sweep removes orphans.
Everything is planted in Mongo (preview has no email/moderation keys)."""
import asyncio
import uuid

import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

from tests.conftest import BASE_URL, MONGO_URL, DB_NAME
from tests.test_vehicle_comment_cleanup import _db_run, _now, _seed_user, _seed_vehicle, _cleanup

LINKS = {"route": "/routes/{}", "event": "/events/{}"}


def _seed_route(owner_id):
    rid = str(uuid.uuid4())
    _db_run(lambda db: db.routes.insert_one({"id": rid, "user_id": owner_id, "name": "TEST route", "visibility": "public",
                                             "path": [[52.5, 13.4], [52.51, 13.41]], "created_at": _now()}))
    return rid


def _seed_event(host_id):
    eid = str(uuid.uuid4())
    _db_run(lambda db: db.events.insert_one({"id": eid, "creator_id": host_id, "title": "TEST meet", "visibility": "public",
                                             "status": "active", "start_at": _now(), "created_at": _now()}))
    return eid


def _seed_photo(event_id, uploader_id):
    pid = str(uuid.uuid4())
    _db_run(lambda db: db.event_photos.insert_one({"id": pid, "event_id": event_id, "user_id": uploader_id, "image": None,
                                                   "heart_count": 0, "created_at": _now()}))
    return pid


def _seed_comment(ttype, tid, author_id, owner_id=None, mention_uid=None, host_update_uid=None, reported_by=None, link=None):
    cid = f"cmt_{uuid.uuid4().hex[:12]}"
    link = link or LINKS[ttype].format(tid)

    async def go(db):
        await db.comments.insert_one({"id": cid, "target_type": ttype, "target_id": tid, "user_id": author_id,
                                      "user_name": "B", "text": "nice", "mentions": [], "heart_count": 1,
                                      "created_at": _now(), "status": "visible"})
        await db.comment_hearts.insert_one({"comment_id": cid, "user_id": author_id, "created_at": _now()})
        if owner_id:
            await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": owner_id, "type": "comment",
                                               "dedupe_key": f"comments:{ttype}:{tid}", "link": link, "read": False})
        if mention_uid:
            await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": mention_uid, "type": "mention",
                                               "dedupe_key": f"mention:{cid}:{mention_uid}", "link": link, "read": False})
        if host_update_uid:
            await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": host_update_uid, "type": "event_update",
                                               "dedupe_key": f"host_update:{cid}:{host_update_uid}", "link": link, "read": False})
        if reported_by:
            await db.content_reports.insert_one({"id": str(uuid.uuid4()), "target_type": "comment", "target_id": cid,
                                                 "reporter_id": reported_by, "reason": "Spam", "read": False, "created_at": _now()})
    _db_run(go)
    return cid


def _counts(cids):
    async def go(db):
        keys = {"$regex": "^(mention|host_update):(" + "|".join(cids) + "):"}
        return {
            "comments": await db.comments.count_documents({"id": {"$in": cids}}),
            "hearts": await db.comment_hearts.count_documents({"comment_id": {"$in": cids}}),
            "comment_alerts": await db.notifications.count_documents({"dedupe_key": keys}),
            "open_reports": await db.content_reports.count_documents({"target_type": "comment", "target_id": {"$in": cids},
                                                                      "archived": {"$ne": True}}),
            "archived_reports": await db.content_reports.count_documents({"target_type": "comment", "target_id": {"$in": cids},
                                                                          "archived": True}),
        }
    return _db_run(go)


def _rollups(ttype, tid):
    return _db_run(lambda db: db.notifications.count_documents({"dedupe_key": f"comments:{ttype}:{tid}"}))


def _gone(coll, _id):
    return _db_run(lambda db: db[coll].count_documents({"id": _id})) == 0


def _wipe(ids):
    async def go(db):
        await db.comments.delete_many({"id": {"$in": ids}})
        await db.comment_hearts.delete_many({"comment_id": {"$in": ids}})
    _db_run(go)


@pytest.fixture()
def members():
    a, b, admin = _seed_user(), _seed_user(), _seed_user(admin=True)
    yield a, b, admin

    async def go(db):
        for uid in (a.user_id, b.user_id, admin.user_id):
            await db.routes.delete_many({"user_id": uid})
            await db.events.delete_many({"creator_id": uid})
            await db.event_photos.delete_many({"user_id": uid})
    _db_run(go)
    _cleanup(a.user_id, b.user_id, admin.user_id)


def test_jrn17_owner_deletes_route(members):
    a, b, _ = members
    rid, keep_rid = _seed_route(a.user_id), _seed_route(a.user_id)
    cid = _seed_comment("route", rid, b.user_id, owner_id=a.user_id, mention_uid=b.user_id)
    keep = _seed_comment("route", keep_rid, b.user_id)
    assert a.delete(f"{BASE_URL}/api/routes/{rid}").status_code == 200
    assert _gone("routes", rid)
    c = _counts([cid])
    assert c["comments"] == 0 and c["hearts"] == 0 and c["comment_alerts"] == 0 and _rollups("route", rid) == 0
    assert _counts([keep])["comments"] == 1 and _counts([keep])["hearts"] == 1  # Q-6 collateral
    _wipe([keep])


def test_jrn18_admin_deletes_route_report_archived(members):
    a, b, admin = members
    rid = _seed_route(a.user_id)
    cid = _seed_comment("route", rid, b.user_id, reported_by=b.user_id)
    assert admin.delete(f"{BASE_URL}/api/routes/{rid}").status_code == 200
    c = _counts([cid])
    assert c["comments"] == 0 and c["open_reports"] == 0 and c["archived_reports"] == 1


def test_jrn19_host_deletes_event_with_photos(members):
    a, b, _ = members
    eid = _seed_event(a.user_id)
    p1, p2 = _seed_photo(eid, b.user_id), _seed_photo(eid, b.user_id)
    ev_c = _seed_comment("event", eid, b.user_id, owner_id=a.user_id, mention_uid=b.user_id)
    hu = _seed_comment("event", eid, a.user_id, host_update_uid=b.user_id)
    ph_c = [_seed_comment("event_photo", p, a.user_id, owner_id=b.user_id, mention_uid=b.user_id,
                          link=f"/events/{eid}?photo={p}") for p in (p1, p2)]
    assert a.delete(f"{BASE_URL}/api/events/{eid}").status_code == 200
    assert _gone("events", eid) and _gone("event_photos", p1) and _gone("event_photos", p2)
    c = _counts([ev_c, hu] + ph_c)
    assert c["comments"] == 0 and c["hearts"] == 0 and c["comment_alerts"] == 0
    assert _rollups("event", eid) == 0 and _rollups("event_photo", p1) == 0 and _rollups("event_photo", p2) == 0


def test_jrn20_delete_one_photo(members):
    a, b, _ = members
    eid = _seed_event(a.user_id)
    p1, p2 = _seed_photo(eid, b.user_id), _seed_photo(eid, b.user_id)
    c1 = _seed_comment("event_photo", p1, a.user_id, owner_id=b.user_id, link=f"/events/{eid}?photo={p1}")
    c2 = _seed_comment("event_photo", p2, a.user_id, link=f"/events/{eid}?photo={p2}")
    ce = _seed_comment("event", eid, b.user_id)
    assert b.delete(f"{BASE_URL}/api/event-photos/{p1}").status_code == 200  # uploader
    assert _counts([c1])["comments"] == 0 and _counts([c1])["hearts"] == 0 and _rollups("event_photo", p1) == 0
    assert _counts([c2, ce])["comments"] == 2 and _counts([c2, ce])["hearts"] == 2
    assert a.delete(f"{BASE_URL}/api/event-photos/{p2}").status_code == 200  # host
    assert _counts([c2])["comments"] == 0 and _counts([ce])["comments"] == 1


def test_jrn21_reset_data(members):
    a, b, _ = members
    rid, eid = _seed_route(a.user_id), _seed_event(a.user_id)
    pid = _seed_photo(eid, b.user_id)
    mine = [_seed_comment("route", rid, b.user_id), _seed_comment("event", eid, b.user_id),
            _seed_comment("event_photo", pid, b.user_id, link=f"/events/{eid}?photo={pid}")]
    other_route = _seed_route(b.user_id)
    keep = [_seed_comment("route", other_route, a.user_id), _seed_comment("vehicle", _seed_vehicle(b.user_id), a.user_id,
                                                                          link="/feed")]
    assert a.post(f"{BASE_URL}/api/account/reset-data").status_code == 200
    assert _counts(mine)["comments"] == 0 and _counts(mine)["hearts"] == 0
    assert _counts(keep)["comments"] == 2 and _counts(keep)["hearts"] == 2  # REQ-29
    _wipe(keep)


def test_jrn21_account_deletion_own_photo_elsewhere(members):
    a, b, _ = members
    eid_b = _seed_event(b.user_id)
    a_photo = _seed_photo(eid_b, a.user_id)  # A's attendee photo on B's event
    rid = _seed_route(a.user_id)
    cids = [_seed_comment("event_photo", a_photo, b.user_id, link=f"/events/{eid_b}?photo={a_photo}"),
            _seed_comment("route", rid, b.user_id)]
    keep = _seed_comment("event", eid_b, b.user_id)
    assert a.delete(f"{BASE_URL}/api/account").status_code == 200
    assert _counts(cids)["comments"] == 0 and _counts(cids)["hearts"] == 0
    assert _counts([keep])["comments"] == 1
    _wipe([keep])


def test_jrn22_admin_deletes_member(members):
    a, b, admin = members
    rid, eid = _seed_route(a.user_id), _seed_event(a.user_id)
    pid = _seed_photo(eid, b.user_id)
    cids = [_seed_comment("route", rid, b.user_id), _seed_comment("event", eid, b.user_id),
            _seed_comment("event_photo", pid, b.user_id, link=f"/events/{eid}?photo={pid}")]
    email = _db_run(lambda db: db.users.find_one({"user_id": a.user_id}))["email"]
    r = admin.post(f"{BASE_URL}/api/admin/users/delete", json={"email": email})
    assert r.status_code == 200, r.text
    assert _counts(cids)["comments"] == 0 and _counts(cids)["hearts"] == 0


def test_jrn23_orphan_sweep(members):
    _, b, _ = members
    cids = [_seed_comment(t, str(uuid.uuid4()), b.user_id, link="/x") for t in ("route", "event", "event_photo")]
    rid = _seed_route(b.user_id)
    keep = _seed_comment("route", rid, b.user_id)
    import services.comments as sc

    def sweep():
        async def go():
            sc.db = AsyncIOMotorClient(MONGO_URL)[DB_NAME]
            await sc.purge_orphan_comments()
        asyncio.run(go())
    sweep()
    first = _counts(cids)
    sweep()  # idempotent
    assert first["comments"] == 0 and first["hearts"] == 0
    assert _counts(cids)["comments"] == 0 and _counts([keep])["comments"] == 1
    _wipe([keep])


def test_jrn24_failed_deletes_keep_comments(members):
    a, b, _ = members
    rid, eid = _seed_route(a.user_id), _seed_event(a.user_id)
    pid = _seed_photo(eid, a.user_id)
    cids = [_seed_comment("route", rid, b.user_id), _seed_comment("event", eid, b.user_id),
            _seed_comment("event_photo", pid, b.user_id, link=f"/events/{eid}?photo={pid}")]
    assert b.delete(f"{BASE_URL}/api/routes/{rid}").status_code == 404
    assert b.delete(f"{BASE_URL}/api/events/{eid}").status_code == 403
    assert b.delete(f"{BASE_URL}/api/event-photos/{pid}").status_code == 403
    assert _counts(cids)["comments"] == 3 and _counts(cids)["hearts"] == 3
    _wipe(cids)


def test_jrn25_no_comment_deletes_and_vehicle_still_works(members):
    a, b, _ = members
    assert a.delete(f"{BASE_URL}/api/routes/{_seed_route(a.user_id)}").status_code == 200
    assert a.delete(f"{BASE_URL}/api/events/{_seed_event(a.user_id)}").status_code == 200
    vid = _seed_vehicle(a.user_id)
    cid = _seed_comment("vehicle", vid, b.user_id, link=f"/feed?focus={vid}&comments=1", owner_id=a.user_id)
    assert a.delete(f"{BASE_URL}/api/garage/{vid}").status_code == 200
    assert _counts([cid])["comments"] == 0 and _rollups("vehicle", vid) == 0
    assert requests.get(f"{BASE_URL}/api/").status_code == 200
