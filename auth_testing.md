Auth testing notes (Art Garage, web only)

Current test accounts, if any, are listed in /app/memory/test_credentials.md. There is no
demo account and no seeded admin password.

Creating a test account
- POST /api/auth/register {name, email, password, accepted_terms: true}. Registration never
  signs you in: the email must be verified first (hard gate). With no inbox, mark the
  account verified in Mongo — see backend/tests/conftest.py `register_and_verify` (and
  backend/tests/_privacy_setup.py) for the exact helper.
- Use reserved test domains (e.g. example.com); the email service skips them.
- Passwords must pass the strength rules (min 8, not common, no email/name, no sequences).
- Delete throwaway accounts afterwards, matching on `user_id` (never a guessed id field).
- Admin = the BOOTSTRAP_ADMIN_EMAIL account once verified; admins must use two-factor.

Sessions and CSRF
- POST /api/auth/login sets the HttpOnly `session_token` cookie and a readable `csrf_token`
  cookie. Every cookie-authenticated write must send header X-CSRF-Token = that token
  (otherwise 403 code csrf_failed). The token is also echoed in the X-CSRF-Token response
  header (/api/auth/me, /api/auth/session).
- Preview (HTTPS preview host): cookies are Secure; SameSite=None; Partitioned and the SPA
  reads the token from the response header. Production (artgarage.app): SameSite=Lax,
  same-site.
- Authorization: Bearer is NOT accepted (cookie auth only).

Example (curl)
curl -c jar -X POST {BASE}/api/auth/login -H "Content-Type: application/json" -d '{"email":"...","password":"..."}'
TOKEN=$(grep csrf_token jar | awk '{print $7}')
curl -b jar {BASE}/api/auth/me
curl -b jar -H "X-CSRF-Token: $TOKEN" -X PUT {BASE}/api/... 

Notes
- Guests browse read-only without an account; guest writes are blocked except a small
  allow-list (server.py `_GUEST_WRITE_ALLOW`).
- AI features need the member's own Gemini key; tests/CI use FAKE_AI=1.
