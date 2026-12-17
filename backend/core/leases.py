"""Background-job leases (Phase 19, REQ-226/230): each in-process loop takes a lease before running, so a job
runs at most once per interval across processes and replicas. Redis `SET NX EX` first, then a Mongo lease
(`job_leases`, unique _id) when Redis is off or down. If both are unavailable the run is skipped (fail safe)."""
import logging
import os
import socket
import uuid
from datetime import datetime, timedelta, timezone

from pymongo.errors import DuplicateKeyError

from core.cache import _get_redis, _ns
from core.db import db

logger = logging.getLogger("leases")
OWNER = f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:6]}"


def lease_ttl(interval: float) -> int:
    """Hold the lease for most of one interval so the next tick (any process) can take it again."""
    return max(1, int(interval * 0.9))


async def acquire(name: str, ttl: float) -> bool:
    r = _get_redis()
    if r is not None:
        try:
            return bool(await r.set(_ns(f"lease:{name}"), OWNER, nx=True, ex=max(1, int(ttl))))
        except Exception as e:  # Redis down: fall through to the Mongo lease
            logger.warning("lease %s: redis unavailable (%s), using Mongo lease", name, type(e).__name__)
    now = datetime.now(timezone.utc)
    try:
        await db.job_leases.update_one(
            {"_id": name, "expires_at": {"$lt": now}},
            {"$set": {"owner": OWNER, "expires_at": now + timedelta(seconds=ttl), "taken_at": now}},
            upsert=True,
        )
        return True
    except DuplicateKeyError:  # someone else holds an unexpired lease
        return False
    except Exception as e:
        logger.warning("lease %s: mongo lease failed (%s), skipping this run", name, type(e).__name__)
        return False


async def release(name: str):
    """Give a lease back early (only if we still hold it)."""
    r = _get_redis()
    if r is not None:
        try:
            if await r.get(_ns(f"lease:{name}")) == OWNER:
                await r.delete(_ns(f"lease:{name}"))
            return
        except Exception:
            pass
    await db.job_leases.delete_one({"_id": name, "owner": OWNER})


async def run_leased(name: str, interval: float, fn, *args):
    """Run `fn(*args)` only if this process wins the lease for this interval. Returns True if it ran."""
    if not await acquire(name, lease_ttl(interval)):
        return False
    await fn(*args)
    return True
