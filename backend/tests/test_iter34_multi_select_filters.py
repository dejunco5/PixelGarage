"""Backend regression for iter34 multi-select category filters.

Verifies that /feed, /garage, /routes, /routes/feed, /encyclopedia accept
comma-separated category ids and return the UNION (OR within group,
AND across groups).
"""
import os
import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASSWORD = "Mobile1234!"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": MEMBER_EMAIL, "password": MEMBER_PASSWORD}, timeout=20)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text[:200]}"
    # CSRF double-submit for web cookie auth
    csrf = s.cookies.get("csrf_token")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf})
    return s


# --------- /feed multi-select ---------

def test_feed_single_car(session):
    r = session.get(f"{BASE_URL}/api/feed", params={"type": "Car", "limit": 50}, timeout=20)
    assert r.status_code == 200
    types = {d.get("vehicle_type") or "Car" for d in r.json()}
    assert types.issubset({"Car"}), f"expected only Car, got {types}"


def test_feed_single_truck(session):
    r = session.get(f"{BASE_URL}/api/feed", params={"type": "Truck", "limit": 50}, timeout=20)
    assert r.status_code == 200
    data = r.json()
    types = {d.get("vehicle_type") for d in data}
    assert types == {"Truck"} or not data, f"expected only Truck, got {types}"


def test_feed_union_car_truck(session):
    r_car = session.get(f"{BASE_URL}/api/feed", params={"type": "Car", "limit": 50}, timeout=20)
    r_truck = session.get(f"{BASE_URL}/api/feed", params={"type": "Truck", "limit": 50}, timeout=20)
    r_both = session.get(f"{BASE_URL}/api/feed", params={"type": "Car,Truck", "limit": 50}, timeout=20)
    assert r_both.status_code == 200
    car_ids = {d["id"] for d in r_car.json()}
    truck_ids = {d["id"] for d in r_truck.json()}
    both_ids = {d["id"] for d in r_both.json()}
    assert both_ids >= (car_ids | truck_ids), (
        f"union mismatch: car={len(car_ids)} truck={len(truck_ids)} "
        f"both={len(both_ids)} missing={(car_ids|truck_ids)-both_ids}"
    )
    both_types = {d.get("vehicle_type") or "Car" for d in r_both.json()}
    assert both_types.issubset({"Car", "Truck"}), f"unexpected types: {both_types}"


def test_feed_all_equivalent_to_default(session):
    r_all = session.get(f"{BASE_URL}/api/feed", params={"type": "all", "limit": 50}, timeout=20)
    r_def = session.get(f"{BASE_URL}/api/feed", params={"limit": 50}, timeout=20)
    assert r_all.status_code == 200 and r_def.status_code == 200
    assert {d["id"] for d in r_all.json()} == {d["id"] for d in r_def.json()}


def test_feed_trait_any_token(session):
    """__any__ in a group means field present/non-empty."""
    r = session.get(f"{BASE_URL}/api/feed", params={"trait": "__any__", "limit": 50}, timeout=20)
    assert r.status_code == 200
    for d in r.json():
        tr = d.get("traits")
        assert tr and len(tr) > 0, f"expected non-empty traits, got {tr}"


def test_feed_multi_trait_union(session):
    """Multiple traits => records matching any."""
    # first discover 2 trait ids actually in the feed
    tc = session.get(f"{BASE_URL}/api/feed/trait-counts", timeout=20).json().get("counts", {})
    traits = list(tc.keys())
    if len(traits) < 2:
        pytest.skip("not enough trait variety in preview data")
    a, b = traits[0], traits[1]
    r = session.get(f"{BASE_URL}/api/feed", params={"trait": f"{a},{b}", "limit": 50}, timeout=20)
    assert r.status_code == 200
    for d in r.json():
        tr = set(d.get("traits") or [])
        assert tr & {a, b}, f"record {d['id']} has traits {tr}, expected intersection with {a,b}"


# --------- /garage multi-select ---------

def test_garage_union_type(session):
    """Garage multi-select type accepts comma list."""
    r_all = session.get(f"{BASE_URL}/api/garage", params={"type": "all", "limit": 50}, timeout=20)
    assert r_all.status_code == 200
    r_multi = session.get(f"{BASE_URL}/api/garage",
                          params={"type": "Car,Truck,Motorcycle", "limit": 50}, timeout=20)
    assert r_multi.status_code == 200
    types = {d.get("vehicle_type") or "Car" for d in r_multi.json()}
    assert types.issubset({"Car", "Truck", "Motorcycle"}), f"unexpected: {types}"


# --------- /routes multi-select (own routes) ---------

def test_routes_multi_source(session):
    r = session.get(f"{BASE_URL}/api/routes",
                    params={"source": "live,imported", "limit": 50}, timeout=20)
    assert r.status_code == 200
    for d in r.json():
        assert d.get("source") in {"live", "imported"}, d.get("source")


def test_routes_feed_multi_tag_union(session):
    """Routes feed: tag=scenic,coastal => tags array intersects."""
    r = session.get(f"{BASE_URL}/api/routes/feed",
                    params={"tag": "scenic,coastal", "limit": 50}, timeout=20)
    assert r.status_code == 200
    for d in r.json():
        tags = set(d.get("tags") or [])
        if tags:
            assert tags & {"scenic", "coastal"}, f"route tags {tags} don't intersect scenic/coastal"


# --------- /encyclopedia multi-select ---------

def test_encyclopedia_multi_type_union(session):
    r_car = session.get(f"{BASE_URL}/api/encyclopedia",
                        params={"type": "Car", "limit": 50}, timeout=20).json()
    r_truck = session.get(f"{BASE_URL}/api/encyclopedia",
                          params={"type": "Truck", "limit": 50}, timeout=20).json()
    r_both = session.get(f"{BASE_URL}/api/encyclopedia",
                         params={"type": "Car,Truck", "limit": 50}, timeout=20)
    assert r_both.status_code == 200
    types_both = {d.get("vehicle_type") for d in r_both.json()}
    assert types_both.issubset({"Car", "Truck"}), f"got {types_both}"
    # if both single-type queries returned results, union must include both types
    if r_car and r_truck:
        assert {"Car", "Truck"} <= types_both or len(r_both.json()) >= min(len(r_car), len(r_truck))


def test_encyclopedia_multi_make_union(session):
    # Pick 2 makes with results
    mc = session.get(f"{BASE_URL}/api/encyclopedia/make-counts", timeout=20).json().get("counts", {})
    makes = list(mc.keys())
    if len(makes) < 2:
        pytest.skip("not enough make variety")
    a, b = makes[0], makes[1]
    r = session.get(f"{BASE_URL}/api/encyclopedia",
                    params={"make": f"{a},{b}", "limit": 50}, timeout=20)
    assert r.status_code == 200
    seen = {d.get("make") for d in r.json()}
    assert seen.issubset({a, b}), f"unexpected makes: {seen}"


# --------- AND across groups ---------

def test_feed_type_and_trait_AND_across_groups(session):
    """type=Car,Truck + trait=__any__ => must satisfy BOTH conditions."""
    r = session.get(f"{BASE_URL}/api/feed",
                    params={"type": "Car,Truck", "trait": "__any__", "limit": 50}, timeout=20)
    assert r.status_code == 200
    for d in r.json():
        vt = d.get("vehicle_type") or "Car"
        assert vt in {"Car", "Truck"}, vt
        assert d.get("traits"), f"expected non-empty traits for {d['id']}"
