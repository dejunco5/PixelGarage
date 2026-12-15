"""Phase 13 browser checks (JRN-121..133) at 320/390/768/1440, signed in + out, on the seed_info + p13_seed data.
Run: PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p13_checks.py"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from inventory import BASE, M, login  # noqa: E402

ENC = "/encyclopedia/porsche%7C911%7C1974-1989%7Cg-model%7Ccarrera%7C"
PAGES = [("/garage", "gallery-card-"), ("/feed?view=feed", "feed-card-"), ("/feed?tab=routes", "route-card-"),
         ("/feed?view=events", "event-card-"), ("/feed?view=discover", "top-event-"), ("/feed?view=encyclopedia", "encyclopedia-card-"),
         (ENC, "encyclopedia-similar-"), ("/encyclopedia/model/porsche%7C911", "encyclopedia-version-"), ("/garage?tab=events", "event-card-")]
# Overflow: page sideways scroll, or any descendant of a card sticking out of the card's box.
LAYOUT = """(prefix) => {
  const sw = document.documentElement.scrollWidth, vw = innerWidth;
  const bad = [];
  for (const c of document.querySelectorAll(`[data-testid^="${prefix}"]`)) {
    const r = c.getBoundingClientRect(); if (!r.width) continue;
    for (const e of c.querySelectorAll('*')) { const q = e.getBoundingClientRect();
      let clipped = false; for (let a = e.parentElement; a && a !== c; a = a.parentElement) { if (['hidden', 'clip'].includes(getComputedStyle(a).overflowX)) { clipped = true; break; } }
      if (!clipped && q.width && (q.right > r.right + 1 || q.left < r.left - 1) && getComputedStyle(e).position !== 'fixed') { bad.push(c.dataset.testid + ' > ' + (e.dataset.testid || e.tagName + ':' + (e.textContent || '').slice(0, 20))); break; } }
  }
  return {sw, vw, cards: document.querySelectorAll(`[data-testid^="${prefix}"]`).length, bad};
}"""
RES = []


def check(name, ok, extra=""):
    RES.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  {extra}" if extra and not ok else ""))


async def layout(b):
    for who in (M, None):
        for w in (320, 390, 768, 1440):
            ctx, page = await login(b, w, who)
            for path, prefix in PAGES:
                if who is None and path.startswith("/garage"):
                    continue
                await page.goto(f"{BASE}{path}")
                try:
                    await page.wait_for_selector(f'[data-testid^="{prefix}"]', timeout=15000)
                except Exception:
                    pass
                await page.wait_for_timeout(1200)
                r = await page.evaluate(LAYOUT, prefix)
                check(f"{'in' if who else 'out'} {w} {path}: {r['cards']} cards, no overflow", r["cards"] > 0 and r["sw"] <= r["vw"] and not r["bad"], str(r))
            await ctx.close()


async def journeys(b):
    for w in (1440, 390):
        ctx, page = await login(b, w, M)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:160]))
        # JRN-121/123: feed card order + info page type line
        await page.goto(f"{BASE}/feed?view=feed")
        card = page.locator('[data-testid="feed-card-tscheck-veh-911"]')
        await card.wait_for(timeout=15000)
        order = await card.evaluate("""c => ['h3', '[data-testid^=feed-year-]', '[data-testid^=feed-date-]', '[data-testid^=feed-pills-]', '[data-testid^=feed-credit-]']
            .map(s => c.querySelector(s)?.getBoundingClientRect().top ?? -1)""")
        check(f"{w} JRN-121 feed card order title→year→spotted→pills→footer", all(x >= 0 for x in order) and order == sorted(order), str(order))
        txt = await card.inner_text()
        check(f"{w} JRN-121 card shows 1987 · Guards Red, Spotted, Spotted by", "1987" in txt and "Guards Red" in txt and "Spotted" in txt and "SPOTTED BY" in txt.upper(), txt)
        await card.click()
        await page.wait_for_selector('[data-testid="info-type-line"]', timeout=15000)
        tl = await page.locator('[data-testid="info-type-line"]').inner_text()
        yr = await page.locator('[data-testid="info-year"]').inner_text()
        check(f"{w} JRN-123 info page type line = type only (D-3/D-4); year in details", tl.strip().upper() == "CAR" and "1987" in yr, f"{tl} | {yr}")
        await page.keyboard.press("Escape")
        # JRN-122/124: garage tags + bare vehicle
        await page.goto(f"{BASE}/garage")
        await page.wait_for_selector('[data-testid="gallery-card-tscheck-veh-owned"]', timeout=15000)
        ids = ["owned-chip-tscheck-veh-owned", "gallery-private-tscheck-veh-owned", "gallery-scanned-tscheck-veh-owned", "gallery-located-tscheck-veh-owned"]
        check(f"{w} JRN-122 Owned/Private/Scanned/Located pills", all([await page.locator(f'[data-testid="{i}"]').count() == 1 for i in ids]))
        bare = await page.locator('[data-testid="gallery-card-tscheck-veh-bare"]').inner_text()
        check(f"{w} JRN-124 bare: Year unknown, no stray ·", "Year unknown" in bare and "· " not in bare.split("Year unknown")[1].split("\n")[0], bare)
        # JRN-125: route card
        await page.goto(f"{BASE}/feed?tab=routes")
        rc = page.locator('[data-testid="route-card-tscheck-route-ggp"]')
        await rc.wait_for(timeout=15000)
        rt = await rc.inner_text()
        check(f"{w} JRN-125 route card Driven, Driven in, pills, Driven by", all(s in rt for s in ("Driven", "Driven in", "Porsche 911", "6.4 km", "21m")) and "DRIVEN BY" in rt.upper(), rt)
        await page.locator('[data-testid="route-view-map-tscheck-route-ggp"]').click()
        await page.wait_for_url("**/map?**", timeout=10000)
        check(f"{w} JRN-125 Map button opens the map", "rid=tscheck-route-ggp" in page.url)
        await page.goto(f"{BASE}/feed?tab=routes")
        await rc.click()
        await page.wait_for_selector('[data-testid="route-detail-driven"]', timeout=15000)
        check(f"{w} JRN-125 route card opens the route", True)
        # JRN-126/127: host's events tab (live + private + ended)
        await page.goto(f"{BASE}/garage?tab=events")
        await page.wait_for_selector('[data-testid="event-card-evt_tscheclive"]', timeout=15000)
        ok = all([await page.locator(f'[data-testid="{i}"]').count() == 1 for i in
                  ("event-live-evt_tscheclive", "event-private-evt_tscheckpriv", "event-ended-evt_tscheckpast", "event-type-evt_tscheckupcoming",
                   "event-interested-count-evt_tscheckupcoming", "event-recap-evt_tscheckpast")])
        host = await page.locator('[data-testid="event-host-evt_tscheckupcoming"]').inner_text()
        check(f"{w} JRN-126 event pills + recap + Hosted by", ok and "HOSTED BY" in host.upper(), host)
        await page.locator('[data-testid="event-card-evt_tscheclive"]').click()
        await page.wait_for_selector('[data-testid="event-detail-live"]', timeout=15000)
        check(f"{w} JRN-127 Live pill on info page", True)
        await page.goto(f"{BASE}/events/evt_tscheckpriv")
        try:
            await page.wait_for_selector('[data-testid="event-detail-private"]', timeout=15000)
            check(f"{w} JRN-127 Private pill on info page", True)
        except Exception:
            check(f"{w} JRN-127 Private pill on info page", False)
        # JRN-128: top events tile
        await page.goto(f"{BASE}/feed?view=discover")
        tile = page.locator('[data-testid="top-event-evt_tscheckupcoming"]')
        await tile.wait_for(timeout=15000)
        check(f"{w} JRN-128 tile hearts pill", await page.locator('[data-testid="top-event-hearts-evt_tscheckupcoming"]').inner_text() == "1")
        await tile.click()
        await page.wait_for_selector('[data-testid="event-detail"]', timeout=15000)
        check(f"{w} JRN-128 tile opens event", True)
        # JRN-129: encyclopedia entry
        await page.goto(f"{BASE}{ENC}")
        await page.wait_for_selector('[data-testid="encyclopedia-similar-section"]', timeout=15000)
        secs = await page.evaluate("""() => ['encyclopedia-about-section','encyclopedia-specs-section','encyclopedia-lore-section','encyclopedia-community-section','encyclopedia-similar-section']
            .map(t => document.querySelector(`[data-testid=${t}]`)?.getBoundingClientRect().top ?? -1)""")
        check(f"{w} JRN-129 sections About→Specs→Lore→Spotted→Similar", all(x >= 0 for x in secs) and secs == sorted(secs), str(secs))
        dl = [await page.locator(f'[data-testid="{t}"]').count() for t in ("encyclopedia-detail-years", "encyclopedia-detail-generation", "encyclopedia-detail-trim", "encyclopedia-detail-body", "spec-estimated-value-today")]
        check(f"{w} JRN-129 years/generation/trim/body lines + estimated tag", dl == [1, 1, 1, 1, 1], str(dl))
        last = await page.evaluate("() => { const d=document.querySelector('[data-testid=encyclopedia-detail]'); return d.lastElementChild.dataset.testid }")
        check(f"{w} JRN-129 Similar last", last == "encyclopedia-similar-section", last)
        # JRN-132: spotted card opens vehicle; similar opens entry
        await page.locator('[data-testid="encyclopedia-community-vehicle-tscheck-veh-911"]').click()
        await page.wait_for_selector('[data-testid="vehicle-info-overlay"]', timeout=15000)
        check(f"{w} JRN-132 spotted card opens vehicle", True)
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(600)
        await page.locator('[data-testid="encyclopedia-similar-datsun|240z"]').click()
        await page.wait_for_url("**/encyclopedia/datsun*", timeout=10000)
        check(f"{w} JRN-132 similar opens entry", True)
        await page.locator('text=Back to').first.click()
        await page.wait_for_timeout(800)
        check(f"{w} JRN-129 back link works", "/encyclopedia" in page.url or "view=encyclopedia" in page.url, page.url)
        # JRN-130/131
        await page.goto(f"{BASE}/encyclopedia/model/porsche%7C911")
        await page.wait_for_selector('[data-testid="encyclopedia-similar-section"]', timeout=15000)
        last = await page.evaluate("() => document.querySelector('[data-testid=encyclopedia-model]').lastElementChild.dataset.testid")
        nver = await page.locator('[data-testid^="encyclopedia-version-"]').count()
        check(f"{w} JRN-130 model page: versions + spotted + similar last", last == "encyclopedia-similar-section" and nver == 2
              and await page.locator('[data-testid="encyclopedia-community-section"]').count() == 1, f"{last} {nver}")
        await page.goto(f"{BASE}/feed?view=encyclopedia")
        await page.wait_for_selector('[data-testid="encyclopedia-card-porsche|911"]', timeout=15000)
        toy = await page.locator('[data-testid="encyclopedia-card-kind-hot wheels|bone shaker||||toy-toy"]').count()
        check(f"{w} JRN-131 grouped versions pill + Toy pill", await page.locator('[data-testid="encyclopedia-card-versions"]').count() >= 1 and toy == 1)
        check(f"{w} no page errors", not errors, str(errors))
        await ctx.close()


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await journeys(b)
        await layout(b)
        await b.close()
    print(sum(RES), "/", len(RES), "passed")


asyncio.run(main())
