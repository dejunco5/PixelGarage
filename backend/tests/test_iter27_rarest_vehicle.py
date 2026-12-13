"""Iteration 27: `rarest_vehicle` field on GET /api/profile and GET /api/users/{id}/public.

Verifies the AI-rated highest-score non-diecast collected vehicle is picked and
exposed to both endpoints, and that diecast + unrated vehicles are excluded."""
import os
import uuid
from datetime import datetime, timezone

import pytest
import requests
from pymongo import MongoClient

from tests.conftest import login_session

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASS = "Mobile1234!"

PNG_B64 = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwC"
    "AAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


@pytest.fixture(scope="module")
def member_session():
    s = login_session(MEMBER_EMAIL, MEMBER_PASS)
    return s


@pytest.fixture(scope="module")
def seeded_ids(member_session):
    """Seed 3 TEST_ car_records for the member: score 40, 96, and a diecast 99.
    Expected: rarest_vehicle resolves to the score-96 record; diecast excluded."""
    uid = member_session.user_id  # type: ignore[attr-defined]
    client = MongoClient(MONGO_URL)
    db = client[DB_NAME]
    now = datetime.now(timezone.utc).isoformat()
    base = {
        "user_id": uid,
        "vehicle_type": "Car",
        "collected": True,
        "owned": True,
        "created_at": now,
        "original_image": PNG_B64,
        "sprite_image": PNG_B64,
    }
    ids = {
        "low": str(uuid.uuid4()),
        "high": str(uuid.uuid4()),
        "diecast": str(uuid.uuid4()),
    }
    docs = [
        {**base, "id": ids["low"], "make": "TEST_Honda", "model": "TEST_Civic",
         "year": 2010, "rarity_score": 40, "rarity_reason": "TEST low score"},
        {**base, "id": ids["high"], "make": "TEST_Ferrari", "model": "TEST_F40",
         "year": 1989, "rarity_score": 96, "rarity_reason": "TEST legendary rarity reason"},
        {**base, "id": ids["diecast"], "make": "TEST_Hotwheels", "model": "TEST_Mini",
         "year": 2020, "rarity_score": 99, "rarity_reason": "TEST diecast excluded",
         "vehicle_type": "Car", "is_toy": True},
    ]
    db.car_records.insert_many(docs)
    try:
        client.close()
    except Exception:
        pass
    yield {"user_id": uid, "ids": ids}
    # cleanup only the ids this test created
    client = MongoClient(MONGO_URL)
    client[DB_NAME].car_records.delete_many({"id": {"$in": list(ids.values())}})
    client.close()


# --- GET /api/profile.rarest_vehicle ---
def test_profile_returns_rarest_vehicle_highest_score(member_session, seeded_ids):
    r = member_session.get(f"{BASE_URL}/api/profile")
    assert r.status_code == 200, r.text
    data = r.json()
    assert "rarest_vehicle" in data, "profile response missing rarest_vehicle key"
    rv = data["rarest_vehicle"]
    assert rv is not None, "expected rarest_vehicle to be populated after seeding"
    # must be the score-96 Ferrari, NOT the diecast (99) nor the low-score Honda (40)
    assert rv["id"] == seeded_ids["ids"]["high"], f"wrong vehicle picked: {rv}"
    assert rv["make"] == "TEST_Ferrari"
    assert rv["model"] == "TEST_F40"
    assert rv["year"] == 1989
    assert rv["sprite_image"] == PNG_B64
    # rarity sub-object shape
    rarity = rv["rarity"]
    assert rarity["score"] == 96
    assert rarity["tier"] == "mythic"  # >=95 per rarity.py
    assert rarity["reason"] == "TEST legendary rarity reason"


def test_profile_excludes_diecast_even_if_highest(member_session, seeded_ids):
    r = member_session.get(f"{BASE_URL}/api/profile")
    rv = r.json()["rarest_vehicle"]
    # the diecast had the single highest score (99) but must be excluded
    assert rv["id"] != seeded_ids["ids"]["diecast"]
    assert rv["rarity"]["score"] == 96


# --- GET /api/users/{id}/public.rarest_vehicle ---
def test_public_profile_returns_rarest_vehicle(member_session, seeded_ids):
    uid = seeded_ids["user_id"]
    r = member_session.get(f"{BASE_URL}/api/users/{uid}/public")
    assert r.status_code == 200, r.text
    data = r.json()
    assert "rarest_vehicle" in data
    rv = data["rarest_vehicle"]
    assert rv is not None
    assert rv["id"] == seeded_ids["ids"]["high"]
    assert rv["rarity"]["score"] == 96
    assert rv["rarity"]["tier"] == "mythic"
    assert rv["rarity"]["reason"] == "TEST legendary rarity reason"


def test_public_profile_rarest_vehicle_anonymous(seeded_ids):
    """Anonymous viewer still sees the public rarest_vehicle (public profile)."""
    uid = seeded_ids["user_id"]
    r = requests.get(f"{BASE_URL}/api/users/{uid}/public")
    assert r.status_code == 200, r.text
    rv = r.json().get("rarest_vehicle")
    assert rv is not None
    assert rv["id"] == seeded_ids["ids"]["high"]


# --- null path: freshly registered user with no AI-rated vehicles ---
def test_profile_rarest_vehicle_null_when_no_ai_rated(fresh_user_client):
    r = fresh_user_client.get(f"{BASE_URL}/api/profile")
    assert r.status_code == 200
    body = r.json()
    assert "rarest_vehicle" in body
    assert body["rarest_vehicle"] is None


def test_public_profile_rarest_vehicle_null_when_no_ai_rated(fresh_user_client):
    uid = fresh_user_client.user_id  # type: ignore[attr-defined]
    r = requests.get(f"{BASE_URL}/api/users/{uid}/public")
    assert r.status_code == 200
    assert r.json().get("rarest_vehicle") is None


# --- regression: profile and public profile still return their established fields ---
def test_profile_regression_core_fields_present(member_session):
    r = member_session.get(f"{BASE_URL}/api/profile")
    assert r.status_code == 200
    body = r.json()
    for k in ("user", "stats", "badges", "level"):
        assert k in body, f"missing top-level key {k} on /api/profile"


def test_public_profile_regression_core_fields_present(member_session, seeded_ids):
    uid = seeded_ids["user_id"]
    r = member_session.get(f"{BASE_URL}/api/users/{uid}/public")
    body = r.json()
    for k in ("user_id", "name", "badges", "owned_vehicles", "total_collected"):
        assert k in body, f"missing top-level key {k} on public profile"
