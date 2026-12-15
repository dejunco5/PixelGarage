"""Info-page content inventory (Phase 10, Q-21).

Needs the review seed (scripts/info_review/seed_info.py plant) and a Playwright venv:
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/inventory.py before|after
  /root/pwenv/bin/python scripts/info_review/inventory.py diff
Writes test_reports/info_unify/inventory_<label>.json + .md; diff writes inventory_diff.md.
"""
import asyncio, json, re, sys

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
OUT = __import__("os").environ.get("INV_OUT", "/app/test_reports/info_unify")
PW = "Velvet-Piston-48z"
ONLY = __import__("os").environ.get("INV_ONLY")  # optional variant-name filter
M, A = "member.test@example.com", "admin.test@example.com"
O = "tscheck-other@example.com"  # plain second member, planted by seed_info.py
VEH, BEETLE, ROUTE, UP, PAST = "tscheck-veh-911", "tscheck-veh-beetle", "tscheck-route-ggp", "evt_tscheckupcoming", "evt_tscheckpast"
ROOTS = ['[data-testid="vehicle-info-overlay"]', '[data-testid="info-shell"]', 'main']  # vehicle first: its phone drawer wraps an info-shell
# (name, viewer, how): how = ("card", page, testid) or ("url", path)
VARIANTS = [
    ("vehicle_garage_owner", M, ("card", "/garage", f"gallery-card-{VEH}")),
    ("vehicle_photoonly_owner", M, ("card", "/garage", f"gallery-card-{BEETLE}")),
    ("vehicle_community_owner", M, ("card", "/feed", f"feed-card-{VEH}")),
    ("vehicle_community_other_admin", A, ("card", "/feed", f"feed-card-{VEH}")),
    ("route_owner", M, ("url", f"/routes/{ROUTE}")),
    ("route_other_admin", A, ("url", f"/routes/{ROUTE}")),
    ("route_guest", None, ("url", f"/routes/{ROUTE}")),
    ("event_upcoming_host", M, ("url", f"/events/{UP}")),
    ("event_upcoming_other_admin", A, ("url", f"/events/{UP}")),
    ("event_past_other_admin", A, ("url", f"/events/{PAST}")),
    ("event_upcoming_guest", None, ("url", f"/events/{UP}")),
    ("vehicle_community_other_member", O, ("card", "/feed", f"feed-card-{VEH}")),
    ("route_other_member", O, ("url", f"/routes/{ROUTE}")),
    ("event_upcoming_other_member", O, ("url", f"/events/{UP}")),
]
NORM = [(re.compile(r"cmt_[a-z0-9]+"), "cmt_X"), (re.compile(r"evp_[a-z0-9]+"), "evp_X"),
        (re.compile(r"\d+ (min|h|d|hours?|days?|minutes?) ago", re.I), "N ago"), (re.compile(r"\b\d{1,2}:\d{2}\b"), "HH:MM"), (re.compile(r"#\d+"), "#N")]
COLLECT = """(sels) => {
  let root = null; for (const s of sels) { root = document.querySelector(s); if (root) break; }
  if (!root) return {root: null, testids: [], texts: []};
  const ids = [...root.querySelectorAll('[data-testid]')].map(e => e.dataset.testid);
  const sel = 'button, a, h1, h2, h3, h4, label, [role=tab], [role=switch], p, li, span, dt, dd, time';
  const texts = [...root.querySelectorAll(sel)].filter(e => e.offsetParent !== null || e.getClientRects().length)
    .map(e => (e.children.length ? [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(' ') : e.textContent)
      .replace(/\\s+/g, ' ').trim()).filter(t => t && t.length < 160);
  const aria = [...root.querySelectorAll('[aria-label]')].map(e => 'aria:' + e.getAttribute('aria-label'));
  return {root: root.getAttribute('data-testid') || root.tagName, testids: ids, texts: [...texts, ...aria]};
}"""


def norm(s):
    for r, v in NORM:
        s = r.sub(v, s)
    return s


async def login(b, w, email):
    from playwright.async_api import async_playwright  # noqa: F401
    ctx = await b.new_context(viewport={"width": w, "height": 900 if w > 500 else 844}, has_touch=w < 500, is_mobile=w < 500)
    await ctx.route("**/api/admin/integrations-health*", lambda r: r.abort())
    page = await ctx.new_page()
    if email:
        await page.goto(f"{BASE}/login")
        await page.fill('input[type="email"]', email)
        await page.fill('input[type="password"]', PW)
        await page.click('[data-testid="auth-submit"]')
        await page.wait_for_url(lambda u: "/login" not in u, timeout=20000)
    else:
        await page.goto(f"{BASE}/home")
    try:
        await page.click('[data-testid="consent-accept"]', timeout=3000)
    except Exception:
        pass
    return ctx, page


async def scroll_all(page):
    await page.evaluate("""async () => { const els = [document.scrollingElement, ...document.querySelectorAll('*')]
      .filter(e => e && e.scrollHeight > e.clientHeight + 20 && ['auto','scroll'].includes(getComputedStyle(e).overflowY) || e === document.scrollingElement);
      for (const el of els) { for (let y = 0; y <= el.scrollHeight; y += 400) { el.scrollTop = y; await new Promise(r => setTimeout(r, 60)); } } }""")
    await page.wait_for_timeout(1200)


async def run(label):
    from playwright.async_api import async_playwright
    result = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            for name, who, how in VARIANTS:
                if ONLY and ONLY not in name:
                    continue
                ctx, page = await login(b, w, who)
                if how[0] == "card":
                    await page.goto(f"{BASE}{how[1]}")
                    await page.locator(f'[data-testid="{how[2]}"]').first.click(timeout=20000)
                    await page.wait_for_selector('[data-testid="vehicle-info-overlay"]', timeout=15000)
                else:
                    await page.goto(f"{BASE}{how[1]}")
                try:
                    await page.wait_for_load_state("networkidle", timeout=10000)
                except Exception:
                    pass
                await page.wait_for_timeout(2000)
                await scroll_all(page)
                data = await page.evaluate(COLLECT, ROOTS)
                result[f"{name}@{w}"] = {"root": data["root"], "testids": sorted({norm(t) for t in data["testids"]}),
                                          "texts": sorted({norm(t) for t in data["texts"]})}
                print(label, name, w, data["root"], len(data["testids"]), len(data["texts"]))
                await ctx.close()
        await b.close()
    json.dump(result, open(f"{OUT}/inventory_{label}.json", "w"), indent=1)
    with open(f"{OUT}/inventory_{label}.md", "w") as f:
        f.write(f"# Info-page inventory ({label})\n\nPer variant (type_context_viewer@width): container, testids, visible texts/aria labels.\n")
        for k, v in result.items():
            f.write(f"\n## {k}\ncontainer: `{v['root']}`\n\n**testids ({len(v['testids'])})**: " + ", ".join(f"`{t}`" for t in v["testids"]))
            f.write(f"\n\n**texts ({len(v['texts'])})**: " + " | ".join(v["texts"]) + "\n")


def diff():
    b, a = json.load(open(f"{OUT}/inventory_before.json")), json.load(open(f"{OUT}/inventory_after.json"))
    allowed = json.load(open(f"{OUT}/inventory_allowed.json")) if __import__("os").path.exists(f"{OUT}/inventory_allowed.json") else {}
    lines, total = ["# Inventory diff (before → after)\n"], 0
    for side in (b, a):  # re-normalise (patterns may have been added after capture)
        for v in side.values():
            v["texts"], v["testids"] = sorted({norm(t) for t in v["texts"]}), sorted({norm(t) for t in v["testids"]})
    for k in b:
        miss_ids = sorted(set(b[k]["testids"]) - set(a.get(k, {}).get("testids", [])))
        miss_txt = sorted(set(b[k]["texts"]) - set(a.get(k, {}).get("texts", [])))
        miss_txt = [t for t in miss_txt if t not in allowed.get("texts", [])]
        miss_ids = [t for t in miss_ids if t not in allowed.get("testids", [])]
        total += len(miss_ids) + len(miss_txt)
        added = sorted(set(a.get(k, {}).get("testids", [])) - set(b[k]["testids"]))
        lines.append(f"\n## {k}\nmissing testids: {miss_ids or 'none'}\nmissing texts: {miss_txt or 'none'}\nnew testids: {added or 'none'}\n")
    lines.insert(1, f"\n**Total missing: {total}**\n")
    if allowed:
        lines.insert(2, f"\nAllowed replacements (documented): {json.dumps(allowed)}\n")
    open(f"{OUT}/inventory_diff.md", "w").write("".join(lines))
    print("total missing", total)


if __name__ == "__main__":
    diff() if sys.argv[1] == "diff" else asyncio.run(run(sys.argv[1]))
