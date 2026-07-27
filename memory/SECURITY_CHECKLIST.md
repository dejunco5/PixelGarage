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
