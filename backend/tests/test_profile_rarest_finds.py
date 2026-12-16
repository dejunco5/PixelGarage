"""Batch 13: profile Rarest Finds (top 3, rarity then newest; public profile drops private) and Total Captures."""
import uuid
from datetime import datetime, timedelta, timezone

import requests

from test_phase12 import API, _db, _users, _run, _cleanup_user

PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="


def test_rarest_finds_top3_and_public_filter():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    now = datetime.now(timezone.utc)
    rec = lambda key, score, mins, **kw: {
        "id": f"rf-{tag}-{key}", "user_id": s.user_id, "make": "Rf", "model": key, "vehicle_type": "Car",
        "collected": True, "sprite_image": PNG, "rarity_score": score, "rarity_reason": "x",
        "created_at": (now - timedelta(minutes=mins)).isoformat(), **kw}
    docs = [rec("a", 90, 10), rec("b", 90, 1), rec("c", 95, 5, visibility="private"), rec("d", 60, 0),
            rec("toy", 99, 0, is_toy=True), rec("unrated", None, 0),
            {"id": f"rf-{tag}-manual", "user_id": s.user_id, "make": "Unknown", "model": "", "collected": True,
             "created_at": now.isoformat(), "source": "manual"}]
    _db(lambda db: db.car_records.insert_many([dict(d) for d in docs]))
    try:
        prof = s.get(f"{API}/profile").json()
        assert [v["model"] for v in prof["rarest_vehicles"]] == ["c", "b", "a"]  # rarity, then newest
        assert prof["stats"]["total_captures"] == 7  # every collected record, any source or make
        pub = s.get(f"{API}/users/{s.user_id}/public").json()
        assert [v["model"] for v in pub["rarest_vehicles"]] == ["b", "a", "d"]  # private never shown
        assert all(v["rarity"] for v in pub["rarest_vehicles"])
        assert all(requests.get(f"{API}/public/scan/{v['id']}").status_code == 200 for v in pub["rarest_vehicles"])  # cards open
    finally:
        _db(lambda db: db.car_records.delete_many({"id": {"$regex": f"^rf-{tag}-"}}))
        for e in emails:
            _run(_cleanup_user(e))


def test_rarest_finds_empty():
    emails, (s,) = _users(1)
    try:
        assert s.get(f"{API}/profile").json()["rarest_vehicles"] == []
        assert s.get(f"{API}/users/{s.user_id}/public").json()["rarest_vehicles"] == []
    finally:
        for e in emails:
            _run(_cleanup_user(e))
