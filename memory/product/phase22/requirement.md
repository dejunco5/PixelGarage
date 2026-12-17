# Phase 22: New art styles + style groups
Version: phase-22 · Web only (React + FastAPI). Mobile app untouched. See ../overview.md (F-36).

## Goal
Add 14 new art looks and organise ALL looks into 9 top-row groups (the same pattern Technical uses today), with per-look and per-group badges, group-aware filters/trends, and individual look names on every label.

## Owner-confirmed catalogue (exact names)
| Group | Looks (existing, **new**) | Gold group badge |
|---|---|---|
| Digital | Pixel Art, Low-Poly 3D, Neon Synthwave | Digital Native |
| Painted | Watercolour, Oil Painting, **Travel Poster**, **Graffiti** | Master Painter |
| Drawn & Inked | Pencil Sketch, Comic Ink, **Sunday Funnies**, **Tattoo Flash** | Ink Master |
| Print | Pop Art, **Woodcut Print**, **Vintage Brochure** | Printmaker |
| Crafted | Papercraft, **Stained Glass**, **Embroidered Patch** | Maker's Mark |
| Toys & Models | **Claymation**, **Brick Build**, **Diecast Toy** | Toy Box |
| Carved & Etched | **Wood Burn**, **Scrimshaw**, **Stone Relief** | Master Carver |
| Technical | Blueprint, Technical Cutaway, Exploded View, X-Ray View, Patent Drawing (unchanged) | Technical Virtuoso (existing) |
| Custom | Custom (unchanged, single pill, no group badge) | — |

New per-look bronze badges: Tattoo Flash → Flash Sheet · Sunday Funnies → Funny Pages · Claymation → Clay Modeller · Woodcut Print → Block Printer · Wood Burn → Pyrographer · Scrimshaw → Old Salt · Stone Relief → Set in Stone · Brick Build → Brick by Brick · Vintage Brochure → Showroom Classic · Embroidered Patch → Club Patch · Travel Poster → Grand Tourer · Diecast Toy → Scale Model · Stained Glass → Glass Act · Graffiti → Street Artist.

Backgrounds (default = member can change; fixed = locked like Technical):
- Default: Tattoo Flash aged paper · Sunday Funnies newsprint · Woodcut Print off-white paper · Claymation soft pastel stop-motion set · Brick Build light grey studio · Diecast Toy white studio · Vintage Brochure warm cream page · Travel Poster sunset sky gradient · Graffiti brick wall · Stained Glass dark backdrop.
- Fixed: Wood Burn wood · Scrimshaw bone-white · Stone Relief stone · Embroidered Patch fabric.
- One-colour (ignore paint colour, like Patent Drawing line_art handling): Woodcut Print, Wood Burn, Scrimshaw, Stone Relief.

Prompt guidance: Brick Build = realistic photo of the vehicle built from plastic toy bricks — never name LEGO or any brand. Diecast Toy = collectable miniature car photo, no brand names. Scrimshaw = fine etched black lines on a bone-white surface (do not say ivory). Sunday Funnies = yellowed newsprint, halftone dots, faded colour (distinct from Comic Ink and Pop Art). Tattoo Flash = American-traditional flash: bold black outlines, flat red/green/yellow, banners/stars. Stone Relief = vehicle carved as a bas-relief in stone, monument/frieze. No readable text in any look.

## Functional requirements
- REQ-251 [always] The system shall offer exactly 9 group pills on the style picker's top row, in the order of the table above.
- REQ-252 [event] When a member taps a group pill, the system shall show that group's looks in a second row and select the group's first look.
- REQ-253 [unwanted] If a group has only one look (Custom), then the system shall select it directly without a second row.
- REQ-254 [always] The system shall render each of the 14 new looks with its own style prompt as described above.
- REQ-255 [event] When a new look is selected, the system shall preselect that look's default background listed above.
- REQ-256 [state] While Wood Burn, Scrimshaw, Stone Relief or Embroidered Patch is selected, the system shall disable the background picker.
- REQ-257 [unwanted] If a "surprise me" background is requested for a fixed-background look, then the system shall refuse it as it does for Technical.
- REQ-258 [state] While a one-colour look is selected, the system shall leave paint-colour wording out of the prompt.
- REQ-259 [always] The system shall show the individual look name (e.g. "Woodcut Print") on vehicle image pop-outs, info pages and cards, never the group name.
- REQ-260 [always] The Garage and Community Feed art-style filters shall list each group followed by its looks, with groups and looks that have no artwork hidden.
- REQ-261 [event] When a group filter is chosen, the system shall show artwork in all of that group's looks.
- REQ-262 [always] Discover's trending art styles shall count by group.
- REQ-263 [event] When a member first renders a new look, the system shall award that look's bronze badge.
- REQ-264 [event] When a member has rendered every look in a group, the system shall award that group's gold badge.
- REQ-265 [event] When the change ships, the system shall award group gold badges to members who already earned every per-look badge in a group (interpreted: derived from already-earned per-look badges).
- REQ-266 [always] Mixed Media, Style Explorer and Master of All Styles shall count distinct groups (3, 5 and all 9), with descriptions updated to say "style groups".
- REQ-267 [unwanted] If a member already holds a variety badge under the old rule, then the system shall keep it.
- REQ-268 [always] Existing artwork in existing looks shall keep its look, label and badges unchanged.

## Quality requirements
Q-251  Tag: Artwork.Quality
       Scale: new looks the owner judges recognisably in-style on first preview render
       Meter: human (owner renders each new look once with own Gemini key)
       Must: 11 of 14 · Plan: 14 of 14
Q-252  Tag: Picker.Usability
       Scale: top-row pills visible without horizontal scroll at 1440 / phone scroll allowed
       Meter: browser check at 390 and 1440
       Must: 9 pills, no overlap · Plan: same
Q-253  Tag: Badges.Trust
       Scale: previously earned badges lost after release
       Meter: backend test on seeded users
       Must: 0 · Plan: 0
