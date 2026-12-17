"""Placeholder images for the preview demo seed: drawn locally with PIL (no AI, no stock licences).
Photos: soft-lit scene with the vehicle; artwork: the same vehicle as pixel art; plus event covers and avatars."""
import io
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Body outline (x, y on a 100x50 grid, ground at y=42) and wheel x-positions per body style.
_BODIES = {
    "coupe": ([(6, 36), (10, 28), (30, 25), (42, 15), (66, 15), (80, 26), (94, 29), (95, 37), (6, 38)], (24, 76)),
    "sedan": ([(5, 36), (8, 27), (26, 25), (36, 14), (68, 14), (78, 25), (95, 27), (96, 37), (5, 38)], (23, 77)),
    "hatchback": ([(8, 36), (10, 27), (26, 24), (36, 13), (78, 13), (88, 24), (92, 28), (92, 37), (8, 38)], (26, 76)),
    "roadster": ([(6, 36), (10, 29), (40, 27), (46, 21), (52, 27), (94, 29), (95, 37), (6, 38)], (24, 76)),
    "wagon": ([(5, 36), (8, 27), (24, 25), (33, 14), (90, 14), (94, 26), (95, 37), (5, 38)], (23, 78)),
    "suv": ([(6, 36), (6, 24), (18, 22), (24, 9), (86, 9), (92, 22), (94, 24), (94, 37), (6, 38)], (24, 76)),
    "pickup": ([(4, 36), (5, 24), (20, 22), (26, 10), (50, 10), (54, 22), (96, 22), (96, 37), (4, 38)], (22, 78)),
    "bus": ([(4, 37), (4, 6), (94, 6), (97, 14), (97, 37)], (20, 80)),
}
_WINDOWS = {"coupe": [(32, 25), (43, 17), (64, 17), (74, 25)], "sedan": [(28, 25), (38, 16), (66, 16), (74, 25)],
            "hatchback": [(28, 24), (38, 15), (76, 15), (84, 24)], "roadster": [(42, 27), (46, 23), (50, 27)],
            "wagon": [(26, 25), (35, 16), (88, 16), (90, 25)], "suv": [(20, 22), (26, 11), (84, 11), (88, 22)],
            "pickup": [(22, 22), (28, 12), (48, 12), (50, 22)], "bus": [(10, 10), (92, 10), (92, 20), (10, 20)]}


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def _gradient(w, h, top, bottom):
    im = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return im


def _vehicle(d, ox, oy, s, body, color, wheel=(30, 30, 34)):
    """Draw a side-on vehicle with its bottom-left at (ox, oy) scaled by s per grid unit."""
    c = _rgb(color)
    P = lambda pts: [(ox + x * s, oy + y * s) for x, y in pts]  # noqa: E731
    if body in ("motorcycle", "scooter"):
        for wx in (22, 74):
            d.ellipse([ox + (wx - 10) * s, oy + 28 * s, ox + (wx + 10) * s, oy + 48 * s], fill=wheel)
            d.ellipse([ox + (wx - 4) * s, oy + 34 * s, ox + (wx + 4) * s, oy + 42 * s], fill=(190, 190, 196))
        d.polygon(P([(22, 38), (40, 22), (66, 20), (78, 30), (74, 38), (50, 36)]), fill=c)
        d.polygon(P([(42, 20), (60, 16), (66, 20)]), fill=_shade(c, .6))
        d.line(P([(70, 22), (80, 10)]), fill=(60, 60, 66), width=max(2, int(s * 2)))
        return
    outline, wheels = _BODIES.get(body, _BODIES["coupe"])
    d.polygon(P(outline), fill=c)
    d.polygon(P([(x, y) for x, y in outline if y >= 30] + [(outline[0][0], 34)]), fill=_shade(c, .82))
    if body in _WINDOWS:
        d.polygon(P(_WINDOWS[body]), fill=(176, 214, 234))
    for wx in wheels:
        d.ellipse([ox + (wx - 9) * s, oy + 31 * s, ox + (wx + 9) * s, oy + 49 * s], fill=wheel)
        d.ellipse([ox + (wx - 4) * s, oy + 36 * s, ox + (wx + 4) * s, oy + 44 * s], fill=(200, 200, 206))
    d.rectangle([ox + 90 * s, oy + 30 * s, ox + 94 * s, oy + 33 * s], fill=(255, 226, 140))


def _jpeg(im, q=86):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=q, optimize=True)
    return buf.getvalue()


def vehicle_photo(body, color, seed, w=1024, h=768):
    rnd = random.Random(seed)
    skies = [("#9cc9ec", "#e9f3fb"), ("#f3b38a", "#fbe6cf"), ("#7f95b8", "#d6dde9"), ("#b9d7c3", "#eef5ef")]
    top, bot = skies[rnd.randrange(len(skies))]
    im = _gradient(w, h, _rgb(top), _rgb(bot))
    d = ImageDraw.Draw(im)
    for _ in range(4):  # distant buildings / hills
        x = rnd.randint(-100, w)
        d.rectangle([x, rnd.randint(int(h * .3), int(h * .5)), x + rnd.randint(80, 220), int(h * .62)],
                    fill=_shade(_rgb(bot), rnd.uniform(.7, .85)))
    d.rectangle([0, int(h * .62), w, h], fill=(96, 98, 104))
    d.rectangle([0, int(h * .62), w, int(h * .64)], fill=(150, 150, 156))
    im = im.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(im)
    s = w / 118
    d.ellipse([w * .12, h * .86, w * .88, h * .93], fill=(70, 70, 76))
    _vehicle(d, w * .08, h * .86 - 49 * s, s, body, color)
    return _jpeg(im)


def vehicle_art(body, color, seed, size=1024, px=96):
    rnd = random.Random(seed)
    bg = [(255, 241, 214), (222, 240, 255), (236, 228, 255), (225, 247, 232)][rnd.randrange(4)]
    im = Image.new("RGB", (px, px), bg)
    d = ImageDraw.Draw(im)
    d.ellipse([px * .14, px * .72, px * .86, px * .8], fill=_shade(bg, .78))
    s = px / 118
    _vehicle(d, px * .08, px * .76 - 49 * s, s, body, color)
    return _jpeg(im.resize((size, size), Image.NEAREST), q=90)


def event_cover(title_seed, colors, w=1200, h=675):
    rnd = random.Random(title_seed)
    im = _gradient(w, h, _rgb(colors[0]), _rgb(colors[1]))
    d = ImageDraw.Draw(im)
    d.rectangle([0, int(h * .7), w, h], fill=(70, 72, 80))
    for i in range(7):  # a row of parked cars
        body = rnd.choice(["coupe", "sedan", "suv", "hatchback", "wagon"])
        col = rnd.choice(["#d64545", "#2f6fdb", "#f2b134", "#2e9e6b", "#f4f4f4", "#222428", "#8a5cd6"])
        _vehicle(d, 20 + i * 168, int(h * .72) - 49 * 1.5, 1.5, body, col)
    for i in range(12):  # string lights
        x = i * w / 11
        d.ellipse([x - 7, h * .18 - 7 + (i % 2) * 10, x + 7, h * .18 + 7 + (i % 2) * 10], fill=(255, 230, 150))
    return _jpeg(im.filter(ImageFilter.GaussianBlur(1)))


def avatar(initials, color, size=256):
    im = Image.new("RGB", (size, size), _rgb(color))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype(FONT, int(size * .42))
    except OSError:
        font = ImageFont.load_default()
    box = d.textbbox((0, 0), initials, font=font)
    d.text(((size - (box[2] - box[0])) / 2 - box[0], (size - (box[3] - box[1])) / 2 - box[1]), initials, font=font, fill=(255, 255, 255))
    return _jpeg(im, q=90)


def landmark_photo(seed, sky, ground, body="coupe", car="#d64545", w=1200, h=900):
    """A check-in snapshot: sky, hills, a winding road and the member's car parked in front."""
    rnd = random.Random(seed)
    im = _gradient(w, h, _rgb(sky[0]), _rgb(sky[1]))
    d = ImageDraw.Draw(im)
    d.ellipse([w * .72, h * .1, w * .72 + 110, h * .1 + 110], fill=(255, 236, 180))
    for layer, f in ((0, .75), (1, .9)):  # two ranges of hills
        base = h * (.5 + .08 * layer)
        pts = [(0, h)] + [(x, base - rnd.randint(20, 120)) for x in range(0, w + 150, 150)] + [(w, h)]
        d.polygon(pts, fill=_shade(_rgb(ground), f))
    d.polygon([(w * .44, h * .6), (w * .56, h * .6), (w * .95, h), (w * .05, h)], fill=(70, 72, 80))
    d.line([(w * .5, h * .62), (w * .5, h)], fill=(240, 220, 120), width=6)
    _vehicle(d, w * .08, h * .78 - 49 * 2.4, 2.4, body, car)
    return _jpeg(im.filter(ImageFilter.GaussianBlur(.8)))
