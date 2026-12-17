"""Test-only backend launcher: runs server:app with object storage pointed at a local S3 stand-in.

services/storage.py only accepts real R2 endpoints, so the endpoint is set here after import.
Used by scripts/run_backend_tests.sh; never used by the real app.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))
os.chdir(sys.path[0])

import uvicorn  # noqa: E402

import services.storage as storage  # noqa: E402

storage.STORAGE_ENDPOINT_URL = os.environ["TEST_STORAGE_ENDPOINT"]

import services.news as news  # noqa: E402

_FAKE_RSS = """<?xml version="1.0"?><rss version="2.0"><channel><title>Test feed {host}</title>
<item><title>Test article from {host}</title><link>https://{host}/article-1</link>
<pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate><description>Test</description></item></channel></rss>"""


def _fake_feed_get(url: str) -> bytes:
    # No live network in tests: reserved `.example` hosts get a canned RSS feed (one article per host),
    # anything else is unreachable. Feed URLs are validated before saving (CHANGELOG "Admin create/edit
    # of a news source validates the URL is a reachable public feed").
    from urllib.parse import urlparse
    host = urlparse(url).hostname or ""
    if host.endswith(".example"):
        return _FAKE_RSS.format(host=host).encode()
    raise ValueError("feed URL is not a reachable public http(s) address")


news._feed_get_sync = _fake_feed_get

import services.gemini_client as gemini  # noqa: E402

_orig_fake_text = gemini._fake_generate_text


def _fake_text(prompt, system, json_mode):
    # FAKE_AI has no canned answer for the art-style relevance check (services/ai.py), so it would
    # reject every custom style; answer like the real model does for a clean artist/style name.
    if "user art-style directive" in prompt:
        return '{"allowed": true, "reason": ""}'
    return _orig_fake_text(prompt, system, json_mode)


gemini._fake_generate_text = _fake_text

import re  # noqa: E402

import services.ai as ai  # noqa: E402

# Moderation never calls OpenAI from tests: that key is shared with production and the test volume
# hits its rate limit (429s make production moderation fail closed). Stand-in: flag the obviously
# abusive vocabulary the tests use; images are never flagged.
_FLAG_WORDS = re.compile(
    r"\b(fuck\w*|shit\w*|cunt|bitch|porn|nude|nsfw|xxx|anal|hardcore|gore|torture|murder|kill\w*|"
    r"hurt you|jews|sexual)\b", re.I)


async def _fake_text_moderation(text):
    if _FLAG_WORDS.search(text or ""):
        return True, "That scene description isn't allowed. Please try a different one."
    return False, ""


async def _fake_image_moderation(image_b64):
    return False


ai._openai_moderation_flagged = _fake_text_moderation
ai.openai_moderate_image_flagged = _fake_image_moderation

import routes.geo as geo  # noqa: E402


async def _fake_place_label(lat, lng):
    # No live Nominatim in tests: a spot at lat/lng 0,0 stands in for a failed lookup; others get a canned label.
    if lat is None or lng is None or (abs(lat) < 1e-6 and abs(lng) < 1e-6):
        return None
    return f"Testville {lat:.2f}, TS"


async def _fake_place_parts(lat, lng):
    return (None, None) if lat is None or (abs(lat) < 1e-6 and abs(lng) < 1e-6) else ("Testville", "Testland")


geo.place_label = _fake_place_label  # before server import: scan/capture bind the name at import
geo.place_parts = _fake_place_parts

from server import app  # noqa: E402

uvicorn.run(app, host="127.0.0.1", port=int(os.environ["TEST_BACKEND_PORT"]), log_level="warning")
