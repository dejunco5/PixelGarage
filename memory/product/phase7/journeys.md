# Phase 7 journeys

- JRN-65 — steps: as admin open Admin → System after the backend has run at least one health probe. — expected: "Usage limits" card lists OpenAI moderation (requests/tokens windows with % used + reset), Resend, Database storage, Object storage; last-updated within ~6 min.
- JRN-66 — steps: plant / simulate an OpenAI reading with a long-window token limit at 85% used. — expected: yellow "Approaching limit" warning naming OpenAI, 85%, reset time.
- JRN-67 — steps: simulate ≥95% used, or a recorded OpenAI 429 within the last hour. — expected: red "Limit reached" warning with the billing fix hint.
- JRN-68 — steps: simulate a per-minute window at 99% used (reset < 1h) with no 429. — expected: no warning (short windows ignored); still listed in the card.
- JRN-69 — steps: simulate Resend monthly usage at 82% of RESEND_MONTHLY_LIMIT. — expected: yellow warning for Resend.
- JRN-70 — steps: after a warning, simulate usage back to 10%. — expected: warning disappears on refresh.
- JRN-71 — steps: as member, call the admin usage endpoint. — expected: 403; members never see the card.
- JRN-72 — steps: regression: existing Admin → System sections (ops alert banner, storage gauge, integrations, events, scan usage, email queue) still render; heartbeat still sends DOWN/recovered alerts.
