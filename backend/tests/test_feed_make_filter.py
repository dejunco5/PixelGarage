"""Small batch 6: /api/feed `make` filter (exact make, any case). Discover's "Trending Make" opens the feed with it."""
import uuid
from datetime import datetime, timezone

from test_phase12 import API, _db, _users, _run, _cleanup_user


def test_feed_make_filter_exact_any_case():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    now = datetime.now(timezone.utc).isoformat()
    make = f"Zz{tag}"
    recs = [{"id": f"mk-{tag}-{i}", "user_id": s.user_id, "user_name": "MK", "make": m, "model": f"M{i}", "vehicle_type": "Car",
             "collected": True, "visibility": "public", "original_image": "x.jpg", "created_at": now, "spotted_at": now}
            for i, m in enumerate([make, make, f"{make}x", "Ford"])]
    _db(lambda db: db.car_records.insert_many([dict(r) for r in recs]))
    try:
        got = s.get(f"{API}/feed", params={"make": make.lower(), "limit": 50}).json()
        assert sorted(r["id"] for r in got) == [f"mk-{tag}-0", f"mk-{tag}-1"]  # exact make only (not "…x"), case-insensitive
        assert all(r["make"] == make for r in got)
        # No make param: unfiltered as before.
        ids = [r["id"] for r in s.get(f"{API}/feed", params={"limit": 50}).json()]
        assert f"mk-{tag}-2" in ids and f"mk-{tag}-3" in ids
        # Regex characters are treated literally.
        assert s.get(f"{API}/feed", params={"make": ".*"}).json() == []
    finally:
        _db(lambda db: db.car_records.delete_many({"id": {"$regex": f"^mk-{tag}-"}}))
        for e in emails:
            _run(_cleanup_user(e))


def test_trending_colour_this_week_ties_alphabetical_and_feed_filter():
    """Trending Colour = most-spotted colour in the last 7 days (ties A–Z); tapping it uses the existing feed colour filter."""
    from datetime import timedelta
    from routes.community import _trending_color_pipeline
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    now = datetime.now(timezone.utc)
    old = (now - timedelta(days=9)).isoformat()
    colors = [("Teal", now), ("Teal", now), ("Amber", now), ("Amber", now), ("Unknown", now), ("Crimson", old), ("Crimson", old), ("Crimson", old)]
    recs = [{"id": f"tc-{tag}-{i}", "user_id": s.user_id, "user_name": "TC", "make": "Tcmake", "model": f"M{i}", "vehicle_type": "Car",
             "color": c, "collected": True, "visibility": "public", "original_image": "x.jpg",
             "created_at": t if isinstance(t, str) else t.isoformat(), "spotted_at": now.isoformat()}
            for i, (c, t) in enumerate(colors)]
    _db(lambda db: db.car_records.insert_many([dict(r) for r in recs]))
    week = (now - timedelta(days=7)).isoformat()
    try:
        async def top(db, match):
            return await db.car_records.aggregate(_trending_color_pipeline(match, week)).to_list(1)
        # Amber/Teal tie at 2 this week -> Amber (A–Z); old Crimson and "Unknown" don't count.
        assert _db(lambda db: top(db, {"user_id": s.user_id})) == [{"_id": "Amber", "count": 2}]
        assert _db(lambda db: top(db, {"user_id": "nobody-" + tag})) == []  # no data -> box hidden
        assert "trending_color" in s.get(f"{API}/community/stats").json()
        got = s.get(f"{API}/feed", params={"color": "Amber", "make": "Tcmake", "limit": 50}).json()
        assert sorted(r["id"] for r in got) == [f"tc-{tag}-2", f"tc-{tag}-3"]
    finally:
        _db(lambda db: db.car_records.delete_many({"id": {"$regex": f"^tc-{tag}-"}}))
        for e in emails:
            _run(_cleanup_user(e))
