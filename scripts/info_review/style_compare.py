"""Q-22: computed-style comparison of the shared blocks across vehicle / route / event (1440 + 390).
Needs seed_info.py plant. Prints one row per block; PASS when all three types match."""
import asyncio
import sys
from playwright.async_api import async_playwright
sys.path.insert(0, "/app/scripts/info_review")
from shell_checks import ctx_for, visible, VEH, ROUTE, UP, BASE  # noqa: E402

PROPS = ["fontFamily", "fontSize", "fontWeight", "lineHeight", "letterSpacing", "color", "textTransform",
         "borderTopWidth", "borderRadius", "paddingTop", "paddingLeft", "backgroundColor"]
BLOCKS = {
    "title": "[data-testid=info-shell] h1, [data-testid=vehicle-info-overlay] h1",
    "details line": "p.flex.items-start.gap-2.font-nunito",
    "pill": "span.inline-flex.rounded-full.border-2.font-fredoka.text-xs",
    "section heading": "section > h2.font-fredoka.text-lg",
    "people credit name": "[data-testid=info-people] button span span:last-child",
    "manage heading": "section[data-testid$=manage] > h2, section[data-testid=route-controls] > h2, section[data-testid=info-controls] > h2",
    "view on map": "[data-testid=info-view-map], [data-testid=route-view-map-btn], [data-testid=event-detail-view-map]",
}
SHAPE = PROPS[:5] + PROPS[6:11]  # pills: tone (colour) is semantic, compare the shape only
JS = """([sel, props]) => { const el = document.querySelector(sel); if (!el) return null;
  const cs = getComputedStyle(el); return props.map(p => cs[p]).join(' | '); }"""


async def styles(page):
    return {k: await page.evaluate(JS, [v, SHAPE if k == "pill" else PROPS]) for k, v in BLOCKS.items()}


async def main():
    ok_all = True
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            ctx, page = await ctx_for(b, w)
            got = {}
            await page.goto(f"{BASE}/feed?focus={VEH}")
            await visible(page, "info-title", 15000)
            await page.wait_for_timeout(1500)
            got["vehicle"] = await styles(page)
            await page.goto(f"{BASE}/routes/{ROUTE}")
            await visible(page, "route-detail-distance", 15000)
            got["route"] = await styles(page)
            await page.goto(f"{BASE}/events/{UP}")
            await visible(page, "event-detail-report", 15000)
            got["event"] = await styles(page)
            for k in BLOCKS:
                vals = {t: got[t][k] for t in got}
                same = len(set(vals.values())) == 1 and None not in vals.values()
                ok_all &= same
                print(("PASS" if same else "FAIL"), w, k, "" if same else vals)
            close = await page.evaluate("""() => { const el = document.querySelector('[data-testid=info-shell-close]'); return el ? getComputedStyle(el).width : 'drawer'; }""")
            print("   ", w, "close control:", close)
            await ctx.close()
        await b.close()
    print("Q-22 style differences:", 0 if ok_all else "some")

asyncio.run(main())
