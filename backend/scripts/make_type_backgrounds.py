"""Generate 3 subtle, neutral, vehicle-type-inspired background patterns for each
of the 15 recognized vehicle types (45 total). Low-contrast so they never compete
with sprites or app themes. Output: /app/backend/assets/sprite_bgs/bg_<slug>_<n>.png
"""
import os, math, random
from PIL import Image, ImageDraw

OUT = "/app/backend/assets/sprite_bgs"
os.makedirs(OUT, exist_ok=True)
S = 1024

# Three neutral, cozy-retro palettes (base + a close, slightly darker "ink").
PALETTES = [
    {"base": (245, 239, 227), "ink": (230, 221, 204)},  # warm cream / tan
    {"base": (239, 241, 237), "ink": (224, 229, 222)},  # soft sage-grey
    {"base": (237, 240, 244), "ink": (223, 229, 237)},  # cool blue-grey
]


def canvas(pi):
    img = Image.new("RGB", (S, S), PALETTES[pi]["base"])
    return img, ImageDraw.Draw(img, "RGBA"), PALETTES[pi]["ink"]


def ink(c, a=255):
    return (c[0], c[1], c[2], a)


# ---- motif generators -------------------------------------------------------
def m_hlines(d, c, gap=54, w=6):
    for y in range(0, S + gap, gap):
        d.line([(0, y), (S, y)], fill=ink(c), width=w)


def m_tread(d, c):
    gap, bh, bw = 46, 20, 26
    for j, y in enumerate(range(0, S + gap, gap)):
        off = (bw) if j % 2 else 0
        for x in range(-bw + off, S + bw, bw * 2):
            d.rounded_rectangle([x, y, x + bw, y + bh], radius=4, fill=ink(c))


def m_lanes(d, c):
    for x in range(80, S, 150):
        d.line([(x, 0), (x, S)], fill=ink(c, 120), width=3)
    for x in range(155, S, 150):
        for y in range(0, S, 90):
            d.line([(x, y), (x, y + 46)], fill=ink(c), width=8)


def m_wheels(d, c, step=150, rings=3):
    r0 = step * 0.36
    for y in range(step // 2, S, step):
        off = step // 2 if (y // step) % 2 else 0
        for x in range(step // 2 + off, S, step):
            for k in range(rings):
                rr = r0 * (1 - k / (rings + 0.4))
                d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=ink(c), width=4)


def m_chevron(d, c, size=60, w=7):
    for row, y in enumerate(range(-size, S + size, size)):
        for x in range(-size, S + size, size * 2):
            d.line([(x, y + size), (x + size, y), (x + size * 2, y + size)], fill=ink(c), width=w, joint="curve")


def m_chevron_sm(d, c):
    m_chevron(d, c, size=38, w=5)


def m_chain(d, c, step=74):
    rw, rh = 40, 22
    for j, y in enumerate(range(0, S + step, step)):
        for x in range(0, S + step, step):
            horiz = (x // step + j) % 2 == 0
            if horiz:
                d.ellipse([x - rw // 2, y - rh // 2, x + rw // 2, y + rh // 2], outline=ink(c), width=5)
            else:
                d.ellipse([x - rh // 2, y - rw // 2, x + rh // 2, y + rw // 2], outline=ink(c), width=5)


def m_triangles(d, c, size=64):
    for j, y in enumerate(range(0, S + size, size)):
        off = size // 2 if j % 2 else 0
        for x in range(-size, S + size, size):
            up = (x // size + j) % 2 == 0
            xx = x + off
            if up:
                d.polygon([(xx, y + size), (xx + size // 2, y), (xx + size, y + size)], outline=ink(c), width=4)
            else:
                d.polygon([(xx, y), (xx + size // 2, y + size), (xx + size, y)], outline=ink(c), width=4)


def m_grid(d, c, cell=104, w=5):
    for x in range(0, S + cell, cell):
        d.line([(x, 0), (x, S)], fill=ink(c), width=w)
    for y in range(0, S + cell, cell):
        d.line([(0, y), (S, y)], fill=ink(c), width=w)


def m_windows(d, c, cell=118, pad=20):
    for y in range(pad, S - pad, cell):
        for x in range(pad, S - pad, cell):
            d.rounded_rectangle([x, y, x + cell - 30, y + cell - 34], radius=16, outline=ink(c), width=5)


def m_dots(d, c, step=78, r=13):
    for j, y in enumerate(range(step // 2, S, step)):
        off = step // 2 if j % 2 else 0
        for x in range(step // 2 + off, S, step):
            d.ellipse([x - r, y - r, x + r, y + r], fill=ink(c))


def m_circles_sm(d, c, step=88, r=20):
    for j, y in enumerate(range(step // 2, S, step)):
        off = step // 2 if j % 2 else 0
        for x in range(step // 2 + off, S, step):
            d.ellipse([x - r, y - r, x + r, y + r], outline=ink(c), width=5)


def m_dashes_v(d, c, gap=60):
    for x in range(40, S, gap):
        for y in range(0, S, 70):
            d.line([(x, y), (x, y + 38)], fill=ink(c), width=6)


def m_dashes_diag(d, c):
    gap = 96
    for k in range(-S, S * 2, gap):
        for t in range(0, S, 90):
            x0, y0 = k + t, t
            d.line([(x0, y0), (x0 + 46, y0 + 46)], fill=ink(c), width=6)


def m_hazard(d, c, band=78, w=30):
    for k in range(-S, S * 2, band):
        d.line([(k, 0), (k + S, S)], fill=ink(c, 150), width=w)


def m_hex(d, c, size=64):
    h = size * math.sqrt(3) / 2
    for row, y in enumerate(range(0, int(S + h), int(h))):
        off = size * 0.75 if row % 2 else 0
        for x in range(0, S + size, int(size * 1.5)):
            cx = x + off
            pts = [(cx + size / 2 * math.cos(math.radians(a)), y + size / 2 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
            d.polygon(pts, outline=ink(c), width=4)


def m_furrows(d, c):
    gap = 46
    for y in range(0, S + gap, gap):
        pts = [(x, y + 10 * math.sin(x / 90.0)) for x in range(0, S + 10, 12)]
        d.line(pts, fill=ink(c), width=5, joint="curve")


def m_waves(d, c):
    gap = 52
    for y in range(0, S + gap, gap):
        pts = [(x, y + 12 * math.sin(x / 70.0)) for x in range(0, S + 10, 10)]
        d.line(pts, fill=ink(c), width=5, joint="curve")


def m_mountains(d, c):
    for k, base in enumerate(range(S, 0, -150)):
        step = 200
        pts = [(-40, base)]
        for x in range(-40, S + step, step):
            pts.append((x + step // 2, base - 120))
            pts.append((x + step, base))
        pts += [(S + 40, base + 300), (-40, base + 300)]
        d.polygon(pts, fill=ink(c, 90))


def m_clouds(d, c):
    random.seed(7)
    for _ in range(26):
        x = random.randint(0, S); y = random.randint(0, S); w = random.randint(70, 140); h = w * 0.55
        for dx, dy, s in [(-w*0.3, 0, 0.7), (w*0.3, 0, 0.7), (0, -h*0.2, 1.0)]:
            d.ellipse([x + dx - w*s/2, y + dy - h*s/2, x + dx + w*s/2, y + dy + h*s/2], fill=ink(c, 110))


def m_concentric_big(d, c):
    cx, cy = S // 2, S // 2
    for r in range(50, int(S * 0.8), 70):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ink(c), width=5)


def m_dashes_ring(d, c):
    cx, cy = S // 2, S // 2
    for r in range(70, int(S * 0.8), 90):
        n = max(12, int(r / 12))
        for i in range(n):
            a0 = (360 / n) * i
            d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + (360 / n) * 0.55, fill=ink(c), width=6)


def m_tracks(d, c):
    for y in (S * 0.42, S * 0.58):
        d.line([(0, y), (S, y)], fill=ink(c), width=8)
    for x in range(0, S, 46):
        d.line([(x, S * 0.40), (x, S * 0.60)], fill=ink(c), width=6)
    for y in range(0, S, 150):
        if S * 0.35 < y < S * 0.65:
            continue
        d.line([(0, y), (S, y)], fill=ink(c, 90), width=4)


MOTIFS = {
    "hlines": m_hlines, "tread": m_tread, "lanes": m_lanes, "wheels": m_wheels,
    "chevron": m_chevron, "chevron_sm": m_chevron_sm, "chain": m_chain,
    "triangles": m_triangles, "grid": m_grid, "windows": m_windows, "dots": m_dots,
    "circles_sm": m_circles_sm, "dashes_v": m_dashes_v, "dashes_diag": m_dashes_diag,
    "hazard": m_hazard, "hex": m_hex, "furrows": m_furrows, "waves": m_waves,
    "mountains": m_mountains, "clouds": m_clouds, "concentric_big": m_concentric_big,
    "dashes_ring": m_dashes_ring, "tracks": m_tracks,
}

# type slug -> 3 (motif, palette_index) inspired by that vehicle type
CONFIG = {
    "car":        [("tread", 0), ("lanes", 1), ("wheels", 2)],
    "motorcycle": [("chevron", 0), ("chain", 1), ("wheels", 2)],
    "scooter":    [("dots", 0), ("chevron_sm", 1), ("circles_sm", 2)],
    "bicycle":    [("wheels", 0), ("triangles", 1), ("chain", 2)],
    "truck":      [("grid", 0), ("hlines", 1), ("chevron", 2)],
    "van":        [("windows", 0), ("dots", 1), ("chevron", 2)],
    "bus":        [("windows", 0), ("dashes_v", 1), ("dots", 2)],
    "utility":    [("hazard", 0), ("hex", 1), ("wheels", 2)],
    "tractor":    [("furrows", 0), ("hlines", 1), ("dots", 2)],
    "recreation": [("mountains", 0), ("triangles", 1), ("waves", 2)],
    "boat":       [("waves", 0), ("circles_sm", 1), ("chevron", 2)],
    "airplane":   [("clouds", 0), ("dashes_diag", 1), ("triangles", 2)],
    "helicopter": [("concentric_big", 0), ("dashes_ring", 1), ("dots", 2)],
    "train":      [("tracks", 0), ("dashes_v", 1), ("windows", 2)],
    "other":      [("dots", 0), ("triangles", 1), ("chevron", 2)],
}


def build():
    montage = Image.new("RGB", (S // 4 * 3, S // 4 * 15), (40, 40, 40))
    for row, (slug, specs) in enumerate(CONFIG.items()):
        for n, (motif, pi) in enumerate(specs, 1):
            img, d, c = canvas(pi)
            MOTIFS[motif](d, c)
            img.save(f"{OUT}/bg_{slug}_{n}.png")
            montage.paste(img.resize((S // 4, S // 4)), ((n - 1) * S // 4, row * S // 4))
    montage.save("/tmp/bg_montage.png")
    print("generated 45 backgrounds + montage")


if __name__ == "__main__":
    build()
