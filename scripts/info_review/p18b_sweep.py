"""Phase 18b pairing sweep: every coverage surface at 390 + 1440 (admin signed in, plus guest pages).
Flags (a) adjacent buttons in the same row (same parent, vertically overlapping) whose heights differ > 2px or whose
shape (rounded-full pill vs rounded rect) differs, and (b) icons smaller than their context size.
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p18b_sweep.py [width ...]"""
import asyncio, json, re, sys
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
LOGIN = re.search(r'page\.evaluate\("""(async \(\) => fetch\(\'/api/auth/login\'.*?)"""\)', open("/app/scripts/info_review/p16_sweep.py").read()).group(1)
# (name, path, optional click testid to open a dialog/overlay first)
PAGES = [
    ("home", "/home", None), ("discover", "/feed?view=discover", None), ("discover-jump", "/feed?view=discover&panel=trending", None),
    ("feed", "/feed?view=feed", None), ("feed-routes", "/feed?tab=routes", None), ("feed-events", "/feed?view=events", None),
    ("news", "/feed?view=news", None), ("encyclopedia", "/feed?view=encyclopedia", None),
    ("encyclopedia-entry", "/encyclopedia/porsche|911", None), ("garage", "/garage", None), ("garage-routes", "/garage?tab=routes", None),
    ("garage-events", "/garage?tab=events", None), ("vehicle-info", "/garage?focus=demo-v-volvo", "gallery-card-demo-v-volvo"),
    ("vehicle-delete", "/garage?focus=demo-v-volvo", "gallery-card-demo-v-volvo>info-delete-btn"),
    ("route", "/routes/demo-r-headlands", None), ("event", "/events/demo-e-concours", None), ("map", "/map", None),
    ("profile", "/profile", None), ("settings", "/settings", None), ("settings-delete", "/settings", "delete-account-btn"),
    ("whats-new", "/whats-new", None), ("support", "/support", None), ("route-new", "/routes/new", None), ("capture", "/capture", None),
    ("events-new", "/events/new", None), ("admin-overview", "/admin?tab=overview", None), ("admin-system", "/admin?tab=system", None),
    ("admin-users", "/admin?tab=users", None), ("admin-security", "/admin?tab=security", None), ("admin-reports", "/admin?tab=reports", None),
    ("notifications", "/home", "notif-bell-btn"), ("create-menu", "/home", "bottom-nav-capture|nav-capture"), ("404", "/nope-404", None),
]
GUEST = [("landing", "/", None), ("login", "/login", None), ("register", "/register", None), ("privacy", "/privacy", None),
         ("g-discover", "/feed?view=discover", None), ("g-map", "/map", None), ("verify", "/verify-email?token=x", None),
         ("reset", "/reset-password?token=x", None), ("confirm-email", "/confirm-email-change?token=x", None)]
JS = """() => {
  const vis = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    let o = 1; for (let e = el; e; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && cs.pointerEvents !== 'none' && o > 0.05 && r.bottom > 0 && r.top < innerHeight * 6; };
  const isBtn = (el) => el.matches('.btn-primary-cozy, .btn-ghost-cozy, .btn-danger-cozy, .pill-cozy, [role="tab"]') && !el.closest('.leaflet-container, [data-pairing-ok]');
  const shape = (el) => { const cs = getComputedStyle(el); const r = parseFloat(cs.borderTopLeftRadius); const h = el.getBoundingClientRect().height;
    if (cs.borderTopWidth === '0px' && cs.backgroundColor === 'rgba(0, 0, 0, 0)') return 'bare'; return r >= h / 2 - 1 ? 'round' : 'rect'; };
  const pairs = [];
  const parents = new Set([...document.querySelectorAll('button, a, [role="tab"]')].filter(isBtn).filter(vis).map(b => b.parentElement));
  for (const p of parents) {
    const kids = [...p.children].filter(c => isBtn(c) && vis(c));
    for (let i = 0; i + 1 < kids.length; i++) {
      const a = kids[i].getBoundingClientRect(), b = kids[i + 1].getBoundingClientRect();
      if (Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) < Math.min(a.height, b.height) / 2) continue;  // not the same row
      const sa = shape(kids[i]), sb = shape(kids[i + 1]);
      if (sa === 'bare' || sb === 'bare') continue;
      const id = (el) => el.dataset.testid || el.getAttribute('aria-label') || el.textContent.trim().slice(0, 24);
      if (Math.abs(a.height - b.height) > 2 || sa !== sb)
        pairs.push(`${id(kids[i])} (${Math.round(a.height)} ${sa}) | ${id(kids[i + 1])} (${Math.round(b.height)} ${sb})`);
    }
  }
  const small = [];
  const ctx = [['[data-testid="bottom-tab-bar"] a svg', 20], ['[data-testid="app-header"] nav a svg', 20], ['[data-testid^="create-opt-"] svg', 20],
               ['[data-testid="page-header-icon"] svg', 20], ['[data-testid="bottom-nav-capture"] svg', 24], ['[data-testid$="-tile-icon"] svg', 24],
               ['[data-testid$="-step-icon"] svg', 20]];
  for (const [sel, min] of ctx) for (const s of document.querySelectorAll(sel)) {
    if (!vis(s)) continue; const w = s.getBoundingClientRect().width; if (w + 0.5 < min) small.push(`${sel.split(' ')[0]} ${Math.round(w)}<${min}`); }
  for (const c of document.querySelectorAll('.section-heading > .heading-count')) {
    const prev = c.previousElementSibling; if (!prev || !vis(c)) continue;
    const gap = c.getBoundingClientRect().left - prev.getBoundingClientRect().right;
    if (gap < 6) small.push(`heading-count gap ${Math.round(gap)}px <${c.closest('[data-testid]')?.dataset.testid || ''}>`);
  }
  return { pairs: [...new Set(pairs)], small: [...new Set(small)] };
}"""


async def visit(page, path, click):
    await page.goto(BASE + path, wait_until="domcontentloaded")
    await page.wait_for_timeout(2500)
    for step in (click.split(">") if click else []):
        loc = None
        for tid in step.split("|"):
            cand = page.locator(f'[data-testid="{tid}"]').first
            if await cand.count() and await cand.is_visible():
                loc = cand
                break
        loc = loc or page.locator(f'[data-testid="{step.split("|")[0]}"]').first
        await loc.wait_for(state="attached", timeout=15000)
        await loc.evaluate("e => e.scrollIntoView({block: 'center'})")
        await page.wait_for_timeout(400)
        await loc.click(timeout=15000)
        await page.wait_for_timeout(1200)
    return await page.evaluate(JS)


async def main(widths):
    res = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for who, pages in (("admin", PAGES), ("guest", GUEST)):
            ctx = await b.new_context()
            page = await ctx.new_page()
            await page.goto(BASE + "/privacy")
            await page.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-cookie-consent','accepted'); localStorage.setItem('pg-welcome-seen','1')")
            if who == "admin":
                await page.evaluate(LOGIN)
            for w in widths:
                await page.set_viewport_size({"width": w, "height": 900})
                for name, path, click in pages:
                    try:
                        r = await visit(page, path, click)
                    except Exception as e:  # noqa: BLE001
                        r = {"error": str(e).split("\n")[0][:120], "pairs": [], "small": []}
                    if r["pairs"] or r["small"] or r.get("error"):
                        res[f"{who}@{w} {name}"] = r
            await ctx.close()
        await b.close()
    json.dump(res, open("/app/test_reports/phase18/pairing_sweep_" + "_".join(map(str, widths)) + ".json", "w"), indent=1)
    for k, v in res.items():
        for x in v.get("pairs", []): print("PAIR ", k, "::", x)
        for x in v.get("small", []): print("SMALL", k, "::", x)
        if v.get("error"): print("ERROR", k, "::", v["error"])
    print("flags:", sum(len(v["pairs"]) + len(v["small"]) for v in res.values()), "errors:", sum(1 for v in res.values() if v.get("error")))


asyncio.run(main([int(x) for x in sys.argv[1:]] or [390, 1440]))
