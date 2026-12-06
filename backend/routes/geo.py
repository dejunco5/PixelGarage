"""Server-side proxy for Nominatim (OpenStreetMap) geocoding.

The preview/prod host is not an allowed origin for direct browser calls to
nominatim.openstreetmap.org (CORS + usage policy), so we proxy here with a
proper User-Agent and a small in-memory TTL cache to stay within OSM limits.
"""
import time

import httpx
from fastapi import APIRouter, Query, Request

from core.ratelimit import enforce_geo_rate

router = APIRouter(prefix="/geo", tags=["geo"])

NOMINATIM = "https://nominatim.openstreetmap.org"
HEADERS = {
    "User-Agent": "PixelGarage/1.0 (https://pixelgarage.net)",
    "Accept": "application/json",
    "Accept-Language": "en",
}
_TTL = 24 * 60 * 60  # 24h
_cache: dict[str, tuple[float, object]] = {}


def _get_cached(key):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < _TTL:
        return hit[1]
    return None


def _set_cached(key, value):
    _cache[key] = (time.time(), value)
    # keep the cache from growing unbounded
    if len(_cache) > 5000:
        for k in list(_cache)[:1000]:
            _cache.pop(k, None)


@router.get("/reverse")
async def reverse(request: Request, lat: float = Query(...), lng: float = Query(...), zoom: int = Query(10, ge=3, le=18)):
    key = f"r:{round(lat, 4)},{round(lng, 4)}:{zoom}"
    cached = _get_cached(key)
    if cached is not None:
        return cached
    await enforce_geo_rate(request)
    params = {
        "format": "jsonv2",
        "lat": lat,
        "lon": lng,
        "zoom": zoom,
        "addressdetails": 1,
    }
    try:
        async with httpx.AsyncClient(timeout=8) as c:
            r = await c.get(f"{NOMINATIM}/reverse", params=params, headers=HEADERS)
            data = r.json()
    except Exception:
        return {}
    _set_cached(key, data)
    return data


@router.get("/search")
async def search(
    request: Request,
    q: str = Query(..., min_length=2),
    viewbox: str | None = Query(None),
    bounded: int = Query(0, ge=0, le=1),
):
    key = f"s:{q.strip().lower()}|{viewbox or ''}|{bounded}"
    cached = _get_cached(key)
    if cached is not None:
        return cached
    await enforce_geo_rate(request)
    params = {"format": "jsonv2", "addressdetails": 1, "limit": 6, "q": q}
    if viewbox:
        params["viewbox"] = viewbox      # "west,north,east,south" — soft-prefers this area
        params["bounded"] = bounded      # 0 = prefer (float to top), 1 = restrict
    try:
        async with httpx.AsyncClient(timeout=8) as c:
            r = await c.get(f"{NOMINATIM}/search", params=params, headers=HEADERS)
            data = r.json()
    except Exception:
        return []
    _set_cached(key, data)
    return data
