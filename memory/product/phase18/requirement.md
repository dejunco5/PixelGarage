# Phase 18: Design system round 3. Visual interest

Version: phase-18 · See `../overview.md` F-32. This round builds on Phase 16 (type scale, data font, buttons, pills, icons) and Phase 17 (colour roles), and uses the same coverage approach.

## Decisions (confirmed with the user)
- **Brand exception:** the two-tone vehicle title (model in primary) and "Garage" in the wordmark keep primary as approved brand styling. Record this exception in the PRD, CODE_ATLAS and the style guard allow-list.
- **Kicker labels:** add a small data-font label above every section heading on every surface, e.g. "This week" over "Highlights". Use normal case or small caps, following the Phase 16 rules. The kicker is a short context word, not a copy of the heading.
- **Dashboard stat boxes:** every stat box gets a large data-font number with a small label under it, in one shared component. This covers Discover By the numbers and Trending, Profile, Home hero, Admin and any others.
- **Celebration moments:** play a short burst in the accent colour when a badge is earned, a level goes up, a streak is extended or a quest is completed.
  - If the app already has a celebration or confetti mechanism, reuse it.
  - Skip the burst when reduced motion is set.
  - Keep it short and never block input.
- **Section accents:** put a thin accent rule or a small icon tile beside every section heading, in one shared style. Use the dictionary icon for the section's concept.
- No content may be removed without the owner's approval.

## Functional requirements
- REQ-213 [always] The shared `SectionHeading` shall render the kicker (optional), the heading and the section accent. Every section heading in `frontend/src` shall use it.
- REQ-214 [always] Every section heading shall have a kicker. Kicker wording shall come from one list, kept in CODE_ATLAS (interpreted).
- REQ-215 [always] The shared `StatBox` component shall render every stat box, with a large data-font value and a small label. It shall support an optional icon, an optional link and an empty state.
- REQ-216 [event] When a badge is earned, a level increases, a streak is extended or a quest is completed, the system shall show a celebration burst in the theme's accent colour for no more than 1.5s.
- REQ-217 [state] While the device prefers reduced motion, the system shall show the celebration as a static highlight with no animation.
- REQ-218 [unwanted] If several celebrations trigger at once, then the system shall show one combined burst.
- REQ-219 [always] The style guard shall flag section headings and stat boxes that don't use the shared components. Its allow-list shall be justified.
- REQ-220 [always] coverage.md shall record a round 3 pass for every surface.
- REQ-221 [always] Kickers and accents shall stay legible and inside AA contrast in all 34 themes (`theme_contrast.py`).

## Quality requirements
```
Q-47  Tag: Consistency.Guard     Must: 0 style-guard violations
Q-48  Tag: Coverage.Surfaces     Must: 0 surfaces without round-3 pass
Q-49  Tag: Content.Preservation  Must: 0 missing vs before (inventories)
Q-50  Tag: Layout.Responsive     Must: 0 overflow/clipping at 320/390/768/1440
Q-51  Tag: Motion.Budget         Scale: celebration duration; Must ≤ 1.5s; 0 animation under reduced motion
Q-52  Tag: Contrast.AA           Must: 0 theme_contrast failures
```
