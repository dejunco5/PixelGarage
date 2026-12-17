# Phase 21: Scalability Round B (medium and low priority)

Version: phase-21. See `../overview.md` F-34. This builds on Phase 19: heart_count, the route start point, the filter indexes, leases, the geo limiter, and deterministic tie-breaks.

## Decisions (confirmed with the user)
- Map pin clustering is approved.
- Members should notice nothing else, apart from things staying fast.

## Functional requirements
- REQ-239 [always] Leaderboards, community stats, style trends and standings shall be served from precomputed results, refreshed by a leased background job (or a cached SWR with a single refresher). They shall stay correct beyond 5,000 members, with no `.to_list(5000)` caps on the ranking input. Counts and rankings shall match a full recompute.
- REQ-240 [always] Photo and artwork uploads shall not hold the full image several times in memory:
  - Use multipart streaming, or presigned direct-to-R2 PUT with server-side verification.
  - Enforce the existing type and size limits.
  - Put image processing behind a concurrency semaphore.
  - The existing capture and scan flows shall behave identically for members.
- REQ-241 [always] The map shall load pins for the current viewport (bbox) using the 2dsphere indexes (vehicles, route starts, events), with server-side clustering at low zoom and individual pins at high zoom. There shall be no "newest 1000 / 500" truncation.
- REQ-242 [always] Map clusters shall show a count and open or zoom in when tapped. They shall use the theme's map pin colours and stay legible in all themes.
- REQ-243 [always] Route list and map payloads shall exclude full GPS `points`. They may include a downsampled preview line where one is already shown.
- REQ-244 [always] Startup one-time migrations shall run once, recorded behind a version flag in a `migrations` collection, and shall not run on every boot. Startup shall not block on full-collection scans.
- REQ-245 [always] Rate limits shall use Redis INCR with expiry, falling back to the current Mongo limiter when Redis is down.
- REQ-246 [always] `login_attempts` (and any other unbounded log collections) shall have TTL indexes.
- REQ-247 [always] Mongo and Redis clients shall have explicit connect, socket and server-selection timeouts.
- REQ-248 [always] Unanchored regex searches (route name, global search, admin user search) shall use a text or prefix index approach.
- REQ-249 [always] The counts cache keys shall not explode on free-text `q`: normalise `q`, or leave it out of the cached counts.
- REQ-250 [always] Events list enrichment shall not load 500 rows to filter in Python. Use indexed (status, start_at, visibility) queries.

## Quality requirements
```
Q-62 Tag: Perf.Map      Meter: 200k vehicles/50k routes/5k events, viewport queries  Must p95 ≤ 300ms, payload ≤ 200KB
Q-63 Tag: Perf.Stats    Meter: same; leaderboards/stats  Must p95 ≤ 100ms served
Q-64 Tag: Memory.Upload Meter: 10 concurrent 9MB uploads  Must peak RSS increase ≤ 150MB
Q-65 Tag: Boot          Meter: restart with 200k records  Must ready ≤ 10s, migrations skipped when done
Q-66 Tag: Parity        Meter: demo-data API diff + inventories  Must 0 differences (map: same pins visible in a full-world viewport at high zoom)
Q-67 Tag: Tests         Must full suite + e2e pass
```
