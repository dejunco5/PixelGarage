# Phase 1 journeys

- JRN-1 — steps: on Community feed, scroll down, tap a vehicle card, press browser/phone Back. — expected: info page closes; still on Community feed at about the same scroll position; URL is the feed.
- JRN-2 — steps: in Garage, tap a vehicle, press Back. — expected: info page closes; still on Garage, same tab.
- JRN-3 — steps: Community → Discover, tap a spotlight vehicle, press Back. — expected: info page closes; still on Discover.
- JRN-4 — steps: open a vehicle info page, close it with X (desktop) or swipe-down/backdrop (phone), then press Back once. — expected: browser goes to the page before the feed (no "dead" Back press that does nothing).
- JRN-5 — steps: open a vehicle info page, tap the image to open full size, press Back. — expected: only the full-size image closes; info page still open. Back again closes the info page.
- JRN-6 — steps: open a link like `/feed?focus=<vehicleId>&comments=1`, press Back. — expected: info page closes; Community feed shown (not a blank/previous site).
- JRN-7 — steps: at 390px phone width, repeat JRN-1. — expected: bottom drawer closes on Back; feed position kept.
- JRN-8 — steps: open a vehicle whose routes request fails (simulate network error). — expected: routes section shows "Couldn't load routes." and a "Try again" button; not an empty list.
- JRN-9 — steps: from JRN-8, restore network, tap "Try again". — expected: routes appear.
- JRN-10 — steps: as owner, open a vehicle with an older private note while the note request fails. — expected: notes section shows "Couldn't load your earlier note." + "Try again"; notes editor is read-only / Save disabled.
- JRN-11 — steps: from JRN-10, restore, tap "Try again". — expected: the older note text appears in the editor and can be saved.
- JRN-12 — steps: owner opens own vehicle with routes and note loading fine. — expected: no error messages; routes and note show as before (regression).
- JRN-13 — steps: member B comments on member A's vehicle and hearts the comment; A deletes the vehicle. — expected: vehicle gone; comments API for that vehicle returns none; DB has 0 comments/comment hearts for it; B's notifications/mentions linking to it gone.
- JRN-14 — steps: admin deletes another member's vehicle that has comments, one of which is reported. — expected: comments removed; report archived (not in active admin Reports).
- JRN-15 — steps: insert a comment pointing at a non-existent vehicle, restart backend. — expected: that orphan comment (and its hearts) is gone.
- JRN-16 — steps: delete a vehicle with no comments; also delete a route/event with comments. — expected: vehicle deletion succeeds normally; route/event behaviour unchanged from before.
