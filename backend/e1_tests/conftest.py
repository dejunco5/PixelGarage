import datetime
import uuid

import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

API = "http://localhost:8001/api"
PW = "Velvet-Piston-48z"
env = dotenv_values("/app/backend/.env")
mdb = MongoClient(env.get("MONGO_URL", "mongodb://localhost:27017"))[env.get("DB_NAME", "pixelgarage")]
MEMBER, ADMIN = "user_5dfc70fd48d3", "user_07cd492cc05f"

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def login(email):
    r = httpx.post(f"{API}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    tok = r.cookies.get("session_token"); csrf = r.headers["x-csrf-token"]
    return httpx.Client(base_url=API, headers={"X-CSRF-Token": csrf,
        "Cookie": f"session_token={tok}; csrf_token={csrf}"})

@pytest.fixture(scope="session")
def member(): return login("member.test@example.com")
@pytest.fixture(scope="session")
def admin(): return login("admin.test@example.com")

def make_vehicle(slug, owner):
    vid = f"tscheck-{slug}-{uuid.uuid4().hex[:8]}"
    mdb.car_records.insert_one({"id": vid, "user_id": owner, "user_name": "tscheck", "make": "tscheck", "model": slug,
        "year": "2020", "vehicle_type": "Car", "collected": True, "visibility": "private", "created_at": now(), "reactions": {}})
    return vid

def make_comment(slug, target_type, target_id, author):
    cid = f"tscheck-{slug}-c-{uuid.uuid4().hex[:8]}"
    mdb.comments.insert_one({"id": cid, "target_type": target_type, "target_id": target_id, "user_id": author,
        "user_name": "tscheck", "text": "tscheck comment", "status": "visible", "heart_count": 1, "created_at": now()})
    mdb.comment_hearts.insert_one({"comment_id": cid, "user_id": author, "created_at": now()})
    return cid

# ---- phase 2 helpers (route/event/event_photo cascade) ----
import bcrypt
def tsuser(admin=False):
    uid = f"tscheck-u-{uuid.uuid4().hex[:10]}"; email = f"tscheck-{uuid.uuid4().hex[:8]}@example.com"
    mdb.users.insert_one({"user_id": uid, "email": email, "name": "tscheck user", "auth_provider": "email",
        "password_hash": bcrypt.hashpw(PW.encode(), bcrypt.gensalt()).decode(), "email_verified": True,
        "earned_badges": [], "onboarded": True, "created_at": now(), **({"is_admin": True} if admin else {})})
    c = login(email); c.user_id = uid; c.email = email
    return c

def mk_route(owner):
    rid = f"tscheck-route-{uuid.uuid4().hex[:8]}"
    mdb.routes.insert_one({"id": rid, "user_id": owner, "name": "tscheck route", "visibility": "public",
        "path": [[52.5, 13.4], [52.51, 13.41]], "created_at": now()}); return rid
def mk_event(host):
    eid = f"tscheck-event-{uuid.uuid4().hex[:8]}"
    mdb.events.insert_one({"id": eid, "creator_id": host, "title": "tscheck meet", "visibility": "public",
        "status": "active", "start_at": now(), "created_at": now()}); return eid
def mk_photo(eid, uploader):
    pid = f"tscheck-photo-{uuid.uuid4().hex[:8]}"
    mdb.event_photos.insert_one({"id": pid, "event_id": eid, "user_id": uploader, "image": None,
        "heart_count": 0, "created_at": now()}); return pid

def plant(ttype, tid, author, owner=None, mention=None, host_update=None, reporter=None, link="/x"):
    cid = make_comment("p2", ttype, tid, author)
    if owner: mdb.notifications.insert_one({"id": cid+"-roll", "user_id": owner, "type": "comment",
        "dedupe_key": f"comments:{ttype}:{tid}", "link": link, "read": False})
    if mention: mdb.notifications.insert_one({"id": cid+"-men", "user_id": mention, "type": "mention",
        "dedupe_key": f"mention:{cid}:{mention}", "link": link, "read": False})
    if host_update: mdb.notifications.insert_one({"id": cid+"-hu", "user_id": host_update, "type": "event_update",
        "dedupe_key": f"host_update:{cid}:{host_update}", "link": link, "read": False})
    if reporter: mdb.content_reports.insert_one({"id": cid+"-rep", "target_type": "comment", "target_id": cid,
        "reporter_id": reporter, "reason": "Spam", "read": False, "created_at": now()})
    return cid

def state(cids):
    return {"comments": mdb.comments.count_documents({"id": {"$in": cids}}),
        "hearts": mdb.comment_hearts.count_documents({"comment_id": {"$in": cids}}),
        "alerts": mdb.notifications.count_documents({"id": {"$in": [c+s for c in cids for s in ("-men", "-hu", "-roll")]}}),
        "open_reports": mdb.content_reports.count_documents({"target_id": {"$in": cids}, "archived": {"$ne": True}}),
        "archived_reports": mdb.content_reports.count_documents({"target_id": {"$in": cids}, "archived": True})}

# ---- phase 3: full-shape vehicle cloned from a seed's field layout (seed row itself untouched) ----
def make_full_vehicle(slug, owner, **extra):
    src = mdb.car_records.find_one({"qa_seed": True, "model": "Model 0"}, {"_id": 0}) or {
        "make": "Tscheck", "model": "", "year": "2020", "color": "Red", "vehicle_type": "car",
        "original_image": "", "sprite_url": None, "scanned": True, "visibility": "public",
        "confidence": "high", "rarity_tier": "common"}
    vid = f"tscheck-{slug}-{uuid.uuid4().hex[:8]}"
    doc = {**src, "id": vid, "user_id": owner, "model": f"tscheck {slug}", "notes": "", "created_at": now(),
           "spot_sort_at": now(), "reactions": {}, **extra}
    doc.pop("qa_seed", None); doc.pop("share_id", None)
    mdb.car_records.insert_one(doc)
    return vid
