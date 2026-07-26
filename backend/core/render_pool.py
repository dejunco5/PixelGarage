"""Process pool for CPU-bound image rendering (share polaroids/collages).

PIL rendering is CPU-bound and, under the GIL, competes with request handling
even when offloaded to threads. Running it in separate processes lets a burst of
crawler / social-unfurl requests use other cores so live requests never stall.

Lazily created and reused. If the pool can't start, callers fall back to a
thread so rendering still works.
"""
import os
import logging
from concurrent.futures import ProcessPoolExecutor

logger = logging.getLogger("render_pool")
_pool = None


def get_pool():
    global _pool
    if _pool is None:
        try:
            _pool = ProcessPoolExecutor(max_workers=int(os.environ.get("RENDER_POOL_WORKERS", "2")))
        except Exception as e:
            logger.error("render pool init failed: %s", e)
            return None
    return _pool


def shutdown_pool():
    global _pool
    if _pool is not None:
        try:
            _pool.shutdown(wait=False)
        except Exception:
            pass
        _pool = None
