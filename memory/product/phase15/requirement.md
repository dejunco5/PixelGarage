# Phase 15: Design pass Step 2. Discover reorganisation

Version: phase-15 · See `../overview.md` F-29.

## Goal
Break up the single "Community Pulse" box on Discover (`FeedPage` `?view=discover`, `CommunityPanel.jsx`) into separate, logically grouped sections. Each one follows the "Top upcoming events" pattern: a standalone section with an icon and title heading. The order is set by the owner. No content is removed unless the owner approved it (PRD rule).

## Approved order (top → bottom)
1. **Leaderboards**: the seasonal holiday board first, while one is active, then the main tabbed leaderboards (Collectors, Explorers, Most Diverse, Brand Spotters, Questers, Badges). Both use one shared row style.
2. **This week's highlights**: Scenes of the Week, Most discussed this week, Most loved event photo.
3. **Trending this week**: Trending brand, New this week (count), Trending vibes, Trending traits, Popular art styles (bar chart).
4. **Coming up**: Top upcoming events (unchanged content).
5. **By the numbers**: one section with three sub-headings.
   - Vehicles: Most collected, Top type, Top colour, and the vehicle types breakdown with the rarest type highlighted.
   - Routes: Distance driven, Longest route, Places.
   - Community: Artworks, Drivers.
6. **Hall of fame**: Rarest finds and Most loved, each as a horizontal scrolling row of cards like events.

## Approved removal
- The "Rarest type: X · only N spotted" text line. The highlighted rarest-type chip stays.

## Functional requirements
- REQ-174 [always] Discover shall render the six sections in the order listed above.
- REQ-175 [always] Each section shall use the same heading style as "Top upcoming events" (an h2 with an icon). Sub-headings in "By the numbers" use one shared smaller style.
- REQ-176 [always] The "Community Pulse" wrapper box shall be gone, with every stat, chip, chart, tile and leaderboard it held still shown in its new section.
- REQ-177 [unwanted] If a section or sub-group has no data, then the system shall hide that section or sub-group, with no empty heading.
- REQ-178 [always] Rarest finds and Most loved shall be horizontal scroll rows using the shared card style from Phase 13.
- REQ-179 [always] The seasonal and main leaderboards shall share one row component, including one style of "You" row.
- REQ-180 [always] The system shall use the same chip style for vibes, traits and types (interpreted).
- REQ-181 [always] Spacing between sections shall be one consistent value.
- REQ-182 [always] Existing deep links (`?panel=rarest|loved|seasonal|leaderboards`, `?focusTile=`) shall still scroll to and highlight the right section or tile.
- REQ-183 [always] Every existing click (chips filter the feed, tiles open the vehicle, scene cards open the popout, event tiles open the event) shall still work.
- REQ-184 [always] The "Rarest type: X · only N spotted" line shall no longer appear, and the highlighted rarest-type chip shall remain.

## Quality requirements
```
Q-34  Tag: Content.Preservation
      Scale: Discover items present before but missing after (excluding the approved removal)
      Meter: before/after inventory of Discover on demo data, 1440 + 390
      Must: 0
      Plan: 0
Q-35  Tag: Layout.Responsive
      Scale: sideways page scroll, clipped headings or overlapping tiles at 320/390/768/1440
      Meter: browser check, signed in + out
      Must: 0
      Plan: 0
Q-36  Tag: Performance.Discover
      Scale: number of API requests on Discover load vs before
      Meter: browser network log
      Must: no more than before
      Plan: same
```
