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


def _hex_rgb(hex_str: str):
    h = (hex_str or "").lstrip("#")
    if len(h) != 6:
        return None
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return None


def _bg_canvas(side: int, bg: dict | None):
    """A square background canvas that matches the chosen scan-time background
    (solid color or vertical gradient), or None for default/scene modes where we
    fall back to sampling the render's own corners."""
    mode = (bg or {}).get("mode")
    if mode == "color":
        rgb = _hex_rgb(bg.get("color"))
        return Image.new("RGB", (side, side), rgb) if rgb else None
    if mode == "gradient":
        top = _hex_rgb(bg.get("color_top"))
        bottom = _hex_rgb(bg.get("color_bottom"))
        if not top or not bottom:
            return None
        # Build a 1px-wide vertical gradient then stretch to the full square
        # (fast, and rows line up with a full-height portrait render's own
        # gradient so the padding blends seamlessly).
        strip = Image.new("RGB", (1, side))
        sp = strip.load()
        denom = max(1, side - 1)
        for y in range(side):
            t = y / denom
            sp[0, y] = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        return strip.resize((side, side))
    return None


def _pad_to_square(img: Image.Image, bg: dict | None = None) -> Image.Image:
    """Center the render on a square canvas so sprites always sit in a square
    frame. For color/gradient backgrounds the padding is filled with the exact
    chosen background so the whole frame is that color/gradient (no white bars).
    For default/scene the padding samples the render's own corner background so
    it blends. The vehicle itself is never scaled or cropped."""
    img = img.convert("RGB")
    w, h = img.size
    if w == h:
        return img
    side = max(w, h)
    canvas = _bg_canvas(side, bg)
    if canvas is None:
        px = img.load()
        corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
        fill = tuple(sum(c[i] for c in corners) // len(corners) for i in range(3))
        canvas = Image.new("RGB", (side, side), fill)
    canvas.paste(img, ((side - w) // 2, (side - h) // 2))
    return canvas


def finalize_sprite(render_src, vtype: str | None = None, background: dict | None = None):
    """AI render (bytes / data-url / stored media ref) -> dict with the sprite as
    a PNG data URL. Returns None on failure. The render is used as-is, only
    centered onto a square canvas; padding matches the chosen background so the
    entire frame is the selected color/gradient."""
    try:
        if isinstance(render_src, (bytes, bytearray)):
            img = Image.open(io.BytesIO(bytes(render_src)))
        else:
            from services.storage import load_bytes_sync
            raw = load_bytes_sync(str(render_src))
            if raw is None:
                raise ValueError("cannot decode sprite source")
            img = Image.open(io.BytesIO(raw))
        return {"sprite": _to_png_data_url(_pad_to_square(img, background))}
    except Exception as e:
        logger.error(f"Sprite finalize failed: {e}")
        return None
