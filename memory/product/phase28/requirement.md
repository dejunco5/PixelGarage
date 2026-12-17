# Phase 28: Landmark refinements (owner notes)
Version: phase-28 · Web only. See ../overview.md (F-44). Changes Phase 25–27 behaviour where stated.

## Owner decisions (2026-12-19)
1. The full landmark library moves to the **Encyclopedia**, as a Landmarks section alongside vehicles. The **Community Landmarks tab** becomes a feed of members' recent check-ins (member, landmark, date, any photo). The **Garage Landmarks tab** keeps the member's own check-ins (List / Passport). The map still shows every landmark.
2. **"Suggest a landmark"** appears ONLY in the New menu. Remove the Community link, and any other entry point the builder added.
3. Fix the landmark category pill squishing on narrow phones.
4. **About:** the first 2–3 sentences of the landmark's English Wikipedia article (fetched once during data preparation, not live), credited "From Wikipedia · CC BY-SA 4.0" with a "Read more on Wikipedia" link. Curated and suggested landmarks keep their reason text. Fall back to the current generated line when there's no article.
5. **More info:** a facts section built from Wikidata (e.g. opened year, track length, altitude, airport code, official website, heritage listing; whatever applies). It **mirrors the Encyclopedia's Garage Lore section** in structure and styling, reusing the same component or pattern. Facts only show when present.
6. **Admin hide/restore:** admins can hide a landmark and restore it later. Hidden landmarks disappear from the map, Encyclopedia, feeds, leaderboards' live listings, collections' progress denominators (interpreted: still counted if already stamped) and search. Members keep their stamp, stamp XP and badges. Their check-in appears in their Passport as "Removed landmark" (name kept, not linkable to non-admins). Restoring brings everything back.
7. **Hall of Fame:** Discover's "Most Loved" row includes landmarks alongside vehicles, routes and events.
8. **Filter, sort and search** (search by name in all three places):
   - Encyclopedia Landmarks: filter by category and country; sort Nearest, A–Z.
   - Community check-ins feed: filter by category and country; sort A–Z, Newest, Oldest, Nearest me, Most loved, Most visited.
   - Garage Landmarks: filter by country and category; sort Newest, Oldest, A–Z, Nearest me.

## Functional requirements
- REQ-346 [always] The Encyclopedia shall have a Landmarks section listing all visible landmarks, with cards that open the landmark info page.
- REQ-347 [always] The Community Landmarks tab shall list members' check-ins newest first by default, each showing the member (privacy rules apply), landmark, date and check-in photo if any.
- REQ-348 [always] "Suggest a landmark" shall appear only in the New menu.
- REQ-349 [always] The landmark category pill shall never squish or wrap mid-word at 320–390 px.
- REQ-350 [always] Landmarks with an English Wikipedia article shall show its 2–3 sentence summary in About, plus the credit line and "Read more on Wikipedia" link.
- REQ-351 [always] Landmarks shall show a More info facts section in the Garage Lore style when Wikidata facts exist, and none when they don't.
- REQ-352 [event] When an admin hides a landmark, the system shall remove it from every public listing, the map and search, without deleting check-ins, photos, comments or rewards.
- REQ-353 [state] While a landmark is hidden, members who checked in shall see it in their Passport as "Removed landmark" and keep their stamp, XP and badges.
- REQ-354 [event] When an admin restores a hidden landmark, the system shall bring it back everywhere unchanged.
- REQ-355 [unwanted] If a member tries to check in at a hidden landmark, then the system shall refuse.
- REQ-356 [always] Discover's Hall of Fame Most Loved shall rank landmarks together with vehicles, routes and events by hearts.
- REQ-357 [always] Each of the three places shall offer the specified filters, sorts and name search, combinable, server-side, using indexed queries.
- REQ-358 [always] Wikipedia and Wikidata text and facts shall be fetched in bulk only by the data-preparation script (never live, never Nominatim), and stored in the data.

## Quality requirements
Q-266  Tag: Content.Coverage
       Scale: % of landmarks with a Wikipedia summary
       Meter: data script stats
       Must: 60% · Plan: 85%
Q-267  Tag: Search.Perf
       Scale: ms p95 for a landmark name search with filters (warm)
       Meter: script, 20 runs
       Must: 500 · Plan: 150
