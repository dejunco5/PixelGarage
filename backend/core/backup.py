"""Nightly MongoDB snapshot to guard against data loss.

Runs inside the always-on backend process (no cron dependency). On startup it
takes one snapshot shortly after boot, then repeats every 24h, keeping the most
recent RETENTION snapshots as gzipped `mongodump --archive` files.
"""
from core.leases import acquire as acquire_lease
import asyncio
import logging
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("backup")

# mongodump can echo the --uri argument (which embeds the DB password) back
# into its own stderr on certain failures (bad auth, malformed URI, ...).
# Strip any credentialed connection string before it ever reaches the logs.
_URI_CREDS_RE = re.compile(r"://[^/@\s]+:[^/@\s]+@")


def _redact(text: str) -> str:
    return _URI_CREDS_RE.sub("://***:***@", text)

BACKUP_DIR = Path(os.environ.get("BACKUP_DIR") or (Path(__file__).resolve().parent.parent.parent / "backups"))
RETENTION = 7  # keep the 7 most recent snapshots
INTERVAL_SEC = 24 * 60 * 60
FIRST_RUN_DELAY = 120  # seconds after boot


def _encrypt_file(path: Path) -> Path:
    """Encrypt a finished snapshot at rest with Fernet (AES-128-CBC + HMAC) using
    BACKUP_ENCRYPTION_KEY, then remove the plaintext. Returns the path actually
    kept. If no key is configured, the gzip file is kept as-is with a warning so
    backups never silently stop. Decrypt with:
        python -c "from cryptography.fernet import Fernet;import sys;\
open(sys.argv[2],'wb').write(Fernet(KEY.encode()).decrypt(open(sys.argv[1],'rb').read()))"
    """
    key = os.environ.get("BACKUP_ENCRYPTION_KEY")
    if not key:
        logger.warning("BACKUP_ENCRYPTION_KEY not set — snapshot kept UNENCRYPTED: %s", path.name)
        return path
    try:
        from cryptography.fernet import Fernet
        enc_path = path.with_suffix(path.suffix + ".enc")
        data = path.read_bytes()
        enc_path.write_bytes(Fernet(key.encode()).encrypt(data))
        os.chmod(enc_path, 0o600)
        path.unlink(missing_ok=True)
        logger.info("snapshot encrypted at rest: %s", enc_path.name)
        return enc_path
    except Exception as e:
        logger.error("snapshot encryption failed (%s) — keeping gzip fallback: %s", path.name, e)
        return path


def _run_dump() -> bool:
    mongo_url = os.environ.get("MONGO_URL")
    db_name = os.environ.get("DB_NAME")
    if not mongo_url or not db_name:
        logger.warning("backup skipped: MONGO_URL/DB_NAME not set")
        return False
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(BACKUP_DIR, 0o700)  # restrict backup dir to the owner only
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out = BACKUP_DIR / f"{db_name}_{ts}.archive.gz"
    try:
        proc = subprocess.run(
            ["mongodump", f"--uri={mongo_url}", f"--db={db_name}",
             f"--archive={out}", "--gzip"],
            capture_output=True, text=True, timeout=300,
        )
        if proc.returncode != 0:
            logger.error("mongodump failed: %s", _redact(proc.stderr[-500:]))
            if out.exists():
                out.unlink(missing_ok=True)
            return False
    except FileNotFoundError:
        logger.error("mongodump binary not found; backup skipped")
        return False
    except Exception as e:
        # str(e) can embed the full argv (e.g. subprocess.TimeoutExpired repr's
        # the cmd list), which includes the credentialed --uri — redact it too.
        logger.error("mongodump error: %s", _redact(str(e)))
        return False
    size = out.stat().st_size
    kept = _encrypt_file(out)
    logger.info("mongo snapshot written: %s (%d bytes raw)", kept.name, size)
    _prune()
    return True


def _prune():
    snaps = sorted(
        list(BACKUP_DIR.glob("*.archive.gz")) + list(BACKUP_DIR.glob("*.archive.gz.enc")),
        key=lambda p: p.stat().st_mtime, reverse=True,
    )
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
            recent = sorted(
                list(BACKUP_DIR.glob("*.archive.gz")) + list(BACKUP_DIR.glob("*.archive.gz.enc")),
                key=lambda p: p.stat().st_mtime, reverse=True,
            )
            fresh = recent and (datetime.now().timestamp() - recent[0].stat().st_mtime) < 12 * 60 * 60
        except Exception:
            fresh = False
        if not fresh and await acquire_lease("mongo_backup", 12 * 60 * 60):
            await asyncio.to_thread(_run_dump)
        await asyncio.sleep(INTERVAL_SEC)


def start_backup_scheduler():
    try:
        asyncio.get_event_loop().create_task(_scheduler())
        logger.info("mongo backup scheduler started")
    except Exception as e:
        logger.error("could not start backup scheduler: %s", e)
