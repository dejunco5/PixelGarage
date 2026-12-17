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
import uuid
import asyncio
import logging

logger = logging.getLogger("cache")

_REDIS_URL = os.environ.get("REDIS_URL")
# Preview and production share one Redis, so every key is namespaced per environment.
_NS = "{}|{}:".format(
    (os.environ.get("APP_URL") or "").split("://", 1)[-1].rstrip("/"), os.environ.get("DB_NAME", ""))


def _ns(key: str) -> str:
    return _NS + key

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
            _redis = aioredis.from_url(_REDIS_URL, encoding="utf-8", decode_responses=True,
                                       socket_connect_timeout=2, socket_timeout=2)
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
            hit = await r.get(_ns(key))
            if hit is not None:
                return json.loads(hit)
        except Exception as e:
            logger.warning(f"Redis get failed ({key}): {e}")
    else:
        local = _local_get(key)
        if local is not None:
            return local

    lock = _locks.setdefault(key, asyncio.Lock())
    try:
        async with lock:
            return await _fill(key, ttl, factory, r)
    finally:
        # Drop the single-flight lock once nobody is waiting, so user-varied keys can't pile up.
        if not lock.locked() and not getattr(lock, "_waiters", None) and _locks.get(key) is lock:
            _locks.pop(key, None)


async def _fill(key, ttl, factory, r):
    # Re-check after acquiring the lock (another coroutine may have filled it).
    if r is not None:
        try:
            hit = await r.get(_ns(key))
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
            await r.set(_ns(key), json.dumps(value), ex=int(ttl))
            return value
        except Exception as e:
            logger.warning(f"Redis set failed ({key}), caching locally: {e}")
    _local_set(key, ttl, value)
    return value


_swr_tasks: set = set()


async def cached_swr(key: str, ttl: float, factory, keep: float = None):
    """Stale-while-revalidate: entries older than `ttl` are still served while one
    background task recomputes them (kept up to `keep`, default 10x ttl). Only a
    cold miss waits for `factory()`."""
    keep = keep or ttl * 10
    entry = await cache_get(key)
    if isinstance(entry, dict) and "swr_at" in entry:
        if time.time() - entry["swr_at"] > ttl and key not in _swr_tasks:
            _swr_tasks.add(key)
            task = asyncio.create_task(_swr_refresh(key, keep, factory))
            task.add_done_callback(lambda _t: _swr_tasks.discard(key))
        return entry["value"]
    lock = _locks.setdefault("swr:" + key, asyncio.Lock())
    async with lock:
        entry = await cache_get(key)
        if isinstance(entry, dict) and "swr_at" in entry:
            return entry["value"]
        return await _swr_refresh(key, keep, factory)


async def _swr_refresh(key, keep, factory):
    try:
        value = await factory()
    except Exception as e:
        logger.warning(f"cache refresh failed ({key}): {e}")
        raise
    await cache_set(key, keep, {"swr_at": time.time(), "value": value})
    return value


def invalidate(prefix: str = ""):
    """Clear in-process entries by prefix (Redis entries expire via TTL)."""
    for k in [k for k in _store if k.startswith(prefix)]:
        _store.pop(k, None)


async def cache_get(key: str):
    """Read a cached value (Redis or in-process fallback). None if absent."""
    r = _get_redis()
    if r is not None:
        try:
            hit = await r.get(_ns(key))
            return json.loads(hit) if hit is not None else None
        except Exception as e:
            logger.warning(f"cache_get redis failed ({key}): {e}")
            return None
    return _local_get(key)


async def cache_set(key: str, ttl: float, value):
    """Write a cached value with a TTL (Redis or in-process fallback)."""
    r = _get_redis()
    if r is not None:
        try:
            await r.set(_ns(key), json.dumps(value), ex=int(ttl))
            return
        except Exception as e:
            logger.warning(f"cache_set redis failed ({key}): {e}")
    _local_set(key, ttl, value)


async def cache_del(key: str):
    """Delete a cached entry from Redis (and the in-process store)."""
    r = _get_redis()
    if r is not None:
        try:
            await r.delete(_ns(key))
        except Exception as e:
            logger.warning(f"cache_del redis failed ({key}): {e}")
    _store.pop(key, None)


async def rate_gate(key: str, ttl: float) -> bool:
    """Return True at most once per `ttl` seconds for `key` (shared across all
    workers when Redis is on). Used to throttle repeated operational alerts."""
    r = _get_redis()
    if r is not None:
        try:
            ok = await r.set(_ns(key), "1", ex=int(ttl), nx=True)
            return bool(ok)
        except Exception as e:
            logger.warning(f"rate_gate redis failed ({key}): {e}")
    if _local_get(key) is not None:
        return False
    _local_set(key, ttl, "1")
    return True


class DistSem:
    """Distributed semaphore bounding concurrent holders ACROSS all workers/
    replicas (so effective AI concurrency stays `limit`, not `limit * workers`).

    Backed by a Redis ZSET of lease timestamps: a crashed holder's slot self-heals
    once its lease expires. Falls back to a per-process asyncio.Semaphore when
    Redis is unavailable. Acquire via `async with sem.slot():` — a fresh guard is
    returned each time so concurrent acquisitions never share state.
    """

    # Atomic acquire: prune expired leases, then add ourselves only if there's
    # room. Returns 1 on acquire, 0 if full.
    _ACQUIRE_LUA = """
    local key = KEYS[1]
    local now = tonumber(ARGV[1])
    local lease = tonumber(ARGV[2])
    local limit = tonumber(ARGV[3])
    local member = ARGV[4]
    redis.call('ZREMRANGEBYSCORE', key, '-inf', now - lease)
    if redis.call('ZCARD', key) < limit then
        redis.call('ZADD', key, now, member)
        redis.call('EXPIRE', key, math.ceil(lease * 2))
        return 1
    end
    return 0
    """

    def __init__(self, name: str, limit: int, lease: float = 120.0, poll: float = 0.1):
        self.key = _ns(f"sem:{name}")
        self.limit = max(1, limit)
        self.lease = lease
        self.poll = poll
        self._local = asyncio.Semaphore(self.limit)

    def slot(self):
        return _SemGuard(self)


class _SemGuard:
    def __init__(self, sem: DistSem):
        self.sem = sem
        self.member = None   # set when a Redis slot is held
        self.local = False   # True when the local-semaphore fallback is held

    async def __aenter__(self):
        r = _get_redis()
        if r is None:
            await self.sem._local.acquire()
            self.local = True
            return self
        member = uuid.uuid4().hex
        while True:
            try:
                ok = await r.eval(
                    DistSem._ACQUIRE_LUA, 1, self.sem.key,
                    repr(time.time()), repr(self.sem.lease), str(self.sem.limit), member,
                )
            except Exception as e:
                logger.warning(f"DistSem redis failed ({self.sem.key}), local fallback: {e}")
                await self.sem._local.acquire()
                self.local = True
                return self
            if ok:
                self.member = member
                return self
            await asyncio.sleep(self.sem.poll)

    async def __aexit__(self, *exc):
        if self.local:
            self.sem._local.release()
            return
        if self.member is not None:
            r = _get_redis()
            if r is not None:
                try:
                    await r.zrem(self.sem.key, self.member)
                except Exception:
                    pass
