from conftest import tsuser, mdb, _track
from p25_helpers import mk_landmark, png_bytes


def test_photo_heart_comment():
    c = tsuser()
    lid = mk_landmark("social")
    # photo before check-in refused
    r = c.post(f"/landmarks/{lid}/photos", files={"image": ("a.png", png_bytes(), "image/png")})
    assert r.status_code == 403, r.text
    assert c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.075, "lng": -1.016667}).status_code == 200
    r = c.post(f"/landmarks/{lid}/photos", files={"image": ("a.png", png_bytes(), "image/png")})
    assert r.status_code == 200, r.text
    img = r.json()["image"]
    assert img and not str(img).startswith("data:"), img
    lst = c.get(f"/landmarks/{lid}/photos").json()
    assert any(p["id"] == r.json()["id"] for p in lst["photos"])
    assert c.delete(f"/landmark-photos/{r.json()['id']}").status_code == 200
    # heart
    h = c.post("/community/react", json={"target_type": "landmark", "target_id": lid, "reaction": "heart"})
    assert h.status_code == 200, h.text
    assert mdb.landmarks.find_one({"id": lid})["heart_count"] == 1
    loved = c.get("/landmarks", params={"sort": "loved", "limit": 48}).json()["items"]
    assert any(i["id"] == lid for i in loved), "hearted landmark missing from Most loved"
    # comment
    cm = c.post("/comments", json={"target_type": "landmark", "target_id": lid, "text": "tscheck landmark comment"})
    assert cm.status_code in (200, 201), cm.text
    got = c.get("/comments", params={"target_type": "landmark", "target_id": lid}).json()
    assert "tscheck landmark comment" in str(got)


def test_private_member_counted_not_shown():
    c = tsuser()
    mdb.users.update_one({"user_id": c.user_id}, {"$set": {"preferences.profileVisibility": "private"}})
    lid = mk_landmark("private")
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.075, "lng": -1.016667})
    assert r.status_code == 200, r.text
    other = tsuser()
    d = other.get(f"/landmarks/{lid}").json()
    assert d["checkin_count"] == 1
    assert all(p.get("user_id") != c.user_id for p in d["checkins"])
