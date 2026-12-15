# Phase 11 journeys

- JRN-100 — steps: member B opens member A's event, taps the heart, taps again. — expected: count +1 then back; A gets one heart notification (rollup rules); A can't heart own event; event card shows the count.
- JRN-101 — steps: member B opens A's route, taps "Driven in" vehicle; Back. — expected: A's vehicle opens on top in Community view; Back returns to the route.
- JRN-102 — steps: A opens own route, taps "Driven in". — expected: own vehicle opens on top in Garage view (owner tools); Back returns to the route.
- JRN-103 — steps: route linked to a deleted or owner-only vehicle. — expected: "not available" state, no broken link.
- JRN-104 — steps: in Garage open a vehicle with an encyclopedia entry. — expected: "Encyclopedia entry" action visible and opens the entry.
- JRN-105 — steps: open an encyclopedia entry with public community vehicles of that model. — expected: "Spotted in the community" lists them; tapping one opens its info in the shell; "See all" opens the filtered feed. Entry with none: section shows a friendly empty line.
- JRN-106 — steps: signed out, open an event link. — expected: sign-up nudge like routes; content otherwise as before.
- JRN-107 — steps: host opens own event → Manage → changes visibility. — expected: saved immediately; other viewers' access follows the new visibility.
- JRN-108 — steps: keyboard: open Report on vehicle/route/event, press Escape. — expected: focus returns to the Report button.
- JRN-109 — steps: owner opens own vehicle in Garage. — expected: People row shows "Spotted by" + name + hearts.
- JRN-110 — steps: route main actions. — expected: button reads "View on map".
- JRN-111 — steps: inventory diff vs Phase 10 after; regression of Phase 10 shell checks. — expected: 0 missing; shell/back/drawer behaviour unchanged.
