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

# Email (Resend) — DMCA / support notifications
RESEND_API_KEY = os.environ.get('RESEND_API_KEY')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL')
DMCA_CONTACT_EMAIL = os.environ.get('DMCA_CONTACT_EMAIL')

# Bootstrap admin — always treated as admin (and Pro); can grant admin to others.
BOOTSTRAP_ADMIN_EMAIL = (os.environ.get('BOOTSTRAP_ADMIN_EMAIL') or '').lower().strip()

# Pro / monetization config (server-defined; never trust client for amounts)
FREE_SCAN_LIMIT = 20            # scans per calendar month for free users
PRO_DAYS = 30                   # days of Pro granted per payment
PRO_PACKAGES = {"pro_monthly": 3.99}  # USD, fixed server-side

# Auth lockout
MAX_FAILED = 5
LOCKOUT_MIN = 15

# AI models
VISION_MODEL = "gemini-3.1-pro-preview"
IMAGE_MODEL = "gemini-3.1-flash-image-preview"

# Longest-edge target and JPEG quality tuned to the lowest settings that still
# give consistent vehicle make/model detection while minimizing token cost.
LLM_MAX_EDGE = 512
LLM_JPEG_QUALITY = 70
