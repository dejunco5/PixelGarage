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

# Our own invented glyph script for Technical labels (no real or fictional alphabet is referenced by name).
GARAGE_SCRIPT = (
    "glyphs of our own invented 'Garage Script': ORIGINAL decorative symbols, each fitting a small square cell "
    "the way an East Asian character does, built from 2 to 5 crisp strokes — short horizontal and vertical bars, "
    "one angled cut or hook, and at most one small dot or square notch — with a clean, slightly angular "
    "engineering feel. Every glyph is an invented shape: it must NOT reproduce or closely resemble any real "
    "character — no Chinese hanzi, Japanese kanji, hiragana or katakana, Korean hangul, Latin letters or "
    "numerals — nor the letters of any existing fictional alphabet"
)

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
        "group": "technical",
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
            "decorative rows of " + GARAGE_SCRIPT + ". They do NOT spell, name "
            "or translate anything, and there are NO English words, Latin letters or Arabic numerals on, under or "
            "beside them. Glyphs in the same white / light-cyan as the line work. "
            "Flat, consistent line art, NOT photographic, while keeping the vehicle's real proportions and form "
            "clearly readable."
        ),
        "line_art": True,
        "text_rule": (
            "no added readable text: apart from the vehicle's own real badges, name and livery lettering, the "
            "ONLY lettering is the decorative Garage Script glyph annotations described in the art style "
            "(measurements, tags and title block) — no English words, part names, captions or numbers anywhere else"
        ),
    },
    "technical_cutaway": {
        "id": "technical_cutaway",
        "locked_bg": True,  # backgrounds disabled: always renders on its own default backdrop
        "group": "technical",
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
            "(c) CALLOUT TAGS — as many thin straight leader lines as the image has clear room for (typically 4 to 8), "
            "each starting with a small dot ON a different clearly visible component and running outward, without crossing other lines or the vehicle, to open "
            "margin space, where it ends in ONE small tag: a single row of 4 to 8 " + GARAGE_SCRIPT + ". "
            "The tags are purely decorative: they do NOT spell, name or translate the part, and "
            "there are NO words, Latin letters or numbers on, under or beside them — only that one row of glyphs. "
            "Glyphs light-coloured on a dark background and dark on a light one. "
            "Keep the vehicle's real colours, livery and proportions clearly recognisable."
        ),
        # Overrides the "no added text" housekeeping rule: only the part labels are allowed.
        "text_rule": (
            "no added readable text: apart from the vehicle's own real badges, name and livery lettering, the ONLY "
            "lettering is the decorative glyph tags described in the art style — no English words, part "
            "names, captions, titles or numbers anywhere else"
        ),
    },
    "exploded_view": {
        "id": "exploded_view",
        "locked_bg": True,  # backgrounds disabled: always renders on its own default backdrop
        "group": "technical",
        "label": "Exploded View",
        "noun": "technical exploded-view illustration",
        "short": "exploded-view technical illustration",
        "persona": (
            "a professional technical illustrator who creates precise body-off exploded-view diagrams for "
            "vehicle manufacturers and restorers"
        ),
        "bg_style": "clean technical-illustration",
        "style_clause": (
            "Precise technical EXPLODED-VIEW illustration in the manner of a body-off restoration diagram: crisp "
            "clean linework and smooth, controlled illustrative shading in a 3/4 view, NOT photographic. Nothing "
            "is sliced open. The vehicle is separated into EXACTLY TWO layers on ONE straight vertical axis with a "
            "clear gap between them: {LAYERS} "
            "Both layers are drawn from the SAME camera angle and perspective, facing the SAME direction, the "
            "lower one DIRECTLY beneath the upper, so it reads as the top simply lifted straight up — nothing "
            "rotated, turned sideways or shown from a different angle. Every component appears exactly ONCE, in "
            "its true quantity, in only one of the two layers; never duplicate, mirror or flip a part, and small "
            "parts never float on their own. Thin dashed guide lines run between the two layers showing how they "
            "fit together. Show only the stock components of this exact vehicle as it is actually built and as "
            "seen in the reference — nothing extra. Fit both layers inside the SQUARE frame. "
            "CALLOUT TAGS — as many thin straight leader lines as the image has clear room for (typically 4 to 8), "
            "each starting with a small dot ON a different clearly visible component and running outward, without crossing other lines or the vehicle, to open "
            "margin space, where it ends in ONE small tag: a single row of 4 to 8 " + GARAGE_SCRIPT + ". "
            "The tags are purely decorative: they do NOT spell, name or translate the part, and "
            "there are NO words, Latin letters or numbers on, under or beside them — only that one row of glyphs. "
            "Glyphs light-coloured on a dark background and dark on a light one. "
            "Keep the vehicle's real colours, livery and proportions clearly recognisable."
        ),
        "text_rule": (
            "no added readable text: apart from the vehicle's own real badges, name and livery lettering, the ONLY "
            "lettering is the decorative glyph tags described in the art style — no English words, part "
            "names, captions, titles or numbers anywhere else"
        ),
    },
    "xray_view": {
        "id": "xray_view",
        "locked_bg": True,
        "group": "technical",
        "label": "X-Ray View",
        "noun": "X-ray ghost-view technical illustration",
        "short": "X-ray ghost-view illustration",
        "persona": "a professional automotive illustrator who creates manufacturer 'phantom' ghost-view press renders",
        "bg_style": "clean technical-illustration",
        "style_clause": (
            "Automotive X-RAY / GHOST VIEW illustration, like a car-maker's phantom press render, NOT "
            "photographic: the vehicle stays complete, assembled and correctly proportioned — nothing removed, "
            "detached or cut. Its body panels, doors and glass are drawn as clean translucent glass-like shells "
            "with crisp fine outline edges, tinted in the vehicle's TRUE paint colour (a white vehicle's shell "
            "reads white, never silver or grey), so the internals are visible through them in their REAL "
            "positions for this specific make and model — engine or motor, drivetrain, suspension, brakes and "
            "seats — drawn solid with soft glowing cool-cyan and warm-orange accent lighting. Show only the stock "
            "components of this exact vehicle as it is actually built and as seen in the reference — nothing extra. "
            "CALLOUT TAGS — as many thin straight leader lines as the image has clear room for (typically 4 to 8), "
            "each starting with a small dot ON a different clearly visible component and running outward, without crossing other lines or the vehicle, to open "
            "margin space, where it ends in ONE small tag: a single row of 4 to 8 " + GARAGE_SCRIPT + ". "
            "The tags are purely decorative: they do NOT spell, name or translate the part, and "
            "there are NO words, Latin letters or numbers on, under or beside them — only that one row of glyphs. "
            "Glyphs light-coloured on a dark background and dark on a light one. "
            "Keep the vehicle's real colours, livery and proportions clearly recognisable."
        ),
        "text_rule": (
            "no added readable text: apart from the vehicle's own real badges, name and livery lettering, the ONLY "
            "lettering is the decorative glyph tags described in the art style — no English words, part "
            "names, captions, titles or numbers anywhere else"
        ),
    },
    "patent_drawing": {
        "id": "patent_drawing",
        "locked_bg": True,
        "group": "technical",
        "line_art": True,
        "label": "Patent Drawing",
        "noun": "vintage patent-office drawing",
        "short": "vintage patent drawing",
        "persona": "a professional patent draughtsman who produces classic ink patent-office drawings",
        "bg_style": "vintage patent-drawing",
        "style_clause": (
            "Vintage PATENT-OFFICE DRAWING, like a classic patent filing: precise fine black ink line work with "
            "neat parallel hatching and stippling for shading, inside a thin ruled border, on aged cream paper. "
            "The vehicle is ONE clean 3/4 line drawing as the main figure — pure ink line art with NO paint colour, "
            "NO colour fills and NO photographic shading. "
            "Add as many thin straight leader lines as the drawing has clear room for (typically 4 to 8), each "
            "starting ON a different clearly visible component, never crossing one another, and ending in ONE "
            "small tag: a single row of 4 to 8 " + GARAGE_SCRIPT + ". There is NO title, "
            "heading or caption line anywhere. The glyphs are purely "
            "decorative: they do NOT spell, name or translate anything, and there are NO words, Latin letters or "
            "numbers (no 'Fig.', no patent numbers, no dates) on, under or beside them. Glyphs in the same black ink. "
            "Keep the vehicle's real proportions and form clearly readable."
        ),
        "text_rule": (
            "no added readable text: apart from the vehicle's own real badges and name, the ONLY lettering is the "
            "decorative glyph tags described in the art style — no title line, English words, 'Fig.', patent "
            "numbers, dates or captions"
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
        "(1) ON TOP, the painted body shell lifted straight up — with its glass, lights, mirrors, bumpers, "
        "dashboard and seats still fitted inside, and empty wheel arches; (2) BELOW, the complete rolling chassis — "
        "floor pan or frame with the engine, gearbox, driveshafts and exhaust, and ALL the wheels with their brakes "
        "and suspension, each wheel directly beneath its own wheel arch."
    ),
    "two_wheel": (
        "(1) ON TOP, the bodywork, fairings, fuel tank and seat lifted straight up; (2) BELOW, the frame with the "
        "engine or motor (a bicycle has none) and both wheels with the fork and swingarm."
    ),
    "boat": (
        "(1) ON TOP, the superstructure — cabin, wheelhouse, upper decks, windows, railings and fittings exactly as "
        "on the reference — lifted straight up; (2) BELOW, the single hull with its main deck, engines visible "
        "inside it and the propeller(s) and rudder(s) beneath the stern in their true number. There is only ONE hull."
    ),
    "air": (
        "(1) ON TOP, the upper fuselage shell with its canopy or cabin windows (and the rotor, for a helicopter) "
        "lifted straight up; (2) BELOW, the lower airframe with the wings, engines and landing gear."
    ),
    "rail": (
        "(1) ON TOP, the body shell with its windows and roof equipment lifted straight up; (2) BELOW, the "
        "underframe with its bogies and wheelsets."
    ),
    "generic": (
        "(1) ON TOP, the outer shell or bodywork lifted straight up; (2) BELOW, everything it sits on — the frame, "
        "machinery and the wheels, tracks or hull."
    ),
}
_LAYER_GROUP = {
    "car": "road", "truck": "road", "van": "road", "bus": "road", "utility": "road", "tractor": "road",
    "recreation": "road", "diecast": "road", "motorcycle": "two_wheel", "scooter": "two_wheel",
    "bicycle": "two_wheel", "boat": "boat", "airplane": "air", "helicopter": "air", "train": "rail",
}


TECHNICAL_IDS = tuple(sid for sid, st in STYLES.items() if st.get("group") == "technical")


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
    "xray_view": {"swatch": "#0B0B0D", "label": "Ghost black",
                  "clause": "a flat, solid deep-black (around #0B0B0D) background that fills the ENTIRE square image edge to edge (full-bleed: no border, frame, card, margin or inset panel), with no texture or scenery"},
    "patent_drawing": {"swatch": "#EFE6D2", "label": "Patent paper",
                       "clause": "aged cream patent paper (around #EFE6D2) with a faint even paper grain that fills the ENTIRE square image edge to edge, with only a thin ruled border line drawn just inside the edges"},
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
