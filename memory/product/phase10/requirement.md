# Phase 10 — Round A: unified info pages (presentation only)

phase-10. See `../overview.md` (F-19). Review evidence: `/app/test_reports/info_review/` screenshots; structure map in this phase's brief.

Goal: vehicle, route and event info pages share one shell, one section order and one set of building blocks, while keeping every piece of content they have today.

## Owner rules for this phase
- No existing content may be removed without the owner's approval. (Updated 2026-12-15; the original wording was "NO content removal".) Every element, field, button, state and message present today on any variant (type × Garage/Community × owner/other/guest/admin, desktop and phone) must still be present after; it may only be moved, regrouped or restyled.
- Desktop: all three open as a panel over the current page (today's vehicle style). Phone (≤767px): all three open as the same pull-up drawer.
- Follow "Style conventions" in CODE_ATLAS and the PRD button-style rules.

## Functional requirements
### Shell and navigation
- REQ-105 [always] Vehicle, route and event info shall render inside one shared info shell component: a centred panel over the page on desktop and the same pull-up drawer on phones.
- REQ-106 [event] When an info page opens from any card, list, map pin, spotlight, activity item, notification or link, the system shall open it in the shared shell over the current page.
- REQ-107 [always] Each info page shall keep a shareable link: `/routes/:id` and `/events/:id` keep working, and vehicles keep `?focus=<id>`; opening such a link directly shall show the shell over a sensible background page (Community for others' items, Garage for own vehicles, Routes/Events list otherwise). (interpreted)
- REQ-108 [always] The shell shall close by X, Escape, backdrop tap, swipe down (phone) and browser Back, with focus trap and focus return, reusing the existing useBackClose / openDialog / useFocusTrap behaviour for all three types.
- REQ-109 [event] When an info page opens another info page (e.g. a route from a vehicle, the vehicle from a route), the system shall replace the shell content and Back shall return to the previous info page. (interpreted)

### Shared layout (same order for all types)
- REQ-110 [always] Every info page shall use this order: 1 Media (artwork/photo, route map, event cover); 2 Title block (title, details line(s), pills); 3 Main actions row; 4 Content sections; 5 People row (creator credit + hearts where they exist today); 6 Comments; 7 Manage section.
- REQ-111 [always] Main actions per type: vehicle = Render artwork, Share artwork, Share photo, Scan photo (as today, owner); route = Map, Navigate, GPX, Share, Report moves to Manage; event = Interested, Add to calendar, Share.
- REQ-112 [always] Content sections per type, each with the same heading style (icon + sentence-case heading): vehicle = blurb + encyclopedia summary, Specs, Garage Lore, Traits, Routes, Notes; route = Vibes, Notes, Driven in; event = Details (when, your time, recurrence, location + address, link), Description, Photos, Check-in.
- REQ-113 [always] The People row shall show the creator the same way for all types ("Spotted by" / "Driven by" / "Hosted by" + avatar + name linking to their profile) and the existing hearts control where the type has one today.
- REQ-114 [always] The Manage section shall hold, per viewer: creator = visibility picker (where it exists today), Mark as owned (vehicle), Edit (event), Delete; other signed-in member = Report; admin non-creator = Report + Delete (admin). "View on map" and "Encyclopedia entry" shall sit in the Main actions or Details area consistently for all types that have them. (interpreted)
- REQ-115 [always] Title, details-line, pill, section-heading, spacing and button styles shall be identical across the three types (one pill component; one details-line style; "View on map" one style everywhere).
- REQ-116 [state] While the page is shown on a phone, the bottom tab bar shall not cover any info page content (fixes the event page overlap). 
- REQ-117 [always] Context differences stay: Garage owner sees editing tools (notes, traits, vibes, visibility, owned); Community viewers see the creator credit and Report; signed-out visitors see the existing sign-up nudges and locked states.

## Quality requirements
```
Q-21 Tag: Content.Preserved
     Scale: content elements present before but missing after, across all variants
     Meter: before/after element inventory per variant (testids + visible text) at 1440 and 390
     Must: 0
     Plan: 0
Q-22 Tag: Layout.Consistency
     Scale: style differences between types for title, details line, pills, section headings, close control
     Meter: screenshot + computed-style comparison
     Must: 0
     Plan: 0
```
