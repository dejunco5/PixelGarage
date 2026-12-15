"""Phase 15 Discover checks (JRN-147..156) on the demo data: order, hiding, one chip / spacing / card style,
deep links, clicks, layout at 320/390/768/1440 signed in (demo-ava) and out.
Run: PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p15_checks.py"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import inventory  # noqa: E402
from inventory import BASE, login  # noqa: E402

AVA = "demo-ava@example.com"
ORDER = ["discover-leaderboards", "discover-highlights", "discover-trending", "discover-coming-up", "discover-numbers", "discover-hall-of-fame"]
LAYOUT = """() => {
  const panel = document.querySelector('[data-testid=community-panel]');
  const secs = [...panel.children].filter(e => e.tagName === 'SECTION' && getComputedStyle(e).display !== 'none');
  const bad = [];
  for (const s of secs) { const r = s.getBoundingClientRect();
    for (const e of s.querySelectorAll('*')) { const q = e.getBoundingClientRect(); if (!q.width) continue;
      let clipped = false; for (let a = e.parentElement; a && a !== s; a = a.parentElement) { if (['auto', 'hidden', 'clip', 'scroll'].includes(getComputedStyle(a).overflowX)) { clipped = true; break; } }
      if (!clipped && (q.right > r.right + 5 || q.left < r.left - 5))  /* -mx-1 scroll rows overhang 4px by design */ { bad.push(s.dataset.testid + ' > ' + (e.dataset.testid || e.tagName)); break; } } }
  const chips = [...document.querySelectorAll('[data-testid^=trending-vibe-]:not([data-testid=trending-vibes]), [data-testid^=trending-trait-]:not([data-testid=trending-traits]), [data-testid^=community-type-]')];
  const plain = new Set(chips.filter(c => !c.className.includes('border-secondary')).map(c => c.className));
  const cards = [...document.querySelectorAll('[data-testid^=rarest-]:not([data-testid=rarest-finds]), [data-testid^=top-heart-], [data-testid^=discussed-]')];
  return { order: secs.map(s => s.dataset.testid), gap: getComputedStyle(panel).rowGap, sw: document.documentElement.scrollWidth, vw: innerWidth, bad,
           chipStyles: plain.size, chips: chips.length, highlighted: chips.filter(c => c.className.includes('border-secondary')).map(c => c.dataset.testid),
           cardStyles: new Set(cards.map(c => c.className)).size, cards: cards.length, rarestLine: document.body.innerText.includes('Rarest type:'),
           headings: secs.map(s => s.querySelector('h2')?.className).filter((v, i, a) => a.indexOf(v) === i).length };
}"""
RES = []


def check(name, ok, extra=""):
    RES.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  {extra}" if extra and not ok else ""))


async def open_discover(page, qs=""):
    await page.goto(f"{BASE}/feed?view=discover{qs}")
    await page.wait_for_selector('[data-testid="discover-hall-of-fame"]', timeout=20000)
    await page.wait_for_timeout(2500)
    await page.evaluate("() => { document.querySelector('[data-testid=demo-tour-skip]')?.click(); document.querySelector('[data-testid=consent-accept]')?.click(); }")  # guest tour + cookie banner


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        widths = [int(x) for x in sys.argv[1:]] or [320, 390, 768, 1440]
        for who in (AVA, None):
            for w in widths:
                inventory.PW = "Demo-Piston-48z"
                ctx, page = await login(b, w, who)
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)[:160]))
                tag = f"{'in' if who else 'out'} {w}"
                await open_discover(page)
                r = await page.evaluate(LAYOUT)
                check(f"{tag} JRN-147 six sections in the owner's order", r["order"] == ORDER, str(r["order"]))
                check(f"{tag} one heading style, one 40px gap, no sideways scroll/overflow",
                      r["headings"] == 1 and r["gap"] == "40px" and r["sw"] <= r["vw"] and not r["bad"], str(r))
                check(f"{tag} JRN-152 one chip style; rarest type chip highlighted; rarest line gone",
                      r["chipStyles"] == 1 and r["chips"] > 3 and r["highlighted"] == ["community-type-Motorcycle"] and not r["rarestLine"], str(r))
                check(f"{tag} JRN-153 Hall of fame / Most discussed share one card style", r["cardStyles"] == 1 and r["cards"] >= 6, str(r))
                if w in (390, 1440):
                    # Deep links (JRN-154) land on their group, flashed.
                    for panel, tid in (("rarest", "rarest-finds"), ("loved", "top-hearts"), ("leaderboards", "discover-leaderboards")):
                        await open_discover(page, f"&panel={panel}")
                        for _ in range(12):  # smooth scroll settles
                            box = await page.locator(f'[data-testid="{tid}"]').bounding_box()
                            if box and 0 <= box["y"] < 900:
                                break
                            await page.wait_for_timeout(500)
                        check(f"{tag} ?panel={panel} scrolls to its group", box and 0 <= box["y"] < 900, str(box))
                    await open_discover(page, "&focusTile=demo-v-countach&focusKind=loved&t=1")
                    await page.wait_for_timeout(1500)
                    box = await page.locator('[data-testid="top-heart-demo-v-countach"]').bounding_box()
                    check(f"{tag} ?focusTile centres the Most loved tile", box and 0 < box["y"] < 900, str(box))
                    # Clicks (JRN-155).
                    await open_discover(page)
                    await page.locator('[data-testid="rarest-demo-v-countach"]').click()
                    await page.wait_for_selector('[data-testid="vehicle-info-overlay"]', timeout=15000)
                    check(f"{tag} rarest card opens the vehicle", True)
                    await page.keyboard.press("Escape")
                    await page.wait_for_timeout(500)
                    await open_discover(page)
                    route = page.locator('[data-testid^="discussed-demo-r-"]').first  # top-5 picks vary with comment-count ties
                    if await route.count():
                        await route.click()
                        await page.wait_for_selector('[data-testid="route-detail-driven"]', timeout=15000)
                        check(f"{tag} most-discussed route opens the route", True)
                    else:
                        await page.locator('[data-testid^="discussed-demo-v-"]').first.click()
                        await page.wait_for_selector('[data-testid="vehicle-info-overlay"]', timeout=15000)
                        check(f"{tag} most-discussed vehicle opens the vehicle", True)
                    await open_discover(page)
                    await page.locator('[data-testid="top-event-demo-e-marina"]').click()
                    await page.wait_for_selector('[data-testid="event-detail"]', timeout=15000)
                    check(f"{tag} top event tile opens the event", True)
                    await open_discover(page)
                    await page.locator('[data-testid="community-type-Motorcycle"]').click()
                    await page.wait_for_timeout(1500)
                    check(f"{tag} type chip filters the feed", "view=feed" in page.url or await page.locator('[data-testid="feed-filter-sort-trigger"]').count() == 1, page.url)
                check(f"{tag} no page errors", not errors, str(errors))
                await ctx.close()
        await b.close()
    print(sum(RES), "/", len(RES), "passed")


asyncio.run(main())
