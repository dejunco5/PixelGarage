"""Backend tests for iter128: Launch checklist admin API + admin-only gating.

Auth model: JSON POST /api/auth/login → HttpOnly session cookie + CSRF cookie.
CSRF token must be sent as X-CSRF-Token header for state-changing (POST) requests.
"""
import uuid
import os
import pytest
import requests

from conftest import register_and_verify, login_session, MONGO_URL, DB_NAME, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
ADMIN_PASSWORD = "Tr0ub4dour&Spark"

EXPECTED_TOTAL = 19
EXPECTED_GROUPS = {"Payments", "Config & env", "Security & infra", "Ops & legal"}


@pytest.fixture(scope="module")
def ADMIN_EMAIL():
    return f"qa_admin_split_{uuid.uuid4().hex[:8]}@example.com"


@pytest.fixture(scope="module")
def admin_session(ADMIN_EMAIL):
    # Self-seeded throwaway admin account — promoted via is_admin (NOT
    # founder), the old hardcoded qa_admin_split@example.com account no
    # longer exists.
    register_and_verify(ADMIN_EMAIL, password=ADMIN_PASSWORD, name="QA Admin Split")

    async def _promote():
        from motor.motor_asyncio import AsyncIOMotorClient
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].users.update_one({"email": ADMIN_EMAIL}, {"$set": {"is_admin": True}})
        finally:
            c.close()
    _run(_promote())

    s = login_session(ADMIN_EMAIL, password=ADMIN_PASSWORD)
    yield s
    _run(_cleanup_user(ADMIN_EMAIL))


@pytest.fixture(scope="module")
def anon_session():
    return requests.Session()


class TestLaunchChecklistGating:
    def test_anonymous_get_rejected(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/admin/launch-checklist", timeout=15)
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"

    def test_anonymous_toggle_rejected(self, anon_session):
        r = anon_session.post(
            f"{BASE_URL}/api/admin/launch-checklist/toggle",
            json={"item_id": "env_secret_key", "done": True},
            timeout=15,
        )
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"


class TestLaunchChecklistCRUD:
    def test_get_returns_18_items_grouped(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/admin/launch-checklist", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["total"] == EXPECTED_TOTAL
        assert len(data["items"]) == EXPECTED_TOTAL
        groups = {i["group"] for i in data["items"]}
        assert groups == EXPECTED_GROUPS, f"got groups {groups}"
        # each item has required fields
        for it in data["items"]:
            assert "id" in it and "label" in it and "group" in it
            assert isinstance(it["done"], bool)
        assert isinstance(data["done"], int)

    def test_toggle_persistence_and_count(self, admin_session, ADMIN_EMAIL):
        item_id = "env_secret_key"
        # Get baseline
        r0 = admin_session.get(f"{BASE_URL}/api/admin/launch-checklist", timeout=15)
        base = r0.json()
        base_done = base["done"]
        base_state = next(i for i in base["items"] if i["id"] == item_id)["done"]

        # Toggle to opposite
        new_state = not base_state
        r1 = admin_session.post(
            f"{BASE_URL}/api/admin/launch-checklist/toggle",
            json={"item_id": item_id, "done": new_state},
            timeout=15,
        )
        assert r1.status_code == 200, r1.text
        assert r1.json().get("ok") is True

        # Verify persisted
        r2 = admin_session.get(f"{BASE_URL}/api/admin/launch-checklist", timeout=15)
        d2 = r2.json()
        got = next(i for i in d2["items"] if i["id"] == item_id)
        assert got["done"] is new_state
        assert got["updated_by"] == ADMIN_EMAIL
        assert got["updated_at"] is not None
        expected_done = base_done + (1 if new_state else -1)
        assert d2["done"] == expected_done

        # Toggle back
        r3 = admin_session.post(
            f"{BASE_URL}/api/admin/launch-checklist/toggle",
            json={"item_id": item_id, "done": base_state},
            timeout=15,
        )
        assert r3.status_code == 200

        r4 = admin_session.get(f"{BASE_URL}/api/admin/launch-checklist", timeout=15)
        d4 = r4.json()
        assert next(i for i in d4["items"] if i["id"] == item_id)["done"] is base_state
        assert d4["done"] == base_done

    def test_toggle_unknown_item_rejected(self, admin_session):
        r = admin_session.post(
            f"{BASE_URL}/api/admin/launch-checklist/toggle",
            json={"item_id": "not_a_real_item_xyz", "done": True},
            timeout=15,
        )
        assert r.status_code == 400


class TestSystemPanelRegression:
    def test_system_health_still_works(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/admin/system-health", timeout=20)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "redis" in data and "db" in data and "ops_events" in data
        # ops events now include severity
        for e in data.get("ops_events", []):
            assert "severity" in e
