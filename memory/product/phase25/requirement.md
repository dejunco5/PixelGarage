# Phase 25: Core landmarks
Version: phase-25 · Web only. See ../overview.md (F-41), plus phase24 for the data and the approved check-in ranges.

## Goal
Members and visitors can discover the curated worldwide landmarks on the map and in the Community feed, open a landmark info page, and (members) check in when they're physically within range, add a check-in photo, heart and comment. Landmarks behave like vehicles, routes and events and reuse their shared blocks.

## Owner decisions in force
- Data: import `backend/data/landmarks/final_set.jsonl` (Phase 24c result, about 6.5k). Categories (exact names, with the 24c rename): Race Tracks · Famous Roads & Passes · Car-Culture Spots · Historic Garages & Factories · Transport Museums · Airports & Airfields · Marinas & Harbours · Heritage Railways & Stations · Space Centres & Launch Sites · Velodromes & Cycling Landmarks · Off-Road & Trail Parks.
- Places the public can't visit are kept.
- Check-in: GPS only, and must be within the stored per-landmark range (radius plus GPS accuracy capped at 100 m; waypoint lines count at any waypoint). No unverified check-ins.
- Photos: the Wikimedia Commons image with a small credit line (author · licence, linked to the Commons file page); fall back to a per-category placeholder.
- Member suggestions (Phase 26) and rewards (Phase 27) are NOT in this phase.
- Follow the PRD §4 standing rules (design system, wording, security, scalability). Nominatim is never used for bulk work: landmark place names come from the data, not reverse geocoding.

## Functional requirements
- REQ-292 [always] The system shall load the approved landmark set with a one-time, idempotent import (`_ONE_TIME_MIGRATIONS` pattern) into its own collection, with a geo index.
- REQ-293 [always] The map shall show landmarks as a new layer, with a "Landmarks" toggle, clustered together with the other layers on the existing 64 px grid.
- REQ-294 [event] When a landmark pin is tapped, the map shall show the standard popup (image, name, category).
- REQ-295 [event] When a landmark is opened, the system shall show an info page using the shared InfoShell/InfoBlocks layout: media, people row (who's checked in) with heart, name, category pill, place (city · country), an About line, check-in action, check-in photos, comments, and Share in Manage for admins only.
- REQ-296 [always] Where a landmark has no usable Commons photo, the system shall show its category placeholder.
- REQ-297 [always] Where a Commons photo is shown, the system shall show its credit line "Photo: <author> · <licence>" linking to the Commons file page.
- REQ-298 [always] The Community feed shall have a "Landmarks" tab with category filters plus sorts "Most loved", "Most visited", "Nearest" and "Newest check-ins".
- REQ-299 [event] When a signed-in member taps "Check in" within range, the system shall record the check-in and show "Checked in".
- REQ-300 [unwanted] If the member is out of range, then the system shall refuse with "You need to be at <name> to check in" and record nothing.
- REQ-301 [unwanted] If location permission is denied or unavailable, then the system shall explain that check-in needs location and record nothing.
- REQ-302 [unwanted] If the member has ever checked in at that landmark before, then the system shall refuse another check-in and show "Already in your passport".
- REQ-303 [always] A check-in shall be permanent and once-only per member per landmark, with no undo (interpreted: "that's it").
- REQ-304 [event] When a member adds a photo to their check-in, the system shall store it in object storage (no base64 in Mongo), moderated like event photos.
- REQ-305 [always] Members shall be able to heart and comment on landmarks using the existing reaction and comment systems, with heart_count stored.
- REQ-306 [always] The backend shall validate the check-in distance server-side and never trust a client "in range" claim.
- REQ-307 [unwanted] If a visitor isn't signed in, then the system shall show landmarks read-only with a sign-in prompt on Check in.
- REQ-308 [always] A private member's check-ins shall not reveal their identity to others (counted, not named), matching the existing privacy rules.
- REQ-309 [always] Each member's checked-in landmarks shall form their Passport, shown in a "Landmarks" tab in their Garage (Phase 27 adds the profile card, collections and rewards).
- REQ-310 [event] When a check-in succeeds, the system shall play a passport-stamp moment showing the landmark name, category icon and date, using the existing celebrate() rules (≤1.5 s, nonblocking, static under reduced motion).
- REQ-311 [always] The Garage Landmarks tab shall offer a "List" / "Passport" switch.
- REQ-312 [state] While the Passport view is shown, the system shall display the member's stamps as passport pages with a header "N stamps · N countries · N continents".
- REQ-313 [always] The Passport view shall offer a switch between grouping by country and grouping by category.
- REQ-314 [always] Each stamp shall show the landmark name, category icon and check-in date, varying ink colour and angle deterministically per landmark, using theme-aware colour roles (accent = celebration).

## Quality requirements
Q-258  Tag: Map.Performance
       Scale: ms for /map/view with all layers, including about 6.5k landmarks, at world zoom (warm)
       Meter: script, 20 runs, p95
       Must: 800 · Plan: 300
Q-259  Tag: Checkin.Trust
       Scale: out-of-range check-ins accepted
       Meter: backend test with spoofed coordinates
       Must: 0 · Plan: 0
Q-260  Tag: Media.Credit
       Scale: Commons photos shown without credit
       Meter: test across a sample of 50 landmarks
       Must: 0 · Plan: 0
Q-261  Tag: Device.Layout
       Scale: overlap/cut-off on the landmark card, info page and check-in at 390 and 1440
       Meter: browser screenshots
       Must: 0 · Plan: 0
