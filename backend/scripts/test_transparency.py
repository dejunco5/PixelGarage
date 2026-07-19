"""Empirically test whether gemini-3.1-flash-image-preview returns true alpha."""
import asyncio, os, io, base64, urllib.request
from dotenv import load_dotenv
from PIL import Image
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

load_dotenv()
KEY = os.getenv("EMERGENT_LLM_KEY")
MODEL = "gemini-3.1-flash-image-preview"

SAMPLE = "https://images.unsplash.com/photo-1503376780353-7e6692767b70"


async def main():
    raw = urllib.request.urlopen(SAMPLE, timeout=30).read()
    b64 = base64.b64encode(raw).decode()
    chat = (LlmChat(api_key=KEY, session_id="ttest", system_message="You are a professional pixel-art sprite artist.")
            .with_model("gemini", MODEL).with_params(modalities=["image", "text"]))
    prompt = (
        "Create a clean high-definition retro pixel art sprite of this car. Strong cel-shaded video-game "
        "style with bold outlines. The car fills ~85% of the frame, centered. Place it on a COMPLETELY "
        "FLAT, UNIFORM, SOLID pure chroma-key GREEN background (RGB 0,224,0) — one single even green color "
        "filling the entire background with NO gradient, texture, pattern, shadow, ground or reflection. "
        "Single vehicle, no watermark."
    )
    _, images = await chat.send_message_multimodal_response(
        UserMessage(text=prompt, file_contents=[ImageContent(b64)])
    )
    if not images:
        print("NO IMAGE RETURNED")
        return
    img = images[0]
    print("mime:", img["mime_type"])
    im = Image.open(io.BytesIO(base64.b64decode(img["data"])))
    print("mode:", im.mode, "size:", im.size)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        rgba = im.convert("RGBA")
        alpha = rgba.getchannel("A")
        lo, hi = alpha.getextrema()
        transparent_px = sum(1 for p in alpha.getdata() if p < 20)
        total = im.size[0] * im.size[1]
        print(f"alpha extrema: {lo}-{hi} | transparent(<20) px: {transparent_px}/{total} = {100*transparent_px/total:.1f}%")
        print("HAS_REAL_ALPHA:", lo < 20 and transparent_px > total * 0.05)
    else:
        # sample corner colors
        rgb = im.convert("RGB")
        w, h = rgb.size
        corners = [rgb.getpixel((2, 2)), rgb.getpixel((w-3, 2)), rgb.getpixel((2, h-3)), rgb.getpixel((w-3, h-3))]
        print("NO ALPHA. corner colors:", corners)


asyncio.run(main())
