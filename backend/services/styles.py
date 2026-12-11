"""Art-style registry.

Every collected vehicle is rendered in ONE art style. Pixel art is the original
and default style; the others let members render the same vehicle in a different
look. Each style supplies the prompt fragments that used to be hardcoded for
pixel art in services/ai.py:
  - noun        : what we're creating ("a clean <noun> of this exact car")
  - short       : used in "rendered as <short>" / "in the same <short> style"
  - persona     : the system persona for the image model
  - style_clause: the detailed rule-2 STYLE instruction
  - bg_style    : the phrase the background clause uses ("in the SAME <bg_style> style")

Keys MUST stay in sync with the frontend ART_STYLES in components/StylePicker.jsx.
"""

DEFAULT_STYLE = "pixel_art"

STYLES = {
    "pixel_art": {
        "id": "pixel_art",
        "label": "Pixel Art",
        "noun": "retro pixel-art sprite",
        "short": "cel-shaded pixel art",
        "persona": "a professional pixel-art sprite artist",
        "bg_style": "cel-shaded pixel-art",
        "style_clause": (
            "Strong cel-shaded video-game style: bold outlines, flat cel-shaded colour bands with only a few "
            "distinct shades, hard-edged specular highlights, crisp aliased pixel edges — NOT photorealistic, no "
            "smooth gradients — with vibrant colours matching the real vehicle."
        ),
    },
    "watercolour": {
        "id": "watercolour",
        "label": "Watercolour",
        "noun": "hand-painted watercolour illustration",
        "short": "watercolour",
        "persona": "a professional watercolour illustrator",
        "bg_style": "hand-painted watercolour",
        "style_clause": (
            "Soft hand-painted watercolour style: visible brush washes, gentle colour bleeds and granulation, "
            "layered translucent pigments, loose expressive edges and a subtle paper texture — painterly and "
            "artistic, NOT photographic — while keeping the vehicle's real colours, proportions and form clearly "
            "readable."
        ),
    },
    "comic_ink": {
        "id": "comic_ink",
        "label": "Comic Ink",
        "noun": "comic-book ink illustration",
        "short": "comic-book ink art",
        "persona": "a professional comic-book inker and manga artist",
        "bg_style": "inked comic-book",
        "style_clause": (
            "Bold comic-book / manga ink style: strong clean black ink outlines, dramatic cel shading with hard "
            "shadow shapes, cross-hatching and halftone screentone-style dot shading, high-contrast flat colours "
            "— graphic and illustrated, NOT photographic — while keeping the vehicle's real colours, proportions "
            "and form clearly readable."
        ),
    },
    "oil_painting": {
        "id": "oil_painting",
        "label": "Oil Painting",
        "noun": "classical oil painting",
        "short": "oil painting",
        "persona": "a professional oil painter",
        "bg_style": "oil-painted",
        "style_clause": (
            "Rich classical oil-painting style: visible thick impasto brush strokes, softly blended tonal "
            "gradients, painterly highlights and reflections, warm gallery lighting and a subtle canvas texture "
            "— fine-art painted, NOT photographic — while keeping the vehicle's real colours, proportions and "
            "form clearly readable."
        ),
    },
    "synthwave": {
        "id": "synthwave",
        "label": "Neon Synthwave",
        "noun": "neon synthwave illustration",
        "short": "neon synthwave art",
        "persona": "a professional synthwave / retro-futurist illustrator",
        "bg_style": "neon synthwave",
        "style_clause": (
            "Vibrant 1980s neon synthwave / vaporwave style: glowing magenta-and-cyan neon rim lighting, chrome "
            "and gradient reflections, bold saturated colours against deep twilight tones and a subtle scanline "
            "glow — stylised and illustrated, NOT photographic — while keeping the vehicle's real body colour, "
            "proportions and form recognisable under the neon."
        ),
    },
    "pencil_sketch": {
        "id": "pencil_sketch",
        "label": "Pencil Sketch",
        "noun": "hand-drawn pencil sketch",
        "short": "pencil sketch",
        "persona": "a professional graphite pencil artist",
        "bg_style": "pencil-sketched",
        "style_clause": (
            "Detailed hand-drawn graphite pencil sketch: expressive pencil linework, cross-hatching and "
            "smudged shading for tone, visible paper grain, mostly greyscale with only restrained hints of the "
            "vehicle's real colour — hand-drawn and illustrated, NOT photographic — while keeping the vehicle's "
            "proportions and form clearly readable."
        ),
    },
    "papercraft": {
        "id": "papercraft",
        "label": "Papercraft",
        "noun": "layered cut-paper illustration",
        "short": "cut-paper craft",
        "persona": "a professional papercraft / cut-paper collage artist",
        "bg_style": "layered cut-paper",
        "style_clause": (
            "Charming layered cut-paper / papercraft style: the vehicle built from flat pieces of coloured paper "
            "with clean cut edges, subtle paper grain and soft drop shadows between stacked layers for depth — "
            "handcrafted and tactile, NOT photographic — while keeping the vehicle's real colours, proportions "
            "and form clearly readable."
        ),
    },
    "low_poly": {
        "id": "low_poly",
        "label": "Low-Poly 3D",
        "noun": "low-poly 3D render",
        "short": "low-poly 3D",
        "persona": "a professional low-poly 3D artist",
        "bg_style": "low-poly 3D",
        "style_clause": (
            "Stylised low-poly 3D render: the vehicle built from a faceted mesh of flat triangular polygons with "
            "crisp geometric facets, simple flat-shaded faces and clean studio lighting catching each plane — "
            "clearly a stylised 3D model, NOT photographic — while keeping the vehicle's real colours, "
            "proportions and overall form clearly readable."
        ),
    },
    "pop_art": {
        "id": "pop_art",
        "label": "Pop Art",
        "noun": "pop-art halftone print",
        "short": "pop-art halftone",
        "persona": "a professional pop-art screen-print illustrator",
        "bg_style": "pop-art halftone",
        "style_clause": (
            "Bold 1960s pop-art screen-print style: thick black outlines, flat high-contrast blocks of punchy "
            "saturated colour, Ben-Day halftone dot shading and a silk-screen poster feel — graphic and "
            "illustrated, NOT photographic — while keeping the vehicle's proportions and form clearly readable."
        ),
    },
    "blueprint": {
        "id": "blueprint",
        "locked_bg": True,  # backgrounds disabled: always renders on its own default backdrop
        "label": "Blueprint",
        "noun": "technical blueprint illustration",
        "short": "cyanotype blueprint art",
        "persona": "a professional technical illustrator and draughtsman",
        "bg_style": "cyanotype blueprint",
        "style_clause": (
            "Detailed cyanotype blueprint / engineering-draft style: crisp white and light-cyan line work on a "
            "deep blueprint-blue drafting ground, fine construction lines, dimension arrows with measurement "
            "callouts, leader-line annotations, a subtle drafting grid and a small corner title block. Draw the "
            "vehicle as a precise technical schematic — a main 3/4 line drawing with, where they fit in the "
            "margins, small secondary orthographic inset views (front / top) and exploded construction guides. "
            "The MAIN vehicle drawing must itself be pure line art: white and light-cyan outlines on the blue "
            "ground, with the body panels left transparent so the blue drafting ground and grid show through — NO "
            "solid white or coloured fills, NO paint colour and NO realistic shading anywhere on the vehicle. "
            "ALL annotation marks — measurement figures, leader-line tags and the title block — are purely "
            "decorative rows of Aurebesh-style sci-fi glyphs (short, angular, geometric shapes built from "
            "straight strokes, bars and small hooks, like the Star Wars Aurebesh script). They do NOT spell, name "
            "or translate anything, and there are NO English words, Latin letters or Arabic numerals on, under or "
            "beside them. Glyphs in the same white / light-cyan as the line work. "
            "Flat, consistent line art, NOT photographic, while keeping the vehicle's real proportions and form "
            "clearly readable."
        ),
        "line_art": True,
        "text_rule": (
            "no added readable text: apart from the vehicle's own real badges, name and livery lettering, the "
            "ONLY lettering is the decorative Aurebesh-style glyph annotations described in the art style "
            "(measurements, tags and title block) — no English words, part names, captions or numbers anywhere else"
        ),
    },
    "technical_cutaway": {
        "id": "technical_cutaway",
        "locked_bg": True,  # backgrounds disabled: always renders on its own default backdrop
        "label": "Technical Cutaway",
        "noun": "technical cutaway illustration",
        "short": "technical cutaway illustration",
        "persona": (
            "a professional technical illustrator who creates precise, anatomically accurate cutaway posters "
            "for automotive and aerospace manufacturers"
        ),
        "bg_style": "clean technical-illustration",
        "style_clause": (
            "Precise technical CUTAWAY illustration, like a classic manufacturer's or aerospace cutaway poster: crisp "
            "clean linework and smooth, controlled illustrative shading, NOT photographic. Follow these rules "
            "strictly: "
            "(a) WHOLE VEHICLE — the vehicle stays complete, assembled and correctly proportioned, with every wheel, "
            "door and panel in place. Do NOT remove, detach or float ANY parts — this is NOT an exploded view. "
            "(b) CUT OPEN — slice away one or two body areas (e.g. part of the bonnet/hood and a section of one "
            "side) with clean, crisp cut edges that show the panel thickness, revealing the internals in their REAL "
            "positions for this specific make and model — its true engine/motor location and layout, drivetrain, "
            "suspension and seats. Show only the stock components of this exact model as it is actually built and as seen in the reference — nothing extra. "
            "(c) CALLOUT TAGS — 2 or 3 thin straight leader lines, each starting with a small dot ON a different "
            "large, obvious component and running outward, without crossing other lines or the vehicle, to open "
            "margin space, where it ends in ONE small tag: a single row of 4 to 8 decorative sci-fi glyphs in the "
            "style of the Star Wars Aurebesh script (angular, geometric shapes built from straight strokes, bars "
            "and small hooks). The tags are purely decorative: they do NOT spell, name or translate the part, and "
            "there are NO words, Latin letters or numbers on, under or beside them — only that one row of glyphs. "
            "Glyphs light-coloured on a dark background and dark on a light one. "
            "Keep the vehicle's real colours, livery and proportions clearly recognisable."
        ),
        # Overrides the "no added text" housekeeping rule: only the part labels are allowed.
        "text_rule": (
            "no added readable text: apart from the vehicle's own real badges, name and livery lettering, the ONLY "
            "lettering is the 2-3 decorative glyph tags described in the art style — no English words, part "
            "names, captions, titles or numbers anywhere else"
        ),
    },
    "exploded_view": {
        "id": "exploded_view",
        "locked_bg": True,  # backgrounds disabled: always renders on its own default backdrop
        "label": "Exploded View",
        "noun": "technical exploded-view illustration",
        "short": "exploded-view technical illustration",
        "persona": (
            "a professional technical illustrator who creates precise exploded-view assembly posters for "
            "automotive manufacturers"
        ),
        "bg_style": "clean technical-illustration",
        "style_clause": (
            "Precise technical EXPLODED-VIEW illustration in the manner of a manufacturer's assembly diagram: "
            "crisp clean linework and smooth, controlled illustrative shading in a 3/4 view, NOT "
            "photographic. Follow these rules strictly: "
            "(a) SEPARATE, DON'T CUT — nothing is sliced open; instead the vehicle is taken apart into 3 to 5 "
            "major layers stacked along ONE straight vertical axis with even gaps. {LAYERS} "
            "ORIENTATION IS CRITICAL: draw EVERY layer from the SAME camera angle and perspective as the top "
            "layer, facing the SAME direction, each placed DIRECTLY beneath the spot it fits into, so the stack "
            "reads as the vehicle pulled straight apart. Nothing is rotated, turned sideways or shown from a "
            "different angle. Fit the whole stack inside the SQUARE frame — scale it down rather than making the "
            "image tall. "
            "(b) EACH PART IN ONE LAYER ONLY — every component is drawn exactly ONCE, in the one layer named for "
            "it above, in its true quantity; never duplicate, mirror or flip a part, and never draw two layers "
            "that look like the same part. Small parts (mirrors, lights, handles, rails, flags, antennas) stay on "
            "the top layer and never float on their own. Add thin dashed guide lines between the layers showing "
            "how they fit back together. Show only the stock components of this exact vehicle as it is actually "
            "built and as seen in the reference — nothing extra. "
            "(c) CALLOUT TAGS — 2 or 3 thin straight leader lines, each starting with a small dot ON a different "
            "large, obvious component and running outward, without crossing other lines or the vehicle, to open "
            "margin space, where it ends in ONE small tag: a single row of 4 to 8 decorative sci-fi glyphs in the "
            "style of the Star Wars Aurebesh script (angular, geometric shapes built from straight strokes, bars "
            "and small hooks). The tags are purely decorative: they do NOT spell, name or translate the part, and "
            "there are NO words, Latin letters or numbers on, under or beside them — only that one row of glyphs. "
            "Glyphs light-coloured on a dark background and dark on a light one. "
            "Keep the vehicle's real colours, livery and proportions clearly recognisable."
        ),
        "text_rule": (
            "no added readable text: apart from the vehicle's own real badges, name and livery lettering, the ONLY "
            "lettering is the 2-3 decorative glyph tags described in the art style — no English words, part "
            "names, captions, titles or numbers anywhere else"
        ),
    },
    "custom": {
        "id": "custom",
        "label": "Custom",
        "noun": "artwork",
        "short": "reference-image art",
        "persona": "a versatile artist who faithfully reproduces a given art style",
        "bg_style": "reference-image art",
        "style_clause": (
            "Render the vehicle in a distinctive illustrated art style (the specific look is supplied separately)."
        ),
    },
}

# Exploded View layer plans per vehicle type, top to bottom ({LAYERS} in its style_clause).
_EXPLODED_LAYERS = {
    "road": (
        "Layers, top to bottom: (1) the painted body shell with its glass, mirrors, lights and the dashboard "
        "still fitted inside behind the windscreen (no seats, engine or wheels; empty wheel arches); (2) ONLY the "
        "seats, in their installed positions, seat backs towards the rear; (3) the chassis/frame with the engine, "
        "gearbox and driveshafts — the ONLY place they appear; (4) ONLY the wheels with their brakes, springs, "
        "shock absorbers and suspension arms, each wheel directly under its own wheel arch."
    ),
    "two_wheel": (
        "Layers, top to bottom: (1) the bodywork, fairings, fuel tank and seat; (2) the frame with the engine or "
        "motor and the drive chain/belt (a bicycle has no engine: just the frame, cranks and chain); (3) ONLY the "
        "two wheels with the front fork and rear swingarm, front wheel under the front."
    ),
    "boat": (
        "Layers, top to bottom: (1) the superstructure — cabin, wheelhouse, upper deck, windows, railings and "
        "fittings exactly as on the reference; (2) the engine(s) and drive line, in the vessel's true number; "
        "(3) the single hull with its main deck, drawn ONCE, with the propeller(s) and rudder(s) in their true "
        "number attached beneath the stern. There is only ONE hull — never draw a second hull, deck tray or "
        "frame that repeats its shape."
    ),
    "air": (
        "Layers, top to bottom: (1) the rotor or upper wings and canopy; (2) the fuselage shell with its windows; "
        "(3) the engine(s) and internal systems in their true number; (4) the landing gear."
    ),
    "rail": (
        "Layers, top to bottom: (1) the body shell with windows and roof equipment; (2) the interior or engine "
        "compartment; (3) the underframe; (4) the bogies with their wheelsets."
    ),
    "generic": (
        "Choose 3 to 5 layers that genuinely suit THIS type of vehicle, top to bottom from the outer shell or "
        "bodywork inwards to the base, wheels, tracks or hull."
    ),
}
_LAYER_GROUP = {
    "car": "road", "truck": "road", "van": "road", "bus": "road", "utility": "road", "tractor": "road",
    "recreation": "road", "diecast": "road", "motorcycle": "two_wheel", "scooter": "two_wheel",
    "bicycle": "two_wheel", "boat": "boat", "airplane": "air", "helicopter": "air", "train": "rail",
}


def exploded_layers(vehicle_type):
    """The Exploded View layer plan for a vehicle type."""
    return _EXPLODED_LAYERS[_LAYER_GROUP.get(str(vehicle_type or "").lower(), "generic")]


# Per-style DEFAULT background. When the member leaves the background on "Default",
# the render uses this style-appropriate flat backdrop instead of neutral grey.
# `swatch` is the representative colour (mirrored on the frontend in BackgroundPicker);
# `clause` is a flat, even, NON-scene fill described in the style's own idiom.
# Styles without an entry (e.g. custom) keep the neutral studio grey.
_DEFAULT_BG = {
    "pixel_art": {"swatch": "#78C3E8", "label": "Sky blue",
                  "clause": "a flat solid sky-blue field (around #78C3E8)"},
    "watercolour": {"swatch": "#F5F1EA", "label": "Cold-press paper",
                    "clause": "a soft off-white cold-press watercolour-paper wash with barely-there paper texture"},
    "comic_ink": {"swatch": "#F7F3E8", "label": "Halftone white",
                  "clause": "a clean off-white comic-page backdrop with a faint, even halftone dot pattern"},
    "oil_painting": {"swatch": "#D7D0C4", "label": "Canvas taupe",
                     "clause": "a warm neutral primed-canvas tone (taupe, around #D7D0C4) with subtle canvas texture"},
    "synthwave": {"swatch": "#2B0C54", "label": "Synth night",
                  "clause": "a deep purple synthwave night (around #2B0C54) with a faint neon perspective grid"},
    "pencil_sketch": {"swatch": "#F3F1EC", "label": "Sketch paper",
                      "clause": "plain off-white sketch paper with a faint tooth"},
    "papercraft": {"swatch": "#EFE7D6", "label": "Cut-paper cream",
                   "clause": "a flat cut-paper backdrop in warm construction-paper cream (around #EFE7D6)"},
    "low_poly": {"swatch": "#DBE3EC", "label": "Faceted mist",
                 "clause": "a soft single-tone pale backdrop (around #DBE3EC) broken into faint low-poly facets"},
    "pop_art": {"swatch": "#FFD400", "label": "Pop yellow",
                "clause": "a bold flat pop-art yellow field (#FFD400) with a subtle, even halftone dot pattern"},
    "blueprint": {"swatch": "#0D2A6B", "label": "Blueprint blue",
                  "clause": "a flat blueprint-blue field (around #0D2A6B) overlaid with a faint, even white/cyan drafting grid"},
    "technical_cutaway": {"swatch": "#FFFFFF", "label": "Studio white",
                          "clause": "a flat, solid clean-white (#FFFFFF) background that fills the ENTIRE square image edge to edge (full-bleed: no border, frame, card, margin or inset panel), with no texture, gradient or scenery"},
    "exploded_view": {"swatch": "#0B0B0D", "label": "Poster black",
                      "clause": "a flat, solid deep-black (around #0B0B0D) background that fills the ENTIRE square image edge to edge (full-bleed: no border, frame, card, margin or inset panel), with no texture or scenery"},
}
for _sid, _dbg in _DEFAULT_BG.items():
    STYLES[_sid]["default_bg"] = _dbg

STYLE_IDS = tuple(STYLES.keys())


def normalize_style_id(style_id):
    """Coerce an incoming style id to a known one, defaulting to pixel art."""
    sid = str(style_id or "").lower()
    return sid if sid in STYLES else DEFAULT_STYLE


def resolve_style(style_id):
    """Return the style config dict for an id (falls back to pixel art)."""
    return STYLES[normalize_style_id(style_id)]
