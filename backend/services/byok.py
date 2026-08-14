"""Bring-your-own Gemini API key: Fernet-encrypted storage + save-time validation.

BYOK is OPTIONAL: if BYOK_FERNET_KEY is unset, `byok` is None and callers treat
the feature as unavailable (Settings UI hidden, save endpoint 501s). Mirrors
services/mfa.py's degrade-safely shape for a different at-rest secret.
"""
import asyncio
import logging

from cryptography.fernet import Fernet
from fastapi import HTTPException

from core.config import BYOK_FERNET_KEY, GOOGLE_TEXT_MODEL

logger = logging.getLogger(__name__)

VALIDATE_TIMEOUT_SEC = 8


class ByokService:
    def __init__(self, fernet_key: str):
        self._fernet = Fernet(fernet_key.encode())

    def encrypt(self, api_key: str) -> str:
        return self._fernet.encrypt(api_key.encode()).decode()

    def decrypt(self, enc: str) -> str:
        return self._fernet.decrypt(enc.encode()).decode()


byok = ByokService(BYOK_FERNET_KEY) if BYOK_FERNET_KEY else None


def decrypt_user_key(user: dict) -> "str | None":
    """Decrypt a user's personal Gemini key, if any. Falls back to None (the
    shared app key) on any decrypt failure, e.g. after a BYOK_FERNET_KEY
    rotation — a corrupted stored key must never break a caller's AI flow."""
    enc = user.get("gemini_api_key_enc")
    if not (byok and enc):
        return None
    try:
        return byok.decrypt(enc)
    except Exception as e:
        logger.warning("BYOK key decrypt failed for user %s: %s", user.get("user_id"), e)
        return None


async def validate_gemini_key(api_key: str) -> None:
    """Raise HTTPException(400) only on a clear auth/permission rejection.

    Ambiguous failures (timeout, transient 5xx, network hiccup) are swallowed
    so a possibly-valid key isn't blocked by Google's own flakiness — the
    worse failure mode is a user only discovering a bad key after a failed
    30-40s scan job, so we reject confidently or not at all.

    Respects services.gemini_client.FAKE_AI (test/CI stand-in) so exercising
    this endpoint in tests never costs a real Gemini call.
    """
    from services.gemini_client import FAKE_AI
    if FAKE_AI:
        return
    from google import genai
    from google.genai import errors as genai_errors

    try:
        client = genai.Client(api_key=api_key)
        await asyncio.wait_for(
            client.aio.models.generate_content(
                model=GOOGLE_TEXT_MODEL,
                contents=["Reply with the single word: ok"],
            ),
            timeout=VALIDATE_TIMEOUT_SEC,
        )
    except genai_errors.ClientError as e:
        logger.info("BYOK key validation rejected (client error): %s", e)
        raise HTTPException(status_code=400, detail="That key doesn't look valid — check it and try again.")
    except HTTPException:
        raise
    except Exception as e:
        logger.warning("BYOK key validation inconclusive, allowing save: %s", e)
