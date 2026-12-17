# Phase 24: Landmarks data test (Wikidata), summary only
Version: phase-24 · Backend script only. Nothing is visible to members, and no app UI changes. See ../overview.md (F-40).

## Goal
Find out whether Wikidata can supply a good worldwide starting set of landmarks across the 11 approved categories. Produce a plain-English summary for the owner, with real counts, quality and samples, plus a recommended notability cut-off for each category, before Phase 25 builds anything visible.

## Owner decisions (2026-12-18)
- Approach: a curated starting set plus member suggestions reviewed by an admin (suggestions come in Phase 26).
- Coverage: worldwide.
- Check-ins: must be within GPS range (Phase 25).
- Photos: Wikimedia Commons photos with a small credit line, falling back to a category placeholder.
- Phase 24 output: a summary only, with no admin review page.
- Categories (exact names, covering all 15 vehicle types):
  Race Tracks · Famous Roads & Passes · Car-Culture Spots · Historic Garages & Workshops · Transport Museums · Airports & Airfields · Marinas & Harbours · Heritage Railways & Stations · Space Centres & Launch Sites · Velodromes & Cycling Landmarks · Off-Road & Trail Parks
- Source: Wikidata (CC0). OpenStreetMap is not used, because of its attribution and share-alike licence.

## Functional requirements
- REQ-279 [always] The import script shall query Wikidata for candidates in each of the 11 categories, worldwide, keeping only items with coordinates.
- REQ-280 [always] The script shall record, for each candidate, the Wikidata id, name, category, coordinates, country, Wikipedia sitelink count, a Wikipedia link where one exists, and the Commons image filename where one exists.
- REQ-281 [always] The script shall write the candidates to a local staging file that members can't see and that isn't in the app database.
- REQ-282 [unwanted] If a Wikidata query times out or is rate-limited, then the script shall retry with back-off and record the category as incomplete in the summary.
- REQ-283 [always] The summary shall report the counts per category at notability cut-offs of any sitelink, 3+ sitelinks and 5+ sitelinks.
- REQ-284 [always] The summary shall report the top countries per category plus the continent spread.
- REQ-285 [always] The summary shall report the share of candidates with a Commons photo that has usable author and licence credit data, checked on a sample.
- REQ-286 [always] The summary shall report items appearing in more than one category, plus near-duplicates within 200 m.
- REQ-287 [always] The summary shall list 10 sample landmarks per category, with name, country and Wikipedia link.
- REQ-288 [always] The summary shall recommend a notability cut-off and an approximate starting-set size per category.
- REQ-289 [always] The summary shall flag categories with weak Wikidata coverage (likely Car-Culture Spots and Historic Garages & Workshops) and propose how to fill them, e.g. a hand-curated list or member suggestions.
- REQ-290 [always] The summary shall flag landmarks that aren't single points (Famous Roads & Passes, large airports and tracks) and propose a check-in range approach.
- REQ-291 [always] The script shall send identifying User-Agent headers and respect Wikidata's query limits.

## Quality requirements
Q-256  Tag: Data.Coverage
       Scale: categories with ≥ 50 worldwide candidates at the recommended cut-off
       Meter: summary counts
       Must: 8 of 11 (estimate) · Plan: 11 of 11
Q-257  Tag: Data.Quality
       Scale: % of sampled candidates the owner judges genuinely landmark-worthy
       Meter: human (owner reads the samples)
       Must: 80% · Plan: 95%
