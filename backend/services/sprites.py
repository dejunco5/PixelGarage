"""Sprite post-processing: chroma-key the green render background to a
transparent cutout, then composite it onto one of 10 pre-made cozy backgrounds."""
import io
import os
import base64
import random
import logging

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

BG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "sprite_bgs")

# 10 pre-created backgrounds: 5 soft gradients + 5 subtle patterns.
BACKGROUNDS = [
    "bg_grad_cream_peach",
    "bg_grad_sage_cream",
    "bg_grad_dusty_blue_lavender",
    "bg_grad_sand_terracotta",
    "bg_grad_grey_offwhite",
    "bg_pat_sunburst_rays",
    "bg_pat_graph_grid",
    "bg_pat_checkerboard",
    "bg_pat_diagonal_stripes",
    "bg_pat_polka_dots",
]

CANVAS = 1024
SUBJECT_FRAC = 0.82  # sprite occupies ~82% of the canvas' longest edge


def _decode(src) -> Image.Image:
    """Accept raw bytes or a data URL / base64 string -> PIL image."""
    if isinstance(src, (bytes, bytearray)):
        raw = bytes(src)
    else:
        s = str(src)
        if s.startswith("data:") and "," in s:
            s = s.split(",", 1)[1]
        raw = base64.b64decode(s)
    return Image.open(io.BytesIO(raw))


def green_screen_cutout(img: Image.Image) -> Image.Image:
    """Remove a flat chroma-green background -> autocropped RGBA cutout."""
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    R, G, B = arr[..., 0], arr[..., 1], arr[..., 2]
    # "Greenness" = how much green dominates red & blue. High on the background,
    # low/negative on the vehicle (even on genuinely green paint it stays lower
    # than the pure chroma key because the key is far more saturated).
    greenness = G - np.maximum(R, B)
    inner, outer = 45.0, 95.0
    alpha = np.clip((outer - greenness) / (outer - inner), 0.0, 1.0)

    # Despill: kill the green fringe on soft/edge pixels.
    edge = alpha < 0.95
    cap = np.maximum(R, B)
    newG = np.where(edge & (G > cap), cap, G)

    out = np.dstack([R, newG, B, alpha * 255.0]).astype(np.uint8)
    rgba = Image.fromarray(out, "RGBA")

    bbox = rgba.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    return rgba


def _load_bg(bg_id: str) -> Image.Image:
    bg = Image.open(os.path.join(BG_DIR, f"{bg_id}.png")).convert("RGBA")
    if bg.size != (CANVAS, CANVAS):
        bg = bg.resize((CANVAS, CANVAS), Image.LANCZOS)
    return bg


def composite_on_background(cutout: Image.Image, bg_id: str | None = None, exclude: str | None = None):
    """Center the cutout on a random (or given) background. Returns (data_url, bg_id)."""
    if bg_id is None:
        pool = [b for b in BACKGROUNDS if b != exclude] or BACKGROUNDS
        bg_id = random.choice(pool)
    canvas = _load_bg(bg_id)

    w, h = cutout.size
    target = int(CANVAS * SUBJECT_FRAC)
    scale = target / float(max(w, h))
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    sprite = cutout.resize((nw, nh), Image.LANCZOS)

    x = (CANVAS - nw) // 2
    y = (CANVAS - nh) // 2
    canvas.alpha_composite(sprite, (x, y))

    buf = io.BytesIO()
    canvas.convert("RGB").save(buf, format="PNG")
    data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    return data_url, bg_id


DEMO_CUTOUT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "demo", "demo_cutout.png")


def composite_demo(exclude: str | None = None):
    """Composite the pre-seeded demo cutout on a random background (no AI)."""
    cut = Image.open(DEMO_CUTOUT).convert("RGBA")
    return composite_on_background(cut, exclude=exclude)


def _to_png_data_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def finalize_sprite(green_src, bg_id: str | None = None):
    """green render (bytes/data-url) -> dict with composited sprite, transparent
    cutout and the chosen background id. Returns None on failure."""
    try:
        img = _decode(green_src)
        cutout = green_screen_cutout(img)
        composited, chosen = composite_on_background(cutout, bg_id)
        return {
            "sprite": composited,
            "sprite_transparent": _to_png_data_url(cutout),
            "sprite_bg": chosen,
        }
    except Exception as e:
        logger.error(f"Sprite finalize failed: {e}")
        return None
