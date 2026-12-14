# Requirements: Art Garage (maintenance round, Dec 2026)

Full product definition lives in `/app/memory/PRD.md` (current-state) and `/app/README.md`. This overview covers only the work rounds run by the orchestrator in this job.

## Core Value
Car spotters photograph vehicles, collect AI artwork of them and share them with a community. This round makes the shared vehicle info page behave predictably.

## Personas & Roles
- Member (signed in): opens vehicle info pages from Garage / Community / spotlights; owns vehicles; comments.
- Visitor (another member or guest): reads a vehicle's info page read-only.
- Admin: can delete any vehicle.

## Features
| id | feature | persona | phase |
|---|---|---|---|
| F-1 | Phone/browser Back closes the vehicle info page and leaves the member on the page they came from | Member, Visitor | 1 |
| F-2 | "Try again" when a vehicle's routes or older private note fail to load (instead of showing nothing) | Member (owner for note) | 1 |
| F-3 | Deleting a vehicle (owner or admin) removes its comments and related comment data; existing leftovers cleaned once | Member, Admin | 1 |
| F-4 | Deleting a route, event or event photo (any path incl. Reset data, account/admin delete) removes its comments and related data; leftovers cleaned once | Member, Host, Admin | 2 |

## Phases
- Phase 1 → fix the three open review items → F-1, F-2, F-3. [requirement](phase1/requirement.md) · [journeys](phase1/journeys.md)
- Phase 2 → comment cleanup for routes, events, event photos → F-4. [requirement](phase2/requirement.md) · [journeys](phase2/journeys.md)

## UI/UX Rules
- Follow PRD standing rules (button style classes, edge-case policy: skip rare edge cases unless a real security risk, no new features beyond the ask).
- Web only; must work on phone widths (vehicle info is a bottom drawer ≤767px) and desktop.

## Integrations
None new.

## Edge Cases
- Back from an info page opened by a deep link (notification / `?focus=` link) closes it and stays on the feed.
- Inner layers (full-size image, report dialog, render screen) close one at a time with Back, same as Escape.

## Seed Data
Preview DB starts empty except the two test accounts in `/app/memory/test_credentials.md`. Builder/tester create vehicles, routes and comments as needed. Image upload storage is NOT configured in preview (pending owner keys).
