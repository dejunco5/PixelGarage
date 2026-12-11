"""Cross-member access test: a second member must not change another member's data."""
import os, uuid, bcrypt, requests
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient

API = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0] + "/api"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
OWNER = "mobiletester_001"
INTRUDER = {"user_id": "acl_intruder_001", "email": "acl.intruder@example.com", "pw": "Intrude1234!"}


def login(email, pw):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    s.headers["X-CSRF-Token"] = s.cookies.get("csrf_token") or next(
        (c.value for c in s.cookies if "csrf" in c.name.lower()), "")
    return s


def main():
    now = datetime.now(timezone.utc).isoformat()
    db.users.delete_many({"user_id": INTRUDER["user_id"]})
    db.users.insert_one({"user_id": INTRUDER["user_id"], "email": INTRUDER["email"], "name": "ACL Intruder",
                         "password_hash": bcrypt.hashpw(INTRUDER["pw"].encode(), bcrypt.gensalt()).decode(),
                         "auth_provider": "email", "email_verified": True, "is_admin": False,
                         "earned_badges": [], "created_at": now})
    rid, route_id, ev_id = ("acl_" + uuid.uuid4().hex[:8] for _ in range(3))
    db.car_records.insert_one({"id": rid, "user_id": OWNER, "make": "Ford", "model": "Focus", "collected": True,
                               "vehicle_type": "Car", "notes": "owner notes", "sprite_image": "x", "created_at": now})
    db.routes.insert_one({"id": route_id, "user_id": OWNER, "name": "Owner route", "visibility": "public",
                          "description": "owner desc", "points": [{"lat": 1, "lng": 1}, {"lat": 1.01, "lng": 1.01}],
                          "created_at": now})
    db.events.insert_one({"id": ev_id, "creator_id": OWNER, "title": "Owner meet", "type": "Meet",
                          "location": {"name": "Lot", "lat": 1, "lng": 1},
                          "start_at": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(), "created_at": now})
    s = login(INTRUDER["email"], INTRUDER["pw"])
    attempts = [
        ("PUT", f"/garage/{rid}/notes", {"notes": "hacked"}),
        ("PUT", f"/garage/{rid}/owned", {"owned": True}),
        ("PATCH", f"/garage/{rid}/details", {"make": "Hacked"}),
        ("POST", f"/garage/{rid}/collect", {}),
        ("POST", f"/garage/{rid}/sprite", {}),
        ("POST", f"/garage/{rid}/sprite/cancel", {}),
        ("DELETE", f"/garage/{rid}/sprite", None),
        ("POST", f"/garage/{rid}/scan-photo", {"image_base64": "x"}),
        ("POST", f"/garage/{rid}/share", {}),
        ("DELETE", f"/garage/{rid}", None),
        ("PUT", f"/routes/{route_id}/visibility", {"visibility": "private"}),
        ("PUT", f"/routes/{route_id}/notes", {"notes": "hacked"}),
        ("DELETE", f"/routes/{route_id}", None),
        ("PUT", f"/events/{ev_id}", {"title": "Hacked meet"}),
        ("DELETE", f"/events/{ev_id}", None),
        ("GET", "/admin/users", None),
        ("POST", "/admin/news-sources", {"name": "x", "url": "https://example.com/feed"}),
    ]
    bad = []
    for m, path, body in attempts:
        r = s.request(m, API + path, json=body)
        ok = r.status_code in (401, 403, 404, 405, 422)
        print(("BLOCKED" if ok else "ALLOWED!"), r.status_code, m, path)
        if not ok:
            bad.append((m, path, r.status_code))
    rec, rt, ev = db.car_records.find_one({"id": rid}), db.routes.find_one({"id": route_id}), db.events.find_one({"id": ev_id})
    intact = (rec and rec.get("notes") == "owner notes" and rec.get("make") == "Ford" and
              rt and rt.get("visibility") == "public" and rt.get("description") == "owner desc" and
              ev and ev.get("title") == "Owner meet")
    print("OWNER DATA INTACT:", bool(intact))
    owner = login("mobiletester@example.com", "Mobile1234!")
    r = owner.put(f"{API}/routes/{route_id}/visibility", json={"visibility": "unlisted"})
    print("OWNER CAN EDIT OWN ROUTE:", r.status_code)
    r = owner.delete(f"{API}/events/{ev_id}")
    print("OWNER CAN DELETE OWN EVENT:", r.status_code)
    db.car_records.delete_one({"id": rid}); db.routes.delete_one({"id": route_id}); db.events.delete_one({"id": ev_id})
    db.users.delete_many({"user_id": INTRUDER["user_id"]})
    print("RESULT:", "PASS" if not bad and intact else f"FAIL {bad}")


if __name__ == "__main__":
    main()
