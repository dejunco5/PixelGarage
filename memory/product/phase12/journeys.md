# Phase 12 journeys

- JRN-112 — steps: seed 7 public upcoming events with different heart counts (one beyond 30 days, one private); open Discover. — expected: "Top upcoming events" shows the top 5 within 30 days by hearts, excludes private/far ones; tap opens the shell.
- JRN-113 — steps: Events list → sort "Most hearted". — expected: ordered by hearts, then start time.
- JRN-114 — steps: open an encyclopedia entry with body style coupe, plus seeded entries (coupe same era, same make other model, unrelated). — expected: "Similar vehicles" lists related ones in rank order, not the unrelated; tap opens entry.
- JRN-115 — steps: entry without body style. — expected: similar list still shows by type/years/make.
- JRN-116 — steps: parser test: AI response with body_style. — expected: stored on the entry; invalid value ignored.
- JRN-117 — steps: host opens ended event → Manage → Add recap: note + 2 photos → save. — expected: recap shows on info page and card instead of automatic recap; interested members get one notification.
- JRN-118 — steps: host edits recap, then removes it. — expected: edit updates without new notification; remove restores the automatic recap.
- JRN-119 — steps: non-host / upcoming event. — expected: no "Add recap".
- JRN-120 — steps: delete one recap photo. — expected: recap shows the rest.
