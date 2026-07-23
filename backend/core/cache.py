"""Short-TTL cache for expensive, viewer-independent reads (community
leaderboards, stats, quest rankings).

Pluggable backend: if REDIS_URL is set it uses Redis (shared across all backend
workers/replicas — the correct choice once you scale horizontally); otherwise it
falls back to a per-process in-memory store. Same API either way, so no caller
changes are needed when you flip Redis on at deploy time.
"""
import os
import time
import json
import asyncio
import logging

logger = logging.getLogger("cache")

_REDIS_URL = os.environ.get("REDIS_URL")

_store: dict = {}
_locks: dict = {}
_redis = None
_redis_failed = False


def _get_redis():
    """Lazily build the async Redis client; disable on any failure."""
    global _redis, _redis_failed
    if not _REDIS_URL or _redis_failed:
        return None
    if _redis is None:
        try:
            import redis.asyncio as aioredis
            _redis = aioredis.from_url(_REDIS_URL, encoding="utf-8", decode_responses=True)
        except Exception as e:
            logger.error(f"Redis init failed, using in-process cache: {e}")
            _redis_failed = True
            return None
    return _redis


def _local_get(key):
    hit = _store.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    return None


def _local_set(key, ttl, value):
    # Bound the in-process store so a fallback (no Redis) can't grow unbounded.
    if len(_store) > 500:
        now = time.monotonic()
        for k in [k for k, v in _store.items() if v[0] <= now]:
            _store.pop(k, None)
        if len(_store) > 500:
            for k in list(_store.keys())[: len(_store) - 400]:
                _store.pop(k, None)
    _store[key] = (time.monotonic() + ttl, value)


async def cached(key: str, ttl: float, factory):
    """Return cached value for `key`, or compute via async `factory()` and cache
    it for `ttl` seconds. Concurrent misses are coalesced per-process."""
    r = _get_redis()
    if r is not None:
        try:
            hit = await r.get(key)
            if hit is not None:
                return json.loads(hit)
        except Exception as e:
            logger.warning(f"Redis get failed ({key}): {e}")
    else:
        local = _local_get(key)
        if local is not None:
            return local

    lock = _locks.setdefault(key, asyncio.Lock())
    async with lock:
        # Re-check after acquiring the lock (another coroutine may have filled it).
        if r is not None:
            try:
                hit = await r.get(key)
                if hit is not None:
                    return json.loads(hit)
            except Exception:
                pass
        else:
            local = _local_get(key)
            if local is not None:
                return local

        value = await factory()

        if r is not None:
            try:
                await r.set(key, json.dumps(value), ex=int(ttl))
                return value
            except Exception as e:
                logger.warning(f"Redis set failed ({key}), caching locally: {e}")
        _local_set(key, ttl, value)
        return value


def invalidate(prefix: str = ""):
    """Clear in-process entries by prefix (Redis entries expire via TTL)."""
    for k in [k for k in _store if k.startswith(prefix)]:
        _store.pop(k, None)
