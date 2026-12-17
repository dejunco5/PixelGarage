"""Phase 14: place name stored once at save (REQ-169..172); since Phase 19 the save returns at once and the name is
filled in the background through the shared Nominatim limiter, so the test polls the stored record (the REQ-173 "#N trending" pill was removed in small batch 2).
The isolated test server stubs the reverse lookup (scripts/backend_test_server.py): lat/lng 0,0 = failed lookup."""
import base64
from conftest import post_capture
import time
import io
from datetime import datetime, timezone

from PIL import Image

from test_phase12 import API, _db, _users, _run, _cleanup_user


def _img():
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), (180, 30, 30)).save(buf, "JPEG")
    return base64.b64encode(buf.getvalue()).decode()


def test_place_name_stored_once_at_save():
    emails, (s,) = _users(1)
    try:
        base = {"vehicle_type": "Car", "make": "Volvo", "model": "240"}

        def save(**extra):  # capture + keep (each capture replaces the previous uncollected draft)
            r = post_capture(s, _img(), API[:-4], **{**base, **extra})
            assert r.status_code == 200, r.text
            assert s.post(f"{API}/garage/{r.json()['record']['id']}/collect", json={}).status_code == 200
            rec = r.json()["record"]
            for _ in range(40):  # background fill (Phase 19)
                got = {g["id"]: g for g in s.get(f"{API}/garage").json()}.get(rec["id"]) or rec
                if got.get("place_name") or not got.get("place_pending"):
                    return got
                time.sleep(0.25)
            return got

        exact = save(lat=37.7793, lng=-122.4192)
        assert exact["place_name"] == "Testville 37.78, TS" and exact["location_precision"] == "exact"
        obsc = save(lat=37.7793, lng=-122.4192, location_precision="obscured")
        # Looked up from the fuzzed coordinates (what the info page reverse-geocodes), never the exact spot.
        assert obsc["location_precision"] == "obscured" and obsc["place_name"] == f"Testville {obsc['lat']:.2f}, TS"
        assert save(lat=0.0, lng=0.0)["place_name"] is None  # lookup failed: saved normally, no place
        assert save()["place_name"] is None
        garage = {r["id"]: r for r in s.get(f"{API}/garage").json()}  # stored on the vehicle; cards need no lookup
        assert garage[exact["id"]]["place_name"] == "Testville 37.78, TS" and garage[obsc["id"]]["place_name"] == obsc["place_name"]
    finally:
        for e in emails:
            _run(_cleanup_user(e))

