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
    email = f"democlient_{uuid.uuid4().hex[:10]}@pixelgarage.io"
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
    email = f"freshuser_{uuid.uuid4().hex[:10]}@pixelgarage.io"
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
        await c[DB_NAME].car_records.insert_one(doc)
        return doc
    finally:
        c.close()


def seed_car_record(user_id: str, **fields) -> dict:
    """Insert a car_records doc directly via Mongo — the self-seeding
    replacement for assuming the old demo account already had matching
    vehicles. Returns the inserted document (with its `id`)."""
    return _run(_seed_car_record(user_id, **fields))


@pytest.fixture(scope="session")
def car_image_b64():
    _repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = '/tmp/car.jpg' if os.path.exists('/tmp/car.jpg') else os.path.join(_repo_root, 'test_reports', 'car.jpg')
    with open(path, 'rb') as f:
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
