"""Phase 18b: compare each lucide icon's current size token with its pre-design-pass size (git 2b24aed^).
Matches the k-th <Tag .../> of the same tag name per file. Prints icons whose old size was bigger than
their token (candidates for icon-lg / icon-xl / icon-feature).  python3 scripts/p18/icon_history.py [--apply]"""
import re, subprocess, sys, pathlib

ROOT = pathlib.Path("/app/frontend/src")
BASE = "2b24aed^"
TOKEN_PX = {"icon-sm": 14, "icon-md": 16, "icon-lg": 20, "icon-xl": 24, "icon-art": 40, "icon-feature": 48}
TAG = re.compile(r"<([A-Z][\w.]*)\b([^<>]*?)/>", re.S)
PX = {"3": 12, "3.5": 14, "4": 16, "5": 20, "6": 24, "7": 28, "8": 32, "9": 36, "10": 40, "12": 48, "14": 56, "16": 64, "20": 80}


def old_px(attrs):
    m = re.search(r"(?<![\w:-])h-(\d+(?:\.5)?)\b", attrs)
    if m:
        return PX.get(m.group(1))
    m = re.search(r"\bsize=\{?\"?(\d+)", attrs)
    return int(m.group(1)) if m else None


def token(attrs):
    m = re.search(r"(?<![\w-])(icon-(?:sm|md|lg|xl|art|feature))(?![\w-])", attrs)
    return m.group(1) if m else None


def main():
    out = []
    for f in sorted(ROOT.rglob("*.jsx")):
        rel = str(f.relative_to(ROOT))
        try:
            old = subprocess.run(["git", "show", f"{BASE}:frontend/src/{rel}"], capture_output=True, text=True, cwd="/app", check=True).stdout
        except subprocess.CalledProcessError:
            continue
        cur = f.read_text()
        olds = {}
        for m in TAG.finditer(old):
            olds.setdefault(m.group(1), []).append(m.group(2))
        seen = {}
        for m in TAG.finditer(cur):
            tag, attrs = m.group(1), m.group(2)
            t = token(attrs)
            k = seen.get(tag, 0); seen[tag] = k + 1
            if not t or k >= len(olds.get(tag, [])):
                continue
            px = old_px(olds[tag][k])
            if px and px > TOKEN_PX[t] + 1:
                out.append((rel, cur.count("\n", 0, m.start()) + 1, tag, t, px))
    for r in out:
        print(f"{r[0]}:{r[1]} <{r[2]}> {r[3]} was {r[4]}px")
    print(len(out), "icons smaller than before")


main()
