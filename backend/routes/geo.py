"""Server-side proxy for Nominatim (OpenStreetMap) geocoding.

The preview/prod host is not an allowed origin for direct browser calls to
nominatim.openstreetmap.org (CORS + usage policy), so we proxy here with a
proper User-Agent and a small in-memory TTL cache to stay within OSM limits.
"""
import time

import httpx
from fastapi import APIRouter, Depends, Query, Request

from core.deps import current_user
from core.ratelimit import enforce_geo_rate

router = APIRouter(prefix="/geo", tags=["geo"])

NOMINATIM = "https://nominatim.openstreetmap.org"
HEADERS = {
    "User-Agent": "ArtGarage/1.0 (https://artgarage.app)",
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
async def reverse(request: Request, lat: float = Query(...), lng: float = Query(...), zoom: int = Query(10, ge=3, le=18),
                  _user: dict = Depends(current_user)):  # sign-in only; saves look up place_name server-side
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
    _user: dict = Depends(current_user),  # sign-in only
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


async def area_label(lat: float, lng: float) -> str:
    """Neighbourhood/town name for an approximate spot — never a venue or street."""
    key = f"a:{round(lat, 3)},{round(lng, 3)}"
    cached = _get_cached(key)
    if cached is not None:
        return cached
    try:
        async with httpx.AsyncClient(timeout=8) as c:
            r = await c.get(f"{NOMINATIM}/reverse", headers=HEADERS,
                            params={"format": "jsonv2", "lat": lat, "lon": lng, "zoom": 14, "addressdetails": 1})
            a = (r.json() or {}).get("address") or {}
    except Exception:
        a = {}
    area = next((a[k] for k in ("neighbourhood", "suburb", "quarter", "village", "town", "city_district", "city", "county") if a.get(k)), None)
    city = next((a[k] for k in ("city", "town", "village") if a.get(k)), None)
    if not (area or city):
        return "Approximate area"  # lookup failed — safe label, not cached so a retry can do better
    label = f"{area}, {city}" if area and city and area != city else (area or city)
    _set_cached(key, label)
    return label


def place_label_from_address(a: dict) -> str:
    """Same label the vehicle info page builds (frontend lib/mapUtils placeLabelFromAddress): "City, ST"."""
    a = a or {}
    city = next((a[k] for k in ("city", "town", "village", "hamlet", "suburb", "county") if a.get(k)), None)
    iso = a.get("ISO3166-2-lvl4") or ""
    is_us = iso.startswith("US-") or a.get("country_code") == "us"
    region = iso.split("-")[1] if is_us and "-" in iso else (a.get("state") or a.get("country"))
    return ", ".join(x for x in (city, region) if x)


async def place_label(lat, lng) -> str | None:
    """Place name for a saved spot (looked up once at save). Uses the info page's reverse lookup
    (zoom 10, same cache); None when the lookup fails, so the save never errors."""
    if lat is None or lng is None:
        return None
    key = f"r:{round(lat, 4)},{round(lng, 4)}:10"
    data = _get_cached(key)
    if data is None:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{NOMINATIM}/reverse", headers=HEADERS,
                                params={"format": "jsonv2", "lat": lat, "lon": lng, "zoom": 10, "addressdetails": 1})
                data = r.json()
            _set_cached(key, data)
        except Exception:
            return None
    return place_label_from_address((data or {}).get("address")) or None
