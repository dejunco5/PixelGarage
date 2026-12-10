"""Car news feed: fetch, parse, dedup, and cache articles from a set of RSS
feeds managed via the admin panel (db.news_sources).

Read-only, public content — no per-user state. Results are cached as one
merged/sorted batch via core.cache.cached() so a burst of requests during a
cache miss collapses into a single round of fetches.
"""
import asyncio
import hashlib
import json
import logging
import re
from datetime import datetime, timezone

import feedparser
import httpx

from core import cache as cache_mod
from core.config import GOOGLE_DEDUP_MODEL
from core.db import db
from core.executors import run_io
from services.gemini_client import generate_text

logger = logging.getLogger("news")

CACHE_TTL = 1800  # 30 min — "fresh" window
STALE_TTL = 86400  # 24 h — last-good copy served instantly while a refresh runs
WARM_INTERVAL = 1500  # 25 min — background warmer cadence (refreshes before TTL expiry)
REFRESH_GATE_TTL = 150  # cross-replica single-flight window for a rebuild
FETCH_TIMEOUT = 10
ENTRIES_PER_SOURCE = 15
MAX_ARTICLES_PER_TYPE = 150
MAX_DEDUP_TITLES = 200  # cap titles sent to the LLM classifier so the prompt can't run unbounded
DEDUP_TIMEOUT = 25  # seconds; fall back to no-merge if the classifier is slow

_STALE_KEY = "news:feed:stale"
_FRESH_KEY = "news:feed"
_REFRESH_GATE = "news:refreshing"
_refresh_task = None  # in-process guard so one worker spawns at most one rebuild at a time

_DEDUP_SYSTEM_PROMPT = "You are a precise news-deduplication classifier for a car-news aggregator."

# Seed payload for db.news_sources (backend/server.py's startup upserts each
# of these by id, so later additions here land on next restart without
# clobbering existing admin edits) — NOT read by the fetch pipeline directly
# afterward; see _get_sources().
DEFAULT_SOURCES = [
    {"id": "motor1", "name": "Motor1", "url": "https://www.motor1.com/rss/articles/all/", "sort_order": 0, "vehicle_type": "Car"},
    {"id": "thedrive", "name": "The Drive", "url": "https://www.thedrive.com/feed", "sort_order": 1, "vehicle_type": "Car"},
    {"id": "caranddriver", "name": "Car and Driver", "url": "https://www.caranddriver.com/rss/all.xml/", "sort_order": 2, "vehicle_type": "Car"},
    {"id": "insideevs", "name": "InsideEVs", "url": "https://insideevs.com/rss/articles/all/", "sort_order": 3, "vehicle_type": "Car"},
    {"id": "carscoops", "name": "Carscoops", "url": "https://www.carscoops.com/feed/", "sort_order": 4, "vehicle_type": "Car"},
    {"id": "autoexpress", "name": "Auto Express", "url": "https://www.autoexpress.co.uk/feed/all", "sort_order": 5, "vehicle_type": "Car"},
    {"id": "autocar", "name": "Autocar", "url": "https://www.autocar.co.uk/rss", "sort_order": 6, "vehicle_type": "Car"},
    {"id": "roadandtrack", "name": "Road & Track", "url": "https://www.roadandtrack.com/rss/all.xml/", "sort_order": 7, "vehicle_type": "Car"},
    {"id": "octane", "name": "Octane", "url": "https://www.octane-magazine.com/feed/", "sort_order": 8, "vehicle_type": "Car"},
    {"id": "racer", "name": "RACER", "url": "https://racer.com/feed/", "sort_order": 9, "vehicle_type": "Car"},
    {"id": "hagerty", "name": "Hagerty", "url": "https://www.hagerty.com/media/feed/", "sort_order": 10, "vehicle_type": "Car"},
    {"id": "rideapart", "name": "RideApart", "url": "https://www.rideapart.com/rss/articles/all/", "sort_order": 11, "vehicle_type": "Motorcycle"},
    {"id": "visordown", "name": "Visordown", "url": "https://www.visordown.com/rss", "sort_order": 12, "vehicle_type": "Motorcycle"},
    {"id": "electricbikereport", "name": "Electric Bike Report", "url": "https://electricbikereport.com/feed/", "sort_order": 13, "vehicle_type": "Scooter"},
    {"id": "roadcc", "name": "road.cc", "url": "https://road.cc/feed", "sort_order": 14, "vehicle_type": "Bicycle"},
    {"id": "velonews", "name": "VeloNews", "url": "https://velo.outsideonline.com/feed/", "sort_order": 15, "vehicle_type": "Bicycle"},
    {"id": "cdllife", "name": "CDLLife", "url": "https://cdllife.com/feed/", "sort_order": 16, "vehicle_type": "Truck"},
    {"id": "landline", "name": "Land Line", "url": "https://landline.media/feed/", "sort_order": 17, "vehicle_type": "Truck"},
    {"id": "fleetworld", "name": "Fleet World", "url": "https://www.fleetworld.co.uk/feed/", "sort_order": 19, "vehicle_type": "Van"},
    {"id": "buscoachbuyer", "name": "Bus & Coach Buyer", "url": "https://www.busandcoachbuyer.com/feed/", "sort_order": 20, "vehicle_type": "Bus"},
    {"id": "equipmentworld", "name": "Equipment World", "url": "https://www.equipmentworld.com/feed", "sort_order": 21, "vehicle_type": "Utility"},
    {"id": "compactequip", "name": "Compact Equipment", "url": "https://compactequip.com/feed/", "sort_order": 22, "vehicle_type": "Utility"},
    {"id": "farmprogress", "name": "Farm Progress", "url": "https://www.farmprogress.com/rss.xml", "sort_order": 23, "vehicle_type": "Tractor"},
    {"id": "agdaily", "name": "AgDaily", "url": "https://www.agdaily.com/feed/", "sort_order": 24, "vehicle_type": "Tractor"},
    {"id": "powersportsbusiness", "name": "Powersports Business", "url": "https://powersportsbusiness.com/feed/", "sort_order": 25, "vehicle_type": "Recreation"},
    {"id": "snowmobile", "name": "Snowmobile.com", "url": "https://www.snowmobile.com/feed", "sort_order": 26, "vehicle_type": "Recreation"},
    {"id": "boatingmag", "name": "Boating Mag", "url": "https://www.boatingmag.com/feed/", "sort_order": 27, "vehicle_type": "Boat"},
    {"id": "yachting", "name": "Yachting", "url": "https://www.yachtingmagazine.com/feed/", "sort_order": 28, "vehicle_type": "Boat"},
    {"id": "avweb", "name": "AVweb", "url": "https://www.avweb.com/feed/", "sort_order": 29, "vehicle_type": "Airplane"},
    {"id": "flyingmag", "name": "FLYING Mag", "url": "https://www.flyingmag.com/feed/", "sort_order": 30, "vehicle_type": "Airplane"},
    {"id": "verticalmag", "name": "Vertical Mag", "url": "https://verticalmag.com/feed/", "sort_order": 31, "vehicle_type": "Helicopter"},
    {"id": "helihub", "name": "HeliHub", "url": "https://helihub.com/feed/", "sort_order": 32, "vehicle_type": "Helicopter"},
    {"id": "railwaygazette", "name": "Railway Gazette", "url": "https://www.railwaygazette.com/rss", "sort_order": 33, "vehicle_type": "Train"},
    {"id": "railwaynews", "name": "Railway News", "url": "https://railway-news.com/feed/", "sort_order": 34, "vehicle_type": "Train"},
]

# Sources removed from DEFAULT_SOURCES because their feeds are permanently dead
# (persistent 403/404, verified Dec 2026). server.py's startup soft-disables
# these ids in db.news_sources (enabled=False) so the prune applies to existing
# deployments (incl. prod after republish) too — not just fresh seeds. Reversible
# from the admin News panel; admin-added feeds are untouched.
RETIRED_SOURCE_IDS = ["whatvan", "cranestoday", "rermag"]

# Some publishers reject requests with no/non-browser User-Agent (e.g. 403s the
# default httpx UA) even though the feed is otherwise public.
_REQUEST_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ArtGarageBot/1.0)"}


async def get_news_feed() -> list[dict]:
    """Never builds the feed in-request. Returns the fresh cache if present,
    otherwise the last-good ("stale") copy immediately while kicking off a
    background refresh. The full build (34 RSS feeds + LLM dedup) can exceed the
    edge timeout, so it must never happen inside a user request — it runs only in
    the background warmer / this fire-and-forget refresh."""
    fresh = await cache_mod.cache_get(_FRESH_KEY)
    if fresh is not None:
        return fresh
    stale = await cache_mod.cache_get(_STALE_KEY)
    _ensure_background_refresh()
    return stale if stale is not None else []


def _ensure_background_refresh():
    """Spawn a single background rebuild per worker (cross-replica single-flight
    is enforced inside _refresh_guarded via a Redis rate gate)."""
    global _refresh_task
    if _refresh_task and not _refresh_task.done():
        return
    try:
        _refresh_task = asyncio.create_task(_refresh_guarded())
    except RuntimeError:
        pass  # no running loop (e.g. called from sync context); warmer will cover it


def _schedule_forced_refresh():
    """Used after an admin mutation: guarantee a rebuild that reflects the change.
    Chains AFTER any in-flight rebuild (whose source snapshot predates the change),
    then forces a fresh build with the current sources — so the new/edited source
    always lands, without two builds racing to write the cache."""
    global _refresh_task
    prev = _refresh_task

    async def _chain():
        if prev and not prev.done():
            try:
                await prev
            except Exception:
                pass
        await _refresh_guarded(force=True)

    try:
        _refresh_task = asyncio.create_task(_chain())
    except RuntimeError:
        pass


async def _refresh_guarded(force: bool = False):
    """Rebuild the feed and write both the fresh (30 min) and stale (24 h) caches.
    A Redis rate gate ensures only one worker/replica rebuilds within
    REFRESH_GATE_TTL. `force` bypasses the gate — used only for admin-mutation
    rebuilds, which must always run — and is serialized by _schedule_forced_refresh
    so it never races a concurrent build."""
    if not force and not await cache_mod.rate_gate(_REFRESH_GATE, REFRESH_GATE_TTL):
        return  # another worker is already rebuilding
    try:
        data = await _fetch_and_merge()
        await cache_mod.cache_set(_FRESH_KEY, CACHE_TTL, data)
        await cache_mod.cache_set(_STALE_KEY, STALE_TTL, data)
        logger.info(f"news: feed refreshed ({len(data)} articles, force={force})")
    except Exception as e:
        logger.error(f"news: background refresh failed: {e}")


async def news_warmer_loop():
    """Started on app startup: warms the cache immediately, then refreshes every
    WARM_INTERVAL (before the 30-min fresh TTL expires) so requests always hit a
    warm cache. Cross-replica single-flight is handled by the rate gate."""
    while True:
        try:
            await _refresh_guarded()
        except Exception as e:
            logger.error(f"news: warmer iteration failed: {e}")
        await asyncio.sleep(WARM_INTERVAL)


async def invalidate_news_cache():
    """Call after any admin mutation to db.news_sources. Clears the FRESH key and
    the refresh gate (so a rebuild can start at once) and kicks off a background
    refresh — but keeps the STALE copy so the feed never goes empty mid-rebuild."""
    await cache_mod.cache_del(_FRESH_KEY)
    await cache_mod.cache_del(_REFRESH_GATE)
    cache_mod.invalidate(_FRESH_KEY)
    _schedule_forced_refresh()


async def _get_sources() -> list[dict]:
    cursor = db.news_sources.find({"enabled": {"$ne": False}}).sort("sort_order", 1)
    return [
        {"id": s["id"], "name": s["name"], "url": s["url"], "vehicle_type": s.get("vehicle_type", "Car")}
        async for s in cursor
    ]


async def _fetch_and_merge() -> list[dict]:
    sources = await _get_sources()
    async with httpx.AsyncClient(
        timeout=FETCH_TIMEOUT, follow_redirects=True, headers=_REQUEST_HEADERS
    ) as client:
        results = await asyncio.gather(
            *[_fetch_one(client, src) for src in sources],
            return_exceptions=True,
        )

    articles = []
    for src, result in zip(sources, results):
        if isinstance(result, Exception):
            logger.error(f"news: fetch failed for {src['id']}: {result}")
            continue
        articles.extend(result)

    articles = await _dedup(articles)
    articles = _cap_per_type(articles)
    articles.sort(key=lambda a: a["published_at"] or "", reverse=True)
    return articles


def _cap_per_type(articles: list[dict]) -> list[dict]:
    """Cap each vehicle_type independently rather than one global cap, so a
    prolific type (e.g. 11 car sources) can't crowd out a lighter one out of
    the response."""
    by_type: dict[str, list[dict]] = {}
    for a in articles:
        by_type.setdefault(a["vehicle_type"], []).append(a)

    capped = []
    for items in by_type.values():
        items.sort(key=lambda a: a["published_at"] or "", reverse=True)
        capped.extend(items[:MAX_ARTICLES_PER_TYPE])
    return capped


async def _fetch_one(client: httpx.AsyncClient, src: dict) -> list[dict]:
    resp = await client.get(src["url"])
    resp.raise_for_status()
    parsed = await run_io(feedparser.parse, resp.content)
    return [_normalize(entry, src) for entry in parsed.entries[:ENTRIES_PER_SOURCE]]


def _normalize(entry: dict, src: dict) -> dict:
    link = entry.get("link", "")
    return {
        "id": hashlib.sha1(link.encode(), usedforsecurity=False).hexdigest()[:16],
        "title": entry.get("title", "").strip(),
        "link": link,
        "image": _extract_image(entry),
        "source": src["name"],
        "source_id": src["id"],
        "published_at": _extract_published_at(entry),
        "vehicle_type": src["vehicle_type"],
    }


_IMG_SRC_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.IGNORECASE)


def _extract_image(entry: dict) -> str | None:
    media_content = entry.get("media_content") or []
    if media_content and media_content[0].get("url"):
        return media_content[0]["url"]

    media_thumbnail = entry.get("media_thumbnail") or []
    if media_thumbnail and media_thumbnail[0].get("url"):
        return media_thumbnail[0]["url"]

    for enc in entry.get("enclosures") or []:
        if str(enc.get("type", "")).startswith("image/") and enc.get("href"):
            return enc["href"]

    # Some WordPress-based feeds (e.g. Carscoops) embed the lead image as a
    # plain <img> tag inside the HTML summary/content instead of using
    # media:content/media:thumbnail/enclosure — fall back to sniffing that.
    for html in (entry.get("summary"), *[c.get("value", "") for c in (entry.get("content") or [])]):
        if not html:
            continue
        m = _IMG_SRC_RE.search(html)
        if m:
            return m.group(1)

    return None


def _extract_published_at(entry: dict) -> str | None:
    parsed_time = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed_time:
        return None
    dt = datetime(*parsed_time[:6], tzinfo=timezone.utc)
    return dt.isoformat()


async def _dedup(articles: list[dict]) -> list[dict]:
    """Group articles covering the same real-world story via an LLM classifier
    (outlets write substantially different headlines for the same reveal —
    e.g. "Aston Martin's Latest Special Supercar Is A V12 Villain" vs "Aston
    Martin Valen Is a Louder, Lighter Vanquish..." — plain title-similarity
    matching (SequenceMatcher ratio, keyword overlap) was tested against real
    feed output and scored 0-0.44 on confirmed duplicate pairs, well below any
    usable threshold, so it's not a viable signal here). One batched call per
    cache refresh (not pairwise) keeps this cheap: ~$0.001-0.002/call on
    Gemini Flash-Lite, at most every CACHE_TTL. Falls back to no merging if
    the call fails or returns something unparseable — dedup is a nice-to-have,
    never worth breaking the feed over."""
    if len(articles) < 2:
        return [{**a, "also_covered_by": []} for a in articles]
    # Bound the LLM classifier: only dedup the most-recent slice so the prompt
    # (and latency) can't grow unbounded; older overflow passes through un-merged.
    ordered = sorted(articles, key=lambda a: a["published_at"] or "", reverse=True)
    head, tail = ordered[:MAX_DEDUP_TITLES], ordered[MAX_DEDUP_TITLES:]
    try:
        groups_idx = await asyncio.wait_for(
            _classify_duplicate_groups(head), timeout=DEDUP_TIMEOUT
        )
    except Exception as e:
        logger.warning(f"news: dedup classification failed/slow, skipping dedup: {e}")
        return [{**a, "also_covered_by": []} for a in articles]
    return _apply_groups(head, groups_idx) + [{**a, "also_covered_by": []} for a in tail]


async def _classify_duplicate_groups(articles: list[dict]) -> list[list[int]]:
    lines = "\n".join(f"{i}: [{a['source']}] {a['title']}" for i, a in enumerate(articles))
    prompt = (
        "Below is a numbered list of car-news article titles from different outlets, "
        'one per line as "INDEX: [SOURCE] TITLE". Some titles describe the SAME '
        "real-world news story (e.g. the same car reveal, recall, or announcement) "
        "even though the wording differs between outlets. Group together only the "
        "indices that clearly describe the same story. Return strict JSON: "
        '{"groups": [[idx, idx, ...], ...]}. Omit any index that has no duplicate '
        '(no singleton groups). If nothing duplicates, return {"groups": []}.\n\n'
        + lines
    )
    raw = await generate_text(
        model_google=GOOGLE_DEDUP_MODEL,
        system=_DEDUP_SYSTEM_PROMPT,
        prompt=prompt,
        temperature=0,
        json_mode=True,
        use_shared_key=True,
    )
    data = json.loads(raw)
    n = len(articles)
    seen: set[int] = set()
    valid_groups = []
    for g in data.get("groups", []):
        idxs = [i for i in g if isinstance(i, int) and 0 <= i < n and i not in seen]
        if len(idxs) >= 2:
            valid_groups.append(idxs)
            seen.update(idxs)
    return valid_groups


def _apply_groups(articles: list[dict], groups_idx: list[list[int]]) -> list[dict]:
    grouped = {i for g in groups_idx for i in g}
    merged = [_merge_group([articles[i] for i in g]) for g in groups_idx]
    merged += [{**a, "also_covered_by": []} for i, a in enumerate(articles) if i not in grouped]
    return merged


def _merge_group(group: list[dict]) -> dict:
    if len(group) == 1:
        return {**group[0], "also_covered_by": []}

    dated = [a for a in group if a["published_at"]]
    canonical = min(dated, key=lambda a: a["published_at"]) if dated else group[0]
    others = [a for a in group if a is not canonical]
    return {
        **canonical,
        "also_covered_by": [
            {"source": a["source"], "source_id": a["source_id"], "link": a["link"]}
            for a in others
        ],
    }
