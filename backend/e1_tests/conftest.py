import os, uuid, datetime, httpx, pytest
from pymongo import MongoClient
from dotenv import dotenv_values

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
