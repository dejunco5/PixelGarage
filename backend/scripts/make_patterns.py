"""Generate the two remaining subtle neutral patterns deterministically."""
from PIL import Image, ImageDraw

OUT = "/app/backend/assets/sprite_bgs"
SIZE = 1024

# Diagonal stripes: cream base with faint pale-tan diagonal bands.
base = Image.new("RGB", (SIZE, SIZE), (244, 238, 226))
draw = ImageDraw.Draw(base)
band = 46
for i in range(-SIZE, SIZE * 2, band * 2):
    draw.polygon(
        [(i, 0), (i + band, 0), (i + band + SIZE, SIZE), (i + SIZE, SIZE)],
        fill=(236, 228, 213),
    )
base.save(f"{OUT}/bg_pat_diagonal_stripes.png")

# Polka dots: cream base with faint greige dots.
base2 = Image.new("RGB", (SIZE, SIZE), (245, 239, 228))
d2 = ImageDraw.Draw(base2)
step = 78
r = 11
for y in range(step // 2, SIZE, step):
    off = (step // 2) if (y // step) % 2 else 0
    for x in range(step // 2 + off, SIZE, step):
        d2.ellipse([x - r, y - r, x + r, y + r], fill=(230, 222, 208))
base2.save(f"{OUT}/bg_pat_polka_dots.png")

print("wrote diagonal_stripes + polka_dots")
