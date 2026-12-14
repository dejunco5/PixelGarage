# Phase 5 — Two bug fixes, fill skipped tests, spotlight preloading

phase-5. See `../overview.md` (F-11..F-13). Builds on the suite from the test-cleanup round (`scripts/run_backend_tests.sh`: 1121 passed, 22 skipped, 2 xfailed + e1_tests 20 passed).

Goal: clear the two app bugs the suite found, run the data-starved skipped tests, and make spotlight vehicles open instantly.

## Functional requirements
### F-11 Bug fixes
- REQ-58 [always] `backend/requirements.txt` shall list only packages the backend imports at runtime (or needs for the build/tests), with the 2026-12-06 removed packages (oauthlib, PyJWT, pandas, passlib, jq, httpx2, …) gone unless an import proves they are needed.
- REQ-59 [event] When an admin edits news sources, the system shall keep serving the previous news list until the rebuilt list is ready, with or without Redis.
- REQ-60 [always] The two APP BUG xfail markers shall be removed and those tests shall pass.

### F-12 Fill skipped tests
- REQ-61 [always] The test seed shall include public trending routes, vehicles with hearts ("loved"), encyclopedia entries and a demo-style garage, so tests that skip for missing data run and pass.
- REQ-62 [always] Skips that remain shall each have a one-line reason that is not "missing data". (interpreted)

### F-13 Spotlight preloading
- REQ-63 [event] When a member hovers over or keyboard-focuses a Community spotlight vehicle for 150 ms or more, the system shall load that vehicle's details in the background. (interpreted: 150 ms)
- REQ-64 [event] When a member on a touch screen presses a spotlight vehicle, the system shall start loading its details at touch-down.
- REQ-65 [event] When a member opens a spotlight vehicle whose details are already loaded, the system shall show the info page immediately, without a loading state.
- REQ-66 [always] The system shall load each spotlight vehicle's details at most once per page visit and keep at most 2 preload requests in flight. (interpreted)
- REQ-67 [unwanted] If a preload fails, then the system shall load normally on open, with the existing "Couldn't load this vehicle." + Try again behaviour.
- REQ-68 [always] Preloading shall not count toward any AI rate cap and shall not trigger AI calls.

## Quality requirements
```
Q-12 Tag: Spotlight.OpenTime
     Scale: ms from click to info page content visible, after ≥300 ms hover
     Meter: browser timing, desktop, 5 trials
     Must: ≤ 150
     Plan: ≤ 50
Q-13 Tag: Tests.Skips
     Scale: skipped tests whose reason is missing seed data
     Meter: full run of scripts/run_backend_tests.sh
     Must: 0
     Plan: 0
```
