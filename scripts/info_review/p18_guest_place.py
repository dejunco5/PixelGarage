"""Guest look at 390: open another member's vehicle from Discover/feed and confirm the stored place shows (no geo call).
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p18_guest_place.py"""
import asyncio
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page(viewport={"width": 390, "height": 900})
        geo = []
        page.on("request", lambda r: "/api/geo/" in r.url and geo.append(r.url))
        await page.goto(BASE + "/privacy")
        await page.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-cookie-consent','accepted')")
        await page.goto(BASE + "/feed?view=feed")
        await page.locator('[data-testid^="feed-card-"]').first.wait_for(timeout=20000)
        card = page.locator('[data-testid="feed-card-tscheck-veh-beetle"]')
        await card.scroll_into_view_if_needed(timeout=15000)
        await card.click()
        place = page.locator('[data-testid="info-spotted-place"]').first
        await place.wait_for(timeout=15000)
        print("PASS guest place:", await place.inner_text(), "| geo calls:", len(geo))
        await page.screenshot(path="/app/test_reports/phase18/guest_place_390.jpg", type="jpeg", quality=40)
        await b.close()


asyncio.run(main())
