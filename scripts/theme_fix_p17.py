#!/usr/bin/env python3
"""One-off Phase 17 theme fixer: nudges only the values that fail scripts/theme_contrast.py.
Hue and saturation are kept and only lightness moves, except where accent or pins must change hue to be
distinct, which takes the smallest rotation. It also adds --warning/--success to every theme."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import theme_contrast as tc  # noqa: E402

css = tc.CSS.read_text()
modes = dict(re.findall(r'id: "([a-z]+)", label: "[^"]+", mode: "(light|dark)"', tc.THEMES_JS.read_text()))
raw = tc.blocks(css)
H = lambda s: [float(x.strip("%")) for x in s.split()[:3]]
fmt = lambda h, s, l: f"{round(h) % 360} {round(s)}% {round(l)}%"
WHITE, INK = "0 0% 100%", "220 20% 10%"


def solve(v, token, h, s, l0, extra=lambda c: True):
    """Lightness closest to l0 so token passes fg (4.5), surfaces (3) and `extra`; may swap its foreground."""
    fgs = [v.get(f"{token}-foreground")] if v.get(f"{token}-foreground") else []
    fgs += [x for x in (WHITE, INK) if x not in fgs]
    best = None  # smallest lightness change over all foreground choices; ties keep the current foreground
    for i, fg in enumerate(fgs):
        for d in range(0, 101):
            if best and d >= best[0]:
                break
            hit = next((l for l in (l0 - d, l0 + d) if 3 <= l <= 97 and (lambda c: tc.ratio(fg, c) >= 4.5 and tc.ratio(c, v["background"]) >= 3
                        and tc.ratio(c, v["card"]) >= 3 and extra(c))(fmt(h, s, l))), None)
            if hit is not None:
                best = (d, fmt(h, s, hit), fg)
                break
    if best:
        return best[1], best[2]
    raise SystemExit(f"no solution for {token}")


changes = {}
for tid, mode in modes.items():
    v = dict(raw["sunny"])
    if mode == "dark":
        v.update(raw["midnight"])
    v.update(raw.get(tid, {}))
    ch = {}
    dark = mode == "dark"
    # muted-foreground: 4.5 on background, card and muted
    h, s, l = H(v["muted-foreground"])
    for d in range(0, 80):
        lc = l + d if dark else l - d
        c = fmt(h, s, lc)
        if all(tc.ratio(c, v[b]) >= 4.5 for b in ("background", "card", "muted")):
            break
    if c != v["muted-foreground"]:
        ch["muted-foreground"] = c
    v.update(ch)
    for token in ("primary", "secondary", "destructive"):
        h, s, l = H(v[token])
        c, fg = solve(v, token, h, s, l)
        if c != v[token]:
            ch[token] = v[token] = c
        if fg != v.get(f"{token}-foreground"):
            ch[f"{token}-foreground"] = v[f"{token}-foreground"] = fg
    # warning (amber) / success (green): theme-aware, saturation from the theme's primary
    ps = H(v["primary"])[1]
    for token, hue, l0 in (("warning", 38, 60 if dark else 40), ("success", 145, 52 if dark else 32)):
        sat = max(55, min(90, ps))
        c, fg = solve(v, token, hue, sat, l0)
        ch[token], ch[f"{token}-foreground"] = c, fg
        v[token], v[f"{token}-foreground"] = c, fg
    # accent: distinct from primary + secondary, smallest hue rotation, then lightness
    h, s, l = H(v["accent"])
    ok = lambda c: tc.distinct(c, v["primary"]) and tc.distinct(c, v["secondary"])
    best = None
    for rot in [0] + [r for k in range(10, 190, 10) for r in (k, -k)]:
        try:
            c, fg = solve(v, "accent", h + rot, s, l, ok)
            best = (c, fg)
            break
        except SystemExit:
            continue
    if best[0] != v["accent"]:
        ch["accent"] = v["accent"] = best[0]
    if best[1] != v.get("accent-foreground"):
        ch["accent-foreground"] = v["accent-foreground"] = best[1]
    # pins: route / event distinct from each other and from vehicle (primary)
    for pin, others in (("route-pin", ("primary",)), ("event-pin", ("primary", "route-pin"))):
        h, s, l = H(v[pin])
        for rot in [0] + [r for k in range(10, 190, 10) for r in (k, -k)]:
            c = fmt(h + rot, s, l)
            if all(tc.distinct(c, v[o]) for o in others) and tc.ratio(c, v["background"]) >= 3:
                break
        if c != v[pin]:
            ch[pin] = v[pin] = c
    changes[tid] = ch


def write(sel_rx, tid, ch):
    global css
    m = re.search(sel_rx + r"\s*\{([^}]*)\}", css)
    body = m.group(1)
    for k, val in ch.items():
        if re.search(rf"--{k}:\s*[^;]+;", body):
            body = re.sub(rf"--{k}:\s*[^;]+;", f"--{k}: {val};", body)
        else:
            body = body.rstrip() + f"\n        --{k}: {val};\n    "
    css = css[:m.start(1)] + body + css[m.end(1):]


for tid, ch in changes.items():
    sel = r":root" if tid == "sunny" else r"\.dark" if tid == "midnight" else rf'html\[data-theme="{tid}"\]'
    write(sel, tid, ch)
    print(tid, ", ".join(f"{k}={v}" for k, v in ch.items() if k not in ("warning", "success", "warning-foreground", "success-foreground")))
tc.CSS.write_text(css)
