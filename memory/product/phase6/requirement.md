# Phase 6 — Cookie banner overlap, scan test refresh

phase-6. See `../overview.md` (F-14, F-15).

Goal: the cookie banner never blocks a button, and every skipped backend test runs again.

## Functional requirements
### F-14 Cookie banner
- REQ-69 [state] While the cookie banner is showing, the system shall add bottom space to the page equal to the banner's height, so no page content or button sits underneath it.
- REQ-70 [state] While a dialog, drawer or full-screen layer (vehicle info, spotlight error card, Report, render screen, confirm) is open, the system shall show that layer above the cookie banner. (interpreted)
- REQ-71 [event] When the visitor accepts or declines cookies, the system shall remove the banner and its reserved space.
- REQ-72 [always] The cookie banner shall stay fully usable (Accept/Decline reachable by mouse, touch and keyboard) on every page.

### F-15 Scan test refresh
- REQ-73 [always] The 3 skipped scan tests written for synchronous `/recognize` shall use the background-job flow (start job → poll `/recognize/status/{job_id}` → result) with FAKE_AI and the committed fixture photo, and pass.
- REQ-74 [event] When `/api/auth/register` receives a display name the moderation stand-in flags, the system shall refuse it with the structured moderation error and create no account; a clean name registers normally. (Replaces the empty skipped `test_register_name_unsafe` in `tests/test_iter47_moderation_inline_contract.py`; the isolated runner's loose sign-up limits make it runnable.)
- REQ-75 [always] The full suite shall run with 0 skipped tests.

## Quality requirements
```
Q-14 Tag: Banner.Overlap
     Scale: interactive elements covered by the cookie banner before consent
     Meter: browser check on Home, Community (incl. spotlight error card), Garage, vehicle info, at 1440px and 390px
     Must: 0
     Plan: 0
```
