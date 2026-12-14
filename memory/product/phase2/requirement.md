# Phase 2 — Comment cleanup for routes, events and event photos

phase-2. See `../overview.md` (F-4). Builds on phase 1's `purge_vehicle_comments` / `purge_orphan_vehicle_comments` (services/comments.py).

Goal: no comment is ever left behind when the thing it belongs to is deleted, anywhere in the app.

## Functional requirements
- REQ-18 [event] When an owner or admin deletes a route, the system shall delete every comment on that route.
- REQ-19 [event] When a host or admin deletes an event, the system shall delete every comment on that event.
- REQ-20 [event] When an event is deleted, the system shall delete every comment on that event's attendee photos.
- REQ-21 [event] When an attendee photo is deleted (uploader, host or admin), the system shall delete every comment on that photo.
- REQ-22 [event] When a member uses Reset data or deletes their account, the system shall delete the comments on their routes, events and event photos.
- REQ-23 [event] When an admin deletes a member, the system shall delete the comments on that member's routes, events and event photos.
- REQ-24 [event] When comments are deleted by REQ-18..23, the system shall also delete their comment hearts.
- REQ-25 [event] When comments are deleted by REQ-18..23, the system shall remove notifications that link to those comments (comment, mention, host update, rollups).
- REQ-26 [event] When comments are deleted by REQ-18..23, the system shall archive open reports on those comments.
- REQ-27 [always] The system shall remove, once at startup, route, event and event-photo comments (and their hearts) whose route, event or photo no longer exists.
- REQ-28 [unwanted] If the route, event or photo delete fails, then the system shall keep its comments untouched.
- REQ-29 [always] The system shall keep comments on items that still exist untouched, including the member's own comments on other people's items unless account deletion already removes them. (interpreted)

## Quality requirements
```
Q-5  Tag: Data.Orphans
     Scale: comments in DB whose route / event / event photo does not exist
     Meter: Mongo count after each delete path + after restart
     Must: 0
     Plan: 0
Q-6  Tag: Data.Collateral
     Scale: comments wrongly removed from items that still exist
     Meter: control comments on other vehicles/routes/events, counted before vs after
     Must: 0
     Plan: 0
```
