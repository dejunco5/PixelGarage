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

logger = logging.getLogger("storage")

STORAGE_URL = "https://integrations.emergentagent.com/objstore/api/v1/storage"
EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY")
APP_NAME = "pixelgarage"
MEDIA_ROUTE = "/api/media/"

_MIME_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}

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
        return store_bytes_sync(prefix, data, mime)
    return value


async def store_value(prefix, value):
    return await asyncio.to_thread(store_value_sync, prefix, value)


async def store_if(collected, prefix, value):
    """Upload to object storage only when the record is permanent (collected).
    Transient pre-collect scans keep inline data URLs so they never leave orphan
    objects in the store (which has no delete API) when churned/replaced."""
    if not collected:
        return value
    return await store_value(prefix, value)


async def store_bytes(prefix, data, content_type):
    return await asyncio.to_thread(store_bytes_sync, prefix, data, content_type)


# --- reads (backward-compatible) --------------------------------------------
def _is_safe_remote_url(url: str) -> bool:
    """SSRF guard: only allow fetching public http(s) URLs, never internal/private
    hosts (loopback, link-local, private, reserved, metadata endpoints)."""
    try:
        p = urlparse(url)
    except Exception:
        return False
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    try:
        infos = socket.getaddrinfo(p.hostname, None)
    except Exception:
        return False
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0])
        except ValueError:
            return False
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast or ip.is_unspecified):
            return False
    return True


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
        if not _is_safe_remote_url(value):
            return None
        r = requests.get(value, timeout=30); r.raise_for_status()
        return r.content, r.headers.get("Content-Type", "image/png")
    try:
        return base64.b64decode(value), "image/png"
    except Exception:
        return None


def load_bytes_sync(value):
    res = load_bytes_mime_sync(value)
    return res[0] if res else None
