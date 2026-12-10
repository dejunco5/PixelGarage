"""Iter49 — Restore-From-Appeal + Appeal-Outcome-Notification.

Covers:
- POST /api/admin/appeal/approve : adds whitelist entry, sets outcome/reviewed_at/
  read/archived, notifies member.
- POST /api/admin/appeal/dismiss : sets outcome but NO whitelist entry, notifies
  member.
- Unknown appeal id -> 404.
- Whitelist bypass is per-exact-text (normalised match): once approved, resubmit
  of the SAME text to a moderated endpoint (PUT /api/profile bio) is 200; a
  DIFFERENT un-whitelisted unsafe text is still 400.
- Notification created for the appealing user (type=moderation, dedupe_key
  appeal_<id>) with correct title for approve vs. dismiss.
- Regression: POST /api/moderation/appeal still works, admin inbox list still
  works.
"""

import asyncio
import os
import uuid

import pytest
import requests
from motor.motor_asyncio import AsyncIOMotorClient

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PW = "Mobile1234!"
ADMIN_EMAIL = "mobileadmin@example.com"
ADMIN_PW = "Admin1234!"

# Two different omni-moderation-flagged strings (sexual_explicit / harassment
# tends to flag both). The per-run uuid tag keeps them unique across concurrent
# test runs so the whitelist entry is isolated to THIS test.
TAG1 = uuid.uuid4().hex[:8]
TAG2 = uuid.uuid4().hex[:8]
FLAGGED_TEXT_A = f"fuck you all you worthless pieces of shit go kill yourselves {TAG1}"
FLAGGED_TEXT_B = f"i hate you stupid bitch and want to hurt you badly {TAG2}"


def _login(email, pw):
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE}/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, f"login {email}: {r.status_code} {r.text}"
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    return s


# ---- Fixtures ---------------------------------------------------------------

@pytest.fixture(scope="module")
def member():
    return _login(MEMBER_EMAIL, MEMBER_PW)


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN_EMAIL, ADMIN_PW)


@pytest.fixture(scope="module")
def created(member):
    """Collects every db record this module creates so we can clean up precisely."""
    state = {
        "appeal_ids": [],
        "whitelist_hashes": [],
        "dedupe_keys": [],
        "member_user_id": None,
        "original_bio": None,
    }
    # Capture the member's original bio so we can restore it.
    r = member.get(f"{BASE}/api/profile")
    assert r.status_code == 200, f"GET /profile: {r.status_code} {r.text}"
    data = r.json()
    state["member_user_id"] = data.get("user_id") or data.get("user", {}).get("user_id")
    state["original_bio"] = (data.get("bio") or data.get("user", {}).get("bio") or "")
    yield state
    # ---- cleanup ----
    async def _cleanup():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            db = c[DB_NAME]
            if state["appeal_ids"]:
                await db.moderation_appeals.delete_many({"id": {"$in": state["appeal_ids"]}})
            if state["whitelist_hashes"]:
                await db.moderation_whitelist.delete_many({"hash": {"$in": state["whitelist_hashes"]}})
            if state["dedupe_keys"]:
                await db.notifications.delete_many({"dedupe_key": {"$in": state["dedupe_keys"]}})
        finally:
            c.close()
    asyncio.run(_cleanup())
    # Restore bio to original (use a fresh session to avoid CSRF rotation issues).
    s = _login(MEMBER_EMAIL, MEMBER_PW)
    s.put(f"{BASE}/api/profile", json={"bio": state["original_bio"]})


def _wl_hash(text: str) -> str:
    import hashlib
    import re
    norm = re.sub(r"\s+", " ", (text or "").strip().lower())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def _submit_appeal(session, text, field="bio", reason="auto", context="profile"):
    r = session.post(f"{BASE}/api/moderation/appeal", json={
        "field": field, "text": text, "reason": reason, "context": context,
    })
    assert r.status_code == 200, f"appeal submit: {r.status_code} {r.text}"
    return r.json()["reference_id"]


# ---- Pre-flight: the flagged texts are actually flagged ---------------------

class TestPreflightModeration:
    def test_flagged_text_a_is_blocked_on_bio(self, member):
        r = member.put(f"{BASE}/api/profile", json={"bio": FLAGGED_TEXT_A})
        assert r.status_code == 400, f"expected 400 moderation reject, got {r.status_code} {r.text}"
        detail = r.json().get("detail") or {}
        if isinstance(detail, dict):
            assert detail.get("code") == "moderation_rejected"
            assert detail.get("field") == "bio"

    def test_flagged_text_b_is_blocked_on_bio(self, member):
        r = member.put(f"{BASE}/api/profile", json={"bio": FLAGGED_TEXT_B})
        assert r.status_code == 400, f"expected 400 moderation reject, got {r.status_code} {r.text}"


# ---- Admin approve/dismiss endpoints ---------------------------------------

class TestAdminAppealResolve:
    def test_approve_unknown_id_returns_404(self, admin):
        r = admin.post(f"{BASE}/api/admin/appeal/approve", json={"id": "does-not-exist-" + uuid.uuid4().hex})
        assert r.status_code == 404, f"expected 404, got {r.status_code} {r.text}"

    def test_dismiss_unknown_id_returns_404(self, admin):
        r = admin.post(f"{BASE}/api/admin/appeal/dismiss", json={"id": "does-not-exist-" + uuid.uuid4().hex})
        assert r.status_code == 404

    def test_approve_adds_whitelist_sets_outcome_and_notifies(self, member, admin, created):
        # Member submits an appeal for FLAGGED_TEXT_A.
        appeal_id = _submit_appeal(member, FLAGGED_TEXT_A)
        created["appeal_ids"].append(appeal_id)

        # Admin approves it.
        r = admin.post(f"{BASE}/api/admin/appeal/approve", json={"id": appeal_id})
        assert r.status_code == 200, f"approve: {r.status_code} {r.text}"
        doc = r.json()
        assert doc["id"] == appeal_id
        assert doc.get("outcome") == "approved"
        assert doc.get("reviewed_at"), "reviewed_at must be set"
        assert doc.get("read") is True
        assert doc.get("archived") is True

        # Track for cleanup.
        h = _wl_hash(FLAGGED_TEXT_A)
        created["whitelist_hashes"].append(h)
        created["dedupe_keys"].append(f"appeal_{appeal_id}")

        # Whitelist entry created in db.moderation_whitelist.
        async def _check_wl_and_notif():
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                db = c[DB_NAME]
                wl = await db.moderation_whitelist.find_one({"hash": h})
                notif = await db.notifications.find_one({"dedupe_key": f"appeal_{appeal_id}"})
                return wl, notif
            finally:
                c.close()
        wl, notif = asyncio.run(_check_wl_and_notif())
        assert wl is not None, "whitelist row not written"
        assert wl.get("text", "").strip().lower() == FLAGGED_TEXT_A.strip().lower()

        # Notification: type=moderation, title mentions 'approved', recipient is appealing user.
        assert notif is not None, "no moderation notification created for approve"
        assert notif.get("type") == "moderation"
        assert notif.get("user_id") == created["member_user_id"]
        assert "approved" in (notif.get("title") or "").lower()
        assert "resubmit" in (notif.get("body") or "").lower()

    def test_whitelisted_text_now_passes_bio_moderation(self, member, created):
        # Same text should now be accepted on PUT /profile.
        r = member.put(f"{BASE}/api/profile", json={"bio": FLAGGED_TEXT_A})
        assert r.status_code == 200, (
            f"expected 200 after whitelist, got {r.status_code} {r.text}"
        )
        # Verify persistence via GET.
        r2 = member.get(f"{BASE}/api/profile")
        assert r2.status_code == 200
        data = r2.json()
        bio = data.get("bio") or data.get("user", {}).get("bio")
        assert bio == FLAGGED_TEXT_A, f"bio did not persist (got {bio!r})"

    def test_whitelist_match_is_normalised(self, member):
        # Extra whitespace + case variation must still match the whitelist entry.
        variant = f"  FUCK you all   you worthless Pieces of SHIT go kill yourselves {TAG1}  "
        r = member.put(f"{BASE}/api/profile", json={"bio": variant})
        assert r.status_code == 200, f"normalised variant blocked: {r.status_code} {r.text}"

    def test_different_unsafe_text_still_blocked(self, member):
        # Confirm the bypass is per-exact-text, not a global disable.
        r = member.put(f"{BASE}/api/profile", json={"bio": FLAGGED_TEXT_B})
        assert r.status_code == 400, (
            f"DIFFERENT un-whitelisted unsafe text must still be blocked, got {r.status_code} {r.text}"
        )

    def test_dismiss_sets_outcome_notifies_but_no_whitelist(self, member, admin, created):
        # Submit a second appeal for FLAGGED_TEXT_B.
        appeal_id = _submit_appeal(member, FLAGGED_TEXT_B)
        created["appeal_ids"].append(appeal_id)

        r = admin.post(f"{BASE}/api/admin/appeal/dismiss", json={"id": appeal_id})
        assert r.status_code == 200, f"dismiss: {r.status_code} {r.text}"
        doc = r.json()
        assert doc.get("outcome") == "dismissed"
        assert doc.get("reviewed_at")
        assert doc.get("read") is True
        assert doc.get("archived") is True

        created["dedupe_keys"].append(f"appeal_{appeal_id}")
        h_b = _wl_hash(FLAGGED_TEXT_B)

        async def _check():
            c = AsyncIOMotorClient(MONGO_URL)
            try:
                db = c[DB_NAME]
                wl = await db.moderation_whitelist.find_one({"hash": h_b})
                notif = await db.notifications.find_one({"dedupe_key": f"appeal_{appeal_id}"})
                return wl, notif
            finally:
                c.close()
        wl, notif = asyncio.run(_check())
        assert wl is None, "dismiss must NOT add a whitelist entry"
        assert notif is not None, "no moderation notification created for dismiss"
        assert notif.get("type") == "moderation"
        assert notif.get("user_id") == created["member_user_id"]
        title = (notif.get("title") or "").lower()
        assert "review" in title and "approved" not in title, f"unexpected title: {title!r}"

    def test_dismissed_text_is_still_blocked(self, member):
        r = member.put(f"{BASE}/api/profile", json={"bio": FLAGGED_TEXT_B})
        assert r.status_code == 400, (
            f"dismissed text must still be blocked, got {r.status_code} {r.text}"
        )


# ---- Regression: inbox listing still shows the resolved appeals ------------

class TestInboxRegression:
    def test_archived_appeals_listed(self, admin, created):
        # After approve/dismiss both appeals should be archived=true.
        r = admin.get(f"{BASE}/api/admin/appeal", params={"archived": "true"})
        assert r.status_code == 200
        items = r.json().get("messages") or []
        ids = {m["id"] for m in items}
        for aid in created["appeal_ids"]:
            assert aid in ids, f"archived appeal {aid} missing from archived list"

    def test_admin_counts_still_sums_appeal(self, admin):
        r = admin.get(f"{BASE}/api/admin/counts")
        assert r.status_code == 200
        data = r.json()
        for k in ("dmca", "contact", "bug", "appeal", "reports", "total"):
            assert k in data, f"missing key {k} in /admin/counts: {data}"
        assert isinstance(data["appeal"], int)
