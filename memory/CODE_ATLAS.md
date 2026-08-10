# PixelGarage — Code Atlas

A structural map of the codebase: where things live and what they do. This is a
**living document** — update it whenever you add/remove/rename a route file,
service, top-level frontend directory, or DB collection. It describes *shape*,
not history or decisions; for those see the sibling docs linked at the bottom.

Last verified against the tree: 2026-08-10.

---

## 1. Top-level layout

```
PixelGarage/
├── backend/          FastAPI + Motor (async MongoDB) API server
├── frontend/          Create React App (via craco) + shadcn/Radix + Tailwind
├── memory/            Living project docs (this file + PRD/CHANGELOG/etc — see §6)
├── scripts/           One-off/maintenance scripts
├── tests/             (top-level; see also backend/tests for the real suite)
├── test_reports/       Historical test run output
├── backups/           Local backup artifacts (git-ignored)
├── design_guidelines.json   Design-system tokens/reference
├── auth_testing.md, image_testing.md, test_result.md   Ad hoc test notes
└── README.md          Setup instructions (local dev, env vars)
```

Backend and frontend are independently runnable; `frontend/package.json`
proxies `/api` calls to `REACT_APP_BACKEND_URL`. See [README.md](../README.md)
for local setup.

---

## 2. Backend (`backend/`)

FastAPI app, entrypoint `backend/server.py`. MongoDB via Motor
(`core/db.py`), all collections accessed as `db.<collection_name>` with no
ORM. Config/env loaded once in `core/config.py` (fails loud in production if
required secrets are missing — see that file for the full env var list).

### 2.1 Request flow

```
server.py
  → CORS middleware
  → demo_readonly middleware   (blocks state-changing requests for guest sessions; CSRF double-submit check)
  → security_headers middleware (HSTS/CSP/nosniff/etc, applied to every response)
  → api_router (prefix "/api")
      → routes/*.py  (one router per feature area, listed in §2.3)
          → services/*.py  (business logic, shared across routes)
          → core/*.py      (cross-cutting infra: db, cache, auth deps, rate limiting…)
```

`server.py`'s `_run_startup()` is also the single source of truth for **every
MongoDB index** (compound indexes, TTL indexes, text index, 2dsphere geo
index) — check there before assuming a query is indexed. It also starts every
background scheduler/worker (backups, engagement emails, email outbox,
scan-job reaper, integrations heartbeat, dependency-vuln monitor).

### 2.2 `core/` — cross-cutting infrastructure

| File | Purpose |
|---|---|
| `config.py` | Env var loading + validation; Paddle/Mongo/CORS/prod boot-time guards |
| `db.py` | Motor client + `db` handle (pool size tunable via env) |
| `deps.py` | FastAPI dependencies (current user, optional user, admin gate) |
| `cache.py` | Shared caching helpers |
| `ratelimit.py` | Rate-limit primitives used across routes (AI calls, support forms, forgot-password, etc.) |
| `ip_blocklist.py` | Admin-managed IP blocklist (TTL-backed) |
| `paddle_ips.py` | Paddle webhook source-IP allowlist fetch/cache |
| `passwords.py` | Password hashing/strength checks |
| `security_log.py` | Security audit-trail writer (`security_events` collection) |
| `backup.py` | Nightly MongoDB snapshot scheduler (`mongodump`) |
| `digest.py` | Engagement email scheduler (Pro expiry, weekly recap, leaderboard) |
| `render_pool.py` | Worker pool for image rendering (sprite/polaroid/collage) |
| `executors.py` | Shared IO thread executor lifecycle |
| `feeds.py` | Shared feed/query-shape helpers used by community + trips |

### 2.3 `routes/` — one FastAPI router per feature area

All mounted under `/api` in `server.py`. Endpoint count is from a 2026-08-10
grep of `@router.(get|post|put|delete|patch)` — reflects *scale*, not intended
to be an exact API reference (read the file for the real signatures).

| File | Endpoints | Area |
|---|---|---|
| `admin.py` | 39 | Admin-only: system health, storage, dependency report, integrations health, launch checklist, user/content moderation, IP blocklist, ops events |
| `auth.py` | 18 | Register/login/logout, guest/demo session, email verify, password reset, MFA (TOTP) setup/verify, Google OAuth session, security "not me" alerts |
| `avatars.py` | 2 | Unlocked avatar sync |
| `community.py` | 21 | Public feed, search/suggest, trait/type/livery counts, content reports |
| `events.py` | 10 | Meetup events CRUD, map, ICS export, check-ins |
| `garage.py` | 14 | User's own vehicle collection: collect/notes/owned flags, type/livery counts |
| `geo.py` | 2 | Reverse geocode + location search (prefix `/geo`) |
| `hunts.py` | 1 | Active seasonal "hunt" state |
| `media.py` | 1 | Generic media proxy/serving by path |
| `notifications.py` | 8 | In-app notification list/read/unread/delete |
| `payments.py` | 8 | Paddle checkout, portal, plan change, webhook, membership renewal |
| `profile.py` | 16 | Own profile, public profile, badges, settings, timezone |
| `push.py` | 5 | Web push subscribe/unsubscribe/status/test (VAPID) |
| `quests.py` | 3 | Daily quests + reroll + leaderboard |
| `scan.py` | 6 | Vehicle recognition pipeline (recognize, job status, usage quota, holiday backgrounds) |
| `share.py` | 9 | Public share links + rendered PNGs (sprite/polaroid/collage) |
| `social.py` | 4 | Follow/unfollow/followers/following |
| `spotlights.py` | 1 | Active community spotlight |
| `support.py` | 3 | Bug report / DMCA / contact forms |
| `themes.py` | 3 | Holiday themes, unlocked themes, event themes |
| `trips.py` | 15 | Route recording: weather, routes CRUD, feed, suggest |
| `vehicle.py` | 1 | Vehicle-info lookup (make/model/trim enrichment) |

### 2.4 `services/` — business logic (called by routes, not exposed directly)

| File | Purpose |
|---|---|
| `ai.py` | AI provider dispatch for vehicle recognition (Google Gemini primary; see `AI_PROVIDER` env var) |
| `gemini_client.py` | Low-level Gemini API client |
| `images.py` | Image decode/validate/resize helpers |
| `sprites.py` | Pixel-art sprite generation |
| `backgrounds.py` | Background image/removal handling (`rembg`, neural segmentation) |
| `search.py` | Community/garage search + suggest logic |
| `geo.py` | Geocoding provider integration |
| `hunts.py` | Seasonal hunt logic |
| `quests.py` | Daily quest generation/tracking |
| `gamification.py` | XP/leveling/badge triggers |
| `leveling.py` | XP → level curve |
| `rarity.py` | Vehicle rarity scoring |
| `reactions.py` | Reaction (heart/rock/eyes) toggle + aggregation |
| `spotlights.py` | Spotlight selection logic |
| `challenge.py` | Weekly challenge logic |
| `vehicle_types.py` | Vehicle type/category taxonomy |
| `users.py` | User lookup/update helpers shared across routes |
| `mfa.py` | TOTP MFA challenge/verify |
| `payments.py` | Paddle API integration (checkout, webhook verification, plan changes) |
| `email.py` | Durable outbox-based email sending (Resend); worker start/stop |
| `notifications.py` | In-app notification creation |
| `push.py` | Web push send (pywebpush/VAPID) |
| `storage.py` | Object storage (S3-compatible / Cloudflare R2) client |
| `security_alerts.py` | New-device / security-event email alerts |
| `ops_alerts.py` | Ops/admin alert dispatch (webhook failures, refunds, IP fail-open) |
| `integrations_health.py` | Periodic heartbeat probe of external integrations + alerting |
| `dependency_report.py` | pip-audit/OSV dependency vulnerability monitor + weekly admin report |

### 2.5 `models/schemas.py`

All Pydantic request/response models in one file (28 classes as of
2026-08-10): `CarRecord`, `RegisterRequest`, `LoginRequest`,
`VehicleInfoRequest`, `RouteCreate`, `EventCreate`, `ReportCreate`, settings
and profile update payloads, etc. Grep this file first when you need a
request/response shape.

### 2.6 Other backend files

- `auth.py` (top-level, not `routes/auth.py`) — session/cookie/token
  primitives (`COOKIE_NAME`, `hash_token`, `constant_time_equals`, CSRF
  cookie/header names) used by `server.py` middleware and `routes/auth.py`.
- `badges.py`, `holidays.py`, `hunts.py`, `spotlights.py` (top-level) — static
  data/definitions backing the corresponding services.
- `demo_assets.py` — seed data for guest/demo sessions.
- `_sub_ui.py` — internal helper (check usages before assuming relevance).
- `dev_stubs/emergentintegrations/` — local stub replacing the (removed)
  Emergent LLM integration for dev/test; see `AI_PROVIDER` in
  [PRD.md](PRD.md).

### 2.7 `backend/tests/`

~65 pytest files, mostly named `test_iterNNN_<feature>.py` (iteration/feature
tag from when the work landed) plus feature-named files
(`test_admin_users_and_stats.py`, `test_privacy.py`, `test_ssrf_remote_image_fetch.py`,
etc). `conftest.py` + `_privacy_setup.py` hold shared fixtures. Run via
`pytest.ini` config at `backend/`.

---

## 3. Frontend (`frontend/src/`)

React 19 + React Router 7 + Tailwind + shadcn/Radix UI components +
TanStack Query. Path alias `@/` → `frontend/src/`.

### 3.1 Layout

```
frontend/src/
├── App.js            Route table (see §3.2) + top-level providers
├── pages/             One component per route, thin — compose components/ + lib/
├── components/        Feature components (~90 files, flat) + components/ui (shadcn primitives) + components/legal
├── context/            React context providers (auth, theme, settings, drawers, reactions…)
├── hooks/              Small reusable hooks (use-toast, useIsMobile, useIsTouch)
├── lib/                 Client-side logic/utilities (~30 files) — API client, domain helpers
├── config/              Static config (tiers.js)
├── constants/           testIds/ for e2e selectors
└── assets/              Static bundled assets
```

### 3.2 Routing (`App.js`)

Public routes: `/login`, `/verify-email`, `/reset-password`, `/privacy`,
`/terms`, `/refund`, `/s/:shareId` (public share), `/gs/:shareId` (public
garage share).

Protected routes (wrapped in `ProtectedRoute` + `Layout`): `/home`, `/scan`,
`/garage`, `/feed`, `/map`, `/routes/new`, `/routes/:id`, `/events/:id`,
`/subscribe`, `/welcome`, `/settings`, `/profile`, `/u/:userId` (public
profile), `/support`, `/admin`. `/routes` and `/pro` are redirects.

Note: despite "Protected", guests get a demo/guest session (see
`demo_readonly` middleware in §2.1) — most of these pages are still
browsable read-only without a real account.

### 3.3 `context/` — app-wide state

| File | Purpose |
|---|---|
| `AuthContext.jsx` | Current user/session, login/logout, guest state |
| `ThemeContext.jsx` | Holiday/seasonal theme + light/dark |
| `SettingsContext.jsx` | User settings (privacy, units, etc.) |
| `ConfirmContext.jsx` | Global confirm-dialog primitive |
| `RouteDrawerContext.jsx` / `EventDrawerContext.jsx` | Shared drawer/modal state for route & event detail |
| `SignupPromptContext.jsx` | Guest → signup nudge prompts |
| `ReactionsContext.jsx` | Reaction (heart/rock/eyes) state shared across feed cards |

### 3.4 `lib/` — non-visual logic (grep here before writing new utils)

Key files: `api.js` (axios client — all backend calls go through this),
`appEnv.js` (env/build info), `carData.js` (vehicle taxonomy), `mapUtils.js`,
`routeUtils.js`, `routeTags.js`, `eventUtils.js`, `rarity.js`, `tier.js`,
`quests.js`, `badges.js`, `notifications.js`, `push.js`, `paddle.js`
(checkout integration), `share.js`/`socialShare.js`/`social.js`,
`themes.js`, `vehicleTraits.js`, `vehicleTypes.js`, `paintFilter.js`,
`avatars.js`, `bgRecents.js`, `homeBanner.js`, `discord.js`, `sfx.js`,
`nav.js`, `scrollIntent.js`, `bugContext.js`, `useNoReferrer.js`, `utils.js`
(generic shadcn `cn()` etc).

### 3.5 `components/` (feature components, ~90 files, flat directory)

Grouped by the feature they serve (not physically subdirectoried — grep by
name prefix):

- **Scan/capture**: `CapturePanel`, `ResultView`, `ProcessingOverlay`,
  `BeforeAfterSlider`, `VehicleInfoOverlay`, `VehicleTraits`
- **Garage/feed**: `FeedCard`, `RoutesGrid`, `RouteCard`, `Gallery`,
  `CardMediaToggle`, `BadgeCard`, `BadgeVault`, `RarityBadge`, `TierPills`
- **Routes/map**: `RouteMap`, `RoutePreview`, `RouteDetailContent`,
  `RouteSaveDialog`, `RouteTags`, `NewRouteButton`, `LocationPicker`,
  `EventLocationPicker`
- **Events**: `EventCard`, `EventDetail`, `EventForm`, `EventsPanel`
- **Community/social**: `CommunityPanel`, `ReactionBar`, `SpotlightCard`,
  `SpotlightPills`, `SocialLinks`, `NotificationBell`, `SearchBox`,
  `ActiveFilterChips`, `FilterSortMenu`, `CategoryToggle`
- **Profile/settings**: `ProfileEditor`, `ProfileStandings`,
  `ManageMembership`, `PasswordStrength`, `PushToggle`, `ThemePicker`,
  `BackgroundPicker`, `PrecisionToggle`
- **Onboarding/growth**: `WelcomeTour`, `DemoTour`, `DemoBanner`,
  `SignUpNudge`, `ProNudge`, `StreakRiskBanner`, `DailyQuests`,
  `DailyWeeklySection`, `WeeklyChallenge`, `LevelProgress`
- **Sharing**: `ShareMenu`, `ShareOptions`, `ShareGarageDialog`,
  `ShareSpriteButton`
- **Seasonal**: `HolidayBanner`, `HolidayEffects`, `HolidayHunt`,
  `HolidayTableReminder`, `SeasonalSection`
- **Chrome/layout**: `Layout`, `BottomTabBar`, `PageHeader`,
  `NavigationManager`, `ProtectedRoute`, `BackToTop`, `PullToRefresh`,
  `ResponsiveModal`, `ConsentBanner`, `LegalModal`, `EmptyState`, `Skeleton`,
  `RetroLoader`
- **Legal**: `components/legal/PrivacyContent.jsx`, `TermsContent.jsx`
- **UI primitives**: `components/ui/*.jsx` — 46 shadcn/Radix-wrapped
  components (button, dialog, dropdown-menu, form, table, tabs, toast,
  etc). Treat these as vendored — prefer composing over editing.

### 3.6 `pages/`

One file per route (see §3.2), plus `pages/admin/` for admin sub-views. Pages
are thin: they wire up data fetching (via `lib/api.js` + React Query) and
compose `components/`.

### 3.7 Testing

- `frontend/e2e/*.spec.js` — Playwright end-to-end tests
  (`auth.spec.js`, `guest-browsing.spec.js`, `routes.spec.js`,
  `scan-and-garage.spec.js`, `subscribe.spec.js`), config in
  `playwright.config.js`, shared helpers in `e2e/helpers/`.
- ESLint config: `eslint.config.js` (flat config). Gotcha: CRA's build step
  ignores this file entirely — CI runs `eslint` as a separate check, not as
  part of `yarn build`.

---

## 4. Data model (MongoDB, no ORM)

Collections are created implicitly; indexes are all declared in
`server.py::_run_startup()` (§2.1). Known collections as of 2026-08-10 (from
index declarations): `users`, `user_sessions`, `car_records`, `login_attempts`,
`mfa_challenges`, `register_attempts`, `routes`, `scan_events`, `scan_jobs`,
`notifications`, `push_subscriptions`, `follows`, `events`, `event_interest`,
`content_reports`, `payment_transactions`, `event_checkins`, `ai_rate_events`,
`support_rate_events`, `forgot_pw_rate_events`, `resend_verify_rate_events`,
`known_devices`, `alert_tokens`, `security_events`, `blocked_ips`,
`email_verifications`, `password_resets`, `email_outbox`, `render_cache`,
`ops_events`, `reactions`.

`car_records` has a 2dsphere `geo` index (GeoJSON, backfilled from lat/lng)
for `$geoNear` feed sorting, plus a text index across
make/model/color/body_type/user_name for search.

---

## 5. Key cross-cutting behaviors worth knowing before editing

- **Guest/demo read-only enforcement** lives in `server.py`'s
  `demo_readonly` middleware, not in individual routes — a small allowlist
  (`_GUEST_WRITE_ALLOW`) is the only way a POST/PUT/DELETE/PATCH bypasses the
  guest block. New state-changing endpoints are guest-blocked by default;
  add to the allowlist only for genuinely session-less/token-authenticated
  actions (documented inline per entry).
- **CSRF** is double-submit-cookie, checked only for cookie-authenticated
  requests (Bearer-token requests are exempt — no ambient credentials).
- **Security headers** (CSP, HSTS, X-Frame-Options, etc.) are set globally
  in `server.py`, not per-route.
- **All backend security posture** is governed by the standing checklist in
  [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md) — re-check it before
  merging anything touching auth, payments, uploads, or admin routes.

---

## 6. Related living docs (do not duplicate here)

This atlas covers **structure** (where code lives, what it's for). For
everything else, see:

- [PRD.md](PRD.md) — product decisions, feature history, architecture
  rationale (the "why").
- [CHANGELOG.md](CHANGELOG.md) — dated history of fixes/audits/features.
- [ACTION_ITEMS.md](ACTION_ITEMS.md) — outstanding work / running TODO.
- [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md) — mandatory security gate
  for security-relevant changes.
- [REDIS_SETUP.md](REDIS_SETUP.md), [POST_DEPLOY_SMOKE_TEST.md](POST_DEPLOY_SMOKE_TEST.md) —
  operational runbooks.
- `README.md` (repo root) — local dev setup.

## 7. Maintenance note

When you add a new route file, service, top-level frontend directory, or DB
collection, update the relevant table above in the same change. This doc is
meant to stay cheap to update (tables, not prose) — resist turning it into a
second changelog.
