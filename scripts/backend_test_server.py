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

import asyncio  # noqa: E402

import services.ai as ai  # noqa: E402

_orig_moderation = ai._openai_moderation_flagged


async def _moderation_with_retry(text):
    # Moderation is the real OpenAI endpoint (as in CI); retry transient provider blips so one network
    # hiccup doesn't fail an unrelated test. A persistent outage still fails closed exactly as in prod.
    for attempt in range(3):
        try:
            return await _orig_moderation(text)
        except ai.ModerationUnavailable:
            if attempt == 2:
                raise
            await asyncio.sleep(1 + attempt)


ai._openai_moderation_flagged = _moderation_with_retry

from server import app  # noqa: E402

uvicorn.run(app, host="127.0.0.1", port=int(os.environ["TEST_BACKEND_PORT"]), log_level="warning")
