# Phase 5 journeys

- JRN-50 — steps: fresh install from `backend/requirements.txt`; start backend; run the suite. — expected: backend boots, suite green; removed packages absent; dependency test (formerly xfail) passes.
- JRN-51 — steps: without Redis, load News; admin edits a news source; load News again during rebuild. — expected: previous articles still show (not empty); new list appears once rebuilt.
- JRN-52 — steps: run `scripts/run_backend_tests.sh`. — expected: 0 failed, 0 errors, 0 xfail; no skip with a missing-data reason; each remaining skip has a stated reason.
- JRN-53 — steps: desktop, hover a spotlight vehicle ~300 ms, then click. — expected: info page opens with content at once (no spinner); one detail request was made during hover.
- JRN-54 — steps: keyboard Tab to a spotlight vehicle, wait, press Enter. — expected: opens instantly like JRN-53.
- JRN-55 — steps: 390px phone, tap a spotlight vehicle. — expected: request starts on touch-down; page opens quickly.
- JRN-56 — steps: hover the same spotlight several times; sweep the mouse quickly across all spotlights. — expected: each vehicle requested at most once; ≤2 requests in flight; brief passes (<150 ms) trigger nothing.
- JRN-57 — steps: make the preload fail, then click the vehicle. — expected: normal load on open; on failure "Couldn't load this vehicle." + Try again.
- JRN-58 — steps: regression: spotlight quick-switch (A then B) still shows B; admin delete still removes tile; Back closes info page. — expected: unchanged.
