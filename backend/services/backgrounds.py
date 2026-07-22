"""Sprite background options chosen at scan time and baked into the single
sprite-generation AI call. The vehicle-rendering rules never change here — only
the surrounding background clause of the prompt does.

Modes:
  default  -> neutral studio grey (unchanged from the original prompt)
  color    -> a solid picked color, with a scrim so the sprite stays distinct
  gradient -> a vertical gradient between two picked colors, with a scrim
  scene    -> an AI scene (setting + vibe + optional audited free text) that the
              vehicle sits within at realistic scale/orientation
"""
import re

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

# Preset setting -> scene description injected into the prompt.
SETTINGS = {
    "coastal_road": "a scenic coastal road running alongside the ocean",
    "city_night": "a moody city street at night with softly glowing signage",
    "mountain_pass": "a winding mountain pass with sweeping vistas",
    "desert_highway": "a wide-open desert highway under a big sky",
    "racetrack": "a professional race track with kerbs and run-off",
    "showroom": "a sleek, clean indoor showroom / studio garage",
}

# Preset vibe -> mood/lighting clause.
VIBES = {
    "golden_hour": "bathed in warm golden-hour sunlight with long soft shadows",
    "neon": "lit by vivid neon synthwave colors and glowing highlights",
    "moody": "under a moody, overcast, atmospheric sky",
    "vintage_film": "with nostalgic, slightly faded vintage-film color tones",
    "studio": "with clean, bright, even studio lighting",
    "snowy": "in a crisp snowy winter setting with cool light",
}

MAX_PROMPT_LEN = 200


def validate_background(bg):
    """Validate/normalize an incoming background config dict. Returns a clean
    dict. Raises ValueError with a user-facing message on bad input. The free
    text prompt is length/-char sanitized here; obscenity/relevance moderation
    is done separately (async, in ai.moderate_scene_prompt) before generation."""
    if not isinstance(bg, dict):
        return {"mode": "default"}
    mode = str(bg.get("mode") or "default").lower()
    if mode not in ("default", "color", "gradient", "scene", "photo"):
        raise ValueError("Invalid background mode.")

    if mode == "default":
        return {"mode": "default"}

    if mode == "photo":
        return {"mode": "photo"}

    if mode == "color":
        color = str(bg.get("color") or "").strip()
        if not HEX_RE.match(color):
            raise ValueError("Please pick a valid background color.")
        return {"mode": "color", "color": color.upper()}

    if mode == "gradient":
        top = str(bg.get("color_top") or "").strip()
        bottom = str(bg.get("color_bottom") or "").strip()
        if not HEX_RE.match(top) or not HEX_RE.match(bottom):
            raise ValueError("Please pick two valid gradient colors.")
        return {"mode": "gradient", "color_top": top.upper(), "color_bottom": bottom.upper()}

    # scene
    setting = str(bg.get("setting") or "").strip().lower() or None
    vibe = str(bg.get("vibe") or "").strip().lower() or None
    if setting and setting not in SETTINGS:
        raise ValueError("Invalid scene setting.")
    if vibe and vibe not in VIBES:
        raise ValueError("Invalid scene vibe.")
    prompt = str(bg.get("prompt") or "").strip()
    if len(prompt) > MAX_PROMPT_LEN:
        prompt = prompt[:MAX_PROMPT_LEN]
    # Keep only reasonable printable characters; collapse whitespace.
    prompt = re.sub(r"\s+", " ", re.sub(r"[^\w\s,.\-'&/]", "", prompt)).strip()
    if not setting and not vibe and not prompt:
        raise ValueError("Choose a setting, a vibe, or describe your scene.")
    return {"mode": "scene", "setting": setting, "vibe": vibe, "prompt": prompt}


def build_background_clause(vt: str, bg: dict) -> tuple[str, str]:
    """Return (framing_clause, background_clause) for the sprite prompt given a
    validated background config. `vt` is the lowercase vehicle type word."""
    mode = (bg or {}).get("mode", "default")

    default_framing = (
        f"The {vt} fills roughly 85% of the frame, centered, as a single "
        f"clearly-defined subject. "
    )

    if mode == "color":
        clause = (
            f"Place the {vt} on a COMPLETELY FLAT, UNIFORM, SOLID background in the single "
            f"solid color {bg['color']} — with NO gradient, texture, pattern, scenery or ground "
            f"line. The solid color MUST fill the ENTIRE frame edge to edge as a SQUARE 1:1 "
            f"composition — absolutely NO white borders, margins, panels or letterbox bars anywhere. "
            f"Add a subtle soft drop shadow beneath the {vt} and a gentle darkening "
            f"vignette toward the edges so the vehicle always stays clearly distinguishable "
            f"against the background. No watermark, single vehicle."
        )
        return default_framing, clause

    if mode == "gradient":
        clause = (
            f"Place the {vt} on a smooth VERTICAL linear gradient background transitioning from "
            f"{bg['color_top']} at the top to {bg['color_bottom']} at the bottom — with NO texture, "
            f"pattern, scenery or ground line, just the clean gradient. The gradient MUST fill the "
            f"ENTIRE frame edge to edge as a SQUARE 1:1 composition — absolutely NO white borders, "
            f"margins, panels or letterbox bars anywhere. Add a subtle soft drop "
            f"shadow beneath the {vt} and a gentle scrim so the vehicle always stays clearly "
            f"distinguishable against the background. No watermark, single vehicle."
        )
        return default_framing, clause

    if mode == "scene":
        setting_txt = SETTINGS.get(bg.get("setting")) if bg.get("setting") else None
        vibe_txt = VIBES.get(bg.get("vibe")) if bg.get("vibe") else None
        custom = bg.get("prompt")
        parts = []
        if setting_txt:
            parts.append(setting_txt)
        if custom:
            parts.append(custom)
        scene_desc = "; ".join(parts) if parts else "a fitting environment for the vehicle"
        vibe_clause = f", {vibe_txt}" if vibe_txt else ""
        framing = (
            f"The {vt} is the clear focal subject, prominently framed but sitting at a REALISTIC "
            f"scale and orientation within the scene, resting naturally on the ground/surface with "
            f"believable perspective and contact shadow — as if it truly belongs there. "
        )
        clause = (
            f"Set the {vt} within {scene_desc}{vibe_clause}. Render the surrounding scene in the "
            f"SAME cel-shaded pixel-art style as the vehicle (matching outlines, flat color bands and "
            f"crisp pixel edges) so it feels cohesive. Frame the entire illustration as a SQUARE 1:1 "
            f"composition that fills the whole frame edge to edge (no letterbox bars). Do NOT change how "
            f"the vehicle itself is drawn — only add the surrounding scene around it. Keep it a single "
            f"vehicle, no watermark, no text."
        )
        return framing, clause

    if mode == "photo":
        framing = (
            f"The {vt} is the clear focal subject, prominently framed but sitting at a REALISTIC "
            f"scale and orientation within the scene, resting naturally on the ground/surface with "
            f"believable perspective and contact shadow — as if it truly belongs there. "
        )
        clause = (
            f"Recreate the real-world ENVIRONMENT visible in the reference photo as the background — the "
            f"same kind of setting, surroundings, time of day and lighting mood that appear around the "
            f"vehicle in the original image (e.g. the street, buildings, landscape, sky). Reimagine it in "
            f"the SAME cel-shaded pixel-art style as the vehicle (matching outlines, flat color bands and "
            f"crisp pixel edges) so it feels cohesive. Do NOT reproduce recognizable real people, and "
            f"obscure any license/number-plate characters so they cannot be read. Frame the entire "
            f"illustration as a SQUARE 1:1 composition that "
            f"fills the whole frame edge to edge (no letterbox bars). Do NOT change how the vehicle itself is "
            f"drawn — only build the surrounding scene around it. Keep it a single vehicle, no watermark, no text."
        )
        return framing, clause

    # default
    clause = (
        f"Place the {vt} on a COMPLETELY FLAT, UNIFORM, SOLID plain studio background in a single "
        f"even neutral light-grey color — with NO gradient, texture, pattern, scenery, ground line, "
        f"shadow or reflection — so the subject stands out cleanly. No watermark, single vehicle."
    )
    return default_framing, clause
