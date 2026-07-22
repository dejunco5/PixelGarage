"""Sprite post-processing.

The AI image model renders the vehicle as a cel-shaded pixel-art sprite on a
flat, neutral light-grey studio background (see the prompt in services/ai.py).
We keep that render exactly as produced — the neutral background IS the sprite's
background. No neural segmentation / background removal is performed (that was
the old, memory-heavy rembg step), so nothing about the sprite's framing,
angle or content changes here."""
import io
import base64
import logging

from PIL import Image

logger = logging.getLogger(__name__)


def _to_png_data_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def finalize_sprite(render_src, vtype: str | None = None, bg_id: str | None = None):
    """AI render (bytes / data-url / stored media ref) -> dict with the sprite as
    a PNG data URL. Returns None on failure. The render is used as-is (on its
    neutral studio background); no cropping or background removal."""
    try:
        if isinstance(render_src, (bytes, bytearray)):
            img = Image.open(io.BytesIO(bytes(render_src)))
        else:
            from services.storage import load_bytes_sync
            raw = load_bytes_sync(str(render_src))
            if raw is None:
                raise ValueError("cannot decode sprite source")
            img = Image.open(io.BytesIO(raw))
        return {"sprite": _to_png_data_url(img.convert("RGB"))}
    except Exception as e:
        logger.error(f"Sprite finalize failed: {e}")
        return None
