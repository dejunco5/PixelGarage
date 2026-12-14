# Phase 3 journeys

- JRN-26 — steps: restart backend; owner opens own vehicle, types a note, saves, reopens. — expected: no migration runs; editor editable at once (no "earlier note" message); note saved on the vehicle; no `vehicle_private_notes` collection in DB.
- JRN-27 — steps: owner opens their own photo-only vehicle from Community feed. — expected: Render artwork available; render saves and the artwork shows on the card.
- JRN-28 — steps: open `/feed?focus=<vehicleId>` (no comments param). — expected: that vehicle's info page opens; Back closes it.
- JRN-29 — steps: signed out, open a public vehicle that has cached specs/lore. — expected: specs and Garage Lore visible.
- JRN-30 — steps: from Community feed open a vehicle → open one of its routes → go back. Repeat from Discover and from Garage. — expected: returns to Community feed / Discover / Garage respectively.
- JRN-31 — steps: in Garage, open a vehicle that has an encyclopedia entry. — expected: Encyclopedia link visible and opens the entry.
- JRN-32 — steps: open a vehicle while the specs request hangs or fails. — expected: within ~30s "Couldn't load specs." + "Try again"; retry after restore shows specs.
- JRN-33 — steps: open a spotlight vehicle while its request fails. — expected: "Couldn't load this vehicle." + "Try again"; retry works.
- JRN-34 — steps: admin deletes a vehicle shown in a spotlight. — expected: it disappears from spotlights without page refresh.
- JRN-35 — steps: open specs where the AI estimated some values (or plant a spec set with estimated flags). — expected: estimated values show an "estimated" label on vehicle info and encyclopedia; known facts show none.
- JRN-36 — steps: submit a moderation appeal while the request fails. — expected: error shown; button stays available; not marked "sent". Success path still shows "sent".
- JRN-37 — steps: admin deletes member B's vehicle that earned B a badge/XP. — expected: B's XP/badges recomputed; admin's unchanged.
