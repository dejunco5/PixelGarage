# PixelGarage — PRD

## Original Problem Statement
Build an app that recognizes car make & model from an image, then renders a clean, high-definition, cell-shaded pixel art sprite of the car in the image.

## User Choices
- STANDING RULE — DOCUMENTATION (owner, 2026-12-13): keep the app documentation continuously updated with every change, without being asked: `memory/CHANGELOG.md` (dated entry for every member-visible or behaviour change), `memory/CODE_ATLAS.md` (where features live, data model fields, collections), `README.md` (overview + handoff sections) and this PRD (owner decisions). Update them in the same turn as the code change.
- Input: upload from device + live camera capture
- Recognition model: user's own Google key via google-genai — `gemini-flash-latest` (was Gemini 3.1 Pro). AI_PROVIDER=google; revert with AI_PROVIDER=emergent. See CHANGELOG 2026-07-24.
- Sprite generation: `gemini-3.1-flash-lite-image` (Nano Banana Lite) on user's own key (was Nano Banana on Emergent key).
- History gallery: yes
- Style: modern clean HD cell-shaded
- Access model (2026-07-24): NO login wall. All visitors land on /home and browse as anonymous guests (no DB row/cookie); Login/Register live in the account menu. See CHANGELOG.
- Privacy (2026-07-25): Settings "Privacy" section groups profile visibility, home-area-on-profile, and default location accuracy. Profile visibility = Public/Private (private = only owner + admins see the profile page; others get a minimal "private" card; content still shows in feed/leaderboard). Home area on public profile is opt-in (off by default), coordinates never exposed.
- Auth/email (2026-07-25): Email registration is HARD-GATED (Resend magic link; fixes SEC-001). Google logins auto-verified. Self-service password reset + in-app Change password. Welcome email on verify/new-Google. Branded email header + Privacy/one-click-Unsubscribe footer links. Admin forwarding (support/bug/DMCA/reports → info@pixelgarage.net) + opt-in daily/weekly digests with "Send test digest". Default Reply-To → dev@pixelgarage.net. Security hardening 2026-07-24(d): CSRF double-submit + hashed session tokens + support rate-limit + SSRF guard. Deploy env needs RESEND_API_KEY, RESEND_FROM, ADMIN_INBOX, REPLY_TO=dev@pixelgarage.net, APP_URL=https://pixelgarage.net. See CHANGELOG.

## Architecture
- Backend: FastAPI (`/app/backend/server.py`), MongoDB (`car_records`), emergentintegrations (LlmChat) with EMERGENT_LLM_KEY.
- Frontend: React + Tailwind + sonner + lucide-react + react-webcam. Retro-futuristic neon terminal aesthetic (Unbounded + JetBrains Mono).
- Images stored as base64 data URLs in MongoDB.
- Sprite background removal: **neural segmentation** via `rembg` (`birefnet-general-lite`), NOT colour chroma-keying. Colour-agnostic, works for all vehicle colours (see CHANGELOG 2026-06).
- Security posture (2026-06, agent+self-tested): guest-capped paid AI (`vehicle-info` guest_locked), reservation-first free-scan quota (race-safe), bounded/validated image ingestion (`services/images.py`), admin `$regex` escaping, per-IP registration throttle (`register_attempts`, `REGISTER_MAX_PER_IP`/`REGISTER_WINDOW_MIN`), login-lockout keyed on the true client IP via `TRUSTED_PROXY_HOPS=3` (Emergent ingress XFF has 3 trusted hops; real client = 3rd from right), profile-picture allowlist, storage SSRF guard. See CHANGELOG 2026-06.

- Holiday theming: `backend/holidays.py` registry (16 holidays incl. April Fools, activation windows, `active_holiday`, `GET /api/holidays/active`, `PG_HOLIDAY_OVERRIDE` env hook). Themes auto-apply during windows (not permanent); Founder sees all year-round. See CHANGELOG 2026-06.
- Seasonal engagement (CHANGELOG 2026-07-21): **Holiday Hunts** (multi-step scan challenges per window, `GET /api/hunts/active`, `hunts.py`/`services/hunts.py`, badge `holiday_hunter`), **Seasonal Leaderboards** (window-scoped board, `GET /api/community/seasonal-leaderboard`, ephemeral), **Vehicle of the Week** (deterministic weekly spotlight incl. fuzzy Kei/Classic categories, `spotlights.py`/`services/spotlights.py`, `GET /api/spotlight/active`, badge `spotlight_spotter`). All hook the single collect-evaluation site in `routes/garage.py`; XP terms in `services/leveling.py:compute_xp`.

## API
- POST /api/recognize {image_base64} -> car record (make/model/year/color/body_type/confidence/description/original_image/sprite_image)
- GET /api/history -> list (desc by created_at)
- GET /api/history/{id}, DELETE /api/history/{id}

## Implemented (2026-07-14)
- Car recognition via Gemini vision (structured JSON parse)
- Cell-shaded HD pixel sprite generation via Nano Banana using full-res source photo as reference
- Server-side downscale (512px/q70) of the recognition input to cut LLM cost
- Upload + live camera capture with HUD viewfinder
- Processing overlay, result view, download sprite
- Verified end-to-end (testing agent: 100% backend, 100% frontend)

## Implemented — Gamification + Auth (2026-07-14)
- Unified session-token auth (httpOnly, secure, samesite=none): email/password (bcrypt) + Emergent Google OAuth
- Brute-force lockout keyed by X-Forwarded-For client IP + email (fixed multi-pod fragmentation)
- User profiles; all scans tied to user_id (each user has their own garage/badges)
- 11 badges (scan-count tiers, unique models, brand loyalist, exotic/German/JDM/EV) computed in badges.py
- Pages: Auth (login/register + Google), Scan, Garage (bento grid, hover swap, delete), Profile (stats dashboard + badge vault)
- Endpoints: /api/auth/*, /api/recognize -> {record,new_badges}, /api/garage*, /api/profile, /api/badges
- Seeded demo account: demo@pixelgarage.app / Demo1234!
- Verified: 28/29 backend, all frontend non-scan flows; lockout fix confirmed (429 after 5). Scan happy-path verified via curl (credits-gated for automated retest).

## Backlog
- (Cleared 2026-07-24 post-production-launch — no pending items.)

## Next Tasks
- (Cleared 2026-07-24 post-production-launch — no pending items.)

## Implemented — Cozy Retro Redesign + Theming (2026-07-15)
- Full UI overhaul to a "Cozy Retro Game" aesthetic (Fredoka + Nunito + VT323, warm palette, tactile chunky buttons/cards, rounded corners).
- Light ("Sunny Day") + Dark ("Campfire") themes via HSL tokens in index.css (:root / .dark); header theme-toggle persists to localStorage (pg-theme) and toggles html.dark.
- Restyled every page/component; Leaflet map re-themed per mode. Sprite rendering left UNCHANGED per user (no pixelation filter, clean HD).
- Verified: 100% frontend (theme toggle + persistence + both-theme rendering + full regression).

## Implemented — Control Bar Layout Parity (2026-07-16)
- Unified control bar (CategoryToggle → Search → Filter&Sort) on Feed & Garage: horizontal on desktop (sm:flex-row), stacked vertically on mobile (flex-col) so nothing compresses.
- Moved Feed control bar BELOW the intro paragraph to match Garage layout (was in header row next to title).
- Verified (testing agent iter24): backend 49/49 pass; frontend geometry pixel-identical between Feed/Garage on both breakpoints; category toggle swap + routes search work.

## Next Tasks (as of 2026-07-16)
- (Cleared 2026-07-24 post-production-launch — no pending items.)

## Implemented — Card Behavior Overhaul (2026-07-16)
- Garage vehicle cards: always show scan date+time (was location-gated); color removed from meta (now vehicle_type · year).
- Feed vehicle cards: meta now shows vehicle_type · year (color removed).
- Route cards (Feed, Garage, everywhere): no longer flip — whole card navigates to /routes/{id}. Front shows minimap, name, distance/duration, date, weather. Feed route cards add "Driven by" + avatar; Garage omits it.
- Route minimap (RoutePreview) now renders a real OpenStreetMap tile underlay (react-leaflet, non-interactive) with orange polyline + green/red endpoints, everywhere incl. Map page popup.
- Verified (testing agent iter25): frontend 100%, all 6 items confirmed, no bugs.
- Cleanup note: RouteFlipCard.jsx no longer flips — rename to RouteCard.jsx in a future pass.

## Implemented — Route Animations & Card Polish (2026-07-16)
- Route minimaps now animate a "trace" line-draw (stroke-dashoffset transition on the polyline) when the map settles; respects reduced-motion.
- Renamed RouteFlipCard.jsx -> RouteCard.jsx (no longer flips); updated RoutesGrid import; old file deleted.
- Removed the broken "View route" button from route cards — whole card navigates to /routes/{id}.
- Garage vehicle card layout stability: Owned pill moved onto the sprite image (bottom-left) so date/time + type·year never shift between owned/non-owned (verified 0px diff).
- Fixed CRITICAL regression: RouteDetailPage.jsx used formatTemp without importing it (crashed detail page for routes with weather) — import added.
- Verified (testing agent iter26 + main-agent screenshot): all items pass; route detail page renders.

## Implemented — Card Layout & Route Actions (2026-07-16)
- Garage vehicle card: Owned pill restored to the meta area (top-right, next to make/model); scan date/time + location moved to the bottom-right corner of the card frame (absolute) so they never shift when the Owned pill appears.
- Route detail page: added "Navigate" (confirm -> opens Google Maps directions to the route start point in the user's maps app) and "GPX" (confirm -> downloads a GPX file of the route path) buttons alongside Share/Delete.
- Self-verified: GPX downloads (coastal_cruise.gpx), Navigate opens maps URL with destination=start lat,lng.

## Implemented — Route Detail Navigation & Cleanup (2026-07-16)
- Route cards now pass an origin via nav state; RouteDetailPage "Back to Routes" (and post-delete redirect) returns to the Routes tab of the Feed or Garage depending on where the user came from (Map popup defaults to Feed routes). Falls back to owner=>Garage / else=>Feed for direct/shared links.
- Feed & Garage read ?tab=routes query param to open the Routes tab directly.
- Removed the 4 stat cards (Distance/Duration/Driven/Weather) from the route detail page (redundant with the route card); dropped the now-unused Stat component + imports.
- Self-verified: back hrefs /feed?tab=routes and /garage?tab=routes resolve correctly, routes tab active on return; detail page shows no stat row.

## Implemented — Garage Toggle Counts (2026-07-16)
- Moved the count bubble from beside the "My Garage" header into the CategoryToggle, next to each category (Vehicles + Routes).
- CategoryToggle now accepts an optional `counts={{vehicles, routes}}` prop; GaragePage passes vehicle grandTotal + route count. Feed toggle unchanged (no counts).
- Added backend GET /api/routes/count (user's route count); declared before /routes/{id}.
- Verified: bubbles show Vehicles=11 / Routes=1 for demo account; endpoint returns {count:1}.

## Implemented — Profile Stats & Feed Counts (2026-07-16)
- Feed toggle now shows community counts next to each category (Vehicles total + public Routes total). Added GET /api/routes/feed/count.
- Profile page: added 3 stat tiles — Vehicle Types (distinct vehicle_type), Routes Logged, Distance Driven (formatDistance, respects km/mi). /api/profile stats extended with vehicle_types, routes_logged, distance_km.
- Public profile: added "N logged" chip beside "N collected". /api/users/{id}/public now returns routes_logged.
- Verified: profile stats {vehicle_types:2, routes_logged:1, distance_km:2.67}; feed toggle Vehicles 20/Routes 1; public chip "1 logged".

## Implemented — Feed Card Flip Hint (2026-07-16)
- Removed the "flip" word + RotateCw icon from feed vehicle cards.
- Added a subtle one-time 3D tilt hint (keyframe animate-hint-tilt) on the FIRST feed card when the user first opens the page (gated by sessionStorage 'pg-feed-hint'; respects reduce-motion via global rule). Cards still flip on click.
- Verified: 0 flip spans, no "flip" text, animate-hint-tilt applied to first card.

## Implemented — Click Hints on Garage & Route Cards (2026-07-16)
- Added a flat perspective-based tilt keyframe (animate-hint-tilt-flat) for non-3D cards.
- Garage vehicle cards: one-time subtle tilt on the first card (sessionStorage 'pg-garage-hint').
- Route cards (Feed + Garage): one-time subtle tilt on the first card, gated per-context ('pg-feed-routes-hint' / 'pg-garage-routes-hint'). Tilt clears on click. Respects reduce-motion.
- Verified: exactly 1 hinted card in each of Garage-vehicles, Garage-routes, Feed-routes.

## Implemented — Map Card Navigation & Route Weather (2026-07-16)
- Map ScanPopup: clicking the scan image/title now navigates to Garage (own scan → /garage?focus=id) or Feed (others → /feed?focus=id). Driver name/avatar still opens public profile (unchanged).
- Feed & Garage read ?focus=id: scroll the matching card into view + pulse a highlight ring (card-focus-highlight); best-effort if the card is on the loaded page.
- Map RoutePopup: added weather line (temp + label). /api/map/routes now returns weather. Route popup click behavior unchanged.
- Verified: route popup shows "17°C · Clear sky"; scan click routes to feed/garage; garage focus highlights the card (1 ring).

## Implemented — Guaranteed Focus + Route Popup Click (2026-07-16)
- Feed/Garage ?focus=id now ALWAYS resolves: if the card isn't on the loaded page, it fetches the single record (feed: /public/scan/{id}, garage: /garage/{id}) and prepends it, then scrolls to + highlights it (once per focusId via ref).
- Map RoutePopup: entire card + minimap is now clickable to open the route info page (/routes/{id}); driver name/avatar uses stopPropagation to open the public profile instead.
- Verified: feed focus fetch-prepend shows the card + highlight (1); clicking route popup card navigates to /routes/{id}.

## Implemented — "View on Map" Round-Trip (2026-07-16)
- Located vehicles: Feed card back-face minimap already links to /map?lat&lng&id (auto-opens scan popup). Added a "View on map" button to the Garage VehicleInfoOverlay for located vehicles (lat/lng present).
- Routes (public only): added a map-pin "View on map" button on route cards (Feed + Garage) and a "Map" button on the route detail page → /map?lat&lng&rid={id}.
- MapPage: added route marker refs + ?rid auto-open so the route popup opens on arrival.
- Verified: route card → map auto-opens route popup; garage overlay shows view-map for located vehicles.

## Implemented — Map flyTo Animation (2026-07-16)
- MapPage now starts wider (zoom 6) when focusing and uses a FlyToFocus component (Leaflet map.flyTo, 1.5s) to smoothly zoom into the focused scan (zoom 15) or route (zoom 14) when arriving from a "View on map" link. Popup still auto-opens.
- Verified: /map?lat&lng&rid flies into the route and opens its popup, no errors.

## Implemented — Community Pulse + Leaderboards (2026-07-16)
- Renamed the Feed page to "Community" (nav + H1; route still /feed).
- Added a "Community Pulse" section at the TOP of the Community page with 10 dynamic global stats: trending brand (7d), top style, most-collected model, sprites minted, distance driven, rarest find, places, new this week, longest route, drivers.
- Added 4 leaderboards (top 10, everyone): Collectors, Explorers (distance), Most Diverse (unique makes), Badges — tabbed; whole row clickable → public profile.
- Backend: GET /api/community/stats + GET /api/community/leaderboards (aggregations on car_records/routes/users, 7-day window). Tests at /app/backend/tests/test_community.py.
- Verified: testing agent iter27 — backend 14/14, frontend all pass, no bugs.
- Known: /community/stats runs ~8 sequential aggregations (could $facet + cache later); rarest find is randomized per load by design; badges board sorts in Python (fine at current scale).

## Implemented — Leaderboard "You" + Vehicle↔Route Linking (2026-07-16)
- Community leaderboards now highlight the logged-in user's own row with a "(You)" marker; if outside the top 10, a dashed "You" row (lb-me-{tab}) shows their rank+value. Backend /api/community/leaderboards returns a `me` object {rank,value|null} per board (computed from full sorted lists).
- Vehicle↔Route two-way link: Garage vehicle overlay shows a "Drove this/these route(s)" section (GET /api/routes/for-vehicle/{id}); each item → route detail. Route detail "Driven in" vehicle is now a button → /garage?focus={vehicle.id}.
- Seed enrichment: attached demo's Coastal Cruise route to the Porsche 911 GT3 RS for demoable data.
- Verified: testing agent iter28 — backend 9/9, frontend 100%, no bugs. New tests: /app/backend/tests/test_leaderboards_me_and_vehicle_routes.py.
- Deferred nits (from review): cache leaderboards at scale; project route payload smaller; toast when focus vehicle no longer in garage.

## Copy Audit Fixes (2026-07-16)
- Map page H1 "Scan Map" → "Map"; removed the scan-only count chip (page shows scans + routes).
- Routes page intro "the Feed" → "the Community feed"; map scan tooltip "View in the feed" → "View in Community".
- Community page: added "Latest catches" subheading between the Pulse/Leaderboards panel and the live feed; intro now says "sprites and routes".
- Garage intro now mentions the Routes tab.
- Nav label "Route" → "Record".
- Verified via screenshot + text checks.


## Implemented — 100+ Badge System Expansion (2026-07-16)
- Rewrote /app/backend/badges.py into a 103-badge catalogue: scan milestones (1→500), per-vehicle-type tiers (car/motorcycle/truck/boat/other/airplane/helicopter/train/bus/van/tractor), collection diversity (unique models/makes/types), marque groups (exotic/German/JDM/EV/American/Italian/British/French/Korean/Swedish + brand loyalty), routes logged, total & single-route distance, route source (live/manual/gpx), vehicle attachment, weather (rain/snow/clear), location/places, streaks, time-of-day, color rainbow, ownership, seasonal, and 3 secret badges. New "diamond" tier added.
- evaluate_badges(records, routes) now takes both scans AND routes.
- NEW shared helper services/gamification.py `apply_badges(user)`: fetches FULL record fields (make, model, vehicle_type, color, owned, lat, lng, created_at) + user routes, recomputes, persists earned_badges, returns (earned, new_badges). Wired into 4 sites: garage collect, garage delete, route create (appends new_badges to response), route delete. Previously only make/model/vehicle_type were passed and routes were never passed, so most badges never unlocked.
- Frontend BadgeCard.jsx: icon map expanded to all ~52 lucide icons used; added diamond tier color (#8b7fe8). BadgeVault renders all 103 in a scrollable grid.
- Verified: testing agent iter29 — backend 13/13, no issues; frontend smoke screenshot confirms 103 cards render with correct icons + diamond tier. Tests: /app/backend/tests/test_badge_expansion.py.
- Deferred nits (non-blocking): weather label mapping drops Thunderstorm/Mist/Haze into 'other'; holiday/new-year badges don't check year; collect ignores updated `owned` on idempotent re-collect; wrap route-create recompute in try/except for durability.

## Badge Unlock Celebration + Recently Unlocked (2026-07-16)
- Shared `announceBadges(new_badges)` in lib/badges.js: confetti burst (canvas-confetti, honors reduce-motion) + sonner toast. Wired into scan/collect flow (ScanPage) AND route-create flow (RouteSaveDialog, which now consumes new_badges from POST /api/routes).
- Badge Vault: new "Recently unlocked" highlight section at the top showing freshly-earned badges (captured from localStorage before clearing) with a pulsing tier-colored glow (`.badge-glow`) + "NEW" corner tag. Deduped: glow/NEW only in the top section, main grid renders normally.
- ProfilePage captures recentIds into state on vault open (before clearNewBadgeIds) and passes to BadgeVault.
- Verified e2e via browser: route save fires confetti + "3 badges unlocked!" toast; opening vault shows Recently unlocked section with exactly the new badges glowing; hidden when no new badges.

## Multi-Theme System — 5 Light + 5 Dark (2026-07-16)
- Extended theming from binary light/dark to 10 named palettes selected via `html[data-theme]` (the `.dark` class is still toggled per theme mode so body texture + Leaflet tile inversion keep working).
- Themes registry: `frontend/src/lib/themes.js` (id, label, mode, swatch). Light: sunny(default), mint, coastal, blossom, paper. Dark: midnight(default), deepsea, terminal, campfire, crimson.
- CSS: sunny=`:root`, midnight=`.dark`; the other 8 defined as `html[data-theme="id"]` blocks (higher specificity, full var set) in index.css.
- ThemeContext rewritten: stores a theme id, normalizes legacy "light"/"dark", sets data-theme + toggles .dark. Applies instantly (live preview). Persisted to localStorage + account (`PUT /api/settings`).
- Settings UI: new `ThemePicker.jsx` — swatch grid grouped Light/Dark with color previews + active checkmark (testids: theme-picker, theme-option-{id}, theme-active-{id}).
- Backend: SettingsUpdate.theme Literal expanded to the 10 ids (+ legacy light/dark).
- Verified e2e: picker shows 10 options; selecting Deep Sea → data-theme=deepsea + .dark; Blossom → data-theme=blossom (light); whole UI recolors live. Demo account reset to sunny.

## Follow-System (Auto) Theme (2026-07-16)
- Added a "Follow system" toggle to the Appearance settings. When on, the app auto-switches between the user's chosen Light theme and Dark theme based on the OS `prefers-color-scheme`, updating live via a matchMedia listener.
- ThemeContext now tracks: auto (bool), lightTheme + darkTheme slots (per-mode picks), manual (last click), systemDark (live). Resolved theme = auto ? (systemDark?darkTheme:lightTheme) : manual. All persisted to localStorage (pg-theme, pg-theme-light, pg-theme-dark, pg-theme-auto) + account.
- Picking any theme updates its light/dark slot; in auto mode both chosen palettes show a checkmark in the picker.
- Backend SettingsUpdate: added autoTheme(bool), lightTheme, darkTheme literals; hydrated on login via ThemeContext.hydrate().
- Verified e2e: auto ON + emulate system light → Mint Breeze (light); emulate system dark → Deep Sea (dark), live switch. Demo account reset to defaults.

## Notes Placement + Route Notes (2026-07-16)
- Vehicle info overlay: moved the "My Notes" editor to the BOTTOM of the page (now renders after Garage Lore and the vehicle's routes list).
- Route detail page: the route's description now shows as a "Notes" section BELOW the map and ABOVE the vehicle/driver row (previously a small paragraph above the map).
  - Owner: editable textarea + Save (PUT /api/routes/{id}/notes, max 500) — mirrors vehicle notes UX. Updates route.description in place.
  - Non-owner (e.g. viewed from Community): read-only card, only shown when a description exists.
- Backend: added PUT /api/routes/{route_id}/notes (owner-only) storing to `description`; reuses NotesUpdate schema.
- Editability is owner-based (isOwner), which cleanly maps to "editable from garage / read-only from community".
- Verified: curl (persist), owner screenshot (editable), non-owner screenshot (read-only), vehicle notes at bottom.

## Route Vibe Tags + Save-Dialog Mobile Fix (2026-07-16)
- Added preset "vibe" tags for routes (Scenic/Twisty/Coastal/City/Highway/Off-road/Sunset/Chill/Traffic/Epic), max 5. Shared: lib/routeTags.js + components/RouteTags.jsx (RouteTagChips read-only, RouteTagSelector editable).
- Set at route creation (RouteSaveDialog), editable by owner on RouteDetailPage (saved with notes via PUT /routes/{id}/notes {notes,tags}), read-only chips for non-owners. Displayed on RouteCard.
- Filterable by vibe in Community feed AND Garage routes (FilterSortMenu 'Vibe' section -> RoutesGrid `tag` prop -> &tag= query). Backend GET /routes and /routes/feed accept `tag`; invalid tags sanitized server-side (ALLOWED_TAGS).
- Fixed reported mobile bug: Save Route dialog Date/Vehicle grid now `grid-cols-1 sm:grid-cols-2` (stacks on mobile, no overlap).
- Verified: backend via curl (persist/sanitize/filter); testing agent iteration_30 = 7/7 frontend flows pass, no bugs. Demo test route cleaned up.

## Trending Vibes + Theme-Aware Route Pins (2026-07-16)
- Community Pulse: added "Trending vibes this week" clickable chip row (backend /community/stats now returns trending_vibes = top 5 route tags this week, falls back to all-time). Clicking a chip switches the feed to Routes tab filtered by that vibe and scrolls to it (CommunityPanel onVibeClick -> FeedPage handler; routeTag also inits from ?vibe URL param).
- Map route pins were hardcoded #2f9e8f (teal) — identical/similar to scan pins (primary) in teal/cyan themes. Added a contrasting `--route-pin` CSS var to ALL 10 themes (hue chosen ~complementary to each theme's primary); .map-pin.route + the Map legend Route dot now use it. Neutralized hardcoded "Coral dots / teal squares" copy.
- NOTE/learning: parallel search_replace on the SAME file dropped 3 edits silently — re-added coastal/deepsea/terminal route-pin vars sequentially. Avoid parallel edits to one file.
- Verified: /community/stats returns trending_vibes; screenshots show chip row + click-to-filter working; deepsea theme map shows scan=cyan rgb(43,189,238) vs route=orange rgb(244,154,52), clearly distinct. Demo theme reset to sunny.

## Demo / Guest Mode (2026-07-16)
- "Explore the demo" button on /login (data-testid=demo-mode-btn) -> POST /api/auth/demo creates an isolated throwaway guest (is_guest=true), pre-seeded by cloning ~8 cars + up to 3 routes from the demo account (no AI calls; notes stripped). Sets session cookie.
- READ-ONLY: server.py `demo_readonly` middleware blocks all guest POST/PUT/DELETE/PATCH (except /api/auth/*) with 403 {code:"demo_readonly"}. Frontend: hides garage delete buttons, scan capture (scan-guest-gate), vehicle/route notes editors + route delete; api.js interceptor nudges on 403; settings persist skipped for guests (apply locally).
- Persistent DemoBanner (in sticky header) with "Create free account" -> sets localStorage pg-signup-intent + logout -> AuthPage opens Register mode (fixed the initial-mode useState sync bug via intent flag + useEffect).
- Community isolation: guest data (guest=true flag + is_guest users) excluded from feed/map/routes-feed/stats/leaderboards/drivers-count. _cleanup_guests prunes guest accounts+data >24h on each demo login.
- Backend schema/user: public_user now returns is_guest.
- Verified: testing agent iteration_31 backend 18/18 pass; frontend 6/7 initially (signup-tab bug) -> FIXED + re-verified via screenshot (lands on Register). Credentials in test_credentials.md.

## Code-Quality Patch Verification + Test Hygiene (2026-06 fork)
- Verified (testing agent iter32) that the previous session's sweeping code-quality find-and-replace edits caused ZERO regressions: React keys now use IDs/labels (VehicleInfoOverlay/ProcessingOverlay/DemoTour), catch blocks log, Python `is`->`==`, test secrets via os.getenv. Backend core suites 54/54, frontend 100% (9/9 flows), demo-signup upgrade-path fix from iter31 re-confirmed.
- Fixed 6 STALE badge-count test assertions (hardcoded 11/12, catalogue is now 103) -> now `>= 12`/`>= 11`: test_owned_feature, test_routes_feature, test_search_feature, test_suggest_feature, test_vehicle_types, test_profile_load. Also de-flaked test_suggest_feature TestFeedSuggest.test_case_insensitive (compare as sets). All 99->100 targeted tests pass.
- Known-remaining pre-existing flakes (NOT regressions): test_monetization TestScanLimit assumes seeded scans_used (20/25) that its fixture doesn't create.
- Refactor risk note: evaluate_badges (206 lines) is high cyclomatic complexity but LOW refactor risk — it's a flat sequence of independent `if threshold: earned.add()` blocks, no shared state, well covered by test_badge_expansion.py. React hook-dep warnings are intentional (eslint-disable comments) to avoid re-fetch loops; "fixing" them is MEDIUM-HIGH risk of infinite render loops.

## Traits Filtering + Trending Traits + 3 Fixes (2026-06 fork)
- **Traits filter** in Garage and Community feed (mirrors Livery filter): backend `GET /api/garage?trait=` + `/api/garage/trait-counts`, `GET /api/feed?trait=` + `/api/feed/trait-counts` (`all` / `__any__` / specific id; counts return `{total=distinct vehicles, counts=per-trait}`). GaragePage + FeedPage each add a "Traits" filter section (shown only when traited vehicles exist); "Any trait" chip count uses distinct `data.total`.
- **Trending Traits** in Community Pulse: `community_stats` returns `trending_traits` (top 5, week→all-time fallback); CommunityPanel renders `trending-traits` chips (`trending-trait-{id}`) that switch the feed to Vehicles + apply the trait filter on click (`handleTraitClick`).
- **Fix 1 — de-duplicated trait lists** (vehicleTraits.js): removed near-duplicate pairs (truck no longer had work-worn+weathered; tractor no longer had vintage+classic / work-worn+rusty / restored+pristine; van/bus/boat/airplane/helicopter/default tidied). Every type still has exactly 10 unique options; added labels shuttle/houseboat/seaplane/tour/row-crop/orchard/rugged/sporty.
- **Fix 2 — Community card trait pills** moved off the image into the card FRAME's bottom-right content area (`feed-traits-{id}`, up to 3, `self-end justify-end`).
- **Fix 3 — back-of-card description** clamped with `line-clamp-3` so long descriptions no longer overflow the card on mobile vertical.

## Community Card Back Overflow — Hard Fix (2026-06 fork)
- The FeedPage `FeedCard` back-face description (narrow `w-2/5` column of a fixed-height `h-72` card) still bled ~41px past the card on 390x844 because it relied purely on char-count shortening. Fixed with three layers: (1) lowered `shortenToSentences` budget 170→150 chars keeping whole-sentence cuts; (2) left column now `min-h-0`; (3) description wrapped in a `relative min-h-0 flex-1 overflow-hidden` box with the `<p>` hard-clamped via `[display:-webkit-box] [-webkit-line-clamp:6] [-webkit-box-orient:vertical] overflow-hidden` plus a bottom `from-card` fade gradient. Strict fit wins (user chose option a): clips with fade/ellipsis even mid-sentence if one sentence alone can't fit.
- Verified via screenshot at 390x844 (demo@pixelgarage.app): description ends ~y505, card bottom y566 → ~60px clearance, no overflow.

## Read-More Affordance on Card Back (2026-06 fork)
- Added a subtle "more" link (bottom-right of the clamped description, over the fade) on the Community `FeedCard` back-face. Only shows when the description is actually truncated (measured via `descRef.scrollHeight - clientHeight` after flip). Tapping it (stopPropagation, so the card doesn't flip back) opens a shadcn `Dialog` with the vehicle title + full description (scrollable, `max-h-[60vh]`). testids: `feed-readmore-{id}`, `feed-desc-dialog-{id}`.
- Verified via screenshot at 390x844: "more" appears on clamped cards, dialog opens with full text, card stays flipped.

## Community Pulse — Replaced Duplicate Rarest Tile (2026-06 fork)
- The "Rarest Find" Pulse tile duplicated the "Rarest finds" spotlight section below it. Replaced the tile with a new "Top Color" stat (most-spotted vehicle color across the community, e.g. "Black · 15 spotted"). Backend `community_stats` now also returns `top_color {label,count}` (excludes unknown/n-a/null); `rarest` field kept in the payload so existing tests pass. Frontend tile `stat-rarest` → `stat-top-color` (Palette icon).
- Verified: /community/stats returns top_color; screenshot shows Top Color tile in Pulse + Rarest finds spotlight still present (no duplication).
- Verified: testing agent iter37 — backend pytest 45/45 (serial), frontend 100% (all filters, trending chips, pill relocation confirmed below image, mobile clamp confirmed at 390x844). Testing agent fixed a missing `traitEntries`/`traitTotal` derivation in GaragePage (kept + improved to use distinct total). Seeded traits kept on 2 demo vehicles as showcase.

## Vehicle "Traits" + Brand Spotters Leaderboard (2026-06 fork)
- **Traits** (new vehicle tagging feature, complements Routes' "Vibes"): user-selectable character pills, 10 per vehicle type (car/motorcycle/truck/van/bus/boat/airplane/helicopter/tractor/train/bicycle + default fallback) defined in `frontend/src/lib/vehicleTraits.js` (`traitsForType`, `traitLabel`, MAX 5). Component `VehicleTraits.jsx` (VehicleTraitChips + VehicleTraitSelector).
  - Selection appears on the **scan-results page** above the notes textarea (ResultView, real users only), passed into `POST /garage/{id}/collect` as `{owned, notes, traits}`.
  - Displayed in the **bottom-right corner of Community feed card image frames** (`feed-traits-{id}`, up to 3 pills).
  - On the **Garage vehicle info overlay**, below the spec tiles / above the description (`info-traits`) — owner-editable (VehicleTraitSelector + "Save traits" → `PUT /garage/{id}/notes {traits}`), read-only chips for guests.
  - Backend: `CarRecord.traits`, `NotesUpdate.traits`, `CollectRequest.traits`; `_clean_traits()` (kebab-case regex, dedupe case-insensitive, cap 5, drop invalid). `update_notes` now updates notes and traits **independently** (traits-only save preserves notes and vice versa).
- **Brand Spotters leaderboard**: new `spotters` board in `GET /api/community/leaderboards` (ranks users by count of liveried vehicles). New "Brand Spotters" tab in CommunityPanel (between Most Diverse and Badges), unit "liveries"/"livery".
- Verified: testing agent iter36 — backend 7/7 (`tests/test_traits_spotters.py`), frontend 100%. Fixed during review: added missing `traitDraft`/`savingTraits` useState in VehicleInfoOverlay; fixed "1 liverie" → "1 livery" pluralization (explicit `singular` field). Kept plausible traits seeded on 2 demo records as a live showcase; removed the fake FedEx livery.

## Livery Filter/Badges + Scan-Result Notes (2026-06 fork)
- **Garage Livery filter**: `GET /api/garage` accepts `livery` param (`all` = off, `__any__` = any liveried, or an exact livery name); new `GET /api/garage/livery-counts` (respects search). GaragePage adds a "Livery" filter section (Sticker icons) listing collected liveries with counts, ANDs with the vehicle-type filter, and feeds the active-count badge. Section only shows when the user has liveried vehicles.
- **Livery badges** (catalogue now 107): `livery_1` "Spotter's Eye" (1 liveried), `livery_5` "Brand Spotter" (5), `livery_10` "Livery Hunter" (10), `livery_distinct_5` "Brand Bonanza" (5 different liveries). Added `_livery_badges()` in badges.py + `livery` to `_REC_FIELDS` in gamification.py.
- **Scan-result notes**: ResultView has a `scan-notes-input` textarea (real users only, gated `!unknown && !demo`); ScanPage holds `notes` state and passes `{owned, notes}` to `POST /garage/{id}/collect`. `collect_record` writes notes only when provided (trims whitespace→null, preserves existing note when omitted). Notes then appear in the vehicle info overlay's notes field.
- Verified: testing agent iter35 — backend 100% (badge suite 13/13, livery filter/counts, collect-notes save/clear/preserve), frontend 100% (livery filter UI, badge vault 107, notes wiring by code inspection). Temp seed liveries reverted afterward. NOTE: livery only appears once real liveried vehicles are scanned (demo garage has none by default).

## Vehicle Color + Livery Recognition (2026-06 fork)
- Re-added vehicle COLOR to cards, positioned next to the vehicle YEAR in the meta line: Garage card (Gallery.jsx, `gallery-color-{id}` appended to "type · year" as "· White/U-Haul"), Community/Feed card (FeedPage.jsx FRONT-face meta line, `feed-color-{id}`, now always visible without flipping). On the vehicle info overlay it shows to the right of the year line (`info-color` inside `info-year`). ResultView's "Color" stat also updated. [Updated: moved from next-to-date to next-to-year per user request.]
- NEW: AI now recognizes a distinct LIVERY (branded wrap/service scheme — U-Haul, FedEx, Police, Taxi, racing livery, etc.; empty when ordinary factory paint). Added `livery` to the recognize_car prompt (services/ai.py), `CarRecord.livery` (schemas.py), wired through scan.py + demo_recognize. Displayed next to color separated by "/" (e.g. "White/U-Haul") via shared `formatColorLivery(item)` in lib/mapUtils.js (drops empty/unknown/n-a/none/null values, joins with "/").
- Verified: testing agent iter34 — backend returns livery in /garage + /feed; all 3 UI locations render "White/U-Haul" for a seeded record; color-only records show just the color (no stray slash); unknown-color records omit the chip. Applied hardening (reject literal "null"). Temp test seed cleaned up.
- Livery baked into SPRITE (services/ai.py generate_sprite): when a livery is recognized, the sprite prompt instructs the model to reproduce that livery's recognizable color scheme/graphic style from the reference photo (and allows livery text, dropping the "No text" rule for that case only; non-livery vehicles keep "No text, no watermark"). NOTE/learning: an earlier wording that demanded "reproduce exact logos/lettering/decals" caused Gemini image model to REFUSE (returned no image → null sprite) on trademarked brands; softer "capture the look and colors, not exact logos" wording renders successfully AND the reference photo still drives faithful branding. Verified end-to-end with a real FedEx truck scan: recognized livery="FedEx", sprite rendered the full FedEx purple/orange scheme + logo. Added logging when the image model returns no image.

## Social Sprite Sharing (2026-06 fork)
- New feature: shareable public "share my sprite" card. Only the SPRITE is ever shareable — the original source photo is never exposed (per user constraint, promotes the app's unique pixel-art feature).
- Backend `routes/share.py`: `POST /api/garage/{id}/share` (owner-only, idempotent — mints a short `secrets.token_urlsafe(8)` share_id stored on the record; 400 if no sprite). Public (no-auth): `GET /api/share/{id}` (sprite-only JSON, no original_image, no owner_id), `GET /api/s/{id}/sprite.png` (raw sprite bytes for OG image), `GET /api/s/{id}` (crawler HTML with og:*/twitter:card tags + meta-refresh redirect to the React page). `_base_url` honors X-Forwarded-Proto/Host so OG URLs use the public https host.
- Frontend: public route `/s/:shareId` -> `SharePage.jsx` (sprite + make/model/year + branding + signup/login CTAs + download). `lib/share.js shareSprite()` mints link then uses navigator.share or clipboard+toast. Share buttons: `data-testid=share-sprite-btn` in ResultView (real users only) and `data-testid=info-share-btn` in VehicleInfoOverlay (gated by hasSprite && !isGuest). Guests are blocked (403 demo_readonly) and the button is hidden.
- Verified: testing agent iter33 — backend 11/11 (tests/test_share_feature.py), frontend 100%, guest gating confirmed, no original_image leak. Post-review: removed owner_id from public JSON + added x-forwarded-host support (both re-verified via curl).

## evaluate_badges Refactor (2026-06 fork)
- Split the 206-line monolithic `evaluate_badges` into 11 focused, testable helpers in badges.py: `_known_records`, `_scan_badges`, `_type_counts`, `_type_badges`, `_diversity_badges`, `_make_badges`, `_location_badges`, `_color_badges`, `_ownership_badges`, `_time_badges`, `_route_badges` (returns earned + weather cats), `_secret_badges`. Orchestrator `evaluate_badges` computes shared intermediates (type_counts, makes, wcats) once and composes helper results via set-union. Behavior 100% preserved.
- Verified: test_badge_expansion.py + test_vehicle_types.py 23/23 pass; demo profile still earns 18/103 badges end-to-end.

## Demo Welcome Tour + Demo Scan (2026-07-16)
- DemoTour.jsx: one-time 4-step welcome modal (Welcome -> Scan -> Community -> Map & Routes) shown to guests on first entry (localStorage pg-demo-tour-seen). Rendered in Layout. testids: demo-tour, demo-tour-next/back/skip.
- Demo scan (no AI): guests now use the real scan flow (CapturePanel -> processing -> ResultView) but on submit call GET /api/demo/recognize (read-only, allowed for guests) which returns a random pre-seeded sample vehicle (filtered to valid vehicle_type; fallback "Car"). ~1.6s simulated processing. ResultView gets `demo` prop: hides Collect/own-toggle, shows "Sign up to save this" (data-testid=demo-save-signup); Scan Again re-rolls; Download Sprite still works.
- Demo scan note (data-testid=demo-scan-note) above CapturePanel; LocationPicker hidden for guests.
- Signup nudges use localStorage pg-signup-intent + logout so AuthPage reliably opens Register mode.
- Verified via screenshots: tour appears + steps/closes; demo scan produces a full recognized result (Boeing 787 sprite) with no AI call; write controls hidden.

## Copyright Mitigations — Rights Consent + DMCA + Fan-Art Positioning (2026-06 fork)
- **Upload-rights consent** (`CapturePanel.jsx`): required checkbox — "I confirm I own or have the right to use this image, and I grant PixelGarage a license to generate, store, and display the resulting sprite." Gates the "Scan & Analyze" button (disabled until checked); acceptance remembered via localStorage `pg-upload-rights`. testids: `upload-rights-checkbox`, `upload-rights-label`.
- **Support page** (`pages/SupportPage.jsx`, route `/support`): contact email (dmca@pixelgarage.net), fan-art positioning note, and a full **DMCA takedown form** (name, email, copyrighted work, infringing URL, description, good-faith + accuracy checkboxes, electronic signature). Nav: rightmost in horizontal menu (`nav-support`) + bottom of mobile menu after Log out (`m-nav-support`).
- **Backend** (`routes/support.py`): `POST /api/support/dmca` — validates both agreements (400 if missing), stores in `dmca_requests`, emails submission to DMCA_CONTACT_EMAIL via **Resend** (async, non-blocking, graceful failure -> still stored). Added to `_GUEST_WRITE_ALLOW`. Config: RESEND_API_KEY, SENDER_EMAIL, DMCA_CONTACT_EMAIL. Dep: `resend`.
- **Fan-art positioning copy** on: scan-results sprite (`sprite-fanart-note`), Share page (`share-fanart-note`), Support page (`support-fanart-note`), global footer.
- Verified: DMCA stores + returns reference_id; 400 without agreements; Support page + nav render; upload checkbox gates scan button. WARNING EMAIL DELIVERY PENDING: Resend rejected sends because `pixelgarage.net` is not yet verified in Resend -> submissions stored but not emailed until domain verified at resend.com/domains.

## Admin Role + View, Nav Spacing, Support Split (2026-06 fork)
- **Admin RBAC**: added `is_admin` role. Bootstrap admin (BOOTSTRAP_ADMIN_EMAIL=darkeyedjunco510@icloud.com) is always admin via `user_is_admin` (email-check + startup persist); cannot be revoked. `user_is_pro` now returns true for admins (admin implies Pro without touching pro_until; revoking admin preserves genuine paid Pro). `require_admin` dependency in core/deps.py. `routes/admin.py`: GET `/admin/users?search=`, POST `/admin/users/grant|revoke` {email}, GET `/admin/dmca`, GET `/admin/contact`. Frontend `pages/AdminPage.jsx` (`/admin`, admin-only via Navigate guard) with Users/DMCA/Messages tabs, user search, grant/revoke buttons. Admin nav link shown only to admins (horizontal, before Support; mobile, above Support). Verified: grant/revoke + Pro follow, bootstrap revoke blocked (400), non-admin 403, UI grant→revoke toast.
- **Nav spacing fix** (item 2): horizontal nav labels now appear at `lg` (was `md`) → icon-only between md–lg so items no longer overflow/overlap the logo/app name on mid-width screens. Reduced item padding at md.
- **Support page split** (item 3): top = general **contact form** (name, email, category [Bug report/Feature request/General question/Other], subject, message) → POST `/api/support/contact` (stores `support_requests` + Resend email, graceful). Bottom = existing **DMCA** form. Backend `_deliver` helper shared by both. `/api/support/contact` added to guest allow-list. Verified: contact submit success + admin Messages tab lists it.
- NOTE: Resend email still pending domain verification (pixelgarage.net) — both DMCA + contact submissions stored, emails send once domain verified.

## Removed Resend + Admin Unread Badge (2026-06 fork)
- **Removed Resend integration entirely**: uninstalled `resend`, dropped RESEND_API_KEY/SENDER_EMAIL/DMCA_CONTACT_EMAIL from .env + config. `routes/support.py` now store-only (no email). DMCA + contact submissions feed the Admin panel inboxes only.
- **Email addresses listed on Support page** for people who prefer email: general contact = **info@pixelgarage.net** (intro + "Get in touch" section), DMCA = **dmca@pixelgarage.net** (DMCA section). testids: support-contact-email, contact-email-link, dmca-email-link.
- **Admin unread badge**: dmca/contact records get `read:false`; `GET /api/admin/counts` returns `{dmca,contact,total}` unread; the list endpoints mark items read on fetch. Layout shows a red count badge on the Admin nav item (horizontal `nav-admin-badge` + mobile `m-nav-admin-badge`), refetched on route change. Removed the old "emailed/stored only" badges from AdminPage.
- Verified: submissions store (no email errors in logs); counts 2→0 after viewing lists; nav badge shows "2".

## Admin Inbox Triage (2026-06 fork)
- DMCA + contact records now carry `read` and `archived` flags. Removed auto-mark-read-on-list-fetch (was clobbering re-flags).
- Backend `routes/admin.py`: `/admin/counts` now counts unread AND not-archived. `/admin/dmca` + `/admin/contact` accept `?archived=bool` (default false). New: `POST /admin/{dmca|contact}/update` {id, read?, archived?} (archiving auto-marks read), `POST /admin/{dmca|contact}/read-all`.
- Frontend AdminPage: per-item "Mark read/unread" + "Archive/Restore" buttons, Active/Archived filter toggle, "Mark all as read" button; unread items show a "New" badge + primary left border. Actions dispatch a `admin:refresh-counts` window event; Layout listens and live-updates the nav badge (verified 2→1 on archive).
- Verified end-to-end via curl (archive→count drop, read-all→0, re-flag unread→+1, restore) and UI screenshot.

## Current Backlog (2026-06 fork — AUTHORITATIVE, supersedes older backlog notes)
- (Cleared 2026-07-24 post-production-launch — no pending items. App is deployed to https://pixelgarage.net.)
- GUARDRAIL (keep): User DECLINED these — do NOT re-suggest: clickable Top Color tile, Garage read-more affordance, scan-results label consistency audit, admin "reply via email", vehicle wishlist/trading.

## Gamification review + roadmap (2026-06 fork)
- BUILT: Driver XP + Level system (deterministic, all activity feeds one ladder, level-up celebration + web push) and Badge progress bars (reveal in-progress badges with current/target). Verified iter83.
- Enhancement/roadmap ideas: (Cleared 2026-06 per user — do NOT maintain or proactively re-suggest a feature-enhancement list.)

## Feature Review + Roadmap picks (2026-06 fork)
- Did a full feature-surface review. User picked, in order: F) Web Push (DONE), C) Per-vehicle Rarity (DONE), G) Weekly community challenge (DONE). Then: Epic/Legendary scan-reveal confetti (DONE), 4 Rarity badges (DONE), and the one-way Follow/Following system + "Following" feed filter + new-follower notifications (DONE). All verified by testing agents iter81 + iter82. See CHANGELOG.
- Enhancement/roadmap ideas: (Cleared 2026-06 per user — do NOT maintain or proactively re-suggest a feature-enhancement list.)
- ESLint hook-dep warnings suppressed — build is warning-free.

## Community Reactions + Most Loved + LB Trim (2026-06 fork)
- **Reactions** on community vehicle & route cards: 3 line-art lucide icons — Heart (like), HandMetal (rock-on), Eye (eyes). SINGLE reaction per user per card (replace on switch, toggle off on same). Backend: `services/reactions.py` (summarize/toggle/attach), `POST /community/react {target_type,target_id,reaction}`, guests blocked (403). Feed (`/feed`) + routes feed (`/routes/feed`) now attach `reactions{heart,rock,eyes}` + `my_reaction`. Reactions in a footer pill bar (ReactionBar.jsx) — never over the vehicle image or route minimap; stops click propagation (no flip/nav). Route reactions only in community (showReactions=!mine). Demo mode users see a "Sign in to react" toast.
- **Most loved** Community Pulse section (`data-testid=top-hearts`, `GET /community/top-hearts?limit=6`): top 6 hearted items across BOTH vehicles (sprite) and routes (RoutePreview minimap), styled like Rarest Finds.
- **Leaderboards** trimmed to max 5 per board (server-side `ranked[:5]`).
- Verified: backend via curl (toggle/replace, top-hearts combines both, feeds attach); frontend via testing_agent iter39 — ALL acceptance criteria pass, zero issues (reactions on both card types, no overlap, no flip/nav, Most loved renders both kinds, boards capped at 5). Icons swapped from emoji to lucide line art per user request.

## Reactions polish (2026-06 fork)
- Reaction icons swapped emoji -> lucide line art (Heart / HandMetal / Eye) per user.
- Moved VEHICLE reactions ONTO the card (front-face footer, below a dashed divider), matching route cards. Bumped feed flip-card height h-72 -> h-80 to fit without clipping (verified desktop + mobile 390). Removed the old below-card bar.
- Added a "reaction burst" micro-animation: icon pops/rotates (`@keyframes react-pop`, `.animate-react-pop`) when a reaction toggles ON. Applied in ReactionBar via transient `pop` state.

## Spotlight Pills on Garage Cards + Vehicle Info (2026-06 fork)
- Vehicles that currently appear in community Rarest Finds get a "Rarest" (Gem) pill; those in Most Loved / Top Likes get a "Most loved" (Heart) pill. Both pills mimic a SELECTED reaction pill (border-primary, bg-primary/15, text-primary, filled icon). Component: `SpotlightPills.jsx`.
- Placement: Garage card footer lower-left, below vehicle type/year (Gallery.jsx). Vehicle info overlay immediately below the image, right-aligned (VehicleInfoOverlay.jsx).
- Backend: `GET /community/spotlight-flags?ids=a,b,c` -> {id:{rarest,top_liked}}, computed from the same top-6 Rarest Finds + top-6 Most Loved sets (helpers `_rarest_rows`, `_top_hearts_items` extracted). GaragePage batch-fetches flags for loaded vehicle ids (deduped via ref) and passes a `spotlight` map to Gallery + overlay.
- Verified: flags endpoint via curl (Audi=rarest+liked, Boeing=rarest, Panamera=none); pills render in both locations via screenshot.
- Pills are now TAPPABLE: clicking "Rarest"/"Most loved" navigates to `/feed?panel=rarest|loved`; CommunityPanel reads the param, smooth-scrolls to that section and flashes a primary ring (~2.4s). Verified via screenshot (garage pill -> feed Most Loved highlighted).

## Spotlight Entry Toast (2026-06 fork)
- When one of the user's OWN vehicles first enters community Rarest Finds or Most Loved, GaragePage shows a celebratory toast ("Your {make} {model} just entered the community's {Rarest Finds|Most Loved}!").
- Robust/pagination-safe via two localStorage sets per user: `pg-spotlight-known:{uid}` (vehicles ever seen — seeds silently on a vehicle's first encounter so no first-load spam) and `pg-spotlight-seen:{uid}` (currently-spotlighted id:type keys — removed when a car leaves so re-entry re-toasts). Only fires for loaded vehicles with data; capped at 3 toasts; skipped for guests/demo. Verified via screenshot.

## Daily Quests (2026-07-17)
- New gamification feature: each user gets 2 randomized daily quests per UTC day — 1 SCAN-based + 1 ROUTE-based — stable through the day (seeded by `user_id:date`) and non-repeating vs the previous day (`_pick` avoids yesterday's id).
- **Backend** `services/quests.py`: catalogue SCAN_QUESTS (20: any/type/color/marque/owned) + ROUTE_QUESTS (15: any/distance/tag/source/vehicle). `ensure_today` regenerates on a new day + persists `quest_state` on the user. `evaluate_quests(user, cat, obj)` marks matching quests done, `$inc total_quests_completed`, updates PRIVATE `quest_streak` (only when BOTH done same day; consecutive-day aware). No-op for guests.
- **Hooks**: `garage.py collect_record` → evaluate_quests('scan', doc); `trips.py create_route` → evaluate_quests('route', doc). Both return `completed_quests` in the response; quest badges flow through `apply_badges` (now reads fresh `total_quests_completed` from DB).
- **5 quest badges** in badges.py: quest_1/10/25/50/100 (bronze→diamond). `evaluate_badges` gained 3rd arg `quests_completed`; `_quest_badges` helper. BadgeCard icons added: Target, Crosshair.
- **Endpoints**: `GET /api/quests/today` {date, quests, total_completed, streak}; `GET /api/quests/leaderboard` (all-time). Also added a `quests` board + `me.quests` to `GET /api/community/leaderboards`. `GET /api/profile` stats gained `quests_completed` + `quest_streak`.
- **Frontend**: `components/DailyQuests.jsx` (self-hides for guests, refetches on `quests:refresh` event) shown on Home, Scan (idle), Routes pages. `lib/quests.js announceQuests()` = confetti (reuses badges.celebrate) + toast + dispatches refresh event; wired into ScanPage.handleCollect + RouteSaveDialog.submit. CommunityPanel "Questers" tab (`lb-tab-quests`). ProfilePage tiles `quests-done-tile` + `quest-streak-tile` (streak is private/profile-only, not on public profile).
- Verified: testing agent iter40 — backend 11/12 pass (1 skip = parallel ordering, not a failure), frontend all pass, ZERO issues. Tests: `/app/backend/tests/test_daily_quests.py`. Demo account quest data reset to clean afterward.


## Notification Center + Streak-at-Risk Banner (2026-07-17)
- Server-side notification store so users can review events they missed as a toast. Collection `notifications` {id, user_id, type, title, body, icon, link, read, dedupe_key, created_at}.
- **Events notified**: badge unlocked (link /profile), daily quest completed (link /scan or /routes), quest streak milestone (3/7/14/30/50/100), community spotlight entry (Rarest Finds / Most Loved, link /feed?panel=), and a streak-at-risk nudge (only after 18:00 UTC when both quests undone). Reactions-received were explicitly NOT included (user choice).
- **Backend** `services/notifications.py`: `notify()` with `dedupe_key` (skips duplicates); helpers notify_badges/quests/streak/streak_risk/spotlight. Hooks: gamification.apply_badges → notify_badges; quests.evaluate_quests → notify_quests + notify_streak; quests.quests_today → notify_streak_risk (time-gated ≥18 UTC); GaragePage spotlight effect POSTs to /notifications/spotlight (server re-verifies against current _rarest_rows/_top_hearts_items sets).
- **Endpoints** `routes/notifications.py`: GET /notifications {items,unread}, GET /notifications/count, POST /notifications/{id}/read, POST /notifications/read-all, DELETE /notifications, POST /notifications/spotlight {id,kind}. Indexes added in server startup.
- **Frontend**: `components/NotificationBell.jsx` (bell in Layout header top-right, red unread badge `notif-unread-badge`, Popover panel `notif-panel` with read/unread rows `notif-item-{id}`, deep-link on click, `notif-mark-all-read` + `notif-clear-all`, empty state `notif-empty`). Hidden for guests. `lib/notifications.js refreshNotifications()` (NOTIF_REFRESH_EVENT) wired into announceBadges + announceQuests + spotlight so the count live-updates. `components/StreakRiskBanner.jsx` on Home (`streak-risk-banner`, time-gated ≥18 UTC + both quests undone, dismissible per-day via localStorage, Scan/Log CTAs).

## Notification Poll + Global Pull-to-Refresh (2026-07-17)
- **Background poll**: NotificationBell now polls `GET /api/notifications/count` every 60s (only when tab visible) so the unread badge lights up while the user is idle — no page action needed.
- **Pull-to-refresh** (`components/PullToRefresh.jsx`, mounted globally in Layout): pull down from the top of ANY page on touch devices to reload. Uses window touch listeners (touchmove passive:false to preventDefault during an active pull), tracks the pull distance in a REF (not React state) so the release decision is reliable during rapid gestures. Threshold 70px, spring-back below it, animated RefreshCw indicator that rotates with pull and spins while refreshing. Guards: only engages at scrollY<=0 and skips when the touch starts inside `.leaflet-container` or any `[data-no-ptr]` element (so map panning isn't hijacked). The touch-capability gate was intentionally removed — touch listeners are harmless on desktop (never fire) and this makes it robust on all touch/hybrid devices.
- Verified via simulated TouchEvents: full pull past threshold triggers window.location.reload(); a sub-threshold pull does not; both confirmed on /garage.

## UI Navigability Audit & Restructure (2026-07-17)
Full UI audit (design_agent blueprint at /app/design_guidelines.json) implemented at user request. Goal: simplicity + navigability, preserving the cozy-retro identity.
- **Nav rename**: "Record" → "Routes" (label only; URL stays /routes). "Community" kept (user chose NOT to rename to "Feed").
- **Header declutter** (`Layout.jsx` rewritten): desktop = 5 core links [Scan, Routes, Community, Map, Garage] via `lib/nav.js` CORE_LINKS + a "Go Pro" pill (lg+) + NotificationBell + a NEW user-avatar DropdownMenu (`user-menu-btn` → `user-menu`) holding Profile, Settings, Go Pro (`m-nav-pro`), Admin (admins only, with `nav-admin-badge` + avatar `user-menu-admin-dot`), Support, Log out. Old horizontal secondary links + hamburger REMOVED. Admin counts via GET /admin/counts + `admin:refresh-counts` event.
- **Mobile bottom tab bar** (`components/BottomTabBar.jsx`, md:hidden, fixed bottom, safe-area padding): 5 core tabs `bottom-nav-*`. Top bar keeps logo + bell + avatar menu.
- **Settings** (`SettingsPage.jsx`): grouped under `settings-section-preferences` and `settings-section-data` subheaders.
- **Profile** (`ProfilePage.jsx`): StatTile gained a `hero` prop; hero row of 3 (Total Scans, Routes Logged, Badges) + secondary grid of 6 (makes/models/types/distance/quests-done/streak).
- **Community** (`FeedPage.jsx`): `community-view-toggle` (Feed default / Discover). Feed = catches grid + controls; Discover = CommunityPanel (Pulse, trending, Rarest, Most Loved, leaderboards). Vibe/trait clicks switch back to Feed with the filter applied.
- **Fix**: ConsentBanner moved to `bottom-20 md:bottom-3` so it no longer overlaps the mobile bottom tab bar on first visit.
- Verified: testing agent iter42 — all acceptance criteria met on desktop (1920) + mobile (390) + guest mode; ZERO ui/integration bugs. Only follow-up: admin dropdown items unverified (no admin password in test_credentials.md) — code mirrors existing admin logic.

## Mobile Scan FAB + Consistency Audit fixes (2026-07-17)
- **Bottom tab bar Scan FAB**: `BottomTabBar.jsx` reordered to [Routes, Garage, Scan(center), Community, Map]; Scan is a raised accent action button (the primary action) center of the mobile bar.
- **Consistency audit** (2nd audit — element/color consistency, overlaps, spacing). Findings: app is highly token-driven & consistent. Fixes applied:
  - **Route color** now theme-aware: route polylines (`RouteMap.jsx`, `RoutePreview.jsx`) switched from hardcoded orange `#f97316` to CSS class `.route-line { stroke: hsl(var(--route-pin)); }` (added in index.css) so the route line matches the route pins and adapts across all 10 themes.
  - **ThemePicker labels** wrap to 2 lines (`line-clamp-2`, was `truncate`) so theme names like "Vintage Paper"/"Terminal Green" are fully readable (esp. mobile, no hover tooltip).
  - **ConsentBanner** desktop position nudged `md:bottom-3` → `md:bottom-6` (and earlier `bottom-20` on mobile to clear the tab bar).
  - Padding standardization (#5): determined NO change needed — standalone content cards already uniformly use p-5; the p-3/p-4 cards are intentional compact spec/stat/badge tiles. Forcing p-5 would have reduced consistency.
  - Left as-is (universal conventions): map start/end markers (green/red), podium medal colors (gold/silver/bronze).
- Verified via screenshots (route line renders teal on default theme; theme labels wrap). No functional/testing changes needed.

## Text & Language Consistency Audit (2026-07-17)
Full copy audit (titles, intros, CTAs, toasts, placeholders, empty states). App voice was already strong/consistent; applied these fixes:
- **Terminology**: `/routes` page H1 "Route" → "Routes" (matches nav). Dropped the "log" home metaphor — toast "Route saved to your log" → "Route saved to your Garage" (routes live in Garage/Community/Map).
- **Casing**: "Load More" → "Load more" (FeedPage, RoutesGrid); "Save your route" dialog title → "Save route" (matches its button).
- **Toasts**: normalized ALL-CAPS "COLLECTED:/IDENTIFIED:" → sentence case "Collected:/Identified:" (ScanPage); unified "Could not" → "Couldn't" across errors (Admin, Support, ScanPage, RouteDetail, ReactionBar, ProfileEditor); removed trailing periods from short single-clause confirmations ("Action failed", "Marked all as read", "…has downloaded", "…have been deleted", "…was received"); kept periods on multi-sentence messages.
- **Emoji**: removed 🎉 from the Pro success toast and the "You're Pro!" ProPage heading (app avoids emoji per prior user pref).
- Deferred items (now DONE 2026-07-17): unified vehicle-notes placeholder ("Where you spotted it, a memory, mods, why it caught your eye…") across ResultView + VehicleInfoOverlay; unified route-notes placeholder ("What made this drive special? Add notes about the scenery, the stops, the company…") across RouteSaveDialog + RouteDetail; warmed the badges empty state on public profiles ("No badges earned yet — plenty of road ahead.").
- Verified: frontend compiles; Routes H1 confirmed via screenshot. Copy-only, no functional change.

## Backend↔Frontend Label/URL Alignment (2026-07-17)
Frontend labels take precedence. Fixes:
- **App name**: API root (`server.py`) message "Pixel Garage API" → "PixelGarage API" (frontend uses "PixelGarage", no space). share.py meta/og already used "PixelGarage" correctly.
- **Deep-link URL**: spotlight notification link `/feed?panel={rarest|loved}` → `/feed?view=discover`. The Feed page reads `?view` (feed|discover), not `panel`; Rarest Finds/Most Loved live under Discover, so the old link was a dead deep-link. Now it opens Discover correctly.
- Verified consistent (no change needed): all other notification links (`/scan`, `/routes`, `/profile`) match real frontend routes; quest/badge titles+bodies are single-source (backend-defined, shown identically in UI); backend "Record" strings are correct verbs for the live-GPS action (matches the "Record live" tab), not the renamed nav destination.
- Verified: backend imports OK; `GET /api/` returns {"message":"PixelGarage API"}.

## UI Polish Batch — 14 items (2026-07-17)
Verified by testing agent iter43 (desktop 1920 + mobile 390), all 14 PASS, zero UI bugs.
1. RouteSaveDialog date/vehicle: added `w-full min-w-0` + `min-w-0` grid cells (fixes mobile overflow to edge + landscape overlap).
2. Pro/Admin status pills on Profile (profile-pro-badge/profile-admin-badge via authUser flags) and Public profile (public-pro-badge/public-admin-badge); backend `/users/{id}/public` now returns is_pro/is_admin.
3. Garage mid-grid ad spacing: grid only splits for a mid-ad when `adsActive` (AdSense client set AND not pro) — no empty band for pro/no-ad users.
4. VehicleInfoOverlay: shrunk "Share sprite" moved onto the spotlight-pills row below the sprite (removed from the owned-button row).
5. VehicleInfoOverlay: Traits relocated to below Garage Lore, above Notes.
6. Gallery cards: Rarest/Most-loved pills moved into the footer line with date/time + location.
7. Community routes count fixed: `/api/routes/feed/count` added `guest: {$ne: True}` to match the feed list query.
8. DailyQuests on /routes moved below header+intro, above the option cards.
9. Per-page quest filtering via `only` prop: /scan shows only the scan quest, /routes only the route quest; heading singular "Daily Quest" when one shown, plural on Home.
10. Home quest rows are clickable buttons → navigate to /scan or /routes.
11. Swapped Admin (now ShieldCheck) and DMCA takedown (now ShieldAlert) icons across Layout nav, AdminPage, SupportPage.
12. Nav reordered [Routes, Map, Scan(center), Community, Garage] in `lib/nav.js` (drives both desktop top nav and mobile bottom bar; Scan is the raised center FAB).
13. Footer mobile bottom padding pb-24→pb-32 so the raised Scan FAB clears the support/copyright text.
14. ConsentBanner is now auth-aware: bottom-4 when logged out (login screen, no tab bar) vs bottom-20 when logged in; AuthPage got pb-40 (mobile) so the Google button never sits under the banner.
- Verified: testing agent iter41 — backend 16/16 pass, frontend all pass, ZERO issues. Demo account notifications/quest data reset to clean afterward.

## RouteSaveDialog mobile layering/scroll fix (2026-07-17)
- Bug: On mobile (portrait + landscape) the dialog's own header ("Save route") and footer (Cancel/Save route buttons) were hidden behind the app's top header and bottom tab bar; scroll appeared broken because inaccessible parts were behind app chrome, not below in the scroll region.
- Root cause: dialog rendered inside `<main className="relative z-10">` which creates a stacking context — its `fixed z-[100]` was trapped under that z-10 context, so the `z-50` sticky header and `z-50` fixed BottomTabBar painted on top.
- Fix: `RouteSaveDialog` now uses `createPortal(..., document.body)` to escape the `main` stacking context. Full-screen overlay (h-[100dvh] flex col: sticky header + `flex-1 overflow-y-auto` body + sticky footer) now sits above all app chrome.
- Verified via screenshot tool (390px viewport, incl. short 620px height): sticky header/footer always visible, body scrolls fully (maxScroll==scrolledTo), Save button reachable. USER VERIFICATION PENDING.


## Navigation UX — session home landing + scroll-to-top (2026-07-17)
- New `components/NavigationManager.jsx` (mounted once inside BrowserRouter):
  1. Fresh browser session (cold open / PWA relaunch, detected via `sessionStorage['pg-session-started']`) always redirects to `/home`, EXCEPT deep/public links (`/s/`, `/u/`, `/privacy`, `/login`, OAuth `session_id=` hash) which are preserved.
  2. Scroll-to-top on every route change (pathname dep), iOS-safe: resets window + document.scrollingElement + documentElement + body scrollTop, and re-runs on next animation frame after paint.
- Verified via screenshot tool (390px): opening /garage on a fresh session → /home; scroll y=1200 on garage → y=0 after navigating to /routes.


## Demo Mode overhaul — static personas + demo UX (2026-07-17)
Verified by testing agent iter44: 12/12 backend pytest + 100% frontend, all 8 items PASS, zero bugs.
- **Static demo personas (item 8):** Guests now see ONLY a curated set of 5 static personas (Pixel Pete, Turbo Tanya, Cruise Carlos, Neon Nadia, Drift Dan) in Community feed/map/leaderboards/stats — never the real live community. Real signed-up users never see personas or guest clones.
  - New `backend/core/feeds.py` (`known_filter`/`route_filter`/`user_filter`) branch by `user.is_guest`: guest → `persona:True`; real → exclude `guest` + `persona`. Applied across `routes/community.py` and `routes/trips.py` (all feed/map/leaderboard/stats/react/top-hearts/spotlight queries are now viewer-aware).
  - Seeded via `backend/seed_personas.py` (idempotent): 5 persona users (avatars `/avatars/av1..5.png`, `persona:True`, earned_badges + total_quests_completed), 10 vehicles (copied sprites from demo account, given lat/lng), 5 public routes, 10 heart reactions. Re-run: `python backend/seed_personas.py`.
- **Item 4:** deleted both "ZZ Test Route Delete" routes (seed script also purges them).
- **Item 5 (vehicle info blank in demo):** root cause = `/api/vehicle-info` (POST) blocked by demo read-only middleware → 403. Added it to `_GUEST_WRITE_ALLOW` in `server.py` (read-only lookup that only upserts a shared cache). Overlay now populates specs/summary/lore for guests.
- **Item 2/3 (scan demo):** `CapturePanel` accepts `demo` prop → pre-fills the upload box with a fixed generic cherry-red sedan photo (AI-generated, hosted URL), disables the Live Camera tab (greyed + lock + `demo-camera-note`), hides rights checkbox/clear button. `GET /api/demo/recognize` now returns a FIXED demo car (`backend/demo_assets.py DEMO_SCAN_CAR` = "Sunset Cruiser") whose sprite is a cel-shaded pixel-art render of that exact photo.
- **Item 3 (routes demo):** `RoutesPage` for guests shows a single `routes-demo-tile` ("recording is a sign-up feature") + `routes-demo-signup-btn` instead of the 3 option cards.
- **Item 7 (settings demo):** Export ZIP + Delete account buttons visible but disabled/greyed for guests (+ helper note).
- **Item 1 (banner):** `DemoBanner` rewritten to a responsive stacked layout (text block + CTA), wraps cleanly on mobile portrait.
- **Item 6 (diamond badge):** confirmed diamond `#8b7fe8` is a single source (`lib/badges.js TIER_COLOR` via `tierColor()`), used identically by BadgeCard/BadgeVault/ProfilePage and PublicProfilePage — no discrepancy, renders same everywhere. No change made (per user request to keep as-is).


## Demo Mode follow-up batch — 6 fixes (2026-07-17)
Verified by testing agent iter45: 100% frontend, all 6 PASS, zero bugs.
1. **Sample Community flag:** `FeedPage` shows `community-sample-flag` ("Sample Community — demo drivers…") for guests only.
2. **Map pin spread:** `seed_personas.py` now spreads all persona vehicles/routes across a 15-city `CITY_POOL` (each vehicle in its own distinct city) so pins don't overlap when zoomed out.
3. **Scan page:** both Upload + Live Camera tabs disabled/greyed (lock icons) for guests; note reads "Upload and camera are only available after signing up."; removed the dashed `demo-scan-note` box; sample photo pre-filled.
4. **Feed card back text:** seed now copies the `description` field to persona vehicles → flip-card backs show descriptive text.
5. **Route detail (demo):** Navigate / GPX / Share buttons disabled for guests (enabled for real users); Map button stays active.
6. **Map pins from garage:** guest `/map/points` + `/map/routes` now include the guest's OWN located scans/routes (`{$or:[{persona},{user_id}]}`) so opening the map from a garage card/detail always lands on visible pins.

## Demo Mode — sign-up conversion nudges (2026-07-17)
Verified by testing agent iter46: 100% frontend, all PASS, zero bugs (incl. real-user regression).
- New reusable `components/SignUpNudge.jsx` — subtle dashed-border card with a "Create free account" CTA; self-gates on `user.is_guest` (renders nothing for real users), uses the `pg-signup-intent` + logout pattern so /login opens on the Register tab.
- Placed nudges wherever a feature is live-only:
  - **Scan result** (`ResultView` `scan-result-nudge`, after sprite reveal): "save this sprite to your Garage, share it, earn badges".
  - **Vehicle detail overlay** (`VehicleInfoOverlay` `vehicle-info-nudge`) + "Mark as owned" toggle now disabled for guests.
  - **Route detail** (`RouteDetailPage` `route-detail-nudge`) near the already-disabled Navigate/GPX/Share buttons.
  - **Profile** (`ProfilePage` `profile-nudge`) + Edit button disabled for guests.
  - **Community reactions** (`ReactionBar`): friendlier guest toast "Create a free account to react to community posts."
- Existing nudges retained: demo banner, scan camera/upload note, routes sign-up tile, settings export/delete note, community sample flag.


## Icon changes (2026-07-17)
- **Scan quests:** scan-type quest icon changed from Car → **ImagePlus** (photo-with-plus, unused elsewhere; earlier tried Camera but user preferred a photo icon). Backend `services/quests.py` emits `"icon": "ImagePlus"`; frontend `components/DailyQuests.jsx` ICONS map includes `ImagePlus`. Live + demo.
- **Community icon:** switched from `Rss` to `Users` (double-figure) everywhere Community appears — `lib/nav.js` ("/feed" nav item, drives desktop header + BottomTabBar) and `pages/FeedPage.jsx` page header. The DemoTour Community step already used `Users`. The **Feed** sub-tab toggle in FeedPage keeps `Rss` (unchanged). Applies to live + demo.


## Daily-quest category accent colors (2026-07-17)
- `components/DailyQuests.jsx` now colors quest tiles by category via an ACCENT map: scan = primary, route = secondary (icon chip bg/text, done-state row tint, and done text/strike color). Verified via screenshots (scan tile peach/primary, route tile teal/secondary). Live + demo.

## Uniform quest icons + stale-icon fix (2026-07-17)
- All scan quests now use `ImagePlus`; all route quests use `Milestone` (signpost) — regardless of subcategory. Set in `services/quests.py` `_build_scan_quests`/`_build_route_quests`.
- Root-cause fix for icons appearing stale: the daily quest icon/text were persisted into the user's `quest_state` at generation time, so definition changes only took effect the next day. Added `QUEST_BY_ID` + `_hydrate()` in `services/quests.py`; `ensure_today` now re-merges live definition (icon/text) over stored state on every read, so icon/text edits reflect immediately. Completion logic (id-based) unaffected. Verified via /quests/today: scan→ImagePlus, route→Milestone.

## Map filter pills (2026-07-17)
- `pages/MapPage.jsx` legend converted into two toggle pills (`map-filter-scans`, `map-filter-routes`) that show/hide scan and route markers independently. Active = filled color dot + tinted pill; deselected = hollow dot + muted. Default both on. Same component drives live + demo (identical). Verified via toggle marker counts (both=17, routes-only=6, scans-only=11, none=0).

## Near Me + location features (2026-07-17)
- **Map "Near Me"** (`MapPage.jsx`): a deselectable pill (`map-near-me`) beside the Scans/Routes filter pills. Select → geolocation (fallback: saved home_location → gentle toast), drops a pulsing "You are here" marker (`meIcon` in mapUtils + `.map-pin-me` CSS), flies to the user, and shows a STATIC "Nearest to you" list (`near-me-panel`, top ~6 by haversine, respects active filters; click item flies to pin + opens popup). Deselect → clears marker, hides list, zooms back out to world view [20,0] z2.
- **Map height**: reduced to `h-[45vh]` on mobile portrait, `sm:h-[68vh]` on larger (was 68vh everywhere).
- **Community feed "Nearest me" sort** (both vehicles + routes): backend `/feed` and `/routes/feed` accept `sort=nearest&lat&lng`, sorting the full matching set by `distance_km` (core/feeds.py) in Python for stable pagination (located pins first, unlocated last). Frontend `FeedPage` + `RoutesGrid` acquire location on selecting the sort (same GPS→home→toast fallback), gated by the master location setting.
- **Settings "Location" section** (`SettingsPage.jsx`): master `locationEnabled` toggle (`setting-location-enabled`, default true, persisted via `/settings` + `SettingsUpdate.locationEnabled`) with the "Default scan location" precision control moved under it (disabled when off) + explanatory text (browser prompt is separate). Master toggle gates every location request: Near Me, feed nearest sort, ScanPage geotag picker, and RouteRecordPage live recording.
- NOTE: inner fallback helpers must NOT be named `useHome` (eslint react-hooks treats `use*` as a Hook) — renamed to `fallbackHome`.

## Filter & Sort popover mobile overflow fix (2026-07-17)
- `components/FilterSortMenu.jsx`: popover clipped on narrow iOS viewports (right edge, then top when trigger sits low on the page). Converted to **responsive**: mobile (<640px) uses a **bottom sheet** (`Drawer`/vaul, slides up with grab handle, `max-h-[85vh]`, internal scroll — never clips); desktop keeps the `Popover` (`w-80 max-w-[calc(100vw-1.5rem)] collisionPadding max-h-[70vh]`). Shared body content. Verified at 390px (full menu visible incl. "Nearest me"). Applies to Garage + Community.

## Active Filter Chips + RouteSaveDialog mobile Drawer (2026-07-17)
- **Active Filter Chips + Reset all** on Community feed (`/feed`) and Garage (`/garage`), Vehicles AND Routes tabs. New reusable `components/ActiveFilterChips.jsx` reads the SAME `sections` array that drives `FilterSortMenu` (key/label/options/value/onChange/defaultId), so chips + menu stay perfectly in sync. Renders a removable chip for every section whose value != defaultId (label = "Section: option ✕"), plus a "Reset all" button; clicking a chip's X resets that one section, Reset all clears everything (chips row then hides). Includes the SORT chip (shows when sort != default "Newest") per user choice 1a.
  - Both `FeedPage.jsx` and `GaragePage.jsx` refactored to build their `sections` arrays as named consts (`feedVehicleSections`/`feedRouteSections`, `garageVehicleSections`/`garageRouteSections`) passed to BOTH `FilterSortMenu` and `<ActiveFilterChips>`. Chips row sits directly below the control bar. testids: `feed-active-filters` / `garage-active-filters` + child `-chip-{sectionKey}` + `-reset-all`.
- **RouteSaveDialog → bottom Drawer on mobile** (`components/RouteSaveDialog.jsx`): added `useIsMobile(768)` (matchMedia). On mobile (<768px) renders a shadcn/vaul `<Drawer>` bottom sheet (drag handle, full-width, reaches viewport bottom, scrollable body so Save stays reachable, no close X); on desktop keeps the existing centered `createPortal` modal with a close X. Shared form body/footer. Body-overflow lock now only applies on desktop (drawer self-manages scroll lock).
- Verified: testing agent iter47 — frontend 100% (both features PASS on desktop 1920 + mobile 390, both tabs, chip-remove + Reset all + save→navigate flow). Zero issues. Cleaned up the one test route created during testing.
- Non-blocking note (from review): the desktop FilterSortMenu Popover can overflow viewport height when many sections stack (Type+Traits+Livery+Sort) — sort options render off-screen at ~1080p; could add max-height+internal scroll later. Not a chips bug.



## Filter popover scroll + drawer PTR fix + delete buttons everywhere (2026-07-17)
- **Desktop FilterSortMenu popover max-height/scroll** (`components/FilterSortMenu.jsx`): when many sections stacked (Type+Traits+Livery+Sort) the popover could grow past the viewport and push the Sort options off-screen. Now uses `style={{maxHeight: "min(70vh, var(--radix-popover-content-available-height))"}}` + `overflow-y-auto overscroll-contain`, so it's always capped to the real space between the trigger and the viewport edge and scrolls internally.
- **Pull-to-refresh bug through the bottom Drawer** (reported): scrolling inside the mobile Filter & Sort bottom sheet passed the gesture to the window and triggered global pull-to-refresh (page reload). Fixed by adding `data-no-ptr` to the `DrawerContent` AND its scrollable body in `FilterSortMenu.jsx` (and to `RouteSaveDialog.jsx`'s drawer as a precaution). `PullToRefresh.jsx` already bails when `e.target.closest('.leaflet-container, [data-no-ptr]')` matches — same proven mechanism used for Leaflet maps. (Env note: the screenshot tool renders FilterSortMenu as the desktop popover because matchMedia doesn't switch to mobile there, so the mobile-drawer PTR path was verified by code, not screenshot.)
- **Delete buttons in all 4 vehicle/route locations** (user request):
  - Garage vehicle CARD (front): already existed (`Gallery.jsx`, `delete-{id}`).
  - Garage vehicle INFO overlay: NEW "Remove" button (`VehicleInfoOverlay.jsx`, `info-delete-btn`) in the owned-toggle action row; owner-only (hidden for guests); calls `onDelete(item.id)` then closes. GaragePage now passes `onDelete={handleDelete}` to the overlay.
  - Route DETAIL page: already existed (`RouteDetailPage.jsx`, `route-delete-btn`).
  - Garage route CARD: NEW trash button (`RouteCard.jsx`, `route-delete-{id}`) top-right of the details row next to the name; only shown when `onDelete` is passed. `RoutesGrid.jsx` passes `onDelete={removeRoute}` ONLY when `mine && !user.is_guest` (community route cards have no delete); `removeRoute` DELETEs `/routes/{id}`, drops it from the list, toasts.
  - No confirm dialog (matches existing gallery + route-detail delete behavior).
- Verified via screenshots: overlay "Remove" + garage route-card trash render correctly; compiles clean.

## Unified delete confirmation dialog (2026-07-17)
- New app-wide, promise-based confirm dialog: `context/ConfirmContext.jsx` (`ConfirmProvider` + `useConfirm()`), mounted once in `App.js` inside SettingsProvider. `const confirm = useConfirm(); if (await confirm({title, description, confirmText, destructive})) {...}`.
- Built on `@radix-ui/react-alert-dialog` primitives directly so the overlay (z-[3000]) + content (z-[3001]) sit ABOVE full-screen overlays like VehicleInfoOverlay (z-[2000]). Cozy-retro styled (warning icon, chunky buttons, red destructive confirm). Icon-only trash buttons unchanged; the confirm is the gate. testids: confirm-dialog / confirm-cancel / confirm-accept.
- Wired into ALL four content-delete call sites (at the button click, so cancelling never closes overlays or deletes): Gallery vehicle card, VehicleInfoOverlay "Remove", RouteCard (garage) trash, RouteDetailPage delete. Messages are contextual ("Remove this vehicle?" with make/model; "Delete this route?" with name) but the dialog/UX is unified.
- `useConfirm` returns a no-op `() => true` fallback if used outside the provider (never silently breaks a delete).
- Verified via screenshot: confirm renders above the vehicle-info overlay; Cancel dismisses without deleting and keeps the overlay open. Compiles clean.

## Unified confirm extended to notifications + account deletion (2026-07-17)
- **Clear all notifications** (`NotificationBell.jsx clearAll`): previously wiped notifications with NO confirm. Now routes through the app-wide `useConfirm()` ("Clear all notifications?" / "Clear all").
- **Delete account** (`SettingsPage.jsx`): replaced the bespoke shadcn Dialog (confirmOpen state) with the unified `useConfirm()` ("Delete your account?" / "Yes, delete everything"). Removed now-unused Dialog imports; the danger-zone "Delete account" button now shows an inline spinner + "Deleting…" while the request runs. Every irreversible action in the app now uses ONE confirm implementation (context/ConfirmContext.jsx).
- Verified via screenshot: both confirms render + cancel cleanly (no deletion).

## Account delete hold-to-confirm (2026-07-17)
- Only the ACCOUNT DELETE confirm now requires a 5s press-and-hold on the confirm button (all other delete confirms unchanged — simple click).
- `ConfirmContext.jsx` gained optional `holdToConfirm` + `holdMs` (default 5000). When set, the confirm button becomes a press-and-hold: pointerdown starts a requestAnimationFrame progress loop, a white/35 fill overlay grows left→right proportional to elapsed/holdMs, label switches to "Keep holding…", and only on reaching 100% does it resolve true (delete proceeds). Releasing early (pointerup/leave/cancel) resets the fill to 0 and keeps the dialog open. A hint line ("Press & hold the button for 5 seconds to confirm", testid confirm-hold-hint) shows above the buttons. touchAction:none so mobile hold isn't hijacked by scroll.
- SettingsPage delete passes `holdToConfirm:true, holdMs:5000`.
- Verified via screenshot: hint renders; 2s hold ~38.6% fill + "Keep holding…"; early release => 0% + no delete + dialog stays open (demo account NOT deleted).

## Notification click now centers + highlights the target element (2026-07-18)
- Clicking a notification used to just navigate to the page; the referenced element was not centered/highlighted. Now the two element-specific notifications deep-link to the exact item:
  - **Badge unlocked** -> link changed (backend `services/notifications.py`) from `/profile` to `/profile?badge={id}`. `ProfilePage` reads `?badge`, auto-opens the Badge Vault with `focusId`, then strips the param. `BadgeVault` (new `focusId` prop) scrolls `[data-testid=badge-{id}]` into center (block:center) and adds the existing `.card-focus-highlight` pulse for 2.6s.
  - **Spotlight (Rarest/Most Loved)** -> link changed from `/feed?view=discover` to `/feed?view=discover&focusTile={vehicleId}`. `CommunityPanel` reads `?focusTile`, finds `[data-testid=rarest-{id}]` or `[data-testid=top-heart-{id}]`, scrolls to center + adds `.card-focus-highlight`. Degrades gracefully (no-op) if the vehicle is not in the top-6 spotlight.
- Quest (`/scan`|`/routes`) and streak (`/profile`) notifications are page-level (no single element) and left as-is.
- Reused existing `.card-focus-highlight` keyframe (index.css). Verified via polling screenshot: both badge + spotlight-tile highlight classes observed applying after navigation.
- Pre-existing note: dev-only AdSense `adsbygoogle.push() No slot size for availableWidth=0` error overlay can appear on Discover in the dev build (react-error-overlay); not from this change and absent in production.

## Fixes: AdSense overlay, mobile drawer scroll, notif centering, RO-loop (2026-07-18)
- **AdSense dev overlay** (`components/AdSlot.jsx`): only mounts its `<ins>` once the wrapper has width>0 (ResizeObserver, wrapped in requestAnimationFrame). No more "No slot size for availableWidth=0" when ad sits in a hidden tab. Verified overlay gone on Discover (desktop+mobile) and ad mounts on Feed tab.
- **Drawer scroll bug** (profile editor wouldn't scroll up in landscape / notif centering failed on mobile): added `min-h-0` to the flex-1 scroll body of ALL drawers (ProfileEditor, RouteSaveDialog, NotificationBell, BadgeVault, Layout user-menu). Classic flexbox fix so the body actually scrolls + scrollIntoView can center.
- **Pull-to-refresh guard** (`PullToRefresh.jsx`): bails whenever `[data-vaul-drawer]` or an open `[role=dialog]/[role=alertdialog]` exists, so scrolling inside any drawer/dialog never triggers page PTR. Verified.
- **ResizeObserver loop error** (garage filter menu, mobile landscape, scrolled to top): suppressed the benign "ResizeObserver loop completed with undelivered notifications" + AdSense noise at window level (`index.js`, capture-phase, hides the WDS overlay iframe). Verified synthetic RO-loop error no longer shows overlay.
- **Mobile spotlight centering race** (`CommunityPanel.jsx`, iter49 B2 FAIL): the focusTile effect fired before all sections loaded, so late content pushed the tile below the fold. Now re-centers on a 250ms interval (up to 12 ticks) until the tile is within 120px of viewport center, then stops.
- Note: at landscape-phone widths (>=768, e.g. 844x390) ProfileEditor renders as the centered Dialog (useIsMobile is 768 width-only). iter49 confirmed the Dialog scrolls up/down fine and PTR is guarded there too, so the original landscape complaint is resolved.

## DATA INCIDENT + RECOVERY (2026-07-18)
- During cleanup of leftover testing-agent users I ran a cascade delete that used the WRONG id field (users key on a string `user_id` field, NOT `_id`/`id`), so the orphan match failed and ALL car_records (1108) + routes (144) + reactions were deleted, including the demo account's and personas'. No oplog/backup existed.
- RECOVERY: generated 10 fresh cel-shaded car sprites (Gemini image gen), inserted a new 10-car demo garage + 2 public routes for demo@pixelgarage.app (`backend/recover_demo_garage.py`), then re-ran `seed_personas.py` to rebuild 5 personas + 10 persona vehicles + 10 reactions from the demo cars. Verified: garage shows 10 cars, Discover shows pulse/rarest/leaderboards populated.
- PERMANENTLY LOST (not recoverable): the ORIGINAL demo garage sprites/records, the original persona set, and the bootstrap admin account's own records. Replaced with representative data. Demo experience is fully functional again.
- LESSON: NEVER mass-delete by a guessed id field. Users use `user_id` (string). car_records/routes/reactions/notifications reference `user_id`. Always match the exact field and dry-run counts first.
- Spotlight centering fix (`CommunityPanel.jsx`): reworked to a run-once poller (setInterval, independent of re-renders) that re-centers the focusTile tile until within 120px of viewport center. Verified centered on desktop (off 108px).

## Geocode proxy + nightly backups + sprite backgrounds (2026-07-18)
- **Nominatim proxy** (`backend/routes/geo.py`, registered in server.py): GET `/api/geo/reverse?lat&lng` and `/api/geo/search?q` forward to nominatim.openstreetmap.org with a proper User-Agent + 24h in-memory TTL cache. Frontend (Gallery.jsx, FeedPage.jsx, ProfileEditor.jsx) now call the proxy via `${API}/api/geo/...` instead of hitting Nominatim directly (which was CORS-blocked on the preview/prod host). Verified: browser fetch returns 200 + city "Los Angeles", no CORS. Note: 10 concurrent reverse calls can be throttled by Nominatim on first load (labels fall back to coords), but the cache resolves them on subsequent views.
- **Nightly MongoDB snapshot** (`backend/core/backup.py`, started in startup): in-process asyncio scheduler (no cron dep) runs `mongodump --archive --gzip` to `/app/backups/`, first run ~120s after boot then every 24h, keeps the 7 most recent, skips if a snapshot <12h old exists. Verified: valid gzip archive created + restorable via `mongorestore --dryRun`. Guards against a repeat of the data-loss incident.
- **Demo sprite backgrounds**: regenerated all 10 demo car sprites with cohesive pastel-gradient backdrops (opaque, no more transparency), updated demo car_records + re-seeded personas. Verified in /garage.
- Badge tier request dropped by user (catalog legitimately uses 5 tiers).

## Trending Routes (Map Page) + Owner Notification (2026-07-18)
- **Map Page trending banner** (`MapPage.jsx`): floating banner above the map fetched from viewer-aware `GET /api/routes/trending` — shows the community's most-reacted PUBLIC route this week (falls back all-time). Banner (data-testid=trending-route-banner) shows route name, owner, distance, heart count + "· this week"; click navigates to /routes/{id}. Guests see persona routes only; real users never see persona data.
- **Owner notification**: `notify_trending_route` fires (type='trending', gated by 'spotlight' pref) with a weekly dedupe key `trending:{route_id}:{ISO-week}`, skipping guest/persona owners.
- **BUG FIXED (iter52)**: guard `if owner and not owner.get("is_guest")` used a truthy check on a projected `{is_guest:1}` doc; Mongo returns `{}` (falsy) for users lacking that field, so the auto-notification never fired. Changed to `if owner is not None and ...`. Verified: hitting /routes/trending as the route owner now auto-creates the trending notification with the correct weekly dedupe key.
- Verified: testing agent iter52 — backend 7/7 pytest, frontend 5/5 playwright (guest+real banner render/click, notif deep-link, unread badge, regression buttons). New test: /app/backend/tests/test_trending_route.py. Admin account has an unread seeded 'Trending route!' notification (link=/routes/a042c5cc-...) for manual click-behavior testing.

## Trending Top-3 + Route Bottom Drawers + Vehicle Spotlight Popup (2026-07-18)
- **Trending top-3 leaderboard**: `GET /api/routes/trending` now returns `{routes:[top 3], route:first}` (viewer-aware; guests see personas only). Owner notification (`notify_trending_route`, weekly dedupe `trending:{id}:{week}`) fires for EACH of the top 3 non-persona/non-guest owners. Map page shows a ranked 1/2/3 leaderboard (`trending-routes-board`, rows `trending-route-{i}`).
- **Route detail bottom drawers (mobile only)**: new `context/RouteDrawerContext.jsx` (`useRouteDrawer().openRoute(id,{from})`) — on <768px opens a Vaul bottom drawer (`route-drawer` → `route-detail-drawer-body`); on ≥768px navigates to the full `/routes/:id` page (unchanged). Route detail logic extracted to shared `components/RouteDetailContent.jsx` (variant page|drawer, owner edits work in both). Wired into RouteCard, CommunityPanel (Most Loved routes), MapPage (RoutePopup + trending rows), VehicleInfoOverlay, RouteSaveDialog, and NotificationBell (/routes/:id links). Direct/shared `/routes/:id` links still render the full page. Deletes dispatch `pg:route-deleted` so RoutesGrid + MapPage prune the removed route.
- **Vehicle spotlight popup**: FeedCard extracted to `components/FeedCard.jsx`. In Community > Discover, clicking a Rarest Finds / Most Loved VEHICLE tile opens a centered dialog (`spotlight-vehicle-dialog`) with the exact community flip card (fetched via `/public/scan/{id}`); route tiles still open the route (drawer/page).
- **Bug fixes (user-reported)**: (1) map drag inside the route drawer no longer drags/dismisses the drawer — map wrapper has `data-vaul-no-drag` + `onPointerDown/onTouchStart` stopPropagation (drawer variant). (2) spotlight popup default X (which obscured the card) hidden via `[&>button]:hidden`; replaced with a custom close button above the card. Added sr-only DialogDescription for a11y.
- Verified: testing agent iter53 (backend 8/8 pytest, frontend 7/7, zero critical) + main-agent mobile screenshots for both bug fixes.

## Route Drawer Reactions (2026-07-18)
- Added the 3 community reactions (Heart / HandMetal / Eye) to the TOP-RIGHT of the route bottom drawer (`route-drawer-reactions`, buttons `route-drawer-react-{heart|rock|eyes}`), so viewers can react to a route without leaving the current page — feeding straight back into the trending leaderboard.
- Backend `GET /api/routes/{id}` now attaches viewer-aware `reactions` + `my_reaction` (via `services.reactions.attach`) so the bar shows correct counts on open. Guests get the "sign in to react" toast. Wrapped in `data-vaul-no-drag` + pointerdown-stop so tapping reactions never drags the drawer.
- Verified via mobile screenshot: bar renders top-right with live counts (Coastal Cruise ♥6).

## Route Drawer Trending Badge (2026-07-18)
- Added a Flame "#N trending" pill inside the route detail (shown in the pills row next to Public/Drawn) when the route is currently on the community trending leaderboard (rank 1-3). Gives reactors instant feedback that their reaction affects ranking.
- Backend: extracted side-effect-free `_trending_ranked(user)` helper (shared by `/routes/trending`); `GET /api/routes/{id}` now returns `trending_rank` (1-3 or null) + `trending_this_week` for public routes WITHOUT re-firing owner notifications. testid `route-trending-badge`.
- Verified via mobile screenshot: opening the rank-2 route shows "#2 trending".

## Spotlight pills → footer, Pro feed spacing, StrictMode removal (2026-07-18)
- Moved vehicle spotlight pills (Rarest / Most loved) OFF the card image into the FeedCard FOOTER next to the reaction bar (pills left, reactions right; reactions centered when no pills). Applied to community feed cards AND the Discover spotlight popup card (CommunityPanel.openVehicle now fetches /community/spotlight-flags and passes it to the popup FeedCard).
- Fixed Pro-user feed spacing: feed no longer splits into two grids around a null AdSlot for Pro users — renders ONE continuous grid when `user.is_pro` (or <=6 items). Non-Pro still gets the mid-feed ad break.
- REMOVED React.StrictMode (index.js): react-leaflet 5 + React 19 StrictMode dev double-mount was crashing maps ('Map container is being reused' / 'appendChild of undefined') and leaving blank maps on Discover/feed. StrictMode is a prod no-op, so preview now matches production. Reverted the earlier RoutePreview/RouteMap one-tick defer workarounds (no longer needed).
- Verified: testing agent iter55 — 100% (backend 6/6 new, frontend desktop non-pro + desktop pro + mobile), ZERO uncaught leaflet errors app-wide.

## Spotlight pill counts + reliable centering + admin seed (2026-07-18)
- Pills now show STATIC counts: Rarest → "Rarest · only 1 spotted" / "Rarest · N spotted"; Most loved → "Most loved · #N" (leaderboard rank). Backend /community/spotlight-flags now returns rarest_count, loved_rank, hearts. Applied across FeedCard footer (stacked above reactions), popup card, garage cards, and garage info overlay.
- FIXED pill-click centering: SpotlightPills navigates to /feed?view=discover&panel=X&t=<nonce>; CommunityPanel scroll effect keyed on panel+nonce via lastPanelKey ref → re-centers reliably even when already on Discover and on repeated clicks (previously once-only via scrolledRef). Clicking a pill on the popup card now also closes the popup (onSpotlightNavigate → setPreviewOpen(false)).
- SEEDED admin (darkeyedjunco510@icloud.com) with a test vehicle "DeLorean DMC-12" (id 9af369cc-100f-4e79-8715-1ea6252849cd): rarest (count 1) + Most Loved #1 (11 hearts) so admin can test the pills on their own car in Garage + Feed.
- Verified: testing agent iter56 — 100% (feed→discover centering, on-discover popup close+recenter, repeated clicks, regression, mobile); backend 12/12.

## Most-Loved #1 notification, garage seed fix, feed-pill centering, map scroll (2026-07-18)
- NEW notification: when a vehicle first becomes the community's #1 Most Loved item, its owner gets "You're #1 in Most Loved! 🏆" (type=spotlight, icon=Trophy, link=/feed?view=discover&panel=loved, dedupe mostloved1:{id}). Hooked into POST /community/react (heart on a vehicle → _maybe_notify_most_loved). Fixed the `{}`-is-falsy owner guard (use `owner is None`).
- FIXED admin garage empty: the seeded DeLorean had year as int(1982) but CarRecord.year is Optional[str], so GET /garage 500'd on response validation. Reseeded year="1982"; /garage now 200 with 2 cars. (Admin also has an unread "#1 Most Loved" notification to test.)
- FIXED spotlight-pill centering FROM FEED VIEW: the scroll fired while the Discover panel was still display:none (parent view-switch effect runs after child scroll effect). CommunityPanel now retries via rAF until the target section is visible (offsetParent!==null) before scrolling. Works from Feed view, Discover, and repeated clicks.
- Map scroll-to-top: NavigationManager now re-asserts scrollTop at rAF + 80/200/350ms after route change (catches iOS async layout / late map-init shifts).

## Rarest Find notification (2026-07-18)
- NEW notification mirroring Most-Loved: when a collected vehicle is in the community Rarest Finds, its owner gets "New rarest find! 🥇" (type=spotlight, icon=Gem, link=/feed?view=discover&panel=rarest, dedupe rarest1:{id}). Triggered on POST /garage/{id}/collect via community.maybe_notify_rarest (same `owner is None` guard, skips persona/guest).
- Added Trophy + Gem to NotificationBell ICONS map (Trophy was missing → most-loved fell back to Bell).
- Admin (user_f8004ab93c98) now has unread "#1 Most Loved 🏆" AND "New rarest find 🥇" notifications for testing.

## Weekly re-fire for spotlight notifications (2026-07-18)
- Most-Loved #1 and Rarest Find notifications now use WEEKLY dedupe keys (mostloved1:{id}:{ISO-week}, rarest1:{id}:{ISO-week}) so a car that re-enters a spotlight in a later week is re-celebrated.
- Added a `_spotlights()` pass to the daily engagement scheduler (core/digest.py): each day it re-checks current Rarest Finds (top 6) + #1 Most Loved and fires the owner notifications (weekly dedupe = at most once/week/vehicle). This covers rarest re-entry (collect is one-time) and most-loved without needing a new reaction.

## Competition nudges + precise garage-pill centering (2026-07-18)
- NEW competition nudges (type=spotlight, respect the "spotlight" notif pref, weekly dedupe): (1) "Slipped out of Rarest Finds" (Gem) when a vehicle that held a Rarest Finds slot last run is no longer in the top-6; (2) "You lost the Most Loved crown" (Trophy) when the previous #1 Most Loved vehicle is no longer #1; (3) "So close to #1!" (Heart) when the current #2 Most Loved vehicle is within 2 hearts of #1. Gently competitive copy. Dedupe keys rarest_out:{id}:{week} / loved_out:{id}:{week} / loved_close:{id}:{week}.
- State tracking: core/digest._spotlights now loads the previous standings from a rolling `spotlight_state` doc ({_id:"current", rarest_ids[], loved_top_id}), diffs against current, fires the drop/close-call nudges, then persists the new standings. First run has no prior state → no false positives. New helper community._resolve_spotlight_owner (owner + label, skips persona/guest). New notif helpers notify_rarest_dropped / notify_most_loved_overtaken / notify_most_loved_closecall.
- Verified: tests/test_competition_nudges.py (drop + overtaken) and tests/test_closecall_nudge.py (close-call) both pass against the live DB and self-clean.
- FIXED garage/overlay spotlight-pill centering (recurring): pills now deep-link to the EXACT vehicle tile via /feed?view=discover&focusTile={id}&focusKind={rarest|loved} (was &panel= which only scrolled to the section top-ish and didn't re-center when ads loaded below). This reuses CommunityPanel's focusTile poller which centers + flashes the user's own car and keeps re-centering (within 120px) for ~6s as the page grows. SpotlightPills gained a `vehicleId` prop (passed from Gallery + VehicleInfoOverlay; overlay pill also closes the overlay via onNavigate). NavigationManager skips its scroll-to-top for focusTile too.
- Verified live (demo@pixelgarage.app): loved pill → highlighted top-heart-{id}, 0px from center; rarest pill → highlighted rarest-{id}, 1px from center.

## "Reclaimed the crown" nudge + crown-transition authority (2026-07-18)
- NEW positive nudge: "You reclaimed the Most Loved crown! 👑" (type=spotlight, Crown icon, dedupe loved_back:{id}:{week}) when a vehicle that previously held #1 Most Loved, lost it, and is now #1 again. Added Crown to NotificationBell import + ICONS map.
- Refactor: community._maybe_notify_most_loved is now the single authority for Most Loved crown transitions (called from POST /community/react on heart AND from the daily digest). It: (a) re-celebrates a stable #1 weekly ("You're #1", mostloved1 dedupe); or on a crown change (b) nudges the new holder — "reclaimed" if it's in loved_crown_history, else first-time "You're #1"; and (c) nudges the overtaken previous holder ("lost the crown", loved_out dedupe). Crown state (loved_top_id + loved_crown_history, capped 100) lives in spotlight_state; persona/guest owners are skipped for notifications but still update state so a later real reclaim is detected.
- core/digest._spotlights no longer duplicates overtaken/loved-top logic (delegates to _maybe_notify_most_loved) and only persists rarest_ids for slipped-out detection; keeps rarest celebration, rarest-drop, and close-call nudges.
- Verified: tests/test_crown_transitions.py (first-time / reclaim / overtaken) pass; tests/test_competition_nudges.py + tests/test_closecall_nudge.py still pass (no regression). Backend restarts clean.

## Profile "Standings" — spotlights + leaderboard ranks (own + public) (2026-07-18)
- Confirmed Spotlights already have a dedicated filter chip in the Notification Center (FILTERS "Spotlights" → type "spotlight,trending"). No change needed there.
- NEW ProfileStandings.jsx section on BOTH the own profile (`ProfilePage`, "Your standings", hidden for guests) and public profiles (`PublicProfilePage`, "This driver's standings"): (1) "Community spotlights" — the user's own vehicles currently in Rarest Finds / Most Loved (sprite + "Rarest · N spotted" / "Most loved · #N"); each row deep-links to that exact tile via /feed?view=discover&focusTile={id}&focusKind=. (2) "Leaderboard ranks" — 6 tiles (Collectors/Explorers/Most Diverse/Brand Spotters/Questers/Badges) showing the user's #rank + value or "Unranked"; tiles link to Discover. Empty states for no spotlights / unranked.
- Backend: refactored the 6 leaderboard aggregations into reusable `_leaderboard_rows(viewer)` + `_rank_in(pair, uid)`; `community_leaderboards` now uses them (me output unchanged — verified). New `GET /api/community/standings/{target_id}` returns `{spotlights:{rarest,loved}, ranks:{board:{rank,value}|null}}` for any user within the viewer's community scope (guests get empty). Helper `_spotlights_for(target_id, viewer)`. (Removed the interim `/community/my-spotlights`.)
- Verified: curl (standings self + leaderboards me match), screenshots (own profile "Your standings" + public profile "This driver's standings" render correct target-specific data). Pytest: leaderboard `me` tests pass; 2 pre-existing TestRoutesForVehicle failures are unrelated seed drift (hardcoded PORSCHE_ID/Coastal Cruise).

## Leaderboard-rank centering + public standings verify (2026-07-18)
- FIXED: profile Leaderboard-rank tiles now deep-link to /feed?view=discover&panel=leaderboards&lb={boardId}&t=<nonce>. CommunityPanel gained a leaderboardRef + `panel=leaderboards` handling in its scroll effect (scrolls the Leaderboards section into view with a flash ring, block:"start") and reads `lb` to activate that board's tab. NavigationManager already skips scroll-to-top for `panel`. Verified: clicking "Explorers" → Discover scrolled to Leaderboards, Explorers tab active. (Spotlight tiles already centered via focusTile.)
- Public-profile standings RE-VERIFIED rendering in preview for two different drivers (admin + demo) via /u/{id}: "This driver's standings" with spotlights + rank tiles, no console errors. If a user reports not seeing it, likely a stale bundle/deployed build (not yet redeployed) — needs hard refresh / redeploy. NOTE: guest (demo) viewers get empty standings by design (community scope excludes personas; endpoint returns empty for is_guest).

## Scroll-management rewrite — centering takes precedence (2026-07-18)
- Root cause of centering "inconsistencies": NavigationManager force-scrolled to top on EVERY route change (only excepting panel/focusTile), racing with page-level centering (Discover panel/tiles, BadgeVault, Map board, Garage/Feed ?focus= cards, vibe/trait chips).
- REWRITE (per user): pages scroll to top ONLY on nav-menu navigation; every other navigation centers its target (when applicable) or preserves position.
  - New `lib/scrollIntent.js`: markScrollTop()/consumeScrollTop() with a 1500ms freshness window.
  - NavigationManager effect #2 now runs on `location.key` and scrolls to top only when consumeScrollTop() is true (iOS re-assert timers retained). Removed the old panel/focusTile exception (no longer needed — nothing force-scrolls except explicit nav intent).
  - markScrollTop() wired into ALL nav-menu controls: Layout logo, desktop CORE_LINKS, Go Pro (desktop + m-nav-pro), user-menu items (Profile/Settings/Admin/Support, mobile + desktop), footer Support link; BottomTabBar tabs.
- Verified: testing agent iter57 — 24/25 frontend cases pass across LIVE + DEMO. Nav-menu scroll-to-top 16/16 (desktop 11 + mobile 5); spotlight pills / profile standings tiles+rows / notification deep-links / vibe-trait chips / map focus all CENTER (scrollY not forced to 0). Known minor (NOT a scroll regression, pre-existing): first click on nav-routes immediately after demo bootstrap is a one-time no-op (retries work); markScrollTop only sets a timestamp and cannot block navigation.

## Scroll-position restoration on back/forward (2026-07-18)
- Added POP (browser back/forward) scroll restoration to NavigationManager: remembers each history entry's scroll offset (Map keyed by location.key) via a live window scroll listener, and on POP re-applies the saved offset with a polling re-assert (up to ~3s) so lazy/infinite pages that remount+refetch land back exactly where the user left (feed 1400 / garage 900 verified exact).
- Key bug fixed during impl: originally also saved scroll in the effect cleanup, but React passive-effect cleanup runs AFTER paint (outgoing page unmounted, scroll clamped to 0), which wiped the good live-captured value → restoration landed at 0/418. Fix: save ONLY from the live scroll listener (never in cleanup); `restoring` ref suppresses saves during the restore poll so clamped intermediate offsets don't overwrite the target. App scroller is documentElement/window.
- Behavior matrix now: POP → restore remembered offset (fallback top if none); nav-menu PUSH (markScrollTop) → top; any other PUSH (pills/tiles/notifications/deep links) → no forced scroll, page centers its own target.
- Verified live (demo): BACK feed→1400 exact, FORWARD garage→900 exact, nav-menu→0, spotlight pill focusTile centering focusDist=0 (no regression). No debug logs; compiles clean.

## "Back to top" floating button (2026-07-18)
- New BackToTop.jsx mounted globally in Layout (shows on any long page — feed/discover/garage/routes). Appears once window.scrollY > 1.5 viewports; smooth-scrolls to top on click. Pure in-page scroll (no navigation) so it never triggers nav-menu scroll-to-top logic. Cozy circular button (ArrowUp), fixed bottom-right, positioned above the mobile bottom bar (bottom-24 md:bottom-6, z-40), fade/slide entrance. data-testid=back-to-top-btn.
- Verified live: opacity 0 near top, opacity 1 after scrolling past 1.5 viewports, click → scrollY 0.

## Discover sticky "jump to section" nav (2026-07-18)
- Added a sticky section-nav to CommunityPanel (Discover): 3 pills (Rarest Finds / Most Loved / Leaderboards) that stick under the app header (sticky top-[68px], z-30, full-card-width via -mx-5/-mx-6, blurred bg). Only renders sections that exist. data-testid=discover-section-nav + section-nav-{rarest|loved|leaderboards}.
- Click smooth-scrolls to the section (scrollIntoView block:start; section wrappers bumped scroll-mt-24 -> scroll-mt-[128px] to clear header 68 + nav ~52). Clicking sets the active pill immediately.
- Scroll-spy highlights the active pill as you scroll (line at 160px below the header; last section past the line wins; bottom-of-page activates the last section). A 700ms spyLock after a click prevents short pages from flipping the highlight off the chosen section.
- Verified live (demo): pills present, sticks at top 68, Most Loved/Leaderboards/Rarest jumps + active highlight all correct.

## Garage sticky controls bar (2026-07-18)
- Extended the sticky-nav pattern to GaragePage: the controls row (Vehicles/Routes CategoryToggle + SearchBox + Filter & Sort) is now sticky (sticky top-[68px] z-30, full-width via -mx-4/-mx-8, blurred bg, bottom border) so tabs/search/filters stay reachable while scrolling the long grid. ActiveFilterChips remain just below (non-sticky). data-testid=garage-sticky-controls.
- Verified live (demo): bar pins at top 68 while scrolled (scrollY 1460), Vehicles/Routes tab switch works mid-scroll, and the Filter & Sort popover opens correctly above the grid (portal — no backdrop-blur stacking issue).

## Community Feed sticky controls bar (2026-07-18)
- Applied the Garage sticky-controls pattern to the Community Feed tab (FeedPage feed view): the controls row (Vehicles/Routes CategoryToggle + SearchBox + Filter & Sort) is now sticky (sticky top-[68px] z-30, full-width -mx-4/-mx-8, blurred bg, bottom border). "Latest catches" heading + ActiveFilterChips stay non-sticky. data-testid=feed-sticky-controls.
- Correctly scoped: only shows in Feed view (parent hidden in Discover, where the discover-section-nav applies instead).
- Verified live (demo): bar pins at top 68 while scrolled (scrollY 1600), Routes tab switch works mid-scroll, hidden in Discover while discover-section-nav shows. App-wide consistency now: Discover=section jump-nav; Feed & Garage=sticky controls bar.

## Map sticky controls + Routes page assessment (2026-07-18)
- RoutesPage: NO sticky bar added — it's a create-route page (Record live / Draw on map / Import GPX) with no list or filter controls. Saved routes are browsed in Garage (Routes tab) and Community Feed (Routes tab), both of which already have sticky controls.
- MapPage: made the layer/controls row (Scans / Routes / Near me toggles) sticky (sticky top-[68px] z-30, full-width -mx-4/-mx-8, blurred bg, bottom border). data-testid=map-sticky-controls. Verified no Leaflet overlap — the map container's overflow-hidden clips map panes so the z-30 sticky bar stays on top (elementFromPoint at bar center resolves inside the bar while the map is scrolled under it).
- App-wide sticky navigation now consistent: Discover=section jump-nav; Feed & Garage=sticky controls bar; Map=sticky layer controls; Routes=n/a (creation page).

## Navigation refinements (2026-07-18)
1. Dynamic header offset: added --app-header-h CSS var (default 68px in :root; Layout measures the live header via ResizeObserver + resize and publishes offsetHeight). All 4 sticky sub-navs (Feed/Garage/Discover/Map) now pin at top-[var(--app-header-h)] instead of hardcoded 68px — identical current display, and auto-aligns if the header grows (e.g., demo banner).
2. REMOVED back/forward scroll-position restoration (was unreliable). NavigationManager reverted to the clean intent model: nav-menu / "fresh page" actions (markScrollTop) → scroll to top; centering navigations → page centers its own target; everything else (incl. POP) → left alone. No positions Map / navType / restoring logic anymore.
3. Fixed quest/route-entry landing mid-page: home DailyQuests rows (quest-row-scan/route) and RoutesPage option tiles (Record Live / Draw on Map / Import GPX) now call markScrollTop() before navigating, so they land at the TOP of /scan, /routes, /routes/new. Verified: quest→/scan scrollY 0, Record Live→/routes/new scrollY 0, nav-menu→0, sticky bar pins at 68.

## Discover section-nav offsets now header-driven (2026-07-18)
- Made the Discover jump-nav offsets track the live header height: section wrappers use scroll-mt-[calc(var(--app-header-h)_+_60px)] (resolves to 128px at 68px header), and the scroll-spy active line is computed from the sticky section-nav's live getBoundingClientRect().bottom (+12) instead of a hardcoded 160. Added sectionNavRef. Now section jumps + active highlighting stay pixel-perfect in the taller demo-banner state too.
- Verified: computed scroll-margin-top=128px, Leaderboards jump lands below the sticky nav (sectionTop 310 >= navBottom 118), active pill = leaderboards.

## Live-mode welcome flow for new users (2026-07-18)
- Added WelcomeTour.jsx (mirrors DemoTour style) shown ONCE to brand-new signed-up users: 4 cozy steps (Welcome / Scan any vehicle / Collect & level up / Community-Map-Routes); final CTA "Scan your first car" -> /scan (markScrollTop, lands at top). Skip/X also complete it.
- New-user detection via backend `onboarded` flag (NOT localStorage, so it's cross-device and only true newcomers): users.public_user returns onboarded (default True for existing users); register + new Google signup set onboarded:false; new POST /api/auth/onboarded marks it true. Frontend gates on `!user.is_guest && user.onboarded === false`; on finish it optimistically setUser({onboarded:true}) + POSTs the flag.
- Mounted in Layout beside DemoTour (guest→DemoTour, new live user→WelcomeTour, existing users→neither).
- Verified: API register→onboarded:false→POST /auth/onboarded→true; UI signup shows tour, finish routes to /scan, reload does NOT re-show (PASS).


## Share My Garage — collage share card (2026-07-18)
- New one-tap "Share garage" feature: a hand-picked collage (up to 6 sprites, 3×2) with app branding + signup CTA. User chose hand-pick selection (not auto-curated).
- **Backend** (`routes/share.py`): `POST /api/garage/share-collage` {record_ids[≤6]} — owner-only, validates ownership+sprite, saves `garage_share_id` (idempotent) + ordered `garage_share_records` on the user, returns share_url (`/api/gs/{id}`) + page_url (`/gs/{id}`). `GET /api/garage-share/{id}` (PUBLIC) — owner name/picture, total_sprites, badges count, sprites[] (sprite images only, NO source photos). `GET /api/gs/{id}/collage.png` (PUBLIC) — Pillow-rendered 1200×630 branded collage OG image. `GET /api/gs/{id}` (PUBLIC) — crawler HTML with og/twitter tags → redirects to React page.
- **IMPORTANT**: sprites are now stored as HTTP object-storage URLs (not base64 data URLs). Collage rendering fetches them via httpx (`_resolve_sprite_bytes` handles both data: and http(s) URLs). LiberationSans-Bold/Regular fonts used.
- `GET /api/garage/shareable` (garage.py, declared before /garage/{id}) — lightweight list of the user's sprited vehicles (no original_image) for the picker.
- **Frontend**: `components/ShareGarageDialog.jsx` (tile picker, MAX 6, order badges, N/6 counter, toast on 7th), `pages/GarageSharePage.jsx` (public `/gs/:shareId`), `lib/share.js shareGarage()` (native share sheet → clipboard fallback), "Share garage" button (`share-garage-btn`) in GaragePage header (hidden for guests). Added `/gs/` to NavigationManager DEEP_LINK_PREFIXES so shared links open directly on cold session.
- Verified: backend via curl (all endpoints + collage PNG renders 6 sprites); testing agent iter58 — frontend 6/6 PASS (picker, cap, confirm→API, public page no-auth, guest gating), zero issues.

## Support page redesign — bug form + button-triggered responsive modals (2026-07-18)
- **Separate bug report form** routing to **dev@pixelgarage.net**. Backend `POST /api/support/bug` (routes/support.py) stores to new `bug_reports` collection (fields: name, email, summary, steps, where[opt], environment[opt]). Added to `_GUEST_WRITE_ALLOW` in server.py.
- **Support page (`SupportPage.jsx`) restructured**: the two inline forms replaced by THREE ActionCard buttons — *Get in touch* (`open-contact-btn`), *Report a bug* (`open-bug-btn`), *DMCA takedown* (`open-dmca-btn`). Each opens a form in a **responsive modal**: new `components/ResponsiveModal.jsx` renders a centered shadcn **Dialog** on larger screens and a **vaul bottom Drawer** on small screens / short landscape (`useDrawerLayout` matchMedia: `(max-width: 767px), (max-height: 600px) and (orientation: landscape)`). Forms show inline success panels (contact/bug/dmca-success + -reference). 'Bug report' removed from the general contact category list (feature/question/other) since bugs have their own form. Three mailto links: info@ (`contact-email-link`), dev@ (`bug-email-link`), dmca@ (`dmca-email-link`).
- **Admin 'Bug reports' tab** (`AdminPage.jsx`, `admin-tab-bug`): lists reports (`admin-bug-list`), Mark read/unread + Archive per item, Active/Archived filter, Mark-all-read. Backend admin.py: `bug` added to `_COLLECTIONS`, `/admin/counts` now returns `{dmca,contact,bug,total}` (bug in unread total → nav badge), `GET /admin/bug`, `POST /admin/bug/update`, `POST /admin/bug/read-all`.

## Bug reports — auto-captured client context (2026-07-18)
- Bug submissions now attach a `context` object captured automatically (no extra user fields): `app_version`, `user_agent` (browser/OS), `viewport`, `screen`, `language`, and `last_page` (the route the user was on before opening Support).
- `lib/bugContext.js collectBugContext()` builds it; `SupportPage` merges it into `POST /api/support/bug`. `NavigationManager.jsx` now tracks the previous route into `sessionStorage['pg-prev-path']` so `last_page` reflects where the bug happened.
- Backend `BugRequest.context: Optional[Dict[str,str]]` + `_clean_context()` (≤12 keys, values ≤1000 chars) stored on the record. Admin bug items render an "Auto-captured" block (`admin-bug-context-{id}`) listing each key/value.
- Verified via curl: context persists and returns intact; frontend compiles clean. (Bug/admin flow itself already covered by testing agent iter59.)

## Demo/persona vehicles — real photos + vehicle descriptions (2026-07-18)
- **Bug**: seeded demo-account + persona vehicles had `original_image` == `sprite_image` (so the photo/sprite toggle showed the sprite for both), and a single generic description that described the *sprite* ("A cel-shaded pixel sprite immortalizing this ride…") rather than the vehicle.
- **Root cause** in `recover_demo_garage.py`: it set `original_image = sprite_image` and used one `DESC` constant.
- **Fix**: added `PHOTOS` (real stock photo per vehicle, Unsplash/Pexels) and `DESCRIPTIONS` (vehicle-focused copy) dicts to `recover_demo_garage.py`; records now use `original_image=PHOTOS[sp]`, `sprite_image=SPRITES[sp]`, `description=DESCRIPTIONS[sp]`. Applied to LIVE data non-destructively (20 records: 10 demo + 10 personas) keyed by (make, model), preserving ids/sprites. Guest demo sessions clone from the demo account so they inherit the fix (existing guests self-prune <24h). NOTE: real user scans were never affected — services/ai.py already generates vehicle-focused descriptions; only the seed data was wrong.
- Verified end-to-end via GET /api/garage: photo != sprite, all 10 photo URLs return 200 image/jpeg, descriptions describe the vehicle.

## Scan result — before/after reveal slider (2026-07-18)
- Replaced the side-by-side (source photo | sprite) 2-column grid on the scan RESULT view with a single-window **before/after reveal slider** (`components/BeforeAfterSlider.jsx`).
- Photo (before) is an overlay clipped via `clip-path: inset(0 {100-pos}% 0 0)`; the sprite (after) is the base layer. Draggable handle (pointer + click + ArrowLeft/Right keyboard, `role=slider` with aria-valuenow). Starts fully on the photo (pos=100) then a brief entrance "peel" animates to ~82% so the handle + a sliver of sprite are visible, inviting the user to slide left and reveal their sprite. Respects `prefers-reduced-motion` (jumps straight to 82%).
- `ResultView.jsx`: shows the slider only when both `original_image` and `sprite_image` exist and vehicle is recognized; otherwise falls back to a single image / "sprite unavailable" message. Download/Share buttons + fan-art note remain below. Preserved testids `result-original` and `result-sprite` (now inside the slider). New testids: `before-after-slider`, `before-after-handle`.
- Verified: testing agent iter60 — 13/13 PASS end-to-end in demo mode with a real Gemini scan (single-window layout confirmed, starts at 82% photo side, pointer drag + arrow keys reveal the sprite, 0 console errors). NOTE: demo mode uses a pre-loaded DEMO_PHOTO; upload is disabled in demo.
- Verified: backend via curl (submit + all admin endpoints); testing agent iter59 — 28/28 frontend behaviors PASS (desktop dialog vs mobile drawer confirmed, bug flow, contact/dmca still work, admin bug tab full lifecycle, counts). Zero issues; test data cleaned up.

## Vehicle info page — per-vehicle descriptive blurb (2026-07-18)
- Added a brief paragraph describing the SPECIFIC scanned vehicle (color/finish, body/stance, wheels, distinctive features/trim/mods — NOT the background/environment), rendered ABOVE the existing generic make/model `info-summary` on the Garage vehicle-info overlay. Pure addition — the `/vehicle-info` summary flow is unchanged.
- Backend: new `CarRecord.vehicle_blurb` field; `services/ai.py generate_vehicle_blurb(clean_b64, car)` (Gemini VISION_MODEL, prompt forbids describing background/surroundings); `GET /api/garage/{id}/blurb` (garage.py, declared before `/garage/{id}`) — owner-scoped, returns cached `vehicle_blurb` or lazily generates from `original_image` (handles data-URL for real scans AND http object-storage URLs for demo, fetched via httpx), caches on the record. GET (not POST) so it isn't blocked by demo-readonly; skips generation for guests (relies on seeded blurbs).
- Demo/persona: hand-written `BLURBS` per vehicle added to `recover_demo_garage.py` and applied to the 20 live records; guest demo sessions inherit them via cloning.
- Frontend `VehicleInfoOverlay.jsx`: new effect fetches the blurb per `item.id` (cached in a ref), renders `info-vehicle-blurb` (italic + left primary-accent border) above `info-summary` with a 'Describing this vehicle…' loading state (sentinel: null=loading, ""=none, text=show).

## Vehicle blurb — combined into the scan recognition call (2026-07-18)
- Per user request, moved the per-vehicle blurb generation INTO the existing scan recognition call to avoid a separate AI call. `recognize_car` (services/ai.py) now returns an extra `photo_description` key (2-3 sentence paragraph about the specific pictured vehicle; prompt forbids background/surroundings AND camera angle/framing/"photo/shot"). It stays distinct from the existing generic one-line `description`. `scan.py` stores it as `vehicle_blurb` on the record at scan time. → New scans incur ZERO extra AI calls for the blurb.
- The encyclopedic `info-summary` still comes from the separate, unchanged `/vehicle-info` call (as before).
- Frontend `VehicleInfoOverlay`: now uses `item.vehicle_blurb` directly (no request) when present; only falls back to `GET /api/garage/{id}/blurb` for LEGACY records scanned before this change (that endpoint + `generate_vehicle_blurb` remain as a lazy backfill; skipped for guests).
- Verified: real combined recognition on an orange Lamborghini Huracán produced accurate, distinct paragraphs — description: "…mid-engine supercar…naturally aspirated V10…"; photo_description: "…bright orange paint…gloss-black multi-spoke alloy wheels…Pirelli tires…orange brake calipers…" (no photo/angle references after prompt tightening). Frontend compiles clean.
- Seeded an admin test record: `backend/seed_admin_test.py` runs the real recognition + sprite on the Huracán photo and adds a collected+owned record to the admin garage (darkeyedjunco510@icloud.com) so both paragraphs can be reviewed on the vehicle info page.

## Vehicle-info cache — generation/year-range aware (2026-07-18)
- Kept `/vehicle-info` lazy + globally cached (NOT folded into scan — it's make/model-level and already efficiently shared), but made the cache **generation-aware** so distinct production ranges get distinct encyclopedia entries (e.g. 1980 F-150 vs 2021 F-150).
- `generate_vehicle_info` (services/ai.py) now also returns `year_range` (the production range of the generation containing the queried year, e.g. "2015-2020" or "2021-present").
- `routes/vehicle.py` rewritten: cache docs now store `make_model_key`, `year_range`, and numeric `year_start`/`year_end`. On read, it reuses a cached entry only when the requested year falls within a stored generation's range; otherwise it generates a new entry. Year-less requests reuse any prior entry for the make/model. Stale old-format cache docs (23) were cleared.
- Frontend `VehicleInfoOverlay` client-side cache key now includes the year (`make|model|year`) + `item.year` in effect deps, so different generations aren't mixed within a session.
- Verified via curl: F-150 2021→gen "2021-present" (new); 2022→cache hit; 1980→new "1980-1986"; 1983→cache hit; 2005→new "2004-2008"; no-year→reuses. All correct. Frontend compiles clean.

## Generation label + generation-specific blurbs (2026-07-18)
- `generate_vehicle_info` now also returns a `generation` label (e.g. "1st generation", "7th generation (S650)"; empty for models without named generations); stored in the vehicle_info cache doc and returned by `/vehicle-info`.
- Frontend `VehicleInfoOverlay` renders a `info-generation` pill under the year showing "{generation} · {year_range}" once info loads.
- Blurb is inherently generation-specific (generated from the scan photo at scan time, stored per-record). Reinforced the `recognize_car` photo_description + fallback `generate_vehicle_blurb` prompts to reflect THE specific generation/model-year shown and NOT generalize across other generations; also now forbids inferring country/location/registration from license plates/badges.
- Verified via curl: Ford Mustang 1967→"1st generation · 1965-1973", 2024→"7th generation (S650) · 2024-present", 1968→same 1st-gen (cache hit).
- Seeded admin garage (darkeyedjunco510@icloud.com) with TWO Mustang generations (1967-1968 + 2024) via real recognition+sprite — distinct, clean, generation-specific blurbs confirmed. Also has the earlier Lamborghini Huracán seed. Scripts: `backend/seed_admin_generations.py`, `backend/seed_admin_test.py` (all seeds marked `seed_admin_test:True`).

## Multi-generation collecting — Bloodline badges + info counter (2026-07-18)
- **Base-model recognition**: `recognize_car` now returns `model` as the CORE model name only (no trim/variant/edition — e.g. "Mustang" not "Mustang GT"/"Dark Horse"; "911" not "911 GT3") plus `year_range` + `generation`. `scan.py` stores `year_range`/`generation` on each record (CarRecord fields added). This keeps different generations of the same model grouped. (Blurb still describes the specific trim from the photo.)
- **Badges** (badges.py): new tiered `gen_2` "Bloodline" (silver), `gen_3` "Dynasty" (gold), `gen_4` "Full Lineage" (diamond). `_generation_badges()` groups a user's records by (make, model) and counts distinct `year_range`; max ≥2/3/4 → respective tier. Added `year_range` to `services/gamification.py _REC_FIELDS` (required for eval).
- **Info-page counter** (VehicleInfoOverlay): `info-generations-collected` chip ("N generations collected", GitBranch icon) shown when the user owns ≥2 distinct year_range of the current make+model (computed client-side from `records`). Sits beside the `info-generation` pill.
- Frontend BadgeCard: added `GitBranch`/`Dna` icons + `data-earned` attribute for testability.
- Verified: testing agent iter62 — 6/6 PASS full e2e (registered fresh account, 2 real Mustang scans → base "Mustang" recognition, distinct generation pills "1st gen · 1965-1973" vs "7th gen (S650) · 2024-present", "2 generations collected" chip on both, Bloodline earned/silver with Dynasty+Full Lineage locked, 0 console errors, account cleaned up).
- Admin garage seeded with two Mustang generations (1967 + 2024) for review; `backend/seed_admin_generations.py`. NOTE: real-world trims could still occasionally recognize as a non-base model string, which would fragment grouping — monitor.
- Verified: curl (seeded blurb returned; live AI generation on a non-guest record produced accurate vehicle-only text; `/vehicle-info` untouched) + testing agent iter61 — 7/7 PASS (blurb above summary in DOM for all vehicles, per-vehicle content, distinct styling, updates on next/prev, 0 console errors).
## Per-vehicle-type Sprite Backgrounds — full scenic redo + sprite separation (2026-06 fork, current session)
- **All 45 sprite backgrounds regenerated** (3 per each of 15 vehicle types) as cozy cel-shaded pixel-art SCENES in `/app/backend/assets/sprite_bgs/` (bg_{slug}_1/2/3.png, 1024x1024). Each scene keeps an OPEN/uncluttered CENTER so the vehicle sprite reads clearly; detail only around the edges.
  - Scenes: car(city street/mountain road/coastal), motorcycle(canyon/desert hwy/night street), scooter(cobblestone old-town/promenade/plaza), bicycle(park path/country lane/beach boardwalk), truck(construction yard/farm road/desert hwy), van(suburb/campsite/loading street), bus(bus-stop street/downtown ave/coastal town), utility(depot/roadside worksite/storage lot), tractor(plowed field/red barn/orchard), recreation(snowy forest track/beach/park path), boat(marina dock/open sea/lakeside), airplane(tarmac+tower/open sky/grass airfield), helicopter(rooftop helipad/alpine clearing/coastal pad), train(station platform/city subway/mountain rail), other(garage/courtyard/meadow).
  - IMPORTANT: the previous session's scenic images were approved in conversation but were NEVER saved to disk in this environment (types 1-11 were still the original textured placeholders, several were byte-identical duplicates). This session regenerated + downloaded ALL of them. Verified: 45 unique files, 0 md5 duplicates, all >100KB.
- **Sprite separation treatment**: `composite_on_background` (services/sprites.py) now draws a soft GaussianBlur contact shadow derived from the sprite's own alpha (offset ~1.2% down, 45% opacity) BEHIND the sprite so it always separates from any background. Applies to all new scans AND re-composites.
- **Demo + persona showcase re-composited**: `backend/recomposite_showcase.py` (idempotent) rebuilds sprite_image for all demo-account + persona vehicles (27) from their stored `sprite_transparent` cutout onto their type's current bg + new shadow. Run: `python backend/recomposite_showcase.py`.
- Verified: direct composite render montage (Porsche/Ford/boat/Vespa) + live demo garage screenshot — sprites separate cleanly on scenic backgrounds, no interference. Backgrounds are used server-side for compositing only (frontend renders the stored data URL), so no restart/asset-serving change needed.

## 2026-07-23 — Security hardening, route privacy, account cleanup (current session)
- SECURITY AUDIT: location privacy confirmed sound (server-side coord fuzzing, no exact-coord retention). Fixed HIGH: owner-private vehicle `notes` was leaking to all viewers via /api/feed, /api/map/points, /api/public/scan — now excluded cross-user (public/scan returns notes only to owner).
- PRIVATE ROUTES: new "private" visibility (owner-only, GET 404s non-owners); new routes DEFAULT to Private. 3-way visibility UI (Private/Unlisted/Public) in save dialog + detail + cards. Vehicle notes now show a "Only you can see this" pill; route notes show a "visible when shared/public" helper.
- ACCOUNT CLEANUP: demo@pixelgarage.app + all guests purged (preview); demo seeding disabled (ADMIN_EMAIL/PASSWORD blanked). Only founder admin remains. Guest demo-mode kept (24h auto-prune). Prod cleanup steps + reusable script /app/scripts/cleanup_demo_accounts.py — see CHANGELOG 2026-07-23.
- OPEN P3 (from audit, not yet done): moderation fails-open on API outage; no CSRF token (mitigated by SameSite=Lax); /api/media public proxy (safe via random UUIDs).

## 2026-07-25c — Second security-audit follow-ups (DONE, testing agent iter120 11/11)
- Forgot-password per-IP throttle (8/60min) + 90s per-email cooldown; enumeration-safe (checked before DB lookup). See core/ratelimit.py, routes/auth.py.
- Global security response headers via server.py `security_headers` middleware (nosniff, X-Frame-Options DENY, HSTS, Referrer-Policy, conservative CSP).
- Email unsubscribe split: GET = non-mutating confirmation page, POST = mutation (RFC 8058 one-click). routes/profile.py + services/email.py `unsub_headers()`.

## 2026-07-25d — Auth UX/security follow-ups (DONE, testing agent iter121 9/9)
- Enumeration hardening: register always returns generic {status:'verification_sent'} (no 409); existing → send_account_exists_email. routes/auth.py.
- New-device login alerts: signed 'pg_device' cookie + known_devices; first device silent, later devices email a "New sign-in" alert with a login-free "That wasn't me" (GET confirm → POST revoke-all + reset link). services/security_alerts.py, auth.py token helpers, routes/auth.py not-me endpoints.
- Reset Link Rescue (frontend): resend button + 60s cooldown "already sent" note. AuthPage.jsx.
- Fixed auth.py signing-secret bug (read env before load_dotenv → weak fallback); now imports RESEND_API_KEY from core.config.

## 2026-07-25e — Password strength (DONE, testing agent iter122 4/4)
- Server-authoritative weak-password gate (core/passwords.py) on register + reset-password + change-password: min 8, common list, no email/name substring, no all-same/sequence. RegisterRequest min_length 6→8.
- reset-password peeks token before strength check so a weak pw doesn't burn the single-use link.
- Frontend live meter components/PasswordStrength.jsx wired into register/reset/change (UX + client submit gate).
- REMAINING audit P3 (NOT requested): theoretical stored-image SSRF DNS-rebinding (own record only, response not returned). Deferred.

---
## Payments: Paddle LIVE (as of 2026-07-26)
- Billing model: recurring subscriptions (monthly/yearly), 2 tiers — Pro ($5.99/mo, $59.90/yr) and Supporter ($9.99/mo, $99.90/yr). Pricing page /subscribe (/pro redirects). Success -> /welcome.
- ENVIRONMENT IS NOW LIVE in preview repo .env (PADDLE_ENV=production, api.paddle.com, live key/token/webhook secret, live price IDs). Frontend price IDs are env-driven (REACT_APP_PADDLE_*_PRICE_ID).
- Entitlements granted server-side ONLY by verified webhook (HMAC + Paddle IP allowlist). Events handled: transaction.completed, subscription.canceled, adjustment refund/chargeback. Manage/cancel via Paddle customer portal (/api/payments/portal). Retain pwCustomer wired via stored paddle_customer_id.
- OUTSTANDING before real customers can pay (USER actions in vendors.paddle.com): (1) submit pixelgarage.net under Checkout>Website approval; (2) set Default Payment Link to live checkout page on approved domain; (3) complete business/KYC verification; then DEPLOY, and run 1 real live purchase + verify /welcome grant + test cancel + refund-revoke.
- Note: checkout overlay will NOT load on the preview domain (not Paddle-approved) — expected; prices/webhooks/policies are testable.

## Diecast/toy vehicles — 16th vehicle_type (2026-08-15)
- Scanning diecast/toy vehicles was considered as a feature but limiting it to "original
  designs only" (not recreations of real vehicles) turned out infeasible to verify reliably
  from a photo — no ground-truth source distinguishes a stylized diecast from a licensed
  replica. Decision: allow all diecasts, but clearly demarcate them as their own
  `vehicle_type` ("Diecast") rather than trying to auto-classify originality.
- AI recognition (`services/ai.py`) still identifies the real make/model/year a diecast
  depicts; only `vehicle_type` flags it as a toy. Diecast appears in Community feed/Map like
  any other type. Gets its own tiered scan-count badge track (`type_diecast_*`) but is
  excluded from the real-vehicle rarity/diversity economy: rarity scoring & badges, make/
  model-diversity badges, marque-club badges, and their XP. See CHANGELOG 2026-08-15 for the
  full file list, including two same-session fixes to parallel un-taxonomy-synced diversity
  computations (community "Rarest Finds" spotlight, Profile unique-makes/models stat) found
  during manual verification.

## Re-platformed onto Emergent (2026-12-05)
- Object storage: Cloudflare R2/boto3 -> Emergent managed object storage (services/storage.py). Admin storage-usage stats report "not available" (no listing API).
- Shared AI: Emergent universal key via emergentintegrations (gemini-3-flash-preview text/vision, gemini-3.1-flash-image-preview sprites). Per-user BYOK keys still use google-genai.
- Restored "/" -> "/home" redirect (was 404).
- Security fixes from review: stray POST /account/reset-data route on the _reset_data(uid) helper removed (allowed wiping other users' data); /api/map/points no longer returns private notes.
- Generated SECRET_KEY, VAPID, MFA, backup and BYOK encryption keys in backend/.env. APP_URL defaults to https://pixelgarage.net.
- PENDING user keys (skipped): Paddle (backend + frontend), RESEND_API_KEY, OPENAI_API_KEY, REDIS_URL, BOOTSTRAP_ADMIN_EMAIL.
- Open review items: email verification/reset report success while Resend missing; moderation fails open without OpenAI key; account deletion doesn't cancel Paddle subscription or purge events/follows; sprite failure still saves scan.
- 2026-12-05 Email fallback: GET /api/auth/email-status; register/forgot-password/resend-verification return 503 {code:"email_unavailable"} when RESEND_API_KEY unset (config-level, no enumeration); unverified login shows "can't send link" message. AuthPage shows EmailUnavailableNotice on Register + Reset screens.
- 2026-12-05 Payments removed: Paddle/Pro/Supporter subscriptions, AdSense ads, refund/subscribe/welcome pages deleted. Scanning + AI write-ups require user's own Gemini key (Owner = BOOTSTRAP_ADMIN_EMAIL uses app key). Background AI (news dedup, background moderation, encyclopedia) on app key. Supporter = admin-granted badge (users.supporter_badge, POST /api/admin/users/supporter). Legal pages updated. BYOK image model fixed to gemini-3.1-flash-image-preview; Settings has Replace key.
- Open: old Paddle subscribers on previous host must be cancelled in Paddle dashboard; BOOTSTRAP_ADMIN_EMAIL still unset.
- 2026-12-05 Encyclopedia: new entries generated on the requesting user's own Gemini key (Owner falls back to app key); cached entries free for all; no key -> key_required response + 'Add my key' card in VehicleInfoOverlay.
- 2026-12-05 Key Setup Guide: /guide/gemini-key (KeyGuidePage + components/keyguide/*) — 5 illustrated steps (sign in, create key, billing for sprites, copy, paste). Linked from Scan own-key card and Settings key form. Google image generation has no free tier, so copy says sprites cost Google a few cents each. Reverted BYOK GOOGLE_IMAGE_MODEL to gemini-3.1-flash-lite-image (valid per Google docs; earlier review finding was wrong).
- 2026-12-05 Free-key flow: scans on a BYOK key without Google billing save photo-only records (sprite_status="needs_billing"); ImageBillingRequired detected from Google 429 "limit: 0"/free_tier or billing 400/403. User flag sprites_billing_off + sprites_checked_at skips image calls for 24h; cleared by POST /api/profile/gemini-key/sprites-recheck, new key save, or a successful sprite. Notices on Scan page, result view, Settings (SpriteBillingNotice). Community/feed/map/leaderboards (known_filter, KNOWN_FILTER, rarity counts) now include photo-only vehicles (filter on vehicle_type instead of sprite_image).
- 2026-12-05 Sprite Later: POST /api/garage/{id}/sprite (owner of record, needs own key or Owner) runs sprite generation in background from stored photo (sprite_status generating -> ok|needs_billing|failed, stale after 180s); frontend MakeSpriteButton in VehicleInfoOverlay polls GET /api/garage/{id}. Photo Card Style: PhotoCardFrame (retro frame + "Photo card" label, CSS .photo-card-*) on photo-only items in Gallery, FeedCard, VehicleInfoOverlay, ResultView.
- 2026-12-06 Storage back on Cloudflare R2 (boto3, STORAGE_* secrets). STORAGE_ENDPOINT_URL strictly validated (https://<32hex>[.eu|.fedramp].r2.cloudflarestorage.com, no slash/path) else storage disabled + health "down". Real deletion: vehicle delete, reset-data, account delete, admin user delete, avatar replace (own avatars/{uid}/ only, after save) remove R2 objects; media proxy cache evicted on delete, Cache-Control 1 day, 304 only if object still exists. Usage gauge from bucket listing vs OBJSTORE_QUOTA_MB=10240. Public profile owned vehicles include photo-only.
- Publishing steps progress: 1 data (none) ✓, 2 Resend ✓, 3 Owner email ✓, 4 Paddle closed ✓ (closure email sent), 5 domain (after publish: apex + www→apex), 6 balance (later), 7 OpenAI moderation ✓, 8 Owner 2FA (after publish), 9 legal ✓, 10 checklist ✓, 11 Redis (pending), 12 AdSense, 13 review suggestions, 14 readiness check + clean preview DB (preview data copies to prod on first deploy!).
- Open review items: share-card images (shares/ prefix) not purged on account deletion; delete failures are best-effort (logged).
- 2026-12-06 Share image cleanup: share renders stored under shares/{owner_uid}/; render_cache rows with media keep (no TTL, expires_at) and old render file deleted on re-render; purge_share_renders() on vehicle delete, reset-data, account delete, admin user delete; USER_MEDIA_CATS includes shares. Delete retry: failed/partial R2 deletes queued in media_deletions, retried by background loop (backoff 1m→24h, 8 attempts) then ops alert "Photo deletion failed after retries".
- 2026-12-06 Redis (Upstash rediss://) connected: used for community/feed/leaderboard caches, news rate gates, AI concurrency semaphore (login lockouts/rate limits live in MongoDB). R2 re-verified after user changed values. Fixes: vehicle delete + reset-data also purge garage collage render; inline share fallback drops stale media_url; media cache eviction after R2 delete.
- 2026-12-06 Security: Owner/admin via BOOTSTRAP_ADMIN_EMAIL only when email_verified; profile can't switch to owner email. Confirm-before-apply email change for all users (services/email_change.py, db.email_changes hashed tokens, 24h): PUT /api/profile email -> pending_email + confirm link to new + notice w/ cancel link to old; POST /api/auth/confirm-email-change, /api/auth/cancel-email-change (token-auth, allowlisted), POST /api/profile/email-change/resend (60s cooldown), DELETE /api/profile/email-change; confirmed -> email_verified True + old address notified. Frontend: /confirm-email-change page, ProfileEditor pending notice (resend/cancel), /login?forgot=1 opens reset.
- 2026-12-06 Review fixes (all except F, which is intentional anti-enumeration): A account delete cascades events/follows/reactions/notifications/checkins/push/email_changes; B owner_locked blocks share/route/event/ics/garage-share; C logout detaches push + reaction cache resets per user, subscribe reassigns endpoint; D not-me page honest when reset email can't go; E note moderated before collect (detail.code note_rejected); G outbox expires_at -> status expired (reset 1h, verify/email-change 24h), admin filter; H key_problem() -> error_code own_key + Update key toast; I record inserted before job done; J /register,/signup redirect; K bell badge = new since last open (localStorage per user); L LoadError retry panels (garage, feed, encyclopedia list/detail); M indexes. Email change: resend keeps cancel link, atomic confirm claim, confirm clears reset tokens.
- Open from iteration_5 report: scan provider errors partly masked in recognize/sprite (BUG-123), confirm page auto-posts on load (BUG-144), lock doesn't hide already-known /api/media URLs (BUG-125), routes tab error state (BUG-124), plus smaller items.
- 2026-12-06 Own-key errors: UserKeyProblem (gemini_client) raised by recognize_car/generate_sprite on user-key rejection/quota; scan job error_code own_key; sprite-only failure keeps photo with sprite_status key_problem + sprite_error (KeyProblemNotice, MakeSpriteButton toast). ConfirmEmailChangePage requires a button press (no auto-POST). WelcomeTour: new "Bring your own AI key" step (TourKeyStep: inline key save + guide button), shown only to non-owner users without a key; last button "Get my free key" -> /guide/gemini-key when keyless; Discord kept.
- 2026-12-06 Background-idea relevance check (moderate_scene_prompt) now runs on the member's own Gemini key; Owner still on app key. Only news dedup uses the Emergent key for other members' activity.
- 2026-12-06 Per-scan 'Make a pixel sprite' switch (SpriteToggle above BackgroundPicker; picker hidden when off; locked when billing off). RecognizeRequest.make_sprite; saved as users.preferences.scan_make_sprite (default on). Skipped scans get sprite_status 'skipped' + Make sprite button on result screen. Preview app URL is the REACT_APP_BACKEND_URL host (emergent-homecoming--8rd4hnlu), use it for screenshots.
- 2026-12-06 Capture flow: nav "Capture" (/capture; /scan redirects). After photo, CaptureModeChooser: Scan with AI (unchanged flow; keyless sees OwnKeyPrompt) or Enter details myself (ManualEntryForm + PlateBlurTool drag-to-blur; POST /api/capture/manual: moderation, EXIF upright + metadata strip, blur, scanned=false, sprite_status skipped). Manual entries count everywhere. ScannedTag on Gallery, FeedCard, VehicleInfoOverlay, ResultView (scanned !== false). POST /api/garage/{id}/scan-photo (ScanPhotoButton) runs AI on saved photo, replaces details, scanned=true.
- Open (iteration_6): no way to edit manual details after saving (BUG-146); make/model suggestions not wired (BUG-147); scan-photo doesn't recompute badges/XP (BUG-152); manual form lacks body style/generation for some quests/badges (BUG-153/164).
- 2026-12-06 Removed retro PhotoCardFrame overlay entirely (component + CSS) per user's earlier request; photo-only vehicles show the plain photo.
- 2026-12-06 Diecast: encyclopedia pictures same-kind only (_representative_images keyed by toy flag); toys complete only scan_any/scan_owned/scan_type/diecast quests; new quests scan_type:diecast, diecast_trait:mint-in-box|treasure-hunt, diecast_maker:hot wheels|matchbox; collector fields toy_maker/scale/series/designer/number (AI prompt, manual form, PUT /api/garage/{id}/toy-details, ToyDetails panel in overlay + result); toy maker filter (GET /api/diecast/makers?scope=mine|community, toy_maker param on /garage and feed, ToyMakerFilter chips when type=Diecast). Item 6 already true (community type chips show Diecast; only 'rarest type' skips it).
- 2026-12-06 Garage 'Toybox' tab (category toybox): same grid limited to Diecast (+toy maker chips); Vehicles tab passes exclude_type=Diecast to /api/garage and its count excludes diecasts; type filter hides Diecast in Vehicles. Profile totals and community feed unchanged (user choice).
- 2026-12-06 Data export rebuilt: POST /api/account/export starts background job (services/data_export.py: temp-file zip, image fetches via run_io, upload to R2 exports/{uid}/), GET /api/account/export status, GET /api/account/export/{id}/download streams from R2; 1 per 24h per account (failed ones don't count), file kept 24h then deleted; 'exports' in USER_MEDIA_CATS; DataExportButton in Settings.
- 2026-12-06 Security fixes: /api/media serves only image categories (originals/sprites/avatars/events/shares) and image/* content; exports only via signed-in download. /api/vehicle-info (guest-allowed) now CSRF-checked whenever a session cookie is present (_CSRF_FOR_SIGNED_IN in server.py). Pending: BACKUP_ENCRYPTION_KEY (user to supply via secure form).
- 2026-12-06 REVERTED per user: diecast collector details (toy_* fields, AI prompt, edit route, manual form fields), toy maker filter (/api/diecast/makers, toy_maker params), collector quests (diecast_trait/diecast_maker), Toybox garage tab (exclude_type). Existing toy_* values erased. KEPT: encyclopedia same-kind images, toy quest limits, 'Collect a diecast' quest.
- 2026-12-06 iteration_7 fixes: manual capture rejects save if marked plates couldn't be blurred; export fails (slot freed) if any stored image can't be read; missing export file frees the daily slot (slot_freed); export worker won't upload/keeps no file for deleted accounts; admin delete clears data_exports. Open: export download UI on missing file (BUG-177), periodic sweep of expired exports (BUG-174), encyclopedia overlay cache key toy vs real (BUG-181).
- 2026-12-06 VehicleInfoOverlay info cache key + effect deps now include toy/real kind (vehicle_type), so toy and real encyclopedia facts never cross over.
- 2026-12-06 Owner AI exemption REMOVED: Owner must save own Gemini key like everyone (scan, vehicle-info new entries, garage blurb, make-sprite-later, scan-photo; scan_limit_for no longer owner-aware). Only background news dedup uses EMERGENT_LLM_KEY. Owner still keeps admin/owner privileges.
- 2026-12-06 Step 14: readiness check PASS after fixes (CORS '*' with credentials off, RESEND_FROM quoted, TTLs removed for scan_events/scan_jobs/security_events/ops_events/email_outbox/render_cache/blocked_ips via _drop_ttl, scan_events refunded flag, media_deletions status done, digest aggregations, outbox bodies stripped after purge_at). .env stays git-ignored (all keys in secret store). Preview test data deleted (tester/admin accounts + their sessions/notifications/outbox/security/ops logs). Next: publish, connect pixelgarage.net + www redirect, Owner registers + MFA + adds own Gemini key.

## 2026-12-06 Security audit hardening
- Security audit PASS (no Critical/High/Medium).
- CORS_ORIGINS pinned to https://pixelgarage.net,https://www.pixelgarage.net (was *).
- /api/geo/* uncached lookups capped at 60 per 10 min per IP (geo_rate_events, TTL 30 min).
- Deploy still pending first-deploy 50 ECU confirmation.
- 2026-12-06: theme-color meta now follows active theme background (ThemeContext.jsx) so iPhone Duo folded-view side strip / browser chrome blends with the theme.

---
## Platform expansion: Native mobile app (2026-12 fork)
PixelGarage now spans **web + backend + mobile**. A native Expo/React Native app lives in `/app/mobile`, reusing the shared FastAPI backend via token (Bearer) auth (`X-Client-Platform: mobile` → `session_token` in body). User direction: a REAL native app, closest-possible replication of the web app, with Admin included on mobile.

Phase 1 shipped & tested: auth (login/register/verify/forgot/MFA), Home, Capture (AI BYOK + Manual → collect), Garage (+detail), Community feed, Map, Profile, Settings, Gemini key, Badges, Admin (Overview + Users). Brand mirrors web (sunset/midnight themes; Fredoka/VT323/Nunito fonts).

Phase 2 shipped & tested: Drive tracking (My Drives list, live-GPS Record screen, route detail), Discover hub (Encyclopedia list+detail, Events list+detail with interested/check-in, Hunts), and Social (public profiles with follow/unfollow, tap-through from the feed).

Phase 3 shipped & tested: Share Cards (polaroid for a car + collage for the garage via OS share sheet), Notifications Center (in-app alerts with unread bell badge), and a Theme Switcher (web's base + unlockable color themes, applied app-wide and persisted on-device).

Phase 4 shipped & tested: quest reroll, Leaderboards (6 boards), Followers/Following lists + follow toggle, first-run Onboarding, Save-share-to-Photos (camera roll), and the full Admin dashboard (Overview, Users, Inbox, Security, News, System). Mobile now has near-complete parity with the web app.

Only remaining item: PUSH NOTIFICATIONS — requires Firebase google-services.json + a native build (Publish); cannot run in Expo Go / web preview. See CHANGELOG.md "2026-12 (fork)" for full detail.

## Web-only Full Stack job setup (2026-12-11)
- Preview running in the new job; mobile folder removed; all integration secrets provisioned (R2, Redis, OpenAI moderation, Resend).
- Fixed: moderation now runs before Collect publishes and before Render saves detail edits; preview APP_URL set.
- Open (from testing iteration_8 review): artwork regeneration deletes old art before the new one is ready; moderation treats a missing key / empty response as approval; logout ignores server failure; registration UI says check inbox even if Resend rejects.
- 2026-12-11: Moderation fails closed on missing key / unclear response; reference images always moderated.
- 2026-12-11: Encyclopedia/vehicle-info AI entries moderated before save. Open: AI recognition text fields + rendered artwork images not moderated.
- 2026-12-11: Finished artwork images + AI recognition text moderated (fail closed) before saving.

## Edge-case policy (user preference, 2026-12)
- Do NOT suggest or fix rare edge cases / races / hardening at all (not even as brief mentions). Only exception: a true security risk (e.g. data exposure, account takeover, unauthorized access) - raise those. The owner handles other edge cases if they show up in normal use.

## Standing rules carried over from retired docs (2026-12-12)
- WEB-ONLY app (Art Garage, artgarage.app). Do NOT reintroduce any mobile/Expo code or a /mobile folder (it broke Emergent deploys; was why this job was created).
- Git: the owner saves directly to the GitHub repo from Emergent ("Save to GitHub"); there is no branch/PR requirement. CI workflows in .github/workflows run on pushes.
- DOCS UPKEEP (standing rule): keep memory/CODE_ATLAS.md and README.md current — update them in the same change whenever a route file, service, page, context, folder, DB collection, art style, integration or preview-vs-production behaviour is added, removed or renamed.
- REACTIONS (owner 2026-12-12): members can't react to their own vehicles/routes (server 403 + read-only counts in the UI). Existing self-reactions were left in place.
- BUTTON STYLE (standing rule, owner 2026-12-12): every new or changed button uses the app's standard classes from frontend/src/index.css — never one-off custom button styling unless the owner explicitly approves it. Main/structural actions: `btn-primary-cozy` (filled, the main choice) or `btn-ghost-cozy` (secondary, e.g. Cancel/Back/Regenerate), sized like siblings (typically `flex items-center gap-2 px-4 py-2 text-sm` in action rows). Compact inline actions (share, chips, view-on-map): `btn-pill-cozy` + caller padding/text size. Artwork/photo/garage/profile share buttons all use `SHARE_BTN` from `lib/shareButton.js` (owner 2026-12-13). Buttons in the same row share the same tier and size. Destructive actions (delete/remove/stop): `btn-danger-cozy` (owner kept Settings Reset data / Reset progress / Start fresh as their teal style). On/off toggles: `btn-toggle-cozy` + `is-on` when on (plain off, filled orange on — the "Mark as owned" look; owner choice 2026-12-12). Left as-is by design: icon-only buttons, chips/picker swatches, slider handle, Support page cards, map "Near me" toolbar tab, license-card Edit (sits on the coloured card), muted text links like Clear all. Highlighted placements are owner-approved only. Approved so far: scan results Render artwork = `btn-primary-cozy`, Collect = `btn-secondary-cozy` (theme secondary colour); render results Collect = `btn-primary-cozy` (main action there); empty-state create CTA (Capture a vehicle / Log a route / Host an event) = `btn-primary-cozy`; map empty state shows all three with only Capture highlighted (2026-12-13).

- Open production check: confirm TRUSTED_PROXY_HOPS (=3) is right — after a couple of failed logins from a known public IP, Admin -> Security Events should log that real IP (not an internal/Cloudflare IP); adjust and redeploy if not.
- Retired/deleted docs: WEB_ONLY_HANDOFF.md, CLAUDE.md, memory/ACTION_ITEMS.md (Paddle go-live items obsolete: Paddle removed from code), memory/VERIFY_CHECKLIST.md, memory/POST_DEPLOY_SMOKE_TEST.md, cross_platform_blueprint.md.
- 2026-12-12: Mythic rarity tier added (95–100). See CHANGELOG.

## Toy & Fictional labels replace the Diecast type (2026-12-13)
- Supersedes "Diecast — 16th vehicle_type" above. `is_toy` / `is_fictional` booleans on car_records; vehicle_type is always the real kind depicted (15 true types).
- Toy rarity = rarity of the toy itself (kind "toy"), half rarity XP; fictional replicas rated on the physical object. Neither counts toward real rarity badges, rarest spotlights, type badges, Master of All Machines (15), make/model diversity, weekly challenges or spotlights.
- Badge tracks: Toy 1/5/15/30 (ids type_diecast_* kept), Fictional 1/3, Chase Piece (Epic+ toy), Super Treasure (Legendary+ toy). Quest "Collect a toy".
- Encyclopedia: toy (type_key "diecast") and fictional (type_key "fictional") are versions inside the real model; invented fictional vehicles use franchise as make. Real-model fictional cars: real make/model, fictional name in trim.
- Garage/Community: type filters include toys/fictional; new "Real, toy or fictional" filter (`kind` param, `/garage|feed/kind-counts`). Toy/Fictional pills on result, overlay, encyclopedia; "Car · Toy · 1967" card subtitles. Manual entry has toy/fictional toggles.
- Startup migration `_migrate_diecast_type` (server.py): Diecast records/entries -> is_toy + real type from same make/model, else Car. Idempotent, no deletes.
- Replica flag deliberately left out (AI can't reliably tell).

## Visibility controls (2026-12-13)
- Vehicles Public/Unlisted/Private (default Public); Events Public/Unlisted; Private profile = all vehicles/routes listed as Unlisted (owner_private flag), followers still see vehicles in Following feed. Existing items untouched.

## Visibility simplified (2026-12-13, supersedes above)
- Only Public / Private for vehicles, routes, events. Private = hidden from listings, link still works (old "Unlisted"). Private profile makes everything listed as Private; followers still see vehicles. Collect shows a confirm dialog: details lock in and can't be edited later (intentional).

## Card & info colour rules (2026-12)
- Primary: title highlight (vehicle model), icons, links, on-state toggles, primary actions.
- Secondary: dates and the lead fact in VT323 summary lines (route distance, event date/type); vehicle type line on cards stays muted.
- Muted: other meta. Map pin colours stay on the map. Deletes use btn-danger-cozy at the bottom of info screens; no trash icons on cards.
- Info layout: media (image/map) first, then title, date line, pills, actions, details, owner controls last.

## Comments (2026-12)
Flat comments on Community vehicles, routes, events and event photos; @mentions, host updates, hearts, reports, blocking, badges and weekly Community activity. Heart is the only reaction.

## Vehicle Info in Community (2026-12-14) — current behaviour (supersedes older flip-card, owner-private-notes and "no comments on the owner's vehicle screen" entries above)
- Community vehicle cards no longer flip; tapping opens the Garage vehicle info page (read-only for visitors: driver credit, hearts, comments, Report, admin delete). Spotlight vehicles open it directly.
- Vehicle comments live on the info page and appear in both Community and Garage (removed from MediaPopout).
- Vehicle notes follow vehicle visibility and are moderated; pre-existing owner-only notes stay private until re-saved.
- Visitors see only the owner's public routes for a vehicle.

- Info image opens full size on tap; owner's Garage info page shows the heart total.
- Open review points (not yet addressed): Back button doesn't close the info page; failed route/legacy-note lookups show nothing instead of a retry; deleted vehicles leave their comments behind.
