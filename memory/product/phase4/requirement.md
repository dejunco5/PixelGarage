# Phase 4 — Keyboard & screen reader, speed & rare cases, housekeeping

phase-4. See `../overview.md` (F-8..F-10). Finding indices [#n] refer to `/app/.emergent/testing/reports/iteration_33/run-report.json`. Builds on phase 3 (legacy notes removed, so #21 is obsolete).

Goal: the vehicle page works fully by keyboard and screen reader, busy pages respond quickly, and the project docs and preview data match reality.

## Functional requirements
### F-8 Keyboard & screen reader
- REQ-46 [event] When the vehicle info page opens, the system shall move keyboard focus into it. [#7]
- REQ-47 [state] While the vehicle info page is open, the system shall keep Tab / Shift+Tab focus inside it. [#7]
- REQ-48 [event] When the vehicle info page closes, the system shall return focus to the element that opened it. [#7]
- REQ-49 [event] When Escape is pressed while the Report dialog is open on top of the vehicle info page, the system shall close only the Report dialog. [#16]
- REQ-50 [event] When a keyboard user holds Space or Enter on a hold-to-confirm button, the system shall confirm the same as a pointer hold; releasing early shall cancel. [#17]

### F-9 Speed & rare cases
- REQ-51 [always] The system shall look up a vehicle's routes with an index covering owner, vehicle and driven date. [#13]
- REQ-52 [unwanted] If spotlight selections overlap, then the system shall show only the most recently chosen vehicle. [#15]
- REQ-53 [always] The system shall serve Community stats and leaderboards from a short-lived cache, refreshed in the background. (interpreted)
- REQ-54 [event] When cached vehicle specs are served, the system shall not count the request toward the AI rate cap. (bug from phase-3 test)

### F-10 Housekeeping
- REQ-55 [always] README, PRD and CODE_ATLAS shall describe the current setup: production published from this workspace to artgarage.app on a fresh Atlas `ArtGarage` database (2026-12-14), preview and production sharing R2 / Redis / Resend / OpenAI credentials (R2 folder and Redis keys namespaced per environment), no pending preview keys, and the "publishing from a new workspace" checklist.
- REQ-56 [event] When housekeeping runs, the system shall remove preview QA data (`qa_seed: true`, `tscheck-*` records and their comments/hearts/notifications) while keeping the two test accounts in `/app/memory/test_credentials.md`.
- REQ-57 [always] The full backend test suite shall run in preview; stale tests for removed features (Paddle, legacy notes, demo account) shall be deleted and genuine failures fixed or reported.

## Quality requirements
```
Q-9  Tag: Speed.Community
     Scale: seconds for /api/community/stats and /api/community/leaderboards (warm)
     Meter: 5 timed requests each in preview after warm-up
     Must: ≤ 1.5
     Plan: ≤ 0.5
Q-10 Tag: Specs.RateCap
     Scale: 429s from opening 60 cached vehicle info pages in 10 minutes
     Meter: scripted API loop as member.test
     Must: 0
     Plan: 0
Q-11 Tag: A11y.Keyboard
     Scale: vehicle-page actions not reachable or operable by keyboard alone
     Meter: manual keyboard walk-through (open, tab cycle, report+Escape, admin hold-delete, close)
     Must: 0
     Plan: 0
```
