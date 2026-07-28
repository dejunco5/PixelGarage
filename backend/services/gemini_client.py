"""Gemini calls via the user's own API key, using the official `google-genai` SDK."""
import base64
import logging
from typing import List, Optional, Tuple

from core.config import GEMINI_API_KEY

logger = logging.getLogger(__name__)

Image = Tuple[str, str]  # (base64 without data-url prefix, mime type)

_google_client = None


def _google():
    global _google_client
    if _google_client is None:
        from google import genai
        if not GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        _google_client = genai.Client(api_key=GEMINI_API_KEY)
    return _google_client


def _google_contents(prompt: str, images: Optional[List[Image]]):
    from google.genai import types
    contents = [prompt]
    for b64, mime in (images or []):
        contents.append(types.Part.from_bytes(data=base64.b64decode(b64), mime_type=mime))
    return contents


async def generate_text(*, model_google: str, system: str, prompt: str,
                        images: Optional[List[Image]] = None,
                        temperature: Optional[float] = None, json_mode: bool = False) -> str:
    """Text (or text+image) generation. Returns the model's text output."""
    from google.genai import types
    cfg = {}
    if system:
        cfg["system_instruction"] = system
    if temperature is not None:
        cfg["temperature"] = temperature
    if json_mode:
        cfg["response_mime_type"] = "application/json"
    resp = await _google().aio.models.generate_content(
        model=model_google,
        contents=_google_contents(prompt, images),
        config=types.GenerateContentConfig(**cfg),
    )
    return resp.text or ""


async def generate_image(*, model_google: str, system: str, prompt: str,
                         images: Optional[List[Image]] = None) -> List[bytes]:
    """Image generation/editing. Returns a list of raw image byte blobs."""
    from google.genai import types
    # Image models are finicky about system_instruction; fold it into the prompt.
    full_prompt = f"{system}\n\n{prompt}" if system else prompt
    resp = await _google().aio.models.generate_content(
        model=model_google,
        contents=_google_contents(full_prompt, images),
        config=types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"]),
    )
    out: List[bytes] = []
    for cand in (resp.candidates or []):
        content = getattr(cand, "content", None)
        for part in (getattr(content, "parts", None) or []):
            inline = getattr(part, "inline_data", None)
            data = getattr(inline, "data", None) if inline else None
            if data:
                out.append(data if isinstance(data, (bytes, bytearray)) else base64.b64decode(data))
    return out
