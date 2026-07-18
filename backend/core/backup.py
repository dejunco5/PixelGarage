"""Nightly MongoDB snapshot to guard against data loss.

Runs inside the always-on backend process (no cron dependency). On startup it
takes one snapshot shortly after boot, then repeats every 24h, keeping the most
recent RETENTION snapshots as gzipped `mongodump --archive` files.
"""
import asyncio
import logging
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("backup")

BACKUP_DIR = Path("/app/backups")
RETENTION = 7  # keep the 7 most recent snapshots
INTERVAL_SEC = 24 * 60 * 60
FIRST_RUN_DELAY = 120  # seconds after boot


def _run_dump() -> bool:
    mongo_url = os.environ.get("MONGO_URL")
    db_name = os.environ.get("DB_NAME")
    if not mongo_url or not db_name:
        logger.warning("backup skipped: MONGO_URL/DB_NAME not set")
        return False
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out = BACKUP_DIR / f"{db_name}_{ts}.archive.gz"
    try:
        proc = subprocess.run(
            ["mongodump", f"--uri={mongo_url}", f"--db={db_name}",
             f"--archive={out}", "--gzip"],
            capture_output=True, text=True, timeout=300,
        )
        if proc.returncode != 0:
            logger.error("mongodump failed: %s", proc.stderr[-500:])
            if out.exists():
                out.unlink(missing_ok=True)
            return False
    except FileNotFoundError:
        logger.error("mongodump binary not found; backup skipped")
        return False
    except Exception as e:
        logger.error("mongodump error: %s", e)
        return False
    logger.info("mongo snapshot written: %s (%d bytes)", out.name, out.stat().st_size)
    _prune()
    return True


def _prune():
    snaps = sorted(BACKUP_DIR.glob("*.archive.gz"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in snaps[RETENTION:]:
        try:
            old.unlink()
            logger.info("pruned old snapshot: %s", old.name)
        except Exception:
            pass


async def _scheduler():
    await asyncio.sleep(FIRST_RUN_DELAY)
    while True:
        # Skip if a snapshot was already taken in the last 12h (survives restarts).
        try:
            recent = sorted(BACKUP_DIR.glob("*.archive.gz"), key=lambda p: p.stat().st_mtime, reverse=True)
            fresh = recent and (datetime.now().timestamp() - recent[0].stat().st_mtime) < 12 * 60 * 60
        except Exception:
            fresh = False
        if not fresh:
            await asyncio.to_thread(_run_dump)
        await asyncio.sleep(INTERVAL_SEC)


def start_backup_scheduler():
    try:
        asyncio.get_event_loop().create_task(_scheduler())
        logger.info("mongo backup scheduler started")
    except Exception as e:
        logger.error("could not start backup scheduler: %s", e)
