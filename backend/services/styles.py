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
            "Flat, consistent line art, NOT photographic and with no realistic shading, while keeping the "
            "vehicle's real proportions and form clearly readable."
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

STYLE_IDS = tuple(STYLES.keys())


def normalize_style_id(style_id):
    """Coerce an incoming style id to a known one, defaulting to pixel art."""
    sid = str(style_id or "").lower()
    return sid if sid in STYLES else DEFAULT_STYLE


def resolve_style(style_id):
    """Return the style config dict for an id (falls back to pixel art)."""
    return STYLES[normalize_style_id(style_id)]
