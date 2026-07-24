"""Provider-routed Gemini calls.

AI_PROVIDER == "google": use the user's own Gemini API key via the official
`google-genai` SDK (Flash / Flash-Image-Lite).
AI_PROVIDER == "emergent": use the Emergent Universal Key via emergentintegrations
(Pro vision / Nano Banana) — the original behaviour, kept so a single .env flip reverts.
"""
import base64
import uuid
import logging
from typing import List, Optional, Tuple

from core.config import AI_PROVIDER, GEMINI_API_KEY, EMERGENT_LLM_KEY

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


async def generate_text(*, model_google: str, model_emergent: str, system: str, prompt: str,
                        images: Optional[List[Image]] = None,
                        temperature: Optional[float] = None, json_mode: bool = False) -> str:
    """Text (or text+image) generation. Returns the model's text output."""
    if AI_PROVIDER == "emergent":
        from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
        params = {}
        if temperature is not None:
            params["temperature"] = temperature
        if json_mode:
            params["extra_body"] = {"generationConfig": {"response_mime_type": "application/json"}}
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY, session_id=f"gt-{uuid.uuid4()}", system_message=system,
        ).with_model("gemini", model_emergent).with_params(**params)
        files = [ImageContent(b64) for b64, _ in (images or [])]
        msg = UserMessage(text=prompt, file_contents=files) if files else UserMessage(text=prompt)
        resp = await chat.send_message(msg)
        return resp if isinstance(resp, str) else str(resp)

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


async def generate_image(*, model_google: str, model_emergent: str, system: str, prompt: str,
                         images: Optional[List[Image]] = None) -> List[bytes]:
    """Image generation/editing. Returns a list of raw image byte blobs."""
    if AI_PROVIDER == "emergent":
        from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY, session_id=f"gi-{uuid.uuid4()}", system_message=system,
        ).with_model("gemini", model_emergent).with_params(modalities=["image", "text"])
        files = [ImageContent(b64) for b64, _ in (images or [])]
        _, imgs = await chat.send_message_multimodal_response(
            UserMessage(text=prompt, file_contents=files)
        )
        return [base64.b64decode(d["data"]) for d in (imgs or []) if d.get("data")]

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
