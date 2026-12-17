import hashlib
import time
from collections import OrderedDict

from fastapi import APIRouter, HTTPException, Header, Response

from services.storage import _get, app_prefix_of
from core.executors import run_io

router = APIRouter()

# Small bounded in-process byte cache. Stored objects are content-immutable
# (UUID paths), so hot images are served from memory without re-fetching the
# object store — a real win even where an upstream proxy strips Cache-Control.
_CACHE: "OrderedDict[str, tuple]" = OrderedDict()
_CACHE_MAX_ITEMS = 256
_CACHE_MAX_BYTES = 96 * 1024 * 1024
_cache_bytes = 0
# Each server re-checks storage at least this often, so a deleted photo stops being
# served by every replica (not just the one that deleted it) within a minute.
_CACHE_TTL_SEC = 60


def _cache_get(path):
    hit = _CACHE.get(path)
    if hit is None:
        return None
    if time.monotonic() - hit[2] > _CACHE_TTL_SEC:
        evict([path])
        return None
    _CACHE.move_to_end(path)
    return hit[0], hit[1]


def _cache_put(path, content_type, data):
    global _cache_bytes
    if len(data) > _CACHE_MAX_BYTES // 4:
        return  # don't let one huge object dominate the cache
    old = _CACHE.pop(path, None)
    _CACHE[path] = (content_type, data, time.monotonic())
    _CACHE.move_to_end(path)
    # Recompute the byte total from cache contents so the counter can never
    # drift under concurrent misses for the same path (cache is tiny, ≤256).
    _cache_bytes = sum(len(v[1]) for v in _CACHE.values())
    while _CACHE and (_cache_bytes > _CACHE_MAX_BYTES or len(_CACHE) > _CACHE_MAX_ITEMS):
        _, (_, old, _ts) = _CACHE.popitem(last=False)
        _cache_bytes -= len(old)


def evict(paths):
    """Drop deleted objects from the in-process cache."""
    global _cache_bytes
    for p in paths:
        hit = _CACHE.pop(p, None)
        if hit is not None:
            _cache_bytes -= len(hit[1])


_PUBLIC_CATS = {"originals", "sprites", "avatars", "events", "shares", "landmarks"}  # landmarks: check-in photos (Phase 25)


@router.get("/media/{path:path}")
async def media(path: str, if_none_match: str = Header(None)):
    """PUBLIC image proxy. Paths are content-immutable, so responses get an ETag
    and a five-minute cache; revalidation (304) still confirms the object exists, so
    deleted photos stop being served. Only serves objects under this app's prefix."""
    prefix = app_prefix_of(path)
    if not prefix or ".." in path:
        raise HTTPException(status_code=404, detail="Not found")
    # Public images only; private files (e.g. data exports) are never served here.
    if path[len(prefix) + 1:].split("/", 1)[0] not in _PUBLIC_CATS:
        raise HTTPException(status_code=404, detail="Not found")

    etag = '"' + hashlib.sha1(path.encode(), usedforsecurity=False).hexdigest() + '"'
    cache_headers = {
        "Cache-Control": "public, max-age=300",
        "ETag": etag,
    }
    cached = _cache_get(path)
    if cached is not None:
        content_type, data = cached
    else:
        try:
            data, content_type = await run_io(_get, path)
        except Exception:
            raise HTTPException(status_code=404, detail="Not found")
        if not str(content_type or "").startswith("image/"):
            raise HTTPException(status_code=404, detail="Not found")
        _cache_put(path, content_type, data)

    if if_none_match and etag in [t.strip() for t in if_none_match.split(",")]:
        return Response(status_code=304, headers=cache_headers)

    return Response(content=data, media_type=content_type, headers=cache_headers)
