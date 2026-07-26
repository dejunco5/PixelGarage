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
- [ ] Production MongoDB: point MONGO_URL at a managed replica set (e.g., Atlas M10+); app auto-creates indexes on boot, no code change. Tune Motor maxPoolSize for high concurrency.
- [ ] Production: run multiple Uvicorn workers/replicas (state is in Mongo, so horizontal scaling is safe); ensure --reload is off.

## Deployment env (added 2026-07-26) — CRITICAL for go-live
- [ ] In Emergent DEPLOYMENT settings, set ALL production env vars (they do NOT carry over from preview .env): REDIS_URL, PADDLE_ENV=production, PADDLE_API_KEY, PADDLE_WEBHOOK_SECRET, PADDLE_* product/price IDs, REACT_APP_PADDLE_ENV, REACT_APP_PADDLE_CLIENT_TOKEN, REACT_APP_PADDLE_*_PRICE_ID, CORS_ORIGINS, and MONGO_URL/DB_NAME.
- [ ] Provision production MongoDB (Atlas replica set) and set its MONGO_URL/DB_NAME in the deploy env (preview DB is dev-only; data is isolated).

