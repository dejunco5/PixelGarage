"""Server-boundary image validation for user-supplied uploads (SEC-003).

Bounds the encoded/decoded byte size, restricts to real image formats via a
Pillow decode, and guards against decompression bombs (pixel cap) before any
image bytes are decoded/stored. Raises HTTPException(400/413) on violation.
"""
import asyncio
import io
import math
import base64
import os
from concurrent.futures import ThreadPoolExecutor

from fastapi import HTTPException, UploadFile
from PIL import Image

def _pin_mmap_threshold():
    """glibc raises its mmap threshold after big frees, so later image-sized buffers land in the heap and stay
    resident. Pinning it keeps every buffer over 1 MB mmapped and handed back to the OS when freed."""
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").mallopt(-3, 1 << 20)  # M_MMAP_THRESHOLD
    except Exception:
        pass


_pin_mmap_threshold()

# Refuse absurd declared dimensions during Pillow parsing (decompression-bomb guard).
Image.MAX_IMAGE_PIXELS = 40_000_000

MAX_ENCODED_CHARS = 12 * 1024 * 1024   # ~12 MB base64 string
MAX_DECODED_BYTES = 9 * 1024 * 1024    # ~9 MB raw image bytes
MAX_PIXELS = 40_000_000                 # 40 MP
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


def _strip(value: str) -> str:
    if value.startswith("data:") and "," in value:
        return value.split(",", 1)[1]
    return value


# Image processing slots (Phase 21, REQ-240): at most IMAGE_CONCURRENCY decodes per process at once, so ten
# simultaneous large uploads queue (spooled to disk by multipart) instead of each holding a full bitmap in memory.
IMAGE_CONCURRENCY = int(os.environ.get("IMAGE_CONCURRENCY", "2"))
IMAGE_SLOTS = asyncio.Semaphore(IMAGE_CONCURRENCY)
# Their own small thread pool: each thread keeps its own malloc arena, so a few long-lived image threads stay
# far smaller than image work spread across the shared default pool.
_POOL = ThreadPoolExecutor(max_workers=IMAGE_CONCURRENCY, thread_name_prefix="image")
# Multipart intake keeps images at or under this long edge (the web app already sends <= 1280 px, unchanged).
MAX_INTAKE_EDGE = 2560
MIN_INTAKE_EDGE = 1280  # oversize JPEGs decode at the smallest DCT scale that keeps at least this long edge


async def run_image(fn, *args):
    """Run a CPU/memory-heavy image function in a thread, inside an image slot."""
    async with IMAGE_SLOTS:
        return await asyncio.get_running_loop().run_in_executor(_POOL, fn, *args)


async def read_upload(file: UploadFile, field: str = "photo") -> bytes:
    """Read a multipart file in 1 MB chunks, refusing it as soon as it passes the size limit."""
    buf = bytearray()
    while chunk := await file.read(1 << 20):
        buf += chunk
        if len(buf) > MAX_DECODED_BYTES:
            raise HTTPException(status_code=413, detail=f"That {field} is too large. Please use a smaller photo.")
    return bytes(buf)


async def intake_upload(file: UploadFile, field: str = "photo") -> str:
    """Multipart photo -> validated base64, read and checked inside an image slot."""
    async with IMAGE_SLOTS:
        raw = await read_upload(file, field)
        return await asyncio.get_running_loop().run_in_executor(_POOL, validate_image_bytes, raw, field)


def form_model(model, payload: str):
    """The JSON `payload` form field of a multipart upload as `model` (its image field filled by the file)."""
    import json
    from pydantic import ValidationError
    try:
        data = json.loads(payload or "{}")
        return model.model_validate({**(data if isinstance(data, dict) else {}), "image_base64": ""})
    except (ValueError, ValidationError) as e:
        raise HTTPException(status_code=422, detail=f"Invalid upload details: {e}")


def _check(raw: bytes, field: str):
    """Format / pixel checks shared by both intakes; returns (format, width, height)."""
    try:
        with Image.open(io.BytesIO(raw)) as im:
            fmt = im.format
            width, height = im.size
            im.verify()
    except Exception:
        raise HTTPException(status_code=400, detail=f"That {field} is not a valid image.")
    if fmt not in ALLOWED_FORMATS:
        raise HTTPException(status_code=400, detail=f"{field.capitalize()} must be a JPEG, PNG, or WEBP image.")
    if width * height > MAX_PIXELS:
        raise HTTPException(status_code=413, detail=f"That {field}'s resolution is too large.")
    return fmt, width, height


def validate_image_bytes(raw: bytes, field: str = "photo") -> str:
    """Multipart intake: same limits as validate_image, returns base64. Images over MAX_INTAKE_EDGE are decoded at
    reduced size (JPEG draft) and re-saved, so neither intake nor later steps hold a 40 MP bitmap; smaller ones pass
    unchanged."""
    if not raw:
        raise HTTPException(status_code=400, detail=f"Invalid {field}.")
    if len(raw) > MAX_DECODED_BYTES:
        raise HTTPException(status_code=413, detail=f"That {field} is too large. Please use a smaller photo.")
    fmt, width, height = _check(raw, field)
    if max(width, height) > MAX_INTAKE_EDGE:
        long_edge = max(width, height)
        with Image.open(io.BytesIO(raw)) as im:
            exif = im.info.get("exif")
            im.draft("RGB", (math.ceil(MIN_INTAKE_EDGE * width / long_edge), math.ceil(MIN_INTAKE_EDGE * height / long_edge)))
            im.thumbnail((MAX_INTAKE_EDGE, MAX_INTAKE_EDGE))
            if im.mode != "RGB":
                im = im.convert("RGB")
            out = io.BytesIO()
            im.save(out, "JPEG", quality=90, **({"exif": exif} if exif else {}))
        raw = out.getvalue()
    return base64.b64encode(raw).decode()


def validate_image(value, field: str = "image") -> str:
    """Validate a base64 image (data URL or raw base64). Returns the clean base64
    payload (no data-URL prefix). Raises HTTPException on any violation."""
    if not value or not isinstance(value, str):
        raise HTTPException(status_code=400, detail=f"Invalid {field}.")
    b64 = _strip(value).strip()
    if not b64:
        raise HTTPException(status_code=400, detail=f"Invalid {field}.")
    if len(b64) > MAX_ENCODED_CHARS:
        raise HTTPException(status_code=413, detail=f"That {field} is too large. Please use a smaller photo.")
    try:
        raw = base64.b64decode(b64, validate=True)
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid {field} data.")
    if len(raw) > MAX_DECODED_BYTES:
        raise HTTPException(status_code=413, detail=f"That {field} is too large. Please use a smaller photo.")
    _check(raw, field)
    return b64
