import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / '.env')

MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY')
CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:3000').split(',')

ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')

# Bootstrap admin — always treated as admin (and Pro); can grant admin to others.
BOOTSTRAP_ADMIN_EMAIL = (os.environ.get('BOOTSTRAP_ADMIN_EMAIL') or '').lower().strip()

# Web Push (VAPID) — self-hosted, no external account required.
VAPID_PUBLIC_KEY = os.environ.get('VAPID_PUBLIC_KEY', '')
VAPID_PRIVATE_KEY = os.environ.get('VAPID_PRIVATE_KEY', '')
VAPID_SUBJECT = os.environ.get('VAPID_SUBJECT', 'mailto:info@pixelgarage.net')

# Pro / monetization config (server-defined; never trust client for amounts)
FREE_SCAN_LIMIT = 20            # scans per calendar month for free users
PRO_DAYS = 30                   # days of Pro granted per payment
PRO_PACKAGES = {"pro_monthly": 3.99}  # USD, fixed server-side
SUPPORTER_DAYS = 30            # days of Supporter granted per payment
SUPPORTER_MIN_AMOUNT = 9.99    # USD minimum for the Supporter pass (custom amount)

# Auth lockout
MAX_FAILED = 5
LOCKOUT_MIN = 15
# Trusted reverse-proxy hops in front of the app (k8s ingress = 1). The real
# client IP is read this many entries from the RIGHT of X-Forwarded-For, so a
# client-injected leftmost XFF value can't spoof the brute-force lockout key.
TRUSTED_PROXY_HOPS = int(os.environ.get('TRUSTED_PROXY_HOPS', '1'))

# AI models
VISION_MODEL = "gemini-3.1-pro-preview"
IMAGE_MODEL = "gemini-3.1-flash-image-preview"

# Longest-edge target and JPEG quality tuned to the lowest settings that still
# give consistent vehicle make/model detection while minimizing token cost.
LLM_MAX_EDGE = 512
LLM_JPEG_QUALITY = 70
