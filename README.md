# Art Garage

Art Garage (https://artgarage.app) is a web app for car spotters. Members photograph
vehicles, AI identifies them, and each spot becomes a collectible artwork in one of
many art styles (including the Technical family: Blueprint, Technical Cutaway,
Exploded View, X-Ray View, Patent Drawing). Members build a garage, earn badges and
quests, share to the community feed, record driving routes and join meetups.
Vehicles are filed under 15 real types (Car through Spacecraft); toys and fictional
vehicles are labels on top of a real type, with their own badges and rarity. Vehicles,
routes and events are Public or Private (Private = hidden from the community, open by
link); a private profile lists everything as Private. Collecting a vehicle locks in its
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

## Development

Development happens in Emergent (preview environment); changes reach GitHub via
Emergent's "Save to GitHub" (direct to `main`), and production is deployed from Emergent.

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
6. `memory/REDIS_SETUP.md`, `design_guidelines.json`, `auth_testing.md` — as needed.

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
| `OPENAI_API_KEY` | Content moderation (fails closed when missing) |
| `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` | Browser push notifications (must be a matching pair) |
| `DB_QUOTA_MB`, `OBJSTORE_QUOTA_MB` | Storage gauges on the admin dashboard |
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
sessions and push subscriptions unusable. Preview and production use separate values,
databases and storage prefixes — never copy preview data into production.

**Preview status (2026-12-14):** preview-only `SECRET_KEY`, `BYOK_FERNET_KEY`,
`MFA_FERNET_KEY`, `MFA_RECOVERY_PEPPER`, `BACKUP_ENCRYPTION_KEY` and the VAPID pair were
generated fresh for preview (preview DB had 0 users). **Pending owner, preview:**
`STORAGE_*`, `REDIS_URL`, `RESEND_API_KEY`, `OPENAI_API_KEY` — to be added through the
secure secrets form. Until then preview boots and browses fine, but image uploads, email
(so real sign-up and password reset return "email unavailable") and moderation-gated
writes (fail closed) don't work. Test accounts: `memory/test_credentials.md`.

### 3. Running the tests

- Backend: `cd backend && pytest tests/ -n 0` against a running backend + test
  database. CI (`.github/workflows/backend-tests.yml`) shows the exact setup, the
  excluded real-Gemini test and deselected seed-dependent tests.
- Frontend: `cd frontend && yarn lint && CI=false yarn build`.
- Browser tests: `cd frontend && npx playwright install chromium && npx playwright test`
  (`E2E_BASE_URL` defaults to `http://localhost:3000`; see `frontend-e2e.yml`).
- CI runs all three on every push to `main`.

### 4. Hosting requirements

- **Always-on backend.** Background jobs run inside the backend process (email
  outbox, news refresh, scan cleanup, health checks, dependency monitor, digests,
  backups), not as separate scheduled jobs. A host that sleeps idle servers will stop them.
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

### 6. Feature notes

- **Vehicle info page** — the same page opens from the Garage and from Community cards/spotlights (`VehicleInfoOverlay` via `CommunityVehicleInfo`). Visitors get a read-only view with the driver, hearts, comments and Report; owners get editing controls. Tap the image to see it full size. Vehicle comments live here, so the same thread shows in Community and the Garage.
- **Vehicle notes** follow the vehicle's visibility (Public / Private-by-link) and are moderated. Notes written while they were owner-only stay private (`vehicle_private_notes`) until the owner saves them again.
