# Phase 1 — Vehicle info page: Back, retry, comment cleanup

phase-1. See `../overview.md` (F-1..F-3).

Goal: the vehicle info page closes with Back, never silently shows nothing when a load fails, and deleted vehicles leave no comments behind.

## Functional requirements
- REQ-1 [event] When a member opens a vehicle info page from Garage, Community feed or a Community spotlight, the system shall add one browser history entry for it.
- REQ-2 [event] When the member presses the phone or browser Back button while the vehicle info page is open, the system shall close the info page.
- REQ-3 [event] When the info page closes via Back, the system shall leave the member on the same page (Garage / Community) at the same scroll position.
- REQ-4 [unwanted] If the member closes the info page with X, Escape, swipe-down or backdrop tap, then the system shall remove the info page's history entry so a later Back does not need an extra press. (interpreted)
- REQ-5 [event] When a full-size image, report dialog or render screen is open on top of the info page and Back is pressed, the system shall close only that top layer. (interpreted)
- REQ-6 [unwanted] If the info page was opened from a deep link (notification or shared `?focus=` link), then the system shall close it on Back and keep the member on the feed. (interpreted)
- REQ-7 [unwanted] If a vehicle's routes fail to load, then the system shall show "Couldn't load routes." with a "Try again" button in the routes section.
- REQ-8 [event] When the member taps "Try again" for routes, the system shall re-request the routes and show them on success.
- REQ-9 [unwanted] If the owner's older private note fails to load, then the system shall show "Couldn't load your earlier note." with a "Try again" button in the notes section.
- REQ-10 [state] While the older note has failed to load, the system shall keep the notes editor read-only, so a save cannot overwrite the unseen note. (interpreted)
- REQ-11 [event] When the owner taps "Try again" for the note, the system shall re-request it and show it in the editor on success.
- REQ-12 [event] When an owner or admin deletes a vehicle, the system shall delete every comment on that vehicle.
- REQ-13 [event] When a vehicle's comments are deleted, the system shall also delete their comment hearts. (interpreted)
- REQ-14 [event] When a vehicle's comments are deleted, the system shall remove notifications that link to those comments (comment, mention). (interpreted)
- REQ-15 [event] When a vehicle's comments are deleted, the system shall archive open reports on those comments. (interpreted)
- REQ-16 [always] The system shall remove, once at startup, comments (and their hearts) whose vehicle no longer exists. (interpreted)
- REQ-17 [unwanted] If vehicle deletion fails, then the system shall keep the vehicle's comments untouched.

## Quality requirements
```
Q-1  Tag: Navigation.Back
     Scale: Back presses needed to close an open info page
     Meter: browser test, desktop + 390px phone, 3 trials each entry point
     Must: 1
     Plan: 1
Q-2  Tag: Navigation.Position
     Scale: px difference in scroll position before open vs after Back
     Meter: browser test, Community feed scrolled ≥1000px
     Must: ≤ 150
     Plan: ≤ 20
Q-3  Tag: Data.Orphans
     Scale: comments in DB whose vehicle id has no car_record
     Meter: Mongo count after delete + after restart
     Must: 0
     Plan: 0
Q-4  Tag: Data.LostNote
     Scale: notes overwritten after a failed older-note load
     Meter: forced failure + save attempt
     Must: 0
     Plan: 0
```
