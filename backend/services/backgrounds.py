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
from datetime import datetime, timezone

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

# Holiday windows (recurring yearly, month/day inclusive). When "today" falls in
# a window, the special "holiday" vibe becomes available and injects this theming.
HOLIDAYS = {
    "new_year": {
        "label": "New Year", "start": (12, 29), "end": (1, 2),
        "theme": "decked out in a festive New Year's celebration mood with fireworks, "
                 "sparkles and confetti in the sky",
    },
    "valentines": {
        "label": "Valentine's", "start": (2, 10), "end": (2, 14),
        "theme": "with a warm Valentine's Day mood — soft rosy light, hearts and "
                 "pink/red romantic accents around the scene",
    },
    "st_patricks": {
        "label": "St. Patrick's", "start": (3, 14), "end": (3, 17),
        "theme": "with a lively St. Patrick's Day mood — lush greens, shamrocks and "
                 "gold accents",
    },
    "independence": {
        "label": "July 4th", "start": (7, 1), "end": (7, 5),
        "theme": "with a festive Fourth of July mood — red, white and blue accents "
                 "and fireworks in the sky",
    },
    "halloween": {
        "label": "Halloween", "start": (10, 24), "end": (11, 1),
        "theme": "with a spooky Halloween mood — carved jack-o'-lantern pumpkins, "
                 "cobwebs, autumn leaves and an eerie moonlit glow",
    },
    "thanksgiving": {
        "label": "Thanksgiving", "start": (11, 20), "end": (11, 28),
        "theme": "with a cozy autumn Thanksgiving mood — warm fall foliage, pumpkins "
                 "and golden harvest light",
    },
    "christmas": {
        "label": "Christmas", "start": (12, 18), "end": (12, 26),
        "theme": "with a festive Christmas mood — snow, string lights, wreaths and "
                 "holiday decorations around the scene",
    },
}


def _in_window(today, start, end):
    cur = (today.month, today.day)
    if start <= end:
        return start <= cur <= end
    # window wraps the year boundary (e.g. Dec 29 -> Jan 2)
    return cur >= start or cur <= end


def get_active_holiday(today=None):
    """Return {key,label,theme} for the holiday whose window contains today, else None."""
    today = today or datetime.now(timezone.utc).date()
    for key, h in HOLIDAYS.items():
        if _in_window(today, h["start"], h["end"]):
            return {"key": key, "label": h["label"], "theme": h["theme"]}
    return None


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
    holiday_key = None
    if vibe == "holiday":
        active = get_active_holiday()
        if active:
            holiday_key = active["key"]
        else:
            vibe = None  # holiday window closed; quietly drop it
    elif vibe and vibe not in VIBES:
        raise ValueError("Invalid scene vibe.")
    prompt = str(bg.get("prompt") or "").strip()
    if len(prompt) > MAX_PROMPT_LEN:
        prompt = prompt[:MAX_PROMPT_LEN]
    # Keep only reasonable printable characters; collapse whitespace.
    prompt = re.sub(r"\s+", " ", re.sub(r"[^\w\s,.\-'&/]", "", prompt)).strip()
    if not setting and not vibe and not prompt:
        raise ValueError("Choose a setting, a vibe, or describe your scene.")
    result = {"mode": "scene", "setting": setting, "vibe": vibe, "prompt": prompt}
    if holiday_key:
        result["holiday"] = holiday_key
    return result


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
            f"Place the {vt} on a COMPLETELY FLAT, UNIFORM, SOLID background in the single solid "
            f"colour {bg['color']} — no gradient, texture, pattern, scenery or ground line — and let "
            f"that colour reach every edge of the frame. Add a subtle soft drop shadow beneath the "
            f"{vt} and a gentle darkening vignette toward the edges so it stays clearly distinguishable."
        )
        return default_framing, clause

    if mode == "gradient":
        clause = (
            f"Place the {vt} on a smooth VERTICAL linear gradient transitioning from {bg['color_top']} "
            f"at the top to {bg['color_bottom']} at the bottom — no texture, pattern, scenery or ground "
            f"line, just the clean gradient reaching every edge of the frame. Add a subtle soft drop "
            f"shadow beneath the {vt} and a gentle scrim so it stays clearly distinguishable."
        )
        return default_framing, clause

    if mode == "scene":
        setting_txt = SETTINGS.get(bg.get("setting")) if bg.get("setting") else None
        vibe_key = bg.get("vibe")
        if vibe_key == "holiday":
            h = HOLIDAYS.get(bg.get("holiday"))
            vibe_txt = h["theme"] if h else None
        else:
            vibe_txt = VIBES.get(vibe_key) if vibe_key else None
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
            f"SAME cel-shaded pixel-art style as the vehicle (matching outlines, flat colour bands and "
            f"crisp pixel edges) so it feels cohesive. Do NOT change how the vehicle itself is "
            f"drawn — only add the surrounding scene around it."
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
            f"same kind of setting, surroundings, time of day and lighting mood around the "
            f"vehicle (e.g. the street, buildings, landscape, sky). Reimagine it in the SAME cel-shaded "
            f"pixel-art style as the vehicle so it feels cohesive. Do NOT reproduce recognizable real "
            f"people, and obscure any plate characters so they cannot be read. Do NOT change how the "
            f"vehicle itself is drawn — only build the surrounding scene around it."
        )
        return framing, clause

    # default
    clause = (
        f"Place the {vt} on a COMPLETELY FLAT, UNIFORM, SOLID plain studio background in a single "
        f"even neutral light-grey colour — no gradient, texture, pattern, scenery, ground line, "
        f"shadow or reflection — so the subject stands out cleanly."
    )
    return default_framing, clause
