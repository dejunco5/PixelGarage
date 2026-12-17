"""One-off: move test calls of the removed JSON endpoints (/capture/manual, /recognize) onto the multipart
helpers in conftest (post_capture / post_recognize). Usage: python3 scripts/p21/migrate_upload_tests.py FILE..."""
import ast
import re
import sys

URL = re.compile(r'^f"\{(\w+)\}(/api)?/(capture/manual|recognize)"$')


def convert(src: str):
    out, i, n = [], 0, 0
    tree = ast.parse(src)
    calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "post" and node.args:
            seg = ast.get_source_segment(src, node.args[0]) or ""
            m = URL.match(seg)
            kw = {k.arg: k for k in node.keywords}
            if m and "json" in kw and isinstance(kw["json"].value, ast.Dict):
                calls.append((node, m, kw))
    lines = src.splitlines(keepends=True)
    offs = [0]
    for ln in lines:
        offs.append(offs[-1] + len(ln))

    def pos(lineno, col):
        return offs[lineno - 1] + col
    for node, m, kw in sorted(calls, key=lambda c: (c[0].lineno, c[0].col_offset)):
        d = kw["json"].value
        img, rest = None, []
        for k, v in zip(d.keys, d.values):
            ks = ast.get_source_segment(src, k) if k is not None else None
            vs = ast.get_source_segment(src, v)
            if ks in ('"image_base64"', "'image_base64'"):
                img = vs
            elif k is None:
                rest.append(f"**{vs}")
            else:
                rest.append(f"{ks}: {vs}")
        if img is None:
            continue
        base = m.group(1) if m.group(2) else f"{m.group(1)}[:-4]"
        fn = "post_capture" if m.group(3) == "capture/manual" else "post_recognize"
        sess = ast.get_source_segment(src, node.func.value)
        extra = [f"timeout={ast.get_source_segment(src, kw['timeout'].value)}"] if "timeout" in kw else []
        others = [k for k in kw if k not in ("json", "timeout")]
        if others:
            print("  skip (extra kwargs)", others, "line", node.lineno)
            continue
        args = [sess, img, base] + extra + ([f"**{{{', '.join(rest)}}}"] if rest else [])
        new = f"{fn}({', '.join(args)})"
        a, b = pos(node.lineno, node.col_offset), pos(node.end_lineno, node.end_col_offset)
        out.append(src[i:a] + new)
        i = b
        n += 1
    out.append(src[i:])
    return "".join(out), n


for path in sys.argv[1:]:
    src = open(path).read()
    new, n = convert(src)
    if n:
        need = [f for f in ("post_capture", "post_recognize") if f"{f}(" in new]
        m = re.search(r"^from conftest import ([^\n(]+)$", new, re.M)
        if m:
            have = [x.strip() for x in m.group(1).split(",")]
            add = [f for f in need if f not in have]
            if add:
                new = new.replace(m.group(0), m.group(0) + ", " + ", ".join(add), 1)
        else:
            new = re.sub(r"^(import \w+)$", r"\1\nfrom conftest import " + ", ".join(need), new, count=1, flags=re.M)
        open(path, "w").write(new)
    print(path, n, "call(s) moved")
