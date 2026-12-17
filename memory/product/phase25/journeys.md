# Phase 25 journeys: core landmarks
superseded: []

- JRN-241 · steps: open the map, zoom out to world view · expected: landmark clusters appear mixed with the other layers; switching the Landmarks toggle off removes them.
- JRN-242 · steps: zoom into Silverstone and tap its pin · expected: the popup shows the photo, "Silverstone Circuit" and "Race Tracks"; opening it shows the info page over the map, and closing it restores the map view.
- JRN-243 · steps: open a landmark with a Commons photo · expected: a credit line "Photo: <author> · <licence>" links to the Commons page.
- JRN-244 · steps: open a landmark with no photo · expected: the category placeholder is shown and there's no credit line.
- JRN-245 · steps: Community → Landmarks → filter Space Centres & Launch Sites → sort Most visited · expected: only that category, ordered by check-in count.
- JRN-246 · steps: Sort Nearest with location allowed · expected: the closest landmarks come first, each with its distance.
- JRN-247 · steps: a member at Silverstone's coordinates taps Check in · expected: "Checked in"; Silverstone is added to their Passport; their avatar appears in the people row; the check-in count rises by 1.
- JRN-248 · steps: the same member opens Silverstone again, the same day or any later day · expected: the button shows "In your passport" and can't be tapped again; a direct repeat request is refused; the count is unchanged; there's no undo.
- JRN-249 · steps: a member 5 km away taps Check in · expected: "You need to be at Silverstone Circuit to check in"; nothing recorded.
- JRN-250 · steps: send a check-in request with coordinates far away but a client "in range" flag · expected: the server refuses it.
- JRN-251 · steps: check in at a waypoint of a heritage line other than its main point · expected: accepted.
- JRN-252 · steps: deny location permission, tap Check in · expected: an explanation that location is needed; nothing recorded.
- JRN-253 · steps: after checking in, add a photo · expected: the photo appears in the landmark's check-in photos, stored in object storage.
- JRN-254 · steps: heart and comment on a landmark · expected: the heart count rises; the comment shows; the landmark appears under Most loved.
- JRN-255 · steps: a signed-out visitor opens a landmark and taps Check in · expected: the details are visible; a sign-in prompt is shown.
- JRN-256 · steps: a private member checks in; another member views the landmark · expected: the count includes them; their name and avatar aren't shown.
- JRN-257 · steps: Garage → Landmarks tab · expected: every landmark the member has checked in at (their passport), newest first, with a count.
- JRN-258 · steps: view the card, info page and check-in at 390 and 1440 · expected: no overlap or cut-off; type, colours and buttons follow the design system.
- JRN-259 · steps: run the import twice · expected: the landmark count is unchanged (idempotent).
- JRN-260 · steps: check in successfully · expected: a passport stamp with the landmark name, category icon and today's date appears for at most 1.5 s, without blocking; under reduced motion it's a static stamp.
- JRN-261 · steps: Garage → Landmarks → switch to Passport · expected: stamp pages with the header "N stamps · N countries · N continents", grouped by country.
- JRN-262 · steps: in Passport, switch grouping to category · expected: the same stamps regrouped under category names; the counts are unchanged.
- JRN-263 · steps: view the Passport in two different themes · expected: stamps stay readable (theme contrast passes); each landmark keeps the same ink and angle across reloads.
- JRN-264 · steps: a member with no check-ins opens Passport · expected: an empty state inviting them to find a landmark on the map.
