# Art Garage — PRD

Current-state product document. History lives in `memory/CHANGELOG.md` (newest first);
code layout in `memory/CODE_ATLAS.md`; setup, settings and operations in `README.md`.
Last tidied: 2026-12-14.

## 1. Product summary

Art Garage (https://artgarage.app, formerly PixelGarage) is a web app for vehicle spotters.
Members photograph vehicles, AI identifies them (or they enter details by hand), and each
spot becomes a collectible artwork in one of many art styles. Members build a garage, earn
badges, XP and quests, share to the Community, record driving routes, host and join meetups,
and comment on and heart each other's posts. Visitors can browse without an account as
read-only guests.

Origin (2026-07-14): "Build an app that recognizes car make & model from an image, then
renders a clean, high-definition, cell-shaded pixel art sprite of the car in the image."
It has since grown into the multi-style collecting and community app described below.

## 2. Architecture and integrations

- **Web only.** React (CRA via craco, Tailwind, shadcn/Radix, TanStack Query) + FastAPI
  (Motor/MongoDB). All API routes under `/api`. Background jobs run inside the single
  always-on backend process (email outbox, news, scan cleanup, health checks, digests, backups).
- **Hosting:** production is published from this Emergent workspace to https://artgarage.app on a
  fresh Atlas database `ArtGarage` (2026-12-14); preview runs on Emergent's preview MongoDB.
  New-workspace publishing checklist: README §5b.
- **Images:** Cloudflare R2 (S3 API), served through `/api/media`; prefix `pixelgarage/` in
  production, `pixelgarage-preview/` in preview. No images are stored in MongoDB.
- **AI:** Google Gemini on each member's own saved key (BYOK, encrypted) for recognition,
  artwork, write-ups and encyclopedia entries. There is no app-owned Gemini key in production
  and no use of the Emergent universal key (see CHANGELOG 2026-12-11).
- **Moderation:** OpenAI moderation on the app key; fails closed (missing key or unclear
  answer = blocked) for text and images.
- **Email:** Resend (sender `notifications.artgarage.app`, inbox `info@artgarage.app`) through
  a durable outbox.
- **Cache / rate limits:** Upstash Redis (keys namespaced per environment).
- **Push:** browser Web Push (VAPID).
- **Auth:** email + password (hard email-verification gate), Google sign-in, HttpOnly session
  cookie + CSRF double-submit, TOTP two-factor (required for admins), new-device alerts,
  password strength rules, lockouts and rate limits. Bearer tokens are not accepted.
- **Admin:** `BOOTSTRAP_ADMIN_EMAIL` becomes admin once registered and verified; no admin
  password is ever seeded.
- **Preview vs production:** separate databases and security keys (SECRET_KEY, Fernet keys, MFA pepper, VAPID pair); shared R2 / Redis / Resend / OpenAI credentials with a per-environment R2 folder and Redis key prefix. Preview sends real email and runs real moderation, so test with example.com addresses only. In preview, mail only goes to `@resend.dev`, `PREVIEW_EMAIL_ALLOWLIST` (default `BOOTSTRAP_ADMIN_EMAIL`) and `ADMIN_INBOX`; all else is suppressed. See README §2.
- **Payments:** none. Paddle, Pro/Supporter subscriptions and AdSense were removed
  (CHANGELOG 2026-12-05). "Supporter" is now only an admin-granted badge.

## 3. Current feature set

**Capture & recognition**
- Capture from upload or camera; HEIC supported; EXIF stripped; plate blurring.
- Scan with AI (member's Gemini key) or "Enter details myself" (manual form + drag-to-blur plates); manual entries can be scanned later.
- Rejects non-vehicles and 2D depictions. 15 real vehicle types (Car through Spacecraft; Aircraft covers planes, helicopters, drones, balloons, gliders).
- Toy and Fictional are labels on top of a real type, with their own rarity, badges and quest.
- Scan results can be corrected (type, labels, details); label changes re-rate rarity. Collect asks for confirmation because details lock in.

**Artwork**
- Multi-style artwork engine (incl. the Technical family: Blueprint, Technical Cutaway, Exploded View, X-Ray View, Patent Drawing; Custom reference style).
- Background picker (presets, colour, from photo, AI Surprise); optional per scan.
- Garage renders are private drafts until Saved (Regenerate / Cancel / Save).

**Garage & vehicle info page**
- Garage tabs for vehicles, routes and events; search, multi-select Filter & Sort with live counts (type, kind, rarity, art style, visibility, spot-date sorts…).
- Rarity tiers Common → Mythic (AI score 0–100), tappable rarity pill and rarity guide.
- One vehicle info page opens from both Garage and Community (`VehicleInfoOverlay`): image (tap for full size), description/specs/lore, traits, routes, notes, hearts, comments; read-only for visitors (driver credit, Report, admin delete), editing controls for the owner. Phones get a bottom drawer.
- Vehicle notes follow the vehicle's visibility and are moderated; they live only on the vehicle (old owner-only note store removed 2026-12-14 — both databases started fresh).
- Phone/browser Back closes the info page (and its full-size image, report or render screen one layer at a time); failed routes, specs (30s deadline) and spotlight vehicles show "Try again". `?focus=` links open the info page; Back from a route returns to Feed / Discover / Garage.
- AI-estimated spec values carry an "estimated" label (vehicle info page + encyclopedia); signed-out visitors see cached specs and Garage Lore.
- Owners can render artwork for their photo-only vehicles from Community too.
- Deleting a vehicle, route, event or attendee photo (owner/host/uploader, admin, Reset data, account deletion, admin member deletion) removes its comments, comment hearts and comment/mention/host-update alerts and archives reports on them; a startup sweep removes any orphans.

**Community**
- Feed, Discover (spotlights, leaderboards, trends, Most discussed, Most loved event photo), News (RSS sources managed by admins), Following feed.
- Heart is the only reaction. Members can't heart their own posts.
- Flat comments with @mentions, hearts, pinned host updates, reports and member blocking.
- Visibility: Public or Private (Private = hidden from listings, link still works) for vehicles, routes and events; a private profile lists everything as Private.

**Routes, map & events**
- Record routes or import GPX; vibes, notes, weather; trending routes.
- Map of vehicles, routes and events with filters and Near me.
- Events/meetups: exact or approximate location (approx publishes a nearby-area name), cover photo, repeating events, ICS export, interest, check-ins, attendee photos with hearts, meet recap.

**Progress & engagement**
- Badges (100+), XP and levels, daily quests (one reroll per quest per day), weekly community challenge, holiday hunts and themes, Vehicle of the Week, seasonal leaderboards.
- Streaks (Phase 8): spotting streak (local days in a row with at least one collected vehicle; photo-only scans don't count; same rule as the 3/7/30-day badges) and quest streak (both daily quests done) are kept separate. Both show labeled side by side in the Home hero ("Start a streak" at 0; tap/focus shows best + what counts) and on Profile (current + best). One shared "Keep your streaks alive" banner after 18:00 lists the streaks at risk; at most one streak-risk notification per day covers both. No new badges or XP.
- Weekly health update (Phase 9): one Monday 09:00 UTC admin email from production — service health for the past 7 days (outages + downtime, "Down now" first), usage limits and space, then the add-ons report; subject says "all healthy" or "N issues". Admin "Email report" sends it on demand to the admin inbox.
- Info pages (Phase 10 Round A done, 2026-12-15): vehicle, route and event info share one shell and one layout. On desktop they open as a panel over the page; on phones they open as the same pull-up drawer. The order is now media → people row → title → main actions → sections → comments → Manage (Share in Manage). Round B (Phase 11, done 2026-12-15): event hearts, "Driven in" opens the vehicle on top, encyclopedia "Spotted in the community", event sign-up nudge and host visibility in Manage.
- Phase 12 (done 2026-12-15): Discover "Top upcoming events" + Events "Most hearted" sort; encyclopedia body style (same AI call) + "Similar vehicles"; host recaps on ended events (note + up to 4 photos, one notification per interested member per event).
- Notifications centre + web push with per-type preferences; email digests.
- What's New: admins draft release notes (AI on the admin's own Gemini key, from this CHANGELOG since the last published note), publish with auto version numbers; members get a one-time popup.

**Profiles, encyclopedia & sharing**
- Profiles with driver's-license card, avatars and frames, standings; public/private; follows.
- Encyclopedia grouped by model with versions, community image carousel.
- Share cards for artwork, photos, garage collage and profile.

**Account, support & admin**
- Settings (privacy, location, units, notifications, themes, Gemini key, blocked members), data export, Reset data, account deletion (full erasure incl. stored files).
- Guests: read-only browsing of the live app, demo tour and demo scan, sign-up prompts.
- Welcome tour, first-use tips, Gemini key setup guide.
- Support page: contact, bug report and DMCA forms (forwarded to the admin inbox), rarity guide.
- Admin dashboard: Overview, Users, Reports, Inbox, Holidays, News sources, What's New, Security, System (integrations health, storage/DB gauges, key generator), Dependencies.

## 4. Owner decisions & standing rules
- CONTENT REMOVAL (owner, 2026-12-15, replaces the old "nothing may be removed" rule of Phases 10–13): **No existing content may be removed without the owner's approval.** Redesigns may move, regroup or restyle freely. Anything that would disappear (including information shown twice) is listed for the owner first, e.g. `product/phase14/duplicates.md`, and removed only once approved.

- DESIGN SYSTEM (owner, Phase 16, 2026-12-16): all UI uses the design-system tokens in CODE_ATLAS "Design system": the 7-step type scale, `font-data` for numbers/kickers/status and rarity pills (normal case), `btn-*-cozy` + `btn-sm/md/lg/icon` rounded-rectangle actions, the one `.pill-cozy` for toggles/filters/tabs, display pills that don't look tappable, the icon dictionary (Sparkles = artwork/AI only, one distinct icon per rarity level), and two icon sizes with one stroke width. `scripts/style_guard.py` must report 0 violations before a change ships, and its allow-list stays short and justified.

- COLOUR ROLES (owner, Phase 17, 2026-12-16): primary = interactive/selected; secondary = time and place; accent = celebration; warning/success/destructive = status, from theme tokens. No hard-coded palette or hex colours. Rarity pills are outlined. Every theme passes `scripts/theme_contrast.py` (AA + distinct accent and pins), and `style_guard.py` stays at 0.
- BRAND EXCEPTION (owner, Phase 18, 2026-12-16): the two-tone vehicle title (model in primary) and "Garage" in the wordmark stay primary. Allow-listed in `style_guard` (`brand-primary`).
- VISUAL INTEREST (owner, Phase 18, 2026-12-16): every section heading is `<SectionHeading>` (kicker from `lib/kickers.js` + section accent); every stat box is `<StatBox>`; celebrations (badge, level-up, streak, quest) are one merged accent burst ≤1.5 s that never blocks input, static highlight under reduced motion. `style_guard.py` enforces the shared heading and stat box.
- ICON SIZES + PAIRING (owner, Phase 18b, 2026-12-17): icons use the context tokens icon-sm/md/lg/xl/art/feature(-lg) only. Buttons that sit together share a size and shape (pill = btn-sm = btn-icon-sm = 32px; btn-md = btn-icon = 40px). Close buttons are btn-ghost-cozy btn-icon-sm. The comment ⋯ menu sits top-right. Enforced by style_guard and the p18b pairing sweep (0 flags).
- WORDING (owner, Phase 20, 2026-12-17):
  - **Capture and scan:** "Capture" is adding a vehicle; "Scan" is only the AI identifying step. The nav label stays "New". Toasts say "Captured: …"; "Identified" is only the AI result.
  - **Vehicles:** vehicle, ride, spot and find are all fine; "car" only where it names the type.
  - **Routes:** "Driven" for dates and totals. "Add a route" at every entry point ("Log a route" is banned, owner 2026-12-17).
  - **Fixed terms:** Daily Quests; Artwork (never art, render or sprite); Event (never meet); Share your garage / Share route / Share event / Share artwork.
  - **Delete, Cancel, Close:** Delete is permanent removal, Cancel backs out, Close dismisses. "Edit …" buttons; "Manage" is only the info-page heading.
  - **Interested toggle:** "Interested?" when off, "Interested" with the selected style when on.
  - **People:** member, and host for event creators; "Spotted by" and "Driven by" stay.
  - **Visibility:** Public / Private / Link only; for locations, Exact / Approximate ("near …").
  - **Progression and hearts:** XP, Level, Rank, Leaderboards, Standings; heart/hearts, and "Most loved" for the sort.
  - **Notifications:** Notifications is the bell, What's New is app updates, Alerts is admin only. Announcement notification titles end with "!".
  - **Spelling:** UK English.
  - **Case:** Title Case for headings, kickers, dialog titles, tabs and stat labels; sentence case for buttons, menus, toasts, pills, form labels and body text.
  - **Jargon:** none in member-facing text. Gemini key is explained once as "your free Gemini key from Google". Admin screens may use technical terms.
  - **Unchanged:** badge, quest, hunt, holiday, theme and artwork-style names.
  - **Enforced by** `scripts/wording_guard.py` (0) over `scripts/p20/strings.py`'s inventory (`memory/product/phase20/strings.md`).
- SECURITY (owner, 2026-12-18):
  - **Auth on every endpoint:** each new endpoint declares who may call it: guest (`optional_user`), member (`current_user`), owner (member plus an ownership check on the record) or admin (`require_admin`).
  - **Server-side checks:** owner and visibility checks live on the server, never only in the UI.
  - **No leaks:** Private, Link only and Approximate data never leak through lists, the map, counts, search, profiles or share pages. Use the shared `known_filter` / `route_filter` / `user_filter` and precision rules.
  - **Secrets:** keys and secrets are never returned in a response or written to a log.
  - **Input:** member input that reaches Mongo is type-checked (Pydantic or explicit casts), and every regex built from input is `re.escape`d.
  - **Uploads:** go through the shared validators in `services/images.py` (`intake_upload` / `validate_image*`).
  - **Outbound fetches:** use the SSRF-safe helper (`services/storage.pinned_get_sync` and the fetchers built on it).
  - **Rate limits:** every new abusable or expensive endpoint gets one (`core/ratelimit.py`).
  - **Tests:** never touch preview data. They run on the throwaway database (`artgarage_test_*` guard) and use only `@example.com` addresses.
- SCALABILITY (owner, 2026-12-18):
  - **List queries:** every list query is index-backed (check with `explain()`), paginated and bounded. No `to_list(None)` on member-facing paths, and no large Python-side sorting or filtering.
  - **Counters:** denormalised counters (`heart_count` and the like) are updated atomically and re-synced on delete.
  - **Heavy aggregates:** precomputed or cached by a leased job (`services/precompute.py`).
  - **Background loops:** every one takes a lease (`core/leases.py`).
  - **Nominatim:** every call goes through the shared limiter and cache.
  - **Nominatim: never for bulk work** (owner, 2026-12-18). Scripts, imports, backfills and data tests must not use Nominatim, even through the limiter: a bulk run in Phase 24b got the pod's IP blocked (HTTP 629), and that broke the app's own place names. For bulk work, take country and place data from Wikidata or Wikipedia (CC0 or with credit), or from an offline dataset. Nominatim is only for the app's own one-at-a-time member lookups.
  - **Payloads:** large payloads (GPS points, base64) stay out of list responses.
  - **Map:** data is loaded per viewport and clustered on the server (`routes/mapview.py`).
  - **Migrations:** one-time backfills go behind the `migrations` flag (`_ONE_TIME_MIGRATIONS`). Recurring maintenance (for example the orphan sweep) does not.
  - **Uploads:** stream as multipart.
  - **Load checks:** new hot paths are checked with the p19/p21 load scripts (`scripts/p19/load_test.py`, `scripts/p21/load_test.py`).
- LANDMARK REFINEMENTS (owner, Phase 28, 2026-12-19): the landmark library lives in the Encyclopedia; Community → Landmarks is the members' check-ins feed; "Suggest a landmark" only in the New menu; About = Wikipedia summary (credited) / reason / generated line; More Info = Wikidata facts in the Garage Lore style; admins can hide/restore landmarks (members keep stamps, XP, badges; Passport shows "Removed landmark"); Hall of Fame Most loved includes landmarks.
- DEFINITION OF DONE: see the checklist at the top of CODE_ATLAS and in the README; `scripts/check_all.sh` runs the automated part.

**Working rules**
- DOCS UPKEEP (owner, 2026-12-12/13): keep the documentation current without being asked, in the same change as the code: `memory/CHANGELOG.md` (dated entry, newest first, for every member-visible or behaviour change — What's New drafts read it), `memory/CODE_ATLAS.md` (whenever a route file, service, page, context, folder, DB collection, art style, integration or preview-vs-production behaviour is added, removed or renamed), `README.md` (overview + handoff) and this PRD (owner decisions).
- WEB ONLY: do not add any mobile/Expo code or a `/mobile` folder (it broke Emergent deploys). The supervisor `mobile` program failing is expected.
- EDGE-CASE POLICY (owner, 2026-12): do not suggest or fix rare edge cases, races or hardening — not even as brief mentions. Only exception: a true security risk (data exposure, account takeover, unauthorized access). The owner handles other edge cases if they show up in normal use.
- NO FEATURE-ENHANCEMENT LIST: do not maintain or proactively suggest a roadmap/enhancement list (owner, 2026-06).
- DECLINED — do NOT re-suggest: clickable Top Color tile, Garage read-more affordance, scan-results label consistency audit, admin "reply via email", vehicle wishlist/trading. Also deliberately left out: a "replica" flag (AI can't tell reliably).
- ALREADY EXISTS — do NOT suggest: new-member onboarding / first-scan guide — `WelcomeTour.jsx` 7-step welcome tour (incl. the Gemini key step), first-use tips (`lib/tips.js` + `lib/tours.js`), `KeyGuidePage`, empty-state create buttons ("Capture a vehicle / Log a route / Host an event"), guest `DemoTour` + demo scan.
- GIT: the owner saves directly to GitHub `main` from Emergent ("Save to GitHub"); no branch/PR requirement.
- No GitHub Actions / CI — owner turned it off 2026-12-15; don't re-add. Tests run locally (`scripts/run_backend_tests.sh`, `yarn lint`, `npx playwright test`).
- PREVIEW vs PRODUCTION are separate: own databases, R2 prefixes and secret values. Never copy preview data into production. When the owner reports a bug, ask whether it's in preview or production.
- DATA SAFETY (lesson from the 2026-07-18 data incident, see CHANGELOG/history): never mass-delete by a guessed id field. Users key on the string `user_id`; `car_records`, `routes`, `reactions`, `notifications` etc. reference `user_id`. Match the exact field and dry-run counts first.
- Domain is `artgarage.app` (www → apex). Don't reintroduce `pixelgarage.net`.
- PREVIEW EMAIL (owner, 2026-12-14): preview only delivers to `@resend.dev` test addresses, `PREVIEW_EMAIL_ALLOWLIST` (default: `BOOTSTRAP_ADMIN_EMAIL` — "just me") and `ADMIN_INBOX` (admin alerts allowed). Everything else is suppressed (logged by subject, outbox status `suppressed`). Production unchanged. Tests use `@example.com` or `delivered+label@resend.dev` only; never put a personal address in the repo.

**Product decisions**
- AI spec estimates are kept but labelled "estimated" (owner, 2026-12-14); entries without the flag count as known facts.
- Production and preview both started on a fresh database 2026-12-14 (owner reset); no legacy-data migrations are needed for anything before that.
- No self-reactions (owner, 2026-12-12): owners can't heart their own vehicles/routes (server 403, read-only counts). Existing self-reactions were left in place.
- Heart is the only reaction; comments are flat (no replies).
- Visibility is only Public / Private (Private = link-only, old "Unlisted"). Collecting locks a vehicle's details — intentional.
- Members bring their own Gemini key for every AI feature, owner/admin included; no paid tiers gate anything.
- Registration enumeration responses are intentionally generic (anti-enumeration).
- Community vehicle cards don't flip; tapping opens the shared vehicle info page.

**Verification level (standing rule, owner 2026-12-15)**: light by default.
- Small fixes, copy and style changes: run only the tests that touch the changed code, `yarn lint`, and one quick browser look. No full backend suite, no inventories, no screenshot sets, and no seeding unless needed.
- The builder runs targeted tests only: the new or changed test files plus tests that directly touch the changed code. The orchestrator runs the full suite (+ e2e) once at the end of a round.
- Content inventories: only when page structure changes.

**Share is creator-only (standing rule, owner 2026-12-15)**
- The Share action on vehicle, route and event info pages shows only to the item's creator. It is hidden for other members, for admins who aren't the creator, and for signed-out visitors.
- Shared links and share pages keep working for everyone.
- Share buttons are creator-only and live in the Manage section on info pages (vehicle: Share artwork / Share photo; route and event: Share), styled like the other info-page buttons (`INFO_ACTION_CLASS`).

**Button style (standing rule, owner 2026-12-12/13)**
- Every new or changed button uses the standard classes in `frontend/src/index.css` — no one-off button styling unless the owner explicitly approves it.
- Main/structural actions: `btn-primary-cozy` (filled, the main choice) or `btn-ghost-cozy` (secondary, e.g. Cancel/Back/Regenerate), sized like siblings (typically `flex items-center gap-2 px-4 py-2 text-sm`). Buttons in a row share tier and size.
- Compact inline actions (share, chips, view-on-map): `btn-pill-cozy`. Garage/profile/result-screen share buttons use `SHARE_BTN` from `lib/shareButton.js`; share buttons on info pages use `INFO_ACTION_CLASS`.
- Destructive (delete/remove/stop): `btn-danger-cozy` (owner kept Settings Reset data / Reset progress / Start fresh in their teal style). On/off toggles: `btn-toggle-cozy` + `is-on` (plain off, filled orange on).
- Left as-is by design: icon-only buttons, chips/picker swatches, slider handle, Support page cards, map "Near me" tab, license-card Edit, muted text links like Clear all.
- Highlighted placements are owner-approved only. Approved: scan results Render artwork = `btn-primary-cozy`, Collect = `btn-secondary-cozy`; render results Collect = `btn-primary-cozy`; empty-state create CTA (Capture a vehicle / Log a route / Host an event) = `btn-primary-cozy`; map empty state shows all three with only Capture highlighted.

**Card & info colour rules (owner, 2026-12)**
- Primary: title highlight (vehicle model), icons, links, on-state toggles, primary actions.
- Secondary: dates and the lead fact in VT323 summary lines (route distance, event date/type); the vehicle type line on cards stays muted (year keeps the secondary highlight).
- Muted: other meta. Map pin colours stay on the map. Deletes are `btn-danger-cozy` at the bottom of info screens; no trash icons on cards.
- Info layout: media first, then title, date line, pills, actions, details, owner controls last.

## 5. Open items

- None open.

Done 2026-12-14 (see CHANGELOG): Back closes the vehicle info page; routes / earlier-note load failures show "Try again"; deleted vehicles, routes, events and attendee photos take their comments along.

Done (owner confirmed 2026-12):
- Admin registered with `BOOTSTRAP_ADMIN_EMAIL`, two-factor on.
- `TRUSTED_PROXY_HOPS` checked against the security log (real visitor IPs logged).
- Old Paddle subscribers cancelled.

### 2026-12-19 — Phase 27 fixes
- Fake DB in test_iter134 now has landmark_checkins; full backend suite passes (1,319 + 50).
- Spa (Q172851) renamed "Circuit de Spa-Francorchamps" via LABEL_FIXES + idempotent migration; F1 collection 24/24.
- Route 66: 11 verified stops added (route66_additions.jsonl + idempotent migration); collection 33 stops. Hackberry General Store unverified.
- Boards relabelled: route-distance "Road Warriors", landmark board "Explorers" (keys unchanged).

### 2026-12-20 — Phase 28 landmark refinements
- Encyclopedia Landmarks library, Community check-ins feed, Garage passport search/filters/sorts (server-side, indexed word-prefix search).
- Wikipedia summaries (91.3%) + Wikidata facts (90.6%) baked into data; About credit + More Info (Garage Lore style).
- Admin hide/restore everywhere; "Removed landmark" in Passport; Hall of Fame includes landmarks; Suggest only in New menu; pill fix.
