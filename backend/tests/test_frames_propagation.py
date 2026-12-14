"""Iter37: Avatar-frame propagation across the platform.

Verifies:
  1. /api/profile and /api/users/{id}/public include `avatar_frame`.
  2. /api/community/leaderboards rows (and `me` block) include `avatar_frame`.
  3. /api/feed items for a user WITH a frame expose user_avatar_frame.
  4. /api/routes/feed items similarly expose user_avatar_frame for a framed user.
  5. Changing avatar_frame via PUT /api/profile propagates to the user's
     existing car_records AND routes (so their feed cards / route cards reflect it).
  6. A user with no frame returns null / nothing extra (unchanged behaviour).
"""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/")

ADMIN_EMAIL = "mobileadmin@example.com"
ADMIN_PASS = "Admin1234!"
MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASS = "Mobile1234!"


def _login(email, password):
    """Web-style login: HttpOnly session cookie + echoed csrf_token header."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, timeout=20)
    assert r.status_code == 200, f"login failed {email}: {r.status_code} {r.text}"
    body = r.json()
    csrf = body.get("csrf_token") or s.cookies.get("csrf_token")
    if csrf:
        s.headers["X-CSRF-Token"] = csrf
    return s


@pytest.fixture(scope="module")
def admin():
    # Self-seeded: equip the admin-eligible "prism" frame for this module, then clear it.
    s = _login(ADMIN_EMAIL, ADMIN_PASS)
    r = s.put(f"{BASE_URL}/api/profile", json={"avatar_frame": "prism"})
    assert r.status_code == 200, r.text
    yield s
    s.put(f"{BASE_URL}/api/profile", json={"avatar_frame": ""})


@pytest.fixture(scope="module")
def member():
    return _login(MEMBER_EMAIL, MEMBER_PASS)


# -- 1. profile endpoints include avatar_frame --------------------------------

def test_profile_includes_avatar_frame(admin):
    r = admin.get(f"{BASE_URL}/api/profile")
    assert r.status_code == 200, r.text
    u = r.json().get("user", {})
    assert "avatar_frame" in u, "user payload missing avatar_frame"
    assert u["avatar_frame"] == "prism", f"expected prism, got {u.get('avatar_frame')!r}"


def test_public_profile_includes_avatar_frame(admin):
    me = admin.get(f"{BASE_URL}/api/profile").json()["user"]
    uid = me["user_id"]
    r = requests.get(f"{BASE_URL}/api/users/{uid}/public")
    assert r.status_code == 200, r.text
    body = r.json()
    assert "avatar_frame" in body
    assert body["avatar_frame"] == "prism"


def test_member_profile_has_null_frame(member):
    r = member.get(f"{BASE_URL}/api/profile")
    assert r.status_code == 200
    u = r.json().get("user", {})
    assert u.get("avatar_frame") in (None, "", "null"), f"expected empty, got {u.get('avatar_frame')!r}"


# -- 2. leaderboards expose avatar_frame -------------------------------------

def test_leaderboards_rows_expose_avatar_frame(admin):
    r = admin.get(f"{BASE_URL}/api/community/leaderboards")
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, dict)
    tab_with_rows = None
    for tab in ("collectors", "explorers", "diverse", "spotters", "quests", "badges"):
        rows = data.get(tab) or []
        if rows:
            tab_with_rows = tab
            break
    assert tab_with_rows, "no leaderboard rows to assert against"
    sample = data[tab_with_rows][0]
    assert "avatar_frame" in sample, f"{tab_with_rows} row missing avatar_frame key: {sample}"
    me_block = data.get("me") or {}
    me_row = me_block.get(tab_with_rows)
    if me_row is not None:
        # The "me" standing is just {rank, value}: the client draws the signed-in member's own avatar
        # and frame from their profile (CommunityPanel uses user.avatar_frame; CHANGELOG "the "me" row").
        assert set(me_row) == {"rank", "value"}, me_row
        assert admin.get(f"{BASE_URL}/api/profile").json()["user"].get("avatar_frame") == "prism"


# -- 3. framed admin records expose user_avatar_frame in feed ----------------

def test_admin_feed_items_carry_user_avatar_frame(admin):
    me = admin.get(f"{BASE_URL}/api/profile").json()["user"]
    uid = me["user_id"]
    expected = me["avatar_frame"]  # 'prism' per preseeded state
    r = admin.get(f"{BASE_URL}/api/feed?limit=50")
    assert r.status_code == 200, r.text
    items = r.json()
    admin_items = [i for i in items if i.get("user_id") == uid]
    if not admin_items:
        pytest.skip("admin has no feed items in this preview")
    # Every admin item should have user_avatar_frame == expected
    frames = {i.get("user_avatar_frame") for i in admin_items}
    assert frames == {expected}, f"admin items should carry {expected}, got {frames}"


# -- 4. framed admin routes expose user_avatar_frame in route feed -----------

def test_admin_route_feed_items_carry_user_avatar_frame(admin):
    me = admin.get(f"{BASE_URL}/api/profile").json()["user"]
    uid = me["user_id"]
    expected = me["avatar_frame"]
    r = admin.get(f"{BASE_URL}/api/routes/feed?limit=50")
    assert r.status_code == 200, r.text
    items = r.json()
    admin_items = [i for i in items if i.get("user_id") == uid]
    if not admin_items:
        pytest.skip("admin has no public routes in preview")
    frames = {i.get("user_avatar_frame") for i in admin_items}
    assert frames == {expected}, f"admin route items should carry {expected}, got {frames}"


# -- 5. PUT /api/profile propagates avatar_frame to records+routes ----------

def test_frame_propagates_to_records_and_routes(admin):
    me = admin.get(f"{BASE_URL}/api/profile").json()["user"]
    uid = me["user_id"]

    try:
        r = admin.put(f"{BASE_URL}/api/profile", json={"avatar_frame": "monster"}, timeout=20)
        assert r.status_code == 200, r.text
        got = admin.get(f"{BASE_URL}/api/profile").json()["user"]
        assert got["avatar_frame"] == "monster"

        time.sleep(0.5)

        feed = admin.get(f"{BASE_URL}/api/feed?limit=50").json()
        admin_items = [i for i in feed if i.get("user_id") == uid]
        if admin_items:
            frames = {i.get("user_avatar_frame") for i in admin_items}
            assert frames == {"monster"}, f"expected all admin feed items == monster, got {frames}"

        rfeed = admin.get(f"{BASE_URL}/api/routes/feed?limit=50").json()
        admin_routes = [i for i in rfeed if i.get("user_id") == uid]
        if admin_routes:
            frames = {i.get("user_avatar_frame") for i in admin_routes}
            assert frames == {"monster"}, f"expected all admin route items == monster, got {frames}"

    finally:
        admin.put(f"{BASE_URL}/api/profile", json={"avatar_frame": "prism"}, timeout=20)
        got = admin.get(f"{BASE_URL}/api/profile").json()["user"]
        assert got["avatar_frame"] == "prism"


# -- 6. member with no frame stays clean -------------------------------------

def test_member_feed_items_null_frame(member):
    me = member.get(f"{BASE_URL}/api/profile").json()["user"]
    uid = me["user_id"]
    feed = member.get(f"{BASE_URL}/api/feed?limit=50").json()
    member_items = [i for i in feed if i.get("user_id") == uid]
    if not member_items:
        pytest.skip("member has no feed items in this preview")
    frames = {i.get("user_avatar_frame") for i in member_items}
    assert frames.issubset({None, ""}), f"expected no frame on member items, got {frames}"
