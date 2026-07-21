"""Server-boundary image validation for user-supplied uploads (SEC-003).

Bounds the encoded/decoded byte size, restricts to real image formats via a
Pillow decode, and guards against decompression bombs (pixel cap) before any
image bytes are decoded/stored. Raises HTTPException(400/413) on violation.
"""
import io
import base64

from fastapi import HTTPException
from PIL import Image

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
    try:
        with Image.open(io.BytesIO(raw)) as im:
            fmt = im.format
            width, height = im.size
            im.verify()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail=f"That {field} is not a valid image.")
    if fmt not in ALLOWED_FORMATS:
        raise HTTPException(status_code=400, detail=f"{field.capitalize()} must be a JPEG, PNG, or WEBP image.")
    if width * height > MAX_PIXELS:
        raise HTTPException(status_code=413, detail=f"That {field}'s resolution is too large.")
    return b64
