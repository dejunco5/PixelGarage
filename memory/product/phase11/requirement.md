# Phase 11 — Round B: info page gaps and links

phase-11. See `../overview.md` (F-20). Builds on Phase 10 (shared InfoShell + InfoBlocks: Media → Title → Main actions → Content → People row → Comments → Manage).

Goal: fill the agreed gaps so all three info types offer the same core interactions, and links between vehicles, routes and the encyclopedia always land on the right page.

## Functional requirements
### Event hearts
- REQ-118 [event] When a signed-in member taps the heart on an event's People row, the system shall add or remove their heart and update the count immediately, the same way vehicle and route hearts work.
- REQ-119 [always] Event heart counts shall show on event cards and the event info page; hosts cannot heart their own event (same no-self-reaction rule as vehicles/routes).
- REQ-120 [event] When a member hearts someone's event, the system shall notify the host using the existing heart-notification rollup rules.

### Route "Driven in"
- REQ-121 [event] When a viewer taps the "Driven in" vehicle on a route, the system shall open that vehicle's info on top of the route in the shared shell (Community view if the vehicle isn't theirs, Garage view if it is); Back returns to the route.
- REQ-122 [unwanted] If the linked vehicle is private to its owner or deleted, then the system shall show the vehicle card as not available instead of a broken link. (interpreted)

### Encyclopedia
- REQ-123 [state] While a Garage vehicle has an encyclopedia entry, the vehicle info shall show the "Encyclopedia entry" action (fix `has_encyclopedia` reaching the overlay from Garage).
- REQ-124 [always] An encyclopedia entry page shall show a "Spotted in the community" section listing public community vehicles of that make/model (and year range where the entry has one), each opening its vehicle info in the shared shell, replacing the text-search link. (interpreted: up to 12, newest first, with a "See all" link to the filtered feed)

### Events for visitors and hosts
- REQ-125 [state] While a visitor is signed out, the event info page shall show the same sign-up nudge style routes use.
- REQ-126 [always] The event host's Manage section shall show the event's visibility picker using the same component and options as the event form; changing it saves immediately. (interpreted)

### Phase 10 follow-ups
- REQ-127 [event] When the Report dialog closes on any info page, the system shall return keyboard focus to the Report button that opened it.
- REQ-128 [always] The owner's own vehicle People row shall show the "Spotted by" credit like routes and events do for their creators.
- REQ-129 [always] The route main action that opens the map shall be labelled "View on map", matching vehicles and events.
- REQ-130 [event] When housekeeping runs, the 22 leftover `tscheck-member-*@example.com` preview users and their data shall be removed.

## Quality requirements
```
Q-23 Tag: Links.Correct
     Scale: info-page links (Driven in, Encyclopedia, community vehicles) that land on the wrong page or a dead end
     Meter: browser check across owner/other/guest at 1440 and 390
     Must: 0
     Plan: 0
Q-24 Tag: Content.Preserved
     Scale: content elements missing vs the Phase 10 after-inventory
     Meter: inventory.py diff
     Must: 0
     Plan: 0
```
