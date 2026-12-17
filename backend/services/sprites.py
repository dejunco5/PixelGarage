"""Sprite post-processing.

The AI image model renders the vehicle as artwork. We keep
that render as produced (only centered on a square canvas), except for two
post-effects applied here: a duotone luminance map (mode="duotone") and a
Art Garage trading-card frame with a nameplate (mode="card")."""
import io
import os
import base64
import logging

from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

_FONT_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts")

# Card frame palette (Art Garage brand) and rarity-tier accent colours.
_CARD_CREAM = (251, 239, 217)
_CARD_TERRA = (226, 116, 79)
_CARD_INK = (77, 57, 57)
_TIER_COLORS = {
    "mythic": (225, 29, 72),
    "legendary": (230, 179, 60),
    "epic": (155, 108, 220),
    "rare": (74, 144, 226),
    "uncommon": (86, 176, 110),
    "common": (150, 150, 158),
}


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


def _font(name: str, size: int):
    try:
        return ImageFont.truetype(os.path.join(_FONT_DIR, name), size)
    except Exception:
        return ImageFont.load_default()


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


def _apply_duotone(img: Image.Image, palette: str) -> Image.Image:
    """Map the render's luminance onto a two-colour ramp (shadow -> highlight)."""
    from services.backgrounds import DUOTONES
    pair = DUOTONES.get(palette)
    if not pair:
        return img
    dark, light = pair["dark"], pair["light"]
    gray = img.convert("L")
    luts = [[round(dark[c] + (light[c] - dark[c]) * i / 255) for i in range(256)] for c in range(3)]
    channels = [gray.point(luts[c]) for c in range(3)]
    return Image.merge("RGB", channels)


def _render_card(sprite_sq: Image.Image, meta: dict) -> Image.Image:
    """Wrap a square sprite in an Art Garage trading-card frame with a nameplate
    (vehicle name + rarity pill). Output stays square so it fits square cards."""
    S = sprite_sq.width
    card = Image.new("RGB", (S, S), _CARD_CREAM)
    d = ImageDraw.Draw(card)

    border = max(6, int(S * 0.018))
    d.rectangle([0, 0, S - 1, S - 1], outline=_CARD_TERRA, width=border)

    pad = int(S * 0.06)
    plate_h = int(S * 0.17)
    # Vehicle art area (above the nameplate).
    area_top = pad
    area_bottom = S - pad - plate_h - int(S * 0.03)
    area_w = S - 2 * pad
    area_h = area_bottom - area_top
    scale = min(area_w / sprite_sq.width, area_h / sprite_sq.height)
    nw, nh = int(sprite_sq.width * scale), int(sprite_sq.height * scale)
    art = sprite_sq.resize((nw, nh))
    card.paste(art, (pad + (area_w - nw) // 2, area_top + (area_h - nh) // 2))

    # Nameplate bar.
    plate_x0, plate_y0, plate_x1, plate_y1 = pad, S - pad - plate_h, S - pad, S - pad
    d.rounded_rectangle([plate_x0, plate_y0, plate_x1, plate_y1],
                        radius=int(plate_h * 0.22), fill=_CARD_TERRA)
    name = (meta.get("name") or "Unknown Vehicle").strip().upper()
    name_font = _font("Fredoka.ttf", int(plate_h * 0.34))
    # Shrink name font until it fits the plate width.
    max_w = (plate_x1 - plate_x0) - int(S * 0.06)
    size = int(plate_h * 0.34)
    while size > 10 and d.textlength(name, font=name_font) > max_w:
        size -= 2
        name_font = _font("Fredoka.ttf", size)
    d.text((plate_x0 + int(S * 0.03), plate_y0 + int(plate_h * 0.16)), name,
           font=name_font, fill=_CARD_CREAM)

    # Rarity pill.
    tier = (meta.get("tier") or "").lower()
    if tier in _TIER_COLORS:
        # Accent-label font — matches the web UI's Share Tech Mono labels.
        pill_font = _font("ShareTechMono-Regular.ttf", int(plate_h * 0.26))
        label = tier.upper()
        tw = d.textlength(label, font=pill_font)
        pill_h = int(plate_h * 0.42)
        pill_w = int(tw + S * 0.04)
        px1 = plate_x1 - int(S * 0.025)
        px0 = px1 - pill_w
        py0 = plate_y0 + int(plate_h * 0.52)
        d.rounded_rectangle([px0, py0, px1, py0 + pill_h], radius=pill_h // 2,
                            fill=_TIER_COLORS[tier])
        # Centre using the glyphs' actual bounding box so it's font-agnostic.
        lb = d.textbbox((0, 0), label, font=pill_font)
        lh = lb[3] - lb[1]
        ty = py0 + (pill_h - lh) / 2 - lb[1]
        d.text((px0 + (pill_w - tw) / 2, ty), label, font=pill_font, fill=(255, 255, 255))
    return card


def _unbox_panel(img: Image.Image, tone: str) -> Image.Image:
    """The model sometimes paints the style's backdrop as an inset "poster" panel on a contrasting
    canvas (dark panel on white, or white panel on grey/dark). If so, crop to the panel and extend it
    with its own edge colour so the background runs edge to edge. tone: "dark" | "light" | "#rrggbb"
    (a light or textured backdrop: a pixel is panel when nearer that swatch than the margin)."""
    img = img.convert("RGB")
    if tone.startswith("#"):
        return _unbox_swatch_panel(img, tone)
    w, h = img.size
    gray = img.convert("L")
    ring = [gray.crop((0, 0, w, 4)), gray.crop((0, h - 4, w, h)), gray.crop((0, 0, 4, h)), gray.crop((w - 4, 0, w, h))]
    ring_px = sorted(v for r in ring for v in r.tobytes())
    if tone == "dark":
        in_panel = lambda v: v < 60
    else:
        # White panel: the canvas may be only slightly off-white (e.g. ~240), so compare against the ring.
        ring_med = ring_px[len(ring_px) // 2]
        if ring_med >= 253:
            return img  # already white edge to edge
        cut = max(ring_med + 3, 200)
        in_panel = lambda v: v >= cut
    # Outer 4px ring must NOT be panel-coloured (it's an inset panel, not already full-bleed).
    if sum(1 for v in ring_px if not in_panel(v)) < 0.9 * len(ring_px):
        return img
    box = gray.point(lambda v: 255 if in_panel(v) else 0).getbbox()  # panel only; ignores soft drop shadows
    if not box:
        return img
    x0, y0, x1, y1 = box
    if (x1 - x0) * (y1 - y0) < 0.25 * w * h:
        return img
    # The panel's own edges must be (almost entirely) panel-coloured, i.e. a real inset box.
    inner = gray.crop((x0 + 3, y0 + 3, x1 - 3, y1 - 3))
    iw, ih = inner.size
    edges = [inner.crop((0, 0, iw, 2)), inner.crop((0, ih - 2, iw, ih)),
             inner.crop((0, 0, 2, ih)), inner.crop((iw - 2, 0, iw, ih))]
    edge_px = [v for e in edges for v in e.tobytes()]
    if sum(1 for v in edge_px if in_panel(v)) / max(1, len(edge_px)) < 0.9:
        return img
    panel = img.crop((x0 + 3, y0 + 3, x1 - 3, y1 - 3))
    px = panel.load()
    pw, ph = panel.size
    corners = [px[1, 1], px[pw - 2, 1], px[1, ph - 2], px[pw - 2, ph - 2]]
    fill = tuple(sum(c[i] for c in corners) // 4 for i in range(3))
    side = max(pw, ph)
    canvas = Image.new("RGB", (side, side), fill)
    canvas.paste(panel, ((side - pw) // 2, (side - ph) // 2))
    return canvas.resize((max(w, h), max(w, h)), Image.LANCZOS)


def _unbox_swatch_panel(img: Image.Image, swatch: str) -> Image.Image:
    """_unbox_panel for paper / wood / bone / stone backdrops, whose panel can be close to a white or
    cream margin: classify each pixel by whichever is nearer, the style swatch or the margin colour."""
    w, h = img.size
    sw = tuple(int(swatch[i:i + 2], 16) for i in (1, 3, 5))
    ring = [img.crop((0, 0, w, 4)), img.crop((0, h - 4, w, h)), img.crop((0, 0, 4, h)), img.crop((w - 4, 0, w, h))]
    ring_px = [r.getpixel((x, y)) for r in ring for y in range(r.height) for x in range(r.width)]
    margin = tuple(sorted(p[i] for p in ring_px)[len(ring_px) // 2] for i in range(3))

    def d2(a, b):
        return sum((a[i] - b[i]) ** 2 for i in range(3))
    if d2(margin, sw) < 24 ** 2:
        return img  # the edge already is the backdrop: full-bleed
    n = 128  # build the panel mask on a small copy (speed); nearest-colour rule tolerates grain
    small = img.resize((n, n), Image.BILINEAR)
    spx = small.load()
    mask = Image.new("L", (n, n), 0)
    mp = mask.load()
    for y in range(n):
        for x in range(n):
            p = spx[x, y]
            ds = d2(p, sw)
            if ds < d2(p, margin) and ds < 90 ** 2:
                mp[x, y] = 255
    box = mask.getbbox()
    if not box:
        return img
    x0, y0, x1, y1 = box
    if (x1 - x0) * (y1 - y0) < 0.25 * n * n or box == (0, 0, n, n):
        return img
    # The panel's own edges must be mostly backdrop-coloured (a real inset box, not a stray shape).
    edge = [mp[x, yy] for x in range(x0, x1) for yy in (y0 + 1, y1 - 2)]
    edge += [mp[xx, y] for y in range(y0, y1) for xx in (x0 + 1, x1 - 2)]
    if sum(1 for v in edge if v) / max(1, len(edge)) < 0.75:
        return img
    sx, sy, m = w / n, h / n, 3  # back to full size, stepping inside the panel's own edge line
    panel = img.crop((int(x0 * sx) + m, int(y0 * sy) + m, int(x1 * sx) - m, int(y1 * sy) - m))
    pw, ph = panel.size
    px = panel.load()
    corners = [px[1, 1], px[pw - 2, 1], px[1, ph - 2], px[pw - 2, ph - 2]]
    fill = tuple(sum(c[i] for c in corners) // 4 for i in range(3))
    side = max(pw, ph)
    canvas = Image.new("RGB", (side, side), fill)
    canvas.paste(panel, ((side - pw) // 2, (side - ph) // 2))
    return canvas.resize((max(w, h), max(w, h)), Image.LANCZOS)


def finalize_sprite(render_src, vtype: str | None = None, background: dict | None = None,
                    card_meta: dict | None = None, panel_tone: str | None = None):
    """AI render (bytes / data-url / stored media ref) -> dict with the sprite as
    a PNG data URL. Returns None on failure. The render is centered onto a square
    canvas; for duotone/card modes the corresponding post-effect is then applied."""
    try:
        if isinstance(render_src, (bytes, bytearray)):
            img = Image.open(io.BytesIO(bytes(render_src)))
        else:
            from services.storage import load_bytes_sync
            raw = load_bytes_sync(str(render_src))
            if raw is None:
                raise ValueError("cannot decode sprite source")
            img = Image.open(io.BytesIO(raw))
        if panel_tone and (background or {}).get("mode", "default") == "default":
            img = _unbox_panel(img, panel_tone)
        sq = _pad_to_square(img, background)
        finish = (background or {}).get("finish")
        if finish == "duotone":
            sq = _apply_duotone(sq, (background or {}).get("palette"))
        elif finish == "card":
            sq = _render_card(sq, card_meta or {})
        return {"sprite": _to_png_data_url(sq)}
    except Exception as e:
        logger.error(f"Sprite finalize failed: {e}")
        return None
