"""Phase 21 map browser check: 390 + 1440 in sunny (light), midnight (dark) and noir — clusters render with counts,
tapping a cluster zooms in, and a focused pin opens its popup and then the info page over the map.
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/p21/map_check.py"""
import asyncio, re
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
LOGIN = re.search(r'page\.evaluate\("""(async \(\) => fetch\(\'/api/auth/login\'.*?)"""\)', open("/app/scripts/info_review/p16_sweep.py").read()).group(1)
OUT = "/app/test_reports/phase21"
THEMES = ["sunny", "midnight", "noir"]


async def run(p, width, theme, fails):
    b = await p.chromium.launch()
    page = await (await b.new_context(viewport={"width": width, "height": 900 if width > 500 else 844})).new_page()
    await page.goto(BASE + "/login")
    await page.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-cookie-consent','accepted'); localStorage.setItem('pg-consent','accepted'); localStorage.setItem('pg-welcome-seen','1')")
    await page.evaluate(f"localStorage.setItem('pg-theme','{theme}'); localStorage.setItem('pg-theme-auto','false')")
    await page.evaluate(LOGIN)
    tag = f"{theme}_{width}"
    await page.goto(BASE + "/map")
    await page.wait_for_selector(".map-cluster", timeout=30000)
    cl = page.locator(".map-cluster")
    n0 = await cl.count()
    first = cl.first
    count = int(await first.get_attribute("data-count"))
    style = await first.evaluate("e => { const c = getComputedStyle(e); return [c.color, c.backgroundColor, c.borderTopColor] }")
    await page.screenshot(path=f"{OUT}/map_{tag}_clusters.jpg", type="jpeg", quality=45)
    z0 = await page.evaluate("() => document.querySelector('.leaflet-container') && document.querySelectorAll('.leaflet-tile-loaded').length")
    await first.evaluate('e => e.click()')  # pins can overlap a cluster's edge
    await page.wait_for_timeout(1800)
    pins = await page.locator(".map-pin").count()
    n1 = await cl.count()
    await page.screenshot(path=f"{OUT}/map_{tag}_zoomed.jpg", type="jpeg", quality=45)
    if not count or (n1 >= n0 and pins == 0):
        fails.append(f"{tag}: cluster tap did not zoom in ({n0}->{n1} clusters, {pins} pins)")
    # Focused pin -> popup -> info page over the map.
    await page.goto(BASE + "/map?lat=37.803&lng=-122.449&id=demo-v-911")
    try:
        await page.wait_for_selector('[data-testid="map-scan-open-demo-v-911"]', timeout=15000)
        await page.screenshot(path=f"{OUT}/map_{tag}_popup.jpg", type="jpeg", quality=45)
        await page.click('[data-testid="map-scan-open-demo-v-911"]')
        await page.wait_for_selector('[data-testid="vehicle-info-overlay"]', state="visible", timeout=15000)
        await page.wait_for_timeout(800)  # let the overlay's entrance finish before the screenshot
        await page.screenshot(path=f"{OUT}/map_{tag}_info.jpg", type="jpeg", quality=45)
        still_map = await page.locator('[data-testid="map-page"]').count()
        if not still_map:
            fails.append(f"{tag}: info page did not open over the map")
    except Exception as e:
        fails.append(f"{tag}: focus pin flow failed ({type(e).__name__})")
    print(tag, "clusters", n0, "first count", count, "->", n1, "clusters,", pins, "pins | colours", style, "| tiles", z0)
    await b.close()


async def main():
    import os
    os.makedirs(OUT, exist_ok=True)
    fails = []
    async with async_playwright() as p:
        for w in (390, 1440):
            for t in THEMES:
                await run(p, w, t, fails)
    print("FAILS:", fails or "none")


asyncio.run(main())
