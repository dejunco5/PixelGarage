# PixelGarage — Standing Security Checklist (MANDATORY)

The user (acting as Lead Application Security Architect) requires that **every future
code change be checked against these six categories BEFORE it is considered done.**
Treat this as a gate: if a change touches any relevant area, verify the matching
items and note the result. Baseline audit status (2026-06): PASS, no Critical/High/
Medium/Low functional issues. Do not regress any control below.

## 1. Hardcoded Secrets
- No raw credentials in TRACKED source (Mongo string/password, Paddle API key +
  webhook secret, Resend key, VAPID keys, SECRET_KEY, Gemini/OpenAI/Emergent keys).
- Real secrets live ONLY in `backend/.env` (git-ignored + untracked). `.env` must
  stay in `.gitignore` (Option 1: prod secrets injected via Deploy env vars).
- Frontend may hold ONLY publishable values (Paddle client token, price IDs,
  `REACT_APP_ADSENSE_CLIENT`). Never ship a backend secret to `frontend/src` or bundle.
- Never log secrets (Paddle logging is redacted to error codes — keep it that way).

## 2. Authentication & BOLA (Broken Object Level Authorization)
- Every reading/mutating endpoint scopes its query by owner (`user_id`/`creator_id`),
  not just "any logged-in user". Check new routes in `backend/routes/*`.
- Admin routes gated by `require_admin` (core/deps.py). Auth = opaque random session
  tokens hashed at rest + HttpOnly cookie + CSRF double-submit (NOT JWT).
- CSRF enforced on ALL state-changing cookie routes (server.py default-deny). Only
  signed server-to-server endpoints (e.g. `/api/webhook/paddle`) may be in the bypass list.
- No mass-assignment: Pydantic models in `models/schemas.py` must NOT accept
  is_admin, is_pro/pro_until, is_supporter, tier, subscription state, ownership user_id,
  email_verified, is_locked, or share/ownership ids from the client. Apply allowlisted
  fields only on profile/settings updates.

## 3. Injection & XSS
- Mongo: typed Pydantic scalars only; allowlisted sort/filter fields; `re.escape()` on
  every regex; no raw client dict merged into `$set`/query operators ($-keys, dotted keys).
- No `dangerouslySetInnerHTML` in `frontend/src`.
- Backend-rendered HTML (emails, ops-alert emails, share/OG pages) must `html.escape`
  all user data; keep the per-response CSP nonce and global `script-src 'none'`.

## 4. SSRF
- Any fetch of a user-supplied URL (e.g. `services/storage.fetch_remote_image_sync`)
  must: resolve public-IP-only, PIN the connection to the vetted resolved IP
  (anti-DNS-rebinding), disable redirects, verify TLS, and block RFC1918/loopback/
  link-local + cloud metadata (169.254.169.254, incl. IPv4-mapped).
- New outbound calls should use fixed, trusted hosts — never a user-controlled host.

## 5. Dependency Integrity
- No hallucinated/typosquatted/"slopsquatted" packages. Every new dep in
  requirements.txt / package.json must be a real, well-known, maintained library.
- `emergentintegrations` is the legitimate Emergent lib. `stripe` is REMOVED — do not
  reintroduce. Prefer `pip-audit` (already a dep) for CVE checks.

## 6. Context Rot (secondary services / background tasks)
- Controls applied to core routes must ALSO cover: Paddle webhook (HMAC + 5-min
  freshness/replay + tier derived ONLY from paid price.id, ignoring client
  custom_data.tier; fail-open IP allowlist emits a `paddle_ip_failopen` critical alert),
  email outbox worker, scan reaper, render pool, ops_alerts, and the media proxy
  (prefix + `..` traversal guard).
- Keep the CSRF/guest-write bypass list minimal (signed S2S endpoints only).

## Process rule
- For ANY change touching auth/authz, payments, user input, external fetches, deps,
  or background tasks: re-verify the relevant category above and state the result.
- Auth-related changes still require calling `integration_expert` before writing code.
- After material changes, run the Security Audit subagent scoped to these 6 categories.

## 7. Rate Limiting & Cost Safety
- Every endpoint that triggers a paid/external cost (AI recognize/sprite, email sends,
  image storage) has an anti-abuse gate. Current gates (core/ratelimit.py): `enforce_ai_rate`
  (20/user, 40/IP per 10min), `enforce_support_rate` (10/IP/hr), `enforce_forgot_password_rate`
  (8/IP/hr), `enforce_resend_verification_rate` (8/IP/hr, SEC-001). All read `client_ip()`
  from the RIGHT of X-Forwarded-For (TRUSTED_PROXY_HOPS) — never the spoofable leftmost value.
- Per-user monthly scan cost backstop: `SCAN_MONTHLY_CEILING` (165, env-tunable) enforced in
  routes/scan.py::recognize via `scans_this_month()` BEFORE any AI work (SEC-003). Scanning is
  otherwise intentionally unlimited (product decision); this only bounds a runaway abuse loop.
- Rate gates on public/auth endpoints run FIRST, before any account lookup, so they can't
  become an enumeration oracle. Rate-event collections are TTL-indexed (auto-cleanup).

## 8. File Upload Security
- All user-supplied images pass services/images.validate_image at the boundary: base64/byte-size
  caps, decompression-bomb pixel cap (Image.MAX_IMAGE_PIXELS), Pillow decode + verify, and an
  ALLOWED_FORMATS allowlist {JPEG, PNG, WEBP} (SVG/GIF rejected).
- Stored/served Content-Type is DERIVED FROM THE ACTUAL BYTES (services/storage._sniff_image_mime
  via Pillow), never from the client `data:<mime>;base64,` label (SEC-002). A spoofed prefix
  around real PNG bytes is coerced to image/png.
- Media proxy (routes/media.py) keeps the prefix + `..` traversal guard and X-Content-Type-Options:
  nosniff. Object store has no delete API — only store permanent/collected records (store_if).

## 9. Error Handling / Information Leakage
- Auth flows (login, forgot-password, resend-verification) return generic responses regardless of
  account existence; login uses a bcrypt dummy-hash to flatten timing. No stack traces / internal
  detail in client responses. Paddle logging redacts to error codes (no secrets).
- 429/400/413 messages are user-friendly and reveal no internal state.

## 10. CORS & Security Headers
- CORS: explicit origins only (CORS_ORIGINS), credentials enabled — NEVER `*` (credentialed CORS
  forbids wildcard). No localhost in production origins.
- Global security headers + per-response CSP nonce with `script-src 'none'` on backend-rendered
  HTML; Referrer-Policy: no-referrer on reset/verify pages; immutable Cache-Control/ETag on
  /api/media (note: preview ingress may override to no-store — verify on production).
