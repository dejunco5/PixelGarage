# Phase 2 journeys (phase 1 journeys stay valid)

- JRN-17 — steps: member B comments on member A's route and hearts it; A deletes the route. — expected: route gone; 0 comments/hearts for it; B's notifications linking to it gone.
- JRN-18 — steps: admin deletes another member's route with a reported comment. — expected: comments removed; report archived.
- JRN-19 — steps: host deletes an event that has comments, a host update, and attendee photos with comments. — expected: event, photos, event comments and photo comments all gone with their hearts and alerts (incl. host-update alerts to Interested members).
- JRN-20 — steps: uploader (or host) deletes one attendee photo that has comments. — expected: that photo's comments gone; other photos' comments and event comments untouched.
- JRN-21 — steps: member uses Reset data while owning a route and an event that both have comments. — expected: those comments gone; comments on other members' items untouched.
- JRN-22 — steps: admin deletes a member who owns commented routes/events. — expected: comments on those items gone.
- JRN-23 — steps: plant comments pointing at a non-existent route, event and event photo; restart backend; restart again. — expected: all three orphans (and hearts) gone; second restart changes nothing.
- JRN-24 — steps: a route/event delete that fails (e.g. not owner → 403/404). — expected: its comments untouched.
- JRN-25 — steps: delete a route and an event with no comments. — expected: deletes succeed as before (regression); phase-1 vehicle cleanup still works.
