"""Iter48 — Moderation Appeal (one-tap appeal path).

Covers:
- POST /api/moderation/appeal (member, auth required, rate-limited)
- GET  /api/admin/appeal (list; archived toggle)
- POST /api/admin/appeal/update (read/archived; archiving marks read)
- POST /api/admin/appeal/read-all
- GET  /api/admin/counts (now includes 'appeal' and total sums it)
- Regression: existing DMCA / contact / bug counts still function.
"""

import os
import uuid
import requests
import pytest
from motor.motor_asyncio import AsyncIOMotorClient

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PW = "Mobile1234!"
ADMIN_EMAIL = "mobileadmin@example.com"
ADMIN_PW = "Admin1234!"


def _login(email, pw):
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE}/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, f"login {email}: {r.status_code} {r.text}"
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    return s


@pytest.fixture(scope="module")
def member():
    return _login(MEMBER_EMAIL, MEMBER_PW)


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN_EMAIL, ADMIN_PW)


@pytest.fixture(scope="module")
def created_ids():
    ids = []
    yield ids
    # Cleanup: delete only the appeal records this test created, by id.
    import asyncio

    async def _cleanup():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].moderation_appeals.delete_many({"id": {"$in": ids}})
        finally:
            c.close()
    if ids:
        asyncio.run(_cleanup())


# --- POST /api/moderation/appeal -----------------------------------------
class TestMemberAppeal:
    def test_appeal_requires_auth(self):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        r = s.post(f"{BASE}/api/moderation/appeal", json={
            "field": "bio", "text": "TEST unauth", "reason": "nope", "context": "profile",
        })
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"

    def test_appeal_submit_stores_record(self, member, created_ids):
        tag = f"TEST_{uuid.uuid4().hex[:6]}"
        payload = {
            "field": "bio",
            "text": f"rejected bio text {tag}",
            "reason": "That bio isn't allowed. Please edit it and try again.",
            "context": "profile",
        }
        r = member.post(f"{BASE}/api/moderation/appeal", json=payload)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        data = r.json()
        assert data.get("status") == "received"
        assert isinstance(data.get("reference_id"), str) and data["reference_id"]
        created_ids.append(data["reference_id"])

    def test_appeal_validation_rejects_empty_field(self, member):
        r = member.post(f"{BASE}/api/moderation/appeal", json={
            "field": "", "text": "hi", "reason": "", "context": "",
        })
        assert r.status_code == 422


# --- Admin inbox for appeals ----------------------------------------------
class TestAdminAppealInbox:
    def test_counts_include_appeal_and_sum_in_total(self, admin, member, created_ids):
        # Submit a fresh appeal so count>=1
        tag = f"TEST_{uuid.uuid4().hex[:6]}"
        r = member.post(f"{BASE}/api/moderation/appeal", json={
            "field": "description", "text": f"obscene route desc {tag}", "reason": "rejected", "context": "route",
        })
        assert r.status_code == 200
        created_ids.append(r.json()["reference_id"])

        c = admin.get(f"{BASE}/api/admin/counts")
        assert c.status_code == 200
        body = c.json()
        # All existing + new field present
        for k in ("dmca", "contact", "bug", "appeal", "reports", "total"):
            assert k in body, f"missing {k} in counts"
        assert isinstance(body["appeal"], int) and body["appeal"] >= 1
        assert body["total"] == body["dmca"] + body["contact"] + body["bug"] + body["appeal"] + body["reports"]

    def test_list_appeals_returns_submitted_record(self, admin, created_ids):
        # created_ids has at least one id by now
        assert created_ids
        target_id = created_ids[-1]
        r = admin.get(f"{BASE}/api/admin/appeal?archived=false")
        assert r.status_code == 200
        body = r.json()
        assert "messages" in body and isinstance(body["messages"], list)
        ids = [m.get("id") for m in body["messages"]]
        assert target_id in ids
        doc = next(m for m in body["messages"] if m["id"] == target_id)
        # Shape assertions — these drive the AppealCard UI.
        for k in ("field", "text", "reason", "context", "user_email", "user_name", "user_id", "created_at", "read", "archived"):
            assert k in doc, f"missing {k} in appeal doc"
        assert doc["read"] is False and doc["archived"] is False
        assert doc["user_email"] == MEMBER_EMAIL

    def test_mark_read_drops_count(self, admin, created_ids):
        target_id = created_ids[-1]
        before = admin.get(f"{BASE}/api/admin/counts").json()["appeal"]
        r = admin.post(f"{BASE}/api/admin/appeal/update", json={"id": target_id, "read": True})
        assert r.status_code == 200, r.text
        updated = r.json()
        assert updated["read"] is True
        after = admin.get(f"{BASE}/api/admin/counts").json()["appeal"]
        assert after == before - 1, f"count before={before} after={after}"

    def test_archive_also_marks_read(self, admin, member, created_ids):
        # Create a new unread appeal, then archive it.
        tag = f"TEST_{uuid.uuid4().hex[:6]}"
        r = member.post(f"{BASE}/api/moderation/appeal", json={
            "field": "title", "text": f"bad event title {tag}", "reason": "rejected", "context": "event",
        })
        assert r.status_code == 200
        aid = r.json()["reference_id"]
        created_ids.append(aid)

        upd = admin.post(f"{BASE}/api/admin/appeal/update", json={"id": aid, "archived": True})
        assert upd.status_code == 200
        body = upd.json()
        assert body["archived"] is True
        # archiving marks read per _update_item logic
        assert body["read"] is True

        # Active list should not include it
        active = admin.get(f"{BASE}/api/admin/appeal?archived=false").json()["messages"]
        assert aid not in [m["id"] for m in active]
        # Archived list should
        arch = admin.get(f"{BASE}/api/admin/appeal?archived=true").json()["messages"]
        assert aid in [m["id"] for m in arch]

    def test_read_all_zeros_appeal_count(self, admin, member, created_ids):
        # Ensure at least one unread exists
        for _ in range(2):
            tag = f"TEST_{uuid.uuid4().hex[:6]}"
            r = member.post(f"{BASE}/api/moderation/appeal", json={
                "field": "name", "text": f"bad route name {tag}", "reason": "rejected", "context": "route",
            })
            assert r.status_code == 200
            created_ids.append(r.json()["reference_id"])
        ra = admin.post(f"{BASE}/api/admin/appeal/read-all")
        assert ra.status_code == 200
        assert ra.json().get("updated", 0) >= 2
        c = admin.get(f"{BASE}/api/admin/counts").json()
        assert c["appeal"] == 0

    def test_update_unknown_id_404(self, admin):
        r = admin.post(f"{BASE}/api/admin/appeal/update", json={"id": "does_not_exist", "read": True})
        assert r.status_code == 404

    def test_appeal_list_requires_admin(self, member):
        r = member.get(f"{BASE}/api/admin/appeal")
        assert r.status_code in (401, 403)


# --- Regression: existing inbox categories still work ---------------------
class TestRegressionInboxCategories:
    def test_dmca_list_still_works(self, admin):
        r = admin.get(f"{BASE}/api/admin/dmca?archived=false")
        assert r.status_code == 200
        assert "requests" in r.json()

    def test_contact_list_still_works(self, admin):
        r = admin.get(f"{BASE}/api/admin/contact?archived=false")
        assert r.status_code == 200
        assert "messages" in r.json()

    def test_bug_list_still_works(self, admin):
        r = admin.get(f"{BASE}/api/admin/bug?archived=false")
        assert r.status_code == 200
        assert "reports" in r.json()
