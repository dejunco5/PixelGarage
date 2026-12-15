# Phase 10 — Part 2 handoff (Round A, unified info pages)

## STATUS (2026-12-15): Part 2 DONE. Round A complete. Next: Round B (not started)
Part 2 delivered REQ-110..115: one content order and shared blocks for all three types, and the vehicle phone view on the shared drawer.
- **Order** (all three types): media → title block → main actions → content sections → people row → comments → Manage.
- **Where it is in the code** (`{/* N … */}` markers):
  - `VehicleInfoOverlay.jsx`: 372 / 395 / 462 / 514 / 714 / 728
  - `RouteDetailContent.jsx`: 236 / 241 / 279 / 325 / 406 / 430 / 433
  - `EventDetail.jsx`: 146 / 153 / 163 / 183 / 260 / 272 / 275
- **Shared blocks**: `components/InfoBlocks.jsx` (see CODE_ATLAS "Info shell and info layout").
- **New wrapper testids**:
  - `info-actions`, `info-pills`, `info-people`
  - `info-about-section`, `info-specs-section`, `info-lore-section`
  - `route-driven-in-section`, `route-manage`
  - `event-details-section`, `event-description-section`, `event-checkin-block`, `event-detail-manage`
- **Vehicle phone**: `MobileDrawer` (exported from `InfoShell.jsx`) is a non-modal Vaul drawer with our own backdrop, scroll lock and focus trap. The desktop overlay and its zoom-from-card motion are unchanged.
- **Layering fixes**:
  - `lib/openDialog.js` gained `isAbove` / `dialogAbove`, so Escape and focus traps act only on the top layer.
  - `components/FocusLayer.jsx` (Radix FocusScope, pinned `@radix-ui/react-focus-scope@1.1.16`, the same copy Radix Dialog uses) wraps `ReportDialog` and `RenderSheet`. Vaul's Radix focus trap pauses under them, which fixes keyboard focus in Report over a phone drawer. This bug existed for route/event drawers before Phase 10.
  - `RenderSheet` is now `role=dialog` at z 2650, above the drawer.
- **Inventory**: `test_reports/info_unify/part2/` shows 0 missing across 14 variants × 2 widths.
  - New variants are the other-member views, logged in as `tscheck-other@example.com`, a plain member planted by `seed_info.py`. Their "before" was captured from the Part 1 code via `git stash`.
  - One documented replacement: "Driver" → "Driven by" (REQ-113), listed in `inventory_allowed.json`.
- **Checks** (all in `scripts/info_review/`):
  - `shell_checks.py` 29/29
  - `part2_checks.py` 42/42: vehicle phone drawer behaviour, inner layers, comments=1, render screen, JRN-94..97 per viewer
  - `map_close_check.py`: 0 errors
  - `style_compare.py`: Q-22, 0 differences (pill tones are semantic and excluded)
- **After screenshots**: `test_reports/info_unify/after_part2/`.

### Left for Round B (not built, by owner's instruction)
- Event hearts.
- Route "Driven in" stacking: `go('/garage?focus=…')` still navigates (JRN-93, second half).
- Encyclopedia changes.
- Event sign-up nudge.
- Event visibility in Manage.

### Gotchas (Part 2)
- Vaul ignores `modal={false}` for Radix: its Dialog.Root is always modal, so Radix FocusScope still traps focus. A custom pop-up portaled to body needs `FocusLayer`, or keyboard focus is pulled back into the drawer.
- Don't give `jsx-a11y` disable comments to CRA files (see the Part 1 gotchas); use real buttons for backdrops.
- Many back-to-back browser runs can hit API 429 rate limits (seen once in `shell_checks`). Wait a minute and rerun.
- `/pw-browsers` may need `playwright install chromium-headless-shell` if the venv's playwright version moved.

---
(Part 1 notes below are kept for history; the line numbers in section 3 are from before Part 2.)


Written 2026-12-15 by the Part 1 agent. Read `overview.md`, `phase10/requirement.md` and `phase10/journeys.md` first.
Owner's rule (updated 2026-12-15): **No existing content may be removed without the owner's approval.** Reorganise freely. Keep every existing `data-testid`.

## 1. Done in Part 1 (verified)
- **One shell for routes and events**: `frontend/src/components/InfoShell.jsx`.
  - Desktop: centred panel over the page, the vehicle overlay's look. It has `role="dialog"` and `data-state="open"`, a backdrop button (`info-shell-backdrop`), an X (`info-shell-close`), a focus trap, and a body scroll lock that restores the previous value. Escape closes only the top layer (`useOtherLayerAtEscape`, which captures other open dialogs at keydown).
  - Phone (`useIsMobile`, reacts to resize): the Vaul drawer from `ui/drawer.jsx` (z 2600, above the tab bar). It supports swipe, backdrop and the same Escape layering via `onEscapeKeyDown`.
  - Back closes via `useBackClose(open, onClose, skipRef)`. The new third argument means: when `skipRef.current` is true at close time, leave history alone, because the content navigated away.
- **Contexts** `context/RouteDrawerContext.jsx` / `EventDrawerContext.jsx` now always open the shell, on desktop too (before, desktop navigated to the page).
  - The outer testids `route-drawer` / `event-drawer` stay on the shell root on both form factors.
  - Contents get `onClose = closeForNav` (it sets `skipBackRef` before closing). Delete uses `close`.
  - Route content gets `variant = mobile ? "drawer" : "page"`. On phones, direct links also wrap it in `data-testid="route-detail-page"`, so both old testids survive.
  - `openX(id, { backLabel, direct })` shows an `info-shell-back` button ("Back to routes" / "Back to Events") that keeps the old page's back link text.
- **Direct links**: `pages/RouteDetailPage.jsx` / `EventDetailPage.jsx` now `navigate(backTo, {replace})` and open the shell over that page. Background pages: routes go to `/garage?tab=routes` when signed in, else `/feed?tab=routes` (guests land on /home); events go to `/feed?view=events`. `?photo=` is carried over to the background URL so `EventPhotos` still deep-links.
  - This also fixes CommunityActivity's photo-of-the-week `navigate('/events/…?photo=')`, which now lands in the shell.
  - The phone "tab bar covers the event page" bug is gone, because there is no event page any more (the drawer sits above the tab bar).
- **Vehicle overlay**: `asDrawer` now uses `useIsMobile()`, so it reacts to resize instead of deciding once at mount. Opening a route from the vehicle's routes list no longer closes the vehicle; the route shell (z 2050) stacks over the vehicle overlay (z 2000), and Back returns to the vehicle (JRN-93, first half).
- **Checks**:
  - `scripts/info_review/shell_checks.py`: 29/29 pass at 1440 and 390 (JRN-90/91/92/93a/99 subset, 0 console errors).
  - Inventory diff: **0 missing**.
  - After screenshots: `test_reports/info_unify/after/`.

## 2. Not done (Part 2 scope)
1. **REQ-110..115 layout order** for all three: Media → Title block → Main actions → Content sections (shared heading: icon + sentence case) → People row (shared "Spotted by / Driven by / Hosted by" credit + hearts where they exist today) → Comments → Manage (visibility, owned, Edit, Delete for the creator; Report for others; Report + Delete (admin) for admins). Plus one shared pill component, one details-line style, and one "View on map" style.
2. **Move the vehicle overlay onto InfoShell.** Its desktop panel already matches; the phone part is a custom sheet with its own drag (`vehicle-info-handle`, `VehicleInfoOverlay.jsx` ~46-130 and 366-400). Keep `vehicle-info-overlay`, `vehicle-info-backdrop`, `vehicle-info-handle`, `info-close-btn` and `info-sr-close` (add them to the shell or wrapper).
3. **JRN-93, second half**: the route's "Driven in" link (`RouteDetailContent.jsx` ~63 `go()` → `navigate('/garage?focus=…')`) still navigates. True info→info stacking needs a vehicle-opening context (the overlay is owned by `GaragePage`/`FeedPage` today). Round B also has a "Driven-in link fix", so coordinate with that.
4. **CODE_ATLAS / PRD**: describe the final layout once it's built.

## 3. Current section map (line numbers as of Part 1)
**VehicleInfoOverlay.jsx** (942 lines)
- Close 389
- Media 400-460: `info-image-open`, `info-image`, `info-save-row`, `info-render-open-btn`
- Title 463: `info-title`; year/colour/trim 471-480 (`info-year`, `info-color`, `info-trim`)
- Generation 482-495: `info-generation`, `info-generations-collected`
- Spotted 498-530: `info-spotted`, `info-spotted-place`
- Rarity 533
- Blurb 560
- Summary 567
- Specs 581-660: `info-specs`; states `info-guest-locked`(+signup), `info-safety-blocked`, `info-load-failed`/`info-load-retry`, `info-key-required`(+add), `info-specs-caption`
- Garage Lore 665: `info-fun-facts`
- Traits 686-710: `info-traits`, `info-traits-save`
- Routes 720-760: `vehicle-routes-error`/`-retry`, `vehicle-routes-section`, `vehicle-route-{id}`
- Notes 767-810: `info-notes-*`
- People/hearts 816-828: `info-comments` wrapper, ReactionBar 824
- Comments 829
- Manage 833-895: `info-controls`, `info-visibility-section`, `info-owned-toggle`, `info-view-map`, `info-encyclopedia-btn`, `info-report-btn`, `info-delete-btn`
- ReportDialog 922

**RouteDetailContent.jsx** (520 lines)
- Not-found / error states 207-220
- Map 239 (RouteMap); Driven-in 247 (`route-detail-driven`); private pill 258
- Stats 266-280: distance, duration, weather; trending badge 286
- ReactionBar 297
- Actions 311-350: view map, navigate, GPX, report
- Vibes 365-380
- Notes 391-430
- Vehicle card 437 (`route-vehicle`); driver credit 463 (`route-driver`)
- Comments 485
- Manage 488-510: `route-controls`, `route-delete-btn`, `route-admin-delete-btn`
- ReportDialog 511

**EventDetail.jsx** (285 lines)
- Root 140 (`event-detail`); cover 142; recurrence 159; view map 167; host credit 173
- Photos 198 (EventPhotos); comments 200
- Check-in 203-235 (`event-checkin-*`)
- Interested 251; calendar 264; edit/delete 267-268; report 272; admin delete 274
- ReportDialog 282

## 4. Tooling (rerun before/after + diff)
All tools are in `scripts/info_review/`. They need the Playwright venv at `/root/pwenv` with browsers at `/pw-browsers`; recreate with `python3 -m venv /root/pwenv && /root/pwenv/bin/pip install playwright pillow && PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/playwright install --with-deps chromium`.
- **Seed**: `python scripts/info_review/seed_info.py plant`; clean up and restore with `... clean`. This writes tscheck docs directly in Mongo (no moderation/AI/storage). It snapshots member.test/admin.test to `/tmp/info_snapshot.json`, and `clean` restores XP/badges/quest state/timezone, removes notifications created since plant, and deletes UI-created rows whose ids contain "tscheck".
- **Inventory**: `PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/inventory.py before|after`, then `... diff`. Output goes to `test_reports/info_unify/inventory_{before,after}.{json,md}` and `inventory_diff.md`.
  - The container is the first match of `info-shell` → `vehicle-info-overlay` → `main`.
  - It covers 11 variants × 2 widths.
  - Normalisation covers relative times, HH:MM, `#N` ranks and comment/photo ids.
  - `inventory_allowed.json` (optional) lists intentional replacements; currently none.
- **Shell checks**: `.../shell_checks.py` (needs the seed; it toggles Interested twice, so the net change is none).
- **Screenshots**: `.../info_shots.py <outdir>` (36 stitched files, same names as `test_reports/info_review/`).
- **Frontend e2e** against the isolated backend: `/root/e2e_wrap/test_e2e_wrap.py`, run via `scripts/run_backend_tests.sh /root/e2e_wrap/test_e2e_wrap.py --timeout=1400`. Stop supervisor `frontend` first, because it needs port 3000, and start it again after.

## 5. Gotchas
- **Hot reload vs inventory**: don't edit frontend files while `inventory.py before` runs, or later variants capture new code. Part 1 had to restore HEAD copies and rerun.
- **CRA dev ESLint has no jsx-a11y plugin**: an `eslint-disable` comment naming a `jsx-a11y/*` rule breaks the dev build ("Definition for rule … was not found"), even though `yarn lint` (flat config) has it. Avoid those comments; use real buttons, e.g. the backdrop is a `<button tabIndex={-1} aria-hidden>`.
- **Vaul drawer measurements**: wait about 800 ms after open before measuring or dragging (it slides in from below). Swipe tests need CDP `Input.dispatchTouchEvent`; Playwright mouse drags are unreliable.
- **Escape layering**: `lib/openDialog.js` treats any `[role=dialog][data-state=open]` as open. InfoShell's desktop panel now carries `data-state="open"`, so the vehicle overlay's Escape won't close it underneath a route shell. InfoShell decides with its own capture-phase check, which excludes itself.
- **History**: content that calls `onClose()` and then `navigate()` must use `closeForNav`, or useBackClose's `history.back()` races the push and undoes the navigation.
- **Guests**: `/feed` redirects guests to `/home`, so the only guest vehicle view is `/s/:shareId` (vehicle info isn't reachable as a guest).
- **Real OpenAI**: block `**/api/admin/integrations-health*` in every browser context, because opening Admin → System makes a real moderation call. Posting comments also calls moderation, so don't post comments in checks.
