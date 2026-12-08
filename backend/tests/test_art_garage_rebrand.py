"""Backend regression for the PixelGarage -> Art Garage rebrand.

Verifies:
  * GET /api/ root returns {"message": "Art Garage API"}
  * Share OG HTML endpoints (/api/s/{id}, /api/gs/{id}) render with brand
    "Art Garage" (og:site_name) and contain no visible "PixelGarage" string.
  * Existing community/feed endpoints still 200.
"""
import os
import re
import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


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

    def test_share_sprite_og_html(self, session):
        # Find an existing shared record via the public feed.
        feed = session.get(f"{BASE_URL}/api/feed?limit=20").json()
        # We need a share_id; the share route only returns 200 for records
        # that have one, so we try /api/s/{id} after issuing a share only if
        # we already see a record with a sprite_image & non-owner-locked flag.
        # Prefer seed share id from DB fallback via known Mazda record.
        # Instead, call the share endpoint for one of the owner's records.
        # Grab the known share id via DB-independent path: use the feed and
        # construct share by visiting /api/share/{share_id} after POST isn't
        # possible without auth. So we rely on the already-seeded share id
        # exposed via the garage share endpoint for mobiletester.
        # Known share id from seed data (iteration context):
        share_id = "1gMl6shd0mk"
        r = session.get(f"{BASE_URL}/api/s/{share_id}")
        assert r.status_code == 200, r.status_code
        html = r.text
        assert re.search(r'og:site_name"\s+content="Art Garage"', html), html[:400]
        assert "Art Garage" in html
        _assert_no_pixelgarage_visible(html)

    def test_garage_share_og_html(self, session):
        share_id = "UUJMjUJNwyg"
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
