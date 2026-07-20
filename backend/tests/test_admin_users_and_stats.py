"""
Backend tests for the Admin > Users tab changes (iteration 79):
  - GET /api/admin/user-stats returns summary metrics with expected shape/values
  - Authorization: 401 unauth, 403 non-admin, 200 admin
  - GET /api/admin/users lists real users only (guests excluded) with
    is_founder / is_admin / is_pro flags
"""
import os
import requests

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


# --- /api/admin/user-stats -------------------------------------------------

class TestUserStatsAuth:
    def test_unauthenticated_returns_401(self, api):
        r = api.get(f"{BASE_URL}/api/admin/user-stats")
        assert r.status_code == 401, f"expected 401 got {r.status_code}: {r.text}"

    def test_non_admin_returns_403(self, fresh_user_client):
        r = fresh_user_client.get(f"{BASE_URL}/api/admin/user-stats")
        assert r.status_code == 403, f"expected 403 got {r.status_code}: {r.text}"

    def test_admin_returns_200_with_expected_keys(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/admin/user-stats")
        assert r.status_code == 200, f"expected 200 got {r.status_code}: {r.text}"
        data = r.json()
        for k in ["total_users", "active_7d", "active_30d",
                  "new_7d", "new_30d", "admins", "pro", "guests_online"]:
            assert k in data, f"missing key {k} in {data}"
            assert isinstance(data[k], int), f"{k} is not int: {type(data[k])}"


class TestUserStatsValues:
    def test_total_users_and_invariants(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/admin/user-stats")
        assert r.status_code == 200
        data = r.json()

        total = data["total_users"]

        # Expect exactly 2 REAL users per test setup (demo + founder), but the
        # test may register a throwaway user in the same run, so allow >= 2.
        assert total >= 2, f"total_users should be >= 2, got {total}"

        # active windows must never exceed total real users
        assert data["active_7d"] <= total, (
            f"active_7d ({data['active_7d']}) > total_users ({total})"
        )
        assert data["active_30d"] <= total, (
            f"active_30d ({data['active_30d']}) > total_users ({total})"
        )

        # new windows must never exceed total real users
        assert data["new_7d"] <= total
        assert data["new_30d"] <= total

        # admins <= total, pro >= admins (admins are implicitly Pro)
        assert data["admins"] <= total
        assert data["pro"] >= data["admins"], (
            f"pro ({data['pro']}) should be >= admins ({data['admins']})"
        )
        assert data["pro"] <= total

    def test_guests_online_is_zero(self, demo_client):
        # Per test setup: all guests were purged. New demo/guest sessions may
        # be created by other tests, but for this focused run we assert it's
        # a non-negative int and typically 0.
        r = demo_client.get(f"{BASE_URL}/api/admin/user-stats")
        assert r.status_code == 200
        data = r.json()
        assert data["guests_online"] >= 0
        # This is the primary assertion requested by the task:
        assert data["guests_online"] == 0, (
            f"expected guests_online=0, got {data['guests_online']}"
        )


# --- /api/admin/users ------------------------------------------------------

class TestListUsers:
    def test_unauth_401(self, api):
        r = api.get(f"{BASE_URL}/api/admin/users")
        assert r.status_code == 401

    def test_non_admin_403(self, fresh_user_client):
        r = fresh_user_client.get(f"{BASE_URL}/api/admin/users")
        assert r.status_code == 403

    def test_admin_lists_real_users(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/admin/users")
        assert r.status_code == 200
        data = r.json()
        assert "users" in data
        users = data["users"]
        assert isinstance(users, list)
        assert len(users) >= 2, f"expected >=2 real users, got {len(users)}"

        # Every returned user must NOT be a guest and must have expected flags
        for u in users:
            assert u.get("is_guest") is False, f"guest leaked in list: {u}"
            for flag in ("is_admin", "is_founder", "is_pro", "is_bootstrap"):
                assert flag in u, f"missing flag {flag} in {u}"
                assert isinstance(u[flag], bool)
            assert "user_id" in u and "email" in u

        # Exactly one founder (the bootstrap admin email)
        founders = [u for u in users if u["is_founder"]]
        assert len(founders) == 1, (
            f"expected exactly 1 founder, got {len(founders)}: "
            f"{[u['email'] for u in founders]}"
        )
        assert founders[0]["is_bootstrap"] is True

    def test_search_filters_by_email(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/admin/users?search=demo")
        assert r.status_code == 200
        users = r.json()["users"]
        assert len(users) >= 1
        for u in users:
            hay = f"{u.get('email','')} {u.get('name','')}".lower()
            assert "demo" in hay
