#!/usr/bin/env python3
"""Phase 17 theme check (REQ-201/202/208/212, Q-43/44): reads the theme CSS variables in
frontend/src/index.css and checks, for all 34 themes:
  - AA contrast for each token text/background pair (4.5:1);
  - role colours (primary/secondary/accent/warning/success/destructive) used as icons, bold labels and
    UI parts on background and card (3:1, WCAG 1.4.11 / large text);
  - accent distinct from primary and secondary (hue >= 30 deg, or lightness >= 15 points);
  - route, event and vehicle (primary) map pins distinct from each other.
  python3 scripts/theme_contrast.py [--md path]   # exit 1 on any failure"""
import colorsys
import re
import sys
from pathlib import Path

CSS = Path(__file__).resolve().parent.parent / "frontend" / "src" / "index.css"
THEMES_JS = CSS.parent / "lib" / "themes.js"
TEXT_PAIRS = [("foreground", "background"), ("card-foreground", "card"), ("popover-foreground", "popover"),
              ("muted-foreground", "background"), ("muted-foreground", "card"), ("muted-foreground", "muted"),
              ("primary-foreground", "primary"), ("secondary-foreground", "secondary"), ("accent-foreground", "accent"),
              ("destructive-foreground", "destructive"), ("warning-foreground", "warning"), ("success-foreground", "success")]
ROLE_ON_SURFACE = ["primary", "secondary", "accent", "warning", "success", "destructive"]


def blocks(css):
    out = {}
    for m in re.finditer(r"(:root|\.dark|html\[data-theme=\"([a-z]+)\"\])\s*\{([^}]*)\}", css):
        key = "sunny" if m.group(1) == ":root" else "midnight" if m.group(1) == ".dark" else m.group(2)
        out.setdefault(key, {}).update(dict(re.findall(r"--([a-z-]+):\s*([^;]+);", m.group(3))))
    return out


def rgb(hsl):
    h, s, l = [float(x.strip("%")) for x in hsl.split()[:3]]
    return colorsys.hls_to_rgb(h / 360, l / 100, s / 100)


def lum(c):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = sorted((lum(rgb(a)), lum(rgb(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def distinct(a, b):
    ha, _, la = [float(x.strip("%")) for x in a.split()[:3]]
    hb, _, lb = [float(x.strip("%")) for x in b.split()[:3]]
    dh = abs(ha - hb) % 360
    return min(dh, 360 - dh) >= 30 or abs(la - lb) >= 15


def main():
    css = CSS.read_text()
    raw = blocks(css)
    modes = dict(re.findall(r'id: "([a-z]+)", label: "[^"]+", mode: "(light|dark)"', THEMES_JS.read_text()))
    fails, rows = [], []
    for tid, mode in modes.items():
        v = dict(raw["sunny"])
        if mode == "dark":
            v.update(raw["midnight"])
        v.update(raw.get(tid, {}))
        tf = []
        for fg, bg in TEXT_PAIRS:
            if fg not in v or bg not in v:
                tf.append(f"missing --{fg if fg not in v else bg}")
                continue
            r = ratio(v[fg], v[bg])
            if r < 4.5:
                tf.append(f"{fg}/{bg} {r:.2f}")
        for role in ROLE_ON_SURFACE:
            for surf in ("background", "card"):
                if role in v and ratio(v[role], v[surf]) < 3:
                    tf.append(f"{role} on {surf} {ratio(v[role], v[surf]):.2f}")
        for other in ("primary", "secondary"):
            if not distinct(v["accent"], v[other]):
                tf.append(f"accent too close to {other}")
        # Map pins (shape + icon per type, two colours; shape carries the type, so the old three-pin
        # distinctness check is gone): the icon on its pin fill (main = primary, place = secondary) at 3:1 and
        # the outlined legend glyph on the toggle's card surface at 3:1.
        for fill in ("primary", "secondary"):
            if ratio(v[f"{fill}-foreground"], v[fill]) < 3:
                tf.append(f"{fill} pin icon {ratio(v[fill + '-foreground'], v[fill]):.2f}")
            if ratio(v[fill], v["card"]) < 3:
                tf.append(f"{fill} legend glyph on card {ratio(v[fill], v['card']):.2f}")
        mins = min(ratio(v[f], v[b]) for f, b in TEXT_PAIRS if f in v and b in v)
        rows.append((tid, mode, v.get("primary"), v.get("secondary"), v.get("accent"), v.get("warning"), v.get("success"),
                     f"{mins:.1f}", "pass" if not tf else "FAIL: " + "; ".join(tf)))
        fails += [f"{tid}: {x}" for x in tf]
    md = ["| Theme | Mode | Primary | Secondary | Accent | Warning | Success | Min text contrast | Result |", "|---|---|---|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    if "--md" in sys.argv:
        Path(sys.argv[sys.argv.index("--md") + 1]).write_text("\n".join(md) + "\n")
    for f in fails:
        print(f)
    print(f"theme_contrast: {len(rows)} themes, {len(fails)} failure(s)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
