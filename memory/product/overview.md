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
| F-5 | Remove obsolete legacy private-note migration (fresh DBs) | All | 3 |
| F-6 | Visible fixes: render from Community, focus links, signed-out specs, route return, encyclopedia link, specs/spotlight retry, spotlight refresh | Member, Visitor, Admin | 3 |
| F-7 | Accuracy & fairness: "estimated" spec labels, honest appeal status, admin delete recomputes owner's badges | Member, Admin | 3 |
| F-8 | Keyboard & screen-reader fixes (focus trap, Escape layering, keyboard hold-confirm) | Member, Admin | 4 |
| F-9 | Speed & rare cases (indexes, spotlight race, slow stats/leaderboards) | All | 4 |
| F-10 | Housekeeping (docs for new deployment, remove preview QA data, full backend test run) | Owner | 4 |
| F-11 | Bug fixes: trim requirements.txt; news keeps serving during rebuild without Redis | Owner, All | 5 |
| F-12 | Seed data so data-starved skipped tests run | Owner | 5 |
| F-13 | Spotlight preloading on hover / focus / touch-down | Member, Visitor | 5 |
| F-14 | Cookie banner never covers buttons before consent | Visitor | 6 |
| F-15 | Old synchronous scan tests moved to the background-job flow | Owner | 6 |
| F-16 | Usage-limit warnings (OpenAI, Resend, DB, object storage) in Admin → System | Owner/Admin | 7 |
| F-17 | Spotting streak counter + both streaks in the Home hero + shared reminder | Member | 8 |
| F-18 | Combined Monday "Weekly health update" email (health + add-ons) | Owner | 9 |
| F-19 | Unified info pages (vehicle/route/event): one panel/drawer shell, shared order and styles, no content removed | Member, Visitor, Admin | 10 |
| F-20 | Info page gaps: event hearts, correct "Driven in" link, Encyclopedia in Garage + model's Community vehicles, event sign-up nudge, event visibility in Manage | Member, Visitor | 11 |
| F-21 | Top upcoming events row in Discover + "Most hearted" events sort | Member, Visitor | 12 |
| F-22 | Similar vehicles on encyclopedia pages (AI body style on new entries) | Member, Visitor | 12 |
| F-23 | Host recaps (note + up to 4 photos) with one notification to interested members | Host, Member | 12 |
| F-24 | Design pass Step 1: vehicle/route/event cards + encyclopedia pages/cards congruent with info pages (critical subset, same display & order, nothing removed) | Member, Visitor | 13 |
| F-25 | Rule change: nothing removed without owner approval; list duplicated info for approval | Owner | 14 |
| F-26 | Persistent preview demo data covering all features, one-step cleanup | Owner | 14 |
| F-27 | Place name saved at spot time and shown on vehicle cards | Member, Visitor | 14 |
| F-28 | "#N trending" pill on Community route cards | Member, Visitor | 14 |
| F-29 | Design pass Step 2: Discover reorganised into separate sections in an owner-set order | Member, Visitor | 15 |
| F-30 | Design system round 1: type scale, mono data voice, button shapes/sizes, icon set — every surface, enforced by a style guard | All | 16 |
| F-31 | Design system round 2: colour roles, real tertiary per theme, theme-aware warning/success, rarity pills with per-level icons + outline | All | 17 |
| F-32 | Design system round 3: kicker labels, mono stat numbers, celebration accent | All | 18 |
| F-33 | Scalability Round A: heart_count, route geo start, filter indexes, single-run job leases, global geo limiter | All | 19 |
| F-34 | Scalability Round B: precomputed stats, direct uploads, map viewport + clustering, one-time migrations, Redis rate limits, TTLs/timeouts | All | 21 |
| F-35 | Wording consistency pass (Capture/Scan, Daily quests, Driven, artwork, event, verbs, Title Case headings) | All | 20 |
| F-36 | 14 new art looks, 9 style groups on the picker, per-look + per-group badges, group-aware filters/trends | Member | 22 |
| F-37 | Progress bar on each gold style-group badge | Member | 23 |
| F-38 | Style weeks every 3rd week in the Weekly Challenge, rotating all 27 looks | Member | 23 |
| F-39 | Standard 50 XP for contributing to any weekly challenge | Member | 23 |
| F-40 | Landmarks data test: Wikidata worldwide candidates in 11 categories, summary for the owner | Owner | 24 |
| F-41 | Core landmarks: map pins, info pages, cards, Landmarks tab, filters/sorts, GPS check-in, check-in photos, hearts, comments; Commons photos with credit, placeholder fallback | Member, Visitor | 25 |
| F-42 | Member "Suggest a landmark", duplicate check, admin review queue, approval notifications | Member, Admin | 26 |
| F-43 | Landmark rewards: passport, badges, XP, Explorers leaderboard, challenge goals, "Spotted at" links | Member | 27 |
| F-44 | Landmark refinements: library in Encyclopedia, Community check-ins feed, Wikipedia About + Lore-style facts, admin hide/restore, Hall of Fame inclusion, filters/sorts/search | Member, Admin | 28 |

## Phases
- Phase 1 → fix the three open review items → F-1, F-2, F-3. [requirement](phase1/requirement.md) · [journeys](phase1/journeys.md)
- Phase 2 → comment cleanup for routes, events, event photos → F-4. [requirement](phase2/requirement.md) · [journeys](phase2/journeys.md)
- Phase 3 → legacy-note removal, visible fixes, accuracy & fairness → F-5, F-6, F-7. [requirement](phase3/requirement.md) · [journeys](phase3/journeys.md)
- Phase 4 → keyboard/screen-reader, speed & rare cases, housekeeping → F-8, F-9, F-10. [requirement](phase4/requirement.md) · [journeys](phase4/journeys.md)
- Phase 5 → two bug fixes, fill skipped tests, spotlight preloading → F-11, F-12, F-13. [requirement](phase5/requirement.md) · [journeys](phase5/journeys.md)
- Phase 6 → cookie banner overlap, scan test refresh → F-14, F-15. [requirement](phase6/requirement.md) · [journeys](phase6/journeys.md)
- Phase 7 → usage-limit warnings → F-16. [requirement](phase7/requirement.md) · [journeys](phase7/journeys.md)
- Phase 8 → spotting streak + hero streaks → F-17. [requirement](phase8/requirement.md) · [journeys](phase8/journeys.md)
- Phase 9 → combined weekly health update email → F-18. [requirement](phase9/requirement.md) · [journeys](phase9/journeys.md)
- Phase 10 → Round A unified info pages → F-19. [requirement](phase10/requirement.md) · [journeys](phase10/journeys.md)
- Phase 11 → Round B info page gaps and links → F-20. [requirement](phase11/requirement.md) · [journeys](phase11/journeys.md)
- Phase 12 → top events, similar vehicles/body style, host recaps → F-21, F-22, F-23. [requirement](phase12/requirement.md) · [journeys](phase12/journeys.md)
- Phase 13 → design pass Step 1 (cards + encyclopedia congruent with info pages) → F-24. [requirement](phase13/requirement.md) · [journeys](phase13/journeys.md)
- Phase 14 → approval rule + duplicate review, preview demo data, place on cards, trending on cards → F-25–F-28. [requirement](phase14/requirement.md) · [journeys](phase14/journeys.md)
- Phase 15 → Discover reorganisation → F-29. [requirement](phase15/requirement.md) · [journeys](phase15/journeys.md)
- Phase 16 → design system round 1 (foundations) → F-30. [requirement](phase16/requirement.md) · [journeys](phase16/journeys.md)
- Phase 17 → design system round 2 (colour roles) → F-31. [requirement](phase17/requirement.md) · [journeys](phase17/journeys.md)
- Phase 18 → design system round 3 (visual interest) → F-32. [requirement](phase18/requirement.md) · [journeys](phase18/journeys.md)
- Phase 19 → scalability Round A → F-33. [requirement](phase19/requirement.md) · [journeys](phase19/journeys.md)
- Phase 20 → wording consistency pass → F-35. [requirement](phase20/requirement.md) · [journeys](phase20/journeys.md)
- Phase 21 → scalability Round B (incl. map pin clustering, approved) → F-34. [requirement](phase21/requirement.md) · [journeys](phase21/journeys.md)
- Phase 22 → new art styles + style groups → F-36. [requirement](phase22/requirement.md) · [journeys](phase22/journeys.md)
- Phase 23 → group progress, style weeks, challenge XP → F-37, F-38, F-39. [requirement](phase23/requirement.md) · [journeys](phase23/journeys.md)
- Phase 24 → landmarks data test (summary only) → F-40. [requirement](phase24/requirement.md) · [journeys](phase24/journeys.md)
- Phase 25 → core landmarks → F-41. [requirement](phase25/requirement.md) · [journeys](phase25/journeys.md)
- Phase 26 → landmark suggestions + admin review → F-42. [requirement](phase26/requirement.md) · [journeys](phase26/journeys.md)
- Phase 27 → landmark rewards → F-43. [requirement](phase27/requirement.md) · [journeys](phase27/journeys.md)
- Phase 28 → landmark refinements → F-44. [requirement](phase28/requirement.md) · [journeys](phase28/journeys.md)

## UI/UX Rules
- Follow PRD standing rules (button style classes, edge-case policy: skip rare edge cases unless a real security risk, no new features beyond the ask).
- Web only; must work on phone widths (vehicle info is a bottom drawer ≤767px) and desktop.

## Integrations
None new.

## Edge Cases
- Back from an info page opened by a deep link (notification / `?focus=` link) closes it and stays on the feed.
- Inner layers (full-size image, report dialog, render screen) close one at a time with Back, same as Escape.

## Verification Level (owner decision 2026-12-15)
- LIGHT by default: small/copy/style fixes → builder runs only the tests touching changed code + lint + a quick browser look; no full suite, no inventories, no screenshot sets, no independent e2e_tester.
- Full suite + independent e2e_tester only at the end of a bigger round; content inventories only when page structure changes.
- Builder runs targeted tests only; the orchestrator runs the full backend suite once, and only after significant changes (new features, backend/data changes, shared components). Small copy/style/single-screen fixes: no full suite.
- Batch small requests into one round where possible.

## Do Not Suggest
- Already exists: new-member onboarding / first-scan guide (WelcomeTour, first-use tips, Gemini key guide, empty-state create buttons, guest demo tour). Owner confirmed 2026-12-14.
- Mobile app work of any kind: the product is web only (owner, 2026-12-18). /app/mobile exists but is out of scope; never suggest it.
- See PRD "DECLINED" list and EDGE-CASE POLICY (no rare edge cases, races or hardening suggestions unless a true security risk).

## Seed Data
Preview DB starts empty except the two test accounts in `/app/memory/test_credentials.md`. Builder/tester create vehicles, routes and comments as needed. Image upload storage is NOT configured in preview (pending owner keys).
