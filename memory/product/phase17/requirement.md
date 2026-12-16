# Phase 17: Design system round 2. Colour roles

Version: phase-17 · See `../overview.md` F-31. This builds on Phase 16 (type scale, data font, buttons, pills, icon dictionary and `scripts/style_guard.py`).

## Goal
Give each colour one job, across every surface and all 34 themes (base light, dark, 16 named themes and the holiday themes), so that colour never means two different things. Coverage is the main requirement, the same as in Phase 16.

## Colour roles (confirmed with the user)
- **Primary:** things you can tap and the selected state. That means buttons, links, the selected pill or tab, the focus ring and the active nav item.
- **Secondary:** time and place. That means dates, place names and the details-line date accent. Secondary is no longer used for Settings headings or as a button colour (the `btn-secondary-cozy` uses move to primary or ghost).
- **Accent (tertiary):** celebration. That means streaks, XP, level, badges, "new", Hall of fame highlights, quest completion and confetti-type moments.
  - Every theme gets an accent that is clearly distinct from both its primary and its secondary.
  - About 15 themes currently copy one of the other two colours, and these must be fixed.
- **Warning / success / destructive:** new theme-aware tokens (`--warning`, `--success`), plus the existing `--destructive`. These replace the hard-coded amber, emerald, green, yellow, red and orange classes.
- **Rarity:** six fixed rarity colours, used only on rarity pills, badges and frames.
  - Rarity pills get an **outline** style: a tinted background, a coloured border and coloured text, with the per-level icon from Phase 16 and no gem.
  - They are never filled the way primary buttons are, so they can't read as buttons in any theme.
  - Legendary gold must not look like primary in the pitlane, noir or carnival themes.

## Functional requirements
- REQ-200 [always] CODE_ATLAS "Design system" and the PRD standing rules shall document the colour roles above.
- REQ-201 [always] Every theme shall define `--accent` with a hue at least 30° from both `--primary` and `--secondary` (interpreted), or, where hues must stay close, a lightness difference of at least 15%.
- REQ-202 [always] Every theme shall define `--warning` and `--success` (with `-foreground`).
- REQ-203 [always] Colours in `frontend/src` shall come from theme tokens or the rarity map. There shall be no hard-coded Tailwind palette classes (amber, emerald, yellow, green, red, orange, slate, sky, violet, rose and so on) and no hex values outside the theme definitions, the rarity map, map tiles and the allow-list.
- REQ-204 [always] Primary shall be used only for interactive and selected elements. Non-interactive text or decoration in primary shall move to foreground, secondary or accent according to its role.
- REQ-205 [always] Secondary shall be used only for time and place.
- REQ-206 [always] Accent shall be used for the celebration elements listed above, wherever they appear.
- REQ-207 [always] Rarity pills shall use the outline style in every theme.
- REQ-208 [always] Text on every token background shall meet WCAG AA contrast (4.5:1 for normal text, 3:1 for large text and icons) in every theme.
- REQ-209 [always] `scripts/style_guard.py` shall flag hard-coded palette classes and hex values, and shall flag `text-secondary` / `bg-secondary` / `text-accent` / `bg-accent` outside the allowed role uses, each with a short justified allow-list.
- REQ-210 [always] The builder shall extend `phase16/coverage.md` (or create `phase17/coverage.md`) with a colour pass for every surface, and a theme table of all 34 themes showing their primary, secondary, accent, warning and success values and their contrast results.
- REQ-211 [unwanted] If a colour change would remove or hide content, then the builder shall stop and ask.
- REQ-212 [always] Map pin colours (`--route-pin`, `--event-pin`) shall stay distinct from each other and from the vehicle pins in every theme.

## Quality requirements
```
Q-42  Tag: Consistency.Guard
      Scale: style-guard violations (incl. new colour rules)
      Meter: scripts/style_guard.py
      Must: 0
      Plan: 0
Q-43  Tag: Contrast.AA
      Scale: token text/background pairs below AA across 34 themes
      Meter: script computing contrast from theme CSS variables
      Must: 0
      Plan: 0
Q-44  Tag: Distinct.Accent
      Scale: themes whose accent fails REQ-201
      Meter: same script
      Must: 0
      Plan: 0
Q-45  Tag: Coverage.Surfaces
      Scale: surfaces not colour-reviewed
      Meter: coverage checklist
      Must: 0
      Plan: 0
Q-46  Tag: Content.Preservation
      Scale: missing items vs before (cards, info pages, Discover inventories)
      Meter: inventory scripts on demo data
      Must: 0
      Plan: 0
```
