import time
import uuid

import httpx
from conftest import API


def _articles():
    r = httpx.get(f"{API}/news", timeout=60)
    assert r.status_code == 200
    return r.json()["articles"]


def test_news_keeps_serving_after_source_edit(admin):
    created = None
    n_before = len(_articles())
    if n_before == 0:
        # Isolated runner: the default feeds are unreachable (no live network), so add a source on a
        # reserved .example host, which the test backend serves a canned RSS feed for.
        r = admin.post("/admin/news-sources", json={"name": f"tscheck news {uuid.uuid4().hex[:6]}",
                                                    "url": f"https://tscheck-{uuid.uuid4().hex[:8]}.example/rss",
                                                    "vehicle_type": "Car"}, timeout=30)
        assert r.status_code == 200, r.text
        created = r.json()["id"]
        for _ in range(30):
            n_before = len(_articles())
            if n_before:
                break
            time.sleep(1)
    try:
        assert n_before > 0, "no articles to begin with"
        srcs = admin.get("/admin/news-sources").json()
        order = [s["id"] for s in sorted(srcs, key=lambda s: s.get("sort_order", 0))]
        # no-op edit (same order) — still invalidates the news cache, real data unchanged
        r = admin.post("/admin/news-sources/reorder", json={"order": order})
        assert r.status_code == 200, r.text
        for _ in range(3):
            arts = _articles()
            print("articles before", n_before, "right after edit", len(arts))
            assert len(arts) > 0, "news empty right after source edit"
    finally:
        if created:
            admin.post(f"/admin/news-sources/{created}/delete", timeout=15)
