# Art Garage

Art Garage (https://artgarage.app) is a web app for car spotters. Members photograph
vehicles, AI identifies them, and each spot becomes a collectible artwork in one of
many art styles (including the Technical family: Blueprint, Technical Cutaway,
Exploded View, X-Ray View, Patent Drawing). Members build a garage, earn badges and
quests, share to the community feed, record driving routes and join events.
Vehicles are filed under 15 real types (Car through Spacecraft); toys and fictional
vehicles are labels on top of a real type, with their own badges and rarity. Vehicles,
routes and events are Public or Private (Private = Link only: hidden from the community,
open by link); locations are Exact or Approximate ("near …"); a private profile lists
everything as Private. Collecting a vehicle locks in its
details.
Admins publish release notes on the What's New page (`/whats-new`). AI drafts them
from `memory/CHANGELOG.md`, so add a dated entry there (newest first) for every change
members can see.

Web only — there is no mobile app in this repo.

## Stack

- `frontend/` — Create React App (via craco) + shadcn/Radix UI + Tailwind
- `backend/` — FastAPI + Motor (async MongoDB driver)

Outside services (all owner accounts): MongoDB Atlas (production), Cloudflare R2
(image storage), Upstash Redis (cache/rate limits), Resend (email), OpenAI
(moderation), Google Gemini (members bring their own key), browser Web Push (VAPID).

For a map of the code, see `memory/CODE_ATLAS.md`.

## Local setup

### Backend

```
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # at minimum MONGO_URL, DB_NAME, SECRET_KEY, APP_URL
.venv/bin/uvicorn server:app --reload --port 8001
```

- Needs a MongoDB instance (local or Atlas) via `MONGO_URL`.
- `requirements.txt` lists only what the backend imports (plus uvicorn, email-validator for
  `EmailStr`, tzdata, watchfiles for `--reload`, pytest/pytest-xdist) and their dependencies,
  pinned. Add a package only with `pip install X` and then add its pin (and any new dependency
  pins) by hand — don't `pip freeze >` the whole environment, which re-adds unused packages.
- Image uploads need S3-compatible storage: `STORAGE_ENDPOINT_URL`, `STORAGE_BUCKET`,
  `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY` (use a separate bucket or
  prefix from production).
- Optional: `REDIS_URL`, `RESEND_API_KEY`, `OPENAI_API_KEY`, VAPID keys. See
  `backend/core/config.py` for the full list and production requirements.

### Frontend

```
cd frontend
yarn install
cp .env.example .env   # REACT_APP_BACKEND_URL=http://localhost:8001
yarn start
```

Runs at http://localhost:3000. All API routes are under `/api`.

- `package.json` lists only what the website imports or its build/test tools need (CRA via
  craco, Tailwind v4 via `@tailwindcss/postcss`, ESLint for `yarn lint`, Playwright + `mongodb`
  for `yarn e2e`). Add a package by hand with `yarn add X` (never npm) and commit the updated
  `yarn.lock`; remove it with `yarn remove X` when the last import goes. Shadcn files in
  `src/components/ui/` are added only when used — delete the file and its `@radix-ui/*` package
  together when nothing imports it. Install with `yarn install --frozen-lockfile` to check the lock
  matches.

## Development

Development happens in Emergent (preview environment); changes reach GitHub via
Emergent's "Save to GitHub" (direct to `main`). Production is published from this same
Emergent workspace to `https://artgarage.app` (fresh Atlas database `ArtGarage` since
2026-12-14).

---

## Handoff and operations

Everything a new developer/agent needs to take over. Keep this section current
(same rule as `memory/CODE_ATLAS.md`).

### 1. Read first, in this order

1. This README.
2. `memory/PRD.md` — product requirements, owner decisions and standing preferences
   (e.g. web-only, no unsolicited edge-case fixes, ask preview vs production for bug reports).
3. `memory/CODE_ATLAS.md` — map of the code, data model, preview vs production.
4. `memory/SECURITY_CHECKLIST.md` — required before touching auth, uploads, admin or secrets.
5. `memory/CHANGELOG.md` — dated history, newest first (search it; don't read it end to end).
6. As needed:
   - **Standing rules:** PRD §4 (CONTENT REMOVAL, DESIGN SYSTEM, COLOUR ROLES, WORDING, SECURITY, SCALABILITY).
   - **Design system:** CODE_ATLAS "Design system" section, enforced by `scripts/style_guard.py`.
   - **Scaling notes:** CODE_ATLAS "Scaling notes" for Phases 19 and 21. Precompute, viewport map, migrations, rate limits and uploads are covered there.
   - **Product docs:** `memory/product/`. Start with `overview.md`; each `phaseN/` holds `requirement.md` and `journeys.md`, plus inventories, `coverage.md` (phase16) and `strings.md` (phase20).
   - **Other references:** `memory/REDIS_SETUP.md`, `design_guidelines.json`, `auth_testing.md`.

### 2. Settings (environment variables)

Values are never stored in the repo. Read in `backend/core/config.py` (and a few services).
"Prod" = the backend refuses to start in production without it.

| Setting | Purpose |
|---|---|
| `MONGO_URL`, `DB_NAME` | Database (production: Atlas, `DB_NAME=ArtGarage`) |
| `APP_URL` | Public site address (production `https://artgarage.app`); used in links/emails |
| `CORS_ORIGINS` | Allowed site origins, comma-separated (apex + www). Prod: no localhost |
| `SECRET_KEY` | Signs sessions/tokens. Prod |
| `BYOK_FERNET_KEY` | Encrypts members' saved Gemini keys. Prod |
| `MFA_FERNET_KEY`, `MFA_RECOVERY_PEPPER` | Encrypt two-factor secrets / hash recovery codes. Prod |
| `BACKUP_ENCRYPTION_KEY` | Encrypts database backups. Prod |
| `BOOTSTRAP_ADMIN_EMAIL` | The email that becomes admin once registered and verified |
| `STORAGE_ENDPOINT_URL`, `STORAGE_BUCKET`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`, `STORAGE_REGION` | Cloudflare R2 image storage |
| `REDIS_URL` | Upstash Redis (cache, rate limits, render concurrency) |
| `RESEND_API_KEY`, `RESEND_FROM`, `ADMIN_INBOX`, `REPLY_TO` | Email (sender domain `notifications.artgarage.app`, inbox `info@artgarage.app`) |
| `PREVIEW_EMAIL_ALLOWLIST` | Preview only (optional, comma-separated): the only addresses that get real mail in preview, besides any `@resend.dev` test address and `ADMIN_INBOX`. Defaults to `BOOTSTRAP_ADMIN_EMAIL`. Everything else is logged and recorded in the outbox as `suppressed`. Ignored in production |
| `OPENAI_API_KEY` | Content moderation (fails closed when missing) |
| `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` | Browser push notifications (must be a matching pair) |
| `DB_QUOTA_MB`, `OBJSTORE_QUOTA_MB` | Storage gauges on the admin dashboard; also the Database/Object storage rows of Admin → System "Usage limits" (warning 80 %, critical 90 %) |
| `RESEND_MONTHLY_LIMIT`, `RESEND_DAILY_LIMIT` | Optional: your Resend plan's monthly / daily email limits (e.g. `3000` / `100` on Free). Resend's response headers only say how many were *used*; with these set, Admin → System "Usage limits" shows % used and warns at 80 % / 95 %. Leave unset → "used" count only, no % and no warning. The app never calls Resend's `/usage` API |
| `OPENAI_ADMIN_KEY` | Optional (`sk-admin-…`, read-only usage scope): used **only** to read this month's moderation usage from `GET /v1/organization/usage/moderations` for Admin → System "Usage limits" (hourly in production; on demand in preview, cached 1 h). These reads don't use moderation quota. Missing/rejected → the OpenAI row says "Admin key missing/invalid" and only 429s are tracked |
| `OPENAI_MODERATION_MONTHLY_BUDGET` | Optional monthly moderation token budget for the OpenAI row's % (default `100000`); warns at 80 % / 95 %. A day above 5× the previous 7-day average (and ≥ 2,000 tokens) shows a yellow "Unusual spike" |
| `TRUSTED_PROXY_HOPS` | Proxies in front of the app, so real visitor IPs are logged |
| `REACT_APP_BACKEND_URL` (frontend) | API base address used by the website |

Optional tuning (sensible defaults): `MONGO_*_POOL_SIZE`, `MONGO_MAX_IDLE_MS`,
`AI_MAX_CONCURRENCY`, `RENDER_POOL_WORKERS`, `STORAGE_POOL_WORKERS`, `SCAN_JOB_TIMEOUT_SEC`,
`SPRITE_MAX_EDGE`, `SPRITE_JPEG_QUALITY`, `ACCOUNT_MAX_FAILED`, `ACCOUNT_LOCKOUT_MIN`,
`REGISTER_MAX_PER_IP`, `REGISTER_WINDOW_MIN`, `FORGOT_PW_MAX_PER_IP`, `EMAIL_VERIFY_HOURS`,
`MFA_ISSUER`, `GOOGLE_*_MODEL`, `BACKUP_DIR`. Testing only: `FAKE_AI`, `TEST_USER_PASSWORD`,
`GEMINI_API_KEY` (production has no app-owned Gemini key; members bring their own).

**Critical:** when moving hosts, copy `BYOK_FERNET_KEY`, `MFA_FERNET_KEY`,
`MFA_RECOVERY_PEPPER`, `BACKUP_ENCRYPTION_KEY`, `SECRET_KEY` and the VAPID pair
**unchanged**. New values make saved Gemini keys, two-factor setups, backups,
sessions and push subscriptions unusable (if they must change, follow the checklist in
§5b). Never copy preview data into production.

**Preview vs production (2026-12-14):** separate databases (preview: Emergent preview
MongoDB; production: Atlas `ArtGarage`) and separate security keys (`SECRET_KEY`, the
Fernet keys, MFA pepper, VAPID pair). They share the same Cloudflare R2, Upstash Redis,
Resend and OpenAI credentials: images go to a per-environment R2 folder
(`pixelgarage/` production, `pixelgarage-preview/` preview) and Redis keys are prefixed
per environment (`core/cache.py`). Preview therefore sends real email and runs real
moderation — test only with example.com addresses (`memory/test_credentials.md`).

### 3. Running the tests and guards

**Run everything in one command:** `scripts/check_all.sh`. It runs lint, then `style_guard`, `wording_guard` and `theme_contrast`, then the full backend suite, then e2e.
- Steps run one after another, never in parallel, because MongoDB's open-file limit is easily hit when two test databases are built at once.
- It stops at the first failure and prints a PASS/FAIL summary. Logs go to `/tmp/check_all/`.
- The checklist it serves is "Definition of done" at the top of `memory/CODE_ATLAS.md`.

**Running the pieces on their own:**
- **Guards (each must report 0):**
  - `python3 scripts/style_guard.py`: design system.
  - `python3 scripts/wording_guard.py`: wording rules, over the string inventory. Regenerate the inventory with `python3 scripts/p20/strings.py`.
  - `python3 scripts/theme_contrast.py`: AA contrast in every theme.
- **Frontend:** `cd frontend && yarn lint && CI=false yarn build`.
- **Backend (full suite, `backend/tests` + `backend/e1_tests`):** `scripts/run_backend_tests.sh`.
  - It needs MongoDB on `localhost:27017` and `pip install pytest-timeout "moto[server]"`.
  - It creates a throwaway database (`artgarage_test_*`), a local S3 stand-in (moto) and its own backend on port 8021 (`scripts/backend_test_server.py`).
  - That backend runs with FAKE_AI, a dummy Resend key, canned news feeds and a moderation stand-in. It never sends email, never calls OpenAI (that key is shared with production) and never touches the shared R2 bucket.
  - Fixtures seed every account and the community data the tests need. The database is dropped at the end.
  - It takes about 3–4 minutes and runs with 0 skipped.
  - For a subset: `scripts/run_backend_tests.sh tests/test_x.py -k name`.
- **Browser tests (isolated, never preview):** `scripts/run_backend_tests.sh __e2e`. It starts the same throwaway backend, DB and fake email and AI, plus a dev server on :3100 pointed at it, then runs `yarn e2e`; extra args go to Playwright.
- **Load and parity checks (throwaway DB or read-only):**
  - `scripts/p19/load_test.py` and `scripts/p21/load_test.py`: 200k vehicles on a throwaway DB, dropped at the end.
  - `scripts/p19/api_parity.py before|after|diff`: compares API responses on demo data.
  - `scripts/p21/map_parity.py`, `scripts/p21/cluster_check.py` and `scripts/p21/map_check.py`: map checks.
  - `scripts/p21/upload_memory.py`: upload memory check.
- All tests run locally; there is no GitHub Actions / CI (turned off 2026-12-15).

**Preview safety rules:**
- Tests and checks never write to preview data.
- They use only the throwaway DB guard (`DB_NAME` must start with `artgarage_test_`, enforced in both conftests) and `@example.com` addresses.
- Never point the load scripts at preview.
- Preview shares email, moderation, R2 and Redis credentials with production (see §2). Anything that writes for real must stay inside the test runner's stand-ins.

**Preview demo data:** persistent demo data for reviewing the app. Every demo record has `demo: True` and an id starting `demo-`.
- `python3 scripts/demo_seed.py plant` recreates it. This is idempotent and refuses to run anywhere but preview.
- `python3 scripts/demo_seed.py clean` removes it and restores member.test / admin.test.
- Keep it in place: only approved, idempotent field backfills may touch it.
- Review-script data has its own cleanup: `python3 scripts/info_review/seed_info.py clean` removes the `tscheck-*` records.
- `scripts/cleanup_demo_accounts.py [--dry-run]` removes old seeded demo and guest accounts.

### 4. Hosting requirements

- **Always-on backend.** Background jobs run inside the backend process (email
  outbox, news refresh, scan cleanup, health checks, dependency monitor, digests,
  backups), not as separate scheduled jobs. A host that sleeps idle servers will stop them.
  The Monday 09:00 UTC "Weekly health update" email to `ADMIN_INBOX` (service outages over the past
  7 days, usage limits and space, then the add-ons/dependency report; once per ISO week) is sent
  automatically from **production only**; in preview use Admin → Dependencies → "Email report".
  The OpenAI usage poller (`OPENAI_ADMIN_KEY`, hourly) also runs in production only.
  Currently runs as a single worker: `uvicorn server:app --host 0.0.0.0 --port 8001 --workers 1`.
- **One address for site and API.** Serve the website and `/api/*` from the same
  domain so sign-in cookies and CSRF protection work (production is same-site).
- **Domain:** `artgarage.app` primary; `www.artgarage.app` redirects to it. Don't
  reintroduce `pixelgarage.net`.
- **Database access:** add the new host's outgoing IP addresses to the Atlas network access list.
- Set `TRUSTED_PROXY_HOPS` to match the new proxy setup, then confirm the security
  log shows real visitor IPs.

### 5. First admin on a new production database

No admin password is ever seeded. Register on the live site with the
`BOOTSTRAP_ADMIN_EMAIL` address, verify the email, sign in, then turn on two-factor
sign-in when prompted (required for admins). Admin rights apply as soon as that
email is verified (checked live; startup also records the flag). Nobody else can
claim that address via registration or email change.

### 5b. Publishing from a new workspace

Secret values are entered only in Emergent's secure Secrets form — never in the repo or chat.

1. On the old production site: turn off two-factor sign-in on the admin account (new
   security keys make existing two-factor setups unreadable).
2. Generate fresh security keys in the app: Admin → System → Key generator
   (`SECRET_KEY`, `BYOK_FERNET_KEY`, `MFA_FERNET_KEY`, `MFA_RECOVERY_PEPPER`,
   `BACKUP_ENCRYPTION_KEY`, VAPID pair).
3. In the new workspace's deployment Secrets set those keys plus `MONGO_URL`, `DB_NAME`
   (`ArtGarage`), `CORS_ORIGINS` (apex + www), `APP_URL` (`https://artgarage.app`),
   `BOOTSTRAP_ADMIN_EMAIL`, the shared R2 / Redis / Resend / OpenAI values.
   `STORAGE_REGION` must be `auto`; `REDIS_URL` is the Upstash **TLS redis URL**
   (`rediss://…`), not the REST token.
4. Save & Redeploy; check Admin → System integrations are green.
5. Move the `artgarage.app` (and `www`) domain to the new deployment.
6. Sign in, re-enable two-factor on the admin account, and re-save your Gemini key
   (members' saved keys also need re-entering if `BYOK_FERNET_KEY` changed).
7. Shut down the old deployment.

### 6. Feature notes

- **Vehicle info page** — the same page opens from the Garage and from Community cards/spotlights (`VehicleInfoOverlay` via `CommunityVehicleInfo`). Visitors get a read-only view with the driver, hearts, comments and Report; owners get editing controls. Tap the image to see it full size. Vehicle comments live here, so the same thread shows in Community and the Garage.
- **Vehicle notes** follow the vehicle's visibility (Public / Private-by-link) and are moderated; they live only on the vehicle record.
