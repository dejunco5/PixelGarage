"""Discover Section Jump Bar checks on the demo data at 390 and 1440 (signed in as demo-ava, or a guest with `out`).
Run: PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p15_jump_checks.py"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import inventory  # noqa: E402
from inventory import BASE, login  # noqa: E402

CHIPS = ["leaderboards", "highlights", "trending", "coming-up", "numbers", "hall-of-fame"]
STATE = """(id) => { const bar = document.querySelector('[data-testid=discover-jump-bar]'); const b = bar.getBoundingClientRect();
  const hh = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--app-header-h'));
  const sec = document.querySelector(`[data-testid=discover-${id}]`).getBoundingClientRect();
  return { barTop: Math.round(b.top), hh, barBottom: Math.round(b.bottom), secTop: Math.round(sec.top),
           active: [...bar.querySelectorAll('[aria-current=true]')].map(e => e.dataset.testid),
           sw: document.documentElement.scrollWidth, vw: innerWidth, chips: [...bar.querySelectorAll('button')].map(e => e.dataset.testid),
           slim: document.querySelector('[data-testid=app-header]').dataset.slim,
           atBottom: innerHeight + scrollY >= document.documentElement.scrollHeight - 4 }; }"""
RES = []


def check(name, ok, extra=""):
    RES.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  {extra}" if extra and not ok else ""))


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        who = None if "out" in sys.argv[1:] else "demo-ava@example.com"
        widths = [int(x) for x in sys.argv[1:] if x.isdigit()] or [390, 1440]
        for w in widths:
            inventory.PW = "Demo-Piston-48z"
            ctx, page = await login(b, w, who)
            await page.add_init_script("localStorage.setItem('pg-demo-tour-seen','1')")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)[:160]))
            await page.goto(f"{BASE}/feed?view=discover")
            await page.wait_for_selector('[data-testid="discover-hall-of-fame"]', timeout=20000)
            await page.wait_for_timeout(3000)
            await page.evaluate("() => { document.querySelector('[data-testid=demo-tour-skip]')?.click(); document.querySelector('[data-testid=consent-accept]')?.click(); }")
            await page.wait_for_timeout(300)
            s = await page.evaluate(STATE, "leaderboards")
            check(f"{w} bar shows a chip per visible section, in order", s["chips"] == [f"discover-jump-{c}" for c in CHIPS], str(s["chips"]))
            check(f"{w} first chip active at the top; no sideways scroll", s["active"] == ["discover-jump-leaderboards"] and s["sw"] <= s["vw"], str(s))
            for c in CHIPS[1:] + CHIPS[:1]:
                await page.locator(f'[data-testid="discover-jump-{c}"]').click()
                await page.wait_for_timeout(1600)
                s = await page.evaluate(STATE, c)
                below = s["barBottom"] - 2 <= s["secTop"] <= s["barBottom"] + 40 or (s["atBottom"] and s["secTop"] >= s["barBottom"] - 2)
                stuck = abs(s["barTop"] - s["hh"]) <= 2
                ok_active = s["active"] == [f"discover-jump-{c}"] or (c == "hall-of-fame" and s["active"])  # last section may not reach the line
                check(f"{w} jump to {c}: lands below header+bar, bar stuck under header (slim={s['slim']}), chip active",
                      below and stuck and ok_active and s["sw"] <= s["vw"], str(s))
            await ctx.close()
            # Reduced motion: instant jump (no smooth scroll).
            ctx, page = await login(b, w, who)
            await page.add_init_script("localStorage.setItem('pg-demo-tour-seen','1')")
            await page.emulate_media(reduced_motion="reduce")
            await page.goto(f"{BASE}/feed?view=discover")
            await page.wait_for_selector('[data-testid="discover-hall-of-fame"]', timeout=20000)
            await page.wait_for_timeout(3000)
            await page.evaluate("() => { document.querySelector('[data-testid=demo-tour-skip]')?.click(); document.querySelector('[data-testid=consent-accept]')?.click(); }")
            await page.locator('[data-testid="discover-jump-hall-of-fame"]').click()
            await page.wait_for_timeout(120)
            s = await page.evaluate(STATE, "hall-of-fame")
            check(f"{w} reduced motion jumps instantly", s["secTop"] < 900, str(s))
            # Deep link still lands.
            await page.goto(f"{BASE}/feed?view=discover&panel=loved")
            await page.wait_for_timeout(4500)
            box = await page.locator('[data-testid="top-hearts"]').bounding_box()
            check(f"{w} ?panel=loved still lands", box and 0 <= box["y"] < 900, str(box))
            check(f"{w} no page errors", not errors, str(errors))
            await ctx.close()
        await b.close()
    print(sum(RES), "/", len(RES), "passed")


asyncio.run(main())
