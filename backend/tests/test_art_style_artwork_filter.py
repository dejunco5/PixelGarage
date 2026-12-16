"""Small batch 10: Art style filter "Any artwork" (__any__) / "No artwork" (__none__) and the style-counts no_artwork count."""
import uuid
from datetime import datetime, timezone

from test_phase12 import API, _db, _users, _run, _cleanup_user


def test_art_style_any_and_no_artwork():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    now = datetime.now(timezone.utc).isoformat()
    base = {"user_id": s.user_id, "user_name": "AW", "make": f"Aw{tag}", "vehicle_type": "Car", "collected": True,
            "visibility": "public", "original_image": "x.jpg", "created_at": now, "spotted_at": now}
    recs = [
        {**base, "id": f"aw-{tag}-0", "model": "A", "sprite_image": "s.png", "art_style": "pixel_art"},
        {**base, "id": f"aw-{tag}-1", "model": "B", "sprite_image": "s.png", "art_style": "watercolor"},
        {**base, "id": f"aw-{tag}-2", "model": "C"},                     # photo only (no field)
        {**base, "id": f"aw-{tag}-3", "model": "D", "sprite_image": ""},  # photo only (empty)
    ]
    _db(lambda db: db.car_records.insert_many([dict(r) for r in recs]))
    ids = lambda rows: sorted(r["id"] for r in rows if r["id"].startswith(f"aw-{tag}"))
    try:
        g = lambda style: ids(s.get(f"{API}/garage", params={"style": style, "limit": 100}).json())
        assert g("__any__") == [f"aw-{tag}-0", f"aw-{tag}-1"]
        assert g("__none__") == [f"aw-{tag}-2", f"aw-{tag}-3"]
        assert g("watercolor") == [f"aw-{tag}-1"]
        assert len(g("")) == 4  # nothing selected = no filter
        c = s.get(f"{API}/garage/style-counts").json()
        assert c["total"] == 2 and c["no_artwork"] == 2 and c["counts"].get("watercolor") == 1
        f = lambda style: ids(s.get(f"{API}/feed", params={"style": style, "make": f"Aw{tag}", "limit": 100}).json())
        assert f("__any__") == [f"aw-{tag}-0", f"aw-{tag}-1"] and f("__none__") == [f"aw-{tag}-2", f"aw-{tag}-3"]
        assert "no_artwork" in s.get(f"{API}/feed/style-counts").json()
    finally:
        _db(lambda db: db.car_records.delete_many({"id": {"$regex": f"^aw-{tag}-"}}))
        for e in emails:
            _run(_cleanup_user(e))
