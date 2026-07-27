"""Emergent object storage: keep large image blobs out of MongoDB.

New writes upload bytes to the object store and we persist a small media URL
(``/api/media/{path}``) in place of the old base64 data URLs. Readers use the
backward-compatible loaders below, so pre-existing base64 records keep working
with no migration required.
"""
import os
import uuid
import base64
import logging
import asyncio
import socket
import ipaddress
from urllib.parse import urlparse

import requests
import urllib3
import certifi

logger = logging.getLogger("storage")

STORAGE_URL = "https://integrations.emergentagent.com/objstore/api/v1/storage"
EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY")
APP_NAME = "pixelgarage"
MEDIA_ROUTE = "/api/media/"

_MIME_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
_FORMAT_MIME = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


def _sniff_image_mime(data, fallback="image/png"):
    """Derive the content type from the ACTUAL decoded image bytes via Pillow,
    never from a client-supplied `data:<mime>;base64,` label (SEC-002). Falls back
    to a safe raster default if the format can't be determined."""
    try:
        import io
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            fmt = (im.format or "").upper()
        return _FORMAT_MIME.get(fmt, fallback)
    except Exception:
        return fallback

_storage_key = None


def init_storage():
    """Init once; the storage_key is session-scoped and reused globally."""
    global _storage_key
    if _storage_key:
        return _storage_key
    if not EMERGENT_KEY:
        raise RuntimeError("EMERGENT_LLM_KEY not configured")
    resp = requests.post(f"{STORAGE_URL}/init", json={"emergent_key": EMERGENT_KEY}, timeout=30)
    resp.raise_for_status()
    _storage_key = resp.json()["storage_key"]
    return _storage_key


def _reset_key():
    global _storage_key
    _storage_key = None


def _put(path, data, content_type):
    key = init_storage()
    for attempt in range(2):
        resp = requests.put(
            f"{STORAGE_URL}/objects/{path}",
            headers={"X-Storage-Key": key, "Content-Type": content_type},
            data=data, timeout=120,
        )
        if resp.status_code == 403 and attempt == 0:
            _reset_key(); key = init_storage(); continue
        resp.raise_for_status()
        return resp.json()


def _get(path):
    key = init_storage()
    for attempt in range(2):
        resp = requests.get(
            f"{STORAGE_URL}/objects/{path}",
            headers={"X-Storage-Key": key}, timeout=60,
        )
        if resp.status_code == 403 and attempt == 0:
            _reset_key(); key = init_storage(); continue
        resp.raise_for_status()
        return resp.content, resp.headers.get("Content-Type", "application/octet-stream")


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
    if value.startswith(APP_NAME + "/"):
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
        value.startswith("http") or value.startswith(MEDIA_ROUTE) or value.startswith(APP_NAME + "/")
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
_OBJ_CAT = {
    "originals": "Originals", "sprites": "Sprites", "avatars": "Avatars",
    "events": "Event covers", "shares": "Share cards",
}


def object_storage_usage_sync():
    """Total object-storage usage + a per-category breakdown by summing the store's
    object listing (each entry carries its byte size). No fixed-capacity API exists,
    so capacity is only shown if OBJSTORE_QUOTA_MB is configured."""
    key = init_storage()
    resp = None
    for attempt in range(2):
        resp = requests.get(
            f"{STORAGE_URL}/objects",
            headers={"X-Storage-Key": key},
            params={"prefix": APP_NAME + "/", "max_keys": 1000000},
            timeout=90,
        )
        if resp.status_code == 403 and attempt == 0:
            _reset_key(); key = init_storage(); continue
        resp.raise_for_status()
        break
    d = resp.json()
    objs = d.get("objects", []) or []
    cats = {}
    total = 0
    for o in objs:
        p = o.get("path", "") or ""
        sz = o.get("size", 0) or 0
        total += sz
        seg = p.split("/")
        raw = seg[1] if len(seg) > 1 else "other"
        name = _OBJ_CAT.get(raw, "Other")
        e = cats.setdefault(name, {"name": name, "bytes": 0, "count": 0})
        e["bytes"] += sz
        e["count"] += 1
    categories = sorted(cats.values(), key=lambda x: x["bytes"], reverse=True)
    quota_mb = os.environ.get("OBJSTORE_QUOTA_MB")
    total_capacity = int(float(quota_mb) * 1024 * 1024) if quota_mb else None
    return {
        "ok": True,
        "total_bytes": total,
        "count": len(objs),
        "truncated": bool(d.get("is_truncated")),
        "categories": categories,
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
    return not (ip.is_private or ip.is_loopback or ip.is_link_local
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
    chosen = None
    for info in infos:
        ip = info[4][0]
        if not _ip_is_public(ip):
            return None  # any private/reserved address → refuse the whole host
        chosen = chosen or ip
    return chosen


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


def fetch_remote_image_sync(url: str, timeout: int = 30):
    """SSRF-hardened remote image GET. Guarantees the server can only fetch
    public hosts an attacker cannot redirect or rebind into an internal target:
      • only http(s) hosts that resolve exclusively to PUBLIC IPs;
      • the connection is PINNED to the vetted resolved IP (no second DNS
        lookup → DNS rebinding can't swap in 169.254.169.254 / 127.0.0.1 / etc.);
      • redirects are DISABLED (can't be bounced to an internal host);
      • TLS cert + hostname are still verified (SNI/assert_hostname).
    Returns (bytes, content_type) or None."""
    try:
        p = urlparse(url)
    except Exception:
        return None
    if p.scheme not in ("http", "https") or not p.hostname:
        return None
    ip = _resolve_public_ip(p.hostname)
    if not ip:
        return None
    port = p.port or (443 if p.scheme == "https" else 80)
    target = p.path or "/"
    if p.query:
        target += "?" + p.query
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
        r = pool.urlopen("GET", target, headers={"Host": p.hostname}, redirect=False, preload_content=True)
        if r.status != 200:
            return None
        return r.data, r.headers.get("Content-Type", "image/png")
    except Exception:
        return None
    finally:
        if pool is not None:
            pool.close()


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
