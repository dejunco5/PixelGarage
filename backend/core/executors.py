"""Dedicated thread pool for blocking object-storage / network I/O.

Storage uploads, `/api/media` reads and remote-image fetches are I/O-bound
(waiting on the object store), so they can safely oversubscribe threads. Keeping
them off the default `asyncio.to_thread` executor means a burst of image traffic
can't starve the CPU work that lives there (bcrypt on login/register, image
validation/blur). Size via STORAGE_POOL_WORKERS.
"""
import os
import asyncio
from concurrent.futures import ThreadPoolExecutor

_IO_WORKERS = int(os.environ.get("STORAGE_POOL_WORKERS", "32"))

io_executor = ThreadPoolExecutor(max_workers=_IO_WORKERS, thread_name_prefix="io")


async def run_io(fn, *args):
    """Run a blocking I/O function on the dedicated storage/network pool."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(io_executor, fn, *args)


def shutdown_io_executor():
    io_executor.shutdown(wait=False, cancel_futures=True)
