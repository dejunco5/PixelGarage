import atexit
import datetime
import os
import uuid

import bcrypt
import httpx
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

# Self-contained: target backend/DB come from the environment (scripts/run_backend_tests.sh sets a
# throwaway DB, enforced in pytest_configure); .env only fills in the rest.
_env = {**dotenv_values(os.path.join(os.path.dirname(__file__), "..", ".env")), **os.environ}
API = _env.get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
PW = "Velvet-Piston-48z"
mdb = MongoClient(_env["MONGO_URL"])[_env["DB_NAME"]]
_RUN = uuid.uuid4().hex[:8]


def pytest_configure(config):
    # These tests seed and delete accounts; only ever run them on the runner's throwaway DB, never preview data.
    if not _env["DB_NAME"].startswith("artgarage_test_"):
        pytest.exit(f"DB_NAME={_env['DB_NAME']!r} is not a throwaway test DB; run via scripts/run_backend_tests.sh", returncode=4)
MEMBER, ADMIN = f"tscheck-member-{_RUN}", f"tscheck-admin-{_RUN}"
MEMBER_EMAIL, ADMIN_EMAIL = f"tscheck-member-{_RUN}@example.com", f"tscheck-admin-{_RUN}@example.com"

# Everything this session creates, so cleanup never touches other runs' rows.
_CREATED = {}

def _track(col, field, value):
    _CREATED.setdefault((col, field), set()).add(value)
    return value

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def _seed_user(uid, email, admin=False):
    _track("users", "user_id", uid)
    _track("users", "email", email)
    mdb.users.insert_one({"user_id": uid, "email": email, "name": "tscheck user", "auth_provider": "email",
        "password_hash": bcrypt.hashpw(PW.encode(), bcrypt.gensalt()).decode(), "email_verified": True,
        "earned_badges": [], "onboarded": True, "created_at": now(), **({"is_admin": True} if admin else {})})

def login(email):
    r = httpx.post(f"{API}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    tok = r.cookies.get("session_token"); csrf = r.headers["x-csrf-token"]
    return httpx.Client(base_url=API, headers={"X-CSRF-Token": csrf,
        "Cookie": f"session_token={tok}; csrf_token={csrf}"})

def restart_backend():
    """Restart the backend under test so its startup sweeps run (runner script or supervisor)."""
    import shlex, subprocess, time
    cmd = shlex.split(_env.get("BACKEND_RESTART_CMD") or "supervisorctl restart backend")
    for _ in range(3):  # supervisor can refuse a restart while a prior one is still spawning
        if subprocess.run(cmd, capture_output=True).returncode == 0: break
        time.sleep(3)
    else: raise RuntimeError(f"backend restart failed: {cmd}")
    for _ in range(60):
        try:
            if httpx.get(f"{API}/openapi.json", timeout=2).status_code == 200: break
        except Exception: pass
        time.sleep(1)
    time.sleep(3)

@pytest.fixture(scope="session")
def member(): return login(MEMBER_EMAIL)
@pytest.fixture(scope="session")
def admin(): return login(ADMIN_EMAIL)

def _cleanup():
    """Delete everything this session created. Idempotent; also runs at exit as a backstop."""
    for (col, field), values in _CREATED.items():
        mdb[col].delete_many({field: {"$in": list(values)}})
    # Rows the app created for this session's own users (sessions, their records, alerts, comments).
    uids = list(_CREATED.get(("users", "user_id"), ()))
    for col in ("user_sessions", "car_records", "routes", "notifications", "comments", "comment_hearts"):
        mdb[col].delete_many({"user_id": {"$in": uids}})
    mdb.events.delete_many({"creator_id": {"$in": uids}})
    mdb.content_reports.delete_many({"reporter_id": {"$in": uids}})
    for col in ("reactions", "event_interest"):
        mdb[col].delete_many({"user_id": {"$in": uids}})
    emails = list(_CREATED.get(("users", "email"), ()))
    for col in ("security_events", "login_attempts"):
        mdb[col].delete_many({"email": {"$in": emails}})


atexit.register(_cleanup)


@pytest.fixture(scope="session", autouse=True)
def _cleanup_tscheck_data():
    # The session's member/admin exist only while tests run (never left behind by collection-only runs).
    _seed_user(MEMBER, MEMBER_EMAIL)
    _seed_user(ADMIN, ADMIN_EMAIL, admin=True)
    try:
        yield
    finally:
        _cleanup()

def make_vehicle(slug, owner):
    vid = _track("car_records", "id", f"tscheck-{slug}-{uuid.uuid4().hex[:8]}")
    mdb.car_records.insert_one({"id": vid, "user_id": owner, "user_name": "tscheck", "make": "tscheck", "model": slug,
        "year": "2020", "vehicle_type": "Car", "collected": True, "visibility": "private", "created_at": now(), "reactions": {}})
    return vid

def make_comment(slug, target_type, target_id, author):
    cid = _track("comments", "id", f"tscheck-{slug}-c-{uuid.uuid4().hex[:8]}")
    _track("comment_hearts", "comment_id", cid)
    mdb.comments.insert_one({"id": cid, "target_type": target_type, "target_id": target_id, "user_id": author,
        "user_name": "tscheck", "text": "tscheck comment", "status": "visible", "heart_count": 1, "created_at": now()})
    mdb.comment_hearts.insert_one({"comment_id": cid, "user_id": author, "created_at": now()})
    return cid

# ---- phase 2 helpers (route/event/event_photo cascade) ----
def tsuser(admin=False):
    uid = _track("users", "user_id", f"tscheck-u-{uuid.uuid4().hex[:10]}"); email = f"tscheck-{uuid.uuid4().hex[:8]}@example.com"
    mdb.users.insert_one({"user_id": uid, "email": email, "name": "tscheck user", "auth_provider": "email",
        "password_hash": bcrypt.hashpw(PW.encode(), bcrypt.gensalt()).decode(), "email_verified": True,
        "earned_badges": [], "onboarded": True, "created_at": now(), **({"is_admin": True} if admin else {})})
    c = login(email); c.user_id = uid; c.email = email
    return c

def mk_route(owner):
    rid = _track("routes", "id", f"tscheck-route-{uuid.uuid4().hex[:8]}")
    mdb.routes.insert_one({"id": rid, "user_id": owner, "name": "tscheck route", "visibility": "public",
        "path": [[52.5, 13.4], [52.51, 13.41]], "created_at": now()}); return rid
def mk_event(host):
    eid = _track("events", "id", f"tscheck-event-{uuid.uuid4().hex[:8]}")
    mdb.events.insert_one({"id": eid, "creator_id": host, "title": "tscheck meet", "visibility": "public",
        "status": "active", "start_at": now(), "created_at": now()}); return eid
def mk_photo(eid, uploader):
    pid = _track("event_photos", "id", f"tscheck-photo-{uuid.uuid4().hex[:8]}")
    mdb.event_photos.insert_one({"id": pid, "event_id": eid, "user_id": uploader, "image": None,
        "heart_count": 0, "created_at": now()}); return pid

def plant(ttype, tid, author, owner=None, mention=None, host_update=None, reporter=None, link="/x"):
    cid = make_comment("p2", ttype, tid, author)
    for suffix in ("-roll", "-men", "-hu"):
        _track("notifications", "id", cid + suffix)
    _track("content_reports", "id", cid + "-rep")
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
    vid = _track("car_records", "id", f"tscheck-{slug}-{uuid.uuid4().hex[:8]}")
    doc = {**src, "id": vid, "user_id": owner, "model": f"tscheck {slug}", "notes": "", "created_at": now(),
           "spot_sort_at": now(), "reactions": {}, **extra}
    doc.pop("qa_seed", None); doc.pop("share_id", None)
    mdb.car_records.insert_one(doc)
    return vid
