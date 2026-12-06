# PixelGarage — Post-Deploy Smoke Test
Target: https://garage-demo.emergent.host  (run right after each production deploy)

## 0. Prep
- [ ] Open the production URL in a fresh/incognito browser and, separately, on a real iPhone.
- [ ] Have the demo/admin login handy (see memory/test_credentials.md).

## 1. Critical path — the scan (PRIMARY: validates the old Cloudflare 520 is gone)
- [ ] Log in, go to Scan, upload/take a photo of a vehicle.
- [ ] Recognition completes (no 520 / no Cloudflare error page).
- [ ] A neutral-gray pixel sprite is generated and appears framed (vignette, rounded corners), not cropped.
- [ ] Result blurb is 1–2 concise sentences mentioning make/model + a distinctive feature.
- [ ] Sprite/Photo toggle works; sharing a snap works.
- [ ] Repeat one more scan to confirm it's stable, not a one-off.

## 2. Auth & CORS (validates the new production CORS origin)
- [ ] Email/password login works; refresh keeps you logged in (session cookie survives).
- [ ] Google login works (redirect returns to the app).
- [ ] No CORS errors in the browser console/network tab on any API call.
- [ ] Log out returns to /login.

## 3. Notifications — this session's work (test on iPhone, portrait AND landscape)
- [ ] Bell opens; unread badge count is correct.
- [ ] Collapsible sections: collapse "Today", close & reopen the panel → still collapsed (memory persists).
- [ ] Per-section "Read" marks that section read; the badge drops; the button then hides.
- [ ] "All read" tick (✓✓) shows on a fully-read section (expanded and collapsed).
- [ ] Per-section "Clear" shows a confirm dialog; confirming removes that section only.
- [ ] iPhone LANDSCAPE, page scrolled down: open the bell → popover stays anchored under the header (not cut off).
- [ ] iPhone LANDSCAPE: filter pills tap on the first touch; list scrolls; background page does NOT scroll behind the popover.
- [ ] iPhone LANDSCAPE: account (avatar) menu opens on a SINGLE tap.
- [ ] Swipe a notification row: right = dismiss, left = toggle read/unread.

## 4. Settings — notification preferences
- [ ] Settings shows the 8 category toggles + browser Push toggle.
- [ ] Toggle one category off; confirm it saves (reload keeps the state).

## 5. Core browse (quick sanity)
- [ ] Home, Community feed, Map, Garage all load without errors.
- [ ] Bottom tab bar (mobile) and top nav (desktop) navigate correctly.

## If the scan 520s again in production
- The heavy rembg/BiRefNet model was removed from the sprite pipeline in preview; if 520 persists,
  it points to a different production resource/timeout issue — capture the failing request + timing and
  pull deployed-app logs (deployment agent) before changing code.
