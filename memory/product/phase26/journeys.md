# Phase 26 journeys: landmark suggestions
superseded: [] (Phase 25's "Share admin-only" now becomes "creator + admins" for suggested landmarks only)

- JRN-265 · steps: a level 3 member opens New → Suggest a landmark · expected: told that suggesting unlocks at level 5; no form.
- JRN-266 · steps: a level 5+ member fills in the name, category, pin and a reason, then submits · expected: "Thanks — an admin will review it"; it appears as Pending in Garage → Landmarks → Suggestions; not on the map or feed for other members.
- JRN-267 · steps: submit with a 10-character reason · expected: an error on the reason; nothing saved.
- JRN-268 · steps: place a pin within 300 m of Silverstone Circuit · expected: a possible-duplicate notice links to Silverstone; "It's a different place" continues.
- JRN-269 · steps: try a 4th pending suggestion · expected: refused with the limit message.
- JRN-270 · steps: an admin opens the review queue · expected: the pending suggestion with details, map, duplicates and suggester level; a non-admin calling the queue API gets 403.
- JRN-271 · steps: the admin edits the category and approves · expected: the landmark appears on the map and feed with "Suggested by <member>"; the suggester gets "Landmark approved!" and +50 XP once.
- JRN-272 · steps: the admin rejects another suggestion with "Already listed" · expected: the suggester's notification and Suggestions list show "Not approved · Already listed".
- JRN-273 · steps: the member withdraws a pending suggestion · expected: it's gone from their list and from the admin queue.
- JRN-274 · steps: a member checks in at the newly approved landmark within range · expected: works as in Phase 25 (stamp, passport, once only).
- JRN-275 · steps: the suggester opens the approved landmark · expected: Share is under Manage; other non-admin members don't see Share.
- JRN-276 · steps: view the suggest form, the admin queue and the suggestions list at 390 and 1440 · expected: no overlap or cut-off; design system followed.
