"""Phase 18 visual pass: 4 widths x 7 themes over the round-3 surfaces (headings, stat boxes); screenshots + overflow.
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p18_shots.py"""
import asyncio, json, os, re
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
LOGIN = re.search(r'page\.evaluate\("""(async \(\) => fetch\(\'/api/auth/login\'.*?)"""\)', open("/app/scripts/info_review/p16_sweep.py").read()).group(1)
THEMES = ["sunny", "midnight", "paper", "noir", "gameboy", "pitlane", "christmas"]
WIDTHS = [320, 390, 768, 1440]
PAGES = {"discover": "/feed?view=discover", "profile": "/profile", "home": "/home", "admin": "/admin?tab=system", "settings": "/settings"}
OUT = "/app/test_reports/phase18/shots"


async def main():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context()
        page = await ctx.new_page()
        await page.goto(BASE + "/privacy")
        await page.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-cookie-consent','accepted')")
        await page.evaluate(LOGIN)
        for t in THEMES:
            await page.evaluate(f"localStorage.setItem('pg-theme','{t}'); localStorage.setItem('pg-theme-auto','false')")
            for w in WIDTHS:
                await page.set_viewport_size({"width": w, "height": 900})
                for name, path in PAGES.items():
                    await page.goto(BASE + path, wait_until="domcontentloaded")
                    await page.wait_for_timeout(2500)
                    r = await page.evaluate("""() => ({theme: document.documentElement.dataset.theme,
                      overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
                      kickers: document.querySelectorAll('h2.section-heading').length,
                      stats: [...document.querySelectorAll('[data-testid$="-value"]')].length})""")
                    res[f"{t}@{w}{path}"] = r
                    if w in (390, 1440) or name == "discover":
                        await page.screenshot(path=f"{OUT}/{t}_{w}_{name}.jpg", type="jpeg", quality=35)
        await b.close()
    json.dump(res, open("/app/test_reports/phase18/shots.json", "w"), indent=1)
    print("overflow:", [k for k, v in res.items() if v["overflow"]])
    print("theme mismatches:", [k for k, v in res.items() if v["theme"] != k.split("@")[0]][:5])


asyncio.run(main())
