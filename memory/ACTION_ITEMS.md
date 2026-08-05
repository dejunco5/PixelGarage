# PixelGarage — Running Action Items

A living checklist of outstanding tasks. Check items off (`[x]`) as they're done; add new ones at the bottom of the relevant section.

---

## Paddle Go-Live (added 2026-07-26)

Code + config are switched to LIVE and verified. The remaining steps are **user actions in the Paddle dashboard (vendors.paddle.com)** plus a deploy. Real customers cannot be charged until these are done.

- [ ] **Approve domain** — Paddle → Checkout → Website approval → submit `pixelgarage.net` (and any other checkout subdomain). Until approved, the live checkout overlay will not load.
- [ ] **Set Default Payment Link** — Paddle → Checkout → Checkout settings → point it at the live checkout page on the approved domain (not localhost).
- [ ] **Complete business/KYC verification** — so the account can accept live payments.
- [ ] **Deploy** the current build to production (`pixelgarage.net`).
- [ ] **Live end-to-end test** (after domain approved + deployed):
  - [ ] Make one real purchase → confirm the tier activates and `/welcome` shows access.
  - [ ] Test cancel via the Settings → Membership → "Manage / cancel subscription" (Paddle portal).
  - [ ] Test a refund → confirm access auto-revokes.
- [ ] After go-live confirmed: consider whether preview `.env` should be moved back to sandbox for safe future testing (currently pointed at live per user choice; checkout overlay won't load on the preview domain).

---

## Security audit P3 hardening (added 2026-06) — DONE
- [x] Login/register timing enumeration fixed: bcrypt now runs on EVERY attempt via a precomputed `auth.DUMMY_PASSWORD_HASH` ($2b$12$) — login missing/passwordless path (routes/auth.py) and register existing-account path both do dummy bcrypt. Verified: non-existent vs existing-wrong-pw login medians now both ~0.09s (was skipping bcrypt for missing accounts).
- [x] CSP nonce for the two share HTML pages (routes/share.py /s and /gs): per-response nonce on <script> + route-level Content-Security-Policy header (global middleware setdefault lets it win). Verified header nonce == body nonce; meta-refresh fallback retained; Cloudflare injected script also inherits the nonce.
- [ ] TRUSTED_PROXY_HOPS (=3: Cloudflare+GCP LB+k8s): verify in PROD after deploy — do a couple failed logins from a KNOWN public IP, then Admin → Security Events; the logged `ip` on those login_failed events must equal your real public IP. If it shows an internal/Cloudflare IP, adjust the hop count and redeploy. (Emergent prod uses the same ingress, so 3 is very likely correct.)

## Security (added 2026-07-26)
- [x] Comprehensive security + privacy audit run; HIGH finding (client-controlled subscription tier) FIXED and verified. Legacy checkout retired, webhook replay window added, PII log scrub, CORS prod origin.
- [x] Full NoSQL-injection trace on non-payment routes — CLEAN, no vulns (allowlisted sorts, escaped regex, scoped queries, Pydantic scalars).
- [x] Deeper admin BFLA review — SOLID, all /admin/* gated by require_admin; founder/self protections in place.
- [x] Auto IP-block ENABLED (10 fails/15min -> 24h block); verified triggering. Tune or disable anytime in admin Security tab.
- [x] Live key subscription.write/read scope added (confirmed via GET /subscriptions 200). In-place upgrade/downgrade + preview live.

## Scalability (added 2026-07-26)
- [x] Offload bcrypt to a threadpool (auth no longer blocks the event loop).
- [x] Offload PIL image work (scan/sprite paths) to threadpools.
- [x] Redis (Upstash) wired in PREVIEW via REDIS_URL (rediss:// TLS); verified cache uses it.
- [x] Motor pool sizing: core/db.py now sets explicit maxPoolSize=50 (env MONGO_MAX_POOL_SIZE), minPoolSize, maxIdleTimeMS. Caps total conns = replicas*workers*maxPoolSize so the app can't exhaust the DB connection limit.
- [x] AI concurrency limiter made DISTRIBUTED (core/cache.py DistSem, Redis ZSET + Lua atomic acquire, lease self-heal, local asyncio.Semaphore fallback). services/ai.py uses `async with _AI_SEMAPHORE.slot():`. Effective AI concurrency now global (=AI_MAX_CONCURRENCY) not per-worker → prevents provider 429s when scaled out. Verified peak concurrency enforced.
- [x] Operational alerting: services/ops_alerts.py emails ADMIN_INBOX (throttled via cache.rate_gate, shared across workers) on: Paddle IP-allowlist fail-open, webhook processing failure (then 500 so Paddle retries), and refund/chargeback processed. Wired in routes/payments.py webhook.
- [ ] Production MongoDB: point MONGO_URL at a managed replica set (e.g., Atlas M10+); app auto-creates indexes on boot, no code change. NOTE: Emergent provides a managed prod DB by default — bring-your-own Atlas only needed for dedicated high-scale capacity (confirm connection cap with support@emergent.sh). Tune MONGO_MAX_POOL_SIZE for the tier.
- [ ] Production: run multiple Uvicorn workers/replicas (state is in Mongo/Redis, so horizontal scaling is safe & code is now worker-safe); ensure --reload is off. This is a DEPLOY setting (not code) — verify in Emergent deployment settings.
- [x] Durable email queue: `email_outbox` collection + background worker (services/email.py) with retries + exponential backoff (1,2,4..60min, 6 attempts). `fire_email` and all transactional senders (verification/reset/welcome/account-exists/new-device) now enqueue. Atomic status-claim = multi-worker safe; survives restarts; stale 'sending' leases requeued after 5min; sent/failed TTL-purged after 3 days; permanent failure fires an ops alert. Verified: enqueue→sent in 2s (delivered@resend.dev), example.com→backoff retry, registration routes through queue.
- [x] Render offload: heavy PIL polaroid/collage moved to a ProcessPoolExecutor (core/render_pool.py, RENDER_POOL_WORKERS=2, thread fallback) + rendered-PNG cache (`render_cache` collection, TTL: polaroid 24h / collage 1h). Verified: 1st render 2.1s → cache hit 0.26s (~8x), PNG bytes stored/served. Endpoints /api/s/{id}/polaroid.png and /api/gs/{id}/collage.png.

## Deployment env (added 2026-07-26) — CRITICAL for go-live
- [ ] In Emergent DEPLOYMENT settings, set ALL production env vars (they do NOT carry over from preview .env): REDIS_URL, PADDLE_ENV=production, PADDLE_API_KEY, PADDLE_WEBHOOK_SECRET, PADDLE_* product/price IDs, REACT_APP_PADDLE_ENV, REACT_APP_PADDLE_CLIENT_TOKEN, REACT_APP_PADDLE_*_PRICE_ID, CORS_ORIGINS, and MONGO_URL/DB_NAME.
- [ ] Provision production MongoDB (Atlas replica set) and set its MONGO_URL/DB_NAME in the deploy env (preview DB is dev-only; data is isolated).

## Full production env checklist (added 2026-06, names only — never store values here)

CLARIFIED (support-agent authoritative, 2026-06): Emergent AUTO-PROVIDES in prod (no action):
MONGO_URL + DB_NAME (managed production DB — separate from preview; own Atlas only needed for self-managed high-scale replica set), REACT_APP_BACKEND_URL, backend<->frontend routing.
=> This is why a bare deploy "just works" and persists data. App RUNS without the manual vars below, but the FEATURES depending on them silently don't work.

UPDATED (2026-08-05): Object storage migrated OFF Emergent to a bring-your-own
S3-compatible bucket (Cloudflare R2) — see backend/services/storage.py.
EMERGENT_LLM_KEY is no longer read anywhere in the codebase; it's replaced by
STORAGE_ENDPOINT_URL/STORAGE_BUCKET/STORAGE_ACCESS_KEY_ID/STORAGE_SECRET_ACCESS_KEY/STORAGE_REGION,
which now MUST be set manually (no Emergent auto-provisioning). Use separate
buckets for preview/dev vs. production so test uploads never land in real data.

MUST set manually in deployment settings (do NOT carry from preview):
- Infra/security: REDIS_URL, CORS_ORIGINS (real domain, never *), SECRET_KEY (strong unique — missing/weak = broken/insecure sessions)
- Object storage: STORAGE_ENDPOINT_URL, STORAGE_BUCKET, STORAGE_ACCESS_KEY_ID, STORAGE_SECRET_ACCESS_KEY, STORAGE_REGION (R2 or other S3-compatible; use a PRODUCTION-only bucket)
- Paddle backend (server-only): PADDLE_ENV=production, PADDLE_API_BASE, PADDLE_API_KEY, PADDLE_WEBHOOK_SECRET, PADDLE_PRO_PRODUCT_ID, PADDLE_SUPPORTER_PRODUCT_ID, PADDLE_PRO_MONTH_PRICE_ID, PADDLE_PRO_YEAR_PRICE_ID, PADDLE_SUPPORTER_MONTH_PRICE_ID, PADDLE_SUPPORTER_YEAR_PRICE_ID
- Paddle frontend (public): REACT_APP_PADDLE_ENV=production, REACT_APP_PADDLE_CLIENT_TOKEN, REACT_APP_PADDLE_PRO_MONTH_PRICE_ID, REACT_APP_PADDLE_PRO_YEAR_PRICE_ID, REACT_APP_PADDLE_SUPPORTER_MONTH_PRICE_ID, REACT_APP_PADDLE_SUPPORTER_YEAR_PRICE_ID
- AI/email/push: AI_PROVIDER, GEMINI_API_KEY, OPENAI_API_KEY, RESEND_API_KEY, RESEND_FROM, REPLY_TO, ADMIN_INBOX, VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY (REUSE preview keys or push subs invalidate), VAPID_SUBJECT, BOOTSTRAP_ADMIN_EMAIL, APP_URL (prod URL), REACT_APP_ADSENSE_CLIENT (only if using ads)

Boot-time guard (backend/core/config.py): when PADDLE_ENV=production the backend REFUSES to start if any Paddle key/price ID is missing, SECRET_KEY unset, or CORS_ORIGINS still has localhost. MONGO_URL/DB_NAME/PADDLE_ENV/SECRET_KEY already fail loud.

Verify/conditional:
- STRIPE_API_KEY — legacy; app uses Paddle now. Omit unless a Stripe path is still live.
- ENABLE_HEALTH_CHECK — set if deployment health probe expects it.

Emergent auto-handles (no action):
- REACT_APP_BACKEND_URL (auto prod backend URL), WDS_SOCKET_PORT (preview dev-only).


## Admin System panel + CDN-for-shares (2026-06) — DONE
- [x] CDN-for-shares: share polaroid/collage PNGs uploaded to object storage; endpoints 302→/api/media (immutable). render_cache stores media_url. Fallback to inline bytes if storage down. NOTE: preview ingress forces no-store (artifact); prod honors immutable header.
- [x] Admin System panel: /admin 'System' tab — Redis/DB/email-queue/share-cache health, recent ops-events (ops_alerts now persist to db.ops_events, 30d TTL), email-outbox viewer + per-row/retry-all. Endpoints: GET /admin/system-health, GET /admin/email-outbox, POST /admin/email-outbox/retry (require_admin). Verified iteration_126.json (backend 6/6, frontend 100%).
