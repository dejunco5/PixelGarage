"""Gemini calls via the official `google-genai` SDK.

Uses the shared app-configured GEMINI_API_KEY by default; callers may pass a
per-request `api_key` (a user's personal "bring your own key") to use their
own Gemini quota/billing instead — see services/byok.py."""
import base64
import json
import os
import logging
from typing import List, Optional, Tuple

from core.config import GEMINI_API_KEY

logger = logging.getLogger(__name__)

Image = Tuple[str, str]  # (base64 without data-url prefix, mime type)

# CI/test-only stand-in: when set, generate_text/generate_image return
# deterministic canned data instead of calling the real Gemini API. Must be an
# explicit opt-in (never a default) so it can't accidentally activate in prod.
# See .github/workflows/backend-tests.yml — real Gemini cost/flakiness is the
# reason this exists rather than just excluding those tests from CI.
FAKE_AI = os.environ.get("FAKE_AI", "").strip().lower() in ("1", "true", "yes")

_google_client = None


def _fake_generate_text(prompt: str, system: str, json_mode: bool) -> str:
    """Deterministic canned responses, keyed off distinguishing substrings in
    the real prompts (see services/ai.py) so each caller gets a shape it can
    parse. Content is plausible but fixed — good enough for tests that assert
    on shape/validity, not on recognizing a specific photo's real contents."""
    if "plate_boxes" in prompt:
        # services.ai.recognize_car
        return json.dumps({
            "vehicle_type": "Car", "make": "Honda", "model": "Civic", "trim": "EX",
            "year": "2020", "color": "Blue", "livery": "", "body_type": "Sedan",
            "confidence": "High", "description": "A well-known compact sedan.",
            "photo_description": "A blue Honda Civic sedan.",
            "year_range": "2016-2021", "generation": "10th generation",
            "hint": "", "plate_boxes": [],
        })
    if "fun_facts" in prompt:
        # services.ai.generate_vehicle_info
        return json.dumps({
            "specs": [
                {"label": "Horsepower", "value": "158 hp"},
                {"label": "Top speed", "value": "125 mph"},
                {"label": "0-60 mph", "value": "8.2 s"},
                {"label": "Engine", "value": "2.0L I4"},
                {"label": "Price (MSRP range)", "value": "$22,000-$28,000"},
            ],
            "summary": "A fake-mode placeholder summary standing in for the real "
                        "encyclopedia entry, used so CI can exercise this endpoint "
                        "without a live Gemini call.",
            "fun_facts": ["Fake fact one.", "Fake fact two."],
            "year_range": "2016-2021", "generation": "10th generation",
        })
    if "usable background for a vehicle sprite" in prompt:
        # services.ai.moderate_scene_prompt (relevance check)
        return json.dumps({"allowed": True, "reason": ""})
    if "car-news aggregator" in system:
        # services.news._classify_duplicate_groups — no-op in fake mode (no
        # real titles to compare), tests exercise the merge logic directly.
        return json.dumps({"groups": []})
    if not json_mode:
        # services.ai.generate_vehicle_blurb
        return "A tidy blue sedan with clean factory lines and a confident stance."
    return json.dumps({})


def _fake_generate_image() -> List[bytes]:
    import io
    from PIL import Image as PILImage
    buf = io.BytesIO()
    PILImage.new("RGBA", (64, 64), (60, 120, 200, 255)).save(buf, format="PNG")
    return [buf.getvalue()]


def _google():
    global _google_client
    if _google_client is None:
        from google import genai
        if not GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        _google_client = genai.Client(api_key=GEMINI_API_KEY)
    return _google_client


def _client_for(api_key: Optional[str]):
    """A caller-supplied (BYOK) key gets a fresh, unpooled client — cheap to
    construct (no network I/O). Otherwise falls back to the shared singleton."""
    if api_key:
        from google import genai
        return genai.Client(api_key=api_key)
    return _google()


def _google_contents(prompt: str, images: Optional[List[Image]]):
    from google.genai import types
    contents = [prompt]
    for b64, mime in (images or []):
        contents.append(types.Part.from_bytes(data=base64.b64decode(b64), mime_type=mime))
    return contents


async def generate_text(*, model_google: str, system: str, prompt: str,
                        images: Optional[List[Image]] = None,
                        temperature: Optional[float] = None, json_mode: bool = False,
                        api_key: Optional[str] = None) -> str:
    """Text (or text+image) generation. Returns the model's text output.

    api_key: a caller's personal (BYOK) Gemini key, if any — otherwise the
    shared app key is used."""
    if FAKE_AI:
        return _fake_generate_text(prompt, system, json_mode)
    from google.genai import types
    cfg = {}
    if system:
        cfg["system_instruction"] = system
    if temperature is not None:
        cfg["temperature"] = temperature
    if json_mode:
        cfg["response_mime_type"] = "application/json"
    resp = await _client_for(api_key).aio.models.generate_content(
        model=model_google,
        contents=_google_contents(prompt, images),
        config=types.GenerateContentConfig(**cfg),
    )
    return resp.text or ""


async def generate_image(*, model_google: str, system: str, prompt: str,
                         images: Optional[List[Image]] = None,
                         api_key: Optional[str] = None) -> List[bytes]:
    """Image generation/editing. Returns a list of raw image byte blobs.

    api_key: a caller's personal (BYOK) Gemini key, if any — otherwise the
    shared app key is used."""
    if FAKE_AI:
        return _fake_generate_image()
    from google.genai import types
    # Image models are finicky about system_instruction; fold it into the prompt.
    full_prompt = f"{system}\n\n{prompt}" if system else prompt
    resp = await _client_for(api_key).aio.models.generate_content(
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
