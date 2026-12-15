# Phase 12 — Top events, similar vehicles, host recaps

phase-12. See `../overview.md` (F-21..F-23). Builds on Phase 11 event hearts and the shared InfoShell/InfoBlocks.

Goal: popular meets are easy to find, encyclopedia pages suggest similar vehicles, and hosts can pin a recap after their event.

## Functional requirements
### F-21 Top events
- REQ-131 [always] Discover shall show a "Top upcoming events" row: up to 5 public events starting in the next 30 days, ordered by heart count (ties: sooner first), each opening the event in the shared shell; hidden when there are none.
- REQ-132 [event] When a member picks "Most hearted" in the Events list sort, the system shall order events by heart count, then start time.

### F-22 Similar vehicles
- REQ-133 [event] When the AI generates a new encyclopedia entry, the system shall also store its body style (one of a fixed list, e.g. coupe, sedan, hatchback, wagon, convertible, SUV, pickup, van, roadster, motorcycle style…) in the same AI call (no extra call). (interpreted)
- REQ-134 [always] An encyclopedia entry page shall show "Similar vehicles": up to 6 other entries ranked by same body style, same vehicle type, overlapping years and same make; entries without a body style fall back to type/years/make. Each opens its entry. (interpreted)
- REQ-135 [always] Existing entries without a body style shall get one the next time they are regenerated; no bulk AI backfill. (interpreted: app AI runs on members' own Gemini keys)

### F-23 Host recaps
- REQ-136 [state] While an event has ended, its host shall see "Add recap" in Manage: a note up to 280 characters and up to 4 favourite photos chosen from the event's attendee photos.
- REQ-137 [event] When the host saves a recap, the system shall moderate the note (existing moderation path), show the recap on the event info page and event card in place of the automatic recap, and let the host edit or remove it.
- REQ-138 [event] When a recap is first published, the system shall notify members who were interested in the event, once per event.
- REQ-139 [unwanted] If a chosen photo is later deleted, then the recap shall show the remaining photos.

## Quality requirements
```
Q-25 Tag: Recap.Notify
     Scale: recap notifications per interested member per event
     Meter: backend test (publish, edit, re-publish)
     Must: 1
     Plan: 1
```
