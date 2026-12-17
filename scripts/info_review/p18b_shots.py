"""Phase 18b report shots: tab bar, desktop nav + create menu, toolbars, comment row, progress screens (API held open).
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p18b_shots.py"""
import asyncio, re
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
LOGIN = re.search(r'page\.evaluate\("""(async \(\) => fetch\(\'/api/auth/login\'.*?)"""\)', open("/app/scripts/info_review/p16_sweep.py").read()).group(1)
OUT = "/app/test_reports/phase18/p18b"
CAR = "/app/backend/tests/fixtures/car.jpg"


async def shot(page, name, tid=None, full=False):
    if tid:
        el = page.locator(f'[data-testid="{tid}"]').first
        await el.wait_for(timeout=15000)
        await el.evaluate("e => e.scrollIntoView({block: 'center'})")
        await page.wait_for_timeout(700)
        await el.screenshot(path=f"{OUT}/{name}.png")
    else:
        await page.screenshot(path=f"{OUT}/{name}.png", full_page=full)
    print("shot", name)


async def main():
    import os
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page(viewport={"width": 390, "height": 844})
        await page.goto(BASE + "/privacy")
        await page.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-cookie-consent','accepted')")
        await page.evaluate(LOGIN)
        await page.goto(BASE + "/garage"); await page.wait_for_timeout(2500)
        await shot(page, "tabbar_390", "bottom-tab-bar")
        await page.locator('[data-testid="garage-types-btn"]').first.evaluate("e => e.parentElement.parentElement.scrollIntoView({block:'center'})")
        await page.wait_for_timeout(500)
        box = await page.locator('[data-testid="garage-types-btn"]').first.bounding_box()
        await page.screenshot(path=f"{OUT}/garage_toolbar_390.png", clip={"x": 0, "y": max(0, box["y"] - 70), "width": 390, "height": 150})
        await page.goto(BASE + "/feed?view=feed"); await page.wait_for_timeout(2500)
        box = await page.locator('[data-testid$="-trigger"]').first.bounding_box()
        await page.screenshot(path=f"{OUT}/feed_toolbar_390.png", clip={"x": 0, "y": max(0, box["y"] - 70), "width": 390, "height": 150})
        await page.goto(BASE + "/feed?view=feed&focus=demo-v-911"); await page.wait_for_timeout(2500)
        if not await page.locator('[data-testid="info-image"]').count():
            card = page.locator('[data-testid="feed-card-demo-v-911"]').first
            await card.evaluate("e => e.scrollIntoView({block:'center'})"); await card.click(); await page.wait_for_timeout(2000)
        c = page.locator('li[data-testid^="comment-"]').first
        await c.evaluate("e => e.scrollIntoView({block:'center'})"); await page.wait_for_timeout(500)
        await c.screenshot(path=f"{OUT}/comment_row_390.png"); print("shot comment_row_390")
        sec = page.locator('[data-testid="comments-vehicle"]').first
        bb = await sec.bounding_box()
        await page.screenshot(path=f"{OUT}/comments_heading_390.png", clip={"x": 0, "y": bb["y"] - 10, "width": 390, "height": 230}); print("shot comments_heading_390")
        # Desktop nav + create menu.
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.goto(BASE + "/home"); await page.wait_for_timeout(2500)
        await page.screenshot(path=f"{OUT}/nav_1440.png", clip={"x": 0, "y": 0, "width": 1440, "height": 80}); print("shot nav_1440")
        await page.locator('[data-testid="nav-capture"]').first.click(); await page.wait_for_timeout(800)
        await page.screenshot(path=f"{OUT}/create_menu_1440.png", clip={"x": 300, "y": 0, "width": 800, "height": 420}); print("shot create_menu_1440")
        # Progress screens as a guest (demo scan + demo render): hold the demo API calls open.
        b2 = await p.chromium.launch(); g = await b2.new_page(viewport={"width": 390, "height": 844})
        await g.goto(BASE + "/privacy")
        await g.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-cookie-consent','accepted')")
        await g.route("**/api/demo/recognize", lambda route: None)
        await g.goto(BASE + "/capture"); await g.wait_for_timeout(3000)
        await g.screenshot(path=f"{OUT}/_dbg_guest.png")
        await g.locator('input[type="file"]').first.set_input_files(CAR); await g.wait_for_timeout(1500)
        await g.locator('[data-testid="scan-analyze-btn"]').first.click(timeout=10000); await g.wait_for_timeout(2500)
        await shot(g, "processing_390")
        await b.close()


asyncio.run(main())
