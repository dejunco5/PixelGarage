"""Phase 14 browser checks on the persistent demo data (JRN-137/138/143/144/146, Q-30/31/33) at 1440 and 390.
Run: PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p14_checks.py"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import inventory  # noqa: E402
from inventory import BASE, A, login  # noqa: E402

AVA = "demo-ava@example.com"
PAGES = ["/home", "/garage", "/feed?view=feed", "/feed?tab=routes", "/feed?view=events", "/feed?view=encyclopedia",
         "/feed?view=discover", "/profile", "/encyclopedia/model/porsche%7C911", "/routes/demo-r-twinpeaks", "/events/demo-e-concours"]
# Broken = loaded with no pixels; stretched = drawn at a different aspect without object-fit cover/contain.
IMAGES = """() => { const out = {broken: [], stretched: [], n: 0};
  for (const i of document.images) { const r = i.getBoundingClientRect(); if (!r.width || !i.currentSrc) continue; out.n++;
    if (i.complete && !i.naturalWidth) { out.broken.push(i.currentSrc.slice(-40)); continue; }
    const fit = getComputedStyle(i).objectFit; if (!i.naturalWidth || ['cover', 'contain'].includes(fit)) continue;
    if (Math.abs(r.width / r.height - i.naturalWidth / i.naturalHeight) > 0.05) out.stretched.push(i.currentSrc.slice(-40)); }
  return out; }"""
RES = []


def check(name, ok, extra=""):
    RES.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  {extra}" if extra and not ok else ""))


async def text(page, tid):
    loc = page.locator(f'[data-testid="{tid}"]')
    return (await loc.first.inner_text()) if await loc.count() else None


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            inventory.PW = "Demo-Piston-48z"
            ctx, page = await login(b, w, AVA)
            geo = []
            page.on("request", lambda r: geo.append(r.url) if "/api/geo/reverse" in r.url else None)
            for path in PAGES:
                await page.goto(f"{BASE}{path}")
                try:
                    await page.wait_for_load_state("networkidle", timeout=12000)
                except Exception:
                    pass
                await page.wait_for_timeout(1500)
                await page.evaluate("async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } }")
                await page.wait_for_timeout(1200)
                r = await page.evaluate(IMAGES)
                check(f"{w} {path}: {r['n']} images, none broken/stretched", r["n"] > 0 and not r["broken"] and not r["stretched"], str(r))
                if w == 390 and path in ("/garage", "/feed?tab=routes", "/feed?view=events", "/profile"):
                    await page.evaluate("scrollTo(0, 0)")
                    await page.screenshot(path=f"/app/test_reports/phase14/{path.strip('/').replace('?', '_').replace('=', '-')}_{w}.jpeg", type="jpeg", quality=40)
            # Place on cards (JRN-143/144) + no per-card lookups (Q-31).
            geo.clear()
            await page.goto(f"{BASE}/garage")
            await page.wait_for_selector('[data-testid="gallery-card-demo-v-911"]', timeout=15000)
            await page.wait_for_timeout(1500)
            check(f"{w} garage exact place", await text(page, "gallery-place-demo-v-911") == " · San Francisco, CA" or
                  (await text(page, "gallery-place-demo-v-911") or "").strip() == "· San Francisco, CA", await text(page, "gallery-place-demo-v-911"))
            check(f"{w} garage obscured place says near", "near Berkeley, CA" in (await text(page, "gallery-place-demo-v-mx5") or ""))
            check(f"{w} garage no-location card has no place", await page.locator('[data-testid="gallery-place-demo-v-beetle"]').count() == 0)
            await page.goto(f"{BASE}/feed?view=feed")
            await page.wait_for_selector('[data-testid="feed-card-demo-v-mx5"]', timeout=15000)
            await page.wait_for_timeout(1500)
            feed_mx5 = await text(page, "feed-place-demo-v-mx5") or ""
            check(f"{w} community obscured place says near", "near Berkeley, CA" in feed_mx5, feed_mx5)
            check(f"{w} no /geo/reverse calls on card lists", not geo, str(geo[:3]))
            # Trending on cards matches the info page (JRN-146).
            await page.goto(f"{BASE}/feed?tab=routes")
            await page.wait_for_selector('[data-testid="route-card-demo-r-twinpeaks"]', timeout=15000)
            await page.wait_for_timeout(1500)
            card = {r: await text(page, f"route-trending-demo-r-{r}") for r in ("twinpeaks", "pch", "seine", "lakeshore")}
            check(f"{w} trending pills #1/#2/#3, none on the 4th", card == {"twinpeaks": "#1 trending", "pch": "#2 trending",
                                                                          "seine": "#3 trending", "lakeshore": None}, str(card))
            await page.goto(f"{BASE}/routes/demo-r-pch")
            await page.wait_for_selector('[data-testid="route-trending-badge"]', timeout=15000)
            check(f"{w} info page trending matches card", (await text(page, "route-trending-badge")).strip() == "#2 trending")
            # Approved duplicate removals D-1..D-8.
            await page.goto(f"{BASE}/garage")
            await page.wait_for_selector('[data-testid="gallery-card-demo-v-boneshaker"]', timeout=15000)
            toy = page.locator('[data-testid="gallery-card-demo-v-boneshaker"]')
            tl = (await toy.locator("p").nth(0).inner_text()).strip()
            check(f"{w} D-1/D-2 card type line = type only, Toy pill + year line kept",
                  tl.upper() == "CAR" and await page.locator('[data-testid="gallery-kind-demo-v-boneshaker-toy"]').count() == 1
                  and "2006" in (await text(page, "gallery-year-demo-v-boneshaker") or ""), tl)
            check(f"{w} D-5 no Located tag when a place is stored; Approx-free", await page.locator('[data-testid="gallery-located-demo-v-911"]').count() == 0
                  and await page.locator('[data-testid="gallery-located-demo-v-mx5"]').count() == 0)
            await page.locator('[data-testid="gallery-card-demo-v-911"]').click()
            await page.wait_for_selector('[data-testid="info-type-line"]', timeout=15000)
            check(f"{w} D-3/D-4 info type line = type only; year in details",
                  (await text(page, "info-type-line")).strip().upper() == "CAR" and "1987" in (await text(page, "info-year") or ""))
            await page.goto(f"{BASE}/feed?view=events")
            await page.wait_for_selector('[data-testid="event-card-demo-e-breakfast"]', timeout=15000)
            check(f"{w} D-6 no-cover event card uses the pattern placeholder",
                  await page.locator('[data-testid="event-cover-placeholder-demo-e-breakfast"]').count() == 1)
            await page.goto(f"{BASE}/encyclopedia/model/porsche%7C911")
            await page.wait_for_selector('[data-testid="encyclopedia-versions-section"]', timeout=15000)
            body = await page.locator("main").inner_text()
            check(f"{w} D-7 model page details = Spotted by N members only", "versions in the encyclopedia" not in body
                  and (await text(page, "encyclopedia-model-spotted") or "").strip() == "Spotted by 1 member", body[:200])
            await page.goto(f"{BASE}/encyclopedia/porsche%7C911%7C1985-1991%7C%7Ccarrera%7C")
            await page.wait_for_selector('[data-testid="encyclopedia-community-section"]', timeout=15000)
            head = await page.locator('[data-testid="encyclopedia-community-section"] h2').first.inner_text()
            check(f"{w} D-8 count in the Spotted heading, separate line gone", "· 1 member" in head
                  and await page.locator('[data-testid="encyclopedia-detail-spotted"]').count() == 0, head)
            await ctx.close()
            # Admin queue (JRN-138).
            inventory.PW = "Velvet-Piston-48z"
            ctx, page = await login(b, w, A)
            await page.goto(f"{BASE}/admin?tab=reports")
            await page.wait_for_timeout(4000)
            body = await page.locator("main").inner_text()
            check(f"{w} admin reports queue shows demo reports", "Number plate is readable" in body or "DeLorean" in body or "Countach" in body, body[:300])
            await page.goto(f"{BASE}/admin?tab=system")
            await page.wait_for_timeout(3000)
            check(f"{w} admin System tab renders", await page.locator("main").count() == 1 and "System" in await page.locator("main").inner_text())
            await ctx.close()
        await b.close()
    print(sum(RES), "/", len(RES), "passed")


asyncio.run(main())
