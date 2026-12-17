"""Phase 18b one-off: apply the context icon sizes from scripts/p18/icon_history.py output (pre-design-pass sizes).
20px -> icon-lg, 24/28px -> icon-xl, 48/56px -> icon-feature, 64px -> icon-feature-lg. Close-button X icons stay icon-md."""
import re, subprocess, pathlib

ROOT = pathlib.Path("/app/frontend/src")
MAP = {20: "icon-lg", 24: "icon-xl", 28: "icon-xl", 48: "icon-feature", 56: "icon-feature", 64: "icon-feature-lg"}
SKIP = {("components/InfoShell.jsx", "X"), ("components/VehicleInfoOverlay.jsx", "X")}
TAG = re.compile(r"<([A-Z][\w.]*)\b([^<>]*?)/>", re.S)
out = subprocess.run(["python3", "/app/scripts/p18/icon_history.py"], capture_output=True, text=True).stdout
todo = {}
for line in out.splitlines():
    m = re.match(r"(\S+):(\d+) <(\S+)> (icon-\w+) was (\d+)px", line)
    if m and int(m.group(5)) in MAP and m.group(4) != "icon-sm" and (m.group(1), m.group(3)) not in SKIP:
        todo.setdefault(m.group(1), set()).add((int(m.group(2)), m.group(3), m.group(4), MAP[int(m.group(5))]))
n = 0
for rel, items in todo.items():
    f = ROOT / rel
    s = f.read_text()
    def rep(m):
        global n
        line = s.count("\n", 0, m.start()) + 1
        for (ln, tag, old, new) in items:
            if ln == line and tag == m.group(1):
                n += 1
                return m.group(0).replace(old, new, 1)
        return m.group(0)
    f.write_text(TAG.sub(rep, s))
print("resized", n, "icons in", len(todo), "files")
