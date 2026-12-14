"""Deleting a vehicle (owner, admin, Reset data) removes its comments, comment hearts,
comment/mention alerts and archives open reports on them; startup sweep removes orphans.
Users, vehicles and comments are seeded in Mongo (preview has no email/moderation keys)."""
import asyncio
import uuid
from datetime import datetime, timezone

import bcrypt
import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

from tests.conftest import BASE_URL, MONGO_URL, DB_NAME

PW = "Qa" + uuid.uuid4().hex[:12] + "!7"


def _db_run(fn):
    async def go():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            return await fn(c[DB_NAME])
        finally:
            c.close()
    return asyncio.run(go())


def _now():
    return datetime.now(timezone.utc).isoformat()


def _seed_user(admin=False):
    uid = f"user_{uuid.uuid4().hex[:12]}"
    email = f"cmtclean_{uuid.uuid4().hex[:8]}@example.com"
    doc = {"user_id": uid, "email": email, "name": "TEST Cleanup", "picture": None,
           "password_hash": bcrypt.hashpw(PW.encode(), bcrypt.gensalt()).decode(), "auth_provider": "email",
           "email_verified": True, "earned_badges": [], "onboarded": True, "created_at": _now(),
           **({"is_admin": True} if admin else {})}
    _db_run(lambda db: db.users.insert_one(doc))
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    s.headers.update({"X-CSRF-Token": s.cookies.get("csrf_token")})
    s.user_id = uid
    return s


def _seed_vehicle(owner_id):
    vid = str(uuid.uuid4())
    _db_run(lambda db: db.car_records.insert_one({
        "id": vid, "user_id": owner_id, "make": "Test", "model": "Cleanup", "vehicle_type": "Car",
        "collected": True, "visibility": "public", "original_image": "", "created_at": _now()}))
    return vid


def _seed_comment(vid, author_id, mention_uid=None, owner_id=None, reported_by=None):
    cid = f"cmt_{uuid.uuid4().hex[:12]}"
    link = f"/feed?focus={vid}&comments=1"

    async def go(db):
        await db.comments.insert_one({"id": cid, "target_type": "vehicle", "target_id": vid, "user_id": author_id,
                                      "user_name": "B", "text": "nice", "mentions": [], "heart_count": 1,
                                      "created_at": _now(), "status": "visible"})
        await db.comment_hearts.insert_one({"comment_id": cid, "user_id": author_id, "created_at": _now()})
        if owner_id:
            await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": owner_id, "type": "comment",
                                               "dedupe_key": f"comments:vehicle:{vid}", "link": link, "read": False})
        if mention_uid:
            await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": mention_uid, "type": "mention",
                                               "dedupe_key": f"mention:{cid}:{mention_uid}", "link": link, "read": False})
        if reported_by:
            await db.content_reports.insert_one({"id": str(uuid.uuid4()), "target_type": "comment", "target_id": cid,
                                                 "reporter_id": reported_by, "reason": "Spam", "read": False,
                                                 "created_at": _now()})
    _db_run(go)
    return cid


def _state(vid, cid):
    async def go(db):
        return {
            "comments": await db.comments.count_documents({"target_type": "vehicle", "target_id": vid}),
            "hearts": await db.comment_hearts.count_documents({"comment_id": cid}),
            "alerts": await db.notifications.count_documents({"link": f"/feed?focus={vid}&comments=1"}),
            "open_reports": await db.content_reports.count_documents({"target_type": "comment", "target_id": cid,
                                                                      "archived": {"$ne": True}}),
            "archived_reports": await db.content_reports.count_documents({"target_type": "comment", "target_id": cid,
                                                                          "archived": True}),
        }
    return _db_run(go)


def _cleanup(*uids):
    async def go(db):
        for uid in uids:
            await db.users.delete_many({"user_id": uid})
            await db.car_records.delete_many({"user_id": uid})
            await db.notifications.delete_many({"user_id": uid})
            await db.content_reports.delete_many({"reporter_id": uid})
            await db.user_sessions.delete_many({"user_id": uid})
            await db.comments.delete_many({"user_id": uid})
            await db.comment_hearts.delete_many({"user_id": uid})
    _db_run(go)


@pytest.fixture()
def members():
    a, b, admin = _seed_user(), _seed_user(), _seed_user(admin=True)
    yield a, b, admin
    _cleanup(a.user_id, b.user_id, admin.user_id)


def test_owner_delete_cascades(members):
    a, b, _ = members
    vid = _seed_vehicle(a.user_id)
    cid = _seed_comment(vid, b.user_id, mention_uid=b.user_id, owner_id=a.user_id)
    assert _state(vid, cid)["comments"] == 1
    assert a.delete(f"{BASE_URL}/api/garage/{vid}").status_code == 200
    st = _state(vid, cid)
    assert st["comments"] == 0 and st["hearts"] == 0 and st["alerts"] == 0
    assert b.get(f"{BASE_URL}/api/comments", params={"target_type": "vehicle", "target_id": vid}).status_code in (200, 404)


def test_admin_delete_archives_reports(members):
    a, b, admin = members
    vid = _seed_vehicle(a.user_id)
    cid = _seed_comment(vid, b.user_id, reported_by=b.user_id)
    assert admin.delete(f"{BASE_URL}/api/garage/{vid}").status_code == 200
    st = _state(vid, cid)
    assert st["comments"] == 0 and st["hearts"] == 0
    assert st["open_reports"] == 0 and st["archived_reports"] == 1


def test_failed_delete_keeps_comments(members):
    a, b, _ = members
    vid = _seed_vehicle(a.user_id)
    cid = _seed_comment(vid, b.user_id)
    assert b.delete(f"{BASE_URL}/api/garage/{vid}").status_code == 404  # not B's vehicle
    st = _state(vid, cid)
    assert st["comments"] == 1 and st["hearts"] == 1


def test_reset_data_cascades(members):
    a, b, _ = members
    vid = _seed_vehicle(a.user_id)
    cid = _seed_comment(vid, b.user_id, owner_id=a.user_id)
    assert a.post(f"{BASE_URL}/api/account/reset-data").status_code == 200
    st = _state(vid, cid)
    assert st["comments"] == 0 and st["hearts"] == 0 and st["alerts"] == 0


def test_no_comment_vehicle_delete(members):
    a, _, _ = members
    vid = _seed_vehicle(a.user_id)
    assert a.delete(f"{BASE_URL}/api/garage/{vid}").status_code == 200


def test_orphan_sweep(members):
    _, b, _ = members
    ghost = str(uuid.uuid4())  # no car_record with this id
    cid = _seed_comment(ghost, b.user_id)
    import services.comments as sc

    async def go():
        sc.db = AsyncIOMotorClient(MONGO_URL)[DB_NAME]  # fresh client on this test's event loop
        await sc.purge_orphan_comments()
        await sc.purge_orphan_comments()  # idempotent
    asyncio.run(go())
    st = _state(ghost, cid)
    assert st["comments"] == 0 and st["hearts"] == 0
