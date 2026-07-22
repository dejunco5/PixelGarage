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


def _pad_to_square(img: Image.Image) -> Image.Image:
    """Center the render on a square canvas so sprites always sit in a square
    frame (like the old composited output). The padding is filled with the
    render's own studio-grey background (sampled from the corners) so it blends
    seamlessly — no scenery is added and the vehicle itself is untouched."""
    img = img.convert("RGB")
    w, h = img.size
    if w == h:
        return img
    side = max(w, h)
    px = img.load()
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    bg = tuple(sum(c[i] for c in corners) // len(corners) for i in range(3))
    canvas = Image.new("RGB", (side, side), bg)
    canvas.paste(img, ((side - w) // 2, (side - h) // 2))
    return canvas


def finalize_sprite(render_src, vtype: str | None = None, bg_id: str | None = None):
    """AI render (bytes / data-url / stored media ref) -> dict with the sprite as
    a PNG data URL. Returns None on failure. The render is used as-is (on its
    neutral studio background), only centered onto a square canvas; no cropping
    or background removal."""
    try:
        if isinstance(render_src, (bytes, bytearray)):
            img = Image.open(io.BytesIO(bytes(render_src)))
        else:
            from services.storage import load_bytes_sync
            raw = load_bytes_sync(str(render_src))
            if raw is None:
                raise ValueError("cannot decode sprite source")
            img = Image.open(io.BytesIO(raw))
        return {"sprite": _to_png_data_url(_pad_to_square(img))}
    except Exception as e:
        logger.error(f"Sprite finalize failed: {e}")
        return None
