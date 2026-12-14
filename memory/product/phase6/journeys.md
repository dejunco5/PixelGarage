# Phase 6 journeys

- JRN-59 — steps: fresh visitor (no consent), open Community, make a spotlight vehicle fail to load. — expected: "Couldn't load this vehicle." card and its Try again / Close are fully visible and clickable above the banner.
- JRN-60 — steps: fresh visitor, scroll to the bottom of Home, Community feed and an encyclopedia page at 1440px and 390px. — expected: last content and buttons sit above the banner, none hidden underneath.
- JRN-61 — steps: fresh visitor opens a vehicle info page (desktop modal, phone drawer). — expected: the page sits above the banner; all its buttons usable; closing returns to the page with the banner still showing.
- JRN-62 — steps: Tab through the page before consent. — expected: banner Accept/Decline reachable and work by keyboard.
- JRN-63 — steps: click Accept (and separately Decline). — expected: banner and its reserved space disappear; layout returns to normal; choice remembered on reload.
- JRN-64 — steps: run `scripts/run_backend_tests.sh`. — expected: 0 failed, 0 skipped; the 3 scan tests pass through the background-job flow; the register-name moderation test runs for real (flagged name refused with no account created, clean name accepted).
