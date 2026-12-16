"""Phase 16 computed-style sweep: numbers outside the data font (REQ-187), text < 11px (Q-41),
sideways scroll (Q-40) and lowercase-start data-font labels (REQ-188 normal case).
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p16_sweep.py [width ...]"""
import asyncio, json, sys
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
PAGES = ["/home", "/feed?view=discover", "/feed?view=feed", "/feed?tab=routes", "/feed?view=events", "/feed?view=encyclopedia",
         "/garage", "/garage?tab=routes", "/garage?tab=events", "/map", "/profile", "/settings", "/whats-new", "/support",
         "/admin?tab=overview", "/admin?tab=system", "/admin?tab=users", "/admin?tab=security", "/routes/new", "/capture", "/nope-404"]
GUEST = ["/", "/login", "/register", "/privacy", "/feed?view=discover", "/map"]
JS = """() => {
  const out = {num: [], small: [], lower: [], overflow: document.documentElement.scrollWidth > window.innerWidth + 1};
  const numRe = /^[#+\\-–]?\\d[\\d,.:]*\\s*(%|km|mi|m|h|min|XP|xp|ms|°[CF]?)?$/;
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('[aria-hidden="true"], .leaflet-container, svg, script, style')) continue;
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
    if (!own) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.offsetParent && cs.position !== 'fixed') continue;
    const mono = cs.fontFamily.includes('Share Tech Mono');
    const px = parseFloat(cs.fontSize);
    if (numRe.test(own) && !mono && !el.closest('input, textarea, .leaflet-control')) out.num.push(own + ' <' + el.tagName.toLowerCase() + ' ' + (el.closest('[data-testid]')?.dataset.testid || '') + '>');
    if (px < 11) out.small.push(own.slice(0, 30) + ' ' + px + 'px <' + (el.closest('[data-testid]')?.dataset.testid || '') + '>');
    if (mono && /^[a-z]/.test(own) && own.length > 2 && !/^[a-z0-9._-]+@|^https?:|^[a-z]+_[a-z]/.test(own)) out.lower.push(own.slice(0, 40) + ' <' + (el.closest('[data-testid]')?.dataset.testid || '') + '>');
  }
  return out;
}"""


async def main(widths):
    res = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for who in ("admin", "guest"):
            ctx = await b.new_context()
            page = await ctx.new_page()
            await page.goto(BASE + "/privacy")
            await page.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-cookie-consent','accepted')")
            if who == "admin":
                await page.evaluate("""async () => fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'include',body:JSON.stringify({email:'admin.test@example.com',password:'Velvet-Piston-48z'})})""")
            for w in widths:
                await page.set_viewport_size({"width": w, "height": 900})
                for path in (PAGES if who == "admin" else GUEST):
                    try:
                        await page.goto(BASE + path, wait_until="domcontentloaded")
                        await page.wait_for_timeout(3500)
                        r = await page.evaluate(JS)
                    except Exception as e:  # noqa: BLE001
                        r = {"error": str(e)[:120]}
                    res[f"{who}@{w}{path}"] = r
            await ctx.close()
        await b.close()
    json.dump(res, open("/app/test_reports/phase16/sweep.json", "w"), indent=1)
    tot = {k: sum(len(v.get(k, [])) for v in res.values()) for k in ("num", "small", "lower")}
    tot["overflow"] = [k for k, v in res.items() if v.get("overflow")]
    print(json.dumps(tot, indent=1))


asyncio.run(main([int(x) for x in sys.argv[1:]] or [390, 1440]))
