"""Server-side proxy for Nominatim (OpenStreetMap) geocoding.

The preview/prod host is not an allowed origin for direct browser calls to
nominatim.openstreetmap.org (CORS + usage policy), so we proxy here with a
proper User-Agent and a small in-memory TTL cache to stay within OSM limits.
"""
import asyncio
import time
from datetime import datetime, timedelta, timezone

import httpx
from pymongo.errors import DuplicateKeyError
from fastapi import APIRouter, Depends, Query, Request

from core.cache import _get_redis, _ns, cache_get, cache_set
from core.db import db
from core.deps import current_user
from core.ratelimit import enforce_geo_rate

router = APIRouter(prefix="/geo", tags=["geo"])

NOMINATIM = "https://nominatim.openstreetmap.org"
HEADERS = {
    "User-Agent": "ArtGarage/1.0 (https://artgarage.app)",
    "Accept": "application/json",
    "Accept-Language": "en",
}
_TTL = 30 * 24 * 60 * 60  # place names barely change; shared Redis cache, in-process fallback
_cache: dict[str, tuple[float, object]] = {}
_RATE_KEY = "geo:nominatim:slot"  # one request per second across every process (OSM usage policy)
_local_lock = asyncio.Lock()
_local_next = [0.0]


async def _get_cached(key):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < _TTL:
        return hit[1]
    v = await cache_get(f"geo:{key}")  # None when Redis is off/down (fails safe)
    if v is not None:
        _cache[key] = (time.time(), v)
    return v


async def _set_cached(key, value):
    _cache[key] = (time.time(), value)
    if len(_cache) > 5000:  # keep the in-process cache bounded
        for k in list(_cache)[:1000]:
            _cache.pop(k, None)
    await cache_set(f"geo:{key}", _TTL, value)


async def _slot(wait_s: float = 12.0) -> bool:
    """Global 1 req/s limiter: Redis SET NX PX 1000 shared by all processes; a per-process 1/s pace if Redis is down."""
    r = _get_redis()
    end = time.monotonic() + wait_s
    while time.monotonic() < end:
        if r is not None:
            try:
                if await r.set(_ns(_RATE_KEY), "1", nx=True, px=1000):
                    return True
                await asyncio.sleep(0.15)
                continue
            except Exception:
                r = None  # Redis down mid-wait: fall back to the local pace
        took = await _mongo_slot()
        if took is True:
            return True
        if took is False:  # another process holds this second
            await asyncio.sleep(0.15)
            continue
        async with _local_lock:  # Mongo down too: at least pace this process
            wait = _local_next[0] - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
            _local_next[0] = time.monotonic() + 1.0
        return True
    return False


async def _mongo_slot():
    """Shared 1/s slot in Mongo (Redis off/down): True = taken, False = busy, None = Mongo unavailable."""
    now = datetime.now(timezone.utc)
    try:
        await db.rate_slots.update_one({"_id": _RATE_KEY, "next_at": {"$lte": now}},
                                       {"$set": {"next_at": now + timedelta(seconds=1)}}, upsert=True)
        return True
    except DuplicateKeyError:
        return False
    except Exception:
        return None


async def _nominatim(path: str, params: dict, timeout: float = 8):
    """The only way out to Nominatim: waits for a global slot, raises on busy/HTTP errors."""
    if not await _slot():
        raise RuntimeError("nominatim limiter busy")
    async with httpx.AsyncClient(timeout=timeout) as c:
        r = await c.get(f"{NOMINATIM}/{path}", params=params, headers=HEADERS)
        r.raise_for_status()
        return r.json()


def _rkey(lat, lng, zoom):
    return f"r:{round(lat, 4)},{round(lng, 4)}:{zoom}"


async def reverse_lookup(lat, lng, zoom=10):
    """Cached reverse geocode (keyed on 4-decimal coords); raises when the lookup fails (nothing cached)."""
    key = _rkey(lat, lng, zoom)
    data = await _get_cached(key)
    if data is None:
        data = await _nominatim("reverse", {"format": "jsonv2", "lat": lat, "lon": lng, "zoom": zoom, "addressdetails": 1})
        if data and not data.get("error"):
            await _set_cached(key, data)
    return data


@router.get("/reverse")
async def reverse(request: Request, lat: float = Query(...), lng: float = Query(...), zoom: int = Query(10, ge=3, le=18),
                  _user: dict = Depends(current_user)):  # sign-in only; saves look up place_name server-side
    cached = await _get_cached(_rkey(lat, lng, zoom))
    if cached is not None:
        return cached
    await enforce_geo_rate(request)
    try:
        return await reverse_lookup(lat, lng, zoom)
    except Exception:
        return {}


@router.get("/search")
async def search(
    request: Request,
    q: str = Query(..., min_length=2),
    viewbox: str | None = Query(None),
    bounded: int = Query(0, ge=0, le=1),
    _user: dict = Depends(current_user),  # sign-in only
):
    key = f"s:{q.strip().lower()}|{viewbox or ''}|{bounded}"
    cached = await _get_cached(key)
    if cached is not None:
        return cached
    await enforce_geo_rate(request)
    params = {"format": "jsonv2", "addressdetails": 1, "limit": 6, "q": q}
    if viewbox:
        params["viewbox"] = viewbox      # "west,north,east,south" — soft-prefers this area
        params["bounded"] = bounded      # 0 = prefer (float to top), 1 = restrict
    try:
        data = await _nominatim("search", params)
    except Exception:
        return []
    await _set_cached(key, data)
    return data


async def area_label(lat: float, lng: float) -> str:
    """Neighbourhood/town name for an approximate spot — never a venue or street."""
    key = f"a:{round(lat, 4)},{round(lng, 4)}"
    cached = await _get_cached(key)
    if cached is not None:
        return cached
    try:
        a = (await _nominatim("reverse", {"format": "jsonv2", "lat": lat, "lon": lng, "zoom": 14, "addressdetails": 1}) or {}).get("address") or {}
    except Exception:
        a = {}
    area = next((a[k] for k in ("neighbourhood", "suburb", "quarter", "village", "town", "city_district", "city", "county") if a.get(k)), None)
    city = next((a[k] for k in ("city", "town", "village") if a.get(k)), None)
    if not (area or city):
        return APPROX  # lookup failed — safe label, never cached so a retry can do better
    label = f"{area}, {city}" if area and city and area != city else (area or city)
    await _set_cached(key, label)
    return label


APPROX = "Approximate area"


def place_label_from_address(a: dict) -> str:
    """Same label the vehicle info page builds (frontend lib/mapUtils placeLabelFromAddress): "City, ST"."""
    a = a or {}
    city = next((a[k] for k in ("city", "town", "village", "hamlet", "suburb", "county") if a.get(k)), None)
    iso = a.get("ISO3166-2-lvl4") or ""
    is_us = iso.startswith("US-") or a.get("country_code") == "us"
    region = iso.split("-")[1] if is_us and "-" in iso else (a.get("state") or a.get("country"))
    return ", ".join(x for x in (city, region) if x)


async def place_label(lat, lng) -> str | None:
    """Place name for a saved spot (zoom 10, same cache as the info page); None when the lookup fails."""
    if lat is None or lng is None:
        return None
    try:
        data = await reverse_lookup(lat, lng, 10)
    except Exception:
        return None
    return place_label_from_address((data or {}).get("address")) or None


async def place_parts(lat, lng) -> tuple:
    """(city, country) for a member-suggested landmark: one reverse lookup on submit (PRD §4: one at a time, limiter)."""
    try:
        a = ((await reverse_lookup(lat, lng, 10)) or {}).get("address") or {}
    except Exception:
        return None, None
    city = next((a[k] for k in ("city", "town", "village", "hamlet", "suburb", "county") if a.get(k)), None)
    return city, a.get("country")


_BACKOFF = (2, 10, 60, 300)


async def fill_place_name(coll: str, doc_id: str, lat, lng):
    """Background: look up and store place_name after a save (retry with backoff; never blocks the save)."""
    for delay in (0,) + _BACKOFF:
        if delay:
            await asyncio.sleep(delay)
        name = await place_label(lat, lng)
        if name:
            await db[coll].update_one({"id": doc_id}, {"$set": {"place_name": name}, "$unset": {"place_pending": ""}})
            return name
    await db[coll].update_one({"id": doc_id}, {"$unset": {"place_pending": ""}})
    return None


def schedule_place_name(coll: str, doc_id: str, lat, lng):
    if lat is None or lng is None:
        return
    task = asyncio.create_task(fill_place_name(coll, doc_id, lat, lng))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


_tasks: set = set()
