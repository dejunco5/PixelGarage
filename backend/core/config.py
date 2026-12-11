import logging
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / '.env')

MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')

# Tolerate pasted spaces, quotes and trailing slashes: browsers send origins without them.
CORS_ORIGINS = [o.strip().strip('"\'').rstrip('/') for o in
                os.environ.get('CORS_ORIGINS', 'http://localhost:3000').replace(';', ',').split(',')
                if o.strip().strip('"\'').rstrip('/')]

# Bootstrap admin — always treated as admin; can grant admin to others.
BOOTSTRAP_ADMIN_EMAIL = (os.environ.get('BOOTSTRAP_ADMIN_EMAIL') or '').lower().strip()

# Web Push (VAPID) — self-hosted, no external account required.
VAPID_PUBLIC_KEY = os.environ.get('VAPID_PUBLIC_KEY', '')
VAPID_PRIVATE_KEY = os.environ.get('VAPID_PRIVATE_KEY', '')
VAPID_SUBJECT = os.environ.get('VAPID_SUBJECT', 'mailto:info@artgarage.app')

# Resend transactional email
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')
RESEND_FROM = os.environ.get('RESEND_FROM', 'Art Garage <noreply@notifications.artgarage.app>')
ADMIN_INBOX = os.environ.get('ADMIN_INBOX', 'info@artgarage.app')
# Default Reply-To for outbound transactional emails (matches the website).
REPLY_TO = os.environ.get('REPLY_TO', 'info@artgarage.app')
# Public site URL used to build links in outbound emails (verify, manage prefs).
APP_URL = (os.environ.get('APP_URL') or 'https://artgarage.app').rstrip('/')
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
if not IS_LOCAL_DEV:
    # The site's own address (and its www twin) must always be able to call the API.
    _host = APP_URL.split("://", 1)[-1].split("/", 1)[0].removeprefix("www.")
    for _o in (f"https://{_host}", f"https://www.{_host}"):
        if _host and _o not in CORS_ORIGINS:
            CORS_ORIGINS.append(_o)
# Production: the readable CSRF cookie is shared with subdomains (artgarage.app + www) so
# the SPA on either host can echo it. Preview stays host-only.
CSRF_COOKIE_DOMAIN = None if IS_LOCAL_DEV else (
    APP_URL.split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0].removeprefix("www.") or None)

# HMAC signing secret for stateless tokens (device-recognition cookie, one-time
# "that wasn't me" action tokens, unsubscribe tokens). Prefer a dedicated
# SECRET_KEY; fall back to RESEND_API_KEY only for continuity. Fail fast if
# neither is set so a misconfigured deploy can NEVER sign with a guessable value.
SIGNING_SECRET = os.environ.get('SECRET_KEY') or os.environ.get('RESEND_API_KEY')
if not SIGNING_SECRET:
    raise RuntimeError("SECRET_KEY (or RESEND_API_KEY) must be set for token signing")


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

# Longest-edge target and JPEG quality tuned to the lowest settings that still
# give consistent vehicle make/model detection while minimizing token cost.
LLM_MAX_EDGE = 512
LLM_JPEG_QUALITY = 70
# Cap the reference image sent to the sprite (image) model. Sprites are pixel-art,
# so a ~1024px reference is plenty and keeps the call fast even for huge photos.
SPRITE_MAX_EDGE = int(os.environ.get('SPRITE_MAX_EDGE', '1024'))
SPRITE_JPEG_QUALITY = int(os.environ.get('SPRITE_JPEG_QUALITY', '85'))

# A scan job stuck "processing" beyond this (e.g. the worker died mid-flight)
# is failed on the next status poll and its reserved quota refunded. Kept under
# the frontend's 150s poll cap so the refund fires while the user is still waiting.
SCAN_JOB_TIMEOUT_SEC = int(os.environ.get('SCAN_JOB_TIMEOUT_SEC', '130'))


# --- Production boot-time guard -------------------------------------------
# In production, refuse to start if a critical env var is missing or still set
# to a dev default. This turns a silent, mid-checkout runtime failure into a
# loud, obvious deploy-time error. 
def _production_guard():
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
    # Keys pasted by hand: a malformed value must stop the deploy, not degrade silently.
    from cryptography.fernet import Fernet
    for name in ('BYOK_FERNET_KEY', 'MFA_FERNET_KEY', 'BACKUP_ENCRYPTION_KEY'):
        val = os.environ.get(name)
        if not val:
            raise RuntimeError(f"Production misconfigured: {name} must be set.")
        try:
            Fernet(val.encode())
        except Exception:
            raise RuntimeError(f"Production misconfigured: {name} is not a valid key (44-character Fernet key).")
    if not os.environ.get('MFA_RECOVERY_PEPPER'):
        # Without it MFA would be switched off at startup and admins could log in password-only.
        raise RuntimeError("Production misconfigured: MFA_RECOVERY_PEPPER must be set.")
    if VAPID_PUBLIC_KEY or VAPID_PRIVATE_KEY:
        try:
            import base64
            from py_vapid import Vapid02
            from cryptography.hazmat.primitives import serialization
            pub = Vapid02.from_raw(VAPID_PRIVATE_KEY.encode()).public_key.public_bytes(
                serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
            ok = base64.urlsafe_b64encode(pub).decode().rstrip('=') == VAPID_PUBLIC_KEY.rstrip('=')
        except Exception:
            ok = False
        if not ok:
            raise RuntimeError("Production misconfigured: VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY are not a matching pair.")
    if any(o.strip() == '*' for o in CORS_ORIGINS):
        # The platform may set '*'; CSRF tokens + SameSite cookies still protect writes.
        logging.getLogger(__name__).warning("CORS_ORIGINS is '*' in production; relying on CSRF protection.")


if not IS_LOCAL_DEV:
    _production_guard()
