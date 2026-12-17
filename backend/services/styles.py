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
    "travel_poster": {
        "id": "travel_poster",
        "label": "Travel Poster",
        "noun": "vintage travel-poster illustration",
        "short": "vintage travel-poster art",
        "persona": "a professional mid-century travel-poster artist",
        "bg_style": "vintage travel-poster",
        "style_clause": (
            "Classic mid-century TRAVEL POSTER style: bold simplified shapes, flat areas of warm, slightly faded "
            "lithograph colour, clean graphic outlines, gentle airbrushed gradients in the sky and a strong, "
            "heroic composition — illustrated and graphic, NOT photographic — while keeping the vehicle's real "
            "colours, proportions and form clearly readable. NO poster lettering: no title, slogan, place name "
            "or caption anywhere."
        ),
        "text_rule": "no readable text: no poster title, slogan, place name, caption or logo anywhere",
    },
    "graffiti": {
        "id": "graffiti",
        "label": "Graffiti",
        "noun": "street-art graffiti mural",
        "short": "spray-painted graffiti art",
        "persona": "a professional street artist and muralist",
        "bg_style": "spray-painted graffiti",
        "style_clause": (
            "Vibrant STREET-ART GRAFFITI mural style: spray-paint textures with soft overspray and fine drips, "
            "bold black outlines with bright highlight lines, punchy saturated colours and energetic arrows and "
            "splashes around the vehicle — hand-sprayed and illustrated, NOT photographic — while keeping the "
            "vehicle's real colours, proportions and form clearly readable. NO tags, letters or words: the "
            "graffiti is purely shapes, colour and pattern."
        ),
        "text_rule": "no readable text: no graffiti tags, letters, words or signatures anywhere",
    },
    "sunday_funnies": {
        "id": "sunday_funnies",
        "label": "Sunday Funnies",
        "noun": "vintage Sunday-comics newspaper panel",
        "short": "vintage newspaper-comic art",
        "persona": "a classic newspaper Sunday-comics cartoonist",
        "bg_style": "vintage newspaper-comic",
        "style_clause": (
            "Vintage SUNDAY FUNNIES newspaper-comic style: friendly cartoon linework, slightly off-register "
            "four-colour printing, coarse visible halftone dots, faded and softened colours on yellowed "
            "newsprint, as if printed decades ago — gentle and nostalgic, NOT the bold high-contrast inking of a "
            "modern comic book and NOT a punchy pop-art screen print, and NOT photographic — while keeping the "
            "vehicle's real colours (faded by the print), proportions and form clearly readable. NO speech "
            "bubbles, captions or sound-effect words."
        ),
        "text_rule": "no readable text: no speech bubbles, captions, sound-effect words or panel titles",
    },
    "tattoo_flash": {
        "id": "tattoo_flash",
        "label": "Tattoo Flash",
        "noun": "American-traditional tattoo flash design",
        "short": "traditional tattoo-flash art",
        "persona": "a professional American-traditional tattoo artist",
        "bg_style": "tattoo-flash",
        "style_clause": (
            "AMERICAN-TRADITIONAL TATTOO FLASH style applied to the vehicle ONLY: heavy, confident black "
            "outlines, simple solid black shading, flat bold fills in a limited classic tattoo palette (the "
            "vehicle's own colour plus touches of red, green and yellow) — bold and hand-painted, NOT "
            "photographic — while keeping the vehicle's proportions and form clearly readable. The vehicle is "
            "the ONLY subject: add NO extra motifs or decorations of any kind — no banners, ribbons, scrolls, "
            "stars, roses, swallows, daggers, hearts, flowers, skulls, flames, sparkles or text."
        ),
        "text_rule": "no readable text and no added motifs: no banners, scrolls, stars, roses, swallows, daggers, hearts or lettering",
        "trim_panel": True,
    },
    "woodcut_print": {
        "id": "woodcut_print",
        "label": "Woodcut Print",
        "one_colour": True,
        "noun": "hand-carved woodcut print",
        "short": "woodcut relief print",
        "persona": "a professional printmaker who carves and prints woodcut blocks",
        "bg_style": "woodcut-print",
        "style_clause": (
            "Hand-carved WOODCUT RELIEF PRINT in ONE single ink colour (deep black) on paper: bold gouged "
            "lines, chiselled parallel cuts for shading, visible wood-grain texture in the inked areas and the "
            "slightly uneven pressure of a hand-pulled print — graphic and hand-made, NOT photographic. Use only "
            "that one ink and the paper; no other colours. Keep the vehicle's real proportions and form clearly "
            "readable."
        ),
    },
    "vintage_brochure": {
        "id": "vintage_brochure",
        "label": "Vintage Brochure",
        "noun": "vintage showroom-brochure illustration",
        "short": "vintage dealer-brochure illustration",
        "persona": "a classic automotive advertising illustrator painting showroom brochures",
        "bg_style": "vintage brochure",
        "style_clause": (
            "VINTAGE SHOWROOM BROCHURE illustration, like a 1950s–60s dealer catalogue: glossy gouache and "
            "airbrush rendering, slightly exaggerated long-and-low proportions, gleaming chrome highlights, soft "
            "warm print colours and a fine printed-paper texture — idealised and illustrated, NOT photographic — "
            "while keeping the vehicle's real colours and form clearly readable. NO headline, body copy, prices "
            "or logos."
        ),
        "text_rule": "no readable text: no headline, body copy, prices, model names or logos anywhere",
    },
    "stained_glass": {
        "id": "stained_glass",
        "label": "Stained Glass",
        "noun": "stained-glass window",
        "short": "stained-glass art",
        "persona": "a professional stained-glass artist",
        "bg_style": "stained-glass",
        "style_clause": (
            "STAINED-GLASS window style: the vehicle built from pieces of richly coloured translucent glass held "
            "together by thick dark lead lines, with subtle glass texture, gentle inner glow as if lit from "
            "behind and jewel-like highlights — handcrafted, NOT photographic — while keeping the vehicle's real "
            "colours, proportions and form clearly readable."
        ),
    },
    "embroidered_patch": {
        "id": "embroidered_patch",
        "label": "Embroidered Patch",
        "patch_surround": True,
        "noun": "embroidered cloth patch",
        "short": "embroidered patch",
        "persona": "a professional embroidery designer who makes club patches",
        "bg_style": "embroidered fabric",
        "style_clause": (
            "EMBROIDERED PATCH style: the vehicle stitched in dense satin-stitch thread with visible thread "
            "direction and sheen, a raised merrowed border around the patch, and small fill-stitch details — "
            "tactile and handcrafted, NOT photographic — while keeping the vehicle's real colours, proportions "
            "and form clearly readable. NO lettering stitched anywhere on the patch."
        ),
        "text_rule": "no readable text: no stitched lettering, club names or numbers anywhere",
    },
    "claymation": {
        "id": "claymation",
        "label": "Claymation",
        "noun": "stop-motion clay model",
        "short": "claymation",
        "persona": "a professional stop-motion clay animator and model maker",
        "bg_style": "stop-motion claymation",
        "style_clause": (
            "CLAYMATION style: the vehicle sculpted from smooth modelling clay, with soft rounded forms, subtle "
            "fingerprints and tool marks, a slightly chunky handmade charm and soft studio lighting, like a frame "
            "from a stop-motion film — clearly a handmade clay model, while keeping the vehicle's real colours, "
            "proportions and form clearly recognisable."
        ),
    },
    "brick_build": {
        "id": "brick_build",
        "label": "Brick Build",
        "noun": "toy-brick model photo",
        "short": "plastic toy-brick build",
        "persona": "a professional toy-brick model builder and product photographer",
        "bg_style": "toy-brick studio",
        "style_clause": (
            "BRICK BUILD: a realistic studio PHOTO of this vehicle built entirely from generic plastic toy bricks "
            "— visible studs, plates, tiles and slopes, glossy moulded plastic and crisp seams between pieces, "
            "a clever brick-built recreation at a small scale — clearly a toy-brick model, while keeping the "
            "vehicle's real colours, proportions and form clearly recognisable. Unbranded bricks only: no toy "
            "brand names, logos or packaging."
        ),
        "text_rule": "no readable text: no toy brand names, logos, packaging or printed text on the bricks",
    },
    "diecast_toy": {
        "id": "diecast_toy",
        "label": "Diecast Toy",
        "noun": "collectable diecast miniature photo",
        "short": "diecast toy model",
        "persona": "a professional product photographer shooting collectable diecast miniatures",
        "bg_style": "diecast product-photo",
        "style_clause": (
            "DIECAST TOY: a realistic close-up studio PHOTO of this vehicle as a collectable diecast miniature — "
            "glossy enamel paint, slightly simplified details, chunky toy wheels, tiny visible casting seams and "
            "the shallow depth of field of a macro product shot — clearly a small toy model, while keeping the "
            "vehicle's real colours, proportions and form clearly recognisable. Unbranded: no toy brand names, "
            "logos, packaging or display boxes."
        ),
        "text_rule": "no readable text: no toy brand names, logos, packaging or display-box text",
    },
    "wood_burn": {
        "id": "wood_burn",
        "trim_panel": True,
        "label": "Wood Burn",
        "locked_bg": True,
        "one_colour": True,
        "noun": "pyrography wood-burned artwork",
        "short": "pyrography wood-burning",
        "persona": "a professional pyrography artist",
        "bg_style": "wood-burned",
        "style_clause": (
            "PYROGRAPHY (wood-burning) directly into a smooth pale wood surface that fills the whole frame (not a "
            "separate board, plaque or panel): the vehicle drawn ONLY in scorched browns, "
            "from light toasted shading to deep burnt-black lines, with fine burned hatching and stippling and "
            "the natural wood grain showing through — hand-made, NOT photographic. Use only the burned tones of "
            "the wood; no paint or other colours. Keep the vehicle's real proportions and form clearly readable."
        ),
    },
    "scrimshaw": {
        "id": "scrimshaw",
        "trim_panel": True,
        "label": "Scrimshaw",
        "locked_bg": True,
        "one_colour": True,
        "noun": "scrimshaw etching",
        "short": "scrimshaw etching",
        "persona": "a traditional scrimshaw artist",
        "bg_style": "scrimshaw-etched",
        "style_clause": (
            "SCRIMSHAW: the vehicle as fine etched black lines on a smooth bone-white surface that fills the whole "
            "frame (not a tusk, plaque, card or other object) — delicate engraved linework, dense cross-hatching "
            "and stippled dots for shading, with ink rubbed into every scratch, in the manner of a sailor's "
            "hand-etched scrimshaw — hand-made, NOT photographic. Only black etched "
            "lines on the bone-white surface; no other colours. Keep the vehicle's real proportions and form "
            "clearly readable."
        ),
    },
    "stone_relief": {
        "id": "stone_relief",
        "trim_panel": True,
        "label": "Stone Relief",
        "locked_bg": True,
        "one_colour": True,
        "noun": "carved stone bas-relief",
        "short": "carved stone bas-relief",
        "persona": "a master stone carver who sculpts monumental friezes",
        "bg_style": "carved stone",
        "style_clause": (
            "STONE RELIEF: the vehicle carved in bas-relief straight into a single pale stone surface that fills "
            "the whole frame (not a framed panel, tablet or plaque), like a monument frieze — raised forms with crisp chiselled edges, soft weathering, natural stone texture and raking "
            "light that reveals the depth of the carving — sculpted, NOT a painting. The whole piece is the one "
            "stone tone; no paint or other colours. Keep the vehicle's real proportions and form clearly "
            "readable. NO carved inscription."
        ),
        "text_rule": "no readable text: no carved inscription, dates or lettering anywhere",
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
    "bicycle": "two_wheel", "boat": "boat", "aircraft": "air", "spacecraft": "air", "train": "rail",
}


# The style groups: one top-row picker pill each (in this order), one filter and one trend row, and a
# gold badge for rendering every look in the group. MUST mirror STYLE_GROUPS in frontend StylePicker.jsx.
STYLE_GROUPS = (
    {"id": "digital", "label": "Digital", "looks": ("pixel_art", "low_poly", "synthwave"),
     "badge": ("Digital Native", "Monitor")},
    {"id": "painted", "label": "Painted", "looks": ("watercolour", "oil_painting", "travel_poster", "graffiti"),
     "badge": ("Master Painter", "Paintbrush")},
    {"id": "drawn_inked", "label": "Drawn & Inked",
     "looks": ("pencil_sketch", "comic_ink", "sunday_funnies", "tattoo_flash"), "badge": ("Ink Master", "PenTool")},
    {"id": "print", "label": "Print", "looks": ("pop_art", "woodcut_print", "vintage_brochure"),
     "badge": ("Printmaker", "Printer")},
    {"id": "crafted", "label": "Crafted", "looks": ("papercraft", "stained_glass", "embroidered_patch"),
     "badge": ("Maker's Mark", "Hammer")},
    {"id": "toys_models", "label": "Toys & Models", "looks": ("claymation", "brick_build", "diecast_toy"),
     "badge": ("Toy Box", "ToyBrick")},
    {"id": "carved_etched", "label": "Carved & Etched", "looks": ("wood_burn", "scrimshaw", "stone_relief"),
     "badge": ("Master Carver", "Pickaxe")},
    {"id": "technical", "label": "Technical",
     "looks": ("blueprint", "technical_cutaway", "exploded_view", "xray_view", "patent_drawing"),
     "badge": ("Technical Virtuoso", "Gem", "Render artwork in all five Technical looks.")},
    {"id": "custom", "label": "Custom", "looks": ("custom",), "badge": None},
)
GROUPS_BY_ID = {g["id"]: g for g in STYLE_GROUPS}
for _g in STYLE_GROUPS:
    for _sid in _g["looks"]:
        STYLES[_sid]["group"] = _g["id"]
assert all("group" in st for st in STYLES.values()), "every style needs a group"


# Fixed surround for patch looks (Embroidered Patch): the chosen background fills the patch, never this.
PATCH_SURROUND = {"swatch": "#2F4A6B", "label": "Denim",
                  "clause": "an even woven denim-blue twill fabric (around #2F4A6B)"}


def group_of(style_id):
    """The group id a style id belongs to (unknown ids fall back to pixel art's group)."""
    return STYLES[normalize_style_id(style_id)]["group"]


def expand_style_filter(ids):
    """Filter ids -> style ids: a group id stands for all of its looks."""
    out = []
    for x in ids:
        out += list(GROUPS_BY_ID[x]["looks"]) if x in GROUPS_BY_ID else [x]
    return list(dict.fromkeys(out))


TECHNICAL_IDS = GROUPS_BY_ID["technical"]["looks"]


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
    "tattoo_flash": {"swatch": "#EADBB8", "label": "Aged paper",
                     "clause": "aged, slightly yellowed paper (around #EADBB8) with a faint even grain that fills the ENTIRE square image edge to edge (full-bleed: no border, frame, card, inset panel, vignette or margin)"},
    "sunday_funnies": {"swatch": "#EFE3C2", "label": "Newsprint",
                       "clause": "yellowed newsprint (around #EFE3C2) with a faint, even halftone dot texture"},
    "woodcut_print": {"swatch": "#F4F0E6", "label": "Off-white paper",
                      "clause": "plain off-white printmaking paper (around #F4F0E6) with a faint even fibre texture"},
    "claymation": {"swatch": "#F3D9DE", "label": "Pastel set",
                   "clause": "a soft pastel stop-motion set (blush pink, around #F3D9DE) — a smooth, seamless clay-textured backdrop with soft studio light"},
    "brick_build": {"swatch": "#D9DBDE", "label": "Light grey studio",
                    "clause": "a seamless light-grey photo studio sweep (around #D9DBDE) with soft, even lighting"},
    "diecast_toy": {"swatch": "#FFFFFF", "label": "White studio",
                    "clause": "a seamless clean-white photo studio sweep (#FFFFFF) with soft, even lighting"},
    "vintage_brochure": {"swatch": "#F3E6CC", "label": "Cream page",
                         "clause": "a warm cream printed brochure page (around #F3E6CC) with a faint, even paper texture"},
    "travel_poster": {"swatch": "#F29E5C", "label": "Sunset sky",
                      "clause": "a smooth vintage-poster sunset sky gradient, from warm orange (around #F29E5C) low down to soft dusky pink and violet above"},
    "graffiti": {"swatch": "#A4553F", "label": "Brick wall",
                 "clause": "a flat-on painted brick wall (around #A4553F) with even mortar lines and faint spray-paint haze"},
    "stained_glass": {"swatch": "#14161F", "label": "Dark backdrop",
                      "clause": "a deep, near-black backdrop (around #14161F) so the glowing glass stands out"},
    "wood_burn": {"swatch": "#D8B98C", "label": "Wood",
                  "clause": "a smooth pale wooden board (around #D8B98C) with natural, even wood grain that fills the ENTIRE square image edge to edge (full-bleed: no border, frame, card, inset panel, vignette or margin)"},
    "scrimshaw": {"swatch": "#EEE6D3", "label": "Bone-white",
                  "clause": "a smooth bone-white surface (around #EEE6D3) with a faint, even polished grain that fills the ENTIRE square image edge to edge (full-bleed: no border, frame, card, inset panel, vignette or margin)"},
    "stone_relief": {"swatch": "#C9C3B6", "label": "Stone",
                     "clause": "the same pale carved stone (around #C9C3B6), a flat background plane of the relief panel with natural, even stone texture that fills the ENTIRE square image edge to edge (full-bleed: no border, frame, card, inset panel, vignette or margin)"},
    "embroidered_patch": {"swatch": "#F1E6CF", "label": "Cream twill",
                          "clause": "a smooth, even cream twill (around #F1E6CF) in fine satin-stitch"},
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
