# Phase 4 journeys

- JRN-38 — steps: keyboard only: Tab to a Community vehicle card, press Enter. — expected: info page opens with focus inside it.
- JRN-39 — steps: with info page open, press Tab repeatedly and Shift+Tab. — expected: focus cycles within the page, never reaches the feed behind.
- JRN-40 — steps: press Escape (or Back) to close. — expected: focus returns to the card that opened it.
- JRN-41 — steps: open Report from the info page, press Escape. — expected: only Report closes; info page stays open; second Escape closes the info page.
- JRN-42 — steps: as admin, keyboard-focus the hold-to-delete button on another member's vehicle; hold Space ~2s. Repeat releasing after 0.5s. — expected: full hold deletes; early release cancels.
- JRN-43 — steps: click spotlight A then quickly spotlight B (A's response delayed). — expected: B's vehicle shown, not A's.
- JRN-44 — steps: time /api/community/stats and /api/community/leaderboards 5x after warm-up. — expected: each ≤1.5s.
- JRN-45 — steps: as member.test open 60 cached vehicle info pages in 10 minutes. — expected: specs always load, no 429 / "Couldn't load specs.".
- JRN-46 — steps: open a vehicle with many routes. — expected: routes list loads as before (index in place; regression).
- JRN-47 — steps: check preview DB after housekeeping. — expected: no qa_seed / tscheck records; test accounts still sign in.
- JRN-48 — steps: run full backend test suite. — expected: passes, or every remaining failure reported with cause; no tests for removed features.
- JRN-49 — steps: read README/PRD/CODE_ATLAS. — expected: match the current deployment and keys; no "pending owner" preview keys; new-workspace publishing checklist present.
