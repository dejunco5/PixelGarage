"""Sprite post-processing: chroma-key the green render background to a
transparent cutout, then composite it onto one of 10 pre-made cozy backgrounds."""
import io
import os
import base64
import random
import logging

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

logger = logging.getLogger(__name__)

BG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "sprite_bgs")

# 3 subtle, type-inspired backgrounds per recognized vehicle type.
TYPE_SLUGS = {
    "Car": "car", "Motorcycle": "motorcycle", "Scooter": "scooter",
    "Bicycle": "bicycle", "Truck": "truck", "Van": "van", "Bus": "bus",
    "Utility": "utility", "Tractor": "tractor", "Recreation": "recreation",
    "Boat": "boat", "Airplane": "airplane", "Helicopter": "helicopter",
    "Train": "train", "Other": "other",
    # common synonyms the data may contain
    "SUV": "car", "Crossover": "car", "Pickup": "truck", "Moped": "scooter",
    "Yacht": "boat", "Jet": "airplane", "Snowmobile": "recreation",
}

BACKGROUNDS_BY_TYPE = {
    slug: [f"bg_{slug}_1", f"bg_{slug}_2", f"bg_{slug}_3"]
    for slug in TYPE_SLUGS.values()
}


def backgrounds_for_type(vtype: str | None):
    slug = TYPE_SLUGS.get((vtype or "").strip(), "other")
    return BACKGROUNDS_BY_TYPE.get(slug, BACKGROUNDS_BY_TYPE["other"])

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
    """Remove the flat chroma-MAGENTA background -> autocropped RGBA cutout.

    Magenta (RGB 255,0,255) is used as the key because vehicles and outdoor
    reflections are essentially never magenta — this avoids the green-screen
    traps (a green car sharing the key colour, or green foliage bleeding through
    glass). We key on 'magenta-ness' = min(R,B) - G, which is very high only on
    the pure key and near-zero/negative on every common car colour (green, blue,
    red, white, silver, even purple), so a simple per-pixel key both strips the
    backdrop AND any key-colour that leaked through window glass."""
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    R, G, B = arr[..., 0], arr[..., 1], arr[..., 2]
    keyish = np.minimum(R, B) - G          # ~255 on pure magenta, <=~90 on real paint

    inner, outer = 110.0, 175.0
    alpha = np.clip((outer - keyish) / (outer - inner), 0.0, 1.0)

    # Despill: neutralise the magenta fringe on soft/edge pixels (pull R,B toward G).
    edge = alpha < 0.95
    newR = np.where(edge & (R > G), np.maximum(G, np.minimum(R, B)), R)
    newB = np.where(edge & (B > G), np.maximum(G, np.minimum(R, B)), B)

    out = np.dstack([newR, G, newB, alpha * 255.0]).astype(np.uint8)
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


def composite_on_background(cutout: Image.Image, bg_id: str | None = None,
                            vtype: str | None = None, exclude: str | None = None):
    """Center the cutout on a background from the vehicle type's set.
    Returns (data_url, bg_id)."""
    if bg_id is None:
        pool = backgrounds_for_type(vtype)
        choices = [b for b in pool if b != exclude] or pool
        bg_id = random.choice(choices)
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
    """Composite the pre-seeded demo cutout (a Car) on a Car background (no AI)."""
    cut = Image.open(DEMO_CUTOUT).convert("RGBA")
    return composite_on_background(cut, vtype="Car", exclude=exclude)


def _to_png_data_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _sprite_suspect(cutout: Image.Image) -> bool:
    """Heuristic: does the cutout look broken? A mis-keyed vehicle (e.g. a green
    car whose body was erased) leaves ONE large TRANSPARENT region enclosed by
    the opaque outline. We flag only when the biggest enclosed hole is a large
    share of the vehicle's bounding box — small enclosed gaps (bike wheels,
    window cutouts) stay well under the threshold, avoiding false alarms."""
    rgba = cutout.convert("RGBA")
    bbox = rgba.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    a = np.asarray(rgba.getchannel("A"))
    if a.size == 0:
        return True
    opaque = a > 128
    if opaque.mean() < 0.05:              # almost nothing opaque -> broken
        return True

    transparent = np.where(~opaque, 255, 0).astype(np.uint8)
    tmask = Image.fromarray(transparent, "L").copy()
    h, w = a.shape
    px = tmask.load()
    for x in range(0, w, 6):
        for y in (0, h - 1):
            if px[x, y] == 255:
                ImageDraw.floodfill(tmask, (x, y), 128, thresh=0)
    for y in range(0, h, 6):
        for x in (0, w - 1):
            if px[x, y] == 255:
                ImageDraw.floodfill(tmask, (x, y), 128, thresh=0)

    # Largest remaining (border-disconnected) transparent component = biggest hole.
    total = float(a.size)
    max_hole = 0
    while True:
        carr = np.asarray(tmask)
        pts = np.argwhere(carr == 255)
        if len(pts) == 0:
            break
        y, x = int(pts[0][0]), int(pts[0][1])
        before = int((carr == 255).sum())
        ImageDraw.floodfill(tmask, (x, y), 64, thresh=0)
        after = int((np.asarray(tmask) == 255).sum())
        max_hole = max(max_hole, before - after)
    return (max_hole / total) > 0.35


def finalize_sprite(green_src, vtype: str | None = None, bg_id: str | None = None):
    """green render (bytes/data-url) -> dict with composited sprite, transparent
    cutout and the chosen background id. Returns None on failure."""
    try:
        img = _decode(green_src)
        cutout = green_screen_cutout(img)
        composited, chosen = composite_on_background(cutout, bg_id, vtype=vtype)
        return {
            "sprite": composited,
            "sprite_transparent": _to_png_data_url(cutout),
            "sprite_bg": chosen,
            "suspect": _sprite_suspect(cutout),
        }
    except Exception as e:
        logger.error(f"Sprite finalize failed: {e}")
        return None
