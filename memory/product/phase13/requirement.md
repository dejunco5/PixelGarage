# Phase 13: Design pass Step 1. Cards and encyclopedia match the info pages

Version: phase-13

## Goal
Make the vehicle, route and event cards, the encyclopedia pages and the encyclopedia cards match the unified info pages from phases 10–12. They should use the same building blocks, the same way of displaying information and the same order, with cards showing a critical subset. This is design only. **No existing content may be removed without the owner's approval.** (Updated 2026-12-15; Phase 13 itself removed nothing.) A few card-only items get added to the info pages as well. See `../overview.md` F-24 and the PRD standing rules (share is creator-only and last, button classes, light verification).

## Decisions (confirmed with the user)
- Encyclopedia pages stay full routed pages, with shareable links and the back link. They are restyled to match the info pages and do not move into the panel/drawer.
- The card-only items (event "Live" and "Private" pills, and the vehicle type line such as "CAR · TOY · 1967") stay on cards. They are also added to the matching info pages.
- Garage cards keep their owner-only tags (Owned, Private, Scanned, Located/Approx), restyled to the shared pill style.

## Functional requirements
- REQ-140 [always] The system shall render every vehicle, route, event and encyclopedia card with the shared card building blocks: title, icon details line, pill style and credit/hearts footer. These are derived from InfoBlocks (interpreted).
- REQ-141 [always] The system shall order card content as media → title → details line(s) → pills → footer (credit, comments, hearts), mirroring the info-page order.
- REQ-142 [always] The system shall show on vehicle cards the make + model title, a details line "year · colour" ("Year unknown" fallback), a "Spotted (date) · place" line, and the rarity, Toy/Fictional and spotlight pills (interpreted).
- REQ-143 [always] The system shall keep on Community vehicle cards the "Spotted by" credit, the comment count and the hearts.
- REQ-144 [always] The system shall keep on Garage vehicle cards the Owned, Private, Scanned and Located/Approx tags in the shared pill style.
- REQ-145 [always] The system shall show the vehicle type line (type · kind · year) on vehicle info pages, as it appears on cards.
- REQ-146 [always] The system shall apply the same vehicle card style to the Similar vehicles cards and the "Spotted in the community" cards, as a compact subset with at least the thumbnail, make + model, and year (interpreted).
- REQ-147 [always] The system shall show on route cards a "Driven (date)" line and distance, duration, weather and trending as icon pills matching the route info page.
- REQ-148 [always] The system shall show the route's vehicle on route cards as a small "Driven in" line.
- REQ-149 [always] The system shall style the route card Map button like the info-page map button.
- REQ-150 [always] The system shall show on event cards the type as a pill, the date/time and location lines with icons, the Ended and interested pills, and a "Hosted by" footer.
- REQ-151 [always] The system shall show the "Live" and "Private" pills on event info pages whenever they apply, using the same rules as the cards.
- REQ-152 [always] The system shall style the Top events tiles as a lighter subset of the event card: cover, date, title and hearts (interpreted).
- REQ-153 [always] The system shall render encyclopedia entry and model pages with the info-page title size, icon details lines (years, generation, trim, body style), pills and section headings.
- REQ-154 [always] The system shall order encyclopedia entry sections as About (summary) → Specs → Garage Lore → Spotted in the community → Similar vehicles.
- REQ-155 [always] The system shall show encyclopedia Specs with the same spec cell look as vehicle info-page Specs, keeping the "estimated" tag.
- REQ-156 [always] The system shall render encyclopedia list cards in the shared card style, with Toy/Fictional shown as pills.
- REQ-157 [always] The system shall keep every piece of content that any card or encyclopedia page showed before this phase.
- REQ-158 [unwanted] If a field is missing (no year, no image, no location, no body style), then the system shall show the existing fallback ("Year unknown", the type-icon placeholder) or omit just that line, with no layout gaps.
- REQ-159 [always] The system shall keep every card's existing click target and action (open vehicle shell, open route/event shell, Interested toggle, Map, encyclopedia link).

## Quality requirements
```
Q-26  Tag: Content.Preservation
      Scale: count of text/fields present before but missing after, per card type and encyclopedia page
      Meter: before/after content inventory script on seeded data
      Must: 0
      Plan: 0
Q-27  Tag: Layout.Responsive
      Scale: cards/pages with overflow, clipped text or overlapping pills at 320/390/768/1440px
      Meter: browser check, seeded data, signed in + signed out
      Must: 0
      Plan: 0
Q-28  Tag: Visual.Consistency
      Scale: distinct pill/title/details styles used for the same field across cards, info pages and encyclopedia
      Meter: code review + screenshots side by side
      Must: 1 style per field type
      Plan: 1
Q-29  Tag: Performance.Lists
      Scale: ms to render Community feed / Garage with 50 cards vs before
      Meter: browser timing, 3 runs
      Must: ≤ +15% vs before (estimate)
      Plan: no measurable change
```
