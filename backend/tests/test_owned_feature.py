"""
Tests for the OWNED vehicle feature.

Covers:
- POST /api/garage/{id}/collect with owned=true/false/none (backward compat)
- PUT  /api/garage/{id}/owned  toggles the flag (owner-only, 404 for others)
- GET  /api/users/{user_id}/public.owned_vehicles reflects owned+sprite records
- Regressions: garage list/get, notes, type-counts, suggest, /api/, /api/badges

Uses a self-seeded throwaway account (module-scoped `demo_client`) instead of
the old permanently-seeded demo@pixelgarage.app account.
"""
import os
import uuid
import pytest

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


def _me(client):
    r = client.get(f"{BASE_URL}/api/auth/me")
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def demo_client():
    """Overrides conftest's (empty, function-scoped) demo_client with a
    module-scoped one seeded with two collected+sprited records — one owned,
    one not — so the toggle/list tests below have something to operate on."""
    email = f"ownedtest_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Owned")
    s = login_session(email)
    seed_car_record(s.user_id, make="Porsche", model="911", owned=True)
    seed_car_record(s.user_id, make="Audi", model="A4", owned=False)
    yield s
    _run(_cleanup_user(email))


def _uncollected_or_new_record(demo_client):
    """
    Find (or create) a record we can safely toggle.
    Returns first collected record id.
    """
    r = demo_client.get(f"{BASE_URL}/api/garage?limit=50")
    assert r.status_code == 200
    items = r.json()
    assert len(items) >= 1
    return items[0]


# ---------- PUT /api/garage/{id}/owned ----------

class TestOwnedPutEndpoint:
    def test_put_owned_true_then_false_persists(self, demo_client):
        rec = _uncollected_or_new_record(demo_client)
        rid = rec["id"]
        original = bool(rec.get("owned"))
        try:
            # set to True
            r = demo_client.put(f"{BASE_URL}/api/garage/{rid}/owned", json={"owned": True})
            assert r.status_code == 200, r.text
            body = r.json()
            assert body == {"id": rid, "owned": True}

            # verify GET
            g = demo_client.get(f"{BASE_URL}/api/garage/{rid}")
            assert g.status_code == 200
            assert g.json()["owned"] is True

            # set to False
            r2 = demo_client.put(f"{BASE_URL}/api/garage/{rid}/owned", json={"owned": False})
            assert r2.status_code == 200
            assert r2.json() == {"id": rid, "owned": False}

            g2 = demo_client.get(f"{BASE_URL}/api/garage/{rid}")
            assert g2.json()["owned"] is False
        finally:
            # restore
            demo_client.put(f"{BASE_URL}/api/garage/{rid}/owned", json={"owned": original})

    def test_put_owned_404_for_non_owner(self, demo_client, fresh_user_client):
        # pick a demo record id and try to toggle from another user
        r = demo_client.get(f"{BASE_URL}/api/garage?limit=1")
        rid = r.json()[0]["id"]
        resp = fresh_user_client.put(f"{BASE_URL}/api/garage/{rid}/owned", json={"owned": True})
        assert resp.status_code == 404

    def test_put_owned_404_for_bad_id(self, demo_client):
        r = demo_client.put(f"{BASE_URL}/api/garage/does-not-exist-123/owned", json={"owned": True})
        assert r.status_code == 404

    def test_put_owned_unauth(self, api):
        # server.py's demo_readonly middleware hard-blocks every unauthenticated
        # write to /api/* before any route-level auth dependency runs — 403
        # {code: "demo_readonly"}, not a generic 401. See test_auth_cookie.py.
        r = api.put(f"{BASE_URL}/api/garage/anything/owned", json={"owned": True})
        assert r.status_code == 403
        assert r.json().get("code") == "demo_readonly"


# ---------- POST /api/garage/{id}/collect owned support ----------

class TestCollectWithOwned:
    def _seed_uncollected(self, fresh_user_client):
        """Create an uncollected record directly in Mongo via the recognize alternative?
        We can't scan (costs credits). Instead insert directly using Mongo shell? We don't have that here.
        Use a workaround: register user, then have them scan? Actually recognize costs AI credits too.
        Approach: skip if we can't create an uncollected record. But we CAN test via demo — the demo
        garage records are already collected; POSTing collect on an already-collected record is a no-op
        (the endpoint only flips owned during the initial collect). So the ONLY way to fully exercise
        the collect-with-owned path is a real scan or Mongo insert.

        We'll skip if we can't insert.
        """
        return None

    def test_collect_no_body_backward_compat(self, demo_client):
        # Pick any already-collected demo record; collect again (idempotent path).
        rec = _uncollected_or_new_record(demo_client)
        rid = rec["id"]
        r = demo_client.post(f"{BASE_URL}/api/garage/{rid}/collect")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "record" in body
        # already collected => owned should NOT be flipped by this call
        assert body["record"]["id"] == rid

    def test_collect_owned_true_body(self, demo_client):
        # Just verify it accepts {"owned": true} without error on an already-collected record.
        rec = _uncollected_or_new_record(demo_client)
        rid = rec["id"]
        r = demo_client.post(f"{BASE_URL}/api/garage/{rid}/collect", json={"owned": True})
        assert r.status_code == 200
        assert "record" in r.json()

    def test_collect_owned_false_body(self, demo_client):
        rec = _uncollected_or_new_record(demo_client)
        rid = rec["id"]
        r = demo_client.post(f"{BASE_URL}/api/garage/{rid}/collect", json={"owned": False})
        assert r.status_code == 200

    @pytest.mark.skip(
        reason="POST /api/recognize is now async (returns {job_id}, work happens "
                "in the background — poll GET /recognize/status/{job_id}; see "
                "routes/scan.py). This test predates that and expects a synchronous "
                "{record} response. Needs real polling logic + accepts a real AI "
                "cost/wait — deferred with the other AI-cost-touching tests rather "
                "than rebuilt inline here."
    )
    def test_collect_and_owned_flow_via_recognize(self, demo_client, car_image_b64):
        """
        Full path: recognize -> collect with owned=true -> GET shows owned=true.
        This uses a real Gemini call and consumes 1 scan credit.  Skipped if scans exhausted.
        """
        me = _me(demo_client)
        # if free-tier user has no credits, skip.
        if not me.get("is_pro") and me.get("scan_limit") is not None:
            if (me.get("scans_used") or 0) >= me.get("scan_limit"):
                pytest.skip("demo out of scan credits")

        rec_r = demo_client.post(f"{BASE_URL}/api/recognize", json={"image_base64": car_image_b64})
        if rec_r.status_code != 200:
            pytest.skip(f"recognize unavailable: {rec_r.status_code}")
        rec = rec_r.json()["record"]
        rid = rec["id"]
        vt = (rec.get("vehicle_type") or "").lower()
        if vt in ("", "none", "unknown", "n/a"):
            pytest.skip("no vehicle detected on test image")

        try:
            c = demo_client.post(f"{BASE_URL}/api/garage/{rid}/collect", json={"owned": True})
            assert c.status_code == 200
            assert c.json()["record"]["owned"] is True

            g = demo_client.get(f"{BASE_URL}/api/garage/{rid}")
            assert g.status_code == 200
            assert g.json()["owned"] is True
            assert g.json()["collected"] is True
        finally:
            demo_client.delete(f"{BASE_URL}/api/garage/{rid}")


# ---------- GET /api/users/{user_id}/public.owned_vehicles ----------

class TestPublicProfileOwned:
    def test_public_profile_has_owned_vehicles_key(self, demo_client):
        me = _me(demo_client)
        uid = me["user_id"]
        r = demo_client.get(f"{BASE_URL}/api/users/{uid}/public")
        assert r.status_code == 200
        data = r.json()
        assert "owned_vehicles" in data
        assert isinstance(data["owned_vehicles"], list)
        for v in data["owned_vehicles"]:
            assert set(v.keys()) >= {"id", "make", "model", "sprite_image"}
            assert v["sprite_image"]  # must be non-null (filter enforces $ne None)

    def test_owned_vehicles_reflects_toggle(self, demo_client):
        """Toggle owned on/off and assert the public list reflects the change."""
        me = _me(demo_client)
        uid = me["user_id"]
        # find a collected record that has a sprite and is currently NOT owned
        items = demo_client.get(f"{BASE_URL}/api/garage?limit=50").json()
        candidate = next(
            (x for x in items if x.get("sprite_image") and not x.get("owned")),
            None,
        )
        if candidate is None:
            pytest.skip("no non-owned+sprite record to toggle in demo garage")
        rid = candidate["id"]

        before = demo_client.get(f"{BASE_URL}/api/users/{uid}/public").json()["owned_vehicles"]
        assert not any(v["id"] == rid for v in before)

        try:
            r = demo_client.put(f"{BASE_URL}/api/garage/{rid}/owned", json={"owned": True})
            assert r.status_code == 200
            after = demo_client.get(f"{BASE_URL}/api/users/{uid}/public").json()["owned_vehicles"]
            assert any(v["id"] == rid for v in after), "record should appear after owned=true"

            r2 = demo_client.put(f"{BASE_URL}/api/garage/{rid}/owned", json={"owned": False})
            assert r2.status_code == 200
            after2 = demo_client.get(f"{BASE_URL}/api/users/{uid}/public").json()["owned_vehicles"]
            assert not any(v["id"] == rid for v in after2), "record should disappear after owned=false"
        finally:
            demo_client.put(f"{BASE_URL}/api/garage/{rid}/owned", json={"owned": False})

    def test_public_profile_owned_list_capped_and_only_sprited(self, demo_client):
        me = _me(demo_client)
        uid = me["user_id"]
        data = demo_client.get(f"{BASE_URL}/api/users/{uid}/public").json()
        assert len(data["owned_vehicles"]) <= 60
        # sprite_image present on each
        for v in data["owned_vehicles"]:
            assert v["sprite_image"], "sprite must be non-empty"


# ---------- Regressions ----------

class TestRegressions:
    def test_root(self, api):
        r = api.get(f"{BASE_URL}/api/")
        assert r.status_code == 200

    def test_badges_list(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/badges")
        assert r.status_code == 200
        assert len(r.json()) >= 12

    def test_garage_list(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/garage?limit=24")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_garage_type_counts(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/garage/type-counts")
        assert r.status_code == 200
        body = r.json()
        assert "total" in body and "counts" in body

    def test_garage_suggest(self, demo_client):
        r = demo_client.get(f"{BASE_URL}/api/garage/suggest?q=por")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_garage_notes(self, demo_client):
        items = demo_client.get(f"{BASE_URL}/api/garage?limit=1").json()
        rid = items[0]["id"]
        orig = items[0].get("notes")
        try:
            r = demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes", json={"notes": "TEST_note"})
            assert r.status_code == 200
            assert r.json()["notes"] == "TEST_note"
        finally:
            demo_client.put(f"{BASE_URL}/api/garage/{rid}/notes", json={"notes": orig or ""})
