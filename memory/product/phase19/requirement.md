# Phase 19: Scalability Round A (high priority)

Version: phase-19. See `../overview.md` F-33. Round B (medium and low items, including map clustering) follows as Phase 20.

## Goal
Remove the five main blockers to growth. Target scale: 10k members, 500k vehicles, 50k routes, and large comment and heart volumes. Members should see no change, apart from things staying fast and correct.

## Functional requirements
- REQ-222 [always] Every vehicle, route and event shall store a denormalised `heart_count`.
  - The count shall be kept in step atomically on heart and unheart, and corrected when content is deleted.
  - "Most loved" sorts and top-hearts shall use indexed (heart_count, created_at) queries, with no Python-side sorting and no 3000-row cap.
- REQ-223 [event] When the backfill script runs, the system shall set `heart_count` from `reactions` for all existing items. The script shall be idempotent.
- REQ-224 [always] Routes shall store a GeoJSON start point with a 2dsphere index. The routes "nearest" sort shall use `$geoNear`, and shall not load full GPS `points`.
- REQ-225 [always] The feed, Garage and encyclopedia filter queries and their `*-counts` aggregations shall be index-backed. Fields covered: make, colour, body, art style, rarity, type and kind.
  - Make matching shall use a stored normalised lowercase field instead of a case-insensitive regex.
  - Add the reactions index (target_type, reaction, target_id).
- REQ-226 [always] Every in-process background loop shall take a lease before running, using a Redis `SET NX EX` lock or a Mongo lease, so that each job runs at most once per interval across processes or replicas. This covers news, usage polling, health heartbeat and alerts, the dependency report, digests, the scan reaper and storage retry.
- REQ-227 [always] The email outbox worker shall claim jobs atomically (`find_one_and_update` status claim), so that no email is sent twice.
- REQ-228 [always] All Nominatim calls shall go through one global limiter: at most 1 request per second across processes (Redis token or lock), plus a Redis cache keyed by coordinates rounded to 4 decimals.
- REQ-229 [event] When a vehicle or route is saved, the system shall save immediately and fill in `place_name` in the background through the limiter. Failed lookups shall be retried with backoff and shall not be cached as a real place.
- REQ-230 [unwanted] If Redis is unavailable, then leases, the limiter and the cache shall fail safe:
  - jobs are skipped or run with a Mongo lease
  - the limiter falls back to an in-process 1/s throttle
  - no request errors
- REQ-231 [always] Results visible to members shall be identical before and after: the same orderings, counts and filter results on the demo data.

## Quality requirements
```
Q-53 Tag: Perf.MostLoved  Meter: seeded 200k vehicles in throwaway DB; p95 feed most_loved  Must ≤ 300ms
Q-54 Tag: Perf.Filters    Meter: same; explain() shows IXSCAN for each filter + counts  Must: no COLLSCAN on hot paths
Q-55 Tag: Perf.Nearest    Meter: 50k routes; routes nearest p95  Must ≤ 300ms
Q-56 Tag: Jobs.Once       Meter: two app processes against one Redis/Mongo for 15 min  Must: 0 duplicate job runs/emails
Q-57 Tag: Geo.Rate        Meter: burst of 50 saves  Must: ≤1 Nominatim req/s, all saves 2xx, names filled later
Q-58 Tag: Parity          Meter: demo-data inventories + API diff  Must: 0 differences
```
