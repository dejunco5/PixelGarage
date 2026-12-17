# Phase 22 journeys: new art styles + groups
superseded: [] (Technical behaviour unchanged; earlier journeys asserting the old 10-pill picker or "all 11 art styles" wording are retired by JRN-209 and JRN-216)

- JRN-209 · steps: open the style picker when creating artwork · expected: top row shows 9 pills in order Digital, Painted, Drawn & Inked, Print, Crafted, Toys & Models, Carved & Etched, Technical, Custom.
- JRN-210 · steps: tap Toys & Models · expected: second row shows Claymation, Brick Build, Diecast Toy; Claymation is selected; background defaults to the soft pastel set.
- JRN-211 · steps: tap Carved & Etched, pick Scrimshaw · expected: background picker disabled; render request uses the bone-white backdrop; "surprise me" background returns an error.
- JRN-212 · steps: pick Tattoo Flash, then change the background · expected: aged paper is preselected and the member can change it.
- JRN-213 · steps: render a vehicle in Woodcut Print (fake AI in tests) · expected: prompt has no paint-colour wording; the artwork's pop-out label reads "Woodcut Print".
- JRN-214 · steps: render a first artwork in Graffiti · expected: "Street Artist" badge unlocked.
- JRN-215 · steps: render Wood Burn, Scrimshaw and Stone Relief · expected: three bronze badges plus gold "Master Carver".
- JRN-216 · steps: view the variety badges · expected: descriptions mention style groups; Master of All Styles needs all 9 groups; rendering Pixel Art and Low-Poly 3D counts as 1 group.
- JRN-217 · steps: a member who earned Master of All Styles under the old rule opens badges after release · expected: badge still earned.
- JRN-218 · steps: a member already holding Papercraft's badge plus seeded Stained Glass and Embroidered Patch badges loads badges · expected: Maker's Mark is awarded.
- JRN-219 · steps: Garage → art style filter → Print · expected: shows Pop Art, Woodcut Print and Vintage Brochure artwork; looks with no artwork hidden; the group count equals the sum of its looks.
- JRN-220 · steps: Community Feed → filter → single look Brick Build · expected: only Brick Build artwork.
- JRN-221 · steps: open Discover trending art styles · expected: entries are groups (e.g. "Painted"), not individual looks.
- JRN-222 · steps: open an existing Blueprint and Pixel Art artwork · expected: labels, backgrounds and badges unchanged.
- JRN-223 · steps: open the picker at 390 width · expected: all 9 pills reachable, nothing overlaps or is cut off mid-word.
