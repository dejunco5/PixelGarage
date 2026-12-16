# Phase 16: Design system round 1. Foundations

Version: phase-16 · See `../overview.md` F-30. Rounds 2 (colour) and 3 (visual interest) follow as phases 17 and 18.

## Goal
Give every surface of the app one type scale, one "data" font voice, one button system and one icon set, so that no second design review is needed. **Coverage is the main requirement.** The work must reach every page, dialog, drawer, toast, empty or error state, admin tab, settings panel, share page, onboarding/tour step and email template. It must be checked across themes. A style guard script then keeps it that way.

## Decisions (confirmed with the user)
- **Buttons:**
  - Rounded-rectangle buttons are for actions.
  - Fully round pills are only for toggles, filters and tabs.
  - Display pills (rarity, status, kind) stay round but are not styled as tappable.
  - The two duplicate pill styles merge into one.
  - There are three button sizes (sm, md, lg) and one icon-only button size per context.
- **Fonts:**
  - Fredoka is for titles and buttons, and Nunito is for body text.
  - The mono font (Share Tech Mono) becomes the **data voice** for all numbers and stats (stat values, counts, XP, level, streaks, ranks, distance and time, spec values, years), small kicker labels and status/rarity pill text (normal case).
  - Details lines and dates stay in Nunito.
  - Replace the system `font-mono` with the same mono font. Rename the misnamed `font-vt323` utility to a truthful name (for example `font-data`).
- **Type scale:** there are 7 named steps: page title, section heading, sub-heading, card title, body, detail/pill, fine print. Every one-off `text-[Npx]` maps onto a step. All section headings use the Discover heading style.
- **Icons:**
  - One icon per concept.
  - Sparkles is used only for artwork and AI.
  - Each rarity level gets its own distinct icon. **No extra gem icon** is added to rarity pills.
  - Icons come in two sizes, small (inline in lines and pills) and regular (in buttons and headings), with one stroke width.
  - The icon list is written into the design rules.
- Colour changes are **out of scope** for this round (round 2), apart from what the button and pill unification needs.
- No existing content is removed without the owner's approval. This round restyles; it does not remove.

## Functional requirements
- REQ-185 [always] The design rules (CODE_ATLAS "Design system" section and PRD standing rules) shall define the type scale, font roles, button system, pill system and icon dictionary.
- REQ-186 [always] The app shall define the type scale as named tokens (Tailwind theme or utility classes) and use only those tokens for text sizes in `frontend/src` (interpreted).
- REQ-187 [always] Every numeric stat or count shown to users shall use the data font. That covers Discover, Profiles, leaderboards, Home hero, streaks, XP/level, badges, quests, admin stats, specs values, route distance/time and the encyclopedia years in titles (interpreted).
- REQ-188 [always] Kicker labels and status/rarity pill text shall use the data font in normal case.
- REQ-189 [always] Action buttons shall use the shared rounded-rectangle button classes at sm, md or lg size. No hand-rolled action button styles shall remain.
- REQ-190 [always] Toggles, filters and tabs shall use the single shared pill class with one selected style.
- REQ-191 [always] Display pills shall use the shared InfoPill/card pill and not show hover or press styles.
- REQ-192 [always] Each concept in the icon dictionary shall map to exactly one lucide icon across all surfaces. The concepts include at least: share, calendar/date, comments, filter, back, close, admin, heart, map/place, route, event, artwork/AI, settings, type, generation, trim, traits and colour.
- REQ-193 [always] Each rarity level (common, uncommon, rare, epic, legendary, mythic) shall have its own distinct icon on rarity pills.
- REQ-194 [always] Icons shall use only the two size tokens and one stroke width.
- REQ-195 [always] A style guard script (`scripts/style_guard.py` or a lint rule) shall fail when `frontend/src` contains any of the following, with an allow-list file for justified exceptions:
  - arbitrary `text-[Npx]` sizes
  - `font-mono` / `font-vt323`
  - non-dictionary icons for dictionary concepts
  - hand-rolled button radii on `<button>` elements
- REQ-196 [always] The style guard shall pass with 0 violations at the end of the phase. The allow-list shall be short and have a reason for each entry.
- REQ-197 [always] The builder shall produce a surface coverage checklist (`phase16/coverage.md`) listing every route, page, dialog, drawer, admin tab, settings panel, share page, tour step, empty/error state and email template, each marked as reviewed.
- REQ-198 [always] The builder shall check the surfaces at 390 and 1440px in the default light theme, the dark theme, and at least four named themes: one light (e.g. paper), one dark (e.g. noir), one high-contrast (e.g. gameboy or terminal) and one holiday.
- REQ-199 [unwanted] If a restyle would remove or hide any content, then the builder shall stop and list it for owner approval.

## Quality requirements
```
Q-37  Tag: Consistency.Guard
      Scale: style-guard violations in frontend/src
      Meter: scripts/style_guard.py
      Must: 0 (allow-list ≤ 15 entries, each justified)
      Plan: 0
Q-38  Tag: Coverage.Surfaces
      Scale: surfaces in coverage.md not reviewed
      Meter: coverage checklist
      Must: 0
      Plan: 0
Q-39  Tag: Content.Preservation
      Scale: text/fields missing after vs before on key pages
      Meter: existing inventory scripts (cards, info pages, Discover) on demo data
      Must: 0
      Plan: 0
Q-40  Tag: Layout.Responsive
      Scale: overflow, clipping or sideways scroll at 320/390/768/1440
      Meter: browser checks, signed in + out
      Must: 0
      Plan: 0
Q-41  Tag: Readability
      Scale: text below 11px rendered size, excluding fine-print badges
      Meter: browser computed-style sweep
      Must: 0
      Plan: 0
```
