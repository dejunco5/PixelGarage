import requests

from conftest import seed_car_record


def test_geo_proxy_requires_sign_in(base_url):
    assert requests.get(f"{base_url}/api/geo/reverse", params={"lat": 37.77, "lng": -122.41}, timeout=15).status_code == 401
    assert requests.get(f"{base_url}/api/geo/search", params={"q": "paris"}, timeout=15).status_code == 401


def test_geo_proxy_open_to_signed_in(base_url, fresh_user_client):
    r = fresh_user_client.get(f"{base_url}/api/geo/search", params={"q": "zz"}, timeout=20)
    assert r.status_code not in (401, 403)


def test_guest_feed_carries_stored_place_name(base_url, fresh_user_client):
    me = fresh_user_client.get(f"{base_url}/api/auth/me", timeout=15).json()
    uid = me.get("user_id") or me.get("user", {}).get("user_id")
    doc = seed_car_record(uid, visibility="public", lat=48.86, lng=2.35, location_precision="obscured",
                          place_name="Paris, Île-de-France", geo={"type": "Point", "coordinates": [2.35, 48.86]})
    items = requests.get(f"{base_url}/api/feed", params={"limit": 50}, timeout=20).json()
    items = items.get("items", items) if isinstance(items, dict) else items
    mine = next(i for i in items if i["id"] == doc["id"])
    assert mine["place_name"] == "Paris, Île-de-France"
    assert mine["location_precision"] == "obscured"
