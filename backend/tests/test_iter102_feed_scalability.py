"""Backend regression for the scalability refactor:
- Feed keyset pagination (newest sort via before/before_id)
- Feed sorts still function (newest, oldest, make, nearest)
- Feed filter count endpoints (type/trait/livery/color/trim) — cached
- Discover: /community/rarest and /community/top-hearts — cached
- Community pulse (stats) + leaderboards still work
- Account export streams a valid zip
"""
import io
import zipfile
import pytest
from conftest import download_export


# ---------- /feed newest keyset pagination ----------
class TestFeedKeysetPagination:
    def test_feed_newest_returns_items(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed?limit=3&sort=newest")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)

    def test_keyset_page_2_has_no_overlap(self, demo_client, base_url):
        """Fetch page-1 (limit 1) then page-2 using created_at,id cursor.
        Assert the second page has no ids in common with the first (or is
        legitimately empty because the demo DB is sparse)."""
        r1 = demo_client.get(f"{base_url}/api/feed?limit=1&sort=newest")
        assert r1.status_code == 200
        page1 = r1.json()
        if not page1:
            pytest.skip("Feed is empty in this environment — pagination not exercisable")
        last = page1[-1]
        assert "id" in last and "created_at" in last
        before = last["created_at"]
        before_id = last["id"]
        r2 = demo_client.get(
            f"{base_url}/api/feed?limit=5&sort=newest"
            f"&before={before}&before_id={before_id}"
        )
        assert r2.status_code == 200
        page2 = r2.json()
        # If page2 non-empty, must not contain the page1 id
        page1_ids = {x["id"] for x in page1}
        page2_ids = {x["id"] for x in page2}
        assert page1_ids.isdisjoint(page2_ids), (
            f"Duplicate id across pages: {page1_ids & page2_ids}"
        )

    def test_keyset_ordering_descending(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed?limit=10&sort=newest")
        assert r.status_code == 200
        data = r.json()
        if len(data) < 2:
            pytest.skip("Not enough items to verify ordering")
        created = [d.get("created_at") or "" for d in data]
        assert created == sorted(created, reverse=True), "newest sort not descending"


# ---------- Feed sorts ----------
class TestFeedSorts:
    @pytest.mark.parametrize("sort", ["newest", "oldest", "make"])
    def test_sort_status_ok(self, demo_client, base_url, sort):
        r = demo_client.get(f"{base_url}/api/feed?limit=5&sort={sort}")
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_load_more_skip_for_non_newest(self, demo_client, base_url):
        """Non-newest sorts still use skip. Verify skip works without error."""
        r1 = demo_client.get(f"{base_url}/api/feed?limit=2&sort=oldest&skip=0")
        r2 = demo_client.get(f"{base_url}/api/feed?limit=2&sort=oldest&skip=2")
        assert r1.status_code == 200 and r2.status_code == 200

    def test_nearest_sort_does_not_crash(self, demo_client, base_url):
        """$geoNear path — even with no located records the endpoint must not
        500. Empty result is legitimately valid for the demo DB."""
        r = demo_client.get(
            f"{base_url}/api/feed?limit=5&sort=nearest&lat=37.7749&lng=-122.4194"
        )
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)


# ---------- Feed filters & counts ----------
class TestFeedFiltersAndCounts:
    @pytest.mark.parametrize("endpoint", [
        "/feed/type-counts",
        "/feed/trait-counts",
        "/feed/livery-counts",
        "/feed/color-counts",
        "/feed/trim-counts",
    ])
    def test_count_endpoint_ok(self, demo_client, base_url, endpoint):
        r = demo_client.get(f"{base_url}/api{endpoint}")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "counts" in data and isinstance(data["counts"], dict)
        assert "total" in data

    def test_count_endpoints_respect_search(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed/type-counts?q=zzznomatch")
        assert r.status_code == 200
        d = r.json()
        assert d["total"] == 0
        assert d["counts"] == {}

    def test_filter_by_type_returns_only_that_type(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed?limit=10&type=Car")
        assert r.status_code == 200
        for d in r.json():
            vt = d.get("vehicle_type") or "Car"
            assert vt == "Car"

    def test_search_query_returns_ok(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed?limit=5&q=jeep")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# ---------- Discover: rarest + top-hearts (cached) ----------
class TestDiscoverAggregations:
    def test_rarest(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/community/rarest?limit=6")
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_top_hearts(self, demo_client, base_url):
        # NOTE: path is /community/top-hearts (NOT /loved)
        r = demo_client.get(f"{base_url}/api/community/top-hearts?limit=6")
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_community_stats(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/community/stats")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "total_scans" in data
        assert isinstance(data["total_scans"], int)

    def test_community_leaderboards(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/community/leaderboards")
        assert r.status_code == 200, r.text
        data = r.json()
        for k in ("collectors", "explorers", "diverse", "spotters", "badges", "quests", "me"):
            assert k in data, f"missing leaderboard key: {k}"


# ---------- Account export ----------
class TestAccountExport:
    def test_export_returns_valid_zip(self, demo_client, base_url):
        # Export is an async job now (start -> poll -> download).
        body = download_export(demo_client, base_url)
        assert body, "empty export body"
        # Validate the returned bytes are a real zip file
        with zipfile.ZipFile(io.BytesIO(body)) as zf:
            names = zf.namelist()
            assert names, "zip has no entries"
            bad = zf.testzip()
            assert bad is None, f"corrupt entry in export zip: {bad}"


# ---------- General regression: unauthenticated / basic endpoints ----------
class TestGeneralRegression:
    def test_map_points(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/map/points")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_feed_suggest(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/feed/suggest?q=a")
        assert r.status_code == 200
