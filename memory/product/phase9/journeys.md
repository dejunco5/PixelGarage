# Phase 9 journeys

- JRN-84 — steps: seed a week with no DOWN events; admin triggers the manual report send (preview, ADMIN_INBOX). — expected: one email "…weekly health: all healthy"; health section lists all 5 services "Healthy all week", usage levels, storage used; add-ons section follows unchanged.
- JRN-85 — steps: seed Redis DOWN 10:00 → recovered 10:45 and OpenAI DOWN twice (20 min, 1 h). — expected: Redis "1 outage, 45m", OpenAI "2 outages, 1h 20m"; subject "… 2 issues".
- JRN-86 — steps: seed Object storage DOWN with no recovery. — expected: "Down now (since <time>)" at the top.
- JRN-87 — steps: run the scheduler twice in the same ISO week (production mode). — expected: exactly one email.
- JRN-88 — steps: preview environment on Monday 09:00 UTC. — expected: no automatic email from preview.
- JRN-89 — steps: member calls the send-report endpoint. — expected: 403.
