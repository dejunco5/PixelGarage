"""Backend regression for the PixelGarage -> Art Garage rebrand.

Verifies:
  * GET /api/ root returns {"message": "Art Garage API"}
  * Share OG HTML endpoints (/api/s/{id}, /api/gs/{id}) render with brand
    "Art Garage" (og:site_name) and contain no visible "PixelGarage" string.
  * Existing community/feed endpoints still 200.
"""
import os
import re
import uuid

import pytest
import requests
from pymongo import MongoClient

from conftest import DB_NAME, MONGO_URL, seed_car_record

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


@pytest.fixture(scope="module")
def shared():
    """Self-seeded owner with one shared sprite and a one-vehicle shared garage."""
    db = MongoClient(MONGO_URL)[DB_NAME]
    uid, share_id, gshare = f"user_{uuid.uuid4().hex[:12]}", uuid.uuid4().hex[:11], uuid.uuid4().hex[:11]
    db.users.insert_one({"user_id": uid, "email": f"rebrand_{uid}@example.com", "name": "TEST Rebrand",
                         "email_verified": True, "garage_share_id": gshare})
    rec = seed_car_record(uid, make="Mazda", model="MX-5", year="1990", share_id=share_id)
    db.users.update_one({"user_id": uid}, {"$set": {"garage_share_records": [rec["id"]]}})
    yield {"share_id": share_id, "garage_share_id": gshare}
    db.car_records.delete_many({"user_id": uid})
    db.users.delete_one({"user_id": uid})


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Accept": "application/json"})
    return s


def _assert_no_pixelgarage_visible(html: str):
    # "PixelGarage" must not appear anywhere visible in the OG HTML;
    # style name "Pixel Art" is still allowed.
    assert "PixelGarage" not in html, "Visible 'PixelGarage' text found in share HTML"
    assert "pixel-art sprite" not in html.lower()


class TestArtGarageBranding:
    def test_api_root_message(self, session):
        r = session.get(f"{BASE_URL}/api/")
        assert r.status_code == 200
        data = r.json()
        assert data.get("message") == "Art Garage API", f"Got: {data}"

    def test_share_sprite_og_html(self, session, shared):
        share_id = shared["share_id"]
        r = session.get(f"{BASE_URL}/api/s/{share_id}")
        assert r.status_code == 200, r.status_code
        html = r.text
        assert re.search(r'og:site_name"\s+content="Art Garage"', html), html[:400]
        assert "Art Garage" in html
        _assert_no_pixelgarage_visible(html)

    def test_garage_share_og_html(self, session, shared):
        share_id = shared["garage_share_id"]
        r = session.get(f"{BASE_URL}/api/gs/{share_id}")
        assert r.status_code == 200, r.status_code
        html = r.text
        assert re.search(r'og:site_name"\s+content="Art Garage"', html), html[:400]
        assert "rendered 1 vehicle into artwork on Art Garage" in html
        _assert_no_pixelgarage_visible(html)


class TestCommunityRegression:
    @pytest.mark.parametrize("path", [
        "api/feed?limit=3",
        "api/feed/style-counts",
        "api/feed/type-counts",
        "api/community/stats",
        "api/community/style-trends",
        "api/community/leaderboards",
        "api/community/rarest",
    ])
    def test_endpoint_200(self, session, path):
        r = session.get(f"{BASE_URL}/{path}")
        assert r.status_code == 200, f"{path} -> {r.status_code}: {r.text[:200]}"

    def test_style_trends_shape(self, session):
        r = session.get(f"{BASE_URL}/api/community/style-trends")
        assert r.status_code == 200
        data = r.json()
        assert "window" in data
        assert "styles" in data
        assert "total" in data
        assert isinstance(data["styles"], list)
