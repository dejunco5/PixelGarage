# Changelog

## 2026-06-18 — New notification types (P0/P1/P2) + notification preferences
- P0 REACTION notifications: when someone reacts (heart/rock/eyes) to your vehicle or route, the owner gets a rolling, batched notification ("N people reacted to your Porsche 911 GT3"). Triggered in `POST /api/community/react` (only on add/change, not removal). Excludes self, guest & persona owners. Upserts one notification per item (dedupe `reaction:{type}:{id}`). Icon Heart; links to /garage (vehicle) or /routes/{id} (route). Verified e2e.
- P0 LEADERBOARD standings: weekly notification to top-10 users of the quest leaderboard ("You're #N on the leaderboard!"). Verified generates correctly.
- P1 PRO lifecycle: welcome on paid session (`services/payments.process_paid_session`, dedupe per session), plus scheduled "expiring soon" (pro_until within 3 days) and "expired" reminders. (Pro is a time-limited pass, not a Stripe subscription — so reminders are time-based, not webhook-based.)
- P2 WEEKLY RECAP digest: "This week: N new rides, N routes, N km on the road." Verified.
- SCHEDULER `core/digest.py` (`start_engagement_scheduler` in server.py): daily tick; dedupe keys keep weekly items (digest/leaderboard by ISO week) and pro reminders (by date) to once each. Mirrors the backup scheduler pattern.
- NOTIFICATION PREFERENCES: `SettingsUpdate.notifPrefs` (Dict[str,bool]) stored in `user.preferences.notifPrefs`; `notify()` gates every type via `PREF_KEY` + `_allowed()` (reaction has its own gate). Settings page has a "Notifications" section (8 toggles: reactions, spotlight, leaderboard, badges, quests, streaks, digest, pro; `setting-notif-{key}`), account-synced, hidden for guests. Verified: muting reactions blocks the notification; toggles persist to /auth/me.
- SKIPPED collection-milestone notifications per user (already covered by badges).
- FILTER PILLS updated to cover all types: All / Reactions / Spotlights / Leaderboard / Badges / Quests / Streaks / Recap / Pro (`notif-filter-{key}`), each with live unread counts; bar scrolls horizontally. Verified each pill filters correctly.

## 2026-06-18 — Notification drawer: filters + date grouping + load-more
- Enhanced the existing NotificationBell (drawer on mobile / popover on desktop) instead of building a separate activity page (would have duplicated the drawer).
- FILTER CHIPS: All / Badges / Quests / Spotlights / Streaks (`notif-filter-{key}`). Streaks maps to types `streak,streak_risk`. Changing a filter reloads page 1.
- DATE GROUPING: items bucketed into Today / This week / Earlier with sticky subheaders (`notif-group-{today|week|earlier}`).
- LOAD MORE: paginated (`notif-load-more`, PAGE=20) with a "Load more (N)" button that appends the next page; disappears when exhausted.
- UNREAD COUNT BADGES on chips (`notif-filter-count-{key}`): `GET /notifications/count` now returns `by_type` (unread grouped by type); each chip shows its unread count (Streaks = streak+streak_risk). Live-updates on read/mark-all/clear via optimistic byType + count refresh. Verified: All 11 / Badges 4 / Quests 2 / Spotlights 3 / Streaks 2.
- PER-ROW READ/UNREAD TOGGLE (`notif-toggle-{id}`): a right-side circle button on each notification (filled CircleDot = unread, hollow Circle = read) flips read state IN PLACE without navigating (stopPropagation). New backend `POST /notifications/{id}/unread` mirrors `/read`. Row changed from `<button>` to `role=button` div so the toggle isn't a nested button. Badge + chip counts update live. Verified: read 3→2, unread 2→3, no navigation, panel stays open.
- SWIPE GESTURES (mobile, `NotificationRow`): swipe RIGHT = dismiss (delete), swipe LEFT = toggle read/unread. Native non-passive touch listeners (attached always; only fire on touch devices) with a horizontal/vertical direction lock so vertical scroll still works. Reveals a destructive "Dismiss" layer (left) and primary "Read/Unread" layer (right) behind the row; rows made fully opaque (dropped translucent bg-primary/5 → unread now shown via left accent border) so layers don't bleed. New backend `DELETE /notifications/{id}`. Post-swipe click is suppressed for 350ms so a swipe never triggers navigation.
- FIRST-OPEN SWIPE HINT: on the first mobile drawer open (localStorage `pg-notif-swipe-hint-seen`), the top row plays a one-shot wiggle (CSS `@keyframes notif-swipe-hint`, respects prefers-reduced-motion) revealing both action layers to teach the gesture.
- FIX (title overlap): notification titles used `truncate` (nowrap) and overflowed into the toggle; changed to `block break-words` so long titles/long unbroken words wrap. Verified: 3-line + 100-char single-word titles wrap with no overlap.
- FIX (layer bleed on mobile): row `hover:bg-muted/60` was translucent and `:hover` sticks after tap on touch devices, so the Dismiss/Read layers bled through. Changed to opaque `hover:bg-muted`; sticky group header `bg-card/95`→`bg-card`. Verified hovered row bg is fully opaque (rgb, no alpha).
- Verified (desktop harness, synthetic touch): swipe-left toggles read (badge 4→3, no nav), swipe-right dismisses (removed, count 4→3, no nav), opaque rows. NOTE: bottom-sheet Drawer + hint render only <768px which the screenshot harness (fixed 1920px) can't emulate — those mobile-only visuals verified by code, to be confirmed on-device.
- BACKEND `GET /notifications` now accepts `offset` + `type` (comma list → `$in`) and returns `total` alongside `items`/`unread`. Default limit 50→20.
- Mark-all-read disabled keys off global `unread`; Clear-all off `total`.
- Verified on demo (26 seeded notifs): Badges filter=13, Streaks=3, load-more 20→26 reveals Earlier group and hides the button. Seed data cleaned up after.


## 2026-06-18 — Notification deep-link edge cases (badge on profile + rarest/loved disambiguation)
- BUG 1: Tapping a badge notification while ALREADY on /profile didn't open the vault/center the badge — ProfilePage deep-link effect had `[]` deps. Fixed: effect now keys off the `?badge=` param value so it re-runs on client-side navigation. (BadgeVault's own `[open, focusId]` centering already handled re-focus.)
- BUG 2: A vehicle in BOTH Rarest Finds and Most Loved always centered on Rarest — `querySelector("rarest-X, top-heart-X")` returns the first DOM match (rarest renders first). Fixed: spotlight link now carries `focusKind` (rarest|loved); `services/notifications.py notify_spotlight` emits it, and CommunityPanel prefers that section's selector (falls back to the other if absent).
- Verified on mobile (390x844): badge-notif-from-bell while on /profile opens vault + centers badge at 0px; focusKind=rarest centers Rarest Finds (0px, loved off 154px); focusKind=loved centers Most Loved (0px, rarest off -154px). User confirmed tested.


## 2026-06-18 — Spotlight notification centering fix + admin notification seed
- Seeded admin account (darkeyedjunco510@icloud.com) with 9 notifications (7 unread / 2 read) across 5 types (badge, quest, streak, streak_risk, spotlight) incl. 2 long-body entries for wrapping/centering stress tests.
- ROOT CAUSE of "spotlight doesn't center on Community": two issues —
  1. CODE: tapping a spotlight notification while ALREADY on the Community page (Feed view) didn't switch to Discover — `view` was read from `?view=` only once on mount. Added a `useEffect` in FeedPage.jsx to sync `view` whenever the `?view=` param changes.
  2. CODE: CommunityPanel focus effect had `[]` deps (ran once on mount) so a new `?focusTile=` after mount was ignored, and it tried to center while the panel could be `display:none`. Changed deps to `[focusTile]` (re-runs per param change) and added an `el.offsetParent !== null` visibility guard so it keeps polling until the tile is visible, then centers.
- SEED DATA: added real heart reactions to demo cars (Porsche 5♥, Skyline 3♥, Tesla 2♥) so the "Most Loved" section populates for real viewers (previously only personas had hearts, which real users can't see) — otherwise a Most-Loved spotlight had no tile to center on. Re-seeded the admin's 3 spotlight notifications with valid `focusTile` ids matching their bodies.
- Verified on mobile (390x844): fresh-load deep-link centers at 0px; tapping the spotlight notification from the bell while already on the Community page switches to Discover and centers the tile at 0px, visible + highlighted.


## 2026-06-18 — Geo-proxy location labels fixed (was broken on frontend)
- BUG: Gallery.jsx, FeedPage.jsx, ProfileEditor.jsx called `${API}/api/geo/...` but `API` already = `${BACKEND_URL}/api` → requests hit `/api/api/geo/...` → 404. Location labels NEVER resolved on cards/feed/profile search; they silently fell back to raw coordinates. Fixed to `${API}/geo/...`.
- Forced English Nominatim responses (`Accept-Language: en` header in `backend/routes/geo.py`) so labels aren't localized (e.g. Tokyo was "杉並区, 13" → now "Suginami, Japan").
- Centralized label formatting in `lib/mapUtils.js placeLabelFromAddress()` (used by all 3 call sites): US → "City, CA" (ISO state code); non-US → "City, State/Country" (no more meaningless numeric subdivision codes).
- Verified in demo garage: cards show "Los Angeles, CA", "Suginami, Japan", "New York, NY".


## 2026-06-18 — Demo garage sprites re-rendered to match user-sprite style
- Regenerated all 10 demo-account garage sprites (Porsche 911 GT3, Toyota Supra, Ford F-150, Jeep Wrangler, Ducati Panigale V4, VW Beetle, Tesla Model S, Land Rover Defender, Piaggio Vespa, Nissan Skyline R34).
- Old sprites were SIDE-PROFILE with gradient/two-tone backgrounds + text (e.g. "SUPRA", tire branding) — did NOT match how real user sprites render.
- New sprites mirror the exact `services/ai.py generate_sprite` prompt: 3/4 FRONT angle viewed slightly from ABOVE, flat solid dark background, cel-shaded, NO text/watermark. Generated via Gemini Nano Banana (image_generation_tool).
- Updated demo cars' `sprite_image` + `original_image` in DB, then re-ran `backend/seed_personas.py` to propagate the new sprites onto the 5 personas' vehicles.
- Note: demo SCAN car ("Sunset Cruiser" Honda Civic, `demo_assets.py`) was already correct-style — left unchanged.
- Verified via screenshot (demo-mode garage renders new front-angle sprites).


## 2026-06 — UI polish
- Replaced app branding icon with a new cute pixel-art retro garage icon.
  - Regenerated icon (previous session URL expired).
  - Overwrote PWA icons: `frontend/public/icon-192.png`, `icon-512.png`, `icon-180.png`.
  - Added `frontend/public/logo-header.png` and used it in `Layout.jsx` header (replaced Gauge lucide icon).
- Verified UI text: footer ("...powered by Gemini Vision + Nano Banana"), scan page copy, "Capture & Analyze" button, and no vehicle summary sentence on ResultView.
- Replaced app icon on the login/AuthPage too (was still the old Gauge icon).

## 2026-06 — Scan flow + mobile nav overhaul
- Header: nav tabs + Pro + logout collapse into a hamburger dropdown menu on mobile (<md); full nav on desktop. Fixes crowded mobile header.
- Scan page copy: "Scan and collect any ride" / "you scan it, we identify it, you collect it in your PixelGarage" / button "Scan & Analyze".
- Processing overlay: title now "Analyzing…", vehicle-agnostic non-repeating log lines, added a cozy retro striped progress bar along the bottom of the box. Removed the "SCANNING CHASSIS // IDENTIFYING VEHICLE" loading toast.
- Decoupled recognition from saving (backend `collected` flag):
  - `/recognize` now creates an uncollected record (not shown in garage/feed/map/profile). Still counts toward the monthly scan limit.
  - New `POST /api/garage/{id}/collect` marks it collected and awards badges.
  - Garage/feed/map/profile/public-scan queries filter `collected != false`.
- ResultView now shows 3 actions: **Scan Again** (no save), **Collect** (save -> garage), **Collect & Scan Another** (save -> new scan). Verified e2e (Audi TT RS scan -> collect -> appears in garage).

## 2026-06 — Auto-delete uncollected scans
- Uncollected scans are now deleted immediately: on "Scan Again" (frontend DELETE) and defensively at the start of every `/recognize` (delete_many uncollected for the user). At most one transient uncollected record exists.
- Decoupled monthly scan-limit counting from records: added `scan_events` collection logged on each `/recognize`; `scans_this_month` now counts `scan_events` (so deleting uncollected records doesn't let users bypass the free-scan cap). Note: this reset historical usage counts (pre-existing users start fresh this month).
- Renamed location label "Tag capture location" -> "Tag scan location".

## 2026-06 — Sprite angle & style
- Changed `generate_sprite` prompt in server.py from flat side-profile to a 3/4 FRONT angle viewed slightly from above, with stronger cel-shaded pixel-art styling (bold outlines, flat color bands, crisp aliased edges). Verified live e2e (Audi TT RS scan renders new angle/style).

## 2026-06 — Per-card media toggle (garage + feed)
- New reusable `CardMediaToggle` component (Sprite/Photo segmented pill) added to each vehicle card.
- Garage (`Gallery.jsx`): removed hover-to-show-sprite; each card now has its own toggle (defaults to Sprite). Delete button is now always visible (mobile-friendly).
- Feed (`FeedPage.jsx`): removed the global `MediaToggle`; each card toggles independently (defaults to Sprite).
- `MediaToggle` retained (still used on Map page). Verified live on both pages.

## 2026-06 — Toggle animation, map default, garage cutoff
- Sprite/Photo toggle now cross-fades the image (`animate-in fade-in duration-300`, keyed on mode) on garage + feed cards.
- Map page: removed the Sprite/Photo toggle; popups always show the sprite (fallback to photo). Deleted unused `MediaToggle.jsx`.
- Garage cutoff fix: cards changed from `aspect-[4/3]` to `aspect-square` so square sprites fit without `object-cover` cropping. Verified live.
- Follow-up: garage cards now fully match the feed — `aspect-video` image area + `lg:grid-cols-3` grid (dropped the 4-col layout). Resolves remaining perceived cutoff by making garage render identically to feed.

## 2026-06 — Feed card flip
- Feed cards now flip on click/tap (CSS 3D flip, no library). Front keeps sprite/photo + make/model/year/color and a "FLIP" hint; removed driver/date from front.
- Back layout: driver name+icon top-left, date/time underneath, mini Leaflet map on the right, location coords underneath the map. When no location: a box with a pin + "No location available".
- Mini map renders lazily only when a card is flipped (perf); `InvalidateSize` refreshes Leaflet after the flip. Verified live (located + no-location cases).

## 2026-06 — Feed card back: place names + richer content
- Added lazy client-side reverse geocoding (OpenStreetMap Nominatim, zoom=10 city-level) to show a friendly place name (e.g., "East Marlborough Township, PA") instead of raw coords; falls back to coords if geocoding fails.
- Back now shows: larger circular driver avatar + "Spotted by [name]", date/time, the AI one-sentence vehicle description, mini map, and city-level place name. Verified live.
- AI `description` prompt changed to a general make/model summary (typical characteristics/reputation), not the specific pictured vehicle. Applies to new scans only.

## 2026-06 — Tap mini map -> Map page
- Clicking/tapping a located feed card's mini map opens `/map?lat&lng&id` (click-capture overlay stops the flip).
- MapPage reads focus params (`useSearchParams`): centers + zooms (15) on the scan and auto-opens that marker's popup via `markerRefs`. Verified live (MSC World America -> Longwood Gardens).

## 2026-06 — Located flag on garage cards
- Added the same "located"/"approx" MapPin flag (from feed) to garage cards, positioned bottom-right of the image so it doesn't collide with the delete button or Sprite/Photo toggle. Verified live.

## 2026-06 — Profile editor
- New Edit button on Profile page opens a `ProfileEditor` dialog (`/app/frontend/src/components/ProfileEditor.jsx`).
- Avatar: 10 pre-made pixel-art avatars (`/frontend/public/avatars/av1..10.png`, themed like the app icon) + custom upload (downscaled to 256px, stored as base64 in user.picture).
- Driver name: editable; on save propagates to all the user's scans via `update_many` on car_records (feed "Spotted by", etc.).
- Bio: max 250 chars (Pydantic-validated, 422 on overflow) with live counter.
- Dream car: dependent Make -> Model dropdowns from `/frontend/src/lib/carData.js`.
- Garage/home location: generalized city search via Nominatim (city/state only, no exact address).
- Backend: `PUT /api/profile` (update_profile) + `public_user` now returns bio/dream_car/home_location. Tested end-to-end (iteration_11.json, 10/10 frontend pass, backend verified by curl). No bugs.

## 2026-06 — Profile v2 (email, avatars, public profiles)
- Email change: editor has email + current-password fields (email accounts only). `PUT /api/profile` verifies bcrypt password (403 wrong, 409 taken, 400 for google accounts) against full user doc.
- Avatars: regenerated 10 borderless pixel-art avatars; all avatar displays now circular & borderless (header, profile, editor, feed, map). Custom upload still supported.
- Avatar propagation: added `user_picture` to CarRecord; set on /recognize; propagated to records on profile save; Feed/Map show driver avatar. Backfilled legacy records (linked user_id + user_picture by matching user_name -> users; 0 orphans remain).
- Map cards: added "Spotted by" + small circular avatar (mirrors feed).
- Public profiles: new `GET /api/users/{id}/public` + `/u/:userId` page (avatar, name, collected count, dream car, garage location [name only], badges as a ROW). Clicking a driver avatar/name on Feed or Map opens it. Frontend guards against missing user_id (no broken /u/undefined).
- Profile page: "Garage Location:" label prefix.
- Verified: backend via curl (email flow + public endpoint) + live (map->public profile, avatar propagation, spotted-by). iteration_12 flagged legacy user_id=None which is now fixed & re-verified live.

## 2026-06 — Fixes: garage card location + feed flip overlays
- Garage cards: removed the "Located" chip; located scans now show date/time above the reverse-geocoded location (city, region + pin) in the bottom-right.
- Feed flip bug: the Sprite/Photo toggle and located chip persisted (mirrored) through the flip animation. Fixed by gating both on an `overlayVisible` state — hidden on flip start, restored only via `onTransitionEnd` when back on the front face. Verified by testing_agent (iteration_13, 100%, no mirrored flash, regressions pass). Added data-testid to CardMediaToggle wrapper.

## 2026-06 — Vehicle info pages (Garage)
- Clicking a garage card opens a full-screen overlay (`VehicleInfoOverlay.jsx`, rendered via React portal to document.body so it sits above the header).
- Contents: full uncut image (object-contain) with Sprite/Photo toggle; chunky two-color make+model; year/range; AI spec chips (styled like scan stat cards); one-paragraph Wikipedia-style summary; 2-3 fun facts under "Garage Lore".
- Backend: `POST /api/vehicle-info` (Gemini via existing LlmChat pattern, `generate_vehicle_info`) returns {specs[], summary, fun_facts[]} adapted to vehicle type; cached in `db.vehicle_info` by make|model (generate-once). Client also caches per make/model per session.
- Carousel: infinite prev/next arrows + swipe + keyboard (←/→), Escape/X to close. Gallery cards get onOpen; toggle/delete stopPropagation.
- Verified by testing_agent (iteration_14, 100%, all flows incl. wrap-around + portal hit-test). Backend curl-verified (Porsche 911 -> 7 specs).
- Mobile fix: carousel arrows were vertically-centered (top-1/2) and overlapped the info content on narrow screens. Now responsive — bottom-left/right corners on mobile (bottom-5), vertically-centered sides on desktop (sm:top-1/2); content gets pb-28 on mobile. Verified by testing_agent (iteration_15, 100%, mobile + desktop).
- Mobile arrows v2: user wanted them PINNED to the viewport bottom. Root cause: overlay's `backdrop-blur` created a containing block trapping `position:fixed` children (they scrolled with content). Fix: render the mobile nav as a SIBLING of the blurred overlay inside the same portal to document.body, so `fixed` anchors to the viewport. `pointer-events-none` on the row + `pointer-events-auto` on buttons keeps taps/scroll passing through the gap. Verified by testing_agent (iteration_16, 100%, Δy=0 after scroll; desktop unchanged).

## 2026-06 — Backend refactor for maintainability
- Split monolithic `backend/server.py` (931 lines) into a clean package layout:
  - `core/`: `config.py` (env/constants), `db.py` (Mongo client), `deps.py` (`current_user`)
  - `models/schemas.py`: all Pydantic request/response models
  - `services/`: `ai.py` (recognize/sprite/vehicle-info + image helpers), `users.py` (pro/quota/public_user), `payments.py` (grant_pro/process_paid_session)
  - `routes/`: `auth.py`, `scan.py`, `garage.py`, `profile.py`, `vehicle.py`, `community.py`, `payments.py` (each an APIRouter)
  - `server.py` is now a 77-line bootstrap: app, CORS, router includes, startup indexes + demo seed, shutdown.
- API surface unchanged (all `/api/*` paths identical). Verified via curl: root, badges(12), no-auth 401, login/me/profile/garage/feed. Existing pytest suite untouched and compatible.

## 2026-06 — Routes feature (track & share drives)
- New backend module `routes/trips.py` + `services/geo.py`:
  - `POST /api/routes` (name, notes, points[], source live|manual|gpx, vehicle_id?, visibility public|unlisted, driven_at) — server computes haversine distance, attaches Open-Meteo weather at start (free, no key, 5-min cache), denormalizes owned vehicle.
  - `GET /api/routes` (my routes), `GET /api/routes/feed` (public only), `GET /api/routes/{id}` (full, unlisted = link-only), `DELETE /api/routes/{id}` (owner only), `GET /api/weather`.
  - Pydantic Literal validation on source/visibility (422 on bad values). New `db.routes` collection + indexes.
- Frontend: nav "Routes" tab; `RoutesPage` (My Routes / Explore tabs + New Route chooser), `RouteRecordPage` (Live GPS watchPosition record / Manual map-draw / GPX import), `RouteSaveDialog`, `RouteDetailPage` (map, stats, weather, vehicle, driver, share link, delete). `RouteMap` (Leaflet polyline) + `routeUtils` (haversine, GPX parse, formatters, weather icons).
- Note: browser background GPS tracking is not possible; Live mode records only while the app is foregrounded (documented in UI).
- Verified: testing_agent iteration_18 — 17/17 backend pytest + all frontend flows pass, no regressions from the earlier server.py refactor.

## 2026-06 — Garage scaling (server-side pagination, Option A)
- `GET /api/garage?type=&sort=&skip=&limit=` now filters/sorts server-side and paginates (page size 24, max 50). Removes the old 500-record cap. `sort=make|type` uses case-insensitive collation; `type=Car` includes legacy records with missing vehicle_type.
- New `GET /api/garage/type-counts` -> {total, counts{}} powers the filter chips accurately across the whole collection (declared before /garage/{id} so it isn't captured as a record id).
- Frontend GaragePage: loads counts once, loads list per-page, reloads page 0 on filter/sort change, "Load more" (garage-load-more) appends. Delete refreshes counts.
- Verified: backend curl (type-counts, pagination, case-insensitive make sort, Car filter, route ordering) + frontend screenshots (filter + sort). Load-more logic mirrors the already-tested Feed pattern.

## 2026-06 — Search on Garage & Feed
- Backend: `GET /api/garage?q=` and `GET /api/garage/type-counts?q=` + `GET /api/feed?q=` — case-insensitive regex match. Garage searches make/model/year/color/body_type; feed also matches user_name. Search combines with the garage type filter via $and; type-counts reflect the searched subset.
- Frontend: debounced (350ms) search boxes on GaragePage (garage-search-input) and FeedPage (feed-search-input) with clear buttons; chips/counts update to the searched subset; grandTotal preserved for empty-garage detection. Added a request-id guard so a stale response can't overwrite a newer search.
- Bug fix: AdSense async TagError ("adsbygoogle.push ... already have ads") on Feed — caused by AdSlot remounting when search reset items to null. Fixed by mounting AdSlot once above the results branch.
- Verified: testing_agent iteration_19 — 24/24 backend pytest + all frontend search flows + AdSense regression (7 sequential searches, 0 errors/overlays). No regressions.

## 2026-06 — Search now index-backed ($text)
- Replaced the O(N) case-insensitive regex search with a MongoDB `$text` index on car_records (make, model, color, body_type, user_name), created in server.py startup (name record_text). Serves both Garage and Feed search.
- Search uses quoted PHRASE queries ($search: '"<q>"') to keep all-terms-adjacent semantics and avoid $text's default OR-tokenization (which had matched a no-match hyphenated query on the global feed).
- Behavior change: whole-word matching now (e.g. "porsche", "911", multi-word "911 gt3 rs" work; partial fragments like "porsch" no longer match). `year` dropped from search fields ($text indexes strings only; numeric years never matched the old regex either).
- Verified: pytest tests/test_search_feature.py 24/24 pass; curl confirms porsche(7)/911(2)/"911 gt3 rs"(1)/panamera(5)/boeing(1)/audi(1), feed porsche(11).

## 2026-06 — Search autocomplete
- New shared SearchBox component with a suggestion dropdown + keyboard nav (Arrow/Enter/Escape), clear button, and suppress-after-pick. Used on Garage and Feed.
- Backend: services/search.py suggest_terms + GET /api/garage/suggest & GET /api/feed/suggest — SUBSTRING (partial) match on make/model, returns distinct makes then 'make model' combos ranked by frequency (top 8). Bridges the whole-word $text gap: typing 'porsch' suggests 'Porsche', picking it runs the fast $text search.
- Placeholders set to "Search make or model…" to match what suggestions cover; blurTimer cleanup on unmount; route-ordering guard comment added.
- Verified: testing_agent iteration_20 — 48/48 backend pytest (new test_suggest_feature.py + prior search tests) + all frontend autocomplete/keyboard/clear/feed/AdSense flows. Zero bugs.

## 2026-06 — Optional notes on scans
- Added an optional `notes` field to car_records + `PUT /api/garage/{id}/notes` (owner-only, max 1000 chars, blank clears to null).
- Frontend: new "My Notes" section in the Garage VehicleInfoOverlay, rendered below Garage Lore (fun facts). Editable textarea with char counter + Save (disabled unless changed); shows toast on save; parent garage items update so notes persist across carousel navigation/reopen.
- Verified: curl (set/persist/clear/404) + screenshots (renders below fun facts, save → "Notes saved" toast, button disables). Demo test note cleaned up.

## 2026-06 — Mark vehicles as "Owned"
- Backend: added `owned` bool to car_records. POST /api/garage/{id}/collect accepts optional {owned} (backward compatible). New PUT /api/garage/{id}/owned toggle (owner-only). GET /api/users/{id}/public now returns owned_vehicles (collected+owned+sprite, newest 60, sprite_image $nin [None,'']).
- Frontend: "I own this vehicle" toggle in scan ResultView (sent on collect); "OWNED" chip on garage cards (Gallery); owned toggle in the garage info overlay; public profile "OWNED RIDES" section with small sprite thumbnails.
- Public profile sprites: new lib/spriteBg.js removes the baked-in solid dark background via an edge flood-fill (preserves dark vehicle bodies) → sprites render transparent with no card, just vehicle + name.
- Verified: testing_agent iteration_21 (17/17 backend owned tests + all frontend flows, 0 bugs) + screenshots of the transparent OWNED RIDES row across varied sprites (red/white/black/green).

## 2026-06 — Owned chip + flood-fill fixes
- Moved the garage "OWNED" chip out of the image into the card footer's bottom-right (stacked above location when present) so it no longer clutters the sprite/photo.
- Fixed public-profile sprite background removal eating dark car bodies: lowered flood-fill tolerance 46→34 in lib/spriteBg.js. Verified on black Panamera (body preserved) plus red/white/green sprites (bg fully removed) via magenta-composite inspection.

## 2026-06 — Sprite background: matte-fringe fix
- The tolerance-34 flood fill left a grey anti-aliased halo around each sprite on the public profile. Added a hysteresis pass to lib/spriteBg.js: after the safe flood (tol 34), erode up to 2px into pixels still near the bg color (tolHigh 90). Removes the fringe without eroding the (differently colored) car body. Verified on red/white/black/green sprites — halo gone, black Panamera body intact.

## 2026-06 — Reverted sprite background removal
- Per user request, removed the client-side sprite background-removal feature (deleted lib/spriteBg.js). Public profile "OWNED RIDES" sprites now render in their card-cozy frames with original backgrounds, as before. Rest of the Owned feature unchanged.

## 2026-06 — Additional AdSense placements
- Injected AdSlot units: Feed (top/mid/end), Garage (mid interleaved after first half when >6 items, end), Scan/Map/Routes (bottom).
- Fixed missing `AdSlot` import in pages/RoutesPage.jsx (would crash the Routes page).
- Verified via authenticated screenshots: all slots render, no adsbygoogle TagError in console. Ads hidden for Pro users.

## 2026-06 — Unified Filter & Sort menus
- New reusable `FilterSortMenu` popover (components/FilterSortMenu.jsx) with an active-filter count badge.
- Garage: removed the vehicle-type pills and standalone sort dropdown; replaced with the unified menu (type + sort).
- Feed: added the menu (vehicle type + sort). Backend `/api/feed` now accepts `type` & `sort`; added `/api/feed/type-counts`.
- Routes: added a routes-specific menu — "Recorded via" (all/live/manual/gpx) + sort (newest/oldest/longest/shortest). Backend `/api/routes` and `/api/routes/feed` now accept `sort` & `source`.
- Verified: curl (feed type-counts/filter/sort, routes sort/source) + screenshots (Boat filter → 2 cards, active badge, all popovers render).

## 2026-06 — Reset filters link
- FilterSortMenu now shows a "Reset filters" link (top of popover) whenever any section differs from its default; clicking resets all sections to defaults. Sections pass `defaultId` (type/source="all", sort="newest"). Applied on Garage, Feed, Routes. Verified via screenshots.

## 2026-06 — Vehicle-sprite background pattern
- Replaced the radial-gradient dot background texture (body::before) with a tiled SVG data-URI of chunky 16-bit vehicle silhouettes (car, truck, motorcycle, plane, boat), small enough to read as an allover pattern. Kept the original subtle tinting: foreground-tone + coral primary-tone sprites at ~5-7% alpha; separate light/dark tiles. 260x180 repeating tile. Applies app-wide. Verified both themes via screenshot.

## 2026-06 — Background: legible line-art sprites + parallax
- Replaced the chunky pixel silhouettes with crisp Lucide line-art vehicle icons (car, truck, bike, plane, sailboat) for much better legibility; kept subtle foreground + coral-primary tinting, separate light/dark tiles, 260x180 repeat.
- Added gentle scroll parallax: App.js scroll listener sets --bg-shift = -scrollY*0.15 (rAF-throttled); body::before uses background-position: 0 var(--bg-shift). Verified: shift updates 0 -> -180px on scroll; both themes render.

## 2026-06 — Background grid + subtler tint
- Rearranged the vehicle-sprite background into a regular 3x3 grid (60px cells, 180px repeating tile) with an alternating foreground/coral checkerboard tint (mirrors the old two-layer dot spacing).
- Reduced icon alpha to ~0.045-0.055 to minimize interference with foreground text. Parallax drift retained. Verified both themes.

## 2026-06 — Non-vehicle rejection rules
- Tightened recognize_car AI prompt with an eligibility rule: a subject qualifies only if a person can ride/board it AND it has multiple moving parts. Bicycles/scooters/surreys/skateboards/golf carts etc. -> classified (Other if no specific type). Push mowers, skis, snowboards, sleds, hand tools, appliances -> rejected (vehicle_type="None", no sprite, not collectible).
- Verified live: skateboard -> Other (sprite made); push mower -> None; skis -> None.

## 2026-06 — Friendly non-vehicle rejection UI
- Scan toast for rejected items now reads "That's not something you can ride!" with description "Try a car, bike, boat, plane, or other vehicle with moving parts."
- ResultView unknown-state redesigned: eyebrow "not a rideable vehicle", heading "Hmm, can't add that one", plus an explanatory line; sprite placeholder text updated. Collect is still disabled for rejected scans.

## 2026-06 — Contextual rejection nudge
- recognize_car now returns a "hint" field: on rejection, a short playful sentence naming what was seen and suggesting a related rideable (e.g. horse -> carriage/surrey). Added hint to CarRecord schema; scan.py stores it only for rejected scans.
- ResultView rejection message and Scan toast now show the AI hint when present (fallback to generic copy). Verified live: horse -> None + hint "That's a horse — try a horse-drawn carriage or a surrey instead!".

## 2026-06 — Settings page
- New Settings page (/settings) + SettingsContext (localStorage): theme (light/dark), reduced motion (a11y), default card view (sprite/photo), default scan location precision (exact/approx), distance units (km/mi).
- Nav: Settings added as last item (rightmost horizontal / bottom vertical); removed the header light/dark toggle.
- Wired prefs: Gallery & FeedCard initial media, ScanPage precision init, routeUtils.formatDistance units; reduced-motion adds html.reduce-motion class (disables parallax + minimizes animations), reset immediately on toggle.
- Tested by testing agent (iteration_22): 100% frontend pass after fixing a missing useSettings import in FeedPage.jsx.

## 2026-06 — Settings sync + temp units + delete account
- Settings now sync to the account (server-side): added `preferences` on user doc, `PUT /api/settings`, and `/auth/me`/login/register return preferences. SettingsProvider moved inside AuthProvider; hydrates from server on login (server wins), still localStorage-backed for logged-out/offline. Theme also synced (ThemeContext exposes setTheme; SettingsContext.setThemeSynced persists it).
- Temperature units (C/F): new tempUnit pref + formatTemp() in routeUtils reading pg-temp-unit; RouteDetailPage weather uses it. Distance + Temperature combined into one "Units" card in Settings.
- Delete account: DELETE /api/account purges car_records, routes, scan_events, user_sessions, payment_transactions, login_attempts (by email), and the user doc, then clears the session cookie. Settings page has a danger section + confirmation dialog; on confirm clears user and routes to /login. Verified via curl (register temp user -> PUT settings -> me returns prefs -> DELETE -> me 401 + login 401).

## 2026-06 — Export my data
- GET /api/account/export now returns a ZIP (data.json with metadata + scans/ folder of separate photo - GET /api/account/export returns full JSON dump (account + all scans incl. photos/sprites + all routes + counts). Settings page "Export my data" row downloads it as pixelgarage-export-<date>.json client-side. Verified: 200, ~9.4MB for 12 scans, fast. (Fixed a transient profile.py corruption during edit.) sprite image files; each scan has a "files" map). Settings "Export my data" downloads pixelgarage-export-<date>.zip. Verified: 200 application/zip, 7MB / 23 entries for 12 scans.

## 2026-06 — Badge Vault overlay + mystery badges
- Removed the inline Badge Vault from the profile page; it now opens as an overlay (BadgeVault.jsx Dialog) when the "Badges" stat tile is clicked/tapped.
- Overlay sorts earned badges first (full detail); unearned badges render as mystery cards (dashed blank shape + "?", "?????", no name/description) to spark discovery. Public profile badge display unchanged (uses its own markup, earned-only).

## 2026-06 — Badge unlock celebration
- Added canvas-confetti. On collect, if new_badges returned: fire a two-sided confetti burst (skipped under reduced-motion) + a celebratory toast featuring the badge name(s) — single: "Badge unlocked: {name}!"; multiple: "N badges unlocked!" with names in the description.
- New badge ids stored in localStorage (lib/badges.js); Profile "Badges" tile shows an "N new" indicator, cleared when the vault overlay opens. Verified indicator + clear e2e via injected localStorage.

## 2026-06 — Routes across Feed, Map & Garage
- Backend: /routes & /routes/feed now return a downsampled `path` (<=50 pts); new GET /map/routes returns public routes (start pin + path + driver info).
- Route page is now recording-only (live / draw / GPX option cards); removed Explore + My Routes tabs and filter menu.
- New components: RoutePreview (SVG minimap), RouteFlipCard (flip: preview→details+Driven by+View route), RoutesGrid (self-contained fetch+filter+paginate), CategoryToggle.
- Feed & Garage: Vehicles/Routes toggle; per-category filter/sort (vehicles: type+sort; routes: source+sort). Feed routes = public (with driver); Garage routes = the user's own.
- Map: public routes as teal square pins (vs coral scan dots) + Scan/Route legend; route popup shows minimap, name, distance/duration, date/time, and "Driven by" driver + avatar.
- Tested (iteration_23): 100% backend (24/24) + 100% frontend, no bugs. Vehicle regressions intact ("Spotted by" kept for scans).
