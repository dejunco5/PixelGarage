"""Sprite post-processing: use neural subject segmentation (rembg / BiRefNet) to
cut the vehicle out of its render background, then composite the transparent
cutout onto one of the pre-made cozy backgrounds.

We use content-based segmentation instead of colour chroma-keying so the cutout
works reliably for EVERY vehicle colour (green, magenta, white, black, etc.) —
colour keying always failed on vehicles that shared the key colour."""
import io
import os
import base64
import random
import logging

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from rembg import remove, new_session

logger = logging.getLogger(__name__)

# Highest-quality segmentation model that runs comfortably in this container
# (BiRefNet-general itself is ~1GB and OOMs; the lite variant keeps the sharp
# edges at ~224MB). The session is loaded once and reused across requests.
SEG_MODEL = "birefnet-general-lite"
_seg_session = None


def _get_session():
    global _seg_session
    if _seg_session is None:
        logger.info(f"Loading rembg segmentation model: {SEG_MODEL}")
        _seg_session = new_session(SEG_MODEL)
    return _seg_session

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
    """Accept raw bytes, a data URL/base64 string, or a stored media URL/path
    (fetched from object storage) -> PIL image."""
    if isinstance(src, (bytes, bytearray)):
        raw = bytes(src)
    else:
        from services.storage import load_bytes_sync
        raw = load_bytes_sync(str(src))
        if raw is None:
            raise ValueError("cannot decode image source")
    return Image.open(io.BytesIO(raw))


def segment_cutout(img: Image.Image) -> Image.Image:
    """Neural background removal -> autocropped RGBA cutout.

    Uses a segmentation model (BiRefNet) that identifies the vehicle as the
    salient foreground object and removes everything else, REGARDLESS of the
    vehicle's paint colour. This replaces the old magenta/green chroma-key,
    which broke whenever a vehicle shared the key colour."""
    rgb = img.convert("RGB")
    out = remove(rgb, session=_get_session(), post_process_mask=True).convert("RGBA")
    bbox = out.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox()
    if bbox:
        out = out.crop(bbox)
    return out


def _load_bg(bg_id: str) -> Image.Image:
    bg = Image.open(os.path.join(BG_DIR, f"{bg_id}.png")).convert("RGBA")
    if bg.size != (CANVAS, CANVAS):
        bg = bg.resize((CANVAS, CANVAS), Image.LANCZOS)
    return bg


# The scenic backgrounds are vivid; mute them so they never compete with the
# sprite. Blend toward a soft warm off-white veil (lowers contrast/saturation,
# effectively lowering the scene's visual "alpha") — the sprite then pops.
BG_VEIL = (247, 243, 236)
BG_VEIL_STRENGTH = 0.42


def _mute_bg(bg: Image.Image) -> Image.Image:
    veil = Image.new("RGBA", bg.size, (*BG_VEIL, 255))
    return Image.blend(bg.convert("RGBA"), veil, BG_VEIL_STRENGTH)


def _place_cutout(cutout: Image.Image):
    """Scale the cutout to SUBJECT_FRAC of the canvas and center it.
    Returns (resized_sprite, x, y) — shared by the composite and the framed
    transparent output so both are laid out identically (no reframing jump)."""
    w, h = cutout.size
    target = int(CANVAS * SUBJECT_FRAC)
    scale = target / float(max(w, h))
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    sprite = cutout.resize((nw, nh), Image.LANCZOS)
    x = (CANVAS - nw) // 2
    y = (CANVAS - nh) // 2
    return sprite, x, y


def frame_cutout(cutout: Image.Image) -> Image.Image:
    """Place the cutout on a 1024x1024 TRANSPARENT canvas using the exact same
    scale/position as composite_on_background, so the background-free sprite is
    framed identically to the composited one."""
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    sprite, x, y = _place_cutout(cutout)
    canvas.alpha_composite(sprite, (x, y))
    return canvas


def composite_on_background(cutout: Image.Image, bg_id: str | None = None,
                            vtype: str | None = None, exclude: str | None = None):
    """Center the cutout on a background from the vehicle type's set.
    Returns (data_url, bg_id)."""
    if bg_id is None:
        pool = backgrounds_for_type(vtype)
        choices = [b for b in pool if b != exclude] or pool
        bg_id = random.choice(choices)
    canvas = _load_bg(bg_id)
    canvas = _mute_bg(canvas)

    sprite, x, y = _place_cutout(cutout)

    # Soft drop shadow derived from the sprite's own silhouette so the vehicle
    # always reads clearly against ANY background (grounds it, adds separation).
    shadow = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    alpha = sprite.getchannel("A")
    tint = Image.new("RGBA", sprite.size, (0, 0, 0, 255))
    tint.putalpha(alpha)
    offset = max(6, int(CANVAS * 0.012))
    shadow.alpha_composite(tint, (x, y + offset))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(8, int(CANVAS * 0.02))))
    shadow = Image.eval(shadow.getchannel("A"), lambda a: int(a * 0.45))
    shadow_layer = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    shadow_layer.putalpha(shadow)
    canvas.alpha_composite(shadow_layer)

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


def finalize_sprite(render_src, vtype: str | None = None, bg_id: str | None = None):
    """AI render (bytes/data-url) -> dict with composited sprite, transparent
    cutout and the chosen background id. Returns None on failure."""
    try:
        img = _decode(render_src)
        cutout = segment_cutout(img)
        composited, chosen = composite_on_background(cutout, bg_id, vtype=vtype)
        return {
            "sprite": composited,
            "sprite_transparent": _to_png_data_url(frame_cutout(cutout)),
            "sprite_bg": chosen,
            "suspect": _sprite_suspect(cutout),
        }
    except Exception as e:
        logger.error(f"Sprite finalize failed: {e}")
        return None
