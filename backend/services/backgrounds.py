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

from holidays import active_holiday as _canonical_active_holiday, HOLIDAY_MAP

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

# Preset setting -> scene description injected into the prompt.
SETTINGS = {
    "coastal_road": "a scenic coastal road running alongside the ocean",
    "city_night": "a moody city street at night with softly glowing signage",
    "mountain_pass": "a winding mountain pass with sweeping vistas",
    "desert_highway": "a wide-open desert highway under a big sky",
    "racetrack": "a professional race track with kerbs and run-off",
    "showroom": "a sleek, clean indoor showroom / studio garage",
    "forest_road": "a winding forest road lined with tall trees and dappled light",
    "parking_garage": "a multi-level concrete parking garage with pillars and overhead strip lighting",
    "gas_station": "a classic roadside gas station and diner with retro Americana signage",
    "industrial": "an industrial warehouse district with loading docks, roller doors and graffiti",
    "alpine_village": "a snowy alpine village street with chalets and a mountain backdrop",
    "countryside": "a quiet countryside lane winding through rolling green fields and hills",
}

# Preset vibe -> mood/lighting clause.
VIBES = {
    "golden_hour": "bathed in warm golden-hour sunlight with long soft shadows",
    "neon": "lit by vivid neon synthwave colors and glowing highlights",
    "moody": "under a moody, overcast, atmospheric sky",
    "vintage_film": "with nostalgic, slightly faded vintage-film color tones",
    "studio": "with clean, bright, even studio lighting",
    "snowy": "in a crisp snowy winter setting with cool light",
    "blue_hour": "in deep-blue twilight blue-hour light with the headlights glowing",
    "rainy": "on rain-slicked ground with wet reflections and a freshly-rained atmosphere",
    "foggy": "wrapped in soft atmospheric fog and misty haze",
    "autumn": "amid warm autumn foliage in orange, red and gold tones",
    "cyberpunk_rain": "in a rain-soaked cyberpunk night lit by vivid neon reflections",
}

# Scene add-on modifiers (optional, layer on top of a setting/vibe).
TOD = {
    "day": "in bright midday daylight",
    "dusk": "at dusk with warm low sunlight and long shadows",
    "night": "at night under a dark sky lit by artificial light",
}
WEATHER = {
    "rain": "with light rain and wet, reflective surfaces",
    "snow": "with light snow falling and a soft dusting of snow on surfaces",
    "fog": "with a soft atmospheric fog drifting through",
}

# Flat pixel-art pattern backgrounds (mode="pattern").
PATTERNS = {
    "carbon_fiber": "a tightly-woven carbon-fibre weave pattern in dark charcoal",
    "checkered_flag": "a bold black-and-white checkered racing-flag pattern",
    "halftone": "a retro comic-book halftone dot pattern in warm tones",
    "retro_grid": "a neon synthwave perspective grid receding to the horizon on a dark background",
    "camo": "a military camouflage pattern in muted greens and tan",
    "blueprint": "a technical blueprint grid of thin white lines on deep blue",
}

# Duotone finishes (mode="duotone") — a two-colour luminance map applied to the
# WHOLE render in post (see services/sprites.py). (shadow_rgb, highlight_rgb).
DUOTONES = {
    "synthwave": {"label": "Synthwave", "dark": (43, 12, 84), "light": (255, 110, 199)},
    "blueprint": {"label": "Blueprint", "dark": (8, 26, 74), "light": (200, 225, 255)},
    "sepia": {"label": "Sepia", "dark": (54, 36, 18), "light": (245, 226, 190)},
    "noir": {"label": "Noir", "dark": (12, 12, 16), "light": (238, 238, 244)},
}

# Pixel-art scene theming for the special "holiday" vibe, keyed by the CANONICAL
# holiday id from backend/holidays.py (the single source of truth for windows,
# labels, badges and effects). Detection/labels/dates come from there — only the
# scene wording lives here. Holidays not listed fall back to a generic phrase.
HOLIDAY_SCENE_THEMES = {
    "nye": "decked out in a festive New Year's Eve mood — fireworks, sparkles and confetti in the night sky",
    "christmas": "with a festive Christmas mood — snow, string lights, wreaths and holiday decorations around the scene",
    "kwanzaa": "with a warm Kwanzaa mood — candlelight and red, black and green festive accents",
    "lunar": "with a festive Lunar New Year mood — red lanterns, gold accents and fireworks",
    "carnival": "with a vibrant Rio Carnival mood — colorful confetti, streamers and festive energy",
    "eid": "with a serene Eid mood — a crescent moon, stars and warm lantern light",
    "holi": "with a joyful Holi mood — vivid splashes of colored powder drifting through the air",
    "stpatricks": "with a lively St. Patrick's Day mood — lush greens, shamrocks and gold accents",
    "hanami": "with a soft cherry-blossom mood — pink petals drifting on a gentle spring breeze",
    "aprilfools": "with a playful, whimsical April Fools' mood — quirky, lighthearted festive touches",
    "diwali": "with a glowing Diwali mood — rows of oil lamps (diyas), warm embers and string lights",
    "muertos": "with a colorful Día de los Muertos mood — marigold petals, papel picado bunting and candlelight",
    "midautumn": "with a serene Mid-Autumn Festival mood — glowing lanterns and a bright full moon",
    "oktoberfest": "with a festive Oktoberfest mood — Bavarian bunting and warm autumn light",
    "midsummer": "with a bright Scandinavian midsummer mood — flower garlands and soft golden late-night light",
    "halloween": "with a spooky Halloween mood — carved jack-o'-lantern pumpkins, cobwebs, autumn leaves and an eerie moonlit glow",
}


def _holiday_theme(hid, label="holiday"):
    return HOLIDAY_SCENE_THEMES.get(hid) or (
        f"with a festive {label} mood and celebratory seasonal decorations around the scene"
    )


# Curated fallback presets used when there isn't enough real usage data yet.
DEFAULT_SCENE_PRESETS = [
    {"setting": "coastal_road", "vibe": "golden_hour"},
    {"setting": "city_night", "vibe": "neon"},
    {"setting": "mountain_pass", "vibe": "snowy"},
    {"setting": "racetrack", "vibe": "studio"},
    {"setting": "forest_road", "vibe": "foggy"},
]


def preset_is_valid(p):
    """A scene preset must reference known keys and carry at least a setting or vibe."""
    s, v = p.get("setting"), p.get("vibe")
    if s and s not in SETTINGS:
        return False
    if v and v not in VIBES:
        return False
    return bool(s or v)


def get_active_holiday(dt=None):
    """Wrap the canonical registry: return {key,label,theme} for the currently
    active holiday (honoring PG_HOLIDAY_OVERRIDE), or None. Windows/labels come
    from backend/holidays.py so this always mirrors the rest of the app."""
    h = _canonical_active_holiday(dt)
    if not h:
        return None
    return {"key": h["id"], "label": h["label"], "theme": _holiday_theme(h["id"], h["label"])}


MAX_PROMPT_LEN = 200


def validate_background(bg):
    """Validate/normalize an incoming background config dict. Returns a clean
    dict. Raises ValueError with a user-facing message on bad input. The free
    text prompt is length/-char sanitized here; obscenity/relevance moderation
    is done separately (async, in ai.moderate_scene_prompt) before generation."""
    if not isinstance(bg, dict):
        return {"mode": "default"}
    mode = str(bg.get("mode") or "default").lower()
    if mode not in ("default", "color", "gradient", "scene", "photo", "pattern", "custom", "ref_scene"):
        raise ValueError("Invalid background mode.")

    # Finish (post-effect) is applied on top of ANY background mode.
    finish = str(bg.get("finish") or "none").lower()
    if finish not in ("none", "duotone", "card"):
        raise ValueError("Invalid finish.")
    fin = {}
    if finish == "duotone":
        palette = str(bg.get("palette") or "").strip().lower()
        if palette not in DUOTONES:
            raise ValueError("Please pick a valid duotone palette.")
        fin = {"finish": "duotone", "palette": palette}
    elif finish == "card":
        fin = {"finish": "card"}

    if mode == "default":
        return {"mode": "default", **fin}

    if mode == "photo":
        return {"mode": "photo", **fin}

    if mode == "ref_scene":
        # Scene rebuilt from the user's style-reference image (handled in ai.py,
        # which has the reference to describe). No extra fields to carry here.
        return {"mode": "ref_scene", **fin}

    if mode == "pattern":
        pattern = str(bg.get("pattern") or "").strip().lower()
        if pattern not in PATTERNS:
            raise ValueError("Please pick a valid pattern.")
        return {"mode": "pattern", "pattern": pattern, **fin}

    if mode == "custom":
        prompt = str(bg.get("prompt") or "").strip()
        if len(prompt) > MAX_PROMPT_LEN:
            prompt = prompt[:MAX_PROMPT_LEN]
        prompt = re.sub(r"\s+", " ", re.sub(r"[^\w\s,.\-'&/]", "", prompt)).strip()
        if not prompt:
            raise ValueError("Describe your custom background.")
        return {"mode": "custom", "prompt": prompt, **fin}

    if mode == "color":
        color = str(bg.get("color") or "").strip()
        if not HEX_RE.match(color):
            raise ValueError("Please pick a valid background color.")
        return {"mode": "color", "color": color.upper(), **fin}

    if mode == "gradient":
        top = str(bg.get("color_top") or "").strip()
        bottom = str(bg.get("color_bottom") or "").strip()
        if not HEX_RE.match(top) or not HEX_RE.match(bottom):
            raise ValueError("Please pick two valid gradient colors.")
        return {"mode": "gradient", "color_top": top.upper(), "color_bottom": bottom.upper(), **fin}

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
    tod = str(bg.get("tod") or "").strip().lower() or None
    weather = str(bg.get("weather") or "").strip().lower() or None
    if tod and tod not in TOD:
        raise ValueError("Invalid time of day.")
    if weather and weather not in WEATHER:
        raise ValueError("Invalid weather.")
    if not setting and not vibe and not prompt and not tod and not weather:
        raise ValueError("Choose a setting, a vibe, or describe your scene.")
    result = {"mode": "scene", "setting": setting, "vibe": vibe, "prompt": prompt,
              "tod": tod, "weather": weather, **fin}
    if holiday_key:
        result["holiday"] = holiday_key
    return result


def build_background_clause(vt: str, bg: dict, style_bg: str = "cel-shaded pixel-art", default_bg: dict | None = None) -> tuple[str, str]:
    """Return (framing_clause, background_clause) for the sprite prompt given a
    validated background config. `vt` is the lowercase vehicle type word.
    `default_bg` is the style's optional per-style default backdrop (see
    services/styles.py); when present it replaces the neutral-grey default."""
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

    if mode == "pattern":
        clause = (
            f"Place the {vt} on a flat, stylised {style_bg} background of {PATTERNS[bg['pattern']]}, "
            f"filling the whole frame edge to edge (a repeating pattern, NOT a real-world scene). Add a "
            f"subtle soft drop shadow beneath the {vt} and a gentle scrim so it stays clearly distinguishable."
        )
        return default_framing, clause

    if mode == "custom":
        desc = bg.get("prompt") or "a fitting background for the vehicle"
        framing = (
            f"The {vt} is the clear focal subject. If the background below describes a place or scene, "
            f"position the {vt} naturally within it at a realistic scale, resting on the ground with a "
            f"believable contact shadow; otherwise keep the {vt} centered and prominent. "
        )
        clause = (
            f"Build the background from this user description: \"{desc}\". If it describes a place, setting "
            f"or scene, create that environment around the vehicle; if it describes a colour, gradient, "
            f"pattern or texture, fill the whole frame edge to edge with it and add a soft drop shadow and "
            f"gentle scrim beneath the {vt}. Render EVERYTHING in the SAME {style_bg} style as the vehicle so "
            f"it feels cohesive. Do NOT change how the vehicle itself is drawn — only build the background."
        )
        return framing, clause

    if mode == "scene":
        setting_txt = SETTINGS.get(bg.get("setting")) if bg.get("setting") else None
        vibe_key = bg.get("vibe")
        if vibe_key == "holiday":
            hid = bg.get("holiday")
            vibe_txt = _holiday_theme(hid, HOLIDAY_MAP.get(hid, {}).get("label", "holiday")) if hid else None
        else:
            vibe_txt = VIBES.get(vibe_key) if vibe_key else None
        custom = bg.get("prompt")
        parts = []
        if setting_txt:
            parts.append(setting_txt)
        if custom:
            parts.append(custom)
        scene_desc = "; ".join(parts) if parts else "a fitting environment for the vehicle"
        mods = [m for m in (vibe_txt, TOD.get(bg.get("tod")), WEATHER.get(bg.get("weather"))) if m]
        mod_clause = ("" if not mods else ", " + ", ".join(mods))
        framing = (
            f"The {vt} is the clear focal subject, prominently framed but sitting at a REALISTIC "
            f"scale and orientation within the scene, resting naturally on the ground/surface with "
            f"believable perspective and contact shadow — as if it truly belongs there. "
        )
        clause = (
            f"Set the {vt} within {scene_desc}{mod_clause}. Render the surrounding scene in the "
            f"SAME {style_bg} style as the vehicle so it feels cohesive. Do NOT change how the vehicle "
            f"itself is drawn — only add the surrounding scene around it."
        )
        return framing, clause

    if mode == "photo":
        framing = (
            f"The {vt} is the clear focal subject, prominently framed but sitting at a REALISTIC "
            f"scale and orientation within the scene, resting naturally on the ground/surface with "
            f"believable perspective and contact shadow — as if it truly belongs there. "
        )
        clause = (
            "Use the reference photo ONLY as inspiration for the KIND of setting around the vehicle "
            "(the type of street, buildings, landscape, sky, time of day and lighting mood) — then "
            f"REDRAW that environment COMPLETELY FROM SCRATCH in the SAME {style_bg} style as the vehicle. "
            "Do NOT pixelate, mosaic, blur, posterize, trace or downsample the photograph itself; it must "
            "look like a deliberately illustrated scene that matches the vehicle's art style, NOT a photo run "
            "through a filter. Do NOT reproduce recognizable real people, and obscure any plate characters so "
            "they cannot be read. Do NOT change how the vehicle itself is drawn — only build the surrounding "
            "scene around it."
        )
        return framing, clause

    # default
    if default_bg and default_bg.get("clause"):
        clause = (
            f"Fill the entire background, edge to edge, with {default_bg['clause']} — a clean, even, "
            f"stylised backdrop (NOT a real-world scene, location, horizon or ground line). Add a subtle "
            f"soft drop shadow beneath the {vt} and a gentle vignette so the subject stays clearly distinguishable."
        )
        return default_framing, clause
    clause = (
        f"Place the {vt} on a COMPLETELY FLAT, UNIFORM, SOLID plain studio background in a single "
        f"even neutral light-grey colour — no gradient, texture, pattern, scenery, ground line, "
        f"shadow or reflection — so the subject stands out cleanly."
    )
    return default_framing, clause
