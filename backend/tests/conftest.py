import os
import sys
import asyncio
import base64
import uuid
from datetime import datetime, timezone
import pytest
import requests
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']



def pytest_configure(config):
    # These tests seed and delete accounts; only ever run them on the runner's throwaway DB, never preview data.
    if not DB_NAME.startswith("artgarage_test_"):
        pytest.exit(f"DB_NAME={DB_NAME!r} is not a throwaway test DB; run via scripts/run_backend_tests.sh", returncode=4)


# For freshly-registered throwaway users, generate a strong random password when none is provided.
TEST_USER_PASSWORD = os.getenv("TEST_USER_PASSWORD") or ("Qa" + uuid.uuid4().hex[:12] + "!7")


def _run(coro):
    # asyncio.run() (not get_event_loop()) — some tests call asyncio.run()
    # themselves (e.g. exercising evaluate_quests directly), which explicitly
    # clears the thread's "current" event loop on exit; a later
    # get_event_loop().run_until_complete() in the same thread then raises
    # "There is no current event loop". asyncio.run() creates + tears down
    # its own loop every call, so it's immune to whatever the previous test
    # left behind.
    return asyncio.run(coro)


async def _mark_verified(email: str):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        await c[DB_NAME].users.update_one({"email": email}, {"$set": {"email_verified": True}})
    finally:
        c.close()


async def _cleanup_user(email: str):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        db = c[DB_NAME]
        u = await db.users.find_one({"email": email})
        uid = u.get("user_id") if u else None
        if uid:
            await db.user_sessions.delete_many({"user_id": uid})
            await db.known_devices.delete_many({"user_id": uid})
            await db.car_records.delete_many({"user_id": uid})
            await db.routes.delete_many({"user_id": uid})
            await db.events.delete_many({"creator_id": uid})
            await db.follows.delete_many({"$or": [{"follower_id": uid}, {"following_id": uid}]})
        await db.users.delete_many({"email": email})
        await db.email_verifications.delete_many({"email": email})
    finally:
        c.close()


def register_and_verify(email: str, password: str = TEST_USER_PASSWORD, name: str = "TEST User"):
    """Register a throwaway account, mark it verified directly (there's no inbox to
    click a link from in a test), and return its user_id. Registration itself never
    issues a session (routes/auth.py: hard email-verify gate) — login separately."""
    r = requests.post(
        f"{BASE_URL}/api/auth/register",
        json={"email": email, "password": password, "name": name, "accepted_terms": True},
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
    _run(_mark_verified(email))
    return r


def login_session(email: str, password: str = TEST_USER_PASSWORD) -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    # CSRF double-submit (server.py's demo_readonly middleware + any route-level
    # check): the browser SPA reads the csrf_token cookie and echoes it back as
    # a header on every state-changing request. `requests` doesn't do this
    # automatically, so every write would otherwise 403 "csrf_failed".
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    s.email = email  # type: ignore[attr-defined]
    s.password = password  # type: ignore[attr-defined]
    s.user_id = r.json().get("user_id")  # type: ignore[attr-defined]
    return s


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture()
def api():
    """Fresh unauthenticated session per test."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="session")
def demo_client(base_url):
    """A freshly-registered, verified, logged-in throwaway user — NOT the old
    seeded demo@pixelgarage.app account (permanently removed 2026-07-23; see
    server.py). Kept under the historical fixture name since ~28 test files
    already depend on it for "some authenticated user, don't care who" — tests
    that assert specific pre-existing content (e.g. a particular email, or
    vehicles already in the garage) need their own seeding (typically via a
    file-local fixture of the same name, which correctly shadows this one),
    not this fixture. `s.email` / `s.password` / `s.user_id` are available.

    Session-scoped (one registration per xdist worker, not per test) —
    REGISTER_MAX_PER_IP is a real constraint (10/hour) that a function-scoped
    registration for every single test blows through almost immediately.
    Only safe because callers are expected to be read-mostly / not assume a
    pristine account; anything that needs isolation or specific seeded
    content should use `fresh_user_client` or its own local fixture instead.
    """
    email = f"democlient_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email)
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


@pytest.fixture()
def fresh_user_client(base_url):
    """Register+verify+login a brand-new user and return an authenticated
    session. Semantically the same as `demo_client` now that neither carries
    pre-seeded history — kept as a separate fixture for tests that want to be
    explicit that they need a guaranteed-empty account."""
    email = f"freshuser_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Fresh User")
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


async def _seed_car_record(user_id: str, **fields):
    c = AsyncIOMotorClient(MONGO_URL)
    try:
        now = datetime.now(timezone.utc)
        doc = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "make": "Porsche",
            "model": "911",
            "vehicle_type": "Car",
            "color": "Red",
            "owned": True,
            "collected": True,
            "created_at": now.isoformat(),
            "original_image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
            "sprite_image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
        }
        doc.update(fields)
        # Mirror the app's stored derived fields (Phase 21): map point and word-prefix search words.
        if doc.get("lat") is not None and doc.get("lng") is not None:
            doc.setdefault("geo", {"type": "Point", "coordinates": [doc["lng"], doc["lat"]]})
        doc.setdefault("sw", sorted({w for w in f"{doc.get('make') or ''} {doc.get('model') or ''}".lower().split()}))
        await c[DB_NAME].car_records.insert_one(doc)
        return doc
    finally:
        c.close()


_HC = {"vehicle": "car_records", "route": "routes", "event": "events"}


async def recount_hearts(db, pairs):
    """Keep the stored heart_count (Phase 19) in step after seeding reactions straight into Mongo (motor db)."""
    for t, i in set(pairs):
        n = await db.reactions.count_documents({"target_type": t, "target_id": i, "reaction": "heart"})
        await db[_HC[t]].update_one({"id": i}, {"$set": {"heart_count": n}})


def recount_hearts_sync(db, pairs):
    for t, i in set(pairs):
        n = db.reactions.count_documents({"target_type": t, "target_id": i, "reaction": "heart"})
        db[_HC[t]].update_one({"id": i}, {"$set": {"heart_count": n}})


def seed_car_record(user_id: str, **fields) -> dict:
    """Insert a car_records doc directly via Mongo — the self-seeding
    replacement for assuming the old demo account already had matching
    vehicles. Returns the inserted document (with its `id`)."""
    return _run(_seed_car_record(user_id, **fields))


# Committed synthetic car photo (tests/fixtures/car.jpg, ~50 KB) used by scan/upload tests.
CAR_JPG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "car.jpg")


@pytest.fixture(scope="session")
def car_image_b64():
    with open(CAR_JPG, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')


@pytest.fixture(scope="session")
def noise_image_b64():
    path = '/tmp/noise.jpg'
    if not os.path.exists(path):
        # generate a small noise jpeg
        from PIL import Image
        import io, random
        img = Image.new("RGB", (64, 64))
        pixels = [(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
                  for _ in range(64 * 64)]
        img.putdata(pixels)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=70)
        with open(path, "wb") as f:
            f.write(buf.getvalue())
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')


# Shared role accounts many older files log into by fixed email. Seeded into the (throwaway) test DB
# for this session and removed afterwards, so nothing depends on pre-reset data.
SHARED_ACCOUNTS = {
    "mobiletester@example.com": ("Mobile1234!", False),
    "mobileadmin@example.com": ("Admin1234!", True),
}
# The owner (BOOTSTRAP_ADMIN_EMAIL) account, when the runner points it at a reserved test address.
_BOOTSTRAP = (os.environ.get("BOOTSTRAP_ADMIN_EMAIL") or "").strip().lower()
if _BOOTSTRAP.endswith("@example.com"):
    SHARED_ACCOUNTS[_BOOTSTRAP] = ("Owner" + uuid.uuid4().hex[:10] + "!7", True)


@pytest.fixture(scope="session", autouse=True)
def _shared_accounts():
    import bcrypt
    from pymongo import MongoClient
    db = MongoClient(MONGO_URL)[DB_NAME]
    for email, (pw, admin) in SHARED_ACCOUNTS.items():
        # Upsert, not find-then-insert: each xdist worker runs this session fixture, and racing inserts hit the unique email index.
        db.users.update_one({"email": email}, {"$setOnInsert": {
            "user_id": f"user_{uuid.uuid4().hex[:12]}", "email": email,
            "name": "QA Admin" if admin else "QA Tester", "auth_provider": "email",
            "password_hash": bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode(),
            # The tester carries one legacy (pre-earned_at) badge, like long-standing members.
            "email_verified": True, "onboarded": True, "earned_badges": [] if admin else ["first_scan"],
            "created_at": datetime.now(timezone.utc).isoformat(), **({"is_admin": True} if admin else {}),
        }}, upsert=True)
    yield
    for email in SHARED_ACCOUNTS:
        _run(_cleanup_user(email))


FAKE_GEMINI_KEY = "AIzaFakeTestKeyForFakeAiMode000000000"


def give_gemini_key(session: requests.Session, base_url: str = BASE_URL):
    """Scans/renders need the member's own Gemini key (BYOK, no app-key fallback — CHANGELOG
    'uses the member's OWN Gemini key ... NO owner-key fallback'). FAKE_AI accepts any key."""
    r = session.post(f"{base_url}/api/profile/gemini-key", json={"api_key": FAKE_GEMINI_KEY})
    assert r.status_code == 200, f"saving fake Gemini key failed: {r.status_code} {r.text[:200]}"


def run_app_coro(make_coro):
    """Run app code in-process on a fresh event loop. Motor clients bind to the first loop that uses
    them, so a db handle left over from an earlier asyncio.run() raises "Event loop is closed"; this
    points every loaded module's `db` (any Motor database) at a fresh client for the call."""
    from motor.motor_asyncio import AsyncIOMotorDatabase

    async def _inner():
        client = AsyncIOMotorClient(MONGO_URL)
        new = client[DB_NAME]
        saved = {}
        for name, m in list(sys.modules.items()):
            if isinstance(getattr(m, "db", None), AsyncIOMotorDatabase):
                saved[name] = m.db
                m.db = new
        try:
            return await make_coro()
        finally:
            for name, m in list(sys.modules.items()):
                if name in saved:
                    m.db = saved[name]
                elif getattr(m, "db", None) is new:  # first imported during the call
                    m.db = saved.get("core.db", m.db)
            client.close()
    return asyncio.run(_inner())


def _png_data_url(size=64):
    import io
    from PIL import Image
    buf = io.BytesIO()
    img = Image.new("RGBA", (size, size), (200, 40, 40, 255))
    img.putpixel((1, 1), (10, 10, 10, 255))
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


_TINY_PNG = _png_data_url()  # small but real sprite image (share/polaroid renders need > 1px)


@pytest.fixture(scope="session", autouse=True)
def community_baseline(_shared_accounts):
    """Small public community seeded before any test runs (so cached boards include it): two members
    with badges, varied public vehicles (types/colours/traits/locations/rarity), a public route, and
    one collected vehicle for mobiletester. Member A can sign in (see community_collector)."""
    import bcrypt
    from pymongo import MongoClient
    db = MongoClient(MONGO_URL)[DB_NAME]
    now = datetime.now(timezone.utc).isoformat()
    tag = uuid.uuid4().hex[:8]
    users = [f"user_cbase_a_{tag}", f"user_cbase_b_{tag}"]
    for i, uid in enumerate(users):
        db.users.insert_one({"user_id": uid, "email": f"cbase_{i}_{tag}@example.com", "name": f"TEST Community {i}",
                             "auth_provider": "email", "email_verified": True,
                             "password_hash": bcrypt.hashpw(TEST_USER_PASSWORD.encode(), bcrypt.gensalt()).decode(), "onboarded": True, "xp": 120 - i * 40,
                             "earned_badges": ["first_scan", "first_art"], "created_at": now})
    tester = db.users.find_one({"email": "mobiletester@example.com"}, {"user_id": 1})
    admin = db.users.find_one({"email": "mobileadmin@example.com"}, {"user_id": 1})
    specs = [
        (users[0], "Ferrari", "F40", "Car", "Classic Red", {"traits": ["pristine"], "lat": 40.758, "lng": -73.985,
                                                            "location_precision": "exact", "rarity_score": 90}),
        (users[0], "Ford", "F-150", "Truck", "White", {"lat": 34.052, "lng": -118.244, "location_precision": "obscured"}),
        (users[1], "BMW", "M3", "Car", "Black", {"lat": 51.507, "lng": -0.128, "location_precision": "exact",
                                                 "rarity_score": 40, "traits": ["modified"]}),
        (users[1], "Honda", "CB500", "Motorcycle", "Blue", {}),
        (tester["user_id"], "Porsche", "911", "Car", "Silver", {}),
        (admin["user_id"], "Lotus", "Elise", "Car", "Yellow", {}),
    ]
    ids = []
    for uid, make, model, vtype, color, extra in specs:
        rid = f"cbase_{uuid.uuid4().hex[:12]}"
        ids.append(rid)
        db.car_records.insert_one({"id": rid, "user_id": uid, "user_name": "TEST Community", "make": make,
                                   "model": model, "year": "2020", "vehicle_type": vtype, "color": color,
                                   "collected": True, "visibility": "public", "original_image": _TINY_PNG,
                                   "sprite_image": _TINY_PNG, "sprite_status": "ok", "art_style": "pixel_art",
                                   "created_at": now, "sw": sorted({w for w in f"{make} {model}".lower().split()}),
                                   **({"geo": {"type": "Point", "coordinates": [extra["lng"], extra["lat"]]}} if "lat" in extra else {}),
                                   **extra})
    # A real stored sprite (local S3 stand-in) on the tester's garage, for media-serving checks.
    if os.environ.get("TEST_STORAGE_ENDPOINT"):
        import boto3
        key = f"pixelgarage-preview/sprites/{tester['user_id']}/cbase_{tag}.png"
        boto3.client("s3", endpoint_url=os.environ["TEST_STORAGE_ENDPOINT"], region_name="us-east-1",
                     aws_access_key_id="test", aws_secret_access_key="test").put_object(
            Bucket=os.environ["STORAGE_BUCKET"], Key=key, ContentType="image/png",
            Body=base64.b64decode(_TINY_PNG.split(",", 1)[1]))
        db.car_records.update_one({"id": ids[4]}, {"$set": {"sprite_image": f"/api/media/{key}"}})
    pts = [{"lat": 40.0, "lng": -74.0}, {"lat": 40.1, "lng": -74.1}]
    route_ids = []
    for owner, name in ((users[0], "Coastal Cruise"), (users[1], "Mountain Pass"), (admin["user_id"], "Admin Loop")):
        route_ids.append(f"cbase_route_{uuid.uuid4().hex[:10]}")
        db.routes.insert_one({"id": route_ids[-1], "user_id": owner, "user_name": "TEST Community", "name": name,
                              "visibility": "public", "distance_km": 42.0, "duration_s": 3600, "source": "manual",
                              "points": pts, "created_at": now, "path": pts, "name_words": sorted(name.lower().split()),
                              "start": {"type": "Point", "coordinates": [pts[0]["lng"], pts[0]["lat"]]}})
    # Hearts: two "loved" vehicles and two trending routes (reactions this week).
    hearts = [("vehicle", ids[0], users[1]), ("vehicle", ids[0], tester["user_id"]), ("vehicle", ids[2], users[0]),
              ("route", route_ids[0], users[1]), ("route", route_ids[0], tester["user_id"]),
              ("route", route_ids[1], users[0])]
    db.reactions.insert_many([{"target_type": t, "target_id": i, "user_id": u, "reaction": "heart",
                               "created_at": now, "updated_at": now, "cbase": tag} for t, i, u in hearts])
    recount_hearts_sync(db, [(t, i) for t, i, _ in hearts])
    # Encyclopedia entries (one per model) across two types.
    for make, model, vtype in (("Ferrari", "F40", "Car"), ("BMW", "M3", "Car"), ("Ford", "F-150", "Truck")):
        db.vehicle_info.insert_one({"key": f"cbase|{make}|{model}|{tag}".lower(), "make": make, "model": model,
                                    "vehicle_type": vtype, "make_model_key": f"{make}|{model}".lower(),
                                    "generation": "1st generation", "year_range": "2018-2024",
                                    "fun_facts": ["TEST fact"], "created_at": now, "cbase": tag})
    yield {"user_ids": users, "emails": [f"cbase_{i}_{tag}@example.com" for i in range(2)],
           "car_ids": ids, "route_id": route_ids[0], "route_ids": route_ids}
    db.car_records.delete_many({"id": {"$in": ids}})
    db.routes.delete_many({"id": {"$in": route_ids}})
    db.reactions.delete_many({"cbase": tag})
    db.vehicle_info.delete_many({"cbase": tag})
    db.users.delete_many({"user_id": {"$in": users}})


def download_export(session: requests.Session, base_url: str = BASE_URL, timeout: float = 90) -> bytes:
    """Data export is an async job now: POST starts it, GET polls status, then download the zip."""
    import time
    r = session.post(f"{base_url}/api/account/export")
    assert r.status_code in (200, 429), r.text[:300]
    deadline = time.time() + timeout
    while True:
        job = session.get(f"{base_url}/api/account/export").json()
        if job.get("status") == "ready":
            break
        assert job.get("status") not in ("failed", "none"), job
        assert time.time() < deadline, f"export not ready in {timeout}s: {job}"
        time.sleep(1)
    d = session.get(f"{base_url}/api/account/export/{job['id']}/download")
    assert d.status_code == 200, d.text[:300]
    assert d.headers.get("Content-Type") == "application/zip"
    return d.content


@pytest.fixture(scope="session")
def community_collector(community_baseline):
    """Signed-in session for baseline member A (2 collected vehicles, seeded before any board is cached)."""
    return login_session(community_baseline["emails"][0])


@pytest.fixture()
def demo_garage(demo_client):
    """Demo-style garage for whichever demo_client the test uses: a collected public Car and
    Motorcycle (seeded once per account; left for the session, dropped with the throwaway DB)."""
    uid = demo_client.user_id
    from pymongo import MongoClient
    db = MongoClient(MONGO_URL)[DB_NAME]
    if not db.car_records.count_documents({"user_id": uid, "id": {"$regex": "^demo_garage_"}}):
        for make, model, vtype, color in (("Toyota", "Supra", "Car", "Orange"),
                                          ("Ducati", "Monster", "Motorcycle", "Red")):
            db.car_records.insert_one({
                "id": f"demo_garage_{uuid.uuid4().hex[:12]}", "user_id": uid, "user_name": "TEST Demo",
                "make": make, "model": model, "year": "2021", "vehicle_type": vtype, "color": color,
                "collected": True, "visibility": "public", "original_image": _TINY_PNG,
                "sprite_image": _TINY_PNG, "sprite_status": "ok", "art_style": "pixel_art",
                "created_at": datetime.now(timezone.utc).isoformat()})
    return uid


def _photo_bytes(image_b64: str) -> bytes:
    """A test's base64 photo (optionally a data URL) as file bytes; text that isn't base64 is sent as-is,
    so 'not an image' cases still reach the server's image check."""
    import base64
    import binascii
    raw = image_b64.split(",", 1)[1] if image_b64.startswith("data:") else image_b64
    try:
        return base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError):
        return image_b64.encode()


def upload_photo(session, path: str, image_b64: str, base_url: str = BASE_URL, timeout: float = 60, **payload):
    """POST a multipart photo upload (`image` file + JSON `payload`) the way the web app does."""
    import json as _json
    return session.post(f"{base_url}/api{path}", files={"image": ("photo.jpg", _photo_bytes(image_b64), "image/jpeg")},
                        data={"payload": _json.dumps(payload)}, headers={"Content-Type": None}, timeout=timeout)


def post_recognize(session, image_b64: str, base_url: str = BASE_URL, timeout: float = 60, **payload):
    return upload_photo(session, "/recognize/upload", image_b64, base_url, timeout, **payload)


def post_capture(session, image_b64: str, base_url: str = BASE_URL, timeout: float = 60, **payload):
    return upload_photo(session, "/capture/manual/upload", image_b64, base_url, timeout, **payload)


def map_pins(session, base_url: str = BASE_URL, **params) -> dict:
    """Every pin the map would show at street level for the whole world: {"scans", "routes", "events"}."""
    r = session.get(f"{base_url}/api/map/view", params={"w": -180, "s": -85, "e": 180, "n": 85, "zoom": 18, **params})
    assert r.status_code == 200, r.text[:300]
    return r.json()["pins"]


def recognize_and_wait(session: requests.Session, image_b64: str, base_url: str = BASE_URL,
                       timeout: float = 60, **extra) -> dict:
    """Background-job scan flow: POST /recognize/upload -> {job_id}; poll /recognize/status/{job_id} until
    done; returns the status body ({"status": "done", "record": ...}). FAKE_AI answers in the runner."""
    import time
    r = post_recognize(session, image_b64, base_url, **extra)
    assert r.status_code == 200, f"/recognize: {r.status_code} {r.text[:300]}"
    job_id = r.json().get("job_id")
    assert job_id, f"no job_id in /recognize response: {r.text[:300]}"
    deadline = time.time() + timeout
    while True:
        st = session.get(f"{base_url}/api/recognize/status/{job_id}")
        assert st.status_code == 200, st.text[:300]
        body = st.json()
        if body.get("status") == "done":
            assert body.get("record", {}).get("id"), body
            return body
        assert body.get("status") != "error", f"scan failed: {body}"
        assert time.time() < deadline, f"scan not done in {timeout}s: {body}"
        time.sleep(0.5)
