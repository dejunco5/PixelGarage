"""Iter 24: verify all control-bar-driven endpoints accept q/sort/source/type."""
import os
import uuid
import requests
import pytest

from conftest import register_and_verify, login_session, _run, _cleanup_user

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')


@pytest.fixture(scope="module")
def session():
    # Self-seeded throwaway account — the old demo@pixelgarage.app account was
    # permanently removed. These tests only assert 200/shape, not specific
    # pre-existing content, so a bare fresh account is sufficient.
    email = f"controlbar_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    register_and_verify(email, name="TEST Control Bar")
    s = login_session(email)
    yield s
    _run(_cleanup_user(email))


class TestFeedControls:
    def test_feed_basic(self, session):
        r = session.get(f"{BASE_URL}/api/feed?limit=5&skip=0&q=&type=all&sort=newest")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_feed_search_and_sort(self, session):
        r = session.get(f"{BASE_URL}/api/feed?limit=10&skip=0&q=car&type=all&sort=oldest")
        assert r.status_code == 200

    def test_feed_type_filter(self, session):
        r = session.get(f"{BASE_URL}/api/feed?limit=10&skip=0&q=&type=Car&sort=make")
        assert r.status_code == 200

    def test_feed_suggest(self, session):
        r = session.get(f"{BASE_URL}/api/feed/suggest?q=to")
        assert r.status_code == 200


class TestGarageControls:
    def test_garage_basic(self, session):
        r = session.get(f"{BASE_URL}/api/garage?type=all&sort=newest&q=&skip=0&limit=5")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_garage_type_counts(self, session):
        r = session.get(f"{BASE_URL}/api/garage/type-counts?q=")
        assert r.status_code == 200
        data = r.json()
        assert "counts" in data and "total" in data

    def test_garage_suggest(self, session):
        r = session.get(f"{BASE_URL}/api/garage/suggest?q=a")
        assert r.status_code == 200


class TestRoutesControls:
    def test_my_routes_defaults(self, session):
        r = session.get(f"{BASE_URL}/api/routes?sort=newest&source=all")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    @pytest.mark.parametrize("sort", ["newest", "oldest", "longest", "shortest"])
    def test_my_routes_sorts(self, session, sort):
        r = session.get(f"{BASE_URL}/api/routes?sort={sort}&source=all")
        assert r.status_code == 200

    @pytest.mark.parametrize("source", ["all", "live", "manual", "gpx"])
    def test_my_routes_sources(self, session, source):
        r = session.get(f"{BASE_URL}/api/routes?sort=newest&source={source}")
        assert r.status_code == 200

    def test_my_routes_search(self, session):
        r = session.get(f"{BASE_URL}/api/routes?sort=newest&source=all&q=coast")
        assert r.status_code == 200

    def test_routes_feed_basic(self, session):
        r = session.get(f"{BASE_URL}/api/routes/feed?sort=newest&source=all")
        assert r.status_code == 200

    @pytest.mark.parametrize("sort", ["newest", "oldest", "longest", "shortest"])
    def test_routes_feed_sorts(self, session, sort):
        r = session.get(f"{BASE_URL}/api/routes/feed?sort={sort}&source=all")
        assert r.status_code == 200

    def test_routes_feed_search(self, session):
        r = session.get(f"{BASE_URL}/api/routes/feed?sort=newest&source=all&q=demo")
        assert r.status_code == 200

    def test_routes_suggest(self, session):
        r = session.get(f"{BASE_URL}/api/routes/suggest?q=c")
        assert r.status_code == 200

    def test_routes_feed_suggest(self, session):
        r = session.get(f"{BASE_URL}/api/routes/feed/suggest?q=c")
        assert r.status_code == 200
