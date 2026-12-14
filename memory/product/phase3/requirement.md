# Phase 3 — Remove legacy-note migration, visible fixes, accuracy & fairness

phase-3. See `../overview.md` (F-5..F-7). Source: open findings from `/app/.emergent/testing/reports/iteration_33/run-report.json` (indices noted as [#n]).

Goal: drop the obsolete private-note migration and fix every remaining issue a member would notice or that treats them unfairly.

Context: production (artgarage.app) and preview both started on a fresh database 2026-12-14; no legacy private vehicle notes exist anywhere.

## Functional requirements
### F-5 Remove legacy private-note migration [#0 #1 #2 #10 #11 #14 #20 #21]
- REQ-30 [always] The system shall not run the one-time private-vehicle-note migration at startup.
- REQ-31 [always] The system shall not look up, store or delete separate legacy private vehicle notes; vehicle notes shall live only on the vehicle record.
- REQ-32 [always] The notes editor shall open editable immediately, without a legacy-note loading, failed or retry state. (Supersedes phase-1 REQ-9..11.)
- REQ-33 [event] When the backend starts, the system shall drop the empty `vehicle_private_notes` collection and its indexes if present. (interpreted)

### F-6 Visible fixes
- REQ-34 [event] When an owner opens their own photo-only vehicle from Community, the system shall let them render artwork the same as from Garage. [#3]
- REQ-35 [event] When a member opens a `/feed?focus=<vehicleId>` link without `comments=1`, the system shall open that vehicle's info page (comments not auto-scrolled). [#6]
- REQ-36 [state] While a visitor is signed out, the vehicle info page shall show cached vehicle specs and Garage Lore when they exist. [#18]
- REQ-37 [event] When a member opens a route from a vehicle info page and then goes back, the system shall return them to the page the info page was opened from (Community feed, Discover or Garage). [#19]
- REQ-38 [state] While a Garage vehicle has an encyclopedia entry, the vehicle info page shall show the Encyclopedia link. [#29]
- REQ-39 [unwanted] If the vehicle specs lookup takes longer than 30 seconds or fails, then the system shall stop waiting and show "Couldn't load specs." with a "Try again" button. [#26] (interpreted: 30s)
- REQ-40 [unwanted] If a Community spotlight vehicle fails to load, then the system shall show "Couldn't load this vehicle." with a "Try again" button instead of closing silently. [#23]
- REQ-41 [event] When an admin deletes a vehicle from its info page, the system shall remove it from the Community spotlights immediately. [#30]

### F-7 Accuracy & fairness
- REQ-42 [always] The system shall mark each AI-estimated spec value as estimated, separately from known facts. [#25]
- REQ-43 [state] While a spec value is estimated, the vehicle info page and encyclopedia shall show an "estimated" label next to it.
- REQ-44 [unwanted] If a moderation appeal fails to send, then the system shall show an error and keep the appeal button available, not "sent". [#24]
- REQ-45 [event] When an admin deletes another member's vehicle, the system shall recompute XP and badges for the vehicle's owner, not the admin. [#27]

## Quality requirements
```
Q-7  Tag: Specs.Wait
     Scale: seconds a member waits before specs show or an error with retry appears
     Meter: browser test with a hung/failed specs request
     Must: ≤ 35
     Plan: ≤ 30
Q-8  Tag: Specs.Honesty
     Scale: estimated spec values shown without an "estimated" label
     Meter: inspect 3 generated spec sets where the model estimated values
     Must: 0
     Plan: 0
```
