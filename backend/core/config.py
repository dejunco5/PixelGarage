import logging
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / '.env')

MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')

# Paddle (Merchant of Record) — handles tax/VAT/GST. Amounts live in the Paddle
# catalog (recurring subscription prices); we only reference price IDs.
# Fail loudly if the environment isn't explicitly set — never guess which
# Paddle account (sandbox vs live) we're talking to.
PADDLE_ENV = os.environ.get('PADDLE_ENV')
if PADDLE_ENV not in ('sandbox', 'production'):
    raise RuntimeError(
        "PADDLE_ENV must be set to 'sandbox' or 'production' (got %r). Refusing to default." % PADDLE_ENV
    )
PADDLE_API_BASE = 'https://sandbox-api.paddle.com' if PADDLE_ENV == 'sandbox' else 'https://api.paddle.com'
PADDLE_API_KEY = os.environ.get('PADDLE_API_KEY')
PADDLE_WEBHOOK_SECRET = os.environ.get('PADDLE_WEBHOOK_SECRET')
PADDLE_PRO_PRODUCT_ID = os.environ.get('PADDLE_PRO_PRODUCT_ID')
PADDLE_SUPPORTER_PRODUCT_ID = os.environ.get('PADDLE_SUPPORTER_PRODUCT_ID')

# Recurring subscription price IDs (pri_...) per tier/period.
PADDLE_PRICE_TIERS = {
    'pro': {
        'month': os.environ.get('PADDLE_PRO_MONTH_PRICE_ID'),
        'year': os.environ.get('PADDLE_PRO_YEAR_PRICE_ID'),
    },
    'supporter': {
        'month': os.environ.get('PADDLE_SUPPORTER_MONTH_PRICE_ID'),
        'year': os.environ.get('PADDLE_SUPPORTER_YEAR_PRICE_ID'),
    },
}
# Reverse lookup: price_id -> tier (used as a fallback when webhook custom_data is missing).
PADDLE_PRICE_TO_TIER = {
    pid: tier
    for tier, periods in PADDLE_PRICE_TIERS.items()
    for pid in periods.values() if pid
}
CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:3000').split(',')

# Reject webhook deliveries whose source IP isn't in Paddle's published range.
# Signature verification is the primary control; this is defense-in-depth and
# fails open if Paddle's /ips endpoint can't be reached.
PADDLE_ENFORCE_IP_ALLOWLIST = os.environ.get('PADDLE_ENFORCE_IP_ALLOWLIST', 'true').lower() == 'true'

# --- Production boot-time guard -------------------------------------------
# In production, refuse to start if a critical env var is missing or still set
# to a dev default. This turns a silent, mid-checkout runtime failure into a
# loud, obvious deploy-time error. (MONGO_URL/DB_NAME already fail via
# os.environ[...]; SECRET_KEY and PADDLE_ENV are validated above.)
if PADDLE_ENV == 'production':
    _required_prod = {
        'PADDLE_API_KEY': PADDLE_API_KEY,
        'PADDLE_WEBHOOK_SECRET': PADDLE_WEBHOOK_SECRET,
        'PADDLE_PRO_MONTH_PRICE_ID': PADDLE_PRICE_TIERS['pro']['month'],
        'PADDLE_PRO_YEAR_PRICE_ID': PADDLE_PRICE_TIERS['pro']['year'],
        'PADDLE_SUPPORTER_MONTH_PRICE_ID': PADDLE_PRICE_TIERS['supporter']['month'],
        'PADDLE_SUPPORTER_YEAR_PRICE_ID': PADDLE_PRICE_TIERS['supporter']['year'],
    }
    _missing = [k for k, v in _required_prod.items() if not v]
    if _missing:
        raise RuntimeError(
            "Production misconfigured: missing required env var(s): %s. "
            "Refusing to start." % ", ".join(_missing)
        )
    if not os.environ.get('SECRET_KEY'):
        raise RuntimeError(
            "Production misconfigured: SECRET_KEY must be set explicitly "
            "(falling back to RESEND_API_KEY for token signing is not allowed in production)."
        )
    if any('localhost' in o or '127.0.0.1' in o for o in CORS_ORIGINS):
        raise RuntimeError(
            "Production misconfigured: CORS_ORIGINS still contains a localhost/dev "
            "default (%r). Set it to your real domain(s)." % CORS_ORIGINS
        )
    if any(o.strip() == '*' for o in CORS_ORIGINS):
        raise RuntimeError(
            "Production misconfigured: CORS_ORIGINS must not be '*' — credentialed "
            "CORS with a wildcard origin is unsafe. Set it to your real domain(s)."
        )

# Bootstrap admin — always treated as admin (and Pro); can grant admin to others.
BOOTSTRAP_ADMIN_EMAIL = (os.environ.get('BOOTSTRAP_ADMIN_EMAIL') or '').lower().strip()

# Web Push (VAPID) — self-hosted, no external account required.
VAPID_PUBLIC_KEY = os.environ.get('VAPID_PUBLIC_KEY', '')
VAPID_PRIVATE_KEY = os.environ.get('VAPID_PRIVATE_KEY', '')
VAPID_SUBJECT = os.environ.get('VAPID_SUBJECT', 'mailto:info@pixelgarage.net')

# Resend transactional email
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')
RESEND_FROM = os.environ.get('RESEND_FROM', 'PixelGarage <noreply@notifications.pixelgarage.net>')
ADMIN_INBOX = os.environ.get('ADMIN_INBOX', 'info@pixelgarage.net')
# Default Reply-To for outbound transactional emails (matches the website).
REPLY_TO = os.environ.get('REPLY_TO', 'info@pixelgarage.net')
# Public site URL used to build links in outbound emails (verify, manage prefs).
APP_URL = (os.environ.get('APP_URL') or 'https://pixelgarage.net').rstrip('/')
EMAIL_VERIFY_HOURS = int(os.environ.get('EMAIL_VERIFY_HOURS', '24'))

# Local/preview builds serve over plain HTTP, where a browser will never store
# a Secure cookie — Chrome/Firefox carve out an exception for the literal
# "localhost" hostname, but Safari does not honor it reliably, so auth cookies
# drop Secure only in these environments. A real https:// APP_URL (production)
# always keeps Secure.
IS_LOCAL_DEV = (
    "localhost" in APP_URL
    or "127.0.0.1" in APP_URL
    or ".preview.emergentagent.com" in APP_URL
)
COOKIE_SECURE = not IS_LOCAL_DEV

# HMAC signing secret for stateless tokens (device-recognition cookie, one-time
# "that wasn't me" action tokens, unsubscribe tokens). Prefer a dedicated
# SECRET_KEY; fall back to RESEND_API_KEY only for continuity. Fail fast if
# neither is set so a misconfigured deploy can NEVER sign with a guessable value.
SIGNING_SECRET = os.environ.get('SECRET_KEY') or os.environ.get('RESEND_API_KEY')
if not SIGNING_SECRET:
    raise RuntimeError("SECRET_KEY (or RESEND_API_KEY) must be set for token signing")

# Pro / monetization config (server-defined; never trust client for amounts)
# Per-tier monthly scan ceilings (SEC-003 cost backstop, now also a real tiered
# product benefit). Admin uses SUPPORTER_SCAN_LIMIT (same number, not unlimited);
# only the Owner (bootstrap-email account) and users with a verified BYOK Gemini
# key are truly unlimited — see services.users.scan_limit_for().
FREE_SCAN_LIMIT = int(os.environ.get('FREE_SCAN_LIMIT', '10'))
PRO_SCAN_LIMIT = int(os.environ.get('PRO_SCAN_LIMIT', '100'))
SUPPORTER_SCAN_LIMIT = int(os.environ.get('SUPPORTER_SCAN_LIMIT', '165'))
PRO_DAYS = 30                   # days of Pro granted per payment
PRO_PACKAGES = {"pro_monthly": 5.99}  # USD, fixed server-side
SUPPORTER_DAYS = 30            # days of Supporter granted per payment
SUPPORTER_MIN_AMOUNT = 9.99    # USD minimum for the Supporter pass (custom amount)

# Auth lockout
MAX_FAILED = 5
LOCKOUT_MIN = 15
# Per-account (across all IPs) failed-login throttle — blunts DISTRIBUTED brute
# force (botnet hitting one account from many IPs, which the per-(ip,email) lock
# doesn't catch). Tightened from 50 -> 15: bounds a single account to ~60
# failed tries/hour regardless of IP, while a 15-min window keeps the victim-DoS
# surface (an attacker deliberately locking a user out) small. Env-overridable.
ACCOUNT_MAX_FAILED = int(os.environ.get('ACCOUNT_MAX_FAILED', '15'))
ACCOUNT_LOCKOUT_MIN = int(os.environ.get('ACCOUNT_LOCKOUT_MIN', '15'))

# --- Admin MFA (TOTP) + backup encryption ---------------------------------
# All optional: if a key is unset the feature degrades safely (MFA can't be
# enabled; backups fall back to gzip-only with a warning). Never hardcode keys.
MFA_ISSUER = os.environ.get('MFA_ISSUER', 'PixelGarage')
MFA_FERNET_KEY = os.environ.get('MFA_FERNET_KEY')          # Fernet key: encrypts the TOTP secret at rest
MFA_RECOVERY_PEPPER = os.environ.get('MFA_RECOVERY_PEPPER')  # server pepper for hashing recovery codes
if MFA_FERNET_KEY and not MFA_RECOVERY_PEPPER:
    # Recovery hashes are only meaningfully "peppered" SHA-256 if this is set —
    # without it a leaked DB dump's recovery-code hashes are crackable offline
    # (each code is only ~48 bits of entropy). Fail closed: disable MFA entirely
    # rather than silently ship unpeppered hashes.
    logging.getLogger(__name__).error(
        "MFA_FERNET_KEY is set but MFA_RECOVERY_PEPPER is not — disabling MFA "
        "until both are configured."
    )
    MFA_FERNET_KEY = None
BACKUP_ENCRYPTION_KEY = os.environ.get('BACKUP_ENCRYPTION_KEY')  # Fernet key: encrypts nightly DB snapshots
# Fernet key: encrypts a user's personal "bring your own Gemini key" at rest.
# Deliberately separate from MFA_FERNET_KEY so the two secrets' blast radii and
# rotation stories stay independent. If unset, the BYOK feature disables itself
# safely (Settings UI hidden, save endpoint returns 501) — same degrade pattern
# as MFA above.
BYOK_FERNET_KEY = os.environ.get('BYOK_FERNET_KEY')
# Trusted reverse-proxy hops in front of the app. The real client IP is read
# this many entries from the RIGHT of X-Forwarded-For, so a client-injected
# leftmost XFF value can't spoof the brute-force lockout key.
# Empirically confirmed on the Emergent ingress (Cloudflare + GCP LB + k8s):
# XFF = "<real-client>,<cloudflare-node>,<gcp-lb>" → the true client is the 3rd
# entry from the right. Override via env if the production topology differs.
TRUSTED_PROXY_HOPS = int(os.environ.get('TRUSTED_PROXY_HOPS', '3'))

# Registration throttle (per client IP) — mitigates scripted mass sign-ups that
# would otherwise mint many accounts to multiply free AI usage.
REGISTER_MAX_PER_IP = int(os.environ.get('REGISTER_MAX_PER_IP', '10'))
REGISTER_WINDOW_MIN = int(os.environ.get('REGISTER_WINDOW_MIN', '60'))

# AI: Gemini via the user's own key (google-genai SDK).
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY')
GOOGLE_VISION_MODEL = os.environ.get('GOOGLE_VISION_MODEL', 'gemini-flash-latest')
GOOGLE_TEXT_MODEL = os.environ.get('GOOGLE_TEXT_MODEL', 'gemini-flash-latest')
GOOGLE_IMAGE_MODEL = os.environ.get('GOOGLE_IMAGE_MODEL', 'gemini-3.1-flash-lite-image')
# Separate, cheaper model for the news-feed dedup classifier (services/news.py)
# — a distinct config var so tuning/swapping it never touches the scan/blurb/
# sprite models above.
GOOGLE_DEDUP_MODEL = os.environ.get('GOOGLE_DEDUP_MODEL', 'gemini-flash-lite-latest')

# Longest-edge target and JPEG quality tuned to the lowest settings that still
# give consistent vehicle make/model detection while minimizing token cost.
LLM_MAX_EDGE = 512
LLM_JPEG_QUALITY = 70

# A scan job stuck "processing" beyond this (e.g. the worker died mid-flight)
# is failed on the next status poll and its reserved quota refunded. Kept under
# the frontend's 150s poll cap so the refund fires while the user is still waiting.
SCAN_JOB_TIMEOUT_SEC = int(os.environ.get('SCAN_JOB_TIMEOUT_SEC', '130'))
