"""Tiny in-process async TTL cache for expensive, viewer-independent reads
(community leaderboards, stats, quest rankings). Single-worker friendly; for a
multi-worker/replicated deploy swap this for Redis behind the same helper."""
import time
import asyncio

_store: dict = {}
_locks: dict = {}


async def cached(key: str, ttl: float, factory):
    """Return a cached value for `key`, or compute it via `factory()` (an async
    callable) and cache it for `ttl` seconds. Concurrent misses are coalesced."""
    now = time.monotonic()
    hit = _store.get(key)
    if hit and hit[0] > now:
        return hit[1]
    lock = _locks.setdefault(key, asyncio.Lock())
    async with lock:
        hit = _store.get(key)
        now = time.monotonic()
        if hit and hit[0] > now:
            return hit[1]
        value = await factory()
        _store[key] = (now + ttl, value)
        return value


def invalidate(prefix: str = ""):
    """Drop cache entries whose key starts with `prefix` (empty clears all)."""
    for k in [k for k in _store if k.startswith(prefix)]:
        _store.pop(k, None)
