"""Phase 17 helper: find primary-coloured classes on non-interactive JSX (REQ-204) and optionally re-role them.
  python3 scripts/p17/primary_roles.py            # report
  python3 scripts/p17/primary_roles.py --apply    # celebration files -> accent, others -> neutral
Interactive = inside <button>/<a>/<Link>/<NavLink>/<label>/<input>/<select>/<summary>, or a state-dependent
(ternary) or hover/focus/active/group-hover class. Class constants outside JSX tags are left alone."""
import re, sys, glob
sys.path.insert(0, "/app/scripts")
from style_guard import CELEBRATION_FILES  # noqa: E402

SRC = "/app/frontend/src/"
INTER = {"button", "a", "Link", "NavLink", "label", "input", "select", "textarea", "summary", "CompactCard", "InfoAction", "ShareMenu"}
TAG = re.compile(r"<(/?)([A-Za-z][\w.]*)|/>|>")
CLS = re.compile(r"(?<![\w:-])(text|bg|border|ring|fill|stroke|from|to|via|shadow)-primary(?:/[0-9]+)?(?![\w-])")


def scan(text):
    stack, hits, i = [], [], 0
    tag_open = None  # (name, start) while inside an opening tag
    depth = 0
    for m in re.finditer(r"<(/?)([A-Za-z][\w.]*)|(/>)|(>)|(\{)|(\})", text):
        if m.group(5):
            depth += 1; continue
        if m.group(6):
            depth -= 1; continue
        if m.group(2) is not None and depth >= 0:
            if m.group(1):
                if stack and stack[-1] == m.group(2):
                    stack.pop()
                tag_open = None
            else:
                tag_open = (m.group(2), m.start())
        elif m.group(3) and tag_open:
            seg = text[tag_open[1]:m.end()]
            hits.append((tag_open[0], list(stack), tag_open[1], m.end()))
            tag_open = None
        elif m.group(4) and tag_open:
            hits.append((tag_open[0], list(stack), tag_open[1], m.end()))
            stack.append(tag_open[0]); tag_open = None
    return hits


def neutral(c):
    c = re.sub(r"(?<![\w:-])text-primary(?![\w/-])", "text-foreground", c)
    c = re.sub(r"(?<![\w:-])bg-primary(?:/[0-9]+)?(?![\w-])", "bg-muted", c)
    c = re.sub(r"(?<![\w:-])(border|ring)-primary(?:/[0-9]+)?(?![\w-])", r"\1-border", c)
    return c


def run(apply):
    total = 0
    for f in sorted(glob.glob(SRC + "**/*.jsx", recursive=True)):
        rel = f[len(SRC):]
        if rel.startswith("components/ui/"):
            continue
        text = open(f).read()
        edits = []
        for name, stack, a, b in scan(text):
            seg = text[a:b]
            if name in INTER or any(t in INTER for t in stack) or not CLS.search(seg):
                continue
            for cm in re.finditer(r'className=("[^"]*"|\{`[^`]*`\})', seg):
                val = cm.group(1)
                if "?" in val and val.startswith("{`"):
                    continue  # state-dependent (selected) styling
                parts = [p for p in CLS.finditer(val)]
                if not parts:
                    continue
                is_icon = re.match(r"[A-Z]", name) and ("icon-" in val)
                if rel in CELEBRATION_FILES:
                    new = CLS.sub(lambda m: m.group(0).replace("primary", "accent"), val)
                elif is_icon:
                    new = re.sub(r"(?<![\w:-])text-primary(?![\w/-])", "text-muted-foreground", val)
                else:
                    new = neutral(val)
                total += 1
                if not apply:
                    print(f"{rel}:{text.count(chr(10), 0, a) + 1} <{name}> {val[:90]}")
                edits.append((a + cm.start(1), a + cm.end(1), new))
        if apply and edits:
            for s0, e0, new in sorted(edits, reverse=True):
                text = text[:s0] + new + text[e0:]
            open(f, "w").write(text)
    print("non-interactive primary:", total)


run("--apply" in sys.argv)
