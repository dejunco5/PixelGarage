"""iter136 — Security hardening for GET /api/admin/scan-usage.

Verifies:
  * endpoint returns 200 for an authenticated admin and the documented shape
  * the presence-flag reduction (gemini_api_key_enc -> 'set'/None in umap) did
    not change scan_limit_for behavior (None iff user has their own key, 0 else)
  * the JSON response contains NO ciphertext / 'gemini_api_key_enc' anywhere
  * require_admin still enforced — non-admin member gets 401/403

Read-only; no seed data is created (preview DB isolation isn't guaranteed).
"""
import json
import requests
from tests.conftest import BASE_URL, login_session


ADMIN_EMAIL = "mobileadmin@example.com"
ADMIN_PW = "Admin1234!"
MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PW = "Mobile1234!"


# --- auth helpers ------------------------------------------------------------

def _admin_session() -> requests.Session:
    return login_session(ADMIN_EMAIL, ADMIN_PW)


def _member_session() -> requests.Session:
    return login_session(MEMBER_EMAIL, MEMBER_PW)


# --- /api/admin/scan-usage ---------------------------------------------------

class TestScanUsageAdmin:
    """Authenticated admin — happy path & ciphertext redaction."""

    def test_admin_scan_usage_200_and_shape(self):
        s = _admin_session()
        r = s.get(f"{BASE_URL}/api/admin/scan-usage")
        assert r.status_code == 200, f"expected 200, got {r.status_code}: {r.text[:200]}"
        body = r.json()

        # Top-level fields the admin UI relies on
        for key in ("total_scans", "scanners", "near_ceiling", "at_ceiling", "top"):
            assert key in body, f"missing field: {key}"

        assert isinstance(body["total_scans"], int)
        assert isinstance(body["scanners"], int)
        assert isinstance(body["near_ceiling"], int)
        assert isinstance(body["at_ceiling"], int)
        assert isinstance(body["top"], list)
        assert len(body["top"]) <= 15, "top list must be capped at 15"

        # Entry shape
        for entry in body["top"]:
            for key in ("user_id", "email", "name", "count", "limit"):
                assert key in entry, f"top entry missing field: {key}"
            assert isinstance(entry["user_id"], str)
            assert isinstance(entry["count"], int)
            # limit: None (unlimited — has own Gemini key) OR 0 (no key).
            # scan_limit_for currently returns None/0 only, never any other int.
            assert entry["limit"] in (None, 0), (
                f"unexpected limit value: {entry['limit']!r} "
                f"— scan_limit_for should return None or 0"
            )

    def test_admin_scan_usage_no_ciphertext_in_response(self):
        """The presence-flag reduction happens AFTER fetch, but the response is
        built from `top` only (not from umap). Still, assert the raw response
        bytes contain no 'gemini_api_key_enc' field and no obvious Fernet
        ciphertext ('gAAAA...' urlsafe-b64 token prefix)."""
        s = _admin_session()
        r = s.get(f"{BASE_URL}/api/admin/scan-usage")
        assert r.status_code == 200
        raw = r.text

        assert "gemini_api_key_enc" not in raw, (
            "response leaks the encrypted key field name — presence-flag "
            "reduction is not enough; the field itself must not appear in JSON"
        )
        # Fernet tokens always start with the version byte 0x80 => 'gAAAAA' in urlsafe-b64.
        # A spurious 'gAAAAA' in unrelated text is vanishingly unlikely.
        assert "gAAAAA" not in raw, "response contains a Fernet-looking ciphertext token"

        # Also assert the parsed JSON shape — no entry carries a key-like field.
        body = r.json()
        for entry in body["top"]:
            for bad in ("gemini_api_key_enc", "gemini_api_key", "api_key", "password_hash"):
                assert bad not in entry, f"top entry leaks sensitive field: {bad}"

    def test_admin_scan_usage_limit_value_consistent_with_byok(self):
        """scan_limit_for logic: has_gemini_key -> None, else 0.
        Cross-check: fetch /api/admin/users, map user_id -> has_gemini_key,
        then confirm every scan-usage top entry's `limit` matches that user's
        has_gemini_key flag (None iff has_gemini_key, else 0).
        If the user is missing from /admin/users (deleted or beyond the 200 cap),
        skip that cross-check row — but still assert limit is None or 0."""
        s = _admin_session()
        scan_usage = s.get(f"{BASE_URL}/api/admin/scan-usage").json()

        users_resp = s.get(f"{BASE_URL}/api/admin/users?limit=200")
        assert users_resp.status_code == 200
        users_by_id = {u["user_id"]: u for u in users_resp.json().get("users", [])}

        checked = 0
        for entry in scan_usage["top"]:
            uid = entry["user_id"]
            u = users_by_id.get(uid)
            if not u:
                continue  # not in the first 200 real users — skip
            if u.get("has_gemini_key"):
                assert entry["limit"] is None, (
                    f"user {uid} has own key but limit != None (got {entry['limit']!r})"
                )
            else:
                assert entry["limit"] == 0, (
                    f"user {uid} has no key but limit != 0 (got {entry['limit']!r})"
                )
            checked += 1
        # Don't fail if preview DB has zero scan activity this month; just log.
        print(f"cross-checked {checked} top entries against /admin/users")


class TestScanUsageAuthz:
    """require_admin still enforced."""

    def test_member_gets_403(self):
        s = _member_session()
        r = s.get(f"{BASE_URL}/api/admin/scan-usage")
        assert r.status_code in (401, 403), (
            f"non-admin should be blocked, got {r.status_code}: {r.text[:200]}"
        )

    def test_unauthenticated_gets_401_or_403(self):
        r = requests.get(f"{BASE_URL}/api/admin/scan-usage")
        assert r.status_code in (401, 403), (
            f"unauthenticated should be blocked, got {r.status_code}"
        )
