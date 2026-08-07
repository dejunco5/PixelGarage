"""Backend tests for Admin System panel + email outbox + CDN share images."""
import io
import os
import uuid
import base64
import requests
import pytest
from PIL import Image

from conftest import (
    register_and_verify, login_session, seed_car_record,
    MONGO_URL, DB_NAME, _run, _cleanup_user,
)

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
ADMIN_PASSWORD = "Tr0ub4dour&Spark"


@pytest.fixture(scope="module")
def admin_email():
    return f"qa_sys_panel_{uuid.uuid4().hex[:8]}@example.com"


@pytest.fixture(scope="module")
def admin_session(admin_email):
    # Self-seeded throwaway admin — promoted via is_admin (NOT founder); the
    # old hardcoded qa_sys_panel@resend.dev account no longer exists.
    register_and_verify(admin_email, password=ADMIN_PASSWORD, name="QA Sys Panel")

    async def _promote():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].users.update_one({"email": admin_email}, {"$set": {"is_admin": True}})
        finally:
            c.close()
    _run(_promote())

    s = login_session(admin_email, password=ADMIN_PASSWORD)
    yield s
    _run(_cleanup_user(admin_email))


@pytest.fixture(scope="module")
def anon_session():
    return requests.Session()


@pytest.fixture(scope="module")
def seeded_failed_email():
    """Self-seed a failed email_outbox row (no dependency on a manually
    created record that no longer exists)."""
    async def _seed():
        from datetime import datetime, timezone
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            res = await c[DB_NAME].email_outbox.insert_one({
                "to": "qa_seeded_failed@example.com",
                "subject": "QA seeded failed email",
                "status": "failed",
                "attempts": 1,
                "created_at": datetime.now(timezone.utc),
                "last_error_at": datetime.now(timezone.utc),
            })
            return res.inserted_id
        finally:
            c.close()
    oid = _run(_seed())
    yield oid

    async def _cleanup():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].email_outbox.delete_one({"_id": oid})
        finally:
            c.close()
    _run(_cleanup())


@pytest.fixture(scope="module")
def seeded_share(admin_session):
    """Self-seed a collected car record + mint a real share id — zero AI cost
    (a synthetic PNG sprite, same pattern as test_share_feature.py). The old
    hardcoded SHARE_ID no longer exists."""
    me = admin_session.get(f"{BASE_URL}/api/auth/me", timeout=15).json()
    img = Image.new("RGBA", (64, 64), (200, 40, 40, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    sprite = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    rec = seed_car_record(me["user_id"], make="Porsche", model="911", sprite_image=sprite)
    r = admin_session.post(f"{BASE_URL}/api/garage/{rec['id']}/share", timeout=15)
    assert r.status_code == 200, r.text
    return r.json()["share_id"]


class TestAdminProtection:
    def test_system_health_unauth(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/admin/system-health", timeout=10)
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"

    def test_email_outbox_unauth(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/admin/email-outbox", timeout=10)
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"


class TestAdminEndpoints:
    def test_system_health(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/admin/system-health", timeout=15)
        assert r.status_code == 200, r.text[:400]
        data = r.json()
        assert isinstance(data, dict)

    def test_email_outbox_list(self, admin_session, seeded_failed_email):
        r = admin_session.get(f"{BASE_URL}/api/admin/email-outbox", timeout=15)
        assert r.status_code == 200, r.text[:400]
        data = r.json()
        items = data if isinstance(data, list) else data.get("items") or data.get("emails") or []
        subjects = [str(i.get("subject", "")) for i in items]
        assert any("QA seeded failed email" in s for s in subjects), \
            f"seeded 'QA seeded failed email' not found. subjects sample: {subjects[:10]}"

    def test_email_outbox_retry_single(self, admin_session, seeded_failed_email):
        r = admin_session.get(f"{BASE_URL}/api/admin/email-outbox", timeout=15)
        items = r.json() if isinstance(r.json(), list) else (r.json().get("items") or r.json().get("emails") or [])
        failed = [i for i in items if str(i.get("status", "")).lower() == "failed"
                  and i.get("subject") == "QA seeded failed email"]
        assert failed, "seeded failed email not found to retry"
        target = failed[0]
        eid = target.get("id") or target.get("_id") or target.get("email_id")
        assert eid, f"no id field in outbox item: {target}"
        r2 = admin_session.post(f"{BASE_URL}/api/admin/email-outbox/retry",
                                json={"id": eid}, timeout=15)
        assert r2.status_code in (200, 202), f"retry failed {r2.status_code} {r2.text[:300]}"


class TestShareCDN:
    def test_polaroid_redirects_to_media(self, seeded_share):
        r = requests.get(f"{BASE_URL}/api/s/{seeded_share}/polaroid.png",
                         allow_redirects=False, timeout=20)
        # Accept 302 redirect OR 200 inline fallback (spec says redirect preferred)
        assert r.status_code in (200, 302, 307), f"unexpected status {r.status_code}"
        if r.status_code in (302, 307):
            loc = r.headers.get("Location", "")
            assert "/api/media/" in loc, f"Location not pointing to /api/media/: {loc}"
            # Follow redirect
            if loc.startswith("/"):
                loc = BASE_URL + loc
            r2 = requests.get(loc, timeout=20)
            assert r2.status_code == 200, f"media fetch failed {r2.status_code}"
            ctype = r2.headers.get("Content-Type", "")
            assert "image/png" in ctype, f"expected image/png, got {ctype}"
        else:
            # Fallback: inline png bytes
            ctype = r.headers.get("Content-Type", "")
            assert "image/png" in ctype, f"expected image/png, got {ctype}"
