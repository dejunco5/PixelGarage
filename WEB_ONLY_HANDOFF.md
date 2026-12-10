# Art Garage — Web-Only Handoff (for the new Full Stack job)

> **Read me first.** This project is being moved into a **fresh Full Stack (web) job** via GitHub import.
> The previous job was created as a **cross-platform (web + mobile) fork**, and its deployment build keeps
> failing because the platform buildspec injects an Expo/EAS step (`cd /workspace/mobile`) for a mobile app
> that was **intentionally removed**. The new job exists to escape that cross-platform deployment flag.
>
> **THIS APP IS WEB-ONLY. Do NOT reintroduce `/app/mobile`, Expo, React Native, or any native-mobile backend code.**

---

## 0. How to locate and use this document
- This file lives at the **repository root**: `/app/WEB_ONLY_HANDOFF.md`.
- Companion context also lives in `/app/memory/PRD.md` and `/app/memory/CHANGELOG.md`.
- Tell the new agent, verbatim:
  > "Read `/app/WEB_ONLY_HANDOFF.md` at the repo root before doing anything. It is the source of truth for this web-only app. Also read `/app/memory/PRD.md` and `/app/memory/CHANGELOG.md`. Do not reintroduce any mobile/Expo code."

---

## 1. What the app is
- **Art Garage** (internally some identifiers still use the legacy name "PixelGarage" / `sprite_*` — keep those internal names unchanged; user-visible wording is "art"/"artwork").
- A **web** application: car-enthusiast platform — AI artwork generation from vehicle photos, garage, encyclopedia, community/social, events/trips, hunts/quests, news, gamification (badges/XP), moderation + appeals.
- Stack: **React** web frontend (`/app/frontend`) + **FastAPI/MongoDB** backend (`/app/backend`). All backend routes are under `/api`.

## 2. Hard constraints (do NOT break these)
1. **Web only.** No mobile/Expo/React Native. "Mobile" only ever means responsive browser layout.
2. **No payments, subscriptions, Pro-tier product features, or advertising.**
3. **Member-triggered AI uses the member's own Gemini key (BYOK) — NO owner-key fallback.** Manual / photo-only capture must work **without** a Gemini key.
4. **Emergent Universal Key reliance was fully removed** from app code (news dedup feature deleted). Do not reintroduce it.
5. Preserve private **Cloudflare R2** storage, **Upstash Redis**, and existing `litellm`/`emergentintegrations` deps unless explicitly authorized to change.
6. Email moved to `artgarage.app` (2026-12-11: sender `noreply@notifications.artgarage.app`, contact `info@artgarage.app`). Website moved to `https://artgarage.app` for production (2026-12-11, APP_URL live slot); preview keeps its Emergent URL. pixelgarage.net retired.
7. **Never expose** credentials, connection strings, or signed private-media URLs in chat, logs, or docs.
8. **Bug protocol:** first ask "Are you seeing this issue on the preview or on the production?" Reproduce before fixing.
9. **Testing is mandatory:** after any fix/feature, call the `testing_agent` to verify — do not declare fixed/verified from your own inspection or curl alone.
10. Do not downsample/soften original vehicle photos just to strengthen an artistic effect.
11. No deployment or production-data changes without explicit user permission. Prefer soft-delete; never drop DBs/collections from app code.

## 3. Architecture
- **Backend** (`/app/backend`) — modular FastAPI:
  - `server.py` (app wiring, CORS, startup: index creation + seeds 34 default news sources), `auth.py`, `core/` (config, deps, cache), `models/`, `routes/`, `services/`, `tests/`, `scripts/`.
  - Routes: `admin, admin_news, auth, avatars, capture, community, encyclopedia, events, garage, geo, hunts, media, news, notifications, profile, push, quests, scan, share, social, spotlights, support, themes, trips, vehicle`.
  - Services: `ai, backgrounds, byok, challenge, data_export, dependency_report, email, email_change, gamification, gemini_client, geo, hunts, images, integrations_health, leveling, mfa, news, notifications, ops_alerts, push, quests, rarity, reactions, search, security_alerts, spotlights, sprites, storage, styles, users, vehicle_types`.
  - MongoDB access via `MONGO_URL` + `DB_NAME`; models follow the `PyObjectId` / `BaseDocument` pattern (never return raw Mongo docs).
- **Frontend** (`/app/frontend`) — React, talks to backend via `REACT_APP_BACKEND_URL` (prefix paths with `/api`).

## 4. Auth model (custom — NOT Clerk/OAuth)
- bcrypt password hashing; SHA-256-hashed session tokens; **HttpOnly/Secure/SameSite** session cookies; HMAC-signed device cookies; CSRF double-submit; per-IP + per-account login throttles; signup/reset/resend throttles; MFA.
- **Browser cookie auth only** — the old Bearer-session fallback, raw-session-token payloads, `X-MFA-Pending` header path, and Bearer CSRF exemption were removed during web-only cleanup.
- Admin authorization via `require_admin`. Bootstrap admin via `BOOTSTRAP_ADMIN_EMAIL`.
- Signup is IP-throttled (~10/hour) — expected 429s during bulk test runs; do not weaken it.
- Credentials for testing live in `/app/memory/test_credentials.md` (do not reproduce values).

## 5. Integrations & ownership
| Integration | Purpose | Ownership / keys |
|---|---|---|
| Cloudflare R2 | private media storage (S3-compatible) | user-owned: `STORAGE_ENDPOINT_URL`, `STORAGE_BUCKET`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY` |
| Upstash Redis | cache / rate limits (TLS `rediss://`) | user-owned: `REDIS_URL` |
| OpenAI moderation | safety moderation (fails closed) | user-owned: `OPENAI_API_KEY` |
| Resend | transactional email | user-owned: `RESEND_API_KEY` (+ `RESEND_FROM`, `ADMIN_INBOX`, `REPLY_TO`) |
| Gemini (member BYOK) | member AI (recognition/render/etc.) | member keys encrypted with `BYOK_FERNET_KEY`, stored in `gemini_api_key_enc`; status `has_gemini_key` |
| Browser Web Push | notifications (web push only) | VAPID: `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` |

- Keyless recognition returns **403 `own_key_required`** before any AI dispatch.
- `EMERGENT_PUSH_KEY` and `EMERGENT_LLM_KEY` are now **unused** leftovers — do not edit their values; do not rely on them.

## 6. Environment variables / secrets to re-provision in the new job
**None of these values are in this document — re-enter them in the new job's Secrets UI (never commit values).**
- **Backend secrets:** `SECRET_KEY`, `BYOK_FERNET_KEY`, `MFA_FERNET_KEY`, `MFA_RECOVERY_PEPPER`, `BACKUP_ENCRYPTION_KEY`, `OBJSTORE_QUOTA_MB`, `STORAGE_ENDPOINT_URL`, `STORAGE_BUCKET`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`, `REDIS_URL`, `OPENAI_API_KEY`, `RESEND_API_KEY`, `RESEND_FROM`, `ADMIN_INBOX`, `REPLY_TO`, `BOOTSTRAP_ADMIN_EMAIL`, `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`.
- **System keys (platform-managed):** `MONGO_URL`, `DB_NAME`, `CORS_ORIGINS`, `REACT_APP_BACKEND_URL`.
- **Verify in code:** `APP_URL` (email/verification/reset/digest link base) — confirm where it is read and set it accordingly.
- Note: some secrets are injected at runtime and may NOT appear in `.env` files — rely on the Secrets UI list, not a `.env` grep.

## 7. MongoDB / Atlas plan (user decision)
- User is moving **production** to their own **MongoDB Atlas** (Python driver string) and does **NOT** want to migrate existing data (willing to recreate).
- Preview and production use **separate** databases on the platform (preview = local Mongo; production = platform/Atlas). Keep production `DB_NAME` distinct from preview; never put the production Atlas string in the preview `.env`.
- Atlas setup: allowlist all Emergent egress IPs (https://app.emergent.sh/ip-addresses) — not `0.0.0.0/0`; password inline + URL-encoded; Atlas user must be able to create DBs.
- On first boot against an empty cluster, startup auto-creates collections, indexes, and the 34 default news sources; then register with `BOOTSTRAP_ADMIN_EMAIL` to regain admin.
- Current DB snapshot (old job): db `pixelgarage`, 44 collections, ~2,471 docs, ~3.4 MB data.

## 8. Domain migration (planned, NOT done)
- New domain/email NOT yet supplied. Until authorized, keep `pixelgarage.net` / `info@pixelgarage.net`.
- When migrating, update: `CORS_ORIGINS`, `APP_URL`, `VAPID_SUBJECT`, `RESEND_FROM`, `ADMIN_INBOX`, `REPLY_TO`, and share/OG references in `routes/share.py`; verify the new sender domain + DNS with Resend before switching sending addresses.

## 9. Known unverified flows / backlog (carry forward)
- Real-BYOK Blueprint/background renders, GPX import, populated hosted events, overlay/share/download edge cases, and **Resend preview email delivery** were never fully verified end-to-end.
- Final Universal-Key/news-dedup removal passed self-tests but was **not** independently verified by the testing_agent — run the testing_agent in the new job to close this out.

## 10. Deployment prep for the NEW web-only Full Stack job
1. In the old job, use **Save to GitHub** to export the repo (needs Standard+ plan).
2. Create a **new Full Stack (web) job** and import that GitHub repo. (Own MongoDB / Atlas on Emergent needs an active **Pro** plan.)
3. Point the new agent at this file (see section 0).
4. Re-provision all secrets from section 6 in the new job's Secrets UI (values re-entered, never committed).
5. Set system keys: `MONGO_URL` (Atlas string), `DB_NAME` (distinct for production), `CORS_ORIGINS`, and confirm `REACT_APP_BACKEND_URL`.
6. Verify preview boots, DB connects, indexes + default news sources seed, registration + bootstrap admin work, media (R2) and Redis are reachable.
7. Run the `testing_agent` (backend + web) before deploying.
8. Deploy (web deploy ~10–15 min). The new job should NOT carry the cross-platform/EAS flag.

## 11. Testing protocol
- Backend: pytest + curl against the external `REACT_APP_BACKEND_URL` (`/api/...`).
- Frontend/e2e: screenshots against the preview URL + `testing_agent`.
- Always verify auth (cookie login works; bearer-only rejected; CSRF enforced) after any auth-adjacent change.
