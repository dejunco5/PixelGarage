"""S3-compatible object storage (Cloudflare R2). Keeps large image blobs out
of MongoDB: new writes upload bytes and persist a small media URL
(``/api/media/{path}``). Readers use the backward-compatible loaders below, so
older base64 records keep working with no migration.
"""
from core.leases import run_leased
import os
import uuid
import base64
import logging
import socket
import ipaddress
import threading
from urllib.parse import urlparse

import urllib3
import certifi
import boto3
from botocore.config import Config as BotoConfig

logger = logging.getLogger("storage")

import re as _re

# Only the exact Cloudflare R2 S3 endpoint form is accepted (optionally EU/FedRAMP jurisdiction).
_R2_ENDPOINT_RE = _re.compile(r"^https://[a-f0-9]{32}(\.(eu|fedramp))?\.r2\.cloudflarestorage\.com$")
ENDPOINT_FORMAT_HELP = "STORAGE_ENDPOINT_URL must be exactly https://<account-id>.r2.cloudflarestorage.com (no bucket name, no trailing slash)"


def _validate_endpoint(raw):
    v = (raw or "").strip()
    if not v:
        return None
    if not _R2_ENDPOINT_RE.match(v):
        logger.error("Invalid object storage endpoint — %s", ENDPOINT_FORMAT_HELP)
        return None
    return v


STORAGE_ENDPOINT_RAW = os.environ.get("STORAGE_ENDPOINT_URL")
STORAGE_ENDPOINT_URL = _validate_endpoint(STORAGE_ENDPOINT_RAW)
STORAGE_BUCKET = os.environ.get("STORAGE_BUCKET")
STORAGE_ACCESS_KEY_ID = os.environ.get("STORAGE_ACCESS_KEY_ID")
STORAGE_SECRET_ACCESS_KEY = os.environ.get("STORAGE_SECRET_ACCESS_KEY")
STORAGE_REGION = os.environ.get("STORAGE_REGION", "auto")

from core.config import IS_LOCAL_DEV
# Preview shares the production R2 bucket, so its files live in their own top-level folder.
APP_NAME = "pixelgarage-preview" if IS_LOCAL_DEV else "pixelgarage"
# Folders this environment may read/delete: its own, plus the legacy shared one in preview.
APP_PREFIXES = tuple(dict.fromkeys((APP_NAME, "pixelgarage")))


def app_prefix_of(path: str):
    """The app folder a stored path lives in, or None if it isn't one of ours."""
    return next((p for p in APP_PREFIXES if path.startswith(p + "/")), None)
MEDIA_ROUTE = "/api/media/"

_MIME_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
_FORMAT_MIME = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


def _sniff_image_mime(data, fallback="image/png"):
    """Derive the content type from the ACTUAL decoded image bytes via Pillow,
    never from a client-supplied `data:<mime>;base64,` label (SEC-002)."""
    try:
        import io
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            fmt = (im.format or "").upper()
        return _FORMAT_MIME.get(fmt, fallback)
    except Exception:
        return fallback


def storage_configured() -> bool:
    return bool(STORAGE_ENDPOINT_URL and STORAGE_BUCKET and STORAGE_ACCESS_KEY_ID and STORAGE_SECRET_ACCESS_KEY)


_client = None
_client_lock = threading.Lock()


def _get_client():
    """Init once; the boto3 client is thread-safe and reused globally."""
    global _client
    with _client_lock:
        if _client is None:
            if not storage_configured():
                raise RuntimeError(
                    "Object storage not configured — set STORAGE_ENDPOINT_URL, STORAGE_BUCKET, "
                    "STORAGE_ACCESS_KEY_ID, STORAGE_SECRET_ACCESS_KEY"
                )
            _client = boto3.client(
                "s3",
                endpoint_url=STORAGE_ENDPOINT_URL,
                aws_access_key_id=STORAGE_ACCESS_KEY_ID,
                aws_secret_access_key=STORAGE_SECRET_ACCESS_KEY,
                region_name=STORAGE_REGION,
                config=BotoConfig(signature_version="s3v4"),
            )
        return _client


def check_connection_sync():
    """Lightweight reachability check for the admin health endpoint."""
    _get_client().head_bucket(Bucket=STORAGE_BUCKET)


_OBJ_CAT = {
    "originals": "Originals", "sprites": "Sprites", "avatars": "Avatars",
    "events": "Event covers", "shares": "Share cards",
}


def _put(path, data, content_type):
    _get_client().put_object(Bucket=STORAGE_BUCKET, Key=path, Body=data, ContentType=content_type)


def _get(path):
    obj = _get_client().get_object(Bucket=STORAGE_BUCKET, Key=path)
    return obj["Body"].read(), obj.get("ContentType") or "application/octet-stream"


def _delete_keys(keys):
    """Delete keys; returns the keys R2 failed to delete (empty list = all gone)."""
    keys = [k for k in dict.fromkeys(keys) if k and app_prefix_of(k)]
    from routes.media import evict
    failed = []
    for i in range(0, len(keys), 1000):
        chunk = keys[i:i + 1000]
        try:
            resp = _get_client().delete_objects(
                Bucket=STORAGE_BUCKET,
                Delete={"Objects": [{"Key": k} for k in chunk], "Quiet": True},
            )
            failed += [e.get("Key") for e in resp.get("Errors", []) or [] if e.get("Key")]
        except Exception as e:
            logger.warning("R2 delete batch failed: %s", e)
            failed += chunk
    evict(keys)
    return failed


USER_MEDIA_CATS = ("originals", "sprites", "avatars", "events", "shares", "exports")


def delete_values_sync(values):
    """Delete the stored objects behind media URLs (inline data URLs are ignored)."""
    return _delete_keys([path_from_value(v) for v in values if v])


def delete_user_media_sync(user_id):
    """Remove every object filed under a user's per-user prefixes."""
    keys = []
    paginator = _get_client().get_paginator("list_objects_v2")
    # Own folder only: in preview the legacy folder may hold production files for a copied user id.
    for root in (APP_NAME,):
        for cat in USER_MEDIA_CATS:
            for page in paginator.paginate(Bucket=STORAGE_BUCKET, Prefix=f"{root}/{cat}/{user_id}/"):
                keys += [o["Key"] for o in page.get("Contents", []) or []]
    return _delete_keys(keys)


# --- deletion retry queue ----------------------------------------------------
# Deletes never block removing the DB record. Anything R2 couldn't delete is
# queued in `media_deletions` and retried in the background with backoff.
RETRY_DELAYS_MIN = [1, 5, 15, 60, 180, 360, 720, 1440]


async def _queue_retry(keys=None, user_prefix=None, error=""):
    from datetime import datetime, timezone, timedelta
    from core.db import db
    if not keys and not user_prefix:
        return
    now = datetime.now(timezone.utc)
    await db.media_deletions.insert_one({
        "id": uuid.uuid4().hex, "keys": list(keys or []), "user_prefix": user_prefix,
        "attempts": 0, "next_at": now + timedelta(minutes=RETRY_DELAYS_MIN[0]),
        "created_at": now, "last_error": str(error)[:300], "status": "pending",
    })


async def delete_values(values):
    """Delete media files; anything that fails is queued for background retry."""
    keys = [k for k in (path_from_value(v) for v in values if v) if k]
    if not keys:
        return 0
    if not storage_configured():
        await _queue_retry(keys=keys, error="storage not configured")
        return 0
    from core.executors import run_io
    try:
        failed = await run_io(_delete_keys, keys)
    except Exception as e:
        failed, err = keys, e
    else:
        err = "R2 reported per-object errors"
    if failed:
        logger.warning("Media delete incomplete (%d left), queued for retry", len(failed))
        await _queue_retry(keys=failed, error=err)
    return len(keys) - len(failed)


async def delete_user_media(user_id):
    """Purge all of a user's files; on any failure the whole prefix set is retried."""
    if not storage_configured():
        await _queue_retry(user_prefix=user_id, error="storage not configured")
        return 0
    from core.executors import run_io
    try:
        failed = await run_io(delete_user_media_sync, user_id)
    except Exception as e:
        failed, err = True, e
    else:
        err = "R2 reported per-object errors"
    if failed:
        logger.warning("User media purge incomplete for %s, queued for retry", user_id)
        await _queue_retry(user_prefix=user_id, error=err)
    return 0 if failed else 1


async def process_deletion_retries(limit=50):
    """Retry due deletions; gives up after the last backoff step and raises an ops alert."""
    from datetime import datetime, timezone, timedelta
    from core.db import db
    from core.executors import run_io
    if not storage_configured():
        return
    now = datetime.now(timezone.utc)
    jobs = await db.media_deletions.find(
        {"status": "pending", "next_at": {"$lte": now}}, {"_id": 0}
    ).limit(limit).to_list(limit)
    for job in jobs:
        try:
            if job.get("user_prefix"):
                left = await run_io(delete_user_media_sync, job["user_prefix"])
            else:
                left = await run_io(_delete_keys, job.get("keys") or [])
            err = "R2 reported per-object errors"
        except Exception as e:
            left, err = True, e
        if not left:
            await db.media_deletions.update_one({"id": job["id"]}, {"$set": {"status": "done", "done_at": now}})
            continue
        attempts = job.get("attempts", 0) + 1
        update = {"attempts": attempts, "last_error": str(err)[:300]}
        if isinstance(left, list) and not job.get("user_prefix"):
            update["keys"] = left
        if attempts >= len(RETRY_DELAYS_MIN):
            update["status"] = "failed"
            try:
                from services.ops_alerts import alert
                await alert("Photo deletion failed after retries",
                            {"job": job["id"], "user_prefix": job.get("user_prefix"),
                             "files_left": len(left) if isinstance(left, list) else "all", "error": str(err)[:200]},
                            throttle_key="media_delete_failed", throttle_sec=3600)
            except Exception as e:
                logger.error("ops alert for media deletion failed: %s", e)
        else:
            update["next_at"] = now + timedelta(minutes=RETRY_DELAYS_MIN[attempts])
        await db.media_deletions.update_one({"id": job["id"]}, {"$set": update})


async def deletion_retry_loop():
    import asyncio
    await asyncio.sleep(60)
    while True:
        try:
            await run_leased("media_deletion_retry", 120, process_deletion_retries)
        except Exception as e:
            logger.error("media deletion retry loop error: %s", e)
        await asyncio.sleep(120)


# --- data URL helpers --------------------------------------------------------
def _parse_data_url(value):
    """('bytes', 'mime') from a data URL (or bare base64 -> image/png)."""
    mime = "image/png"
    payload = value
    if value.startswith("data:") and "," in value:
        header, payload = value.split(",", 1)
        if ":" in header and ";" in header:
            mime = header[5:].split(";")[0] or "image/png"
    return base64.b64decode(payload), mime


def path_from_value(value):
    """Return the storage path if `value` is one of ours, else None."""
    if not value or not isinstance(value, str):
        return None
    if value.startswith(MEDIA_ROUTE):
        return value[len(MEDIA_ROUTE):]
    if app_prefix_of(value):
        return value
    return None


# --- writes ------------------------------------------------------------------
def store_bytes_sync(prefix, data, content_type):
    ext = _MIME_EXT.get(content_type, "png")
    path = f"{APP_NAME}/{prefix}/{uuid.uuid4().hex}.{ext}"
    _put(path, data, content_type)
    return MEDIA_ROUTE + path


def store_value_sync(prefix, value):
    """Upload a data URL / raw base64 and return its media URL. Pass-through for
    values that are already media URLs / http URLs / empty."""
    if not value or not isinstance(value, str):
        return value
    if value.startswith("data:") or not (
        value.startswith("http") or value.startswith(MEDIA_ROUTE) or app_prefix_of(value)
    ):
        data, mime = _parse_data_url(value)
        # SEC-002: trust the bytes, not the client's declared MIME label.
        mime = _sniff_image_mime(data, fallback=mime if mime in _MIME_EXT else "image/png")
        return store_bytes_sync(prefix, data, mime)
    return value


async def store_value(prefix, value):
    from core.executors import run_io
    return await run_io(store_value_sync, prefix, value)


async def store_if(collected, prefix, value):
    """Upload to object storage only when the record is permanent (collected).
    Transient pre-collect scans keep inline data URLs so they never leave orphan
    objects in the store (which has no delete API) when churned/replaced."""
    if not collected:
        return value
    return await store_value(prefix, value)


async def store_bytes(prefix, data, content_type):
    from core.executors import run_io
    return await run_io(store_bytes_sync, prefix, data, content_type)


# --- object-storage usage (images) ------------------------------------------
def object_storage_usage_sync():
    """Total usage + per-category breakdown from the bucket listing. Capacity is
    shown against OBJSTORE_QUOTA_MB (set to R2's 10 GB free tier)."""
    paginator = _get_client().get_paginator("list_objects_v2")
    cats, total, count = {}, 0, 0
    for page in paginator.paginate(Bucket=STORAGE_BUCKET, Prefix=APP_NAME + "/"):
        for obj in page.get("Contents", []) or []:
            sz = obj.get("Size", 0) or 0
            seg = (obj.get("Key") or "").split("/")
            name = _OBJ_CAT.get(seg[1] if len(seg) > 1 else "other", "Other")
            e = cats.setdefault(name, {"name": name, "bytes": 0, "count": 0})
            e["bytes"] += sz
            e["count"] += 1
            total += sz
            count += 1
    quota_mb = os.environ.get("OBJSTORE_QUOTA_MB")
    total_capacity = int(float(quota_mb) * 1024 * 1024) if quota_mb else None
    return {
        "ok": True,
        "total_bytes": total,
        "count": count,
        "truncated": False,
        "categories": sorted(cats.values(), key=lambda x: x["bytes"], reverse=True),
        "total_capacity": total_capacity,
        "percent": (round(total / total_capacity * 100, 1) if total_capacity else None),
    }


async def object_storage_usage():
    from core.executors import run_io
    try:
        return await run_io(object_storage_usage_sync)
    except Exception as e:
        logger.error("object storage usage failed: %s", e)
        return {"ok": False, "error": str(e)[:120]}


# --- reads (backward-compatible) --------------------------------------------
def _ip_is_public(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    # Unwrap IPv4-mapped IPv6 (e.g. ::ffff:169.254.169.254) before classifying.
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not (ip.is_private or ip.is_loopback or ip.is_link_local
                                 or ip.is_reserved or ip.is_multicast or ip.is_unspecified)


def _resolve_public_ip(host: str):
    """Resolve `host` and return ONE vetted public IP, or None if the host is
    missing/unresolvable or ANY resolved address is non-public. Returning a
    concrete IP lets the caller PIN the connection to it (defeats DNS rebinding,
    where a check-then-fetch re-resolution could swap in a private address)."""
    if not host:
        return None
    try:
        infos = socket.getaddrinfo(host, None)
    except Exception:
        return None
    if not infos:
        return None
    ips = _resolve_public_ips_from(infos)
    return ips[0] if ips else None


def _resolve_public_ips_from(infos):
    ips = []
    for info in infos:
        ip = info[4][0]
        if not _ip_is_public(ip):
            return []  # any private/reserved address → refuse the whole host
        if ip not in ips:
            ips.append(ip)
    return ips


def _resolve_public_ips(host: str):
    """All vetted public IPs for host ([] if any is non-public or it doesn't resolve)."""
    try:
        return _resolve_public_ips_from(socket.getaddrinfo(host, None)) if host else []
    except Exception:
        return []


def _is_safe_remote_url(url: str) -> bool:
    """Back-compat boolean guard: True only for an http(s) URL whose host
    resolves exclusively to public addresses."""
    try:
        p = urlparse(url)
    except Exception:
        return False
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    return _resolve_public_ip(p.hostname) is not None


def pinned_get_sync(url: str, timeout: int = 30, headers: dict = None, max_bytes: int = 20 * 1024 * 1024):
    """One SSRF-safe GET: public hosts only, connection pinned to the vetted IP (no DNS
    rebinding), no redirects followed, TLS verified. Returns (status, headers, body) or None."""
    try:
        p = urlparse(url)
    except Exception:
        return None
    if p.scheme not in ("http", "https") or not p.hostname:
        return None
    ips = _resolve_public_ips(p.hostname)
    if not ips:
        return None
    port = p.port or (443 if p.scheme == "https" else 80)
    default_port = port == (443 if p.scheme == "https" else 80)
    host_header = p.hostname if default_port else f"{p.hostname}:{port}"
    target = (p.path or "/") + ("?" + p.query if p.query else "")
    for ip in ips:  # fall back to the host's other public addresses if one is down
        res = _pinned_get_ip(p, ip, port, host_header, target, timeout, headers, max_bytes)
        if res is not None:
            return res
    return None


def _pinned_get_ip(p, ip, port, host_header, target, timeout, headers, max_bytes):
    pool = None
    try:
        if p.scheme == "https":
            pool = urllib3.HTTPSConnectionPool(
                ip, port=port, timeout=timeout, retries=False, maxsize=1,
                cert_reqs="CERT_REQUIRED", ca_certs=certifi.where(),
                server_hostname=p.hostname, assert_hostname=p.hostname,
            )
        else:
            pool = urllib3.HTTPConnectionPool(ip, port=port, timeout=timeout, retries=False, maxsize=1)
        r = pool.urlopen("GET", target, headers={**(headers or {}), "Host": host_header},
                         redirect=False, preload_content=False)
        body = r.read(max_bytes + 1, decode_content=True)
        r.release_conn()
        if len(body) > max_bytes:
            return None
        return r.status, r.headers, body
    except Exception:
        return None
    finally:
        if pool is not None:
            pool.close()


def fetch_remote_image_sync(url: str, timeout: int = 30):
    """SSRF-hardened remote image GET (see pinned_get_sync). Returns (bytes, content_type) or None."""
    res = pinned_get_sync(url, timeout=timeout)
    if not res or res[0] != 200:
        return None
    return res[2], res[1].get("Content-Type", "image/png")


async def fetch_remote_image(url: str, timeout: int = 30):
    from core.executors import run_io
    return await run_io(fetch_remote_image_sync, url, timeout)


def load_bytes_mime_sync(value):
    """(bytes, mime) for a data URL, a stored media URL/path, an http URL, or bare
    base64. None if empty/unresolvable."""
    if not value or not isinstance(value, str):
        return None
    if value.startswith("data:"):
        return _parse_data_url(value)
    p = path_from_value(value)
    if p:
        return _get(p)
    if value.startswith("http://") or value.startswith("https://"):
        return fetch_remote_image_sync(value, timeout=30)
    try:
        return base64.b64decode(value), "image/png"
    except Exception:
        return None


def load_bytes_sync(value):
    res = load_bytes_mime_sync(value)
    return res[0] if res else None


_retry_task = None


def start_deletion_retry():
    import asyncio
    global _retry_task
    if _retry_task is None or _retry_task.done():
        _retry_task = asyncio.get_event_loop().create_task(deletion_retry_loop())
