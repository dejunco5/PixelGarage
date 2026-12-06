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
- Concrete instance (2026-08-07): all four auth cookies (session, CSRF, device-remember,
  mfa_pending) hardcoded `secure=True`, which browsers refuse to store over plain HTTP —
  broke local dev login on Safari (session never persisted; every attempt looked like a
  new device, firing a fresh new-device-login alert each time). FIXED — introduced
  `core.config.IS_LOCAL_DEV`/`COOKIE_SECURE` (true unless APP_URL is localhost/127.0.0.1/
  .preview.emergentagent.com) and every `set_cookie` call now uses `secure=COOKIE_SECURE`.
  Production (a real https:// APP_URL) is unaffected — still always Secure. Rule: any new
  auth cookie must use `COOKIE_SECURE`, never a hardcoded `secure=True`.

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
- Admin → Dependencies tab (services/dependency_report.py) shows installed-vs-latest for
  PyPI + npm and cross-references OSV.dev for advisories. A background monitor
  (start_dep_vuln_monitor, 12h) raises a critical/warning ops alert when a NEW CVE/GHSA
  lands against a package in use. Patch flagged advisories promptly.

## 6. Context Rot (secondary services / background tasks)
- Controls applied to core routes must ALSO cover: Paddle webhook (HMAC + 5-min
  freshness/replay + tier derived ONLY from paid price.id, ignoring client
  custom_data.tier; fail-open IP allowlist emits a `paddle_ip_failopen` critical alert),
  email outbox worker, scan reaper, render pool, ops_alerts, and the media proxy
  (prefix + `..` traversal guard).
- Keep the CSRF/guest-write bypass list minimal (signed S2S endpoints only).
- Concrete instance (2026-07): admin MFA was added only to the password-login path
  in `/auth/login`; `/auth/google-session` (a second, independent session-issuing
  path) shipped without the same gate, letting an MFA-enabled admin skip 2FA via
  Google sign-in. FIXED — the gate now lives in a shared `_mfa_challenge_or_none`
  helper called by every session-issuing route (`routes/auth.py`). Rule: whenever
  a new auth control is added, grep for every place `create_session`/
  `set_session_cookie` is called and confirm each one goes through it, not just
  the primary one that prompted the change.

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
- Login brute-force/credential-stuffing (routes/auth.py login, `_locked` checks): per-(IP,email)
  lock (`MAX_FAILED`=5, `LOCKOUT_MIN`=15min) AND a per-account lock across all IPs
  (`ACCOUNT_MAX_FAILED`=50, `ACCOUNT_LOCKOUT_MIN`=15min) catch distributed/botnet attempts against
  one account. Keep both — do not remove/weaken. The separate admin-toggle IP auto-block
  (core/ip_blocklist.py, `auto_block_enabled`) is INTENTIONALLY off by default: banning a raw IP
  risks collateral damage on shared NAT/CGNAT/corporate proxies and can be weaponized (attacker
  trips it from a victim's shared IP to lock out other legit users) — it's a manual escalation
  tool for an admin watching a live attack, not an always-on control. Do not flip its default.

## 8. File Upload Security
- All user-supplied images pass services/images.validate_image at the boundary: base64/byte-size
  caps, decompression-bomb pixel cap (Image.MAX_IMAGE_PIXELS), Pillow decode + verify, and an
  ALLOWED_FORMATS allowlist {JPEG, PNG, WEBP} (SVG/GIF rejected).
- Stored/served Content-Type is DERIVED FROM THE ACTUAL BYTES (services/storage._sniff_image_mime
  via Pillow), never from the client `data:<mime>;base64,` label (SEC-002). A spoofed prefix
  around real PNG bytes is coerced to image/png.
- Media proxy (routes/media.py) keeps the prefix + `..` traversal guard and X-Content-Type-Options:
  nosniff. Object store has no delete API — only store permanent/collected records (store_if).
- User-UPLOADED images (scan photos, avatars, event covers) are also run through fail-CLOSED
  AI content moderation (ai.moderate_image_or_raise / openai_moderate_image_flagged) before
  storage — unsafe images are rejected (400) and a moderation outage returns 503, never stored.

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

## 11. Data / Storage Access Control (MongoDB — no RLS concept)
- No SQL/RLS: enforce the equivalent in APPLICATION CODE. Every read/write query MUST be
  owner-scoped (`user_id`/`creator_id`) or admin-gated. No collection is queryable without the
  proper ownership/admin filter. Verified across garage, profile, trips, events, social,
  notifications, push, share, community, scan usage.

## 12. Internal Route / Debug Exposure
- All `/api/admin/*` sit behind `require_admin` (core/deps.py). No debug/dev scaffolding or
  unauthenticated introspection endpoints. New admin reads (e.g. /api/admin/scan-usage) MUST also
  take `Depends(require_admin)`.

## 13. Webhook Signature Verification
- `/api/webhook/paddle` verifies HMAC signature + 5-min freshness/replay + dynamic IP allowlist
  BEFORE processing, and derives tier ONLY from the paid price.id (never client custom_data).
  Any NEW inbound webhook must verify a cryptographic signature before acting.

## 14. Cloud Storage Policies
- Emergent object store is accessed only through the authenticated app + the `/api/media` proxy;
  objects are not publicly listable/writable by clients. Store only permanent/collected records
  (store_if) — the store has NO delete API, so avoid orphaning transient data.

## 15. Frontend Secret Leaks
- `frontend/src` / bundle may hold ONLY publishable values (REACT_APP_PADDLE_CLIENT_TOKEN, price
  IDs, REACT_APP_ADSENSE_CLIENT). NEVER put a backend secret, Paddle API key, webhook secret,
  Resend key, VAPID private key, SECRET_KEY, or DB string under REACT_APP_* / in frontend source.

## 16. Cryptographic Standards
- Passwords: bcrypt (auth.py hash_password). Session/CSRF/reset/verify tokens: `secrets`/
  os.urandom, stored hashed (SHA-256) at rest. NO MD5/SHA-1 for any security purpose.

## 17. Dependency Bloat
- Don't add heavy/redundant packages for trivial logic. Prefer stdlib. Keep requirements.txt /
  package.json lean; every dep must earn its place (and pass category 5).

## 18. Workflow State Validation
- Multi-step flows enforce prior steps server-side: password reset token is single-use, consumed
  atomically (find_one_and_update), invalidates all sessions; email-verification hard-gates login;
  Paddle entitlement (Pro/Supporter) granted ONLY by the verified webhook, never by a client call.
  Any new stateful flow must re-check preconditions on the server before mutating state.

## 19. Third-Party Scopes (least privilege)
- Paddle/Resend/VAPID/LLM keys are backend-only, never logged, scoped to what the feature needs.
  Don't broaden scopes or move keys client-side.

## 20. Excessive Agency (AI/automation)
- The AI recognition/moderation pipeline only reads image bytes and writes owner-scoped records.
  It has NO ability to run destructive/admin DB operations. Keep any future automation hard-capped
  to owner-scoped, non-admin actions.

## 21. Prompt Injection & AI Output Handling
- Treat user prompts (scene prompt) AND AI-generated text (vehicle descriptions/blurbs) as
  UNTRUSTED: moderate before use (moderate_scene_prompt / moderate_user_text) and html.escape any
  AI/user text before rendering in emails/share/OG/HTML. Never build a DB query operator from
  AI/user free-text.
- Safety moderation FAILS CLOSED: if the moderation provider errors, the helpers raise
  `ModerationUnavailable` and callers REJECT the content (image scan errors out + refunds quota;
  text/scene saves return a "safety check temporarily unavailable" 400; AI blurb is blanked).
  "No API key configured" still means moderation is intentionally disabled (allow). Only the
  scene-prompt RELEVANCE heuristic (Gemini, not a safety gate) fails open.

## Audit provenance (latest full 21-category audit)
- 2026-06 fork: full read-only source audit across all 21 categories — VERDICT PASS, no
  Critical/High/Medium. Only 4 P3 defense-in-depth notes, all pre-existing intentional trade-offs:
  (1) moderation now FAILS CLOSED (2026-06 fork): provider errors raise ModerationUnavailable and
  callers reject the content — RESOLVED, no longer fail-open;
  (2) Paddle IP allowlist fails OPEN when Paddle /ips is unreachable — HMAC+freshness still
  enforced + critical ops alert fires; (3) legacy pre-SEC-002 stored objects' Content-Type is
  neutralized by CSP script-src 'none' + nosniff; (4) events.py _ics_escape handles \n but not a
  lone \r (not exploitable — needs \r\n). None require a code change; revisit only if productizing.

## Category 22 — Backup Security (added 2026-06)
- Nightly mongodump snapshots (core/backup.py) → /app/backups, retention = 7 most recent.
- ENCRYPTED AT REST: snapshots are Fernet-encrypted (AES-128-CBC + HMAC) with BACKUP_ENCRYPTION_KEY
  (env only, never committed) and written as *.archive.gz.enc with 0600 perms; the plaintext .gz is
  deleted immediately after encryption. Dir /app/backups is chmod 0700. Legacy pre-2026-06 plaintext
  .gz snapshots were purged. If BACKUP_ENCRYPTION_KEY is unset, backup falls back to gzip-only and
  logs a WARNING (never silently stops).
- Contents: full DB incl. bcrypt password hashes (already hashed) + user PII → must stay encrypted.
- Residual/notes: (a) /app is an EPHEMERAL container FS — these snapshots do NOT survive a pod
  restart, so they are NOT a durable DR solution; for real DR, ship *.enc off-container to durable
  storage (out of scope here). (b) Anyone with backend-container access already holds MONGO_URL +
  env secrets, so encryption's marginal benefit is mainly protecting snapshots that leave the
  container (image/volume snapshot, off-host copy). (c) Decrypt: Fernet(BACKUP_ENCRYPTION_KEY).decrypt(bytes).
- Prod: set BACKUP_ENCRYPTION_KEY in Deploy UI; confirm backups aren't captured in any unencrypted
  volume snapshot or image layer.
- `backups/*.archive.gz` and `backups/*.archive.gz.enc` are gitignored (blanket pattern, not
  per-filename) — encrypted or not, snapshots must never enter git history since a key
  rotation after a suspected leak wouldn't scrub already-committed history.

## Category 22 addendum (2026-07) — MFA review follow-ups
Post-implementation review of the Category 22 MFA/backup work above found and fixed:
- `/auth/mfa/setup` and `/auth/mfa/disable` now honor the same `acct:<email>` lockout as
  `/auth/login` — a live admin session was previously an unrated-limited password-guessing
  side door around the account lockout.
- Correct-password MFA challenges are now rate-limited at the account level (`mfa:<email>`,
  same ACCOUNT_MAX_FAILED/ACCOUNT_LOCKOUT_MIN thresholds) and a still-valid `login` challenge
  is reused rather than replaced on repeat `/auth/login` calls — closes a gap where an
  attacker who already knew the password could mint unlimited fresh 5-guess TOTP windows.
- `mfa_challenges` now has an `expires_at` TTL index (was relying only on manual expiry
  checks; abandoned login challenges never got cleaned up).
- `MFA_RECOVERY_PEPPER` unset (with `MFA_FERNET_KEY` set) now disables MFA entirely with a
  logged error, instead of silently hashing recovery codes unpeppered.
- The TOTP replay guard (`mfa_last_step`) is now an atomic compare-and-set
  (`find_one_and_update`) instead of check-then-write, closing a same-code-twice race
  between concurrent `/auth/mfa/verify` requests.

## Full posture review (2026-07) — 22-category re-audit + fixes
Independent full re-audit against every category above (not just the diff), using parallel
read-only sweeps for BOLA/ownership, injection/XSS, SSRF, and file-upload/moderation, plus
manual verification of headers, webhook, crypto, dependency hygiene, and admin gating.
Verdict: the checklist's claims held up across the board. Findings and fixes:
- **Category 6 (Context Rot):** MFA didn't cover `/auth/google-session` — see Category 6 above
  for the fix (shared `_mfa_challenge_or_none` gate). Frontend: `AuthCallback.jsx` now redirects
  to `/login?mfa=1` instead of treating an `mfa_required` response as a logged-in user;
  `AuthPage.jsx` reads that param to enter the existing MFA step. (`/auth/verify-email` was
  checked too — not a live bypass, since `email_verified` is never reset to `false` on an
  already-verified account, so an MFA-enabled admin can never hit that path again.)
- **Category 20/21 (AI safety):** moderation being disabled when `OPENAI_API_KEY` is unset is
  intentional (unchanged), but `services/integrations_health.py`'s alerting never fired when a
  *previously working* integration regressed to `not_configured` — a dropped/rotated key would
  silently disable moderation with no page. `_evaluate_and_alert` now fires a warning-severity
  alert on any `ok/configured → not_configured` transition (and clears/reports recovery
  symmetrically), not just `down`/`degraded`.
- **Category 1 (Secrets):** `core/backup.py` could log the Mongo URI's embedded credentials via
  `mongodump`'s stderr on failure, or via `str(TimeoutExpired)` echoing the full argv. Both paths
  now go through a `_redact()` helper that strips `user:pass@` before logging.
- **Category 17 (Dependency bloat) / Category 5:** removed `passlib` from `requirements.txt` —
  never imported anywhere; `bcrypt` is used directly for password hashing.
- **Category 2 (BOLA), defense-in-depth:** `routes/garage.py`'s `vehicle_blurb` final
  `update_one` now filters by `{"id", "user_id"}` like every other mutation in the file, instead
  of relying solely on the earlier owner-scoped `find_one` gate earlier in the same handler.
- **Follow-up, closed:** added `backend/tests/test_ssrf_remote_image_fetch.py` — pure unit
  tests (no live backend/network needed) against `_ip_is_public`, `_resolve_public_ip`, and
  `fetch_remote_image_sync` covering: public/private/loopback/link-local/reserved/multicast
  classification, IPv4-mapped IPv6 (both the 169.254.169.254 metadata form and a public form),
  a mixed public+private DNS response (must refuse the WHOLE host, not just filter the bad
  record), non-http(s) schemes, IP-pinning (pool opened against the resolved IP, TLS
  hostname/SNI still checked against the real host), redirects-disabled, and non-200 refusal.
  Verified the suite actually catches regressions (not just passing trivially) via 3 mutation
  checks: silently filtering instead of refusing a mixed-record host, and re-enabling redirects
  both failed the suite as expected before being reverted.
