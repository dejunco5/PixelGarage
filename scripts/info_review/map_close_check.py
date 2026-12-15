"""Open a route and close it during the map's zoom animation, 10x per width; expect no page errors."""
import asyncio
import sys
from playwright.async_api import async_playwright
sys.path.insert(0, "/app/scripts/info_review")
from shell_checks import ctx_for, errors, ROUTE, BASE  # noqa: E402


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            ctx, page = await ctx_for(b, w)
            for i in range(10):
                await page.goto(f"{BASE}/routes/{ROUTE}")
                await page.wait_for_selector('[data-testid="info-shell"] .leaflet-container', timeout=15000)
                await page.wait_for_timeout(300)
                if i % 2:
                    await page.click('[data-testid="info-shell"] .leaflet-control-zoom-in')
                else:
                    await page.mouse.wheel(0, -300) if w > 500 else await page.dblclick('[data-testid="info-shell"] .leaflet-container')
                await page.wait_for_timeout(i * 15)
                if w > 500:
                    await page.click('[data-testid="info-shell-close"]')
                else:
                    await page.go_back()
                await page.wait_for_timeout(600)
            await ctx.close()
        await b.close()
    print("page errors:", len(errors))
    for e in errors:
        print("  ", e)

asyncio.run(main())
