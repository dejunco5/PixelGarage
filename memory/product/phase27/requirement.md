# Phase 27: Landmark rewards
Version: phase-27 · Web only. See ../overview.md (F-43). Builds on Phases 25 and 26 (landmarks, once-only check-ins/stamps, Garage Landmarks Passport, suggestions).

## Goal
Make collecting landmark stamps rewarding through XP, badges, themed collections, a profile Passport card, an Explorers leaderboard, landmark Weekly Challenge goals, and "Spotted at" links on vehicles and routes.

## Owner-approved scope (2026-12-19)
- XP: +25 per new stamp (once-only check-in), as a durable counter that survives recompute.
- Badges (names proposed by the builder; the owner approves names afterwards):
  - Category firsts: 11 bronze badges, one for the first stamp in each category.
  - Stamp milestones: 1, 10, 25, 50, 100 stamps.
  - Countries: 3, 10, 25 countries.
  - Globetrotter: stamps on all 6 inhabited continents.
  - Grand Tour (gold): stamps in all 11 categories.
- Collections, each with a gold badge and the standard "X of Y" progress bar:
  - F1 Calendar: the circuits of the current Formula One calendar.
  - Route 66: the Route 66 landmarks in the set.
  - Spaceports: the major orbital launch sites.
  - Members are verified against landmarks actually in the data. Any collection member missing from the data is listed for the owner, not invented.
- Profile Passport card: stamps · countries · continents counts plus the 3 latest stamps, on public and own profiles. Privacy rules apply.
- Explorers leaderboard: ranked by stamps, then countries, then a deterministic tie-break. Uses the existing leaderboard precompute job.
- Weekly Challenge: two landmark goals join the existing non-style goal rotation (e.g. "Landmark Week: 25 community check-ins"). Style weeks stay every 3rd week, and the standard 50 XP contribution reward applies.
- "Spotted at": a vehicle captured with an exact location within a landmark's check-in range shows "Spotted at <landmark>" (linking to the landmark) on its info page. A route shows up to 3 landmarks its path passed within range. Approximate/fuzzed locations never produce a link (interpreted, for privacy).

## Functional requirements
- REQ-331 [event] When a member gets a new stamp, the system shall add 25 XP exactly once per landmark.
- REQ-332 [event] When a member's first stamp in a category is recorded, the system shall award that category's bronze badge.
- REQ-333 [event] When a member's stamp count reaches 1, 10, 25, 50 or 100, the system shall award the matching milestone badge.
- REQ-334 [event] When a member's stamped countries reach 3, 10 or 25, the system shall award the matching country badge.
- REQ-335 [event] When a member has stamps on all 6 inhabited continents, the system shall award Globetrotter.
- REQ-336 [event] When a member has stamps in all 11 categories, the system shall award Grand Tour.
- REQ-337 [always] Each collection badge shall show "N of M" progress, and be awarded when all of its landmarks are stamped.
- REQ-338 [always] Landmark badges shall be sticky: never revoked, even if a landmark or check-in is later removed.
- REQ-339 [always] Profiles shall show a Passport card with the counts and the 3 latest stamps. A private member's card is visible only to them.
- REQ-340 [always] The Explorers leaderboard shall rank members by stamps, then countries, deterministically, and exclude private members as other leaderboards do.
- REQ-341 [always] The Weekly Challenge rotation shall include two landmark goals counting community check-ins that week, with existing goals keeping their order and style weeks unchanged.
- REQ-342 [always] A vehicle info page shall show "Spotted at <landmark>" when its exact location is within that landmark's range.
- REQ-343 [always] A route info page shall show up to 3 landmarks its path passed within range.
- REQ-344 [unwanted] If a vehicle or route uses an approximate location, then the system shall show no "Spotted at" link.
- REQ-345 [event] When a check-in is made at a member-suggested landmark approved in Phase 26, the system shall reward it exactly as for any other landmark.

## Quality requirements
Q-264  Tag: XP.Trust
       Scale: double-counted or lost stamp XP after recompute
       Meter: backend test
       Must: 0 · Plan: 0
Q-265  Tag: Leaderboard.Perf
       Scale: ms for the Explorers leaderboard request (warm, precomputed)
       Meter: script p95, 20 runs
       Must: 500 · Plan: 150
