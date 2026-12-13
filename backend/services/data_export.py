"""Account data export, built in the background so a big garage never stalls the app.

The ZIP is written to a temp file (not memory), image downloads run off the event loop,
and the finished file is kept in R2 for 24h. One export per account per 24h."""
import asyncio
import json
import logging
import os
import tempfile
import uuid
import zipfile
from datetime import datetime, timedelta, timezone

from core.db import db
from core.executors import run_io
from services import storage
from services.users import public_user

logger = logging.getLogger(__name__)

EXPORT_WINDOW = timedelta(hours=24)
STALE_AFTER = timedelta(minutes=10)  # no progress heartbeat for this long = the build died
HEARTBEAT_EVERY = 20  # vehicles
_TASKS = set()


def _key(uid: str, job_id: str) -> str:
    return f"{storage.APP_NAME}/exports/{uid}/{job_id}.zip"


def _now():
    return datetime.now(timezone.utc)


def _iso(dt):
    return dt.isoformat() if dt else None


def _aware(dt):
    return dt.replace(tzinfo=timezone.utc) if dt and dt.tzinfo is None else dt


class MissingImage(Exception):
    pass


def _load_image(value):
    if not value:
        return None
    try:
        res = storage.load_bytes_mime_sync(value)
    except Exception as e:
        raise MissingImage(str(e)) from e
    if not res:
        # A stored photo that can't be read: fail the export rather than ship it incomplete.
        raise MissingImage("image could not be loaded")
    data, mime = res
    return data, storage._MIME_EXT.get(mime, "png")


async def _build(job_id: str, user: dict):
    uid = user["user_id"]
    fd, path = tempfile.mkstemp(prefix="pg-export-", suffix=".zip")
    os.close(fd)
    try:
        z = zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED)
        scans, count = [], 0
        async for s in db.car_records.find({"user_id": uid}, {"_id": 0}).batch_size(50):
            count += 1
            meta = {k: v for k, v in s.items() if k not in ("original_image", "sprite_image")}
            files, sid = {}, s.get("id") or f"scan{count}"
            for field, label in (("original_image", "photo"), ("sprite_image", "sprite")):
                img = await run_io(_load_image, s.get(field))
                if img:
                    name = f"scans/{sid}_{label}.{img[1]}"
                    # Images are already compressed; store them as-is to save CPU.
                    await run_io(z.writestr, zipfile.ZipInfo(name, date_time=_now().timetuple()[:6]), img[0])
                    files[label] = name
            meta["files"] = files
            if s.get("legacy_note"):
                ln = await db.vehicle_private_notes.find_one({"record_id": sid, "user_id": uid}, {"_id": 0, "notes": 1})
                meta["private_notes"] = (ln or {}).get("notes")
            scans.append(meta)
            if count % HEARTBEAT_EVERY == 0:
                await db.data_exports.update_one({"id": job_id}, {"$set": {"heartbeat_at": _now()}})
        routes = [r async for r in db.routes.find({"user_id": uid}, {"_id": 0}).batch_size(100)]
        event_photos = []
        async for p in db.event_photos.find({"user_id": uid}, {"_id": 0}).batch_size(50):
            img = await run_io(_load_image, p.get("image"))
            meta = {k: v for k, v in p.items() if k != "image"}
            if img:
                name = f"event_photos/{p['id']}.{img[1]}"
                await run_io(z.writestr, zipfile.ZipInfo(name, date_time=_now().timetuple()[:6]), img[0])
                meta["file"] = name
            event_photos.append(meta)
        data = {
            "exported_at": _iso(_now()),
            "account": public_user(user),
            "scans": scans,
            "routes": routes,
            "event_photos": event_photos,
            "counts": {"scans": count, "routes": len(routes), "event_photos": len(event_photos)},
            "note": "Sprite and photo image files are in the scans/ folder; each scan's 'files' maps to them.",
        }
        await run_io(z.writestr, "data.json", json.dumps(data, indent=2, default=str))
        await run_io(z.close)
        size = os.path.getsize(path)
        if not await db.users.find_one({"user_id": uid}, {"_id": 1}):
            return  # account deleted while the export was being built: upload nothing
        await run_io(lambda: storage._get_client().upload_file(
            path, storage.STORAGE_BUCKET, _key(uid, job_id), ExtraArgs={"ContentType": "application/zip"}))
        done = await db.data_exports.update_one(
            {"id": job_id, "status": "running"},
            {"$set": {"status": "ready", "ready_at": _now(), "size": size, "expires_at": _now() + EXPORT_WINDOW}},
        )
        if done.modified_count != 1 or not await db.users.find_one({"user_id": uid}, {"_id": 1}):
            # Job given up on, or account deleted, meanwhile: don't leave a file behind.
            await run_io(storage.delete_values_sync, [_key(uid, job_id)])
    except Exception as e:
        logger.exception("data export %s failed: %s", job_id, e)
        await _fail(job_id, uid)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


async def _fail(job_id: str, uid: str):
    await db.data_exports.update_one({"id": job_id}, {"$set": {"status": "failed", "failed_at": _now()}})
    # A failed export doesn't use up the day's allowance.
    await db.users.update_one({"user_id": uid, "export_slot.job_id": job_id}, {"$unset": {"export_slot": ""}})


async def _expire(job: dict, free_slot: bool = False):
    await db.data_exports.update_one({"id": job["id"]}, {"$set": {"status": "expired", "slot_freed": free_slot}})
    if free_slot:
        # The file vanished before its 24h were up, so the person may start a new one now.
        await db.users.update_one({"user_id": job["user_id"], "export_slot.job_id": job["id"]}, {"$unset": {"export_slot": ""}})
    try:
        await run_io(storage.delete_values_sync, [_key(job["user_id"], job["id"])])
    except Exception:
        pass  # account deletion / the retry queue still sweeps the exports prefix


async def latest(uid: str):
    """Most recent export for this account, with stale/expired states resolved."""
    job = await db.data_exports.find_one({"user_id": uid}, {"_id": 0}, sort=[("created_at", -1)])
    if not job:
        return None
    now = _now()
    last_alive = _aware(job.get("heartbeat_at") or job["created_at"])
    if job["status"] == "running" and now - last_alive > STALE_AFTER:
        await _fail(job["id"], uid)
        job["status"] = "failed"
    if job["status"] == "ready" and now >= _aware(job["expires_at"]):
        await _expire(job)
        job["status"] = "expired"
    return job


def public(job):
    if not job:
        return {"status": "none"}
    nxt = None if job["status"] == "failed" or job.get("slot_freed") else _aware(job["created_at"]) + EXPORT_WINDOW
    return {
        "id": job["id"], "status": job["status"], "created_at": _iso(_aware(job["created_at"])),
        "size": job.get("size"), "expires_at": _iso(_aware(job.get("expires_at"))),
        "next_available_at": _iso(nxt) if nxt and nxt > _now() else None,
    }


async def start(user: dict):
    """Queue a new export, or return None when the daily allowance is used."""
    uid, now = user["user_id"], _now()
    current = await latest(uid)
    job = {"id": uuid.uuid4().hex, "user_id": uid, "status": "running", "created_at": now, "heartbeat_at": now}
    # Atomic claim of the daily slot, so two tabs/requests at once can't both start an export.
    claimed = await db.users.update_one(
        {"user_id": uid, "$or": [{"export_slot": {"$exists": False}}, {"export_slot.until": {"$lte": now}}]},
        {"$set": {"export_slot": {"job_id": job["id"], "until": now + EXPORT_WINDOW}}},
    )
    if claimed.modified_count != 1:
        return None, current
    await db.data_exports.insert_one(dict(job))
    task = asyncio.create_task(_build(job["id"], user))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)
    return job, job


def object_exists_sync(uid: str, job_id: str) -> bool:
    try:
        storage._get_client().head_object(Bucket=storage.STORAGE_BUCKET, Key=_key(uid, job_id))
        return True
    except Exception:
        return False


def open_stream(uid: str, job_id: str):
    """Iterator over the stored ZIP's bytes (runs in Starlette's threadpool)."""
    body = storage._get_client().get_object(Bucket=storage.STORAGE_BUCKET, Key=_key(uid, job_id))["Body"]
    yield from body.iter_chunks(chunk_size=1024 * 256)
