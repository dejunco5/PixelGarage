# Phase 24 journeys (data test)
superseded: []

- JRN-234 · steps: run the import script · expected: a staging file exists with candidates for all 11 categories; each row has an id, name, category, coordinates and country.
- JRN-235 · steps: open the summary · expected: a table of counts per category at the three cut-offs (any, 3+ and 5+ sitelinks).
- JRN-236 · steps: read the samples · expected: 10 named examples per category, each with a working Wikipedia link.
- JRN-237 · steps: read the photo section · expected: the percentage with a usable photo and credit, per category.
- JRN-238 · steps: read the recommendations · expected: a cut-off and starting size per category, the weak categories with a proposed fill plan, and a check-in range proposal for roads and large sites.
- JRN-239 · steps: query the app database and the member UI · expected: no landmark data anywhere; nothing visible to members.
- JRN-240 · steps: simulate a timed-out category query · expected: the script retries, then marks the category incomplete in the summary instead of crashing.
