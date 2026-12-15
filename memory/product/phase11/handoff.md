# Phase 11 — Round B handoff

## Status (2026-12-15): REQ-118..130 built and verified (preview, web only)

| REQ | What | Where |
|---|---|---|
| 118–120 | Event hearts. Same reactions model, no self-heart, rolled-up notification linking to `/events/:id`; hearts deleted with the event. | `services/reactions.py`, `routes/community.py` `/community/react`, `services/notifications.py` `notify_reaction`, `routes/events.py` (list/detail attach `reactions`/`my_reaction`), `EventDetail.jsx` People row, `EventCard.jsx` `event-heart-count-{id}` |
| 121 | "Driven in" opens the vehicle on top of the route (Community view for others, Garage view for own); Back returns to the route. | `context/VehicleDrawerContext.jsx` (+ `VehicleDrawerHost` in `App.js`), `RouteDetailContent.jsx`, `CommunityVehicleInfo`/`VehicleInfoOverlay` `stacked` |
| 122 | Private or deleted vehicle shows a "not available" card. | `routes/trips.py` `_hide_private_vehicle` sets `vehicle_unavailable`; card `route-vehicle-unavailable` |
| 123 | Garage "Encyclopedia entry" action. | `GET /garage/{id}` adds `has_encyclopedia` + hearts; the overlay also counts an entry written while open |
| 124 | "Spotted in the community" on entry pages: up to 12 newest public vehicles, year range on version pages, "See all" → `/feed?q=`. | `GET /api/encyclopedia/community`, `components/SpottedInCommunity.jsx`, `EncyclopediaModelPage`/`EncyclopediaDetailPage` |
| 125 | Signed-out event sign-up nudge. | `EventDetail.jsx` `event-detail-nudge` |
| 126 | Host visibility picker in event Manage; saves immediately. | `EventDetail.jsx` `event-manage-visibility`, shared `EVENT_VISIBILITY_HINTS` |
| 127 | Report closes → focus back on its Report button. | `FocusLayer.jsx` (no unmount override), `ReportDialog.jsx` |
| 128 | Owner's own vehicle shows the "Spotted by" credit. | `VehicleInfoOverlay.jsx` |
| 129 | Route action reads "View on map". | `RouteDetailContent.jsx` |
| 130 | Leftover `tscheck-member-*` preview users purged. | `scripts/purge_tscheck_members.py`: 11 users deleted (0 vehicles/routes/events) |

## Verification
- **Inventory** vs the Phase 10 after-inventory: 0 missing across 14 variants × 2 widths. One rename is allowed: "Map" → "View on map". See `test_reports/info_unify/phase11/`.
- **Browser checks** (scripts in `scripts/info_review/`):
  - `p11_checks.py` 36/36 (JRN-100..110 at 1440 + 390). Its 2 console 404s come from JRN-103's deliberately deleted vehicle.
  - `p11_encyclopedia_empty.py`: empty state OK.
  - `shell_checks` 29/29, `part2_checks` 42/42, `map_close_check` 0 errors.
- **Screenshots:** `test_reports/info_unify/after_phase11/`.
- **Backend tests:** `tests/test_phase11_info_links.py` (5 tests). For the full suite, e2e and lint results, see the CHANGELOG / final report.

## Open / for the owner
- The 11 `tscheck-admin-*@example.com` preview users were deleted as well (`scripts/purge_tscheck_admins.py`); they owned 0 vehicles, routes and events.
- Frontend e2e: 15/15 passed after the encyclopedia mock answered the community request (`e2e/encyclopedia.spec.js`).
- JRN-105's empty state was checked with a temporary entry; the seed has no make/model without community vehicles.
