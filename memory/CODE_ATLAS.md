# Art Garage — Code Atlas

A structural map of the codebase: where things live and what they do. It describes
*shape*, not history or decisions (see §7 for the sibling docs).

**Keep this current:** update it in the same change whenever you add/remove/rename a
route file, service, page, context, top-level folder, DB collection, art style, or a
preview-vs-production behaviour. Tables, not prose.

Last verified against the tree: 2026-12-18.

---

## Definition of done

A change ships only when every item below is true. `scripts/check_all.sh` runs items 1–4 in order and stops at the first failure.

1. **Guards at 0:** `python3 scripts/style_guard.py`, `python3 scripts/wording_guard.py` and `python3 scripts/theme_contrast.py`.
2. **Lint at 0 errors:** `cd frontend && yarn lint`.
3. **Full backend suite passes with 0 skipped:** `scripts/run_backend_tests.sh`, which runs `backend/tests` + `backend/e1_tests` on a throwaway DB.
4. **e2e passes with 0 skipped:** `scripts/run_backend_tests.sh __e2e`.
5. **Nothing removed without owner approval:** the content inventories (`scripts/info_review/*`, phase inventories) show no loss.
6. **Coverage and strings kept current:** when a surface is added, `memory/product/phase16/coverage.md` is updated. When member-facing text is added, the string inventory is regenerated with `python3 scripts/p20/strings.py`, which writes `memory/product/phase20/strings.md`.
7. **Standing rules followed:** the SECURITY and SCALABILITY rules in `memory/PRD.md` §4 (alongside DESIGN SYSTEM, COLOUR ROLES and WORDING).
8. **Demo data kept:** the preview demo data (`demo: True`, `demo-*` ids) is still there. Only explicitly approved, idempotent field backfills touch it.
9. **CHANGELOG updated:** `memory/CHANGELOG.md` has a dated entry, newest first. Also update CODE_ATLAS, README and PRD when their subjects change.

---

## 1. Top-level layout

```
/app
├── backend/                 FastAPI + Motor (async MongoDB) API server
├── frontend/                Create React App (craco) + shadcn/Radix + Tailwind
├── memory/                  Living project docs (this file, PRD, CHANGELOG, …)
├── scripts/                 Maintenance scripts (cleanup_demo_accounts.py) + run_backend_tests.sh (full backend
│                            suite on a throwaway DB) and backend_test_server.py (its test-only backend launcher)
├── tests/                   Placeholder package (real suites: backend/tests, backend/e1_tests); test_reports/ created by test runs
├── backups/                 Local backup artifacts when present (git-ignored)
├── design_guidelines.json   Design-system tokens/reference
├── auth_testing.md, image_testing.md, test_result.md   Testing-agent notes
└── README.md                Overview + local setup
```

### Backend test suite

| Piece | Role |
|---|---|
| `scripts/run_backend_tests.sh` | One command for the full suite: throwaway DB `artgarage_test_<run>`, moto S3 on :9021, backend on :8021, FAKE_AI, dummy Resend key, loose sign-up limits, per-run Fernet keys; runs `backend/tests` then `backend/e1_tests` (separate pytest runs: each folder has its own `conftest.py`); drops the DB. `__restart` sub-command restarts the backend for restart-sweep tests (`BACKEND_RESTART_CMD`). |
| `scripts/backend_test_server.py` | Test-only launcher: points `services/storage.py` at the S3 stand-in, serves canned RSS for `.example` feed hosts (no live network), answers FAKE_AI's missing art-style relevance check, retries transient OpenAI moderation blips. |
| `backend/tests/conftest.py` | `register_and_verify`, `login_session`, `seed_car_record`, `give_gemini_key` (fake BYOK key), `download_export` (async export job), `recognize_and_wait` (start scan job → poll `/recognize/status/{job_id}`), `run_app_coro` (fresh-loop Motor handles for in-process app calls), session fixtures `_shared_accounts` (mobiletester/mobileadmin/owner) and `community_baseline` (+ `community_collector`). |
| `backend/tests/fixtures/car.jpg` | Committed synthetic ~50 KB car photo for scan/upload tests. |
| `backend/e1_tests/conftest.py` | Tester checks: env-driven API/DB, seeds its own `tscheck-` member/admin, cleans `tscheck-` data, `restart_backend()`. |

Web-only app. There is no mobile/Expo code or `/mobile` folder and none should be added
(the supervisor `mobile` program failing in preview is expected).

---

## 2. Backend (`backend/`)

Entrypoint `server.py`. MongoDB via Motor (`core/db.py`), collections accessed as
`db.<name>` (no ORM). Env loaded once in `core/config.py` (production boot guards
fail loud on missing/weak secrets).

### 2.1 Request flow

```
server.py
  → CORS (prod: CORS_ORIGINS only; preview: + runtime APP_URL)
  → demo_readonly middleware (guest sessions read-only; CSRF double-submit check)
  → security_headers middleware (HSTS/CSP/nosniff…)
  → api_router (prefix "/api") → routes/*.py → services/*.py → core/*.py
```

`server.py` startup is the single source of truth for **every Mongo index** and
starts every background loop: email outbox worker, news warmer, scan-job reaper,
integrations heartbeat (5 min), dependency-vuln monitor (12 h), weekly dependency
report (Mon 09:00 UTC), digests, backups.

### 2.2 `core/` — cross-cutting infrastructure

| File | Purpose |
|---|---|
| `config.py` | Env vars, prod guards, `APP_URL`, `IS_LOCAL_DEV` (preview/localhost), `CSRF_CROSS_SITE` (HTTPS preview only) |
| `db.py` | Motor client + `db` handle (pool size via `MONGO_MAX_POOL_SIZE`) |
| `deps.py` | FastAPI deps: current/optional user, admin gate |
| `cache.py` | Redis cache, rate gates, distributed semaphore; keys namespaced per environment |
| `filters.py` | Shared garage/feed filters (incl. `style=technical` → all Technical looks) |
| `feeds.py` | Shared feed/query helpers (`known_filter`) |
| `ratelimit.py`, `ip_blocklist.py`, `security_log.py`, `passwords.py` | Abuse limits, IP blocks, security events, password hashing |
| `backup.py`, `digest.py` | Snapshot scheduler; engagement email scheduler |
| `render_pool.py`, `executors.py` | Image render process pool; shared IO executor |

### 2.3 `routes/` — one router per feature (all under `/api`)

Endpoint counts from a 2026-12-12 grep (scale only).

| File | Endpoints | Area |
|---|---|---|
| `admin.py` | 42 | System health, storage/DB gauges, dependency report, integrations, users/moderation, inbox, IP blocks, ops events |
| `admin_news.py` | 5 | News source management |
| `auth.py` | 21 | Register/login/logout, guest session, email verify, password reset, MFA, CSRF token echo (`/auth/session`, `/auth/me`) |
| `avatars.py` | 2 | Unlocked avatar sync |
| `capture.py` | 2 | Photo capture/upload step of a scan |
| `comments.py` | 12 | Flat comments, hearts, pins/host updates, mention suggestions, blocks, admin recent comments, community activity |
| `community.py` | 23 | Public feed, search/suggest, counts, style trends, public scan view, reports |
| `encyclopedia.py` | 5 | Vehicle encyclopedia entries |
| `events.py` | 10 | Meetups CRUD, map, ICS, check-ins |
| `event_photos.py` | 4 | Attendee photos on events (list/add/delete/heart) |
| `landmark_suggestions.py` | 9 | Phase 26 member suggestions: eligibility (level 5), duplicates (300 m / similar name within 2 km, `$geoWithin`), submit (multipart, moderated, 3 pending / 5 a day, one `geo.place_parts` reverse lookup), mine, withdraw; admin queue / approve (with edits) / reject (preset reason + note); `erase_member_suggestions` |
| `landmarks.py` | 7 | Phase 25 landmarks: list/sort (`loved`/`visited`/`recent`/`nearest`), `/landmarks/counts`, `/landmarks/passport`, info, GPS check-in (once ever, 409 repeat, 403 out of range, rate-limited), check-in photos (multipart, moderated, object storage), photo delete |
| `garage.py` | 19 | Own collection, notes/details, artwork render/redraw/cancel (keeps previous art until success); `parse_render_opts` shared option validation/moderation |
| `whats_new.py` | 9 | What's New patch notes: public list; admin drafts (AI with admin's own Gemini key, reads memory/CHANGELOG.md since last release), edit, publish (auto version: New → minor, else patch) → app_update notifications; unseen/seen for the one-time `components/WhatsNewPopup.jsx` |
| `sprite_drafts.py` | 5 | Private draft renders for the garage render screen: start/poll/cancel/save/discard (`sprite_draft`, `draft_*` fields, hidden from feed/map/public scan) |
| `geo.py` | 2 | Reverse geocode + place search |
| `hunts.py`, `vehicle.py`, `media.py`, `news.py` | 1 each | Seasonal hunt, vehicle info, media serving, news feed |
| `notifications.py` | 8 | In-app notifications |
| `profile.py` | 22 | Own/public profile, badges, settings, frames, account deletion |
| `push.py` | 5 | Web push (VAPID) |
| `quests.py` | 3 | Daily quests |
| `scan.py` | 7 | Recognition pipeline, job status, Surprise-me backgrounds |
| `share.py` | 9 | Public share links + rendered PNGs |
| `social.py` | 4 | Follows |
| `support.py` | 4 | Bug / DMCA / contact forms (forwarded to admin inbox) |
| `themes.py` | 3 | Themes |
| `trips.py` | 15 | Routes: recording, CRUD, feed, map lines, weather |

### 2.4 `services/` — business logic

| File | Purpose |
|---|---|
| `ai.py` | Recognition, moderation (fail-closed), artwork prompt builder `build_sprite_prompt` + `generate_sprite` |
| `gemini_client.py` | Gemini calls (members' own keys; square 1:1 image requests) |
| `byok.py` | Encrypted storage of members' Gemini keys |
| `styles.py` | **Art style registry**: `STYLES` (29 looks), `STYLE_GROUPS` (the one data-driven group table: 9 groups in picker order, their looks and gold badge; sets each look's `group`), `group_of()`, `expand_style_filter()` (a group filter id covers its looks), flags (`locked_bg`, `line_art`, `one_colour` = no paint-colour wording, `trim_panel` = trim an inset backdrop panel by swatch, `patch_surround` = chosen background fills the patch on fixed `PATCH_SURROUND` denim, `text_rule`), `_DEFAULT_BG` default backgrounds, `GARAGE_SCRIPT` glyph rules, `exploded_layers()`, `TECHNICAL_IDS` |
| `backgrounds.py` | Background clauses (preset/colour/photo/surprise) |
| `sprites.py` | Artwork finishing: pad to square, inset-poster trim (`_unbox_panel`), card meta |
| `images.py` | Image decode/validate/resize |
| `storage.py` | Cloudflare R2 (S3) client; prefix `pixelgarage/` (prod) vs `pixelgarage-preview/` |
| `frames.py` | `attach_live_frames` — owner's current avatar frame on feed/map/routes |
| `account_erasure.py` | Shared deletion of a member's data (member + admin deletion) |
| `data_export.py` | Member data export |
| `email.py` | Durable Resend outbox + templates; skips reserved test domains (example.com, .test…); in preview only delivers to `@resend.dev`, `PREVIEW_EMAIL_ALLOWLIST` (default `BOOTSTRAP_ADMIN_EMAIL`) and `ADMIN_INBOX`, others recorded as outbox status `suppressed` |
| `email_change.py`, `mfa.py`, `security_alerts.py` | Email change flow, TOTP MFA, new-device alerts |
| `notifications.py`, `push.py` | In-app notifications (dedupe ledger), web push |
| `comments.py` | Comment target resolution/visibility, counts |
| `gamification.py`, `leveling.py`, `quests.py`, `challenge.py`, `rarity.py`, `reactions.py`, `hunts.py` | XP/badges, levels, quests, weekly challenge (`active_challenge(dt)`: every 3rd week a style week from `STYLE_ROTATION`, else the 30 goals in order; style counts from `art_renders`; `note_challenge_week` → `users.challenge_weeks` → `compute_xp` +`CHALLENGE_XP` per week; picker tag via `/community/challenge/look`), rarity, reactions, spotlights, hunts |
| `news.py` | RSS/Atom fetch (public-address-only, DNS-pinned) |
| `search.py`, `geo.py`, `vehicle_types.py`, `users.py` | Search/suggest, geocoding, vehicle taxonomy, user helpers |
| `integrations_health.py`, `ops_alerts.py`, `dependency_report.py` | Heartbeat + alerts to admin inbox, OSV dependency monitor + weekly report |
| `health_report.py` | Phase 9 weekly health section: `service_health()` (ops_events DOWN→recovered pairs per heartbeat integration, 7-day window, clipped; unrecovered = down now), `usage_snapshot()` (Phase 7 `usage_status`), `subject_for`, `health_section_html`. Used by `dependency_report.send_weekly_dep_report` → `_weekly_email_html` (health first, then `_dep_report_body`). Auto send production-only; manual admin send any env |
| `streaks.py` | Phase 8: `spotting_streak_for(user)` (collected records → `badges.spotting_streak`, same rule as streak_3/7/30), `quest_streak_current` (0 once lapsed), `streaks_at_risk` → used by `/quests/today` (shared risk notification, one per day) and `/profile` stats. UI: `components/HeroStreaks.jsx` (Home hero), `StreakRiskBanner.jsx`, Profile streak tiles |
| `usage_limits.py` | Phase 7 usage-limit warnings: passively reads OpenAI `x-ratelimit-*` headers (moderation calls + health probe) and Resend `x-resend-monthly/daily-quota` (sends) — zero extra calls. Latest reading per env/provider/window in `usage_readings`, 429s in `usage_events` (both TTL 30 d, `env` = preview/production). `usage_status()` → card rows + warnings (only windows with reset ≥ 1 h; yellow ≥ 80 %, red ≥ 95 % or a 429 in the last hour; DB/object storage 80/90 from `/admin/storage`); recomputed per request so warnings auto-clear. Endpoint `GET /api/admin/usage-limits` (admin). UI: `pages/admin/UsageLimits.jsx` (`AlertBanner`, `UsageWarnings`, `UsageRows`) — OpenAI and Resend rows live inside the Admin → System "Storage and usage" widget; warnings use the ops-banner pattern. OpenAI moderation replies carry no rate-limit headers, so OpenAI usage comes from the Admin usage API (Phase 7b): `refresh_openai_usage()` with `OPENAI_ADMIN_KEY` → `month` window (budget `OPENAI_MODERATION_MONTHLY_BUDGET`, spike = today > 5× 7-day avg and ≥ 2k); hourly poller `start_openai_usage_poller()` in production only, on-demand + 1-h cache in preview; key status stored as provider `openai_admin` |

### 2.5 Other backend files

- `models/schemas.py` — all Pydantic request/response models (34 classes).
- `auth.py` (top-level) — session/cookie/CSRF primitives used by middleware and `routes/auth.py`.
- `badges.py` — badge catalog + evaluation (art-style badges, Technical look badges, Technical Virtuoso; Technical counts as one style for variety badges).
- `holidays.py`, `hunts.py`, `spotlights.py` (kei/body/classic helpers only; the weekly Vehicle of the Week was removed 2026-12), `demo_assets.py`, `_sub_ui.py` — static data / demo seed / helper.
- `tests/` — ~100 pytest files (`test_iterNNN_*` + feature-named); `tests/test_access_control_xuser.py` checks members can't change each other's data (preview only).

---

## 3. Frontend (`frontend/src/`)

React 19 + React Router 7 + Tailwind + shadcn/Radix + TanStack Query. Alias `@/` → `src/`.
All API calls go through `lib/api.js` (axios; CSRF header from cookie or the
`X-CSRF-Token` response header on preview).

### 3.1 Routes (`App.js`)

Public: `/login` (`/register`, `/signup`), `/verify-email`, `/confirm-email-change`,
`/reset-password`, `/privacy`, `/terms`, `/s/:shareId`, `/gs/:shareId`.
App (guests get a read-only demo session): `/home`, `/capture` (`/scan`), `/garage`,
`/feed`, `/map`, `/routes`, `/routes/new`, `/routes/:id`, `/encyclopedia/:key`,
`/encyclopedia/model/:modelKey`,
`/events/new`, `/events/:id`, `/settings`, `/guide/gemini-key`, `/profile`,
`/u/:userId`, `/support`, `/whats-new`, `/admin`.

### 3.2 Folders

| Folder | Contents |
|---|---|
| `pages/` | One file per route; `pages/admin/` tabs (Overview, Users, Reports, Inbox, Holidays, News sources, What's New, Security, System + KeyGenerator, Dependencies; Recent comments) |
| `components/` | ~130 feature components (flat) + `ui/` (13 shadcn primitives actually used: alert-dialog, button, carousel, dialog, drawer, dropdown-menu, input, label, popover, select, switch, tabs, textarea — unused ones were removed 2026-12-15 with their packages) + `legal/` |
| `context/` | Auth, Theme (`appliedTheme`), Settings, Confirm, Route/Event drawers, Reactions, SignupPrompt |
| `lib/` | Domain helpers: `api`, `frames` (`FRAME_CLASS`), `themes`, `social` (social links, currently empty), `rarity`, `badges`, `vehicleTypes`, `routeUtils`, `mapUtils`, … |
| `hooks/`, `assets/` | Small hooks (back-close, focus trap, mobile/touch, overlay motion, spotlight prefetch), static assets |

### 3.3 Where key features live

| Feature | Files |
|---|---|
| Art style picker (9 group pills + looks row) | `components/StylePicker.jsx` (`ART_STYLES`, `STYLE_GROUPS` mirrors the backend table, `groupOf`, Custom group pill opens Reference artwork + Custom in its looks row, `FILTER_STYLES` = each group then its looks, `styleCount` sums a group, `LOOK_COUNT` for copy). Labels (`ArtStyleTag`, pop-outs, cards) always show the look, never the group. Default/locked backdrops: `BackgroundPicker.jsx` `STYLE_DEFAULT_BG` / `LOCKED_BG_STYLES`. Badges: `badges.py` per-look bronze `style_<look>`, group gold `style_<group>` (Technical keeps `style_technical`), variety `styles_3/5/all` counts style groups; every art badge is sticky (`STYLE_BADGE_IDS`), golds also follow earned per-look badges (`with_style_golds`); look history `users.art_looks_used` (`note_art_look`; `technical_looks_used` still written) |
| Background picker + locked-style notes | `components/BackgroundPicker.jsx` (`LOCKED_BG_STYLES`, per-style swatches/scenes) |
| Style filters / trends | `pages/FeedPage.jsx`, `pages/GaragePage.jsx`, `components/CommunityPanel.jsx` (`groupTrends`) |
| Avatar frames | `lib/frames.js` + FeedCard, MediaPopout, SceneGallery, SceneShowcase, RouteCard, MapPage popups, LicenseCard, ProfileEditor |
| Toasts (theme-aware) | `App.js` `ThemedToaster` |
| Badges UI | `components/BadgeCard.jsx` (icon map) |
| Rarity tiers (AI score 0–100: Common 0–23, Uncommon 24–41, Rare 42–61, Epic 62–81, Legendary 82–94, Mythic 95–100) | `services/rarity.py` + `lib/rarity.js` (must match); XP `services/leveling.py` RARITY_XP; badges `badges.py` `_rarity_badges` (Mythic counts as Legendary); scan confetti in pill colour `ResultView.jsx` + `lib/badges.js` `celebrate(colors)` |
| Empty-state create CTAs | `CreateButton({id})` in `components/CreateMenu.jsx` (one highlighted action per screen: vehicle/route/event, same behaviour as the + menu) used by Garage, Feed, RoutesGrid, EventsPanel, Map empty states |
| Onboarding tours | `components/WelcomeTour.jsx` (members, shown while `user.onboarded === false`), `components/DemoTour.jsx` (guests, localStorage `pg-demo-tour-seen`); replay via `lib/tours.js` `replayTour()` from Support |
| Encyclopedia grouping & media | List groups by model (`_MODEL_FIELDS`/`_BY_MODEL` in `routes/encyclopedia.py`); model page `pages/EncyclopediaModelPage.jsx`; images = newest community artwork else photo (`_representative_images`, `_version_images`, `_matches_version`, feed visibility via `known_filter`); carousel `components/EncyclopediaMediaCarousel.jsx` + `GET /api/encyclopedia/models/{model_key}/media` |
| First-use guides | `components/FirstUseTip.jsx` + copy `lib/tips.js`; per-account `users.tips_seen`, `POST /api/auth/tips/{id}/seen` (allow-list `FIRST_USE_TIPS` in `routes/auth.py`); placed in ScanPage (scan), ResultView (scan_result), RenderStep, RouteRecordPage picker, MapPage, VehicleInfoOverlay, EventCreatePage |
| Rarity filter (Garage + Community feed) | `rarity` multi-select param in `core/filters.py` (`rarity_cond`, score ranges from `services/rarity.py` `TIER_RANGES`; toys use their toy rarity); counts `GET /api/garage/rarity-counts`, `GET /api/feed/rarity-counts` (`TIER_EXPR`); UI section `lib/rarityFilter.js` `raritySections` (only tiers with vehicles) |
| Rarity guide | `components/RarityLadder.jsx` (levels from `lib/rarity.js` `RARITY_LADDER`): in the pill popover ("See all levels", highlights the vehicle's level, links to `/support#rarity`) and the Support page "How rarity works" section |
| Rarity pill + details popover | `components/RarityBadge.jsx` (whole pill is the tap target; used by ResultView, VehicleInfoOverlay, Gallery, RarestFindCard, CommunityPanel) |
| Toy / Fictional labels | `services/vehicle_types.py` (`looks_toy`, `kind_of`, `REAL_ONLY`), `badges.py` `_SUBTYPES` / `_toy_rarity_badges`, `core/filters.py` `kind_cond` + `KIND_COUNTS_GROUP`, `/api/garage/kind-counts`, `/api/feed/kind-counts`, `routes/encyclopedia.py` `_variant`, migration `server.py` `_migrate_diecast_type`; frontend `lib/kind.js`, `components/KindPills.jsx` |
| Vehicle types (15 true types; Aircraft = planes, helicopters, drones, balloons, gliders) | `services/vehicle_types.py` `CANONICAL_TYPES` + `normalize_vehicle_type`; recognition rules in `services/ai.py` `recognize_car`; frontend `lib/vehicleTypes.js`; type badges `badges.py` `_TYPES` (Master of All Machines = all 15) |
| Visibility (Public / Private; Private = hidden from listings, link still works) | `core/feeds.py` `known_filter(listed=)` / `route_filter(listed=)` + `HIDDEN_VISIBILITY`; vehicles `PUT /api/garage/{id}/visibility`, Garage filter `vis` + `/api/garage/visibility-counts`; events `visibility` in `routes/events.py`; Private profile umbrella = `owner_private` on records/routes (set in `routes/profile.py` settings, collect, route save; startup backfill); routes hide a Private attached vehicle via `vehicle_private` (`routes/trips.py` `_hide_private_vehicle`); UI `components/VisibilityPicker.jsx` |
| Scan result corrections + Collect | `ResultView.jsx` edit form (type, toy/fictional toggles) → `PATCH /api/garage/{id}/details` or collect body; label change re-rates rarity via `services/ai.py` `rate_rarity` (`routes/garage.py` `_type_and_kind_edits`/`_rerate`, member's Gemini key; failure clears + `rarity_rerate_failed`); `components/CollectConfirmDialog.jsx` (details lock in on Collect) |
| Card layout (unified) | Community `components/FeedCard.jsx` (no flip; title, `TypeLine`, pills, `CardCredit` + `CommentCount` + `ReactionBar` footer; tap opens the info page), Garage `components/Gallery.jsx` (same front, tap opens overlay), `RouteCard.jsx`, `EventCard.jsx`; shared `components/CardCredit.jsx`; art style shows in `MediaPopout.jsx` |
| Vehicle info page (Garage + Community, single vehicle) | `components/VehicleInfoOverlay.jsx` + `hooks/useOverlayMotion.js` (zoom from tapped card; phone = bottom drawer). `isOwner`/`canEdit` decide owner controls vs read-only visitor view (credit, Report, admin delete). Sections: image (tap → `MediaPopout` full size) → title/year → blurb/summary/specs → Garage Lore → traits → routes (`/routes/for-vehicle`: visitors see owner's public routes; index `routes_owner_vehicle_driven`) → Notes (follow vehicle visibility, moderated; editable at once) → hearts + `CommentsSection` (`info-comments`, scrolls into view on `?focus=&comments=1`) → owner controls. Back button: `hooks/useBackClose.js` — each open layer (info page, MediaPopout, ReportDialog, RenderSheet) pushes one history entry (`history.state.backLayer` depth); Back closes only the top layer, closing another way pops the entry. Load failures show "Try again": routes (`vehicle-routes-error`), specs (`info-load-failed`, "Couldn't load specs.", 30s deadline `SPECS_DEADLINE_MS`; backend Gemini call capped by `VEHICLE_INFO_TIMEOUT_S` in `services/ai.py` via `generate_text(timeout=)`), spotlight vehicle (`spotlight-load-failed` in CommunityPanel). Specs marked `estimated: true` (AI estimate; entries without the flag = known) show a muted "estimated" label (`spec-estimated-*`) here and on `EncyclopediaDetailPage`. Signed-out visitors get cached specs/Lore (`POST /vehicle-info` uses `optional_user`, never generates for them; cache hits never count toward `enforce_ai_rate`, only real AI calls). Spotlight picks use a request token so only the latest choice opens; `hooks/useSpotlightPrefetch.js` preloads a Rarest finds / Most loved tile's `/public/scan/:id` record (record only — no specs/AI, no rate caps) after ≥150 ms hover/focus or on touch-down, ≤2 in flight, once per page visit; the preloaded record is shown at once for one open, a failed preload falls back to the normal load. `?focus=<id>` opens the info page (`comments=1` also scrolls to comments); FeedPage mirrors its view into `?view=` so Back from a route returns to Discover. Routes opened here get `from` = the current page. Community entry: `components/CommunityVehicleInfo.jsx` (FeedCard, CommunityPanel spotlights; keeps owner edits on the card via `onChange`, incl. Render artwork for the owner's photo-only vehicle; an admin delete removes it from Rarest finds / Most loved). Render: `components/RenderSheet.jsx` (draft mode; endpoints in `lib/spriteUrls.js`) |
| Cookie banner | `components/ConsentBanner.jsx` (`z-banner` = 1000; while shown it sets `--consent-space` = viewport bottom − banner top + 12 px via ResizeObserver/resize and adds `body.consent-open` → page `padding-bottom`; phones: above the tab bar + safe area; `.lift-above-consent` lifts the back-to-top button). Layer scale in `tailwind.config.js`: tab bar 50 < banner 1000 < open create menu 1101-1103 < full-screen layers 1999-2300 (`z-layer` spotlight error card, portalled to body) < dialogs/drawers 2600 (incl. RouteSaveDialog) < popovers 2700 < Report/Confirm 3000+. |

### 3.4 Testing

- `frontend/e2e/*.spec.js` — Playwright (admin-news-sources, auth, encyclopedia, guest-browsing, news, routes, scan-and-garage; the old Paddle `subscribe.spec.js` was removed 2026-12-14); helpers in `e2e/helpers/` (uses the `mongodb` dev dependency). `scan-and-garage` uses the committed `backend/tests/fixtures/car.jpg` and the manual-details path (new members have no Gemini key).
- ESLint flat config `eslint.config.js` (run with `yarn lint`; the CRA build ignores it). No GitHub Actions / CI (removed 2026-12-15) — all tests run locally.


### 3.5 More feature notes

- Info screens: media first; owner controls + red Delete at bottom. Approx events: `_public_location` (routes/events.py) names the area via `routes/geo.area_label`.
- VehicleInfoOverlay: `asDrawer` (phone) renders a bottom sheet instead of full screen. RouteDetailContent: `saveRoute(patch)` saves vibes or notes independently.
- Events: `cover_image` set via EventCoverInput → PUT/POST /events; backend `_store_cover(user, value, existing)`. Route list sync: window events `pg:route-deleted` / `pg:route-updated` handled in RoutesGrid.
- Map points: `lib/mapPins.js` (pinHtml / carIcon / routeIcon / eventIcon / landmarkIcon(category) / clusterIcon(kinds) / meIcon, cached divIcons from lucide SVG strings) + `.map-pt` / `.map-cluster` CSS; legend glyph `components/PinGlyph.jsx`; `lib/mapUtils.js` keeps themeColor and helpers. Two map colours only: main `--primary` (captures, routes) and place `--secondary` (events, landmarks).
- Landmark refinements (Phase 28): Encyclopedia `EncyclopediaBrowser.jsx` (Vehicles / Landmarks via `CategoryToggle`, `?section=landmarks`) → `LandmarkLibrary.jsx` (`GET /landmarks?q&category&country&sort=name|nearest`); Community → Landmarks `LandmarksPanel.jsx` = one `LandmarkCard` (with "N check-ins") per visible landmark that has check-ins (`GET /landmarks/checkins` queries `landmarks` with `last_checkin_at` set; Newest/Oldest = latest check-in via index `lm_last_checkin_at`; card photo = newest non-private member photo else the landmark thumb; countries `scope=checkins` = landmarks with check-ins; owner 2026-12); Garage `GarageLandmarks.jsx` (`GET /landmarks/passport?q&category&country&sort`); shared sections/params in `lib/landmarkFilters.js`, location in `hooks/useMyLocation.js`, country options `GET /landmarks/countries?scope=library|checkins`. Check-ins carry `name_words`, `lm_geo`, `lm_hearts`, `lm_checkins`, `lm_city`, `hidden` (`services/landmarks.sync_checkins`, called on check-in, heart and erasure). Landmark docs gain `name_words`, `about_source` (`reason`/`wikipedia`/`generated`), `facts`, `hidden`. Data script `scripts/landmarks/wiki_content.py` (cache `test_reports/phase28/wiki_cache.json`). Hide/restore: `POST /admin/landmarks/{id}/hide|restore`, `GET /admin/landmarks/hidden` (routes/landmarks.py); `LANDMARK_VISIBLE` filter in services/landmarks.py, used by mapview and every public listing. Info page About/More Info (`LoreList` in InfoBlocks) and admin Manage buttons in `LandmarkDetail.jsx`. Search timing: `scripts/p28/search_timing.py` (Q-267).
- Landmark rewards (Phase 27): badge table `LANDMARK_BADGES` + `COLLECTIONS` (landmark id lists) at the end of `badges.py` (`landmark_badges`/`landmark_progress`; sticky via `LANDMARK_BADGE_IDS` in `apply_badges`); stamp XP 25 each from the durable `users.landmark_stamps` (`compute_xp(landmark_stamps=)`); Explorers board key `landmarks` (label "Explorers"; the route-distance key `explorers` is labelled "Road Warriors": stamps, then countries, then member id; private members left out) in `_compute_leaderboard_rows`; two landmark goals (`landmark_week`, `heritage_run`, kind `landmark`) in `services/challenge.py` with `_GOAL_OFFSET` re-solved; Passport card `components/ProfilePassportCard.jsx` (`passport_card` in profile payloads); "Spotted at" `GET /spotted/vehicle/{id}` and `/spotted/route/{id}` (exact locations only, indexed `$geoWithin`, cached on the record as `spotted_landmarks`) shown by `components/SpottedAt.jsx`.
- Landmark suggestions (Phase 26): New menu "Suggest a landmark" (`CreateMenu.jsx`, 4 options) (the only entry point since Phase 28) opens `pages/SuggestLandmarkPage.jsx` (`/landmarks/suggest`: level gate, form, place search via `/geo/search`, pin, My location, duplicate notice with "It's a different place"); Garage → Landmarks "Suggestions" (`GarageLandmarks.jsx`, withdraw); admin tab `pages/admin/LandmarkSuggestionsTab.jsx` (Admin → Community → Landmarks, badge from `/admin/counts` `landmarks`). Notices "Landmark approved!" / "Landmark suggestion reviewed" use type `landmark_review` (always on, like appeals). Landmark info: "Suggested by" credit (private → "A private member", deleted → "A deleted member"); `can_share` = admin or the suggester.
- Landmarks (Phase 25): data `backend/data/landmarks/final_set.jsonl` (place names, Commons credit and thumb are baked in by `scripts/landmarks/enrich.py`; the app never calls Commons or a geocoder), import + range rule + erasure in `services/landmarks.py` (`range_check`: radius + accuracy capped at 100 m, any waypoint counts), routes `routes/landmarks.py`, map layer `landmarks` in `routes/mapview.py` (live grid + pyramid; `_cells` keeps each layer by its own centre). UI: `context/LandmarkDrawerContext.jsx` (`openLandmark`), `components/LandmarkDetail.jsx` (InfoShell order: media + credit, people row (who's checked in) + heart, name, category pill, place, About, check-in, photos, comments, admin-only Share), `LandmarkMedia.jsx` (Commons image or the category placeholder, `PhotoCredit`), `LandmarkPhotos.jsx`, `LandmarksPanel.jsx` (Community tab), `GarageLandmarks.jsx` (Garage tab: List / Passport, by country / category), `PassportStamp.jsx` (`PassportStamp`, `StampMoment` via celebrate()), `pages/LandmarkDetailPage.jsx` (`/landmarks/:id`), `lib/landmarks.js` (categories, `placeLine`, `creditLine`, `stampStyle` ink + angle).
- Event photos: `routes/event_photos.py` (GET/POST /events/{id}/photos, DELETE /event-photos/{id}, `can_add_photos`, `purge_event_photos`), UI `components/EventPhotos.jsx` in EventDetail.
- Comments: `routes/comments.py` (GET/POST /comments, PATCH/DELETE /comments/{id}, /heart, /pin, /comments/mention-suggestions, /users/{id}/block, /me/blocks, /admin/comments/recent, /community/activity), `services/comments.py` (resolve_target visibility, counts via reactions.attach; `purge_comments(target_type, ids)` cascade — comments, hearts, `comments:{type}:{id}` rollups, `mention:`/`host_update:` alerts, alerts linking to the deleted item, reports archived — called after vehicle delete (`routes/garage.py`), route delete (`routes/trips.py`), event delete (`routes/events.py`), photo delete + `purge_event_photos` (`routes/event_photos.py`), Reset data / account deletion (`routes/profile.py` `_reset_data`, `services/account_erasure.py` for the member's photos on others' events), admin member delete (`routes/admin.py`); `purge_orphan_comments` startup sweep over vehicle/route/event/event_photo). UI: `CommentsSection.jsx`, `CommentCount.jsx`, `CommunityActivity.jsx`, `BlockedMembers.jsx`, `pages/admin/RecentComments.jsx`.
- Vehicle notes: `car_records.notes` only, visible to whoever can see the vehicle. The old owner-only note store was removed 2026-12-14 (fresh databases); startup drops an empty `vehicle_private_notes` collection (`server.py` `_drop_private_vehicle_notes`, leaves it if not empty).
- Vehicle delete (`DELETE /garage/{id}`, owner or admin) recomputes XP/badges for the vehicle's owner, never the admin. `GET /garage` items carry `has_encyclopedia`.
- `GET /api/garage` attaches `reactions`, `my_reaction`, `comment_count` (CarRecord fields) so the owner's info page shows the heart total.

---

## 4. Data model (MongoDB)

Indexes are declared in `server.py` startup (and a few route files' `ensure_indexes`). Collections in use (2026-12-14):
`users`, `user_sessions`, `car_records`, `routes`, `events`, `event_checkins`,
`event_interest`, `event_reports`, `follows`, `reactions`, `notifications`,
`notification_log`, `push_subscriptions`, `vehicle_info`, `news_sources`,
`scan_jobs`, `scan_events`, `render_cache`, `media_deletions`, `data_exports`,
`content_reports`, `moderation_appeals`, `moderation_whitelist`, `bug_reports`,
`dmca_requests`, `support_requests`, `email_outbox`, `email_verifications`,
`email_changes`, `password_resets`, `mfa_challenges`, `known_devices`,
`alert_tokens`, `login_attempts`, `register_attempts`, `security_events`,
`security_settings`, `blocked_ips`, `ai_rate_events`, `geo_rate_events`,
`support_rate_events`, `forgot_pw_rate_events`, `resend_verify_rate_events`,
`ops_events`, `integration_health_state`, `dep_vuln_seen`, `dep_report_state`,
`launch_checklist` (unused since 2026-12-12), `spotlight_state`, `whats_new`, `app_meta`,
`comments`, `comment_hearts`, `user_blocks`, `event_photos`, `event_photo_hearts`,
`landmarks` (Phase 25: ~6.5k imported by the one-time `2026-12-19_phase25_landmarks` migration; `geo` 2dsphere, stored `heart_count`/`checkin_count`/`last_checkin_at` with category-prefixed sort indexes), `landmark_checkins` (unique `landmark_id`+`user_id`: once ever; `user_private` mirrors the profile setting), `landmark_photos`, `landmark_rate_events` (limiter fallback), `landmark_suggestions` (Phase 26: `status` pending/approved/rejected/withdrawn, `geo` 2dsphere; approved ones become `landmarks` with `source: "member"`, `creator_id`, `creator_private`/`creator_deleted`); `users.landmark_approvals` (approved landmark ids: +50 XP each in `compute_xp`),
`usage_readings`, `usage_events` (Phase 7, TTL 30 d, per env).

Notable fields: `car_records.spot_sort_at` (spotted_at else created_at; set by CarRecord validator, backfilled at startup; drives the Newest/Oldest spotted sorts), `car_records.art_style`, `sprite_image`, `sprite_prev`/`art_style_prev`
(during a redraw), 2dsphere `geo` + text index; `users.avatar_frame`,
`users.technical_looks_used`; `car_records.is_toy`/`is_fictional`/`visibility`/`owner_private`, `routes.owner_private`/`vehicle_private`, `events.visibility`, `app_meta` (What's New publish lock); `car_records.sprite_draft`/`art_style_draft`/`draft_*` (unsaved garage render, owner-only).

---

## 5. Preview vs production
- **Preview demo data** (`scripts/demo_seed.py plant|clean`, images drawn by `scripts/demo_images.py`): 5 `demo-*@example.com` members plus data shared with member.test and admin.test.
  - The script refuses any APP_URL that isn't the preview host.
  - Every record is tagged `demo: true` with an id starting `demo-`. Images live in `<app>/<category>/demo/` and are listed in `demo_meta`. The original test-account fields are snapshotted there and restored by `clean`.
  - Review and test cleanups never touch `demo` rows (`seed_info.py clean` skips them, and the isolated suite uses a throwaway DB).

| Area | Preview | Production |
|---|---|---|
| Address | Emergent preview host (`APP_URL` runtime env) | https://artgarage.app (www → apex) |
| Publishing | Emergent preview of this workspace | Published from this workspace (2026-12-14) |
| Database | Emergent preview MongoDB | Owner's Atlas, `DB_NAME=ArtGarage` (fresh 2026-12-14) |
| Security keys | own preview values | own production values (README §5b to rotate) |
| R2 / Resend / OpenAI | shared credentials; R2 folder `pixelgarage-preview/` | shared; R2 folder `pixelgarage/` |
| Redis | same Upstash, keys prefixed per environment (`core/cache.py` `_NS`) | same |
| CSRF cookie | Secure; SameSite=None; Partitioned + header echo | SameSite=Lax, same-site |
| CORS | `CORS_ORIGINS` + runtime `APP_URL` only | `CORS_ORIGINS` (apex + www) |

---

## 6. Cross-cutting rules worth knowing before editing
- **Content removal:** No existing content may be removed without the owner's approval. Move or restyle freely; list removals (and duplicates) for approval first (PRD §4).

- Keyboard: modal layers use `hooks/useFocusTrap.js` (focus in, Tab trap, focus back to the opener; yields to pop-ups stacked on top); custom pop-ups must carry `role="dialog"` + `data-state="open"` so `lib/openDialog.js` Escape layering sees them (ReportDialog does). Hold-to-confirm (ConfirmContext) also works by holding Space/Enter.
- Caches: `core/cache.py` `cached()` (TTL) and `cached_swr()` (stale-while-revalidate: Community stats + leaderboard rows refresh in the background after 60s).
- Layer order (z-index): info overlay 2000, render screen 2300, shadcn dialogs/drawers 2600, popovers/menus/selects 2700, confirm dialog 3000. New full-screen layers must sit below 2600 or pop-ups opened from them hide behind. Escape handlers on custom overlays must check `lib/openDialog.js` first.
- Guest writes are blocked in `demo_readonly` middleware; only `_GUEST_WRITE_ALLOW` bypasses it.
- CSRF double-submit applies to cookie-authenticated requests.
- Ownership: garage/route/event writes filter by `user_id`/`creator_id` (admins may moderate events/routes).
- Buttons: always the standard classes in `frontend/src/index.css` — `btn-primary-cozy` / `btn-ghost-cozy` for main actions, `btn-secondary-cozy` (theme secondary colour, owner-approved spots only), `btn-danger-cozy` for delete/remove/stop, `btn-toggle-cozy` (+`is-on`) for on/off toggles, `btn-pill-cozy` for compact inline ones; same tier + size within a row. No custom button styling without owner approval (PRD "BUTTON STYLE").
- Image prompts: never name unwanted objects ("no roll cage" primes one); Technical looks use `GARAGE_SCRIPT` glyph tags, never real or fictional alphabets.
- Security posture: [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md) for anything touching auth, uploads or admin.

---

## Info shell and info layout (Phase 10)

- `components/InfoShell.jsx` hosts route and event info (via `RouteDrawerContext` / `EventDrawerContext`, `openRoute` / `openEvent`).
  - Desktop: centred panel (`info-shell`, `info-shell-close`, `info-shell-backdrop`).
  - Phone: `MobileDrawer`, a non-modal Vaul drawer with our own backdrop, scroll lock and `useFocusTrap`. The vehicle overlay uses the same `MobileDrawer` on phones (`vehicle-info-overlay`, `vehicle-info-handle`, `vehicle-info-backdrop`), but keeps its own desktop panel and zoom-from-card motion.
  - Outer testids stay `route-drawer` / `event-drawer`.
  - `useBackClose(open, onClose, skipRef)`: contents get `closeForNav` so navigating away doesn't also pop history.
- `/routes/:id` and `/events/:id` pages only redirect to a background list and open the shell. Vehicles keep `?focus=` (+ `comments=1`).
- **Content order on every info page:** media → people row (credit + hearts; first on the page when there is no media, e.g. an event without a cover) → title block → main actions → content sections → comments → Manage. Share buttons are creator-only and live in the Manage section on info pages (`info-share-row` on vehicles, `route-share-btn`, `event-detail-share`), styled with `INFO_ACTION_CLASS`. On the vehicle page the title block is title → Scanned/Toy/Fictional pill line (`info-kind-line`) → details lines → rarity/spotlight pills. The vehicle page has no "View on map" button; the place name links to the map. Build it from `components/InfoBlocks.jsx`: `InfoTitle`, `InfoDetails`/`InfoDetail` (icon + one statement; `sub` = muted line), `InfoPill` (tones muted/primary/route; `onClick` makes it a button), `InfoPills`, `InfoActions` + `INFO_ACTION_CLASS`, `ViewOnMapButton`, `InfoSection` (icon + sentence-case h2), `PeopleRow` (credit + hearts), `ManageSection` + `ManageButtons`.
- **Route info page details order (owner, 2026-12):** distance → duration → weather → `Route` Driven (date) · pin place → "Driven in <vehicle>" (vehicle-type icon, else Car; `InfoLink`, plain text when private/gone) → Passes <landmarks>.
- **Vehicle info page details order (owner, 2026-12):** type → year → generation → trim → colour → Spotted (date) · pin place → `Route` "Route(s) driven: A, B and C" (`InfoLink` + `joinNodes`) → Spotted at <landmark>. No separate Route Driven / Driven in sections.
- **Toolbar row (Garage):** one button sits beside the search on phones (`flex-row`); the vehicle tab's two buttons drop to their own row below 640px.
- **Card building blocks (Phase 13):** the same `components/InfoBlocks.jsx`, sized for cards. Card order is media → title (+ type line) → details lines → pills → footer (credit · comments · hearts).

  | Block | Use |
  |---|---|
  | `CardTitle` | Card title (Fredoka base; `small` / `truncate`) |
  | `CardDetails` / `CardDetail` | Icon + one statement (Nunito xs, truncates); `sub` = muted line. Card lines (owner, 2026-12): line 1 = `Info` + "type · …" (vehicle year · colour, route stats, event type · repeat; landmarks use the category icon + category label instead of a pill); line 2 = date · place (vehicle `Eye` Spotted, route `Route` Driven, event `Calendar` date · time). A place is always preceded by the inline `MapPin` with `INFO_INLINE_ICON_CLASS` (cards, compact passport list and info pages); landmark place lines use `CardDetail pin` (the pin as the row icon, in the inline-pin colour, aligned with the other row icons). Landmark and check-in cards show no member or date |
  | `InfoPill size="sm"` + `CardPills` | Card pills. `PILL_BASE` / `PILL_SIZE` / `PILL_ICON` are shared with `KindPills` and `ScannedTag` (both take `size`) |
  | `HeartCount` / `CommentCount` | Read-only footer counts (owner, 2026-12): cards never heart, only the info page `ReactionBar` does; `HeartCount` reads the shared reaction store so it updates after hearting. Landmark footer: comments · hearts · `MapPinCheck` check-ins (icon + number, "N check-ins" label), right-aligned |
  | `CardFooter` | Dashed-top footer row; `wrap` lets the right-hand group drop below the credit instead of cutting the name (event cards) |
  | `CardPerson` | Avatar + label ("Spotted by / Driven by / Hosted by") + name. `CardCredit.jsx` wraps it in a profile button; EventCard uses it static |
  | `CARD_ACTION_CLASS` | Small ghost action (route card Map) |
  | `CompactCard` + `COMPACT_GRID_CLASS` | Thumbnail · title · details. Used by Similar vehicles and Spotted in the community; `CompactThumb` (in `SimilarVehicles.jsx`) is the image / type-icon placeholder |
  | `TYPE_LINE_CLASS` | "CAR · TOY · 1967" type line on cards, the vehicle info page and the encyclopedia pages |
  | `InfoSpec` | Spec cell shared by vehicle Specs and encyclopedia Specs, with the "estimated" tag |

  - `Gallery.jsx` exports `VehicleCardDetails` ("year · colour", "Spotted (date)"), used by the Garage card and the Community card.
  - `EventCard.jsx` exports `LivePill`, also used on the event info page.
  - The encyclopedia entry and model pages are full routed pages built from `InfoTitle` / `InfoDetail` / `InfoSection`. Entry page order: About → Specs → Garage Lore → Spotted in the community → Similar vehicles.
  - Content check: `scripts/info_review/card_inventory.py` with `p13_seed.py`.
- **Discover (Phase 15):** `CommunityPanel.jsx` renders the whole Discover body as six `DiscoverSection`s: Leaderboards → This week's highlights → Trending this week → Coming up → By the numbers → Hall of fame.
  - The building blocks are in `DiscoverBlocks.jsx`: `DiscoverSection` (h2 + icon; `hideEmpty` uses CSS `has-[[data-discover-item]]`), `DiscoverGroup` (sub-heading, deep-link ref/flash), `VehicleTitle` (InfoBlocks; the two-tone make + model on every vehicle card), `DiscoverChip` (the one chip style; `active` for the jump bar), `DiscoverJumpBar` (sticky section shortcuts; `JUMP_SECTIONS` in `CommunityPanel`; ResizeObserver tracks which sections are on screen, a scroll listener sets the active chip) and `LeaderboardRow` (seasonal + tabs + "You").
  - Hall of fame and Most discussed use `CompactCard` rows (`CompactRow`).
- **Side-scrolling rows (owner, 2026-12):** every horizontal scroller is `components/ScrollRow.jsx` (one hook-free component: ResizeObserver + MutationObserver + scroll) which fades whichever edge has more content past it (`fade="card"` on card-surface toggles, `"background"` on page rows; `radius` matches the row's corners; `<testid>-fade-left/right`). Covered: Community Feed/Discover/News/Encyclopedia toggle, `CategoryToggle` (Community, Garage, Encyclopedia), Map layer/filter row, Discover jump bar, `CompactRow` (Hall of Fame Rarest + Most loved, Most discussed, profile Rarest Finds), Scenes of the Week, Scene gallery, Top upcoming events, notification filter chips. New scrollers must use it.
- **Toolbars (owner, 2026-12):** `SearchBox` is `h-10` and `FilterSortMenu` / Garage Types use `btn-md` (40px, rounded-xl), so the row lines up. Tab/toggle bars (Community view toggle, Map filter row, `CategoryToggle`) all use `rounded-xl`.
- **Landmark info page (owner, 2026-12):** Check in is the main action in `InfoActions` (Interested slot, `INFO_ACTION_CLASS`; "Check in" / "In your passport", hint in its tooltip); no Check-in section. Check-in avatars open profiles (the list is public members only). `LandmarkPhotos` carries its own top dashed divider like Comments, so there is exactly one line after More Info in every state.
- **Info page place (owner, 2026-12):** `InfoPlace` (InfoBlocks) = inline pin + place name, opens the map; used on the vehicle (Spotted · place), route (Driven · place) and landmark (Checked in · place, or the place alone) date · place lines. Landmark More Info hides the `website` fact (data kept) and ends with the dashed divider.
  - It hosts `SceneShowcase`, `CommunityActivity` and `TopEventsRow`, each of which still makes its own fetch.
- **Place on cards (Phase 14):** `CarRecord.place_name` is looked up once at save (`routes/geo.place_label`, used by scan + manual capture).
  - It uses the same Nominatim zoom-10 lookup and "City, ST" label as the info page, run on the stored (already fuzzed when obscured) coordinates. A failed lookup returns None.
  - `VehicleCardDetails` shows "Spotted (date) · place", with "near" when obscured. Cards never do lookups.
- **Trending on route cards:** `GET /routes/feed` adds `trending_rank` / `trending_this_week` from the same `_trending_ranked` the route info page uses.
- **Layers:**
  - A custom pop-up portaled to `<body>` (`ReportDialog`, `RenderSheet`) carries `role="dialog" data-state="open"` and is wrapped in `FocusLayer`, so a drawer's Radix focus trap pauses underneath.
  - A layer's own Escape handler uses `dialogAbove(el)`; plain `openDialog()` means "any pop-up open".
- **Info → info links (Phase 11):**
  - `VehicleDrawerContext` (`openVehicle(id, { own })`) shows `CommunityVehicleInfo` with `stacked` (desktop z 2200, above the route panel). It is used by route "Driven in" and `SpottedInCommunity` (encyclopedia pages).
  - Its host renders inside the route/event drawer providers; the provider wraps them.
  - Desktop shells are portaled to `<body>`, so open order = page order for `dialogAbove`.
- **Event hearts:** `services/reactions.TARGET_TYPES` includes `event`; `/community/react` checks event existence and the host. `notify_reaction` handles events.
- **Phase 12:**
  - `GET /events/top` reuses `list_events(sort="hearted")` and keeps events starting within 30 days.
  - Event `recap` = `{note, photo_ids, updated_at}`, plus `recap_notified`. `_public` exposes `host_recap` and points `recap_photos` at the chosen photos.
  - `vehicle_info.body_style` is filled in the same info AI call. `GET /encyclopedia/similar?key=` does the scoring (style +4, type +2, overlapping years +2, make +1; needs a shared style/type/make and a score of 2+).
- Tooling and a section map are in `memory/product/phase10/part2_handoff.md`; the scripts are in `scripts/info_review/`.

## Style conventions (review 2026-12-15)

Derived from `design_guidelines.json`, `index.css` and established screens (Home hero, DailyQuests, Profile tiles, Admin System/Overview, ops/dependency emails). Follow these for any new UI or email copy.

- **Fonts/roles:** see "Design system" below (Phase 16 replaced the old VT323/uppercase rule).
- **Casing:** headings, banner titles, buttons, chips, detail labels = sentence case ("Keep your streaks alive", "Share my profile", "Last checked"). Profile stat-tile labels are the one Title Case exception ("Quest Streak", "Total Scans"). Never start a visible label lowercase ("month", "storage") — use words people read ("Resets", "This month").
- **One statement per line:** secondary info goes on its own muted line under the main value (Nunito `text-xs text-muted-foreground`), not chained into one row. Helper text is a full sentence ending with a period. Banners: icon + bold title + one sentence per line.
- **Separators:** "·" only between two short numeric metrics in dense admin data cells ("2.1 MB · 1,187 docs"). Never between sentences or phrases. An em dash may join two clauses inside one sentence ("Done for today — a fresh quest drops tomorrow.").
- **Numbers & dates:** thousands separators (`toLocaleString`); % as given by the API (≤ 1 decimal); durations "1h 20m" / "45m"; day counts spelled out in sentences and chips ("3 days", "3-day streak"), compact "3d" only as a stat-tile value. Dates "Jan 1, 2027" (no time unless it matters; times in emails as "Dec 15, 06:00 UTC"); recency "8 min ago" / "Just now".
- **Admin data rows:** bordered sections inside a card divided by `mt-4 border-t-2 border-border pt-3`; section header = lucide icon `h-4 w-4 text-primary` + Fredoka title + muted "(context)"; right side = bold value + muted "of total" + `font-data` % in emerald/amber/destructive; bar `h-3 rounded-full bg-muted`; detail rows `rounded-lg border-2 border-border bg-background/40 px-3 py-1.5` (label left Nunito body, value right `font-data` detail).
- **Alerts:** `AlertBanner` (pages/admin/UsageLimits.jsx) = the ops critical-banner pattern (`rounded-xl border-2 p-4`, destructive or amber tint, ShieldAlert/AlertTriangle `h-5`). Member nudges use the primary-tinted `rounded-2xl border-2 border-b-4` banner (StreakRiskBanner).
- **Buttons:** see "Design system" below. No emoji; lucide icons only.
- **Tone:** member UI is friendly second person with a clear next step ("Collect a vehicle before midnight to keep your 3-day spotting streak."). Admin text is factual and short; a fix hint is its own sentence.
- **Emails:** shared `_shell`; intro paragraph 14px (body step); section `h2` Fredoka 16px with a muted "(count/context)"; data in headed tables (grey header row, one fact per cell); status boxes green ✓ / amber / red ⚠ (`#2e7d43` / `#8a6d1f` / `#b23b2e`); one CTA button at the end.

## Design system (Phase 16, round 1: foundations)

Enforced by `python3 scripts/style_guard.py` (0 violations required; allow-list `scripts/style_guard_allow.txt`, each entry has a reason). Surface record: `memory/product/phase16/coverage.md`. Colour roles are round 2 and unchanged here.

**Type scale.** The only text sizes in `frontend/src` are the seven tokens in `tailwind.config.js` `fontSize`. No `text-[Npx]` and no stock `text-xs`…`text-9xl` outside `components/ui/`.
| Token | Size | Use |
|---|---|---|
| `text-page` | clamp 28→36px | page titles, hero stat values, wordmark |
| `text-section` | 18px | section headings (`.section-heading`), dialog titles |
| `text-sub` | 16px | sub-headings, row/setting titles, `btn-lg` |
| `text-title` | 15px | card titles (`CardTitle`, `VehicleTitle`) |
| `text-body` | 14px | body text, `btn-md`, data-font kickers |
| `text-detail` | 12px | details lines, pills, `btn-sm`, pill toggles |
| `text-fine` | 11px | fine print (11px floor, Q-41) |

**Fonts.** Fredoka = headings, titles, buttons. Nunito = body, details lines and dates. `font-data` (Share Tech Mono, was the misnamed `font-vt323`; replaces admin `font-mono`) = numbers and stats, kicker labels, status/rarity pill text (all display pills via `PILL_BASE`) and admin data values. Data text is normal case: no `uppercase`/wide tracking. Write the literal in sentence case ("Spotted by", "Locked"); raw status values get `capitalize`.

**Section headings.** `.section-heading` (Fredoka `text-section` bold, icon `h-4` plus a caller colour) = the Discover heading style. Used by `DiscoverSection`, `SectionHeading` (Home), Settings/Profile/Admin/Events section titles and every former `h2` Fredoka heading.

**Buttons and pills (`index.css`).**
- Actions are rounded rectangles: a variant (`btn-primary-cozy` / `btn-ghost-cozy` / `btn-secondary-cozy` / `btn-danger-cozy`) plus one size (`btn-sm` / `btn-md` / `btn-lg`). Icon-only buttons are `btn-icon` (40px: overlay close, header, carousel) or `btn-icon-sm` (32px: inline dismiss, row tools). Share buttons are actions (`SHARE_BTN` = ghost `btn-md`).
- Toggles, filters and tabs all use the one round pill, `.pill-cozy`. Selected = `.is-on`, `aria-pressed`, `aria-selected` or `data-state=active`. It replaces `btn-toggle-cozy`, `btn-pill-cozy`, `DiscoverChip` tones and every hand-rolled rounded-full toggle.
- Display pills (`InfoPill`/`PILL_BASE`, admin `Badge`) have no hover or press styles unless they are links.
- Tappable non-button surfaces (cards, tiles, rows, swatches, menu items, option cards, avatar pickers) carry `.tap-surface` (focus ring only), so the guard can tell them apart from buttons.

**Icons.** Two sizes, `icon-sm` (14px: inside lines and pills) and `icon-md` (16px: buttons, headings), plus `icon-art` (40px) for empty-state, tour and loader illustrations only. One stroke width (`svg.lucide { stroke-width: 2 }`; no `strokeWidth`/`size` props). Dictionary (one icon per concept, full list in `style_guard.py` `ICON_DICTIONARY`):
share Share2 · date Calendar · driven date Route (route cards and the route info page) · event CalendarDays · comments MessageCircle · filter SlidersHorizontal · back ArrowLeft · close X · admin ShieldCheck · heart Heart · place MapPin · map Map · route Route · artwork/AI Sparkles · settings Settings · type Shapes · generation GitBranch · trim Tag · traits/badge Award · colour PaintBucket · rarity (concept) Gem · time Clock · distance Ruler · delete Trash2 · edit Pencil · add Plus · search Search · info Info · warning AlertTriangle · success CheckCircle2 · loading Loader2 · what's new Megaphone · holiday PartyPopper · theme Palette · highlights Star · garage Warehouse · owned Key · mark read CheckCheck · quest Target · streak Flame · leaderboard Trophy · news Newspaper · landmark Landmark · check-in MapPinCheck · passport Stamp · list view List. Landmark categories (Phase 25, `lib/landmarks.js`): Race Tracks Gauge · Famous Roads & Passes Mountain · Car-Culture Spots CarFront · Historic Garages & Factories Wrench · Transport Museums Building2 · Airports & Airfields Plane · Marinas & Harbours Anchor · Heritage Railways & Stations TrainFront · Space Centres & Launch Sites Rocket · Velodromes & Cycling Landmarks Bike · Off-Road & Trail Parks TreePine.
- Sparkles is only for artwork and AI, in the `SPARKLES_FILES` surfaces listed in the guard.
- Rarity levels each get a distinct icon via `rarityIcon(tier)` (`lib/rarity.js`): common Circle, uncommon Triangle, rare Diamond, epic Star, legendary Crown, mythic Flame. Rarity pills show only that icon, with no extra gem.
- Emblem glyph maps keyed by backend names (badges, challenges, quests, notification kinds, event types) are allow-listed.

**Colour roles (Phase 17, round 2).** Each colour has one job. Checked by `scripts/theme_contrast.py` (34 themes; AA text pairs 4.5, role colours on surfaces 3, accent and pin distinctness) and by the guard's colour rules.
- `primary`: interactive and selected only (buttons, links, `pill-cozy` on-state, active nav/tabs, focus rings). Decorative icons use `text-muted-foreground`; decorative tints use `bg-muted`/`border-border`.
- `secondary`: time and place only (`INFO_DATE_CLASS`, place links, `RelativeDate`, event dates). The guard allows it in `TIME_PLACE_FILES` or on a line with a date/place element. `btn-secondary-cozy` is retired.
- `accent`: celebration only: streaks, XP/level, badges and "New", Hall of fame (`DiscoverSection iconClass="text-accent"`), quest completion, spotlight, weekly challenge, standings, licence card, What's New, Supporter (`SUPPORTER_PILL`). Allowed in `CELEBRATION_FILES`. Every theme's accent differs from primary and secondary (hue ≥30° or lightness ≥15).
- `warning` / `success` (new, with `-foreground`, in every theme; Tailwind `bg-warning`, `text-success`, …) replace all amber/emerald/green/yellow/orange palette classes and hex values. `destructive` replaces red/rose.
- No hard-coded palette classes or hex outside the allow-listed data/art maps (rarity, badge tiers, canvas export, Leaflet SVG, artwork presets, holiday particles, admin log dots). `white`/`black` are allowed only for text and scrims over photos/artwork.
- Rarity pills are outlined (`lib/rarity.js` `cls`: opaque tint + coloured border + coloured text, with light/dark variants) and use the same hue in every theme, so they never read as buttons.
- Map pins: route, event and vehicle (primary) are distinct in every theme.
- Theme values were changed only where contrast or distinctness required it, by `scripts/theme_fix_p17.py`: lightness nudges and, where needed, the smallest hue rotation. Pre-change CSS is kept in `scripts/p17/index.css.before`.

**Visual interest (Phase 18, round 3).**
- `components/SectionHeading.jsx` `<SectionHeading kicker icon|Icon as testid>` is the only section heading: a data-font kicker above, then the heading with its section accent (a small icon tile holding the dictionary icon, or a thin rule when there's no icon). `DiscoverSection` passes `kicker` through. Card titles (h3) are not section headings.
- Kicker wording lives in one list, `lib/kickers.js` (`KICKERS`, `kicker(key)`). Kickers are **optional** (Phase 18b): use one only when it adds real context (where, when, what kind). Never repeat the heading, the page or the tab, and never say "Owner only" (Manage, Comments, Settings rows, admin tabs, info sections and legal sections have none). Add a key there, never inline text.
- A count beside a heading goes in `<SectionHeading count={n}>`. It renders `.heading-count` as its own flex child with the heading's 8px gap. The guard rule `heading-count` flags a count typed inside the title, and `p18b_sweep.py` flags a gap under 6px.
- `components/StatBox.jsx` `<StatBox icon label value sub to|onClick empty size="md|sm" active testid>` is the only stat box (Profile, Discover numbers, profile standings, Admin overview/security/system). Numbers use the data font, text values the heading font; `value == null` shows `empty`. Admin's `StatCard` is a thin adapter that renders StatBox (+ sparkline).
- `.data-display` (index.css) is the big data-font numeral for things that aren't stat boxes: level badge, 404, licence signature, fun-fact numbers.
- Celebrations: `lib/badges.js` `celebrate()` / `celebrateBig()` are the only burst. Calls within 150 ms merge into one; accent-coloured (rarity scans pass their own colours; accent wins when both fire); ≤1.5 s (75 ticks); the confetti canvas never takes pointer events; reduced motion gets a static accent frame (`data-testid="celebration-highlight"`) for 1.5 s instead. Fired by badge unlocks, level-ups and quest/streak completion (`lib/quests.js`).
- Guard rules added: `heading-shared` (raw `.section-heading`, or a hand-rolled Fredoka `text-section` bold h1/h2), `stat-shared` (local `function Stat*`, or `font-data text-page` outside StatBox), `brand-primary` (approved exception, allow-listed).
- **Approved brand exception (owner, Phase 18):** the two-tone vehicle title (model in primary, `VehicleTitle`) and "Garage" in the wordmark stay primary although they aren't interactive.


**Icon sizes and button pairing (Phase 18b).**
- Icon size tokens (index.css), chosen by context:
  - `icon-sm` (14): inside pills, `btn-sm` and inline text.
  - `icon-md` (16): the default for buttons, rows, menus and close buttons.
  - `icon-lg` (20): bottom tab bar, desktop nav, create-menu items, page-header tiles, notice and banner leading icons, progress-overlay steps, and settings and support row tiles.
  - `icon-xl` (24): Home and route-record tiles, the create (+) button, tours, encyclopedia and news card placeholders, public-profile stat tiles, and page-level loaders.
  - `icon-art` (40): empty-state illustrations.
  - `icon-feature` (48): status heroes (progress-screen car or palette, badge detail, auth/verify/confirm/reset pages, licence car).
  - `icon-feature-lg` (64): media placeholders (encyclopedia carousel).
  - Starting sizes came from the pre-design-pass code (`git show 2b24aed^`, `scripts/p18/icon_history.py`). `style_guard` rejects any other `icon-*` class and any h-/w-/size on an icon.
- Button heights pair up: `pill-cozy` = `btn-sm` = `btn-icon-sm` = 32px, `btn-md` = `btn-icon` = 40px, `btn-lg` = 48px.
  - Buttons that sit side by side share a size and shape.
  - A toolbar action next to pills is `btn-sm`, in its own group rather than a sibling of the pills.
  - Composer Cancel and Post are both `btn-md`.
  - A Manage-row toggle uses the action class with a selected state, not a pill.
  - Close buttons are always `btn-ghost-cozy btn-icon-sm` (guard rule `close-button`; shadcn's dialog close is restyled to match).
- Comment rows: the ⋯ menu sits top-right on the author line; the heart pill stays in the actions row. Both are 32px.
- Browser check: `scripts/info_review/p18b_sweep.py [390 1440]` flags same-row neighbours with heights more than 2px apart or a different shape (pill vs rect), and context icons below their size.


**Emails.** Same scale in px: 22 title, 14 body, 12 fine/footer, buttons 10px-radius rectangles. Email clients have no Share Tech Mono, so numbers stay in the body font.

## 7. Related living docs

- [PRD.md](PRD.md) — product requirements, decisions, owner preferences (the "why").
- [CHANGELOG.md](CHANGELOG.md) — dated history of changes and causes, newest first (What's New drafts read it; `routes/whats_new.py` `_changelog_since`).
- [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md) — mandatory security gate.
- [REDIS_SETUP.md](REDIS_SETUP.md) — Redis runbook.
- `README.md` (repo root) — overview + local setup.


## Scaling notes (Phase 19, round A)
- **Stored `heart_count`** on car_records, routes and events.
  - `services/reactions.toggle` keeps it in step with `$inc`.
  - `drop_user_reactions(uid)` (account delete, admin user delete) and `recount(pairs)` fix it after bulk deletes.
  - `backfill_heart_counts()` is the idempotent full re-sync, also run by the admin orphan cleanup.
  - "Most loved" is `find().sort(heart_count -1, created_at -1, id -1)` on index `most_loved`; garage and owner variants lead with user_id.
  - Top hearts takes the top N per kind from the same index and merges them.
  - Tests that seed reactions straight into Mongo must call `conftest.recount_hearts` (or `recount_hearts_sync`).
- **Routes `start`** is a GeoJSON Point of the first GPS point (`trips.start_point`, index `route_start` 2dsphere).
  - "Nearest" is `$geoNear` with skip/limit (`_nearest_routes`); routes without a start come after, as before.
  - `start` is stripped from API output.
- **Derived filter fields** on car_records:
  - `make_lc` is Python `str.lower`; filter on it with `make_cond()`.
  - `mm_key` equals `_MM_EXPR`; it backs `body_cond()`, set via `[DERIVED_SET]` after inserts and make/model edits.
  - Both conds fall back to the old regex/expression for records not yet backfilled (that branch is also index-backed via null).
  - Index `filter_<field>` = (field, created_at) for make_lc, color, art_style, vehicle_type, mm_key, rarity_score, is_toy, is_fictional, livery, trim and traits.
  - Reactions index (target_type, reaction, target_id).
  - Feed `*-counts` use a plain 30s TTL `cached()`, not SWR: SWR served a stale value and then a fresh one from the same key moments apart.
- **Ranked lists** always break ties deterministically (`_id`, member id or doc id); no `$sample`.
- **Leases** (`core/leases.py`): every background loop runs through `run_leased(name, interval, fn)` (or `acquire`): news, OpenAI usage, integrations heartbeat, dependency monitor and weekly report, digests (engagement, check-in reminders, email digests), the scan reaper, media-deletion retry and the backup.
  - Redis `SET NX EX` first, then the Mongo `job_leases` doc (unique _id, expires_at); if both are down the run is skipped.
  - The email outbox already claims each job atomically (`find_one_and_update` queued→sending, stale leases requeued after 5 min).
- **Nominatim** (`routes/geo.py`): everything goes through `_nominatim()`, behind a global 1 req/s slot.
  - The slot is Redis `SET NX PX 1000`; the Mongo `rate_slots` doc when Redis is down; a per-process pace if Mongo is down too.
  - Cache: Redis + in-process, keyed on 4-decimal coordinates, 30-day TTL; failures and "Approximate area" are never cached.
  - Saves store immediately with `place_pending` set, and `schedule_place_name()` fills `place_name` in the background (retry 2s/10s/60s/300s).
- **Checks:** `scripts/p19/backfill.py` (idempotent, safe on preview); `scripts/p19/load_test.py` (throwaway DB only: p95 per hot path plus a profiler COLLSCAN scan); `scripts/p19/api_parity.py` (before/after API diff); `tests/test_phase19.py`.

## Scaling notes (Phase 21, round B)
- **Precomputed community results** (`services/precompute.py`):
  - Jobs are registered by key (`precompute.register`): `community:stats`, `community:style-trends`, `community:boards`, `community:seasonal`, `feed:vocab` and `map:cells`.
  - Values live in the `precomputed` collection as `{value, at}`.
  - `get(key)` serves the stored value. If it is over 60s old, one leased background refresh runs. A missing key is computed inline once (single-flight per process).
  - `precompute_loop` (lease `precompute_all`) refreshes every key that has been requested at least once, each minute. A fresh database therefore never serves boards built before its data arrived.
  - Boards keep only their top 5 in `community:boards`. Every ranked member's `{rank, value}` is one doc in `lb_ranks` (`_id` = `board:user_id`, index on board), and only changed docs are written.
  - `ranks_for(uid, boards)` backs the leaderboards "me" row, standings and the seasonal "me".
  - The 5000-row (and 2000-member) caps are gone; champs and questers rank in Mongo.
- **Viewport map** (`routes/mapview.py`):
  - `GET /map/view?w,s,e,n,zoom,layers,mine,focus_*` returns `{pins: {scans, routes, events}, clusters: [...]}`.
  - **One clustering pass over every visible kind:**
    - All kinds share one 64px web-mercator grid (`_cell_expr` and its Python twin `_cell_xy`).
    - `_combine` turns a cell with exactly one item into that item's pin, and a cell with 2+ items (any mix) into one cluster.
    - An item is never both a pin and part of a cluster, and there are no clusters of 1.
    - Each cluster carries `kinds`, the member extent `bounds` [s, w, n, e], and `expand_zoom`: the first zoom where its members fall in different cells, capped at 17.
  - The bbox becomes a MultiPolygon (chunks at most 90° wide, vertices every 5°, split at the antimeridian), then exact lat/lng matching runs after `$geoWithin` (`car_geo`, `route_start`, `events_geo`).
  - From zoom 17 up, there are only pins.
  - Mine (owner, 2026-12): own captures and routes, events the member created (hosts), and landmarks they suggested that were approved (`source: member`, `creator_id`); curated landmarks stay hidden. Mine always clusters live (no pyramid).
  - At zooms 9 and below (excluding Mine), community vehicles and routes come from the `map_cells` pyramid: one doc per (zoom, cell) holding each layer's share, with zoom 9 built by aggregation and coarser zooms derived. Events and anything above zoom 9 are aggregated live and combined in the same pass.
  - Focused ids are pulled out of the live clusters and returned as pins. On pyramid zooms they stay in their cluster.
  - Also: `/map/home`, `/map/nearest` (`$geoNear`) and `/map/route-path/{id}` (popup line).
  - The old capped `/map/points`, `/map/routes` and `/events/map` were removed (2026-12-18). Tests use `conftest.map_pins()`, which calls `/map/view` at street level for the whole world.
  - Web:
    - `ViewportWatcher` refetches after pan and zoom; each answer replaces all markers.
    - `ClusterMarker` (mixed clusters get the `.map-cluster.mixed` double ring) sets the view to the bounds centre at `max(zoom + 1, min(fitZoom, expand_zoom))`.
    - `fanOut` spreads items saved at the same spot into a ring at zoom 17 and above.
- **Boot maintenance vs migrations:** `_boot_orphan_sweep` (orphaned comments, hearts and photos) runs on every boot, in the background under lease `boot_orphan_sweep`. Only true one-time backfills are in `_ONE_TIME_MIGRATIONS`.
- **Route payloads:**
  - Routes store their downsampled `path` (50 points) and `name_words`.
  - Lists project `_NO_POINTS`. `_ensure_paths` fills `path` for older records by reading only their points.
- **Events list:**
  - The stored `series_end` (`events.series_end()`, the moment `_occurrence` turns past) and `geo` are set on create and edit via `derived()`.
  - Lists filter `series_end` in index `events_list` (status, series_end, visibility). Records without it go through the exact check.
  - Only light rows are ranked, and full docs are built for the page only (`_page`, concurrently). `top_events` filters the 30-day horizon on light rows.
- **Migrations** (`core/migrations.py`):
  - `_ONE_TIME_MIGRATIONS` in server.py run in the background under lease `startup_migrations`. Each is recorded in `migrations` (`_id` = name) and never runs again; a failure retries on the next boot.
  - All former boot-time backfills are here: aircraft, diecast, visibility, private flags, spot_sort_at, session expiry date, heart-only, vehicle_info key, verified grandfathering, car geo, Phase 19 fields, search words, events derived fields, route paths, and login_attempts `last_at`.
  - Startup only checks indexes.
- **Rate limits** (`core/ratelimit._over`):
  - Redis `INCR` plus `EXPIRE` on a per-window counter (`rl:<coll>:<field>:<value>:<window>`). The Mongo rolling count in the old collections is the fallback.
  - `reset_rate(coll)` clears both.
  - The sign-up throttle (`register_attempts`, reservation-first) is unchanged.
- **TTL and timeouts:**
  - `login_attempts.last_at` (Date) has a 30-day TTL.
  - History collections keep no TTL (owner decision).
  - Mongo client: server selection and connect 5s, socket 30s, wait queue 10s, all env-overridable.
  - Redis client: connect and socket 2s.
- **Search:**
  - `car_records.sw`, `routes.name_words` and `users.name_words` hold lowercased words on multikey indexes.
  - `prefix_match(field, q, legacy)` requires every typed word to start a stored word. Records without the field fall back to the old substring regex.
  - `with_cond` ANDs it in without clobbering `$or`.
  - Feed suggestions use the precomputed `feed:vocab` plus a live count of vehicles added since it was built (`fresh_vocab`).
- **Count cache keys:** `facet_key` normalises `q` (case, spacing, word order, first 6 words) and multi-select value order.
- **Uploads** (`services/images.py`):
  - `POST /capture/manual/upload` and `POST /recognize/upload` are the only capture and scan entry points; the JSON base64 endpoints were removed on 2026-12-18. The file is spooled by multipart, and `payload` is a JSON form field. Tests use `conftest.post_capture()`, `post_recognize()` and `recognize_and_wait()`.
  - `intake_upload` reads in 1 MB chunks (413 past 9 MB) inside an image slot (`IMAGE_CONCURRENCY`, default 2).
  - JPEGs with a long edge over 2560 px decode at a reduced DCT scale (draft) and are re-saved. Web-sized photos pass byte-for-byte.
  - Heavy image steps run through `run_image` on a dedicated 2-thread pool.
  - The web app builds the form with `lib/image.photoForm`.
- **Checks:**
  - `scripts/p21/load_test.py`: throwaway DB with 200k vehicles, 50k routes and 5k events. It reports map, stats, events, search and boot timings plus a COLLSCAN scan.
  - `scripts/p21/upload_memory.py`: 10 concurrent ~9 MB uploads, worker RSS.
  - `scripts/p21/map_parity.py`: old endpoints against the viewport at high zoom, plus counts at low zoom.
  - `scripts/p21/map_check.py`: 390/1440 × sunny, midnight and noir.
  - `tests/test_phase21.py`.
  - Seeds that insert straight into Mongo should set `geo` (vehicles) and `start` and `path` (routes) to appear on the viewport map; `conftest` does.
