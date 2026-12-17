"""Phase 12: top events + "Most hearted" sort (REQ-131/132), body style + similar vehicles (REQ-133..135),
host recaps (REQ-136..139, Q-25). AI is never called for real: the parser is fed a canned response."""
import asyncio
import uuid
from datetime import datetime, timedelta, timezone

from motor.motor_asyncio import AsyncIOMotorClient

from conftest import BASE_URL, MONGO_URL, DB_NAME, register_and_verify, login_session, _run, _cleanup_user, recount_hearts

API = f"{BASE_URL}/api"


def _db(fn):
    async def go():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            return await fn(c[DB_NAME])
        finally:
            c.close()
    return _run(go())


def _users(n=2):
    emails = [f"p12_{i}_{uuid.uuid4().hex[:8]}@example.com" for i in range(n)]
    for e in emails:
        register_and_verify(e, name="P12 Member")
    return emails, [login_session(e) for e in emails]


def _event(creator_id, days, hours=2, **extra):
    now = datetime.now(timezone.utc)
    ev = {"id": f"evt_p12{uuid.uuid4().hex[:8]}", "creator_id": creator_id, "creator_name": "P12", "title": "P12 Meet",
          "type": "meet", "status": "active", "visibility": "public", "event_tz": "UTC",
          "start_at": (now + timedelta(days=days)).isoformat(), "end_at": (now + timedelta(days=days, hours=hours)).isoformat(),
          "location": {"name": "Lot", "lat": 37.7, "lng": -122.4}, "created_at": now.isoformat(), **extra}
    _db(lambda db: db.events.insert_one(dict(ev)))
    return ev


def _hearts(ev_id, n):
    docs = [{"target_type": "event", "target_id": ev_id, "user_id": f"p12-fan-{uuid.uuid4().hex[:6]}", "reaction": "heart",
             "created_at": datetime.now(timezone.utc).isoformat()} for _ in range(n)]
    if docs:
        _db(lambda db: db.reactions.insert_many(docs))
        _db(lambda db: recount_hearts(db, [("event", ev_id)]))


def test_top_events_and_most_hearted_sort():
    emails, (s, _) = _users()
    made = []
    try:
        evs = []
        for days, n in ((3, 2), (2, 5), (10, 3), (5, 3), (20, 1)):
            e = _event(s.user_id, days); _hearts(e["id"], n); evs.append(e)
        far = _event(s.user_id, 45); _hearts(far["id"], 9)
        priv = _event(s.user_id, 4, visibility="private"); _hearts(priv["id"], 9)
        made = [e["id"] for e in evs] + [far["id"], priv["id"]]
        top = [e["id"] for e in s.get(f"{API}/events/top").json()["events"]]
        # 5 hearts, then the two 3-heart events sooner first (day 5 before day 10), then 2, then 1.
        expected = [evs[1]["id"], evs[3]["id"], evs[2]["id"], evs[0]["id"], evs[4]["id"]]
        assert top == expected
        assert far["id"] not in top and priv["id"] not in top
        listed = [e["id"] for e in s.get(f"{API}/events", params={"sort": "hearted"}).json()["events"] if e["id"] in made]
        assert listed[:6] == [far["id"]] + expected  # the list itself isn't limited to 30 days
        assert s.get(f"{API}/events", params={"sort": "bogus"}).status_code == 422
    finally:
        _db(lambda db: db.reactions.delete_many({"target_id": {"$in": made}}))
        for e in emails:
            _run(_cleanup_user(e))


def test_body_style_parser_and_info_call(monkeypatch):
    from services import ai
    assert ai.parse_body_style("Coupe") == "coupe" and ai.parse_body_style(" S U V ") == "suv"
    assert ai.parse_body_style("spaceship") == "" and ai.parse_body_style(None) == ""
    seen = {}

    async def fake_generate_text(**kw):
        seen.update(kw)
        return '{"specs": [], "summary": "x", "fun_facts": [], "year_range": "1990-1995", "generation": "", "body_style": "Roadster"}'
    monkeypatch.setattr(ai, "generate_text", fake_generate_text)
    out = asyncio.run(ai.generate_vehicle_info("Mazda", "MX-5", "1991", "Car"))
    assert out["body_style"] == "roadster" and "body_style" in seen["prompt"]

    async def bad(**kw):
        return '{"specs": [], "summary": "x", "fun_facts": [], "body_style": "hovercraft-ish"}'
    monkeypatch.setattr(ai, "generate_text", bad)
    assert asyncio.run(ai.generate_vehicle_info("Mazda", "MX-5", "1991", "Car"))["body_style"] == ""


def _entry(make, model, body, vtype, ys=1990, ye=1997):
    k = f"p12|{make}|{model}|{uuid.uuid4().hex[:6]}".lower()
    _db(lambda db: db.vehicle_info.insert_one({"key": k, "make": make, "model": model, "make_model_key": f"{make}|{model}".lower(),
                                               "body_style": body, "vehicle_type": vtype, "year_start": ys, "year_end": ye,
                                               "year_range": f"{ys}-{ye}", "summary": "s", "specs": [], "fun_facts": []}))
    return k


def test_similar_vehicles_rank_and_fallback():
    tag = uuid.uuid4().hex[:5]
    car = f"Car{tag}"  # a type no other test uses, so the shared test DB can't crowd the top 6
    me = _entry(f"Mk{tag}", "Alpha", "coupe", car)
    coupe_era = _entry(f"Ot{tag}", "Beta", "coupe", car)                     # 4 + 2 + 2 = 8
    same_make = _entry(f"Mk{tag}", "Gamma", "sedan", car, ys=2010, ye=2015)  # 2 + 1 = 3
    _entry(f"Un{tag}", "Delta", "boat", f"Boat{tag}", ys=1950, ye=1960)      # unrelated
    nostyle = _entry(f"Ns{tag}", "Eps", "", car)
    try:
        got = [e["key"] for e in _db_get(f"{API}/encyclopedia/similar?key={me}")["entries"] if tag in e["key"]]
        assert got[:3] == [coupe_era, nostyle, same_make] and len(got) == 3  # nostyle: type + years = 4
        fb = [e["key"] for e in _db_get(f"{API}/encyclopedia/similar?key={nostyle}")["entries"] if tag in e["key"]]
        assert set(fb) == {me, coupe_era, same_make} and fb[-1] == same_make  # falls back to type / years / make
    finally:
        _db(lambda db: db.vehicle_info.delete_many({"key": {"$regex": f"^p12\\\\|.*{tag}"}}))


def _db_get(url):
    import requests
    return requests.get(url).json()


def test_host_recap_flow_and_single_notification():
    emails, (host, fan, *_) = _users(3)
    fan2 = login_session(emails[2])
    try:
        ev = _event(host.user_id, -2)  # ended two days ago
        for f in (fan, fan2):
            _db(lambda db, u=f.user_id: db.event_interest.insert_one({"event_id": ev["id"], "user_id": u}))
        photos = [{"id": f"p12ph{uuid.uuid4().hex[:6]}", "event_id": ev["id"], "user_id": fan.user_id, "image": f"/x/{i}.jpg",
                   "heart_count": i, "created_at": datetime.now(timezone.utc).isoformat()} for i in range(5)]
        _db(lambda db: db.event_photos.insert_many([dict(p) for p in photos]))
        _db(lambda db: db.events.update_one({"id": ev["id"]}, {"$set": {"photo_count": 5}}))
        auto = host.get(f"{API}/events/{ev['id']}").json()
        assert "host_recap" not in auto and len(auto["recap_photos"]) == 4
        # Non-host and upcoming events can't have a recap.
        body = {"note": "What a night!", "photo_ids": [photos[0]["id"], photos[1]["id"]]}
        assert fan.put(f"{API}/events/{ev['id']}/recap", json=body).status_code == 403
        up = _event(host.user_id, 3)
        assert host.put(f"{API}/events/{up['id']}/recap", json=body).status_code == 400
        assert host.put(f"{API}/events/{ev['id']}/recap", json={"note": "x" * 281}).status_code == 422
        assert host.put(f"{API}/events/{ev['id']}/recap", json={"photo_ids": [p["id"] for p in photos]}).status_code == 400
        d = host.put(f"{API}/events/{ev['id']}/recap", json=body).json()
        assert d["host_recap"]["note"] == "What a night!" and [p["id"] for p in d["recap_photos"]] == body["photo_ids"]
        listed = [e for e in host.get(f"{API}/events", params={"scope": "past"}).json()["events"] if e["id"] == ev["id"]][0]
        assert [p["id"] for p in listed["recap_photos"]] == body["photo_ids"]

        def recap_notes():
            return _db(lambda db: db.notifications.count_documents({"link": f"/events/{ev['id']}", "title": {"$regex": "^Recap"}}))
        assert recap_notes() == 2  # one per interested member, none for the host
        host.put(f"{API}/events/{ev['id']}/recap", json={"note": "Edited", "photo_ids": body["photo_ids"]})
        assert host.delete(f"{API}/events/{ev['id']}/recap").status_code == 200
        assert "host_recap" not in host.get(f"{API}/events/{ev['id']}").json()
        host.put(f"{API}/events/{ev['id']}/recap", json=body)  # re-publish
        assert recap_notes() == 2  # Q-25: still one per member per event
        # A deleted chosen photo drops out.
        _db(lambda db: db.event_photos.delete_one({"id": photos[0]["id"]}))
        assert [p["id"] for p in host.get(f"{API}/events/{ev['id']}").json()["recap_photos"]] == [photos[1]["id"]]
    finally:
        _db(lambda db: db.event_photos.delete_many({"id": {"$regex": "^p12ph"}}))
        for e in emails:
            _run(_cleanup_user(e))


def test_body_style_filters_and_similar_images():
    """Body style filter on Garage, Community and the encyclopedia: no body style = excluded; off = unchanged."""
    from conftest import seed_car_record
    tag = uuid.uuid4().hex[:5]
    vt = f"Car{tag}"
    emails, (s,) = _users(1)
    coupe = _entry(f"Mk{tag}", "Alpha", "coupe", vt)
    _entry(f"Ns{tag}", "Eps", "", vt)
    recs = [seed_car_record(s.user_id, make=f"Mk{tag}", model="Alpha", vehicle_type=vt, visibility="public"),
            seed_car_record(s.user_id, make=f"Ns{tag}", model="Eps", vehicle_type=vt, visibility="public"),
            seed_car_record(s.user_id, make=f"No{tag}", model="Entry", vehicle_type=vt, visibility="public")]
    ids = {r["id"] for r in recs}
    try:
        g = lambda **p: [r["id"] for r in s.get(f"{API}/garage", params={"type": vt, **p}).json()]
        assert set(g()) == ids and g(body="coupe") == [recs[0]["id"]] and g(body="sedan") == []
        assert s.get(f"{API}/garage/body-counts", params={"type": vt}).json()["counts"] == {"coupe": 1}
        f = lambda **p: [r["id"] for r in s.get(f"{API}/feed", params={"type": vt, **p}).json() if r["id"] in ids]
        assert set(f()) == ids and f(body="coupe,sedan") == [recs[0]["id"]]
        assert s.get(f"{API}/feed/body-counts", params={"type": vt}).json()["counts"] == {"coupe": 1}
        e = lambda **p: [r["key"] for r in _db_get(f"{API}/encyclopedia?type={vt}" + "".join(f"&{k}={v}" for k, v in p.items()))]
        assert len(e()) == 2 and e(body="coupe") == [coupe]
        assert _db_get(f"{API}/encyclopedia/body-counts?type={vt}")["counts"] == {"coupe": 1}
        sim = _db_get(f"{API}/encyclopedia/similar?key={coupe}")["entries"]
        mine = [x for x in sim if tag in x["key"]]
        assert mine and all("image" in x for x in sim) and mine[0]["image"]  # community artwork of that model
    finally:
        _db(lambda db: db.vehicle_info.delete_many({"key": {"$regex": f"^p12\\\\|.*{tag}"}}))
        _db(lambda db: db.car_records.delete_many({"id": {"$in": list(ids)}}))
        for em in emails:
            _run(_cleanup_user(em))
