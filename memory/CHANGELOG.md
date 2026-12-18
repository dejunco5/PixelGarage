# Changelog

## 2026-12-20 — Map point styling (owner decision) + owner batch
- Map points: one shape + icon per type, two theme colours (`lib/mapPins.js`, `.map-pt` in index.css). Captures are circles with a car (obscured ones keep the place colour), routes are rounded flags at the start point with the route icon, events are calendar tiles, and landmarks are teardrops with their category icon. Captures and routes use `--primary`, events and landmarks `--secondary`; the icon takes the matching foreground, with a card edge plus a foreground halo. Cached SVG-string divIcons, no React per pin. Clusters are a neutral card disc with the count, ringed in main vs place segments (conic gradient by `kinds`). Layer toggles, the Near me list and the landmark popup kicker use the same glyph (`components/PinGlyph.jsx`).
- Retired `--route-pin` / `--event-pin` in all 34 themes (route polylines, event radius circles, the EventLocationPicker ring and the route source pill now use the type's colour). theme_contrast: dropped the pin-distinctness check; it now checks the pin icon on its fill (primary/secondary foreground) at 3:1 and the legend glyph on card at 3:1.
- Cluster taps: the client zooms straight to `max(zoom + 1, expand_zoom)` (no fit cap), and the server ignores bbox corners on a cell edge, so a tap always splits the cluster or reaches street level. Regression: test_phase21 edge test plus `scripts/p21/split_check.py`.
- Capture entry uses the New pages' `mx-auto max-w-lg` column; Background picker gets a Done button; shared `InterestedButton` (info-page ghost button) on cards and the info page; map layer toggles select with an outline in the layer colour.

## 2026-12-20 — Owner polish batch (web)
- Category toggles (Vehicles / Routes / Events / Landmarks, `CategoryToggle`): pills now size to their label instead of equal-width `flex-1 min-w-0` (which crushed "Landmarks" at 320–390 px). They use the same 4px gap as the Feed / Discover / News / Encyclopedia row; rows of 4+ drop icons below `sm`, and at about 320 px the row scrolls with the selected pill kept in view.
- Garage → Landmarks: search and Filter & Sort (category, country; Newest / Oldest / A–Z / Nearest me) moved into the Garage's sticky toolbar like the other tabs; state lives in GaragePage.
- Daily quest reroll now also works on the compact quest cards (Capture, Add a Route), and the compact route quest shows on the record / draw / import pages under the controls.
- Header: the bell and account buttons are `btn-lg` height (48 px) so avatar frames sit inside them; the header is now 74 px tall, 62 px when slim. The wordmark goes up one step (`text-page`, `text-section` below 360 px; slim one step down), desktop nav labels `text-title`, and bottom tab labels `text-detail`.
- Capture: the step kicker reads "Step 2 – Render Artwork" (sibling kickers "Make Artwork").

## 2026-12-20 — Demo seed: landmark data
- `scripts/demo_seed.py plant|clean` now also plants 56 landmark check-ins across the 5 demo members plus member.test and admin.test, 12 check-in photos (drawn locally, stored under `landmarks/demo/`), 15 landmark hearts and 5 comments. Stamp XP and badges go through the real `apply_badges` path; boards and the map pyramid are rebuilt. Clean removes all of it, recounts the landmarks' counters and restores the test accounts (their reward notices and dedupe log rows are tagged as demo; pushes are switched off while planting).
- Fix: check-in photos (`landmarks/...` in object storage) are now served by the public media route, which didn't list that category, so real check-in photos weren't loading.

## 2026-12-20 — Phase 28: landmark refinements (REQ-346–358)
- Encyclopedia → Vehicles / Landmarks switch (`?section=landmarks`). Landmarks lists every visible landmark (`LandmarkLibrary.jsx`, the Community landmark cards) with name search, Category and Country filters, and A–Z (default) or Nearest me sorts. Cards open the shared landmark info page.
- Community → Landmarks is now a feed of members' check-ins (`GET /landmarks/checkins`): member ("A private member" when private, never named), landmark, date and the member's check-in photo there (the landmark photo otherwise). Name search, Category and Country filters; sorts Newest (default), Oldest, A–Z, Nearest me (the landmark's position), Most loved and Most visited (the landmark's counts).
- Garage → Landmarks: name search, Country and Category filters, and Newest / Oldest / A–Z / Nearest me sorts, all server-side, in List and Passport views. The header totals still cover the whole passport.
- Search everywhere is the same start-of-word prefix search (`name_words`, indexed). Check-ins carry copies of the landmark's position, hearts, check-in count and hidden flag (`sync_checkins`), so every feed sort is index-backed.
- About shows the first 2–3 sentences of the English Wikipedia article with "From Wikipedia · CC BY-SA 4.0" and "Read more on Wikipedia"; curated and suggested landmarks keep their reason; the generated line stays as the fallback. New More Info section: Wikidata facts per category (opened, length, altitude, capacity, airport codes, operator, heritage listing, official website) in the Garage Lore style (shared `LoreList`, now also used by the Encyclopedia's Garage Lore). Fetched once by `scripts/landmarks/wiki_content.py` (Action API extracts 20 titles per request, wbgetentities 50 ids per request, polite User-Agent, retries, never Nominatim) and loaded by the idempotent migration `2026-12-20_phase28_landmark_content` (counters and hidden flag untouched). Coverage: summaries 91.3%, facts 90.6% (`test_reports/phase28/wiki_coverage.md`).
- Admin Hide / Restore landmark (Manage section, with confirmation; also Admin → Community → Landmarks → Hidden Landmarks). Hidden landmarks leave the map (pins, nearest, low-zoom pyramid), Encyclopedia, Community feed, search, counts, Hall of Fame and "Spotted at", refuse check-ins, photos and hearts, and drop out of collection targets unless already stamped. Members keep stamps, XP and badges; the Passport (Garage and profile card) shows "Removed landmark", not linkable for non-admins. Restore brings everything back with its counts.
- Discover's Hall of Fame "Most loved" ranks landmarks with vehicles, routes and events (the Discover call only; crowns, notifications and the spotlight are unchanged).
- "Suggest a landmark" now appears only in the New menu (the Community link is gone).
- Category pills: the icon never shrinks and long labels wrap only between words (320–390 px).
- Data: Wikidata's "no value" country placeholder (one Antarctic pass) is stored as no country (migration `2026-12-20_phase28_no_value_country`).

## 2026-12-19 — Phase 27: landmark rewards (REQ-331–345)
- +25 XP per new stamp, once, from the durable `users.landmark_stamps` record (so it survives recompute). The check-in response returns `xp_gained` and `new_badges`, and the page shows the shared badge celebration.
- 24 sticky landmark badges in one table (`badges.LANDMARK_BADGES`) with "X of Y" progress: 11 category firsts, stamps 1/10/25/50/100, countries 3/10/25, Six Continents (the name Globetrotter was already taken), Grand Tour, and 3 collection golds.
- Collections, as landmark ids in `badges.COLLECTIONS`:
  - F1 2026: all 24 circuits. Spa-Francorchamps was in the data under the Wikidata typo "Spa-Francochamps Circuit"; it's relabelled "Circuit de Spa-Francorchamps" through `LABEL_FIXES` (import), `scripts/landmarks/fix_labels.py` (final_set) and the `2026-12-19_phase27_landmark_label_fixes` migration.
  - Route 66: 33 landmarks. Avant's Cities Service Station was added, plus 11 stops verified by `scripts/landmarks/route66_additions.py` (24c rules, no Nominatim) and imported from `route66_additions.jsonl` by the `2026-12-19_phase27_route66_additions` migration. Hackberry General Store couldn't be verified.
  - Spaceports: 22 major orbital launch sites.
- Discover → Leaderboards gains "Explorers" (key `landmarks`), ranked by stamps, then countries, then member id; private members are left out. Profile standings include it.
- The Weekly Challenge gains "Landmark Week" (25 check-ins) and "Heritage Run" (15 check-ins at race tracks, garages and museums). Existing goals keep their order, and 2026-W51 stays Live & Direct.
- Profile Passport card: stamps · countries · continents plus the 3 latest stamps; hidden on private profiles.
- "Spotted at": vehicles with an exact location inside a landmark's range, and up to 3 landmarks along a route in order. Loaded after the info page and cached on the record.
- Owner naming: the route-distance board (key `explorers`) is now labelled "Road Warriors", and the landmark board (key `landmarks`) "Explorers". Keys are unchanged.
- Weekly Challenge goal `road_warriors` retitled "Long Haul" (id and rotation slot unchanged) so it no longer clashes with the Road Warriors board.
- Tests: `backend/tests/test_phase27_rewards.py` (10). The Phase 21/23 and iter93 tests were updated for the sixth board and the 32 goals.

## 2026-12-19 — Phase 26: landmark suggestions + admin review (REQ-315–330)
- Members at level 5+ suggest a missing landmark from New → "Suggest a landmark" or the link under Community → Landmarks. Members below level 5 see the unlock message, and nothing is saved.
  - Fields: name, one of the 11 categories, location (pin, place search or My location) and "Why is this special?" (20–280 characters), plus an optional photo (moderated, object storage).
  - The server enforces the level, the fields, 3 pending at a time and 5 submissions a day. Withdrawn suggestions still count towards the day.
  - On submit, one reverse lookup goes through the existing limiter (never bulk).
- Duplicates: landmarks and pending suggestions within 300 m, or with a similar name within 2 km, are found with an indexed `$geoWithin`. Other members see only that a suggestion is waiting, never its name (Q-262).
- Admin → Landmarks queue, oldest first: details, photo, map (tap to move), editable name / category / radius, possible duplicates, and the suggester's level and history. Approve, or reject with a preset reason plus an optional note. Only admins can use it.
- Approval creates a normal landmark (`source: "member"`) with the category's default radius and a single-point check-in. It shows a "Suggested by" credit, and Share in Manage for the suggester and admins.
  - +50 XP once, through the durable `users.landmark_approvals` record, so it survives recompute.
  - The notices are always on.
- Garage → Landmarks lists the member's suggestions (Pending · Approved · Not approved + reason), with Withdraw for pending ones.
- Account deletion removes the member's suggestions; approved landmarks stay, credited to "A deleted member".
- Tests: `backend/tests/test_phase26_suggestions.py` (9). The test server fakes `geo.place_parts`.

## 2026-12-19 — Phase 25: core landmarks (REQ-292–314)
- Data: the one-time `2026-12-19_phase25_landmarks` migration upserts the 6,483 landmarks from `backend/data/landmarks/final_set.jsonl` into `landmarks`. It's idempotent, sets counters only on insert, and has a 2dsphere index. It runs in production on publish. `scripts/landmarks/enrich.py` added each place's city (Wikidata P131) and its Commons thumbnail and credit (50 titles per request, polite User-Agent) to the data file. The app makes no Commons, Nominatim or reverse-geocode calls. 5,566 have a credited photo; the rest show their category placeholder.
- Map: a Landmarks layer and toggle in the same 64 px mixed clustering, live grid and precomputed pyramid. The pyramid now keeps each layer by its own centre, so one layer never shifts another's pins. The pin is a place-colour teardrop, and the popup shows image, name and category.
- Info page (InfoShell): media + "Photo: author · licence" credit, people row (who's checked in) + heart, name, category pill, city · country, About + Wikipedia, check-in, check-in photos, comments, admin-only Share.
- Check-in: GPS only, checked on the server (radius + accuracy capped at 100 m, any waypoint for lines). Once ever, no undo ("In your passport"); repeats get "Already in your passport", out of range "You need to be at <name> to check in". Rate-limited (`enforce_checkin_rate`). Private members are counted, never named. Photos are moderated, go to object storage, and are limited to 5 per member per landmark.
- Community → Landmarks tab: category filters with counts; Most loved / Most visited / Nearest / Newest check-ins, served from stored, indexed counts or $geoNear.
- Garage → Landmarks tab: List / Passport switch; passport pages by country or category, with the header "N stamps · N countries · N continents". Each stamp has a deterministic ink (accent / secondary roles) and angle. The stamp moment uses celebrate() (≤1.5 s, static under reduced motion). Empty state included.
- Account deletion removes the member's check-ins and photos and re-syncs counts. Tests: `backend/tests/test_phase25_landmarks.py` (13); `test_phase21.py` covers the fourth layer.

## 2026-12-18 — Phase 24c: landmark re-check, owner drops, Historic Garages & Factories
- Script and staging data only. "Historic Garages & Workshops" is renamed "Historic Garages & Factories" in the scripts, the staging stats, the docs and the review file. Factories stay.
- The curated entries that failed the 2 km check are re-checked by name in Wikidata. A match needs the same name (ignoring generic words), a place-like class (not a town, club or mountain range) and the right country, and it uses Wikidata's own coordinates (50 km sanity limit). One same-name item in the wrong place is blocked by hand.
- Removed by the owner: Harrods, Casino de Monte-Carlo, Ferrari World, Ferrari Land, Cars Land, Mammoth Mountain and Thredbo.
- Added historic garages and service stations: Route 66 stations, heritage-listed filling stations and garages, and famous workshops such as the HP Garage and the Kant-Garage. All are verified the same way, with no Nominatim.
- `final_set.jsonl` now has 6,483 landmarks. Tests: `backend/tests/test_landmarks_import.py` (17).


## 2026-12-18 — Phase 24b: final landmark staging set and curated lists (owner decisions)
- New script `scripts/landmarks/finalize.py` and the curated starter lists in `curated_data.py`. Outputs: `backend/data/landmarks/final_set.jsonl` (6,418 landmarks), `curated.jsonl`, `final_stats.json` and `test_reports/phase24/curated_review.md`. Nothing went into the app or the DB.
- Cut-offs:
  - Airports: IATA code plus 20+ sitelinks.
  - Garages: heritage-listed or 3+.
  - Roads & Passes, Race Tracks, Transport Museums, Marinas and Heritage Rail: 5+.
  - Space and Cycling: 3+.
  - Car-Culture and Off-Road: 1+.
  - Places the public can't visit are kept.
- Marinas & Harbours drops towns and settlements, bays and cargo or commercial ports, and keeps marinas, heritage harbours and naval bases. Each landmark stores its check-in range (point or waypoints, radius, 100 m accuracy cap). Lines get start, terminus and end waypoints from Wikidata where they exist.
- Dedupe: one landmark per qid (most specific category first), and same-category items within 200 m are merged. The country is derived from the nearest Wikidata place when it is missing or has several values.
- Curated entries are verified only against Wikidata or Wikipedia, within 2 km and with a matching name. Anything unverified is listed separately and kept out of the import set.
- Nominatim was used briefly for country lookups and got the pod IP blocked (HTTP 629) for about 30 minutes. It is now banned for bulk work (PRD §4). No vehicles or routes lost their place names during the block.

## 2026-12-18 — Phase 24: Landmarks data test (script and summary only, REQ-279–291)
- New script `scripts/landmarks/wikidata_import.py` (prose in `summary_text.py`, `reviewer_notes.md`). It queries Wikidata SPARQL by class for each of the 11 categories, splits big classes by sitelink band and, if needed, longitude, and samples photo credits from the Commons API. It sends an identifying User-Agent, waits at least 1 s between calls and retries with back-off; a category that still fails is marked incomplete.
- Output files, never in Mongo or the UI: `backend/data/landmarks/candidates.jsonl` (63,173 rows), `backend/data/landmarks/stats.json` and the owner summary `test_reports/phase24/landmarks_summary.md`.
- Tests: `tests/test_landmarks_import.py` (mocked HTTP: parsing, dedupe, samples, credits, retry and incomplete path, longitude fallback).

## 2026-12-18 — Phase 23: group progress, style weeks, challenge XP (REQ-269–278)
- **Group progress:** every gold group badge (the 7 new ones plus Technical Virtuoso) shows the standard "N of M" bar through `_PROGRESS_SPECS` (`group_<id>` metrics). It counts the looks ever rendered, the same set the golds are awarded from.
- **Style weeks:** the Weekly Challenge (`services/challenge.py`) numbers weeks from 2024-W01. Every 3rd week (`n % 3 == 2`, first on 2026-W52) is a style week, "<Look> Week".
  - Featured looks follow `STYLE_ROTATION`, all 28 non-Custom looks with the groups interleaved round-robin, with no repeat within a cycle.
  - Goal weeks walk the existing 30 goals in order. The offsets keep this week's Live & Direct goal and start the looks at Pixel Art.
  - Target: 20 artworks. Every render (re-renders included) is logged to `art_renders` by `note_art_look`; the log has a 60-day TTL and respects private profiles.
  - No notification is sent when a style week starts.
  - `GET /api/community/challenge/look` (public) drives a "Challenge" tag on the featured look in the picker, plus a dot on its group pill.
- **Challenge XP:** a member earns 50 XP (`CHALLENGE_XP`) for each ISO week they contribute to the active challenge, whether scan, route or style. `note_challenge_week` (called from `apply_badges`) adds the week key to `users.challenge_weeks`, and `compute_xp` adds 50 per stored week. It never double-counts, survives deletions and recomputes, and never pays for weeks before release.
  - The card shows "+50 XP for contributing", or "+50 XP earned this week" once earned.
- **Tests:** `tests/test_phase23_challenge.py`.

## 2026-12-18 — Phase 22 follow-up (owner review of real renders)
- **Custom merged:** "Reference artwork" and "Custom" now sit in the looks row of one **Custom** group pill, so the top row has exactly 9 pills. Ids, labels, badges, filters and trends are unchanged.
- **Gold notifications:** retroactive group golds (from the migration or on profile load) send the normal "Badge unlocked" notification. It uses the shared `badge:<id>` dedupe key, so it is sent once. A catch-up migration (`2026-12-18_phase22_style_gold_notices`) covers golds the first backfill gave out silently. Preview had none.
- **Tattoo Flash:** draws the vehicle only. All added motifs (banners, stars, roses, swallows, daggers, hearts, scrolls, text) are explicitly forbidden.
- **Full-bleed backdrops:** Tattoo Flash, Wood Burn, Scrimshaw and Stone Relief prompts now forbid any border, frame, card, inset panel, vignette or margin. Each surface fills the frame and is not drawn as an object.
  - New `trim_panel` flag: `finalize_sprite` trims any inset panel by matching it against the style's swatch (`_unbox_swatch_panel`, nearest-colour against the margin). `sprite_panel_tone()` picks the trim mode.
- **Embroidered Patch:** the background is unlocked (`patch_surround`). The chosen background becomes the patch's stitched fill (default Cream twill #F1E6CF), on a fixed denim surround (`PATCH_SURROUND`). Surprise me is allowed. The picker shows a note explaining this.

## 2026-12-18 — Phase 22: 14 new art looks and 9 style groups (REQ-251–268)
- **New looks:** Travel Poster, Graffiti, Sunday Funnies, Tattoo Flash, Woodcut Print, Vintage Brochure, Stained Glass, Embroidered Patch, Claymation, Brick Build, Diecast Toy, Wood Burn, Scrimshaw and Stone Relief. Each has its own prompt and default background.
  - Fixed backgrounds (`locked_bg`): Wood Burn, Scrimshaw, Stone Relief and Embroidered Patch.
  - One-colour looks (`one_colour`, no paint-colour wording): Woodcut Print, Wood Burn, Scrimshaw and Stone Relief.
  - No prompt names LEGO or any brand, Scrimshaw says "bone-white surface", and no look allows readable text.
  - Every existing style id is unchanged and still accepted.
- **Groups:** a single `STYLE_GROUPS` table in `services/styles.py`, mirrored in `StylePicker.jsx`, replaces the Technical special cases. It drives:
  - the picker's 9 group pills plus a looks row
  - the group filters in Garage and Community Feed, each group followed by its looks
  - Discover style trends, folded by group
- **Badges:**
  - 14 bronze per-look badges.
  - 7 new gold group badges. Technical keeps Technical Virtuoso.
  - Mixed Media, Style Explorer and Master of All Styles now count 3, 5 and all 9 style groups.
  - Art-style badges are never revoked.
  - Group golds are also awarded from per-look badges a member already holds: by a one-time migration (`2026-12-18_phase22_style_golds`) and on profile load.
  - Every rendered look is tracked in `users.art_looks_used`. `technical_looks_used` is kept and still written.
- **Copy:** the sign-up prompt and welcome tour now say "28 looks" (from `LOOK_COUNT`), and the first-artwork tip explains groups. Look labels on tags, pop-outs and cards are unchanged.
- **Tests:** `tests/test_phase22_style_groups.py`. `test_art_styles.py` (new ids) and `test_iter25_art_style_badges.py` (the variety rule now counts groups) were updated.


## 2026-12-18 — Events notification toggle, collapsible Notifications
- **Events toggle:** new `events` category in Settings, on by default. The notification type `event` now maps to it in `PREF_KEY`, so `notify()` skips in-app, push and therefore digest emails for the day-before reminder, "Starting soon", host updates and recaps. The host roll-ups (new interest, new photos) check the same pref. Hearts and comments on events stay under Hearts and Comments. `events` was added to the `notifPrefs` allowlist. Test: `tests/test_notif_events_toggle.py`.
- **Hearts copy (owner approved):** the description now reads "When someone hearts your rides, routes or events." Level-up and secret avatar or theme unlock alerts stay always on, with no toggle (owner decision).
- **Collapsible Notifications:** the toggle now sits in the same `card-cozy p-5` card as Theme. Following the Appearance card, the "Notifications" heading and its explanation are inside that card, above the summary row. The row reads "Notifications · N of 11 on" (owner-approved copy). When it is expanded, push, every category, blocked members and the email digest all appear inside the same card. Each one uses the Appearance "Follow system" in-card tile (`SETTINGS_TILE` / `SettingsTile`, also used by Follow system), and none is nested in a card. The Theme summary row is now a shared `components/SettingsDisclosure.jsx`. Theme and Notifications both use it, and both start closed.


## 2026-12-18 — Docs and guardrails (owner approved)
- **PRD §4:** two new standing rules. SECURITY covers auth on every endpoint, server-side visibility checks, no leaks of private or approximate data, no logging of secrets, typed input and escaped regexes, shared upload validators, SSRF-safe fetches, rate limits, and the test-data rules. SCALABILITY covers index-backed bounded lists, atomic counters, leased precompute, leased loops, the Nominatim limiter, slim payloads, the viewport map, the `migrations` flag (one-time work only), streamed uploads and load checks. Also fixed the stale "Log a route" wording note.
- **"Definition of done":** a checklist at the top of CODE_ATLAS and in the README.
- **`scripts/check_all.sh`:** one command that runs lint, `style_guard`, `wording_guard`, `theme_contrast`, the full backend suite (0 skipped) and e2e (0 skipped). Steps run one after another, it stops at the first failure and prints a summary.
- **README refresh:** test and guard commands, load and parity scripts, preview safety rules, demo seed and cleanup, and pointers to the standing rules, design system, scaling notes and `memory/product/`.

## 2026-12-18 — Legacy endpoints removed (owner approved)
- **Removed:** `GET /api/map/points`, `GET /api/map/routes`, `GET /api/events/map`, and the JSON `POST /api/capture/manual` and `POST /api/recognize`. Nothing in the web app, scripts, emails or service worker called them.
- **What's used instead:**
  - The map uses `/api/map/view`.
  - Photos go through `/api/capture/manual/upload` and `/api/recognize/upload` (multipart). `image_base64` was dropped from the scan and capture request models.
- **Tests:**
  - Map, capture and scan tests now call the new endpoints through `conftest.map_pins`, `post_capture`, `post_recognize` and `recognize_and_wait`.
  - The Phase 21 map tests and `map_parity.py` now check against the database, using the map's own filters.
  - API parity now covers `/map/view` in place of the old paths.
  - `openapi.json` loads and no longer lists the removed paths.

## 2026-12-18 — Phase 21 follow-up: map clustering and boot sweep
- **Map clustering is now one pass over vehicles, routes and events together:**
  - Each item shows either as its own pin or inside one cluster, never both.
  - Clusters always hold 2 or more items, and the same grid is used at every zoom.
  - Tapping a cluster fits all its members on screen, zooming no further than the level where it splits.
  - At street level, items saved at the very same spot fan out so each can be tapped.
  - Load at 200k is still within target: p95 4–160 ms, at most 32 KB.
- **Orphan sweep on every boot:** the orphaned comment, heart and photo sweep runs on every boot again, in the background under a lease. It had been put behind the run-once migrations flag by mistake.
- `tests/test_phase21.py` now runs app code on its own event loop and Mongo client, and adds clustering tests for no duplicates, no clusters of 1, a bbox that holds exactly the members, and splitting at the expand zoom.

## 2026-12-17 — Phase 21: scalability round B
- **Precomputed stats and leaderboards (REQ-239):**
  - Community stats, style trends, leaderboards, seasonal boards and the feed's suggestion vocabulary are computed by one leased refresher each minute (`services/precompute.py`) and served from Mongo.
  - Every ranked member's place is a small `lb_ranks` doc, so standings and the "me" row have no cap.
  - The 5000-row and 2000-member caps are gone.
  - Served p95 at 200k vehicles: 0.4–2.8 ms. A full refresh takes 15s in the background.
- **Uploads (REQ-240):**
  - The web app sends capture and scan photos as multipart files (`/capture/manual/upload`, `/recognize/upload`), read in 1 MB chunks with the same type and size limits.
  - Image work runs in 2 processing slots on its own 2-thread pool.
  - Oversize JPEGs (long edge over 2560 px, which the web app never sends) decode at reduced scale.
  - Web-sized photos are stored byte-for-byte the same as before.
  - 10 concurrent ~9 MB uploads: worker peak RSS rose by 52 MB (target 150 MB); before this change it rose by 450 MB.
  - The JSON endpoints stay for mobile.
- **Map by viewport with clusters (REQ-241–243):**
  - The map loads pins for the visible area, clustered on the server: zooms 9 and below come from a precomputed pyramid, higher zooms are aggregated live, and zoom 17 and above shows every pin.
  - Clusters show a count, zoom in when tapped, and use the theme's pin colours (card disc, pin-colour ring, foreground count) in light, dark and noir.
  - Opening a pin's info page over the map works as before.
  - Route map and list payloads no longer carry GPS points: routes store their 50-point preview, and the map popup loads it when opened.
  - The 1000/500 caps are gone.
  - At 200k: map p95 5–168 ms, payload at most 59 KB.
  - Low-zoom clusters can be up to a minute behind a brand-new capture; pins up close are live.
- **Migrations (REQ-244):** all one-time boot backfills moved behind a `migrations` version flag. They run once, in the background, under a lease. At 200k, startup is ready in 2.3s, and the second boot skips migrations in 6 ms.
- **Rate limits (REQ-245):** AI, support, password-reset, resend-verification and geo limits use Redis `INCR` per window, falling back to the Mongo count. The sign-up throttle is unchanged (reservation-first, tests reset it in Mongo).
- **TTL and timeouts (REQ-246–247):**
  - `login_attempts` has a 30-day TTL on its new `last_at` date.
  - History collections keep their records (owner decision), so no TTL there.
  - Mongo timeouts are explicit (5s select and connect, 30s socket, 10s pool wait); Redis timeouts are 2s.
- **Search (REQ-248):**
  - Route names, vehicle suggestions and admin member search match word prefixes on indexed word arrays instead of an unindexed substring regex.
  - Typing the start of any word still finds it, and multi-word queries now also match across make and model ("Porsche 9" finds Porsche 911).
  - Mid-word fragments ("oast") no longer match.
- **Counts cache keys (REQ-249):** `q` is normalised (case, spacing, word order) and so is multi-select value order.
- **Events list (REQ-250):**
  - Events store `series_end`, so past and upcoming filtering is an indexed query.
  - Only light rows are ranked, and full event details are built for the returned page only.
  - At 5k events, the list p95 is 156–199 ms.
- **Verification:**
  - Load test PASS with no COLLSCAN on served paths.
  - API parity: 122 responses, 0 differences. Map parity: 0 differences.
  - Map browser check at 390 and 1440 in sunny, midnight and noir.
  - `tests/test_phase21.py` added; affected suites run.

## 2026-12-17 — Phase 19/20 fix round
- **Counts cache, root cause:** the Phase 19 switch of feed `*-counts` to stale-while-revalidate let one cache key serve a stale value and then the refreshed one moments apart ({'pixel_art': 7} then 8), so members could see counts change under them. Counts are back to a plain TTL cache with a shorter TTL (30s, was 60s): one value per window, and the facet keys still leave out their own group, so filters agree with each other.
- **Deterministic ranked lists:** every `$sort` by count/value in community, challenge and search now breaks ties on `_id`. The leaderboard sorts break ties on member id, top-loved scenes on id, longest route on id, recent records and rarest on id. The stats "rarest" pick was `$sample` and is now the first unique model by make and model. API parity across two runs: 0 differences in 122 responses.
- **`test_iter111_google_gemini_scan`:** it uses a dummy own key (`give_gemini_key`) with the runner's fake Gemini and a local fixture photo instead of a network image, so it runs in the isolated suite instead of skipping. The sprite size check accepts the fake's 64px PNG.
- **Wording (owner decisions):**
  - "Log a route" is now "Add a route" at every entry point: Create menu, the Home tile and route page header ("Add a Route"), and the streak banner. Quest texts are kept, like quest names. "Log a route" stays banned in the wording guard (0).
  - "Collectors" stays.
  - "!" stays on announcement notification titles only.

## 2026-12-17 — Phase 20: wording consistency pass
- `scripts/p20/strings.py` inventories 1745 visible strings in 195 files (JSX text, toasts, aria-labels, placeholders, titles, object labels, backend notification, email, push and error text) into `memory/product/phase20/strings.md`, which also lists every change.
- New `scripts/wording_guard.py` checks banned terms and heading/button casing: 0 violations, 28 justified allow-list entries (`scripts/wording_guard_allow.txt`).
- About 160 text-only edits:
  - Capture vs scan; artwork for art, render and sprite; event for meet; member for user.
  - "Share your garage"; "Interested?"; "Approximate" for "Approx."; Delete for permanent removal; Daily Quests.
  - UK spelling (customise, licence, analyse, recognising, authorised, unauthorised).
  - "an Art Garage"; notification titles ("New heart on your ride!", "New comment on X!", "New photos from your event!").
  - Plain error text: the Gemini credits message, the reset-link message, and share errors.
  - Title Case on headings, dialog titles, kickers and stat labels; sentence case on buttons.
  - The Gemini key is explained in plain words where it's set up.
- No identifiers, API fields, stored values, testids or routes changed. No test assertions needed updating; the changed strings weren't asserted anywhere.
- Flagged for the owner: "Log a route" (the entry covers record, draw and import), the "Collectors" leaderboard name, and the "!" rule for notification titles that quote content.

## 2026-12-17 — Phase 19: scalability round A
- **Stored `heart_count`** on vehicles, routes and events.
  - Updated atomically on heart and unheart.
  - Fixed up when an account or user is deleted (`drop_user_reactions`) and after the admin orphan cleanup.
  - Idempotent backfill: `scripts/p19/backfill.py`, also run by `demo_seed.py plant`.
  - "Most loved" (feed, garage, routes, events) and top hearts now use indexed (heart_count, created_at, id) queries, replacing the in-memory sort of up to 3000 rows.
- **Route start point:** stored as a GeoJSON `start` with a 2dsphere index and backfilled. "Nearest" uses `$geoNear` with skip/limit and no longer loads up to 2000 routes' GPS points.
- **Index-backed filters:**
  - Stored `make_lc` replaces the `^make$`/i regex, and stored `mm_key` replaces the body-style `$expr`. Records not yet backfilled fall back to the old match.
  - (field, created_at) compound indexes for every filter field.
  - Reactions index (target_type, reaction, target_id).
  - Feed `*-counts` are now stale-while-revalidate.
- **Leases:** every background loop takes a lease first (Redis `SET NX EX`, falling back to a Mongo `job_leases` doc): news, usage polling, health, dependency monitor and report, digests, scan reaper, media-deletion retry and backup. The email outbox already claimed jobs atomically, and a test now covers it.
- **Nominatim:**
  - Every call goes through one global 1 req/s limiter (Redis, then a Mongo slot, then a per-process pace).
  - Shared Redis cache keyed on 4-decimal coordinates; "Approximate area" and failures are never cached.
  - Saves return immediately, and `place_name` is filled in the background with backoff (`place_pending` while waiting).
- **Redis down:** leases, the limiter and the caches fall back without request errors (tested with an unreachable Redis).
- **Verification:**
  - Load check (throwaway DB, 200k vehicles, 50k routes, 300k hearts): every hot path p95 ≤ 107 ms, and the profiler shows 0 COLLSCAN. Uncached counts take about 600 ms on a cold miss, once per key per SWR cycle; members are served from the cache (`test_reports/phase19/load_200k.txt`).
  - API parity on demo data: 118/122 responses identical. The other 4 are `/community/leaderboards` and `/community/stats`, which have tied counts and already differed between two runs before any change.
  - Top hearts keeps the old tie order (routes, then events, then vehicles).
- **Tests:**
  - New `tests/test_phase19.py` (7 tests).
  - `test_phase14` and `test_route_place_name` now poll for the background place name.
  - Test seeders that write reactions straight into Mongo re-sync heart_count (`conftest.recount_hearts`).

## 2026-12-17 — Phase 18b: icon sizes and button pairing
- New icon tokens: `icon-lg` (20), `icon-xl` (24), `icon-feature` (48) and `icon-feature-lg` (64), joining `icon-sm`, `icon-md` and `icon-art`.
  - 111 icons in 63 files went back to their pre-design-pass context size (`scripts/p18/icon_history.py` + `icon_apply.py`): nav and tab bar, create menu, page headers, notices, progress steps, tiles, tours, card placeholders, loaders, auth/verify pages, badge detail and the licence car.
  - The progress-screen car and palette use `icon-feature`.
  - `style_guard` rejects any other `icon-*` class.
- Pairing: pill, `btn-sm` and `btn-icon-sm` are all 32px, and `btn-md` and `btn-icon` are 40px.
  - Filter & Sort and Garage Types are now `btn-sm`.
  - Comment Cancel is `btn-md`, matching Post.
  - Report dialog, info-page and shadcn dialog close buttons are `btn-ghost-cozy btn-icon-sm` (new guard rule `close-button`).
  - Delete-confirm buttons are `btn-danger-cozy btn-md`, matching Cancel.
  - The vehicle "Mark as owned" toggle matches its Manage-row neighbours.
  - The admin email-queue Retry button sits apart from the filter pills.
  - The Map events swatch is now icon-sm size, like its neighbours' icons.
- Comment rows: the ⋯ menu moved to the top right, on the author line. The heart stays with the actions, and both are 32px.
- New `scripts/info_review/p18b_sweep.py`. It covers 34 signed-in and 9 guest surfaces at 390 and 1440, including Settings, profile, the Discover jump bar, the encyclopedia, the delete-confirm dialogs, notifications and the create menu. The first run had 78 flags at 390; the final run has 0 flags and 0 errors at both widths.
- Kickers are now optional, and every one was reviewed. "Owner only" is gone everywhere.
  - Dropped: Manage and all info sections ("Owner only"), Comments ("Conversation"), Settings rows and sections ("Account", "Preferences"), admin headings ("Admin", "System", "Security"), Happening now ("Live"), Save route ("Routes"), What's New notes ("Updates"), legal sections ("Legal"), and the Discover-section fallback ("Art Garage").
  - Reworded: Leaderboards "Community" → "Who's ahead"; This week's highlights "Community" → "Best of the community"; Trending this week "Last 7 days" → "On the rise"; By the numbers "All time" → "Community stats"; Hall of fame "Legends" → "All-time greats"; Rarest Finds "Their best" → "Top three by rarity"; Community spotlights "Standings" → "Recognition"; Leaderboard ranks "Standings" → "Across the community"; Photos from the meet "Event" → "Shared by attendees".
  - Kept: Your Dailies, Seasonal Events, Resets at midnight, On the calendar, Moderation, Guide, Setup, Safety, Artwork, Art Garage (share pages).
- Heading counts: the new `<SectionHeading count>` puts the count in its own flex child with the heading's 8px gap. It is used for Comments (on all three info pages), Photos from the meet and the admin dependency groups. The new guard rule `heading-count` and a sweep gap check enforce it.
- Badges: tier names are now Title case ("Gold", from the new `tierLabel()`), and so is "Unlocked". Stored values and API fields are unchanged. Changed in: badge cards ("Gold · Unlocked"), the badge detail dialog ("Gold tier"), the badge vault ("Recently Unlocked", "N of M Unlocked."), the badge toasts ("Badge Unlocked: X!", "N Badges Unlocked!"), the streak-badge toasts ("Streak Keeper/Legend Unlocked") and notification titles ("Badge Unlocked: …", a display-only rewrite of the stored "Badge unlocked"). The profile and public badge shelves show no tier or "unlocked" text, so they needed no change.
- Route distance uses `Ruler`: the vehicle info page's "Drove this route" rows, and the live distance stat on route record. `Route` stays for the route concept (section icon, route tile).
- `style_guard`: 0. `theme_contrast`: 0. Lint: 0 errors. Report shots are in `test_reports/phase18/p18b/`.

## 2026-12-16 — Security hardening (approved, small)
- ICS export: `_ics_escape` turns CRLF and lone CR into LF before escaping, so no carriage return reaches the `.ics` output. New `backend/tests/test_ics_escape.py`.
- `backend/e1_tests/conftest.py` refuses to run unless `DB_NAME` starts with `artgarage_test_`, like `backend/tests`. `scripts/run_backend_tests.sh` still runs e1_tests on its throwaway DB (checked with a single e1 file).
- Geocoding proxy (owner chose option b): `/api/geo/reverse` and `/api/geo/search` now require sign-in (401 for guests), and `enforce_geo_rate` still applies. Vehicle info shows the `place_name` stored at capture ("near …" when obscured). Only signed-in users fall back to a live lookup when an older record has no stored name. The feed always returns `place_name` and `location_precision`.
- Preview backfill: 3 test vehicles (`tscheck-veh-911/beetle/owned`) got `place_name` from their stored coordinates via `place_label`; demo vehicles already had names. `seed_info.py` and `p13_seed.py` now seed the names (`demo_seed.py` already did). New `tests/test_geo_auth.py` (guest 401 on both routes, signed-in allowed, guest feed carries the stored place). Guest look at 390: shows "near San Francisco, CA" with 0 geo calls.

## 2026-12-16 — Phase 18: design system round 3 (visual interest)
- One `<SectionHeading>`: a data-font kicker from the single list `lib/kickers.js`, then the heading with a section accent (an icon tile with the dictionary icon, or a thin rule). It replaces every raw `.section-heading` (37 converted, plus Discover sections and Daily Quests).
- One `<StatBox>` (big data-font value, small label, optional icon, link/action and empty state) for Profile tiles, Discover "By the numbers", profile standings, and Admin overview/security/system. `.data-display` is used for big numerals that aren't boxes.
- Celebrations: badge, level-up, quest and streak bursts merge into one accent-coloured burst of 1.5 s or less. It never blocks input, and reduced motion shows a static accent frame instead.
- Approved brand exception: the vehicle-title model and the wordmark's "Garage" stay primary (PRD, CODE_ATLAS, allow-list). The wordmark had been re-roled to foreground in Phase 17 and is restored.
- `style_guard.py` adds `heading-shared`, `stat-shared` and `brand-primary`: 0 violations, 17 allow-list entries. `theme_contrast.py`: 0. Lint: 0 errors.
- Visual: 320/390/768/1440 across 7 themes and 5 surfaces, 0 sideways overflow. Inventory: info 0 missing, cards 0. Discover shows 26 "missing" items, all ranked 7-day content (most discussed, top hearts, trending vibe) that `/api/community/activity` no longer returns. That is data ageing, not UI removal.

## 2026-12-16 — Phase 17: design system round 2 (colour roles)
- New theme-aware `--warning`/`--success` tokens (plus `-foreground`) in all 34 themes, wired into Tailwind. Every hard-coded amber/emerald/green/yellow/orange/red/rose/fuchsia/sky class and hex value in components now uses tokens. Covered: kind pills, admin role/Supporter pills, password strength, admin status, holiday "live", notices.
- Roles: primary is interactive/selected only (185 non-interactive uses re-roled); secondary is time/place only (97 re-roled; Settings headings/icons are neutral); accent is celebration (streaks, XP/level, badges and "New", Hall of fame, quests, spotlight, challenge, standings, Supporter). `btn-secondary-cozy` is retired (7 uses moved to ghost).
- Rarity pills are outlined in every theme: an opaque tint, a coloured border and coloured text, with no extra ring.
- Theme values changed only to pass AA or make accent and pins distinct (`scripts/theme_fix_p17.py`): lightness first, the smallest hue rotation only for accents and pins. Light themes with coral/teal primaries now use dark button text instead of white (white failed AA).
- New `scripts/theme_contrast.py` (34 themes, 0 failures; table in `memory/product/phase16/coverage.md`). `style_guard.py` now also checks palette and hex colours and secondary/accent misuse (0 violations, allow-list 14).

## 2026-12-16 — Phase 16: design system round 1 (foundations)
- **Type scale:** seven tokens (`text-page/section/sub/title/body/detail/fine`) replace every `text-[Npx]` (209) and stock `text-xs…7xl` size (≈970) in `frontend/src`. 9–10px text rises to the 11px floor. Dialog titles and CTA headings use `text-section`.
- **Data font:** `font-vt323` is renamed `font-data` and admin `font-mono` is replaced with it. It now carries numbers and stats (profile tiles, level, standings rank, Discover stat values, leaderboard values, challenge totals, unread and admin tab badges, admin health/usage/latency values, rarity XP), kicker labels, and status/rarity pill text (`PILL_BASE`, admin `Badge`). All of it is normal case: `uppercase` and wide tracking were removed (169 places) and lowercase literals fixed ("Locked", "New", "Only 1 spotted", "Step 2 — render artwork", "Welcome back", admin "IP:/Agent:/Email:/Scope:", "Critical"). The footer and empty-state sentences moved to Nunito.
- **Buttons:** actions are rounded rectangles: `btn-*-cozy` plus `btn-sm/md/lg` (172 call sites resized) or `btn-icon`/`btn-icon-sm` for icon-only. That includes overlay close buttons, dismiss X's, the create FAB, back-to-top, admin row actions and share buttons (`SHARE_BTN`). `btn-toggle-cozy` and `btn-pill-cozy` merged into the one round `.pill-cozy` for toggles, filters and tabs. Covered: Garage/Community/Admin/Settings tabs, the Map layer filters, Filter & Sort chips, DiscoverChip, traits, route tags, reactions, visibility, location precision, style picker, Sign in/Register and Upload/Camera. Selected = `.is-on` or `aria-pressed`. Display pills no longer take hover/press styles. Cards, tiles, rows, swatches and menu items are marked `.tap-surface`.
- **Section headings:** one `.section-heading` (the Discover style) for Discover, Home, Settings, Profile, Admin and Events section titles.
- **Icons:** one icon per concept, with the dictionary in CODE_ATLAS "Design system". Synonyms replaced: Rss→Newspaper, AlertCircle/XCircle→AlertTriangle, CalendarClock/CalendarPlus/CalendarHeart→CalendarDays or Calendar, MessageSquare→MessageCircle, BellRing→Bell, MapPinned→MapPin, Wand2→Sparkles, PenLine→Pencil. Sparkles is now only on artwork/AI surfaces. Elsewhere it became Star (highlights), Megaphone/TrendingUp (What's New), PartyPopper (holiday and welcome), Award (badges), Mail/Megaphone/RotateCcw (settings), Lightbulb (support), Lock (secret theme), Target (spotlight), Info (demo banner) and Warehouse (share CTA). Each rarity level has its own icon (`rarityIcon`): Circle, Triangle, Diamond, Star, Crown, Flame, with no extra gem. Two icon sizes, `icon-sm` and `icon-md` (629 icons), plus `icon-art` for illustrations, and one stroke width (all `strokeWidth` props removed).
- **Emails:** `_shell`/`_btn` sizes moved onto the scale (15→14px body, 13→12px fine).
- **Guard:** new `scripts/style_guard.py` with allow-list `scripts/style_guard_allow.txt` (7 entries, each with a reason). It checks arbitrary/stock text sizes, `font-mono`/`font-vt323`, non-dictionary icons and Sparkles misuse, icon sizes and strokes, hand-rolled button radii and missing button sizes. Result: 0 violations.
- **Checks:** content inventories show 0 missing (info, cards; Discover only shows ranked-row tie swaps). The `p16_sweep.py` sweep at 320/390/768/1440 found no sideways scroll and no text under 11px. Theme spot checks are recorded in `memory/product/phase16/coverage.md`.

## 2026-12-16 — e2e browser self-heal
- `scripts/run_backend_tests.sh __e2e` now runs `yarn playwright install chromium --only-shell` before launching. That reinstalls the headless-shell build `@playwright/test` 1.62.1 needs (`chromium_headless_shell-1234`) whenever an environment restart removes it, and does nothing when it's already there. Run on the isolated backend: 15/15 passed, with no selector changes needed. Afterwards ports 3100/8021 were free and no `artgarage_test_*` DB was left.

## 2026-12-16 — One shared info-page divider style
- `InfoBlocks.jsx` now has one dotted divider style, `INFO_DIVIDER` (dashed, `border-border`), applied as `INFO_DIVIDER_TOP` / `INFO_DIVIDER_BOTTOM` with 2px width. The people row, the Manage section and the comments divider all use it. The comments divider now copies Manage exactly: it's a top border on the comments wrapper with `mt-8 pt-6`, replacing the earlier dotted `<hr>`. The computed style is identical to the people row and Manage (dashed, 2px, same colour). Checked at 390 and 1440 with the vehicle page scrolled to Comments.

## 2026-12-16 — Divider above comments on info pages
- New shared `InfoComments` slot in `InfoBlocks.jsx`: a full-width dotted `border-border` divider (`info-comments-divider`, mt-10/mb-8) directly above `CommentsSection`. Vehicle, route and event info pages all use it. The divider only renders with the comments, so it doesn't appear where comments are hidden (a guest viewing their own vehicle). Event photo comments are unchanged. Checked at 390 and 1440 on demo data: one divider per page.

## 2026-12-16 — What's New back button
- The What's New page has a "Back" link above the header, in the same style and position as the encyclopedia entry page's back link (`whats-new-back`). It goes back one step in history, or to Home (replacing the entry) when the page was opened from a direct link. Checked at 390 (direct link → Home) and 1440 (Map → What's New → back → Map).

## 2026-12-16 — Map copy: Scan → Capture
- Visible Map text now says Capture instead of Scan. The layer toggle reads "Captures", the empty-filter hint "try enabling the Captures or Routes filters", the nearby-list kind label "Capture", and the empty-state copy "tag a location on a capture". Identifiers, API params and testids are unchanged.
- Left on purpose: the signed-out empty state "tag a location when you scan" (it describes the scan action). The map has no legend, counts, tooltips or pop-up text that used Scan.

## 2026-12-16 — Batch 15: Map pop-ups open info pages over the map
- Vehicle pins, both yours and other members', now open the vehicle info page (`CommunityVehicleInfo`) over the map instead of going to Garage or Community. Closing it with X, Back or Escape leaves you on the map at the same view and zoom. Routes and events already opened in their drawers over the map; the unused `from` option is gone.
- Route and event pop-ups are trimmed to the image (route minimap or event cover, with stripes when there's no cover), the title, Driven by / Hosted by, and the date and time. Removed from routes: distance, time and weather. Removed from events: the type line, recurrence icon, Live chip, place and "View details". All three pop-ups share `MapPopupCard` (`components/MapPopups.jsx`), using the Fredoka title (two-tone for vehicles), `CardPerson`, and the secondary-accent `INFO_DATE_CLASS` date. The event pop-up stacks its date over its time so the host name has room.
- `/events/map` pins now include `cover_image` and the creator's id, name, picture and avatar frame.

## 2026-12-16 — Batch 14: share labels, route save → close
- The owner's Share button in Manage now reads **Share route** on the route info page, and the host's reads **Share event** on the event info page.
- After saving a route (recorded, drawn or imported, all through `RouteSaveDialog`), the Log/Draw page is replaced with Garage › Routes (`navigate(..., { replace: true })`) before the info screen opens. Closing it with X, Back or Escape now lands on Garage › Routes, and the route drawer behaves the same as before everywhere else. Checked by saving a drawn route as member.test: X at 1440, Back and Escape at 390 all landed on `/garage?tab=routes`, and the 3 check routes were deleted afterwards.

## 2026-12-16 — Batch 13: profile Rarest Finds, stat renames, stale admin alert, Garage pill
- Profiles (private and public): the "Rarest Find" stat box (`RarestFindCard`, removed) is replaced by a **Rarest Finds** section (`ProfileRarestFinds`, Discover section heading style). It shows the top 3 rated real vehicles, rarest first and then newest, as compact two-tone cards with rarity pills. Tapping a card opens the vehicle. The public profile never includes private vehicles, and the section is hidden when there are none. The API now returns `rarest_vehicles` (a list) instead of `rarest_vehicle`.
- Private profile: "Total Scans" becomes **Total Captures** (`stats.total_captures`, every collected record whether scanned or added manually, including unknown makes). "Routes Logged" becomes **Routes Driven**, which is the same count, just renamed.
- Admin "OpenAI moderation down" alert: it was stale. The alert came from a stored `ops_events` DOWN record (429 Too Many Requests, 2026-12-14 22:38 UTC), and a recovery was recorded 17 min later. The Overview and System tabs flagged any critical event among the latest 20, so the alert only cleared once newer events pushed it out of that list. `/admin/system-health` now marks integration DOWN events `resolved` when a later "recovered" event exists, and both tabs ignore resolved events. Test: `test_admin_ops_resolved.py`.
- Garage cards no longer show the Scanned pill. It stays on the vehicle info page.
- Tests: `test_profile_rarest_finds.py` (replaces `test_iter27_rarest_vehicle.py`), `test_admin_ops_resolved.py`, and `test_art_garage_frames.py` updated for the new field.
- Test fixes: removed `test_batch13_api_check.py`, a preview-only check that logged in as demo accounts and caused the 6 isolated-runner skips. Its coverage is folded into the two batch-13 tests, which now run through the API with unique `@example.com` users: non-admin 401/403, the `resolved` flag including a fresh DOWN after a recovery, and Rarest Finds cards opening via `/public/scan`. They now clean up users with `_run(_cleanup_user(e))`; the cleanup was never awaited before. `conftest` creates the shared accounts with a race-free upsert, which fixes the duplicate-key startup error when two xdist workers seed at once. It also exits unless `DB_NAME` is a throwaway `artgarage_test_*` DB, so tests can never touch preview data.

## 2026-12-15 — Similar heading icon + combined generation line
- The "Similar vehicles" heading icon is now `SquareStack` (`Copy` is the copy-to-clipboard icon in the admin and key-guide pages; `Blend` is the background Gradient tab), so Shapes only means type.
- Encyclopedia entry pages show generation and production years on one GitBranch line (`encyclopedia-detail-years`, e.g. "964 · 1989–1994", either part alone via the shared `generationLine`). The separate generation line is removed. The model page header has no generation/years line, and its version rows keep "Title (years)". `p13_checks` updated.

## 2026-12-15 — Encyclopedia follow-ups
- The body-style details line under the entry page title is removed (approved). Body Style now shows only in Specs.
- **Icon audit** of the entry page, model page, list cards, Similar vehicles, Spotted in the community and the encyclopedia filter menu: no other changes were needed.
  - Type lines use Shapes; per-type icons appear only on image placeholders and type filter options.
  - Generation and year-range lines use GitBranch; Spotted in the community's plain year uses Calendar.
  - Trim lines use Tag.
  - These pages have no traits, colour, Spotted-date or place lines.
  - Every line icon is primary via the shared `InfoDetail` / `CardDetail`.

## 2026-12-15 — Small batch 12: encyclopedia cards + pages
- **Type lines:** on encyclopedia cards, entry pages and model pages the type is now a shared `CardDetail` / `InfoDetail` line (Nunito + Shapes) instead of the Space Mono `TYPE_LINE_CLASS` line.
- **Entry page Specs:** a Body Style `InfoSpec` cell (`encyclopedia-spec-body-style`), hidden when empty. Generic "Body style/type" entries in the AI specs are hidden when it shows.
- **List cards** (fun fact removed, approved):
  - Single-version: type (Shapes), generation · years (GitBranch, e.g. "G-model · 1974–1989", either part alone) and trim (Tag), then the Fictional / Toy pills.
  - Multi-version: type, then one pill row with "N versions" followed by the Fictional / Toy pills.
- **Spotted in the community:** cards show the member's avatar + name (`CardPerson`; `/encyclopedia/community` now also returns `user_picture` / `user_avatar_frame`), and the heading no longer shows the member count.
- **Similar vehicles:** one GitBranch line reading "generation · years", either part alone. The endpoint already returned `generation`.

## 2026-12-15 — Version row titles carry the years
- On encyclopedia model page version rows, the production years are now in the title: "964 (1989–1994)", or "Carrera (1985–1991)" / "Standard (…)" when the title falls back. With no years the title shows alone. The separate GitBranch years line is removed. The Tag trim line stays when the trim isn't the title. Fictional and Toy rows use the same format.

## 2026-12-15 — Encyclopedia model page versions
- The generation headings and "Other versions" heading are removed (approved). All real versions are one list, newest production first (`encyclopedia-versions-real`). The "Fictional versions" and "Toy versions" headings stay (`encyclopedia-versions-fictional` / `-toy`).
- Version rows: the title (CardTitle) is the generation, falling back to the trim, then "Standard". Below it, `CardDetail` lines show the trim with `Tag` (when it isn't the title) and the production years with `GitBranch`. The thumbnail, fun fact and chevron are unchanged, and toy and fictional rows use the same format. No check scripts used the old `encyclopedia-generation-*` testids.

## 2026-12-15 — Route card details order + place
- On route cards, the Info line (distance · time · weather) now sits above the Driven line. The Driven line reads "Driven (date) · (place)" from the stored `place_name` (`route-place-*`), like the vehicle card's Spotted line, and shows only the date when there is none. No lookups. Route lists already return `place_name`, and cards only show routes the viewer may see, the same rule as the info page.

## 2026-12-15 — Batch 11 follow-ups
- **Dates:** the secondary accent is back, now built into the shared `INFO_DATE_CLASS` (`text-secondary hover:text-foreground`). It covers the Spotted / Driven dates on the vehicle and route info pages, Garage cards and route cards, and the event card date. The other batch-11 colour fixes stay.
- **Alignment:** the place link on the vehicle and route info pages is no longer an `inline-flex` box, which had shifted it off the text baseline. Its pin uses the shared `INFO_INLINE_ICON_CLASS` (inline, `align-[-0.15em]`), so the row icon, date, "·" and place sit on one centre line (measured within 1px at 320, 390 and 1440, including a wrapped line). The event page's place is plain text after the row icon, so it already lines up.

## 2026-12-15 — Small batch 11: route info details + details-line colours
- **Route info page:** the distance · time · weather line is now three separate lines, each hidden when empty:
  - Distance (`Ruler`, `route-detail-distance`)
  - Time (`Clock`, `route-detail-duration`)
  - Weather, using the existing weather-code icon map (`weatherIcon`: Sun / Cloud / CloudRain / CloudSnow…; `route-detail-weather`)

  The "Driven (date) · place" line stays above them. Route cards keep the single Info-icon line.
- **Details-line colours:** all lines now use the shared shades (icon primary, text from `InfoDetail` / `CardDetail`, muted `text-muted-foreground`).
  - New shared `INFO_LINK_CLASS` (clickable places) and `INFO_DATE_CLASS` (dates) in InfoBlocks.
  - Spotted / Driven dates on the vehicle and route info pages and the Garage and route cards were secondary-coloured; they are now the line colour with a primary hover.
  - The event card date was secondary-coloured and now uses the line colour.
  - Clickable places on all three info pages were full `text-foreground`; they now use the line colour via `INFO_LINK_CLASS`.
  - Second parts of the vehicle and route card lines ("· 1999 · Black", "· 34m · 15°C") were muted; they now match the line.
  - The event info page address was `text-foreground/70`; it is now the shared muted shade, as an xs second line.
  - The event card distance was `text-foreground/70`; it now matches the line.
  - The `CardDetail` sub line was `text-foreground/60`; it is now `text-muted-foreground`, like `InfoDetail` sub.

## 2026-12-15 — Small batch 10: Filter & Sort menus
- **No "All" in Traits, Vibes and Trim** (Garage + Community; approved). Nothing selected = no filter. Clearing the last pick and "Reset filters" still reset them (`defaultId` is kept for dirty/reset).
- **Art style:**
  - "All" becomes **"Any artwork"** (`__any__`: vehicles with artwork only).
  - New **"No artwork"** (`__none__`: photo-only, shown when there are any).
  - The two are mutually exclusive, and tapping one again clears it. Picking a specific style drops them and implies artwork.
  - Chips read "Any artwork" / "No artwork", and the `style=` URL param takes the new ids.
  - Backend: `core/filters.py` handles `style=__any__` / `__none__`. `/garage/style-counts` and `/feed/style-counts` gained an additive `no_artwork` count; `total` is the Any-artwork count. Test: `tests/test_art_style_artwork_filter.py`.
- `FilterSortMenu.toggleMulti`: `__any__` / `__none__` are exclusive and toggle off on a second tap.

## 2026-12-15 — Type icon reversal (owner decision)
- Discover Top Type is back to `Shapes` and Rarest Type back to `Gem`.
- The type line on the vehicle info page, encyclopedia entry and model pages and encyclopedia list cards now uses the generic `Shapes` icon.
- Per-type icons stay on image placeholders and in the Garage, Community and Encyclopedia type filter options.

## 2026-12-15 — Small batch 9: icon standardisation
- **Generation / production years → `GitBranch`:** vehicle info page generation line, encyclopedia detail years line, encyclopedia card and Similar vehicles year-range lines. Plain year lines use `Calendar` ("Spotted in the community" cards changed from CalendarRange).
- **Trim → `Tag`:** Garage and Community Filter & Sort trim options (were Award). The encyclopedia card's generation · trim line shows `Tag` when it has only a trim. The info page and encyclopedia detail already used Tag.
- **Route distance · time · weather line → `Info`:** route cards and the route info page (were Ruler).
- **Colour → `PaintBucket`:**
  - vehicle info page colour line
  - Discover Top Colour and Trending Colour
  - Garage Livery / Colour colour options; the Community menu now also gets PaintBucket for colours and Sticker for liveries, as in the Garage
  - the background picker's Colour tab
  
  `Palette` stays for artwork (art styles, render progress and similar). The scan result's Colour stat has no icon, so it is unchanged.
- **Type (owner decision):** each specific type shows its own `TYPE_ICONS` icon, falling back to Car.
  - Newly applied to Discover Top Type and Rarest Type (were Shapes / Gem), the Encyclopedia browser's type filter options, and the encyclopedia model page fallback (was Layers).
  - The info page type line, encyclopedia type lines and Garage/Community type options already did this.
  - `Shapes` is for generic "Type" references only. No current heading carries an icon: Filter & Sort section headings have none, and filter chips show no icons.
- **Traits → `Award`:** Garage trait options (were Tag), Community trait options (had none), Discover "Trending traits this week" (was Sticker) and the vehicle info page Traits section (was Tag). Trim keeps Tag.
- The background picker's Colour tab keeps PaintBucket (owner decision).

## 2026-12-15 — Small batch 8: vehicle details lines
- **Community and Garage cards:** the details line now has an info icon and reads type · year · colour (`vehicleCardParts`, year falls back to "Year unknown", missing parts skipped), e.g. "Car · 1999 · Black". Generation and trim are no longer on cards.
- **Vehicle info page:** the single details line is split into separate lines, each hidden when empty:
  - Type, with its `TYPE_ICONS` icon (falls back to Car)
  - Year, with Calendar ("Year unknown" fallback)
  - Generation · production years, with CalendarRange, e.g. "2nd generation (Phase II) · 1996–2002"
  - Trim, with Tag (the encyclopedia's trim icon)
  - Colour (incl. livery), with Palette

  The Spotted line and everything after it are unchanged. Testids: `info-type`, `info-year`, `info-generation`, `info-trim`, `info-color`.
- `p13_checks` / `p14_checks` were updated for the split lines.

## 2026-12-15 — Two-tone vehicle names beyond cards
- **Already two-tone, now using the shared `VehicleTitle` (drop-in, no visual change):** scan result title, vehicle info page title, map popup, artwork share page (`/s/…`) and garage share page (`/gs/…`).
- **Changed to two-tone, each at its existing size:**
  - The route info page "Driven in" vehicle (both the openable button and the "not available" state; the button's whole-name hover colour was removed).
  - The garage-share dialog's vehicle list.
  - The route-vehicle picker. The model is semibold primary and turns the row colour when highlighted, so it stays readable on the yellow highlight (`VehicleTitle` gained an optional `modelClassName`).
- Hall of fame tiles keep the "…" cut-off on phones (owner decision).

## 2026-12-15 — Shared two-tone vehicle title
- New shared `VehicleTitle` in InfoBlocks (make in the normal colour, model in the primary accent; inline, so the Fredoka header font comes from `CardTitle` / `CompactCard`). It is now used on every vehicle card:
  - Garage (`Gallery`) and Community (`FeedCard`) cards.
  - Discover › Hall of fame: Most loved, and Rarest finds (now make + model as the title; the separate make line is removed).
  - Discover › Most discussed vehicle tiles. `/community/activity` vehicle items gained additive `make` / `model` fields.
  - Scenes of the Week and the Scenes gallery.
  - Encyclopedia list cards, Similar vehicles cards and "Spotted in the community" cards.
  - The public profile's owned-vehicle tiles (caption changed from muted VT323 caps to the Fredoka two-tone title).
- Route and event tiles keep a single-colour Fredoka title. Encyclopedia version rows show the trim, not make/model, so they are unchanged. Discover stat boxes don't link to a vehicle, so they are unchanged.

## 2026-12-15 — Most loved tile titles
- In Discover › Hall of fame › Most loved, vehicle tiles are now titled with make + model, with the model in the primary accent ("Ford **Bronco**"), like other vehicle cards. `/community/top-hearts` vehicle items gained additive `make` / `model` fields.
- Route and event tiles already used the same Fredoka `CardTitle`. The Rarest finds row is unchanged (model as title, make below).

## 2026-12-15 — Small batch 7: Discover
- **By the numbers › Vehicles:** the "Vehicle types across the community" label and its type chips are removed (approved).
  - A new **Rarest Type** stat box (`stat-rarest-type`) replaces them, e.g. "Motorcycle · only 1 spotted": fewest spotted, ties A–Z, hidden with fewer than 2 types.
  - Tapping it filters Community › Feed › Vehicles to that type, as the chip did. It uses the existing type counts, so there is no new request.
- **Hall of fame › Most loved:** public events now rank in with vehicles and routes by hearts.
  - Backend: `/community/top-hearts?events=true`. It includes active, non-private, non-unlisted, non-locked events with hearts only, and has its own cache key.
  - Without the flag the list is unchanged (vehicles + routes), so Most Loved spotlight notifications, crowns, standings and spotlight flags behave as before.
  - Event tiles use `CompactCard`: cover or the striped placeholder, title and hearts. The date was removed in a follow-up (approved); Top upcoming events tiles and event cards still show it. They open the event info page, and `?panel=loved` / `?focusTile=` work for them.
- **Tests and checks:** new `tests/test_top_hearts_events.py`. `p15_checks.py` now checks the Rarest Type box instead of the type chips.

## 2026-12-15 — Small batch 6 follow-ups
- **Brand Spotters removed everywhere (approved):**
  - Removed the `spotters` board from `_compute_leaderboard_rows` and `_LB_KEYS`, so `/community/leaderboards` and `/community/standings/{id}` no longer return it. Also removed from Profile › Standings.
  - No links or notifications referenced it.
  - The "Brand Spotter" badge (`livery_5`, collect 5 liveried vehicles) is separate and stays; it never used the leaderboard.
  - Tests updated: `test_traits_spotters` now asserts the board is gone, and the board lists in five other tests are updated.
- **Trending Make:** ties are now broken A–Z (`$sort: {count: -1, _id: 1}`), like Trending Colour.
- **"Colour" in visible text:**
  - "Top Colour" (Discover) and "Livery / Colour" (Garage and Community filter menus and chips).
  - The scan result's "Colour" stat and the background picker's "Colour" tab.
  - The Holi and Carnival home-banner copy, and the style picker hint ("Recolours…").
  - The badges "Colour Splash" and "Full Spectrum" ("…different colours"), the Holi holiday badge "Colour Splash Cruise", and the "Colour Splash" scavenger hunt title.
  - Code identifiers, API params, DB fields, CSS and AI prompts are unchanged.

## 2026-12-15 — Small batch 6: Discover
- **Leaderboards:** the "Brand Spotters" tab is removed from Discover (approved). The backend `spotters` board stays for now, because Profile › Standings still shows it and links to it. That link now opens the default tab.
- **Trending this week:**
  - "Trending Brand" is renamed "Trending Make" (`stat-trending-make`). Tapping it opens Community › Feed › Vehicles filtered to that make: there was no make filter, so `/feed` gained a minimal `make` param (exact, any case), plus a FeedPage `filterMake` shown as a removable "Make" chip and `?make=`.
  - The "New this week" box is removed.
  - A new **"Trending Colour"** box (`stat-trending-color`) takes its place. It shows the most-spotted colour among vehicles added in the last 7 days, with "N this week", ties broken A–Z (`_trending_color_pipeline`). It is hidden when there is no data, and tapping it uses the existing Livery / Color feed filter.
  - "Top colour" in By the numbers is unchanged.
- **Tests:** `tests/test_feed_make_filter.py`.

## 2026-12-15 — Small batch 5: event cards + event info page
- **Event cards** (removals approved):
  - The "N interested" pill is gone. The count now sits in the footer beside the comment and heart counts, in the same style (people icon, `event-interested-count-*`). The Interested toggle stays.
  - The address line under the place name is removed.
  - Card dates read "Sun, Dec 20" instead of "SUN, DEC 20". `eventDateBadge` no longer uppercases, so the Top events tiles change too.
- **Event info page:** the "Details" section heading and wrapper are removed. Its lines (date/time, "your time", recurrence, location + address, link) now sit between the pill row and the action buttons as `InfoDetail` lines. The "View on map" button is removed; the location name, next to the line's pin icon, opens the event on the map.

## 2026-12-15 — Small batch 4: route cards + route info page
- **Route cards:** removed (approved) the vibe chips, the Map button and the "Driven in (vehicle)" line. In their place is a plain details line with a ruler icon: distance · time · weather (`routeStatParts`, missing parts skipped). The "Driven (date)" line, the Private pill and the "Driven by" footer with hearts stay.
- **Route info page:**
  - The same distance · time · weather line sits under "Driven (date)", replacing the distance, duration and weather pills.
  - The Drawn / Recorded / Imported pill now sits on its own line right under the route name, in the Scanned-pill style (new `InfoPill` tone `secondary`).
  - The "View on map" button is removed. The Driven line now ends with a pin and the place name ("Driven 1 day ago · San Francisco, CA"), which opens the route on the map under the old button's rule (public route or owner).
- **Route place name (approved):** `POST /routes` now looks up the start point once with `routes/geo.place_label`, the same lookup vehicles use, and stores `place_name`. A failed lookup saves the route without one and hides the place. A private route's place shows only where the route itself is visible. Demo routes have place names set in `demo_seed.py` and were re-planted.
- **Tests and checks:** new `tests/test_route_place_name.py`. `p11_checks` / `p13_checks` updated for the removed Map button and Driven-in line.

## 2026-12-15 — Share moves to Manage on info pages
- **Moved:** every Share button on the vehicle, route and event info pages has left the action row and now sits in the **Manage section** at the bottom. On vehicles that is Share artwork and Share photo (in their own row, `info-share-row`, above Owned / Delete); on routes and events it is Share (first in the Manage buttons).
  - Render artwork stays in the action row.
- **Style:** all of them now use `INFO_ACTION_CLASS` (`btn-ghost-cozy`) with a primary-coloured icon. The vehicle buttons were pill-shaped before.
  - The share menus open left-aligned from these buttons (new `menuAlign` prop on `ShareSpriteButton` / `ShareImageButton` / `ShareMenu`; the default is unchanged), so they stay on screen at 390px.
- **Still creator-only.** A creator always gets the Manage section: vehicle (owner), route (owner) and event (host) Manage was already shown to them. Other members see no Share.
- **Rules:** PRD and CODE_ATLAS now say "Share buttons are creator-only and live in the Manage section on info pages". The old "Share is the last action" rule and the "vehicle sharing sits right under the media" exception are removed. The InfoBlocks page-order note and the PRD info-page order are updated.
- **Checks:** no check script or e2e selector asserted the old share position, so none needed changing.

## 2026-12-15 — People row under the media
- On the vehicle, route and event info pages, the people row (credit + Heart) now sits right under the media: vehicle artwork/photo, route map or event cover. It comes before the title block, and an event without a cover shows it first.
- New shared order (InfoBlocks + CODE_ATLAS): media → people → title block → actions → sections → comments → manage. `PeopleRow` now has a dashed rule below it rather than above.
- The vehicle Render / Share artwork / Share photo buttons stay first among the actions. Comments are unchanged.

## 2026-12-15 — Small batch 3 (info pages)
- **Vehicle info page:** the "View on map" button is removed (approved). The clickable place name still opens the map. Route and event pages keep their map buttons.
- **People row moved up on all three info pages** (vehicle, route, event). The credit and Heart button now sit right under the title block and before the action buttons. Comments haven't moved.
  - New shared order (documented in InfoBlocks and CODE_ATLAS): media → title block → people → actions (Share last, creator-only) → sections → comments → manage.
  - `PeopleRow` spacing is tightened for its new spot.
  - The vehicle page keeps Render / Share artwork / Share photo first, per the PRD exception that vehicle artwork and photo sharing sits right under the media. A brief move of these buttons to the end was reverted.
- **Vehicle info page:** the Scanned, Toy and Fictional pills now sit on their own line right under the title (`info-kind-line`), Scanned first. The line is hidden when none apply. Rarity and spotlight pills stay in the pill row.

## 2026-12-15 — Small batch 2 follow-ups
- **Generation year range:** the details line on vehicle cards and the info page now adds the generation's year range, e.g. "2nd generation (1996–2002)" or "2nd generation (Phase II, 1996–2002)". The range is skipped when missing. On the info page the year span's testid is now `info-year-value`; the line keeps `info-year`.
- **"#N trending" route pill removed everywhere:** route cards, the route info page badge, and `trending_rank` / `trending_this_week` on `/routes/feed` and `/routes/{id}` (nothing else used them).
- **Map page:** both the trending routes widget (and its `?trending=` flash) and the new "Most loved routes" section are removed. `MostLovedRoutes.jsx` is deleted. The Most loved sort stays in the Filter & Sort menus.
- **Trending routes removed completely (approved):**
  - Removed the `/routes/trending` endpoint, its `_trending_ranked` helper, `notify_trending_route`, and the `trending` → spotlight preference mapping.
  - No badge, quest or settings toggle depended on it. The shared "Community spotlights" toggle stays for the other spotlight notifications.
  - Existing `trending` notifications in the database are left untouched. They still render with the generic layout and list under Spotlights, because that filter keeps the legacy `trending` type.
- **Tests and checks:**
  - `test_phase14.py`: trending test removed.
  - `test_get_route_trending_rank.py`: deleted.
  - `test_iter55_*`: rank and endpoint tests removed.
  - New `test_trending_removed.py`: the endpoint returns 404, and a legacy notification still lists.
  - `p14_checks.py`: now checks that no trending pill shows, and that the details line starts with the type.
  - Targeted run: 8 passed.

## 2026-12-15 — Small batch 2
- **Most loved sort:** a "Most loved" option (`sort=hearted`) now appears in every vehicle, route and event Filter & Sort menu: Garage vehicles, routes and events; Community feed, Routes and Events. Events' "Most hearted" is renamed to "Most loved". Garage events gained a Sort section (Soonest / Most loved).
  - Backend: `services/reactions.most_loved_page` orders a query by heart count, newest first on ties, then pages it. Used by `/garage`, `/feed`, `/routes` and `/routes/feed`. Tests: `tests/test_most_loved_sort.py`.
- **Map:** a "Most loved routes" section below the map, using the Discover heading and a horizontal row of `CompactCard`s with route minimaps. It reuses `/routes/feed?sort=hearted`, shows hearted routes only, and is hidden when there are none. Tapping a card opens the route.
- **Vehicle cards + info page:** the separate type line is removed. One details line now reads type · year · generation · trim · colour, skipping missing parts. The info page's generation · year-range pill and its separate trim are removed (approved). "N generations collected" stays. Encyclopedia pages are unchanged.
- **Pills:** rarity and spotlight pills now use the shared pill sizes (`PILL_SIZE` sm on cards, md on info pages). Rarity text is normal case ("Epic", not "EPIC") and keeps its tier colours.

## 2026-12-15 — Small batch 1
- **Home header:** the greeting pill and the Level pill now share one row, with the Level pill pushed right. The row only wraps when the two can't fit side by side (e.g. "Burning the midnight oil" at 320px). No overflow. `home-stats-strip` is now that row.
- **Log a route:** the entry page shows the daily route quest, using the same `DailyQuests only="route"` card as the vehicle quest on Capture, placed under the first-use tip. Data comes from the existing `/quests/today`; no backend change.
- **Route copy:** wording that pointed to the old Explore feed now says Community › Routes: the save-dialog Public/Private hints, the Private toggle toast on route detail, and the Log-a-route tip.

## 2026-12-15 — Discover Section Jump Bar
- A sticky row of shortcut chips sits at the top of Discover, just under the header: Leaderboards, Highlights, Trending, Coming up, By the numbers, Hall of fame.
  - Only sections that are on screen get a chip. Empty sections stay hidden, and so do their chips.
  - The bar stays pinned under both header sizes. The chip for the section in view is highlighted (`aria-current`); at the top that's the first chip, and at the page end it's the last.
- Tapping a chip scrolls smoothly so the section lands below the header and the bar (sections keep their `scroll-mt`). With reduced motion on, it jumps instantly.
- The bar reuses `DiscoverChip`, which gained an `active` state and an optional count. On phones the row scrolls sideways, with no page-level sideways scroll.
- `?panel=` and `?focusTile=` deep links are unchanged.
- Checks: lint 0 errors; `scripts/info_review/p15_jump_checks.py` 22/22 at 390 and 1440 (each chip, sticky bar, active highlight, overflow, reduced motion, `?panel=loved`). Demo data kept.

## 2026-12-15 — Phase 15: Discover reorganised (REQ-174–184)
- **Structure:** the single Community Pulse box is replaced by six standalone sections, all using the "Top upcoming events" heading style and one 40px gap. In the owner's order:
  1. **Leaderboards:** the seasonal board first while one is active, then the tabbed boards. They share one `LeaderboardRow`, including the pinned "You" row.
  2. **This week's highlights:** Scenes of the Week, Most discussed this week, Most loved event photo.
  3. **Trending this week:** brand, New this week, vibes, traits, art styles chart.
  4. **Coming up:** Top upcoming events.
  5. **By the numbers:** Vehicles / Routes / Community sub-headings. The vehicle types sit under Vehicles.
  6. **Hall of fame:** Rarest finds and Most loved, as horizontal rows of Phase 13 `CompactCard`s. Rarest cards show the model as the title with the make below.
- **Layout rules:**
  - One chip style (`DiscoverChip`) for vibes, traits and types. The rarest type keeps its highlighted chip, and the "Rarest type: X · only N spotted" line is removed (approved).
  - Sections and sub-groups with no data are hidden, including stat cards with no value.
  - Most discussed uses the same compact cards. The event photo uses the shared card style.
- **Behaviour kept:**
  - Every click and every existing fetch. `CommunityPanel` now hosts `SceneShowcase`, `CommunityActivity` and `TopEventsRow`, so FeedPage no longer renders them, and no new API calls.
  - Deep links `?panel=rarest|loved|seasonal|leaderboards` and `?focusTile=`. The panel scroll now re-aims for ~4s while the sections above it load.
- **New file:** `components/DiscoverBlocks.jsx` (`DiscoverSection`, `DiscoverGroup`, `DiscoverChip`, `LeaderboardRow`, `DISCOVER_SECTIONS_CLASS`).
  - `CompactCard` passes extra props (aria and prefetch handlers) and gained `COMPACT_ROW_CLASS` / `COMPACT_ROW_ITEM`.
  - `CompactThumb` gained `contain`.
- **Checks:**
  - Discover inventory (`scripts/info_review/discover_inventory.py`) on the demo data at 1440 and 390, signed in and out: 0 real items missing (`test_reports/phase15/discover_diff_final.md`). The approved line is removed. The "Community Pulse" box title went with the box (REQ-176). The remaining differences are count ties the API orders differently on each call.
  - `scripts/info_review/p15_checks.py`: 72/72 at 320/390/768/1440, signed in and out.
  - Lint: 0 errors. No e2e selectors were affected.

## 2026-12-15 — Duplicate removals D-1–D-8 (owner-approved)
- **Vehicle cards and the vehicle info page:** the type line (`TypeLine`, `lib/kind.js`) shows just the vehicle type.
  - The year stays in the details line, with "Year unknown" as the fallback.
  - Toy/Fictional stays as its coloured pill.
  - The unused `typeLine()` text helper is removed.
- **Garage card:** the Located/Approx tag shows only when there's no stored place name (D-5).
- **Event card:** with no cover, it shows a plain striped pattern instead of the type icon (`event-cover-placeholder-<id>`, D-6).
- **Encyclopedia:**
  - Model page: the details line is "Spotted by N members" only (D-7). The "N versions in the encyclopedia. Pick one to read more." text and `encyclopedia-model-count` are gone.
  - Entry page: the "Spotted in the community · N members" heading replaces the separate "Spotted by N members" line (D-8).
- **Checks:**
  - `p13_checks.py` JRN-123 now expects a type-only info line, with the year in `info-year`.
  - `p14_checks.py` gained D-1–D-8 checks: 52/52 at 1440 and 390 on the demo data.
  - Lint: 0 errors.
  - No e2e spec referenced the removed text.
- Approvals are recorded in `product/phase14/duplicates.md`.

## 2026-12-15 — Phase 14: approval rule, preview demo data, place and trending on cards (REQ-160–173)
- **Rule:** "No existing content may be removed without the owner's approval" replaces the old no-removal rule in the PRD, CODE_ATLAS and the phase 10/13 docs.
  - Duplicate-information report for approval: `memory/product/phase14/duplicates.md` (8 items). Nothing was removed.
- **Preview demo data:** `scripts/demo_seed.py plant|clean`, with placeholder images drawn locally by `scripts/demo_images.py` (no AI, moderation or email calls).
  - 5 demo members (`demo-{ava,ben,chloe,dev,emi}@example.com`; the password is in test_credentials.md). member.test and admin.test take part too.
  - It seeds 17 vehicles, 18 encyclopedia entries (grouped 911), 5 routes (3 trending), 6 events in every state, check-ins, photos, a host recap, comments, hearts, follows, notifications and 3 admin reports.
  - Preview-only guard. Re-running replaces the previous copy. `clean` deletes every demo record and image and restores the two test accounts.
  - `seed_info.py clean` now skips demo notifications.
- **Place on cards:** new vehicles store `place_name` once at save, with no error if the lookup fails. Garage and Community cards show "Spotted (date) · place", or "near place" when the location is obscured. There are no per-card lookups.
- **Trending on cards:** the route feed includes `trending_rank`, so Community route cards show "#N trending" with the same N as the info page.
- **Tests:**
  - `tests/test_phase14.py` (place stored, obscured, failed lookup; trending card = info page). The isolated test server stubs the reverse lookup.
  - Browser checks: `scripts/info_review/p14_checks.py`.

## 2026-12-15 — Phase 13 close-out: isolated frontend e2e
- e2e sign-up helper (`frontend/e2e/helpers/auth.js`) now uses `@example.com` addresses only (was `@pixelgarage.io`).
- `scripts/run_backend_tests.sh __e2e`: runs `yarn e2e` against the isolated test backend: throwaway DB, moto S3, FAKE_AI and a dummy Resend key, plus a dev server on :3100 pointed at it. Everything is torn down afterwards, including the dev server and the DB. The README is updated.
- Result: 15/15 specs passed. No spec changes were needed for the Phase 13 card markup.
- Dropped two leftover `artgarage_test_*` databases from earlier aborted runs.

## 2026-12-15 — Phase 13 Step 1: cards and encyclopedia match the info pages (REQ-140–159)
- **Card building blocks** in `InfoBlocks.jsx`:
  - New blocks: `CardTitle`, `CardDetails`/`CardDetail`, `CardPills`, `CardFooter`, `CardPerson`, `CompactCard` (+ `COMPACT_GRID_CLASS`), `CARD_ACTION_CLASS` and `TYPE_LINE_CLASS`.
  - `InfoPill` gained `size="sm"`.
  - `InfoSpec` is now the one spec cell shared by vehicle and encyclopedia Specs.
  - `KindPills` and `ScannedTag` use the shared pill shape (`PILL_BASE` / `PILL_SIZE`) and take a `size`.
  - `CardCredit` is built on `CardPerson`, and route tags are `InfoPill`s.
- **Vehicle cards (Garage + Community):**
  - Order: media → title → type line → "year · colour" ("Year unknown" fallback) → "Spotted (date)" → pills (rarity, Toy/Fictional, spotlight) → footer.
  - Garage keeps Owned, Private, Scanned and Located/Approx, now shared pills.
  - The Community footer credit now reads "Spotted by", and the cards are no longer a fixed `h-80`.
  - Spotted lines show the date only. The place name needs a reverse-geocode call per card, so it stays on the info page.
- **Vehicle info page:** shows the type line (`info-type-line`).
- **Route card:** "Driven (date)" and "Driven in (make model)" lines; Private, distance, duration, weather (temp · label) and "#N trending" (when the list has it) as icon pills; tags; a small ghost Map button; "Driven by" footer.
- **Event card:** "date · time" and location/address lines; type, Ended, Live, repeat, Private and "N interested" pills; recap and description kept; "Hosted by" footer with comments, photos, hearts and the Interested toggle.
- **Event info page:** Live and Private pills, with the same rules as the cards (`LivePill` is exported from `EventCard.jsx`).
- **Top events tile:** cover → title → date line → hearts pill (+ photo count).
- **Encyclopedia:**
  - List card: shared card style; type line; years and generation · trim lines; Toy/Fictional and "N versions" pills; fun fact.
  - Entry page: `InfoTitle`, type line, icon lines (years, generation, trim, body style, spotted-by), Toy/Fictional pills. Sections run About → Specs (`InfoSpec`, "estimated" kept) → Garage Lore → Spotted in the community → Similar vehicles.
  - Model page: same title block; "Versions" section with the generation groups → Spotted → Similar last.
  - Similar and Spotted cards are `CompactCard`s (thumbnail, make + model, year; Spotted keeps the spotter).
  - Back links are unchanged.
- **Checks** (`scripts/info_review`):
  - The content inventory (`card_inventory.py` + `inventory.py`, seeded by `seed_info.py` + `p13_seed.py`) shows 0 missing for cards/encyclopedia and 0 for info pages. 6 strings count as kept because they were split into parts that are all still present (see `test_reports/phase13/cards_diff.md`).
  - `p13_checks.py`: 108/108 (JRN-121–133 at 1440/390; layout at 320/390/768/1440, signed in and out).
  - Lint: 0 errors.
- **Seed fix:** `p13_seed.py`'s toy entry uses `type_key: "diecast"`, which is how the app marks toys.

## 2026-12-15 — Similar vehicles at the bottom, thumbnails, Body style filter, shrinking header
- **Similar vehicles:** the section now sits at the very bottom of the encyclopedia entry and model pages.
  - Cards show a thumbnail instead of the body-style pill: the newest community artwork of that model, else its newest photo. This reuses `_representative_images` from the encyclopedia list, so there are no AI calls.
  - With no image, the card shows the app's type-icon placeholder (`SimilarVehicles.jsx`, `GET /api/encyclopedia/similar` now returns `image`).
- **Body style filter:** a "Body style" section was added to the Filter & Sort menus for Garage › Vehicles, Community › Feed › Vehicles and Community › Encyclopedia (`lib/bodyFilter.js`).
  - Vehicles get their body style from their make + model's encyclopedia entry. Encyclopedia rows use their own.
  - When the filter is on, anything without a body style is left out; when it's off, nothing changes.
  - Like Rarity and Kind, the section stays hidden until something has a body style.
  - Backend: `body=` on `GET /api/garage`, `/api/feed` and `/api/encyclopedia`, plus `GET /api/garage/body-counts`, `/api/feed/body-counts` and `/api/encyclopedia/body-counts` (`core/filters.body_cond` / `body_counts`). The other facet counts don't narrow by body style.
  - There is no backfill: in the preview, 1 of 1 encyclopedia entries and 0 of 0 vehicles had no body style.
- **Shrinking header:** after 64px of scrolling, the header slims down. The vertical padding goes from 12 to 6px, the logo from 36 to 28px and the wordmark one size down. It returns to full size above 8px; that gap stops it flickering.
  - The animation lasts 200ms and is off for reduced motion.
  - `--app-header-h` follows the height through the existing ResizeObserver, so sticky sub-navs and toasts stay flush. The header exposes `data-slim`.
- **Tests:** `tests/test_phase12.py::test_body_style_filters_and_similar_images`. Browser seed data is in `scripts/info_review/p12b_seed.py seed|clean`.

## 2026-12-15 — Header wordmark stays on one line
- The "Art Garage" wordmark no longer wraps.
  - The logo link and the right cluster (bell and avatar) no longer shrink, and the wordmark is `whitespace-nowrap` (`data-testid="header-wordmark"`). It is slightly smaller below 360px.
  - Between 768 and 1023px, the header padding and the desktop nav gaps are tighter so the nav fits without horizontal scroll. At 1024px and wider the layout is unchanged (`Layout.jsx`, `CreateMenu.jsx`).

## 2026-12-15 — Phase 12: top events, similar vehicles, host recaps
- **Top events:** Discover has a "Top upcoming events" row: up to 5 public events in the next 30 days, most hearts first and sooner on ties. It is hidden when empty, and each event opens the info shell (`components/TopEventsRow.jsx`, `GET /api/events/top`). The Events list has a "Most hearted" sort (`GET /api/events?sort=hearted`).
- **Similar vehicles:**
  - The encyclopedia info call now also asks for `body_style`, one of `services.ai.BODY_STYLES`, in the same Gemini request (no extra call). It is validated by `parse_body_style` (invalid → empty) and stored on the entry.
  - Existing entries get it when they are next regenerated; there is no backfill.
  - Entry and model pages show a "Similar vehicles" section with up to 6 models, ranked by body style, type, overlapping years and make, falling back when there's no body style (`GET /api/encyclopedia/similar`, `components/SimilarVehicles.jsx`).
- **Host recaps:**
  - On ended events the host gets "Add recap" in Manage: a note of up to 280 chars, moderated, plus up to 4 attendee photos (`PUT` / `DELETE /api/events/:id/recap`, `components/EventRecapEditor.jsx`).
  - The recap replaces the automatic one on the info page and the card, and chosen photos that are later deleted drop out.
  - The first publish notifies interested members once per event. Edits and re-publishing stay quiet, via the `recap_notified` flag and the dedupe key `event_recap:<event>:<user>`.
- **Tests and checks:** backend tests in `tests/test_phase12.py`; browser checks for JRN-112..120 in `scripts/info_review/p12_checks.py` (seeds and cleans its own data, including the notification dedupe ledger).

## 2026-12-15 — Preview test-residue cleanup + e1_tests teardown hardening
- `scripts/purge_tscheck_users.py` deleted 23 leftover users (`^tscheck-(member|admin|p11-plain)-.*@example\.com$`) through the Admin delete-member path. They owned 0 vehicles, 0 routes and 0 events. It also removed the 3 security_events / login_attempts rows for a `tscheck-<hex>` email. 0 tscheck users are left.
- `backend/e1_tests/conftest.py`:
  - The session member/admin are now created inside the session fixture, not at import.
  - Cleanup runs in `finally` and again at exit (atexit backstop).
  - Teardown also removes the session users' reactions, event interest, security events and login attempts.

## 2026-12-15 — Info actions: Interested button style, creator-only Share
- The event "Interested" button now uses the same button as Add to calendar / View on map (`INFO_ACTION_CLASS`). Interested is shown by a filled star and the "Interested" label (`aria-pressed`). The event card's Interested chip now uses `btn-pill-cozy` with the same star cue instead of the orange toggle fill.
- Share on route and event info shows only to the creator, as the last main action (vehicles already worked this way). Shared links are unchanged. The route sign-up nudge copy was adjusted to match. PRD has a new standing rule.

## 2026-12-15 — Fix: deleted "Driven in" vehicle shows "not available" straight away
- `GET /api/routes/:id` sets `vehicle_unavailable` when the linked vehicle no longer exists (the make/model snapshot is kept), so the route opens with the "Vehicle not available" card instead of switching after a tap. Test: `tests/test_phase11_info_links.py`.
- PRD: new standing rule for verification (light checks by default).

## 2026-12-15 — Phase 11 (Round B): info page gaps and links
- **Event hearts:** members can heart events in the People row and on event cards. This uses the same reactions model, no-self-heart rule and rolled-up "New heart!" notification (linking to `/events/:id`) as vehicles and routes. Deleting an event removes its hearts. `GET /api/events` and `GET /api/events/:id` now return `reactions` + `my_reaction`.
- **Route "Driven in":** the vehicle opens on top of the route in the shared shell. Others' vehicles open in the Community view, your own in the Garage view with owner tools, and Back returns to the route. `context/VehicleDrawerContext.jsx` provides `openVehicle(id, { own })`. A private or deleted vehicle shows a "not available" card; for private vehicles the route API now sets `vehicle_unavailable` for non-owners.
- **Encyclopedia:**
  - The Garage vehicle info now shows "Encyclopedia entry" whenever an entry exists. `GET /api/garage/:id` now returns `has_encyclopedia` and hearts, and the info page also counts an entry written while it is open.
  - Entry pages (model and version) have a "Spotted in the community" section listing up to 12 newest public vehicles of that make/model, filtered to the entry's year range on version pages. Each opens in the shell; "See all in Community" opens the filtered feed. Backed by the new `GET /api/encyclopedia/community`.
- **Events:** signed-out visitors see the sign-up nudge. Hosts get the event visibility picker in Manage (same options as the event form via the shared `EVENT_VISIBILITY_HINTS`), and changes save immediately.
- **Phase 10 follow-ups:**
  - Closing Report returns keyboard focus to its Report button on all three types (`FocusLayer` restores focus).
  - Your own vehicle's People row shows "Spotted by" + your name.
  - The route action now reads "View on map".
  - Desktop info panels are portaled, so Escape closes the top one when a vehicle and a route are stacked.
- **Housekeeping (preview):** `scripts/purge_tscheck_members.py` deleted the leftover `tscheck-member-*@example.com` users through the Admin delete-member path. Those were 11 users, owning 0 vehicles, routes and events. `scripts/purge_tscheck_admins.py` then deleted the other 11 (`^tscheck-admin-.*@example\.com$`), also owning 0 / 0 / 0.
- e2e: the encyclopedia spec's catch-all mock now answers `/api/encyclopedia/community` with a list and asserts the empty "Spotted in the community" state.
- **Checks:**
  - Inventory vs the Phase 10 after-inventory: 0 missing; the "Map" → "View on map" rename is allowed (`test_reports/info_unify/phase11/`).
  - New scripts: `scripts/info_review/p11_checks.py` (JRN-100..110) and `p11_encyclopedia_empty.py`.
  - New backend tests: `tests/test_phase11_info_links.py`.

## 2026-12-15 — Phase 10 Part 2: one layout for vehicle, route and event info (no content removed)
- All three info pages now use the same order: media → title (title, details line, pills) → main actions → content sections → people row → comments → Manage. They are built from shared blocks in `components/InfoBlocks.jsx`: title, details line, pill, section heading (icon + sentence case), "View on map" button, People row ("Spotted by" / "Driven by" / "Hosted by" + hearts), Manage section.
- Vehicle: View on map and Encyclopedia entry moved up into the main actions. Blurb + summary sit under "About this vehicle", specs under "Specs". Owned / Report / Delete are in Manage.
- Route: Report moved into Manage. The vehicle card is its own "Driven in" section. The credit reads "Driven by", and hearts moved to the People row.
- Event: the cover is now the media, type / Ended / interested are pills, and View on map is in the main actions. When, your time, recurrence, location and link sit under "Details"; Description, Photos and Check-in each have a heading. Edit / Delete / Report are in Manage.
- Phones: vehicle info now opens in the same pull-up drawer as routes and events, so it can be swiped down too. Back, Escape, backdrop and focus behave as before, and inner layers (image pop-out, Report, render screen) close one at a time.
- Fixed: keyboard focus inside the Report dialog / render screen when they open over a phone drawer (`components/FocusLayer.jsx`; `@radix-ui/react-focus-scope` pinned to the copy Radix already uses). Escape and focus traps now act on the top layer only (`lib/openDialog.js` `dialogAbove` / `isAbove`).
- Removed `backend/e1_tests/test_tscheck_p10_info_shell.py` (left by the Part 1 test run). It used hard-coded ids from preview data, so it always fails in the isolated suite; the same flows are covered by `scripts/info_review/` checks and the backend tests.
- Content inventory before/after (14 variants × 1440/390, now including a plain second member): 0 missing (`test_reports/info_unify/part2/inventory_diff.md`). One label replacement is documented there: the route's "Driver" became "Driven by" (REQ-113).

## 2026-12-15 — Phase 10 Part 1: one info shell for routes and events (no content removed)
- New `components/InfoShell.jsx`: centred panel with X over the page on desktop (the vehicle overlay's look), the Vaul pull-up drawer on phones (switches on resize). Back, Escape (top layer only), backdrop and X close it; swipe-down on phones.
- Routes and events now open in the shell on desktop too (before: a separate page). `/routes/:id` and `/events/:id` links open the shell over the routes / events list (`?photo=` deep links still work), so the phone tab bar no longer covers the event page and Community activity's event links land in the shell.
- Fixed: closing a route while its map was zooming threw a Leaflet error (`RouteMap` now finishes the zoom before unmount). Check: `scripts/info_review/map_close_check.py`.
- Vehicle info: phone/desktop layout now reacts to resize; opening one of its routes stacks the route over the vehicle and Back returns to the vehicle.
- Content inventory before/after (11 variants × 1440/390): 0 items missing (`test_reports/info_unify/inventory_diff.md`). Tooling in `scripts/info_review/`. Part 2 (section order, shared blocks, vehicle sheet on Vaul) handed off in `memory/product/phase10/part2_handoff.md`.

## 2026-12-15 — Copy tweaks: streak chips at 0, storage widget counts
- Home hero streak pills toggle their explainer: tap/click (or Enter/Space) opens, the same again closes, the other pill switches, Escape / tap outside / Tab away close; focus alone no longer opens it (on touch a tap focused and clicked, so the 2nd tap reopened). `aria-expanded` follows.
- Home hero: a 0 streak chip now reads as one phrase, "Start a spotting streak" / "Start a quest streak" (label style, no bold value); non-zero stays "Spotting streak **3 days**". Profile tiles and the streak banner never used that pattern.
- Admin → System "Storage and usage": singular/plural via new `plural()` in `lib/utils.js` ("1 doc"/"2 docs", "1 file"/"2 files", "1 token"); Object storage header is just "(N files)" (no "images ·").
- Fix: env limits with thousands separators (e.g. `RESEND_MONTHLY_LIMIT=50,000`) were ignored, so Resend showed "used" only; `_int` now accepts "50,000" / "2_000_000". Resend now shows 1.4 % (691 of 50,000).

## 2026-12-15 — GitHub testing turned off (owner decision)
- Deleted `.github/workflows/` (backend-tests.yml, frontend-checks.yml, frontend-e2e.yml) and the empty `.github/`. Local tooling stays: `scripts/run_backend_tests.sh`, `backend/tests`, `backend/e1_tests`, `frontend/e2e`, `yarn lint`. README, CODE_ATLAS, PRD (standing rule: no GitHub Actions / CI — don't re-add) and "CI" wording in comments/test docstrings updated to "the test runner".

## 2026-12-15 — Removed six unused website source files (internal)
- Deleted `components/SpriteToggle.jsx`, `components/WallpaperSaveButton.jsx`, `lib/carData.js`, `lib/share.js`, `hooks/use-toast.js` and `constants/testIds/` (auth.js, index.js). Nothing imported them, including e2e specs and dynamic imports. Build OK (JS unchanged, CSS 31.95 → 31.94 kB gzip), lint clean, Home/Garage/Community smoke at 1440/390 with no console errors.
- Refreshed the header comment of `.github/workflows/frontend-e2e.yml` (current spec list; no subscribe/Paddle page).

## 2026-12-15 — Website add-ons cleanup (internal, no visible change)
- `frontend/package.json`: 82 → 45 packages (dependencies 66 → 31, devDependencies 16 → 14). Removed 37 unused ones, incl. `@paddle/paddle-js`, 18 `@radix-ui/*` packages, form/date/chart/command libraries and leftovers (`cra-template`, `lodash`, `autoprefixer` — Tailwind v4 handles prefixes). Removed 33 unused shadcn files in `src/components/ui/` together with their packages.
- `yarn.lock` regenerated with yarn (11,724 → 11,123 lines); `yarn install --frozen-lockfile` passes from a clean `node_modules`, a second install leaves it unchanged.
- Build: JS bundles byte-identical (main 581.69 kB + chunk 338.37 kB gzip, same hashes); CSS 34.7 → 31.95 kB gzip (classes only used by the deleted ui files). `yarn lint` clean. Smoke check of 19 pages at 1440/390: no console errors, screenshots unchanged.
- e2e: `scan-and-garage.spec.js` was stale (missing `test_reports/car.jpg`, and new members can't AI-scan without their own key) — now uses the committed fixture and the "Enter details myself" path, then confirms Collect. All 15 specs pass against an isolated test backend (fake AI, no real OpenAI). Removed the stale Paddle env vars from `.github/workflows/frontend-e2e.yml`.

## 2026-12-15 — Style pass on Phases 7–9 (no functional changes)
- Added a "Style conventions" section to CODE_ATLAS (casing, one statement per line, "·" only between numeric metrics, number/date formats, admin row and alert patterns, tone, email layout).
- Admin → System: the separate "Usage limits" card is gone; OpenAI moderation and Resend are now rows inside the existing storage widget (renamed "Storage and usage") with its exact header/bar/detail-row styling (Resets, Today, 7-day average, Requests, Last checked; admin-key and rate-limit notes as their own sentences). Usage warnings now use the same `AlertBanner` as the critical ops banner, with plain-sentence copy. Resend's % uses `RESEND_MONTHLY_LIMIT` at display time.
- Home hero chips read "Spotting streak **3 days**" / "Start a streak"; the tap/focus detail is "Best spotting streak: 3 days" plus one sentence on what counts. Profile tiles show "Best: 3 days". The streak banner lists each streak as its own sentence ("Collect a vehicle before midnight to keep your 3-day spotting streak.").
- Weekly health email: intro line, green "All services were healthy all week" or red "… is down now" boxes, headed tables (Service | Past 7 days; Service | Used | Resets), and each usage warning as its own box with plain sentences. Add-ons section unchanged.
- Before/after screenshots: `/app/test_reports/style_review/` (before_*/after_* at 1440 and 390).

## 2026-12-15 — Phase 9: combined Monday "Weekly health update" email
- The Monday 09:00 UTC admin email is now one "Weekly health update": Service health first (Database, Object storage, Cache (Redis), Email (Resend), Content checks (OpenAI moderation) — "Healthy all week" or "N outages, total downtime Xh Ym" over the past 7 days from `ops_events` DOWN → recovered pairs, clipped to the window; an unrecovered DOWN shows "Down now (since …)" at the top), then usage limits & space (Phase 7/7b readings incl. OpenAI month-to-date, DB/object storage %), then the unchanged add-ons (dependency) report.
- Subject states the result: "Art Garage weekly health: all healthy" / "… N issues" (N = services with an outage + active usage warnings; "· N vulnerable add-on(s)" appended when any).
- Automatic send is production-only (preview returns `preview_no_auto_send`); the once-per-ISO-week claim in `dep_report_state` is unchanged. The admin "Email report" action (Admin → Dependencies, `POST /api/admin/dependencies/send-report`) sends the combined email to ADMIN_INBOX from any environment. The OpenAI reading is only refreshed if the stored one is > 1 h old.
- OpenAI row now uses `OPENAI_MODERATION_MONTHLY_BUDGET` at display time (no new usage read needed when the budget changes): currently 55.6 % → green.
- First real send from preview (2026-12-15 00:55 UTC, delivered): "Art Garage weekly health: 3 issues" (Object storage 1 outage 1h 16m, Redis 1 outage 1h 22m, OpenAI moderation 1 outage 17m — preview's own heartbeat events).
- Tests: `tests/test_weekly_health_email.py` (12, seeded ops_events + mocked email/report): Q-19 counts/durations incl. repeat DOWN alerts and window clipping, Down-now ordering, subject, combined layout, Q-20 one per ISO week, preview no auto-send, member 403. Existing weekly-claim test now runs in production mode.

## 2026-12-15 — Phase 7b: OpenAI early warnings via the Admin usage API
- New `OPENAI_ADMIN_KEY` (read usage only): month-to-date moderation tokens/requests from `GET /v1/organization/usage/moderations` (1-day buckets, paginated). Production reads hourly in the background; preview reads when Admin → System loads, at most once per hour (cache shared via the stored check time). Never used for anything else; moderation itself is never called to test.
- OpenAI row: month tokens vs `OPENAI_MODERATION_MONTHLY_BUDGET` (default 100000), same 80 / 95 % rules, reset = 1st of next month; shows requests and today vs the 7-day average. Yellow "Unusual spike" when today > 5× the previous 7 days' average and ≥ 2,000 tokens. Missing/401 key → "Admin key missing/invalid", 429-only behaviour.
- Resend % now live via `RESEND_MONTHLY_LIMIT` (owner set 50000, Pro; no daily limit).
- First real read (preview, 2026-12-15 00:46 UTC): **1,112,515 tokens / 8,950 requests month-to-date** (~140k tokens/day over the last 7 days) — 1,112 % of the default 100k budget, so the row is red until `OPENAI_MODERATION_MONTHLY_BUDGET` is set to a real figure.
- Tests (mocked HTTP only): +7 in `tests/test_usage_limits.py` — pagination + admin-key header, month start / 7-day look-back, missing/invalid key, month thresholds, spike, 1-h cache, preview never starts the poller. Test runner blanks `OPENAI_ADMIN_KEY` and the limit envs.

## 2026-12-15 — Phase 8: spotting streak + both streaks in the Home hero
- New spotting streak: local days in a row (ending today or yesterday) with at least one collected vehicle; photo-only scans don't count. Best = the longest run, computed by the same code as the 3/7/30-day badges (`badges.spotting_streak` / `_local_collect_dates`), so counter and badges can't disagree. Badge progress for those badges now also uses the member's time zone (was UTC).
- Home hero: "Spotting streak" and "Quest streak" chips side by side ("Start a streak" at 0); tap/focus shows the best run and what counts. The old unlabeled flame pill is gone.
- Profile: Spotting Streak tile next to Quest Streak, each with its best run. Quest streak now reads 0 once it has lapsed (stored count is kept for the next completion).
- Streak-risk banner → one shared "Keep your streaks alive" reminder listing the streaks at risk (Scan / Route actions kept). The daily notification is replaced, not added to: at most one per day, covering both.
- `/api/quests/today` adds `spotting_streak`, `quest_streak_current`, `at_risk`; `/api/profile` stats add `spotting_streak`, `spotting_streak_best`, `spotting_today_done`, `quest_streak_best`. Streaks are computed on read, so deleting a vehicle recomputes immediately. No new badges, no XP changes.
- Tests: `backend/tests/test_spotting_streak.py` (13) — current/best, photo-only exclusion, UTC-8 23:30 edge, deletion recompute, Q-17 consistency over 450 seeded histories, Q-18 one notification/day; streak-risk copy tests updated.

## 2026-12-15 — Phase 7: usage-limit warnings (Admin → System)
- New "Usage limits" card (OpenAI moderation, Resend email, Database storage, Object storage: % used, reset time, last updated; "No data yet" until a reading arrives) and yellow "Approaching limit" / red "Limit reached" banners under the critical ops banner. Red includes a one-line fix hint.
- Readings come only from responses we already get (OpenAI moderation + 5-min health probe rate-limit headers, Resend send quota headers) — no extra calls. 429s are recorded (provider, type, time). Only windows resetting in ≥ 1 h warn (per-minute limits recover by themselves); yellow ≥ 80 %, red ≥ 95 % or a 429 in the last hour; warnings clear by themselves. Storage rows reuse the existing gauges (80/90).
- Stored per environment (preview and production share keys), kept 30 days. Admin-only endpoint `GET /api/admin/usage-limits`. New optional env `RESEND_MONTHLY_LIMIT` / `RESEND_DAILY_LIMIT` (README). No email alerts.
- Finding: OpenAI moderation replies currently carry **no** `x-ratelimit-*` headers (checked by logging header names on the existing 5-min probe; no extra call). The OpenAI row therefore shows "No data yet" plus a note; a 429 (e.g. `insufficient_quota`) still turns it red. If OpenAI starts sending the headers they are picked up automatically.
- Tests: `backend/tests/test_usage_limits.py` (26) — header parser incl. "720h3m50s", thresholds, short-window ignore, 429 → red, auto-clear, per-env separation, member 403; synthetic headers only.

## 2026-12-14 — Docs: PRD notes onboarding already exists (internal)
- PRD standing rules: added "ALREADY EXISTS — do NOT suggest" for new-member onboarding / first-scan guidance (welcome tour, first-use tips, key guide, empty-state create buttons, guest demo tour).

## 2026-12-14 — Phase 6: cookie banner never covers anything
- Cookie banner: while it shows, the page reserves space under it equal to its measured height (also on phones, above the tab bar and home indicator), so the last buttons on Home, Community, Garage and the encyclopedia scroll clear of it; the space goes away on "Got it". The phone back-to-top button rides above it, and every dialog, drawer and full-screen layer — vehicle info, the spotlight "Couldn't load this vehicle." card (now drawn above the page), Report, render screen, confirmations, media popout, the create menu and the save-route dialog — sits above the banner. "Got it" stays reachable by keyboard and touch.
- Tests: the 3 scan tests skipped since scanning became a background job now start a scan, poll its status and use the result (FAKE_AI + `tests/fixtures/car.jpg`); the empty register-name moderation test is real (flagged display name → structured "name" error and no account; clean name registers). Full suite: 1146 passed, 0 skipped, 0 failed; e1 checks 21/21; about 3½ minutes.

## 2026-12-14 — Phase 5: faster spotlights, leaner dependencies, news fix
- Community: Rarest finds and Most loved vehicles open instantly once you've hovered or focused a tile for a moment (or as soon as your finger touches it on a phone) — the vehicle is loaded in the background, at most once per visit and two at a time. Specs are not preloaded and nothing counts toward AI limits. If the background load fails, opening loads normally and still offers "Try again".
- News: after an admin edits news sources, the previous news list keeps showing while the new one builds, also when the app runs without Redis (it went empty before).
- Backend dependencies trimmed to what the code imports and needs (89 pins, from 155): removed the 2026-12-06d set that had crept back (oauthlib, PyJWT, pandas, passlib, jq, httpx2, …), the unused AI SDKs (litellm, openai, google-generativeai, tiktoken, tokenizers, huggingface-hub), Stripe, dev linters (black, flake8, isort, mypy), pip-audit tooling, Jinja2, PyYAML, python-multipart and their exclusive dependencies. Verified with a fresh virtualenv install, `pip check`, backend boot and the full suite.
- Tests: seed fixtures now include hearts, trending public routes, encyclopedia entries, a demo-style garage and a real stored sprite, so data-starved skips run; moderation in the test backend is a local stand-in (no OpenAI calls; the shared key hit its limit during an earlier run). Full suite (run from a fresh venv of the trimmed file): 1141 passed, 4 skipped (non-data reasons: 3 predate async scanning, 1 code-review-only), 0 xfailed, 0 failed; e1 checks 21/21 (the tester's news-during-rebuild check adds a canned `.example` source when the isolated backend has no articles; e1 cleanup now deletes only what its own session created); 3 min 18 s. Daily-quest tests pin a satisfiable quest instead of skipping on random ones.

## 2026-12-14 — Backend suite green on a fresh database (internal, tests only)
- One command: `scripts/run_backend_tests.sh` (README §3). `backend/tests` 1121 passed / 0 failed / 0 errors / 22 skipped / 2 xfailed (APP BUG); `backend/e1_tests` 20/20; about 4 min 40 s. No application code changed. CI (`backend-tests.yml`) now runs the same script, with no deselects.
- Harness: throwaway DB, moto S3 stand-in, its own backend on :8021 via `scripts/backend_test_server.py` (storage endpoint override, canned `.example` RSS feeds, FAKE_AI art-style check, moderation retry on transient blips), FAKE_AI, dummy Resend key, per-run Fernet keys. Nothing reaches preview email or the shared R2.
- Self-contained data: conftest seeds `mobiletester`/`mobileadmin`/owner accounts and a small public community (`community_baseline`); the e1 tester checks seed their own `tscheck-` member/admin, read API/DB from env and restart the test backend through `BACKEND_RESTART_CMD`. Committed synthetic photo `backend/tests/fixtures/car.jpg` replaces `test_reports/car.jpg`.
- Updated to intentional behaviour changes: BYOK own key (fake key via `give_gemini_key`); async export job; required address for exact event pins; structured moderation `detail`; "already reported"; one reroll per quest per day; stored AI rarity (rarest by score, `rarest_rank`, `rarity_score` seeds); Technical looks / locked backgrounds; catalogue sizes; `pixelgarage-preview/` media prefix; photo-only feed items; public-only named route contributors; multi-IP pinned fetch; permanent notification dedupe log; cookie + CSRF login (no Bearer); guest CSRF header. Fixed event-loop reuse with `run_app_coro`.
- Deleted (removed features): monthly scan ceiling tests (pure BYOK), identity rarity-lookup tests (deprecated endpoint), one pre-reset member's vehicle check.
- APP BUG xfails (not fixed): removed packages are back in `requirements.txt` (`test_iter132`); without Redis, `invalidate_news_cache()` also drops the stale news copy (`test_news_swr`).

## 2026-12-14 — Preview email safety rule (internal, nothing member-visible)
- Preview only (`IS_LOCAL_DEV`, same flag as the `pixelgarage-preview/` R2 folder): `services/email.py` — the single Resend send path (outbox, worker delivery and direct digest sends) — now only delivers to `@resend.dev` test addresses, `PREVIEW_EMAIL_ALLOWLIST` (comma-separated, default `BOOTSTRAP_ADMIN_EMAIL`) and `ADMIN_INBOX`. Any other recipient is not sent: logged as "preview: email suppressed (not on allowlist)" (subject only) and recorded in `email_outbox` as `suppressed` (no body; not counted as sent or failed). Reserved test domains are still skipped. Production behaviour unchanged.
- Tests: `backend/tests/test_preview_email_allowlist.py`; old manual check scripts switched from `tester@pixelgarage.app` to `@example.com`.

## 2026-12-14 — Phase 4: keyboard & screen reader, speed, housekeeping
- Keyboard: the vehicle info page (desktop and phone drawer) now takes keyboard focus when it opens, keeps Tab / Shift+Tab inside, and returns focus to the card that opened it (`hooks/useFocusTrap.js`). Escape with the Report dialog open closes only the Report dialog (it now registers with `lib/openDialog.js`). Hold-to-confirm buttons (e.g. delete) also work by holding Space or Enter; letting go early cancels.
- Specs: opening cached vehicle specs no longer counts toward the AI rate cap — only real AI calls do (fixes "Couldn't load specs." / 429 after ~20 cached views).
- Speed: new routes index (owner + vehicle + driven date) for a vehicle's routes list; Community stats and leaderboards are served stale-while-revalidate from the shared cache (`core/cache.py` `cached_swr`, refreshed in the background after 60s); quick back-to-back spotlight picks now always show the last one chosen.
- Housekeeping: README/PRD/CODE_ATLAS describe the current setup (production published from this workspace to artgarage.app on a fresh Atlas `ArtGarage` DB; preview and production share R2/Redis/Resend/OpenAI with per-environment R2 folder and Redis prefix) and add a "publishing from a new workspace" checklist (README §5b). Preview QA/tester data and throwaway accounts removed (test accounts kept). Stale tests for removed features deleted or updated (Paddle webhook + payments IDOR tests, mobile Bearer auth tests, `is_pro` flags, "unlisted" visibility → "private", signed-out vehicle-info now cached-only). Test emails switched from `@pixelgarage.io` to reserved `@example.com`. Event tests send the now-required address for exact locations; moderation tests read the structured `detail`; the tester harness (`backend/e1_tests`) no longer needs QA seed rows and retries a busy backend restart.
- Full backend suite (run against a throwaway DB on a CI-like local instance): `backend/tests` 1033 passed / 73 failed / 9 errors / 26 skipped; `backend/e1_tests` 16/16. Remaining failures are test-side (expect seeded demo/tester data, `test_reports/car.jpg`, an app Gemini key, old catalogue counts or old response shapes, outbound feed URLs) — no product bug found.

## 2026-12-14 — Vehicle info fixes: estimated specs labelled, retries, Back from routes, admin delete fairness
- Notes: the old "earlier private note" migration and store are gone (production and preview started on fresh databases today). Notes live only on the vehicle and the editor is editable straight away; startup drops the empty `vehicle_private_notes` collection.
- Specs: AI-estimated values now show a small "estimated" label on the vehicle info page and in the encyclopedia (the AI marks each value; older entries count as known). If specs take longer than 30 seconds or fail, the page says "Couldn't load specs." with Try again (the Gemini call itself is capped at 25s). Signed-out visitors now see cached specs and Garage Lore.
- Community: opening your own photo-only vehicle from Community now offers Render artwork. `/feed?focus=<vehicle>` links open that vehicle's info page. Opening a route from a vehicle and going back returns you to the Feed, Discover or Garage you came from (Discover is now kept in the URL as `?view=discover`). A spotlight vehicle that fails to load shows "Couldn't load this vehicle." with Try again. An admin deleting a spotlight vehicle removes it from Rarest finds / Most loved straight away.
- Garage: the info page shows the Encyclopedia link when an entry exists.
- Fairness: a failed "Request a review" now shows an error and keeps the button instead of claiming it was sent. When an admin deletes someone's vehicle, that owner's XP and badges are recomputed (not the admin's).

## 2026-12-14 — Comments cleaned up with deleted routes, events and event photos
- Deleting a route (owner/admin), an event (host/admin — including the comments on its attendee photos) or a single attendee photo (uploader/host/admin) now also deletes the comments on it, their hearts and the comment / mention / host-update alerts, and archives open reports on those comments. Same for Reset data, account deletion (incl. the member's own photos on other people's events) and an admin deleting a member. Comments on items that still exist are untouched.
- `services/comments.py`: phase-1 `purge_vehicle_comments` generalised to `purge_comments(target_type, ids)`; the startup sweep (`purge_orphan_comments`) now also removes route, event and event-photo comments whose item no longer exists.
- Admin member deletion now also removes attendee photos on that member's events (via `purge_event_photos`, as Reset data/account deletion already did), so their comments can be cleaned up.

## 2026-12-14 — Vehicle info page: Back closes it, "Try again" on load failures, comments cleaned up with deleted vehicles
- Back button: the phone/browser Back button now closes a vehicle info page (Garage, Community feed, spotlights, comment-alert links) and leaves you where you were, at the same scroll position. Full-size image, Report and the render screen close one at a time with Back. Closing with X, Escape, swipe or the backdrop no longer leaves a "dead" Back press (`hooks/useBackClose.js`).
- If a vehicle's routes or your earlier private note fail to load, the info page now says so with a "Try again" button instead of showing nothing; the notes editor stays read-only until the earlier note has loaded, so it can't be overwritten unseen (also fixes a late load replacing text you'd typed).
- Deleting a vehicle (owner, admin, Reset data, account deletion) now also deletes its comments, their hearts and comment/mention alerts, and archives open reports on those comments. A startup sweep removes comments left behind by vehicles deleted earlier (`services/comments.py`). Route/event comments unchanged.
- Preview/local only: API schema served at `/api/openapi.json` for testers (production unchanged).

## 2026-12-14 — Maintenance: preview boot repair + docs tidy (internal, nothing member-visible)
- Restored `backend/core/config.py` `CSRF_CROSS_SITE` line corrupted by the preview-URL rewrite on import (backend SyntaxError crash-loop); reverted the rewritten historical preview URL in this changelog's 2026-06 Paddle sandbox entry. Frontend deps installed (`yarn install`; committed `frontend/yarn.lock` was out of sync with package.json and was updated).
- Removed leftovers: `/app/mobile/` (stray yarn.lock only) and `scripts/paddle_go_live.py`.
- Docs: PRD rewritten as a current-state document (owner decisions & standing rules kept, obsolete Paddle/AdSense/Pro/demo-account/base64/Emergent-key/pixelgarage.net content dropped; history stays here). This changelog reordered strictly newest-first (no entries removed or reworded; the dated bullets that had piled up under "2026-12-12 — Docs refresh" now sit under their own day headings; dated `###` sub-entries promoted to `##`). `routes/whats_new.py` draft source now keeps the newest lines when trimming (`[:12000]`) to match the newest-first order. `auth_testing.md` updated to current auth (no demo account, cookie + CSRF only, no Bearer). README and CODE_ATLAS refreshed.
- Preview environment: generated fresh preview-only SECRET_KEY, BYOK/MFA/backup Fernet keys, MFA recovery pepper and a VAPID pair into backend/.env (preview DB had 0 users; production untouched). STORAGE_*, REDIS_URL, RESEND_API_KEY, OPENAI_API_KEY pending owner for preview. Created preview test member + admin accounts (`memory/test_credentials.md`). Removed the stale Paddle `frontend/e2e/subscribe.spec.js`.

## 2026-12-14
- 2026-12-14: Vehicle info image opens full size (MediaPopout) on tap; Garage list now includes reactions/comment_count so owners see their heart total on the info page.
- 2026-12-14: Community vehicle cards no longer flip — tapping opens the Garage vehicle info page (CommunityVehicleInfo → VehicleInfoOverlay), read-only for visitors with driver credit, hearts, comments, Report and admin delete. Vehicle comments now live on the info page in both Community and Garage (removed from MediaPopout). Vehicle notes follow vehicle visibility and are moderated; older owner-only notes were moved to `vehicle_private_notes` (one-time migration `_move_private_vehicle_notes`, flag `legacy_note`) and stay hidden until the owner saves them again. `/routes/for-vehicle` shows visitors only the owner's public routes. Spotlight vehicles open the info page directly. Fixes from review: owner edits persist on the card, comment alerts open while already on the feed, private notes removed on admin delete and on Reset data.

## 2026-12-13
- 2026-12-13: Fixed comment three-dot menus inside pop-ups/drawers (menu was layered behind the photo viewer, vehicle full view and route drawer). Report dialog now sits above every pop-up and no longer closes the pop-up underneath (data-keep-parent-open guard in ui/dialog + ui/drawer).
- 2026-12-13: Fixes — mention and host-update alerts store actor_id so account deletion removes them; ended monthly series report the correct last date; mention suggestions exclude blocked members (either direction) and return at most 5; Garage route cards show the first comment count live.
- 2026-12-13: Review follow-ups — mentions capped at 5 with a notice, keyboard-selectable (arrows/Enter/Tab/Esc), stale suggestion responses ignored; guests get a 'Sign up to join the conversation' prompt box; own route cards show comment counts; removing a comment withdraws its mention/host-update alerts and archives its reports; repeat reports say 'already reported'; Edit hides after 15 min; safety-check outages show a distinct 'try again in a few minutes' message (code moderation_unavailable); admins can remove comments on locked vehicles; name/avatar changes propagate to comments and event photos; account deletion/Reset data purge attendee photos on the member's events, remove notifications naming them (actor_id) and recount hearts they gave; data export includes event photos; Most loved event photo ranks photos hearted this week by total hearts; monthly events no longer drift after short months; cover photo picks block Save while preparing and ignore stale picks; photo gallery / Blocked members / Recent comments show load errors with Try again; every drawer has a screen-reader/keyboard Close (sr-only until focused) and the vehicle drawer is a labelled dialog; new indexes for comments, photos, hearts and rolling notifications.
- 2026-12-13: Photo comment/mention alerts open the event page with that photo's viewer + comments (NotificationBell navigates for ?photo= links; EventPhotos reacts to ?photo= changes). Card comment counts update live (CommentsSection broadcasts pg:comments-changed; CommentCount listens).
- 2026-12-13: Comment review fixes — duplicate guard is per item (same text allowed on different posts); Most discussed hides private-profile members' routes; vehicle comment/mention notifications open the Community full view (/feed?focus=<id>&comments=1) with comments.
- 2026-12-13: Heart is the only reaction app-wide (REACTIONS=["heart"]; startup folds existing rock/eyes reactions into hearts; notification copy "hearted"). Settings: "Hearts" + "Comments & mentions" switches; App updates switch now actually saves (was missing from the backend allowlist).
- 2026-12-13: COMMENTS — flat comments (500 chars, no replies) on Community vehicle view (MediaPopout), route info, event page and event-photo viewer (CommentsSection.jsx; routes/comments.py; services/comments.py; collections comments [soft-removed via status], comment_hearts, user_blocks). Newest first, 3 shown + Show all; Owner/Host labels; edit own for 15 min ("edited"); delete own; owners/hosts/admins remove; hearts on comments; @mentions (suggestions: item owner, thread participants, follows/followers) notify the member; hosts post/pin one "Host update" per event which notifies Interested members; text moderation fail-closed; 10/min + 200/day limits and 10-min duplicate guard; Report (target_type comment → admin Reports + new Recent comments list); block/unblock members (Settings → Blocked members) hides their comments and stops them commenting on your posts. Owner notifications roll up per item ("New comments", pref key comments + push). Comment counts on vehicle/route/event cards. Badges: Conversation Starter (1), Regular (25), Community Voice (100 hearts on comments). Community → "Most discussed this week" + "Most loved event photo" (GET /community/activity). Comments follow item visibility.
- 2026-12-13: Event info: 'View on map' sits on its own line under the place/address.
- 2026-12-13: Meet Recap — past event cards show a 'Recap' strip of the 4 best-loved photos (+N overlay); Photo hearts — members heart others' event photos (POST /event-photos/{id}/heart, event_photo_hearts with unique index, heart_count on photo), galleries sort by hearts then newest, counts shown on thumbnails and in the viewer.
- 2026-12-13: Photo badges (Shutterbug / Meet Photographer / Scene Lens at 1/5/10 meets with shared photos; photo_meets metric, progress shown); host gets one rolling 'New photos from your meet!' notification + push per event (notify_event_photos); photo viewer swipes / arrow keys / prev-next buttons with 1/N counter. Fixed: owner notifications for reactions, event interest and photos were skipped for members whose user doc lacked is_guest/preferences (projection returned {} → treated as missing).
- 2026-12-13: Event attendee photos — 'Photos from the meet' on event pages (EventPhotos.jsx; routes/event_photos.py, collection event_photos). Host anytime; checked-in members until 7 days after the event; 10 per member; HEIC converted, downscaled, image moderation fail-closed; R2 storage; viewer with uploader/date, Report (target_type event_photo, admin Reports shows 'Photo on <event>') and Delete (uploader/host/admin; file removed). Photos follow event visibility; deleted with the event and on account erasure. Event cards show a photo count.
- 2026-12-13: Map event pop-ups show the full when line (date · start – end, in the event's time zone) and a Live chip while happening (events/map returns end_at + is_happening).
- 2026-12-13: Vehicle drawer close button removed (handle/backdrop/swipe close). Repeating events step on the event's local time (_advance with event_tz) so they keep the same local start across DST; .ics exports for repeating events use DTSTART;TZID. Event cover files are deleted from storage when replaced, removed, or the event is deleted.
- 2026-12-13: Review fixes — owner's private route now appears on the map when opened via Map (/map/routes?focus=); event covers accept iPhone HEIC photos (converted to JPEG); vehicle drawer on phones has a Close button; route Save vibes/Save notes disabled while the other is saving.
- 2026-12-13: Smaller fixes — events with no end time stay Upcoming/Live for 2h (LIVE_WINDOW, incl. recurring); map event pop-ups use the event's time zone and show the place ("Near …" for Approx); existing Approx events renamed to their nearby area at startup (background, retries); /public/scan now carries reactions + has_encyclopedia; vehicle info shows "Couldn't load… Try again" when specs/lore fail (backend load_failed, not cached); Events/Routes lists and route detail show a retry error instead of empty/not-found on load failures; encyclopedia existence check uses the make_model_key index (legacy entries backfilled at startup); owners see the Map pill on private route cards.
- 2026-12-13: Event cover photos — optional cover in the event form (EventCoverInput; downscaled to 1600px JPEG via lib/image.js), stored in R2 via _store_cover with moderation; only an uploaded image or the event's current cover is accepted (no arbitrary URLs); cards lead with the cover (or a type-icon placeholder), event page shows it on top. Route cards update instantly after visibility/vibes/notes changes from the route drawer (pg:route-updated event in RoutesGrid). Sample event given an Unsplash cover.
- 2026-12-13: Route info shows distance, duration (if recorded) and weather pills under the Driven line.
- 2026-12-13: Card-back detail labels and values baseline-aligned.
- 2026-12-13: Card type line: year keeps the secondary highlight (TypeLine in lib/kind.js).
- 2026-12-13: Vehicle card fronts: type line back to muted (no highlight colour).
- 2026-12-13: Route notes show a reminder pill: 'Public unless this route is set to Private'.
- 2026-12-13: Vehicle info opens as a bottom drawer on phones (≤767px: handle, dim backdrop tap/swipe-down to close; desktop unchanged). Route info: separate Vibes (own Save vibes button, shown only when changed) and Notes (Save notes) sections, matching vehicles; both use PUT /routes/{id}/notes sending the saved value of the other field.
- 2026-12-13: Info/card polish — vehicle info: image first, art-style pill on artwork, red Delete (event style); Garage vehicle + route cards: trash removed (delete lives at bottom of info); route info: map first, "Driven <date>" line, owner Who-can-see picker + red Delete at bottom, Map action for owners of private routes; card back "Spotted <date>" together; colour scheme — summary-line lead value in secondary, icons/links/title highlight in primary, event type no longer pink; event title enlarged. Approx events publish a nearby-area name (server reverse-geocode, fallback "Approximate area"), incl. on unchanged edits. Encyclopedia media works for legacy entries without make_model_key.
- 2026-12-13: Review fixes — editing an Approx event without moving its pin no longer shifts the fuzzed location again; route-card Map and reaction buttons work with Enter/Space; event Interested toggle works with Space; the Encyclopedia link also finds older entries saved before make_model_key existed.
- 2026-12-13: Card follow-ups — route cards: map only on the image, summary line (distance · time · date), pill row (Private, vehicle, weather, Map), tags, driver/reactions footer; event cards: title, summary line (date · time · type), pill row (Ended/Live, Recurring, Private), place, host/interested footer. Community card back drops the spotter credit (it's on the front); Encyclopedia entry link only shows when an entry exists (feed has_encyclopedia). Garage cards no longer show the art style. Keyboard: Enter/Space on buttons inside a Community card no longer flip the card. Vehicle screen order: header (title, year line, generation, spotted, pills) → media → description/specs/lore → traits/routes/notes → owner controls (visibility, owned, map, delete) at the bottom.
- 2026-12-13: Vehicle info screen order now matches the encyclopedia: description (vehicle blurb + summary) first, then the spec cards, then Garage Lore.
- 2026-12-13: Review fixes — Approx-location events no longer need an address to save (only Exact does); event search picks never use the full address as the public place name; Garage cards show the art style pill again; members can react to Private (link-visible) vehicles and to private-profile members' vehicles they see in Following.
- 2026-12-13: Card revamp. Images carry only the photo/artwork flip button. Community card front: title, summary line, pill row (rarity, toy/fictional, one spotlight), footer with member credit (left) and reactions (right). Back: spotter + date, details (colour, trim, generation, year, place), traits, Scanned + Located/Approx, View on map, Encyclopedia entry, Report (map and description removed). Garage cards match (rarity, toy/fictional, Owned, Private, one spotlight; footer date + Scanned/Located). Route cards: driver left, reactions right; event cards: host left, interested right. Art style pill moved to the full-size artwork view. Vehicle screen: Scanned moved off the image. Encyclopedia: "See all in Community" link and "Spotted by N members" on model and entry pages; Community search matches every word ("Dodge Viper") and accepts ?q=.
- 2026-12-13: Render and Collect are disabled while scan-result corrections save (one save and one AI re-rating at a time); edits made during the save are kept. Preview sample fixtures (toy Dodge Viper, fictional X-wing, toy encyclopedia entry) removed. README + Code Atlas updated for vehicle types, toy/fictional labels, visibility and collect lock-in.
- 2026-12-13: Weekly route challenge names contributors from Public routes only; collect re-rate honours cleared year/trim; event 'Use my location' cancelled by a later search pick, pin move or clear; Filter & Sort 'All' options never show icons or counts.
- 2026-12-13: Events need a real address: if the pin/Use-my-location lookup finds none, the form shows an error under Location and Publish is refused (client + server _require_address on create and location edits).
- 2026-12-13: Two visibility levels only — Public / Private, where Private = the old Unlisted (hidden from feeds, map, leaderboards; link still works). Owner-only privacy removed for vehicles, routes and events; startup migrates "unlisted" -> "private" (old owner-only Private routes/vehicles are now link-viewable). Fixes: private-profile members off badge/quest leaderboards; Garage "Who can see it" filter (/api/garage/visibility-counts, vis param); private-profile routes still count toward own/total weekly route challenge; re-rate failure toast (rarity_rerate_failed); collect re-rates with corrected make/model; failed corrections stop the render step; event Publish disabled while location/address resolves (pin move resets venue name); What's New version claimed via compare-and-swap counter (app_meta.whats_new_version). Collect now asks to confirm that details lock in (CollectConfirmDialog).
- 2026-12-13: Routes hide an attached vehicle from other viewers while that vehicle is Private (vehicle_private flag on routes, set at route save and on visibility change). Fixes from review: vehicle blurb route restored, garage returns stored visibility, existing private-profile members flagged at startup, public-profile rarest card skips hidden vehicles.
- 2026-12-13: Visibility controls. Vehicles: Public (default) / Unlisted (link only) / Private (owner only) — picker on scan result + vehicle view (PUT /api/garage/{id}/visibility); known_filter(listed=True) hides Unlisted/Private and private-profile vehicles from feed, map, search, leaderboards, rarest, scenes, encyclopedia images; weekly challenge totals still count them (listed=False) but contributors list doesn't; share/public scan links 404 for Private. Events: Public / Unlisted (hidden from list + map, link works). Private profile umbrella: owner_private flag on the member's records + routes (set on Settings change, collect and route save) = listed as Unlisted; Following feed still shows their vehicles. Existing data unchanged (missing visibility = public).
- 2026-12-13: Toy/fictional switch changes on the scan result now re-rate rarity with AI (member's Gemini key, same photo; services/ai.py rate_rarity, routes/garage.py _type_and_kind_edits) on Continue to render or Collect; no key or AI failure = rarity cleared. Collect now also saves Type/toy/fictional edits (previously only the render path did).
- 2026-12-13: Scan result "Edit details" now also edits Type and the toy/fictional labels (changing a label clears the AI rarity). Fictional toys' encyclopedia entries also cover the fictional vehicle. Event "Use my location"/pin moves clear the old address and ignore stale lookups. What's New: unique version per release (retry on clash), public list capped at 20, status/date index. Encyclopedia search matches multi-word names ("Dodge Viper") incl. suggestions; community images/media match make/model case-insensitively.
- 2026-12-13: Diecast type replaced by Toy and Fictional labels (is_toy / is_fictional) on top of 15 real types. Toy rarity judged on the toy (half XP), own badge tracks (Toy, Fictional, Chase Piece, Super Treasure), excluded from type/diversity/real-rarity badges, challenges and spotlights. Encyclopedia toy/fictional versions grouped inside the real model. New Real/Toy/Fictional filter in Garage + Community. Startup migration of existing Diecast data.
- 2026-12-13: Recognition now rejects 2D depictions (vehicles on screens, posters, billboards, printed photos, magazine pages, paintings, drawings, murals, stickers/decals) with a friendly 'go find the real thing' hint. Physical toys/scale models still count as Diecast.
- 2026-12-13: Vehicle types reshuffle (16 types) — Airplane + Helicopter merged into Aircraft (planes, helicopters, military & consumer drones, hot air balloons, airships, gliders, hang gliders, paragliders; RC scale models = Diecast). Existing Airplane/Helicopter records, encyclopedia entries and news sources migrated to Aircraft at startup (idempotent). Aircraft badges 1/5/15 (type_aircraft_*) replace airplane/helicopter badges; Aircraft of the Week spotlight replaces the two; Sky High challenge, scan quest, art layer group and traits updated. AI rules: animal-drawn sleighs/sleds and delivery/robot vehicles eligible as Other; cable cars + funiculars = Train; chairlifts, gondola lifts, theme-park rides, elevators, escalators rejected. Wheelchairs/mobility scooters and trailers unchanged. Master of All Machines = all 16 types (holders keep it).
- 2026-12-13: New vehicle type Spacecraft (17th type): real space hardware, crewed or uncrewed — rockets/launch vehicles, capsules, shuttles/spaceplanes, stations/modules, landers, rovers, probes, satellites (originals, full-size replicas, museum displays). AI eligibility rule gained a space-only exception to the ride + moving-parts test; make = building/operating agency or company; missiles/weapons rejected; spacecraft toys/models stay Diecast. Rocket icon, type filters, collection badges (Spacecraft Spotter 1 / Collector 3), normaliser synonyms. Master of All Machines now needs all 17 types; existing holders keep it (types_all made sticky). No Spacecraft weekly spotlight (too rare).
- 2026-12-13: Removed the 5 SAMPLE Ford Mustang encyclopedia entries from preview (delete_many seed_demo + ford|mustang, owner-approved). Encyclopedia grouping kept.
- 2026-12-13: Encyclopedia carousel — one slide per vehicle with its artwork and photo paired (artwork first) and the standard round flip button (CardMediaToggle + flip animation + vignette); Artwork/Photo labels removed. Position counter always visible; prev/next arrows hidden unless hovering the image, keyboard-focused, or while the carousel is moving (fade ~1.2s after it settles). Media endpoint now returns {sprite, photo} per vehicle.
- 2026-12-13: Encyclopedia carousel — removed the inner padding so images fill the square frame edge to edge.
- 2026-12-13: Encyclopedia carousel frame is now square (aspect-square, padded, max 62vh tall, centred) like the garage info screen; artwork fills it exactly and photos are cropped around their centre.
- 2026-12-13: Encyclopedia community images — list cards and model-page version thumbnails show the newest community artwork for that model / exact version, falling back to the newest photo (only vehicles already visible in the Community feed: known_filter). Model and version pages' top frame is now a full-bleed (object-cover, 16:10) shuffled carousel of community artwork + photos with swipe/drag, prev/next arrows, keyboard arrows, Artwork/Photo label and counter (EncyclopediaMediaCarousel, GET /api/encyclopedia/models/{model_key}/media?toy=&version=). Replaces the per-viewer-only image rule; tests updated.
- 2026-12-13: Encyclopedia model page — each version card now has a thumbnail: the viewer's own newest artwork of that exact version (same trim + generation, or same trim within the version's years when no generation is recorded); vehicle-type icon otherwise. Same privacy rule as encyclopedia images (only your own artwork).
- 2026-12-13: Encyclopedia grouping (Option 1, on preview for owner review) — browse list shows one card per model (make+model, diecast kept separate) with an "N versions" pill; models with 2+ versions open a new model page (/encyclopedia/model/:modelKey, GET /api/encyclopedia/models/{model_key}) listing versions grouped by generation (newest production first), each linking to its entry (entry back link returns to the model). Type/make filter counts now count models. Seeded 5 SAMPLE Ford Mustang entries in preview vehicle_info (seed_demo: true) for review — remove with delete_many({seed_demo: true}).
- 2026-12-13: Native image shares (Share artwork / Share photo) now send the image file only — no title/caption text — for better iOS app compatibility. Desktop share menu (link sharing) unchanged.
- 2026-12-13: Owner confirmed on phone: GPX import opens straight to files and .gpx files in Downloads are selectable.
- 2026-12-13: GPX import picker accept=".gpx,application/gpx+xml,application/octet-stream": octet-stream maps to iOS public.data so .gpx files stay selectable, while the photo/video/camera options are no longer offered. Content still validated after picking.
- 2026-12-13: Fix — GPX import: removed the file-type filter on the picker (phones don't recognise the .gpx type and greyed those files out). Any file can be picked; non-GPX files get "Couldn't find a route in that file. Please choose a .gpx file."
- 2026-12-13: Event form — "Use my location" button beside the location search (browser GPS -> pin + map + place name via reverse lookup); existing Exact / Approx. toggle then applies. Friendly toast if permission is denied or unsupported.
- 2026-12-13: Map empty card — Capture a vehicle on its own line, Log a route + Host an event side by side below it (tighter button/card padding on phones so the pair fits from 360px wide).
- 2026-12-13: Map empty state back on top of the map on all screens. On phones the map grows to at least 400px while empty and the card drops its illustration + tighter padding (EmptyState compactOnPhone) so it fits; Leaflet re-measures on the height change.
- 2026-12-13: Map empty state on phones now sits below the (short, 45vh) map instead of over it, so it always fits; larger screens keep the over-map card. Shared MapEmptyState in MapPage.jsx (testids map-empty / map-empty-mobile); illustration shown again on phones.
- 2026-12-13: Map empty state — helper text "Pins appear when you tag a location on a scan, share a public route, or host a meetup." with three compact buttons: Capture a vehicle (highlighted), Log a route, Host an event (standard). Illustration hidden on phones so the card fits the map. CreateButton gained highlight/compact props; EmptyState gained artClassName.
- 2026-12-13: Empty-state CTAs changed to one highlighted (btn-primary-cozy) button matching the screen: Capture a vehicle (garage vehicles, community feed, map), Log a route (routes), Host an event (events). CreateButton({id}) in CreateMenu.jsx replaces CreateButtons.
- 2026-12-13: Empty states (member, not search/filter results) now show three standard buttons — Capture a vehicle, Log a route, Host an event — via CreateButtons in CreateMenu.jsx: Garage vehicles, Community feed, Routes (garage + community), Events (not Past), Map. Replaces the single scan button. Guest empty states unchanged.
- 2026-12-13: Daily quests — one reroll per quest per day (scan and route each get their own), instead of one shared reroll. Per-quest `rerolled` flag in quest_state; `reroll_used` now means all unfinished quests rerolled. Hint text updated.
- 2026-12-13: Gemini key guide opened from the welcome tour now shows "Back to tour" (header) and "Back to welcome tour" (bottom) buttons that reopen the tour at the step the member left (router state tourStep; replayTour(step)). Not shown when the guide is opened elsewhere.
- 2026-12-13: Render results — share buttons row centred to match the other buttons.
- 2026-12-13: Unified share buttons — Share artwork / Share photo (scan capture, scan results, render results, garage info screen), Share garage and Share my profile all use SHARE_BTN (lib/shareButton.js: btn-pill-cozy gap-2 px-4 py-2 text-sm); default in ShareSpriteButton/ShareImageButton. Info-screen Render artwork pill resized to match its row.
- 2026-12-13: Render results — Collect switched to primary colour (btn-primary-cozy), owner choice: it's the main action there.
- 2026-12-13: Render results — Collect button now theme secondary colour (btn-secondary-cozy), matching scan results.
- 2026-12-13: Scan results — Abandon button now red (btn-danger-cozy).
- 2026-12-13: Scan results — Render artwork button now primary colour (btn-primary-cozy), Collect now theme secondary colour (new btn-secondary-cozy in index.css).
- 2026-12-13: Fix (preview): account deletion and other writes failing with 403 csrf_failed when the browser held a stale duplicate csrf_token cookie (old unpartitioned copy alongside the partitioned one, so the JS-read token disagreed with the server-read one). Preview CSRF set now expires the unpartitioned copy first (auth.py _append_cross_site_csrf); api.js retries a csrf_failed write once using the token echoed by /auth/me.

## 2026-12-12
- 2026-12-12: First-use guides for scanning — "Your first scan" on the capture screen and "Check and collect" on the scan results step (render/rarity bullets only shown when available). Tip ids scan, scan_result added to FIRST_USE_TIPS.
- 2026-12-12: First-use guides — one-time dismissible tip cards (components/FirstUseTip.jsx, copy in lib/tips.js) on the render screen (scan + garage), Log a route picker, Map, garage vehicle info screen and Host a meetup. Remembered per account: users.tips_seen via POST /api/auth/tips/{id}/seen (ids: render, route, map, vehicle_info, meetup); returned on /auth/me; cleared by the account reset. Members only.
- 2026-12-12: Welcome tour — added "Make art & check rarity" and "You're in control" (privacy: community/map visibility, exact vs ~500 m location + Settings default, GPS metadata stripped, routes start private) slides. Support page "Replay welcome tour" card (lib/tours.js replayTour event) reopens the welcome tour for members / demo tour for guests without changing onboarding state.
- 2026-12-12: Guest mode — demo tour's last button is now "Try the demo scan" (opens /capture; Skip still just closes). Sign-up prompt modal lists 5 account benefits (garage, artwork in 11 styles, badges/quests/leaderboards, routes & meetups, community).
- 2026-12-12: Rarity filter in Garage and Community feed Filter & Sort (multi-select Mythic→Common, live counts, only levels present shown; diecast/unrated excluded). New GET /api/garage/rarity-counts + /api/feed/rarity-counts; `rarity` param on /garage, /feed and all facet-count endpoints.
- 2026-12-12: Rarity guide — shared RarityLadder (six levels, score ranges, bonus XP). Rarity pill popover has "See all levels" (highlights this vehicle's level) + "How rarity works" link to the new Support section /support#rarity (hash scrolls into view).
- 2026-12-12: New top rarity tier Mythic (AI score 95–100; Legendary now 82–94). Rose pill + Flame icon, card accent, +75 XP. Mythic counts toward First Legend / Rarity Royalty / Epic Collector; Treasure Hunter now "Collect a Mythic-rarity vehicle"; new badge Mythic Collector (3 Mythic). Epic/Legendary/Mythic scan celebrations share one burst size, confetti coloured to the tier's pill, "<Tier> find!" message.
- 2026-12-12: Removed admin Art Styles (style prompt preview) and Launch (go-live checklist) tabs + Overview launch card/alert; deleted GET /admin/style-prompt-preview, GET/POST /admin/launch-checklist and their test. launch_checklist collection left untouched (no longer used).
- 2026-12-12: Artwork/photo flip animation — .media-flip (340ms rotateY, index.css) applied via lib/useFlipClass.js only after the member toggles (first show keeps the fade; reduced-motion = fade). Gallery, FeedCard, MediaPopout, VehicleInfoOverlay.
- 2026-12-12: Artwork/Photo toggle (CardMediaToggle) is now a single 32px round flip button showing the icon of the other view ("Show photo"/"Show artwork") — used on Garage cards, feed cards, media popout and the Garage info screen.
- 2026-12-12: What's New: automatic version numbers on publish (first 1.0.0; any New item bumps minor, else patch) shown on page/popup/notification; one-time WhatsNewPopup (GET /api/whats-new/unseen = newest release after max(user.whats_new_seen_at, joined); POST /api/whats-new/seen on Got it / See all / visiting /whats-new). AI drafting uses each admin's own saved Gemini key.
- 2026-12-12: What's New (patch notes). routes/whats_new.py: public GET /api/whats-new; admin list/create/update/delete-draft/publish + POST /admin/whats-new/draft (AI via the admin's own saved Gemini key: drafts from memory/CHANGELOG.md entries since the last published note, or from typed rough notes; "suggested edits" revises the current draft). Publish notifies all members (type app_update, pref appUpdates, bell + web push, link /whats-new). Frontend: pages/WhatsNewPage.jsx (/whats-new), admin tab pages/admin/WhatsNewTab.jsx, Support card + footer link, Settings "App updates" toggle, bell filter. Briefly installed then removed emergentintegrations (owner switched to BYOK).
- 2026-12-12: No self-reactions — POST /community/react returns 403 "You can't react to your own posts." for the owner; ReactionBar takes ownerId (FeedCard, MediaPopout, RouteCard, RouteDetailContent) and shows owners counts read-only with a hint. Reaction error toasts now show the server reason. Existing self-reactions left as-is. (Events have no reactions.)
- 2026-12-12: Fix — runtime crash after saving a route (route/event drawers rendered ReactionBar outside SignupPrompt/Reactions providers; providers reordered in App.js). Also fixed z-index regressions from the pop-up layer raise: route/event drawers, event form and three Select dropdowns had low z overrides (120/130) that put them behind their own backdrops — overrides removed.
- 2026-12-12: Garage + Community feed sort by spot date: new Newest/Oldest spotted sorts (spot_sort_at = spot date, else upload date; CarRecord validator + startup backfill + indexes garage_spotted/feed_spotted). Existing sorts relabelled Newest/Oldest uploaded.
- 2026-12-12: "Reading the scene" progress step now listed whenever Background from photo is selected (both render modes; in Follow-my-photo mode the scene is read as part of painting, so the step ticks off when painting starts).
- 2026-12-12: Fix — "Background from photo" in Fully painted mode: the photo is never sent in painted mode, so the background prompt pointed at a missing image. Now the photo setting is described in words first (describe_scene_from_reference on the vehicle photo, stage reading_scene) and woven into the prompt; empty description falls back to a plain backdrop. Faithful mode unchanged.
- 2026-12-12: Fix — background editor (and other pop-ups) opened hidden behind the garage render screen. Shared shadcn layers raised: dialog/drawer/alert-dialog/sheet z-[2600], popover/select/dropdown/tooltip/hover-card/context-menu/menubar z-[2700] (above info overlay 2000 / render screen 2300; ConfirmContext stays 3000). Escape now closes one layer at a time (lib/openDialog.js guard in VehicleInfoOverlay + RenderSheet).
- 2026-12-12: Rarity pills are tappable everywhere they show a score/reason (RarityBadge opens a portal popover; separate info button + `explain` prop removed). Works inside clickable cards (stops the card opening) and from the keyboard.
- 2026-12-12: Button style sweep — new standard btn-danger-cozy + btn-toggle-cozy (index.css). ~35 one-off buttons moved onto standard classes (deletes/remove/stop -> danger; load-more, route actions, render cancel, admin refresh/view, tour key guide etc. -> ghost; streak Scan now + admin news Add -> primary; Follow / Interested (detail + cards) / I am here / Owned / location choices / route Public -> toggle). Follow now plain until following, then filled.
- 2026-12-12: Garage render Save/Cancel restyled to standard btn-primary-cozy / btn-ghost-cozy (matching Regenerate). Standing button-style rule added to PRD + Code Atlas.
- 2026-12-12: Rarity confetti + Epic/Legendary toast now fire once per scan (session Set in ResultView) — no repeat when returning from the render step to details.
- 2026-12-12: Garage render screen renders a private draft: Regenerate / Cancel / Save (Back & Escape = Cancel). New routes/sprite_drafts.py (start/poll/cancel/save/discard), shared parse_render_opts, drafts hidden from feed/map/public scan and deleted with vehicle/account; badges + Technical look progress apply on Save. Fixes Remove artwork leaving stale art in the garage view (Remove no longer shown there).
- 2026-12-12: Garage info screen: full render form replaced by a compact "Render artwork" pill that opens a full-screen render screen (RenderSheet wrapping the post-scan RenderStep; no Collect, no step-2 wording; Back/Escape return to info).
- 2026-12-12: Garage info screen zooms open from the tapped card (clip-path) and shrinks back on X/Escape; swipe down from top closes it on touch devices (snaps back under 110px, flick >50px closes; ignores inputs/sliders; reduced-motion = fade). hooks/useOverlayMotion.js.
- 2026-12-12: Garage vehicle info overlay is single-vehicle only: removed desktop + mobile prev/next arrows and ArrowLeft/ArrowRight keys (Escape still closes).
- 2026-12-12: Garage vehicle info overlay: removed left/right swipe navigation; overlay locked to vertical scrolling (touch-pan-y, overflow-x hidden). Arrow buttons still navigate.
- 2026-12-12: Community feed toolbar now matches Garage layout (tabs row, search + Filter & Sort row on sm–lg; single row on lg+).
- 2026-12-12: Garage toolbar layout fix for wide phones/tablets (tabs own row, search + Filter & Sort + Types row below until lg; button labels no-wrap).

## 2026-12-12 — Discord removed
- Removed Discord CTA cards (Feed, Support), welcome-tour button, SOCIAL_LINKS entry (frontend lib/social.js now empty -> SocialLinks renders nothing), email footer social link (footer "Follow along" line only renders if SOCIAL_LINKS non-empty). Deleted lib/discord.js + components/DiscordIcon.jsx. Support subtitle no longer mentions Discord.

## 2026-12-12 — Docs refresh
- Rewrote README (Art Garage overview, setup, Handoff & operations: read order, all env vars, encryption-key warning, tests, hosting needs, first-admin steps) and rebuilt CODE_ATLAS from the current tree. PRD: git rule corrected (owner saves direct to main) + standing docs-upkeep rule.

## 2026-12-11 — Stop false "Resend degraded" alerts on preview
- Cause: test accounts (@example.com) get "New sign-in" emails; Resend rejects reserved domains -> failed outbox rows -> heartbeat marked Resend degraded -> OPS alert emails.
- services/email.enqueue_email skips recipients on reserved domains (example.com/.org/.net, *.test, *.example, *.invalid, *.localhost) — returns True, nothing queued.
- integrations_health._check_resend ignores failed rows addressed to those domains. Preview Resend now "ok".

## 2026-12-11 — Dependency security: mongodb (dev) 7.5.0 -> 7.10.0
- OSV report: only vulnerable package was frontend devDependency `mongodb` (used only by e2e/helpers/db.js): GHSA-qmhq-mh7j-xr7c (critical, fixed 7.8.0), GHSA-77w5-j825-v4qm (high, 7.8.0), GHSA-c5cf-gf4q-92vj (moderate, 7.9.0). Upgraded via yarn to ^7.10.0. Report now 0 vulnerable (Python 154, Node 82). Outdated-but-not-vulnerable packages intentionally left.

## 2026-12-11 — "Garage Script" replaces Aurebesh wording (option 1, words only)
- styles.GARAGE_SCRIPT: original square-cell glyphs (2-5 strokes: bars, one angled cut/hook, <=1 dot/notch), must NOT reproduce or closely resemble real hanzi/kanji/kana/hangul, Latin letters/numerals, or any existing fictional alphabet. Used by all five Technical looks; every "Aurebesh"/"Star Wars" mention removed. No reference image (owner declined the extra AI cost).

## 2026-12-11 — Label cap lifted; patent title removed
- Cutaway/Exploded/X-Ray/Patent: callouts now "as many as the image has clear room for (typically 4 to 8)" on any clearly visible component; text_rules no longer say 2-3. Kept: no crossing lines, ONE tag per line, decorative glyph-only tags. Patent: glyph title row removed ("NO title, heading or caption line").

## 2026-12-11 — Per-look Technical badges + filters restored
- badges._TECHNICAL_LOOK_BADGES: Draughtsman (blueprint), Under the Hood (cutaway), Some Assembly Required (exploded), X-Ray Vision (xray, Eye), Patent Pending (patent, Stamp) — bronze, earned if the look was ever rendered (current art ∪ users.technical_looks_used). Technical Virtuoso icon -> Gem. Master of All Styles unchanged (Technical = 1, total 11).
- FILTER_STYLES: "Technical" (all looks) followed by each look. Community trends still folded into one Technical row.

## 2026-12-11 — Test iteration_23 fixes
- BUG-404: garage redraw no longer deletes the old artwork up front. Claim stores sprite_prev/art_style_prev; failure restores sprite_image + previous art_style (status stays failed so the message shows); cancel restores too; old file deleted only after a successful new render.
- BUG-405: users.technical_looks_used ($addToSet via gamification.note_technical_look, called from garage + scan render success) feeds _art_style_badges(technical_used) so Technical Virtuoso counts looks ever used, not just current art.
- BUG-403: light-panel trim skip threshold 249->253, cut ring+3 (catches white poster on ~250 surround).
- BUG-407 (no garage redraw for vehicles with existing artwork) — owner CLEARED it from the to-do list (2026-12); don't re-suggest. Owner also cleared 'test renders of the new looks' as a pending item.

## 2026-12-11 — "Technical" umbrella art style (5 looks)
- Looks (separate style ids, "group": "technical", all locked_bg + glyph tags + real badges kept): blueprint, technical_cutaway, exploded_view (rebuilt as 2-layer body lift, per-vehicle {LAYERS}), xray_view (new; black, keeps true paint), patent_drawing (new; line_art, cream #EFE6D2 paper, glyph title). styles.TECHNICAL_IDS.
- Badges: removed style_blueprint / style_technical_cutaway / style_exploded_view (owner choice; recomputed so existing holders lose them). New style_technical "Technical Virtuoso" (gold, all five looks). Style variety counts Technical as ONE (_style_group); Master of All Styles = 11.
- Filters: one "technical" filter value, expanded server-side in core/filters.py. Frontend FILTER_STYLES + styleCount (Feed/Garage), CommunityPanel style trends folded into one Technical row. ArtStyleTag still shows the specific look.
- StylePicker: one Technical tile -> "Technical look" sub-row (testids `${idPrefix}-technical`, `${idPrefix}-technical-looks`, `${idPrefix}-<lookId>`); defaults to Blueprint.
- BackgroundPicker: lock notes + swatches for xray_view (Ghost black) and patent_drawing (Patent paper).

## 2026-12-11 — White-poster trim handles off-white canvases
- _unbox_panel "light": threshold now relative to the outer ring (ring median >=249 => already full-bleed, skip; else panel = >= ring_med+5). Catches white posters on light-grey/off-white/beige canvases (240-244) that the fixed >235 cut-off missed. Verified on synthetic cases + owner's full-bleed boat (untouched) + dark exploded case.

## 2026-12-11 — Glyph labels -> decorative "callout tags"
- English kept appearing in/under labels: prompt framed them as labels that NAME parts. All three technical styles now describe decorative Aurebesh-style glyph tags that do NOT spell/name/translate anything, with no words/letters/numbers on, under or beside them.
- text_rule for all three now explicitly allows the vehicle's own real badges/name/livery (owner choice: keep real names) — removed conflicting "no brand text".

## 2026-12-11 — Boat fixes: per-vehicle exploded layers + white-poster trim
- exploded_view style_clause now has a {LAYERS} token filled in build_sprite_prompt by styles.exploded_layers(vt) (road / two_wheel / boat / air / rail / generic plans). Boat: superstructure, engines, ONE hull with props/rudders.
- sprites._unbox_panel(img, tone) generalises the trim: "dark" (dark-default styles) and "light" (white locked style = Technical Cutaway) inset posters. ai.generate_sprite passes panel_tone.
- Open question to owner: "MAID OF THE MIST" English text = real livery lettering kept by fidelity rule 1 (badges/decals/livery).

## 2026-12-11 — Exploded View v5
- Dashboard no longer separated (kept fitted in body shell behind windscreen; model kept rotating it). Interior layer = seats only.
- Drivetrain (engine/gearbox/driveshafts) only in chassis layer; bottom layer only wheels/brakes/springs/shocks/arms; mirrors/lights/handles stay on shell.
- Labels (cutaway + exploded): single line of glyphs only — no English subtitle, part numbers or model codes.

## 2026-12-11 — Lock backgrounds for Technical Cutaway + Exploded View
- New style flag `locked_bg` (blueprint, technical_cutaway, exploded_view). build_sprite_prompt + generate_sprite force {"mode":"default"} (so finalize/unbox also uses default); /backgrounds/surprise rejects locked styles; BackgroundPicker LOCKED_BG_STYLES map shows the lock note per style with its swatch.

## 2026-12-11 — Remove roll-cage priming; interior layer "lifted shell" rule
- Both technical styles mentioned "do NOT invent ... roll cage, wing or racing parts" — negative mention primed the image model to add a roll cage. Replaced with positive "only the stock components of this exact model ... nothing extra" (no named extras). Lesson: never name unwanted objects in image prompts.
- exploded_view dashboard: replaced facing-direction rule with "interior layer = exactly what you'd see if the shell were lifted straight up" (dash front under windscreen, seats behind, seat backs to the rear).

## 2026-12-11 — Exploded View: edge-to-edge black + one layer per part
- Owner render was 1024x1024 but model painted a white canvas with an inset black panel (+ drop shadow). New sprites._unbox_dark_panel (only for dark-default styles with bg mode default; ai.generate_sprite computes dark_default from style swatch): requires light outer ring, finds dark (<60) panel bbox >=40% area with dark edges, crops and extends with panel colour to a full square. Verified on the owner's render; white and already full-bleed images untouched.
- Removed "poster or t-shirt graphic" wording from exploded_view; new "EACH PART IN ONE LAYER ONLY" rule (shell empty, interior = seats+dash, chassis = engine/drivetrain, bottom = wheels/suspension).

## 2026-12-11 — Square artwork + full-bleed technical backgrounds + dashboard orientation
- gemini_client.generate_image now requests image_config aspect_ratio 1:1 (retries once without it on a 400 mentioning image_config/aspect). sprites._pad_to_square still backs it up.
- Cutaway/Exploded default bg clauses reworded to full-bleed (removed "poster field", which made the model draw an inset poster on a light canvas).
- exploded_view: dashboard-at-front rule + "fit the stack inside the square frame".

## 2026-12-11 — Cutaway/Exploded labels -> Aurebesh glyphs; exploded orientation; Blueprint line-art fix
- Blueprint annotations (measurements, labels, title block) also switched to Aurebesh-style glyphs.
- Both technical styles: 2-3 labels written in Aurebesh-style unreadable sci-fi glyphs (no Latin text); text_rule updated.
- exploded_view: "ORIENTATION IS CRITICAL" block (same camera angle as body, each part directly under its spot).
- Blueprint regression (white Evo rendered as solid white car): fidelity rule 1 "match paint colour" + glass rule overrode line art. New style flag `line_art` (blueprint) swaps paint/glass wording in build_sprite_prompt (paint_ref/keep_paint, outline-only glass) + stronger "main drawing pure line art, transparent panels" in style_clause.

## 2026-12-11 — Split Cutaway into Technical Cutaway + Exploded View
- technical_cutaway: whole vehicle, cut-open panels, NO detached parts; default bg Studio white #FFFFFF.
- exploded_view (new): 3-5 assemblies stacked on one vertical axis, nothing cut, each part once, dashed guides; default bg Poster black #0B0B0D.
- Both: exactly 2-3 labels on large obvious parts; text_rule allows only those.
- Badge style_exploded_view "Some Assembly Required" (Puzzle icon added to BadgeCard). styles_all = 13.
- StylePicker + BackgroundPicker (swatches, STYLE_SCENE) updated.

## 2026-12-11 — New art style: Technical Cutaway
- services/styles.py `technical_cutaway` (blend of cutaway + exploded view, leader-line part-name labels, default bg "Poster black" #0B0B0D). New optional style key `text_rule` overrides the prompt's "no added text" housekeeping (used in all 3 prompt modes in ai.build_sprite_prompt).
- Badge style_technical_cutaway "Under the Hood" (Cog); styles_all now "all 12 art styles", target = len(_ART_STYLE_IDS).
- Frontend: StylePicker ART_STYLES, BackgroundPicker default swatch + STYLE_SCENE presets. Filters/tags pick it up via ART_STYLES.
- Not verified with a real Gemini render (needs member's own key).
- Cutaway prompt v2 (after owner test render: wrong/duplicate labels, extra wheel, flipped parts): strict rules for cutaway (real layout, no invented roll cage), exploded parts (max 2-3, same orientation, drawn once, empty mount, dashed guides), labels (4-6 unique, line starts on part, no crossing).
- Blueprint also given a text_rule (measurements, short part labels, corner title block only).

## 2026-12-11 — Preview-only CSRF fix (notifications reappearing, inbox stuck)
- Cause: Emergent opens preview on a different *.preview.emergentagent.com host (cross-site; public suffix). Proxy rewrites HttpOnly cookies to SameSite=None;Partitioned but not the readable csrf_token (SameSite=Lax) -> browser dropped it -> every write 403 csrf_failed.
- Fix: core/config.CSRF_CROSS_SITE (HTTPS preview only) -> csrf cookie written as Secure; SameSite=None; Partitioned (manual header; Starlette partitioned needs Py3.14). Token also returned in X-CSRF-Token response header (login/session/me, CORS expose_headers); api.js falls back to it.
- Production unchanged (same-origin artgarage.app, SameSite=Lax).
- Preview CORS tightened: removed *.preview.emergentagent.com regex; preview now allows only CORS_ORIGINS + runtime APP_URL (the Emergent preview host). Other preview hosts get no CORS headers.
- License + ProfileEditor avatar now circular; "State Driver License" -> "Driver's License".

## 2026-12-11 — Frames everywhere + access-control review
- services/frames.attach_live_frames (shared): applied to /map/points, /map/routes, /routes/feed, trending routes, /routes/{id}, feed, /public/scan, scene of week.
- MapPage scan + route popups now framed (RouteCard/RouteDetail/EventDetail already were).
- Access-control check: tests/test_access_control_xuser.py (preview only) — second member blocked (403/404) on all 15 garage/route/event edit/delete endpoints + admin endpoints; owner data intact; owner edits still work. Notifications/push scoped to user_id. Admins may edit/delete any event/route by design (moderation).

## 2026-12-11 — Avatar frames in pop-out viewer + themed toasts
- MediaPopout, SceneGallery, SceneShowcase avatars now apply FRAME_CLASS[user_avatar_frame] (like FeedCard).
- community.py `_attach_live_frames`: feed, /public/scan/{id} and scene-of-week fill each owner's CURRENT avatar_frame from users (older records lacking the copied field now show frames).
- Toaster moved inside ThemeProvider as ThemedToaster with theme={themeMode(appliedTheme)} so toast text is light in dark mode.
- DB_QUOTA_MB secret added (live = Atlas plan size) for the Admin database gauge.

## 2026-12-11 — Production verified (artgarage.app)
- Live: API up; production DB = user's own Atlas (DB_NAME ArtGarage, fresh); boot guard passed; no Redis/R2/Resend/OpenAI errors (deployer check).
- www.artgarage.app 308-redirects to artgarage.app; CORS allows apex + www, rejects pixelgarage.net and unknown origins; no CORS errors in a real browser.
- Source maps no longer served; Bearer rejected; admin 401 unauthenticated; news (410 articles) + leaderboards OK.
- A temporary CORS_ORIGINS normalisation edit to core/config.py was reverted at the user's request.
- Next for owner: register with BOOTSTRAP_ADMIN_EMAIL on artgarage.app to claim admin, then set up two-factor.

## 2026-12-11 — Post-deploy security audit (artgarage.app)
- Code audit: PASS (no material issues; P3: CSRF cookie shared across subdomains, verify TRUSTED_PROXY_HOPS for prod edge).
- Live checks: HTTPS/HSTS, CSP, X-Frame-Options, nosniff OK; Bearer rejected; admin 401 unauthenticated; media traversal/export paths not served; /docs is SPA fallback (no API docs exposed).
- Found: production CORS_ORIGINS still allows https://pixelgarage.net and NOT https://www.artgarage.app (www serves the app but its API calls to https://artgarage.app are blocked) -> user must update CORS_ORIGINS system key (or redirect www -> apex) and redeploy.
- Found: frontend source maps public -> added GENERATE_SOURCEMAP=false to frontend/.env (takes effect next deploy).

## 2026-12-11 — Review it.21 follow-ups
- MFA verify/disable guess limit uses MAX_FAILED (5), not the 15-attempt password-account threshold.
- Support/bug/DMCA: retry dedupe only trusts rows marked `forwarded: True`; unfinished rows are retried (upsert) and rolled back on failure. Frontend retry key is tied to the exact form content (edits = new submission).
- AuthContext: a 5xx/network failure on /auth/session no longer shows members as guests; it keeps the current state (or loading on first load) and retries every 5s until the server answers.
- Open (it.21): remaining narrow races (MFA state changes or reset landing between final check and session creation, late-sweep reliability/media for in-flight events, reminders built from stale event data), legacy email-keyed MFA counters not migrated (fresh production DB has none).

## 2026-12-11 — Smaller-suggestions sweep
- Lockouts: MFA counter keyed `mfa:<user_id>` (email changes can't reset it); `_record_failure` restarts an expired counter and returns the count; MFA verify/disable atomically reserve a guess before checking (`_reserve_attempt`), refund for replayed/used codes. Used recovery codes tracked in `mfa_used_recovery_hashes` (retry -> "already used", not a wrong guess). `_mfa_challenge_or_none` re-reads mfa_enabled fresh.
- login_attempts rows carry `email`; reset/delete cleanup uses the indexed field (no suffix-regex scans).
- Erasure: removes outbox mail to every address the member used (current, pending, email-change history); blanks admin forwards naming them (scoped to ADMIN_INBOX); outbox worker re-reads the row right before sending; `schedule_late_sweep` re-runs erasure 15s after deletion to catch in-flight writes. Event reminders purged by exact link ($in, indexed).
- News: pinned fetch tries every public IP of the host, keeps non-default ports in the Host header; valid empty RSS/Atom feeds accepted; duplicate feed URLs (normalized) rejected with 409.
- Support/bug/DMCA: client `request_id` retry key -> same record/reference on retry; record rolled back if forwarding fails.
- Indexes: login_attempts.email, moderation_appeals.user_id, event_interest.user_id, scan_jobs.user_id, notifications.link, email_outbox.to.
- UI: verify-email redirect timer cancelled on leave; media Cache-Control max-age 300.

## 2026-12-11 — Reset cancels sign-ins + separate MFA lockout counter
- Password reset deletes pending MFA login challenges and outstanding sign-up verification links; keeps the mfa:<email> lockout counter.
- MFA challenges carry `pw_stamp` (user.password_changed_at at creation); /auth/mfa/verify rejects a challenge whose stamp no longer matches and re-checks right before issuing the session (closes in-flight races with a reset).
- /auth/mfa/disable records wrong codes on mfa:<email> and checks both counters; correct password logins don't clear it. Already-used valid codes no longer count as wrong guesses.
- Frontend: resetPassword signs the client out locally (sessions are revoked server-side).
- Open (review it.20): MFA counter keyed by email (changes with email); lock check vs record not atomic; stale user snapshot if MFA is enabled during an in-flight login; old verification link race for non-MFA accounts already closed by reset deleting links.

## 2026-12-11 — Two-factor hardening
- services/mfa.py `matched_step()`: finds the code's own time-step (±1 window, constant-time compare).
- routes/auth.py `_claim_mfa_code()`: atomic one-time consumption of a TOTP (claims the code's step via compare-and-set on mfa_last_step) or a recovery code (atomic $pull). Used by /auth/mfa/verify AND /auth/mfa/disable.
- /auth/mfa/activate stores the enrollment code's step, so it can't be replayed to log in.
- /auth/verify-email no longer creates a session for MFA-enabled accounts (returns {verified, login_required}; frontend sends them to /login).
- MFA code input uses a text keyboard so letter-containing recovery codes can be typed on phones.
- Open (review it.19): password reset doesn't revoke pending MFA challenges; password login clears the MFA-disable failure counter; replayed codes count toward lockout.

## 2026-12-11 — Complete account erasure
- New services/account_erasure.py: `erase_account_traces(uid, email)` (notification_log, moderation_appeals, ai_rate_events, email_changes, known_devices, alert_tokens, mfa_challenges, event_interest/checkins, notifications, push_subscriptions, event_reports, email_verifications, password_resets by user_id; content_reports by reporter_id; outbox mail to the member deleted and admin forwards naming their id blanked) and `purge_event_reminders(event_ids)` (removes every member's notifications linking to /events/<id>, relative or absolute).
- Used by member self-delete, admin delete-user, _reset_data, and single event deletion.
- Support/bug/DMCA submissions intentionally retained (support/legal records).
- Open (review it.18): concurrency races during deletion; TOTP adjacent-window replay + concurrent recovery-code reuse (MFA hardening).

## 2026-12-11 — Review follow-ups (iteration 17)
- MFA login gate now applies to ANY account with MFA enabled (fixes bootstrap owner, whose admin role comes from the verified owner email, skipping MFA).
- Production boot guard also requires MFA_RECOVERY_PEPPER (otherwise MFA silently disabled).
- admin_forward returns 503 to the visitor if the message couldn't be queued or sent (no false "received").
- Editing a news source only re-validates the feed when the URL actually changed.

## 2026-12-11 — Code-review fixes + earlier items 1-5 + tighter news check
- core/cache.py: single-flight locks are released after use (`_fill` helper) — no unbounded `_locks` growth from user-varied search keys.
- routes/media.py: in-process image cache entries expire after 60s (deleted photos stop being served by every replica within a minute; 304s re-verify existence after that); browser Cache-Control max-age 86400 -> 3600.
- services/email.py: Resend sends carry an idempotency key (`outbox-<id>`) so a retried timed-out send can't email twice; `admin_forward` (async) replaces fire_admin_forward — support/bug/DMCA/report forwards are durably queued before the API responds.
- News: new `storage.pinned_get_sync` (public IP pinned, TLS verified, no auto-redirects, size-capped); feeds fetched via `_feed_get_sync` re-validating each redirect hop (max 3). Admin create/edit of a news source validates the URL is a reachable public feed with entries BEFORE saving (400 otherwise; edit toast shows reason). Old tests using fake `.example` feed URLs now fail by design.
- KeyGenerator: old set hidden and button disabled while generating.
- Account deletion: hosted events (+check-ins, interest, event reports) were already deleted; now content reports on the user's vehicles/routes/events are deleted too.

## 2026-12-11 — Security audit hardening (SEC-001/002/P3) + launch guards
- news.py: feeds fetched only from public hosts; redirects disabled and each hop (max 3) re-validated (`_get_public`). storage `_ip_is_public` now also requires `ip.is_global` (blocks 100.64/10 etc.).
- server.py: `/api/support/contact|bug|dmca` added to `_CSRF_FOR_SIGNED_IN` (guests still allowed).
- RegisterRequest.name max_length=60 (+ signup input maxLength).
- www support: production CSRF cookie gets `Domain=artgarage.app` when the request host is artgarage.app or a subdomain (`auth._csrf_domain_for`); `.emergent.host` and preview stay host-only.
- Production boot guard: refuses to start if BYOK_FERNET_KEY / MFA_FERNET_KEY / BACKUP_ENCRYPTION_KEY are missing or not valid Fernet keys, or if the VAPID pair doesn't match.
- Account purge deletes only the current environment's R2 folder (preview no longer touches legacy `pixelgarage/`).

## 2026-12-11 — Live security keys rotated
- User saved fresh live values (generated via Admin -> System -> Key generator) for SECRET_KEY, MFA_RECOVERY_PEPPER, BYOK_FERNET_KEY, MFA_FERNET_KEY, BACKUP_ENCRYPTION_KEY, VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY. Preview values untouched (preview .env not modified; preview login + Fernet keys verified). Do NOT rotate these again once production has members.

## 2026-12-11 — Preview files in their own R2 folder + browser key generator
- services/storage.py: preview writes under `pixelgarage-preview/`, production stays `pixelgarage/` (same shared bucket). `APP_PREFIXES` / `app_prefix_of()` let preview still read/delete legacy `pixelgarage/` objects (media route, delete filter, account purge, avatar replacement).
- Admin -> System: new "Key generator" card (pages/admin/KeyGenerator.jsx) creates SECRET_KEY, MFA_RECOVERY_PEPPER, BYOK/MFA/BACKUP Fernet keys and a VAPID pair entirely in the browser (WebCrypto); copy buttons with select-to-copy fallback. Verified formats (Fernet round-trip, VAPID pair via py_vapid).
- Next: user pastes these into the LIVE slots only (preview values unchanged), before production has data.

## 2026-12-11 — Deep links + production-DB readiness
- NavigationManager: /support, /terms and /confirm-email-change open directly on a fresh browser session (no forced /home redirect).
- Redis (shared by preview + production) is now namespaced per environment: every cache/rate-gate/semaphore key is prefixed with `<APP_URL host>|<DB_NAME>:` (core/cache.py `_ns`), so preview data can't leak into production caches.
- server.py: `news_sources_id` unique index is created BEFORE seeding default sources, so two instances booting on an empty Atlas DB can't create duplicates.
- Production DB: user sets MONGO_URL + DB_NAME in Manage -> Secrets -> System keys (no Pro plan needed — owner connected Atlas without one; Atlas allowlist Emergent egress IPs), then redeploys.

## 2026-12-11 — Website domain moved to artgarage.app (production only)
- APP_URL is now a secret with separate slots: preview = Emergent preview URL, live = https://artgarage.app. Code default APP_URL -> https://artgarage.app.
- Replaced pixelgarage.net in: admin launch checklist, geo User-Agent, guest placeholder email, key-guide illustration; email footer link label + share Polaroid footer now show the APP_URL host (preview shows preview host).
- CORS_ORIGINS is platform-managed: it follows the custom domains linked on the deployment. User links artgarage.app (+www) and removes pixelgarage.net there to retire the old domain.
- Internal legacy identifiers (PixelGarage, sprite_*, demo.pixelgarage.app guest ids, DB name) intentionally kept.

## 2026-12-11 — Email moved to artgarage.app (user-authorized)
- Resend domain now `notifications.artgarage.app` (verified). Secrets updated by user (test+live): RESEND_FROM=`Art Garage <noreply@notifications.artgarage.app>`, ADMIN_INBOX + REPLY_TO=`info@artgarage.app`, VAPID_SUBJECT=`mailto:info@artgarage.app`.
- Replaced every `info@pixelgarage.net` / `noreply@notifications.pixelgarage.net` in code (config defaults, auth messages, admin checklist, Support/Privacy/Terms pages, EmailUnavailableNotice).
- Website domain (APP_URL, CORS_ORIGINS, share/OG links, pixelgarage.net labels) NOT changed yet - still pending user authorization.
- Test email sent from the new domain to info@artgarage.app (accepted by Resend).

## 2026-12-11 — Removed Emergent leftovers + integration health check
- Removed the Emergent PostHog analytics/session-recording script from `frontend/public/index.html` (matches the cookie banner's no-trackers promise).
- Uninstalled unused `emergentintegrations` (user-authorized); `litellm` kept. requirements.txt refrozen.
- `EMERGENT_LLM_KEY` / `EMERGENT_PUSH_KEY` are platform-managed secrets: unused by code, can't be deleted from the app side.
- Health check (all OK): MongoDB, Redis, R2, OpenAI moderation, Resend (domain notifications.pixelgarage.net verified), VAPID keys set, Gemini API reachable, OSM tiles + Nominatim, Open-Meteo, OSV.dev, news feeds (435 articles). Queued emails are only to the fake test address.

## 2026-12-11 — Artwork + recognition safety checks
- `generate_sprite` now runs fail-closed OpenAI image moderation on the finished artwork at full resolution (`require_safe_artwork`); blocked/unavailable -> `ArtworkRejected`, render ends `failed` with `sprite_error`, nothing saved (scan + render/regenerate paths). Render toasts show the reason.
- `moderate_recognition`: AI recognition text (make, model, trim, year, colour, livery, body style, confidence, description, photo description, generation, year range, rarity reason, hint) checked fail-closed (no appeal whitelist) before a scan job saves or a saved-photo re-scan updates; blocked -> scan error / 400, outage -> 503.

## 2026-12-11 — Encyclopedia safety check
- `POST /api/vehicle-info`: newly AI-written entries (summary, fun facts, specs, generation, year range) pass `moderate_user_text` BEFORE being saved to `vehicle_info` (shared by the Garage info panel + Encyclopedia). Blocked/unavailable -> nothing saved, response `safety_blocked` (+`safety_unavailable`). Empty AI results are no longer saved.
- VehicleInfoOverlay shows `info-safety-blocked` notice; blocked responses aren't session-cached.
- Open: entries saved before this change are not re-checked (fresh production DB has none).

## 2026-12-11 — Stricter moderation (fail closed on unclear answers)
- `services/ai.py`: text + image moderation now raise ModerationUnavailable (block, "safety check unavailable") when OPENAI_API_KEY is missing, results are empty, or `flagged` is not a boolean (`_moderation_decision`).
- Uploaded style-reference images are moderated for every render (was only "scene from reference").
- Detail corrections now include `year` in moderation.
- Scan page: a refused Collect on the artwork step returns to the details view so the inline message is visible.

## 2026-12-11 — New web-only Full Stack job: setup + 3 fixes
- Installed missing backend/frontend deps; preview boots (R2 storage initialized, Redis ping OK, 34 news sources seeded).
- Deleted leftover `/app/mobile` (only a stray yarn.lock) so the platform no longer detects a mobile app.
- Provisioned secrets: STORAGE_* (R2), REDIS_URL, OPENAI_API_KEY, RESEND_API_KEY.
- Preview `APP_URL` set in backend/.env (git-ignored) so verify/reset links point at the preview; production still defaults to https://pixelgarage.net.
- Fix: `POST /garage/{id}/collect` now moderates make/model/color/trim edits BEFORE setting collected=true (rejected edits no longer publish).
- Fix: `PATCH /garage/{id}/details` (Render path) now moderates edits before saving (shared `_moderate_detail_edits`).
- Test accounts re-seeded on preview (see test_credentials.md). Testing agent iteration_8 run; remaining review findings left open (pre-existing code).

## 2026-12-11 — Removed news de-duplication → zero reliance on the Emergent universal key
The news dedup classifier was the only code using `EMERGENT_LLM_KEY`. Removed it entirely so the app no longer depends on the universal key at all.
- `services/news.py`: `_dedup` is now a pass-through (articles keep an empty `also_covered_by` to preserve the API/frontend shape). Deleted `_classify_duplicate_groups`, `_apply_groups`, `_merge_group`, `_DEDUP_SYSTEM_PROMPT`, `MAX_DEDUP_TITLES`, `DEDUP_TIMEOUT`, and the `generate_text`/`GOOGLE_DEDUP_MODEL`/`json` imports.
- `services/gemini_client.py`: removed the shared-key path entirely — dropped `_emergent_chat`, `_emergent_message`, the `use_shared_key` param, and the `EMERGENT_LLM_KEY`/`EMERGENT_TEXT_MODEL` imports. `generate_text`/`generate_image` are now BYOK-only.
- `core/config.py`: removed `EMERGENT_LLM_KEY`, `EMERGENT_TEXT_MODEL`, `GOOGLE_DEDUP_MODEL`, `SHARED_AI_CONFIGURED`.
- `routes/scan.py`: removed the dead `SHARED_AI_CONFIGURED` fallback block.
- `services/integrations_health.py`: `_check_ai_provider` now reports the BYOK model instead of checking the universal key.
- Tests: repaired `test_news.py` / `test_news_swr.py` (dedup tests now assert pass-through), fixed `test_byok_gemini_key.py` monkeypatch.
- **Result: no `EMERGENT_LLM_KEY` / universal-key reference anywhere in app code.** Verified: F-lint clean, full suite collects 1168 tests / 0 errors, dedup + AI unit tests 8/8, backend boots, `GET /api/news` returns 435 articles (each with `also_covered_by: []`). The `EMERGENT_LLM_KEY` secret is now unused (it's managed, so left in place — harmless).

## 2026-12-11 — Emergent universal key is now explicit opt-in (no implicit fallback)
Previously `generate_text`/`generate_image` fell back to the Emergent universal key for ANY keyless call (`_use_emergent()`), which *implied* member-facing AI could silently use the owner's key. In practice only news de-duplication was keyless, but the code allowed more.
- `services/gemini_client.py`: removed `_use_emergent()`. `generate_text` now takes an explicit `use_shared_key: bool = False`; the Emergent path fires only when a caller opts in (`use_shared_key and not api_key and EMERGENT_LLM_KEY`). A keyless member call now stays on the google client and fails fast instead of silently using the shared key.
- `generate_image`: removed the shared-key branch entirely — image generation is always BYOK.
- `services/news.py`: `_classify_duplicate_groups` (the only legitimate shared-key user) now passes `use_shared_key=True`.
- `core/config.py`: removed the now-unused `EMERGENT_IMAGE_MODEL` constant; updated the `EMERGENT_LLM_KEY` comment to reflect it's an explicit opt-in for system jobs, not an implicit fallback.
- Net effect: the ONLY code path that can reach the Emergent universal key is news de-duplication. All member-facing AI (recognize, sprite, surprise background, vehicle info/blurb, reference descriptions, scene/style relevance) is BYOK-only, matching the standing "no owner-key fallback for member AI" rule — now enforced in code, not just by convention.
- Verified: F-lint clean, backend imports + boots clean, AI unit tests 6/6 (BYOK fresh-client + shared-singleton seams). Behavior is logic-equivalent for all real flows (member calls always passed a key; news dedup now opts in explicitly).

## 2026-12-11 — Repaired 3 stale test files (post-refactor drift)
Three test files had hard import errors (symbols removed in earlier refactors) so they couldn't even collect. Repaired — not deleted — since each held valuable, still-valid coverage:
- `test_diecast_vehicle_type.py`: `compute_rarity` → `rarity_from_ai` (rarity is now AI-score-based, not community-count-based; diecast short-circuit intact). Updated the 3 rarity assertions.
- `test_byok_gemini_key.py` + `test_iter95_security_hardening.py`: removed the obsolete `FREE_SCAN_LIMIT` free-tier-ceiling concept (scan model is now pure BYOK: has key → `scan_limit=None`/unlimited, no key → `0`). Replaced the old 429 monthly-ceiling tests with the current **403 `own_key_required`** gate tests (`routes/scan.py`). Rewrote `TestApiKeyThreading` to mock the real seams (sync `client.models.generate_content`; google shared-singleton path vs Emergent-universal-key path) — the old async/`.aio` mock had started leaking a real AI call.
- Removed now-unused imports (`asyncio`, `datetime`, `pytest`) from iter95.
- Verified: full suite collects **1178 tests, 0 collection errors** (was 3 errors). Repaired logic passes (47 passed in the diecast+iter95 run; BYOK unit classes 8/8). Remaining failures when running many integration tests at once are the known registration IP rate-limit (429 sign-up throttle), not test defects. Test-only changes — no application code touched.

## 2026-12-11 — Dropped mobile app → web-only (backend cleanup)
Decision: maintain Art Garage as a **web app only**; the Expo/React Native client is retired.
- **Removed:** `/app/mobile` (entire Expo client, ~959 MB) and its `mobile` supervisor service (`supervisord_mono_mobile.conf`, port 3001).
- **Backend mobile-only code stripped:**
  - Deleted `services/emergent_push.py` (native SuprSend push relay).
  - `services/push.py`: dropped the `fire_native_push` relay call — **web push (pywebpush/VAPID) is unchanged** and still fires.
  - `routes/push.py`: removed the native `/api/register-push` endpoint + `MobilePushRegistration` model; web push endpoints (`/api/push/*`) unchanged.
  - `routes/auth.py`: removed `_mobile_is` / `_mobile_token_payload` / `_mobile_token_payload_mfa` — login/register/MFA responses **no longer leak `session_token`/`mfa_pending` in the body**; auth is HttpOnly-cookie only. Removed the `X-MFA-Pending` header fallback.
  - `auth.py` `_token_from_request` + `server.py` CSRF middleware: removed the `Authorization: Bearer` alternate session path — auth is now **HttpOnly-cookie + CSRF double-submit only**.
- **Kept (intentional, web-used or production-inert):** the CORS `allow_origin_regex` for `*.preview.emergentagent.com` (shared web preview + browser-testing allowance; `None` in production) — only de-mobiled the comment. `mobiletester@`/`mobileadmin@` accounts + `seed_mobile_*` scripts (web test fixtures). `EMERGENT_PUSH_KEY` env key left untouched (unused, harmless).
- Verified by testing agent (iteration_51): **backend 20/20 PASS** + web UI login smoke — cookie auth works end-to-end, no `session_token` in body, CSRF enforced, Bearer path dead (401), `/api/register-push` gone (404), web push + notifications intact.

## 2026-12-11 — Pre-publish review + security audit + admin key-redaction hardening (backend)
- **Read-only pre-publish review** delivered (no code/config changes from the review itself). Verdict: web + backend are in good shape to publish. The readiness scanner's two "blockers" (non-wildcard `CORS_ORIGINS` allowlist + git-ignored `.env`) are intentional production-safety protections and were **kept as-is** per the user.
- **Security audit** (read-only): confirmed strong posture — bcrypt + hashed session tokens, CSRF double-submit, dual IP/account login lockout + register/forgot-pw/resend rate limits, all 45 `/admin` handlers gated by `require_admin`, SSRF guard on storage fetch, Fernet-encrypted BYOK keys never returned to clients, public profiles strip coordinates (home area name-only + opt-in). No critical/high findings.
- **Hardening applied (user-approved #1):** `GET /api/admin/scan-usage` now reduces each user's `gemini_api_key_enc` ciphertext to a presence flag (`"set"`/`None`) immediately after fetch, so raw key material never lingers in memory or risks leaking. `has_gemini_key`/`scan_limit_for` behavior unchanged.
- Verified by testing agent (iteration_50): backend 5/5 — admin 200 + full response shape, `limit ∈ {None,0}` parity vs BYOK presence (Owner→`null`, member→`0`), no `gemini_api_key_enc`/Fernet `gAAAAA` leak in response, `require_admin` still returns 403 for member + unauthenticated.
- **Marker cleanup (#4):** scanned — the earlier "87 markers" were JSX `placeholder=` attributes (real UI) + test-file references. No production stubs/dead mocks found. `FAKE_AI` fake-mode is env-gated CI scaffolding (off in prod); 2 `holidays.py` TODOs are legitimate yearly-table refresh notes (coverage through 2030). Nothing removed.
- **Redis (#2):** `core/cache.py` reads `REDIS_URL` (managed secret, no `.env` line — expected); user confirmed it's in place, so cache + rate limits are shared across pods.

## 2026-12-10 — Restore-from-appeal + appeal outcome notice (web + backend)
- **Approve & allow:** admin can approve an appeal from the Inbox → the exact rejected text is added to a `moderation_whitelist` (normalized trim/case/whitespace, hashed) that is checked at the top of `moderate_user_text`/`moderate_scene_prompt`/`moderate_style_prompt`, so the member (and anyone) can resubmit that exact text. Per-exact-text scope — other unsafe text stays blocked. **Dismiss** resolves without whitelisting.
- **Outcome notice:** approving or dismissing creates a `moderation` notification for the member ("Appeal approved — you can resubmit it now" / "Appeal reviewed — stays blocked, please edit").
- Admin Inbox appeal cards gain "Approve & allow" / "Dismiss" buttons and an Approved/Dismissed outcome badge; resolving refreshes the Inbox badge.
- Backend: `POST /admin/appeal/approve` + `/dismiss` (`_resolve_appeal`), `services.ai.is_whitelisted/add_to_whitelist`.
- Verified by testing agent: backend 12/12 (incl. per-exact-text scoping + normalization + notifications), frontend E2E (approve resolves card, badge drops, outcome badge in archived view).

## 2026-12-10 — Appeal path for rejected text (web + backend)
Members can now flag a wrongly-rejected entry for owner review (one-tap; reviewed in the admin Inbox only — no email, no member note).
- Frontend: `FieldError` gains an optional `appeal` prop — when a rejection shows, a "Think this is a mistake? Request a review" button appears, posts the rejected text + reason + field, and swaps to a "Thanks — sent for review." acknowledgement. Wired into every moderated form (profile, route save, event, manual entry, scan result + corrections, render button, regenerate drawer, route notes).
- Backend: `POST /api/moderation/appeal` (auth + rate-limited) stores to `moderation_appeals`. Admin `GET/POST /admin/appeal` (list/update/read-all) mirror the bug/message endpoints; `/admin/counts` includes `appeal` in the total; guest-purge cleans the collection.
- Admin Inbox: new "Appeals" category + card (field, rejected text, reason, read/archive), and the Inbox tab badge includes appeals.
- Verified by testing agent: backend 13/13, frontend E2E (appeal button → sent state; admin inbox card + badge). Render-flow appeal grep-verified (same pipeline; needs a member Gemini key to exercise live).

## 2026-12-10 — Auto-scroll to rejected field (web)
- `FieldError` now scrolls itself (and the field above it) into view with `scrollIntoView({behavior:'smooth', block:'center'})` whenever a message appears. Centralized in the shared component, so every moderated form (profile, route, event, manual entry, scan result, render, regenerate) inherits it with no per-form code. Verified live: an obscene bio submit centers the bio field + its inline error in the modal.

## 2026-12-10 — Inline rejection messages for moderated text (web + backend)
Replaced the transient toast with a persistent, inline reason shown on the offending field (or by the Save button) when user text is rejected — across all text forms.
- Backend: all moderation 400s now return a structured `detail: {code, field, message}` via new `services.ai.moderation_error`. Collect keeps its `details_rejected`/`note_rejected` codes (now also with field+message); every other moderated field (profile name/bio/dream_car/home_location, event title/description/location, route name/notes, manual-entry details, render style_prompt/background/hint, register name) carries `field`+`message`.
- Frontend: new `FieldError` component + `moderationReject()` helper (`lib/api.js`); `formatApiError` now unpacks `{message}`. Wired into ProfileEditor, RouteSaveDialog, EventFormFields, ManualEntryForm, ResultView (+ ScanPage collect), MakeSpriteButton, SpriteControls, RouteDetailContent. Messages persist (no auto-dismiss), clear when the field is edited, and non-moderation errors still fall back to a toast.
- Verified by testing agent: backend contract 14 passed, iter46 regression 18/18, frontend E2E (inline error persistent + clears on edit).

## 2026-12-10 — Content-moderation gap closure (backend)
Audited all user-entered text for moderation + sense-checking; closed the public-facing gaps (approved A, B, C, D, F; private vehicle-notes edit E intentionally skipped):
- **A** `POST /garage/{id}/collect` — result-screen quick corrections (make/model/color/trim) now run through `moderate_user_text` (was unmoderated; manual-entry path already was). Rejects with `details_rejected`.
- **B+C** `PUT /profile` — `dream_car` (make+model) and `home_location.name` now moderated (dream_ride already was).
- **D** `POST /events` + `PUT /events/{id}` — event `location.name`/`address` now moderated via new `_moderate_location` helper (title/description already were).
- **F** `POST /garage/{id}/sprite` — artist/movement `style_prompt` now uses new `services.ai.moderate_style_prompt` (OpenAI safety + Gemini RELEVANCE sense-check), matching the background scene prompt. Rejects gibberish/instruction/off-topic; allows real artists, movements, and style descriptions.
- Safety layer (OpenAI omni-moderation) is server-side and fails CLOSED; relevance layer (Gemini, member key) fails open. Verified by testing agent: 18/18 backend tests pass (iteration_46.json).

## 2026-12-10 — Paste-to-upload for image boxes (web)
- Reference artwork box (StylePicker): members can now paste a clipboard image (Ctrl/Cmd+V) directly into the box; a document-level paste listener is active only while the box is visible (the box can't hold focus since clicking opens the file picker). Copy: "Drop, paste, or click".
- Vehicle photo uploader (CapturePanel): same paste support added while the upload dropzone is shown (not demo). Copy: "Drop, paste, or click" (iOS copy unchanged).
- Verified live: synthetic paste event loads the image into the capture preview and the reference preview on both surfaces; compiles clean.

## 2026-12-10 — Reference artwork tile: inline helper + upload box (web)
- StylePicker: renamed the "Upload Reference" / "Change reference" tile to **Reference artwork** and removed its inline info (ⓘ) button.
- Selecting the tile now reveals (a) the former info helper text and (b) a dashed drag-and-drop/click upload box mirroring the original vehicle-photo uploader (`*-ref-panel` / `*-ref-dropzone`), instead of immediately opening the OS file dialog. Dropping or choosing an image shows the existing reference preview; toggling the tile off clears the reference.
- Unchanged: backend `custom` style, palette controls, test ids `*-custom` / `style-ref-info`.
- Verified live in preview (vehicle overlay): tile label, helper text, and upload box all render; compiles clean.

## 2026-12-10 — Rename artist/movement style tile to "Custom" (web)
- StylePicker: the "Name an artist or movement" tile is now labelled "Custom" (Type icon unchanged, same `custom` backend style + test ids `*-prompt-toggle`/`*-prompt-input`).
- Helper text below the input now reads: "Name an artist or movement, or describe an artistic style — the AI renders your vehicle in that look only, never its actual artwork." (reuses the prior reminder wording).
- Placeholder updated to "e.g. Van Gogh, Art Deco, dreamy pastel".
- Verified live in preview (vehicle overlay render controls): tile reads "Custom", helper text + placeholder render correctly, compiles clean.

## 2026-12-10 — Render/background validation sense-checks (web)
- Render button is now disabled when the art style is "Name an artist or movement" (custom, no reference) but the prompt box is empty — applied to MakeSpriteButton (capture RenderStep + vehicle overlay) and SpriteControls' Regenerate confirm button. Enables once text is entered.
- Closing the background window with Custom selected but no text entered now falls back to the style's Default (handleOpenChange in BackgroundPicker).

## 2026-12-10 — Background picker: previews + AI Surprise (web + backend)
- Color tab: added a live swatch preview beside the colour picker (same-row layout as gradient).
- Scenes tab: removed the random "Surprise me" button.
- Custom tab: added an AI "Surprise me" that calls POST /api/backgrounds/surprise with the current art style and fills the box with a one-off, style-grounded background scene description.
  - Backend services/ai.generate_background_prompt() uses the member's OWN Gemini key (GOOGLE_TEXT_MODEL via generate_text) — NO owner-key fallback. The route gates on decrypt_user_key (403 own_key_required when absent), rate-limits via enforce_ai_rate, blocks the Blueprint style (400), and returns {prompt} (≤200 chars, describes only the background, SFW). Output still passes the existing render-time safety audit.
- Verified e2e: color preview same-row; scene surprise gone; custom AI surprise round-trips and shows the key-required message for a keyless account (BYOK gate). Success path requires a member Gemini key, not runnable in tests.

## 2026-12-10 — Style/background picker tweaks (web)
- "Name an artist or movement" is now a standalone, mutually-exclusive style selection (StylePicker): choosing it deselects the preset tiles (and clears any upload reference); choosing a preset or Upload Reference clears it. Upload Reference highlights only when a reference image is set; artist/movement highlights when a text prompt mode is active (both map to the custom backend style).
- Scenes background tab: added helper text "Or describe a custom scene using Custom".
- Gradient background tab: preview bar now sits on the same row as the colour picker (was wrapping below on mobile).

## 2026-12-10 — Background picker revamp (web + backend)
- Gradient mode: added a live preview bar to the right of the colour picker.
- Removed the Finish section entirely (none/duotone/card no longer offered or sent).
- Scenes: removed the Popular preset-pair section (kept Surprise me); removed the More options (time-of-day/weather) section.
- Per-art-style scene presets: Setting and Vibe chips are now a curated subset per style (STYLE_SCENE map in BackgroundPicker). Surprise me picks from the style's curated set. Custom shows the full list.
- Blueprint: backgrounds are disabled — the picker shows a locked explanatory note instead of the Customize trigger, and ai.py forces Blueprint renders to its own default backdrop regardless of any background value submitted.
- All scene keys remain valid server-side; omitted finish/tod/weather simply default off. Verified via DOM assertions (gradient preview present; finish/popular/more-options/tod counts 0; 5 curated settings) and a backend prompt-assembly check (blueprint ignores scene input; pixel_art still honours scenes).

## 2026-12-10 — Per-style default backgrounds (web + backend)
- The "Default" artwork background is now style-specific instead of always neutral grey. Each of the 10 preset art styles has a themed flat (non-scene) default backdrop in its own idiom; Custom keeps neutral grey.
  - pixel_art sky blue, watercolour cold-press paper, comic_ink halftone white, oil_painting canvas taupe, synthwave synth night, pencil_sketch sketch paper, papercraft cut-paper cream, low_poly faceted mist, pop_art pop yellow, blueprint blueprint-blue + faint drafting grid.
- Backend: services/styles.py `_DEFAULT_BG` attaches `default_bg` (swatch/label/clause) per style; backgrounds.build_background_clause takes an optional 4th arg `default_bg` and uses it in the `default` branch (else neutral grey); ai.py passes `st.get('default_bg')`. Computed at render time — existing artworks unaffected; only future default renders change.
- Frontend: BackgroundPicker gained a `styleId` prop + STYLE_DEFAULT_BG map (mirrors backend); the Default tab, trigger swatch and summary ("Default · <label>") now reflect the selected style. Threaded styleId from RenderStep, SpriteControls and VehicleInfoOverlay.
- Verified by testing agent (iteration_45): 50/50 backend tests pass; picker summary live-updates per style. Actual rendered output needs a member Gemini key (BYOK), not run in tests.

## 2026-12-10 — New art style: Blueprint (web + backend)
- Added a 10th preset art style "Blueprint" (detailed cyanotype blueprint illustration: blue ground, white/cyan linework, dimension callouts, annotations, drafting grid, title block, multi-view) integrated like every other style: StylePicker tile, backend STYLES registry entry (styles.py) consumed generically by services/ai.py, and a badge.
- Badges: added style_blueprint ("Draughtsman", Ruler icon, bronze); bumped Master of All Styles (styles_all) to "all 11 art styles" (target 11); catalogue 181→182. BadgeCard imports Ruler. Updated tests/test_iter25_art_style_badges.py constants.
- Verified by testing agent (iteration_44): 8/8 backend tests pass, /api/badges=182 with style_blueprint, picker shows the Blueprint tile and it's selectable. Note: actual AI render output needs a member's own Gemini key (BYOK) — not run in tests.

## 2026-12-09 — Garage: Events tab + Types drawer (web)
- Added an Events category to the Garage toggle (Vehicles / Routes / Events), showing the signed-in user's own hosted events via EventsPanel (scope="mine") with a search box and a faceted Type Filter & Sort — mirroring Vehicles/Routes. EventsPanel gained a `backTo` prop so the Garage event detail returns to /garage?tab=events.
- Moved "Types" out of the toggle into a "Types" button on the Vehicles tab (next to Filter & Sort) that opens a bottom drawer containing TypeExplorer. "View all … in garage" closes the drawer, switches to Vehicles, and applies the type filter.
- Fixed onViewAll setting filterType to a string (multiselect expects an array) which crashed ActiveFilterChips.

## 2026-12-09 — Create radial: labels + blur backdrop (web)
- Renamed the bottom "Create" button and desktop dropdown button to "New"; renamed the vehicle radial label to "Capture".
- Added a gentle blur/dim backdrop below the New button and radial icons that obscures the rest of the nav bar + screen bottom and fades out above the icons. Implemented by portaling the blur + "+"/arc cluster to document.body (the nav's own backdrop-blur stacking context prevented an in-nav blur from covering the whole bar); a spacer preserves bar layout. Added short text labels (Capture/Route/Event) under each radial icon.

## 2026-12-09 — Mobile create radial redesign (web)
- Replaced the stacked full-width labeled pills + dark backdrop with small circular icon-only buttons arranged in a semi-circle above the "+" create button. Removed the black/blur overlay (now an invisible tap-to-close catcher). Desktop Create dropdown unchanged.

## 2026-12-09 — Community/Garage category toggle fit (web)
- CategoryToggle now fills the column on mobile (flex w-full, segments flex-1) and reverts to natural inline width at sm+, fixing the Vehicles/Routes/Events bar overflowing past other elements on narrow devices. Icons set shrink-0.
- Removed vehicle/route count bubbles from both the Community feed toggle and the Garage toggle (+ dropped the now-unused /routes/feed/count and /routes/count fetches) to free up room.

## 2026-12-09 — Home CTA copy tweaks (web)
- Home action cards: "Scan a ride" → "Capture a ride"; route card tag "Log it" → "Track it" and title "Track a route" → "Log a route"; event card tag "Gather up" → "Plan it".

## 2026-12-09 — Create flow: route picker page + back-button rules (web)
- The route entry page (/routes/new) now shows an in-page picker (Record live / Draw on map / Import GPX), matching what the old modal offered, instead of defaulting straight into live recording. "Log a route" (radial/dropdown + Home CTAs) lands here.
- Main route and event entry pages have no back button; the individual Record / Draw / GPX route pages have a Back button that returns to the route entry picker.
- Removed the now-unused RouteModePicker modal; "Log a route" navigates to the entry page.

## 2026-12-09 — Central create radial + route/event create pages (web)
- Mobile bottom-nav center button is now a "+" that opens a 3-option radial (Capture a vehicle / Log a route / Host an event); desktop top-nav shows a matching "Create" dropdown.
- Hosting an event is now a full page (/events/new) mirroring the capture page; the EventForm modal is retained only for editing an existing event (extracted shared fields into EventFormFields).
- Removed the standalone "New route" (Garage) and "Host an event" (Events tab) buttons; Home CTAs/quests now link directly to /routes/new and /events/new.

## 2026-12-09 — Theming: dedupe medal palette (web)
- Extracted the duplicated gold/silver/bronze leaderboard medal color map into one shared `RANK_STYLE` constant in `lib/tier.js`; CommunityPanel and MapPage now import it instead of each defining their own identical copy.

## 2026-12-09 — Nomenclature pass (web)
- Standardized the AI-image vocabulary to the verb "Render" + noun "artwork" everywhere user-facing: "Render artwork", "Rendering your artwork…", "step 2 — render artwork", the optional-render reminder, ResultView CTA, the SpriteToggle label/help/aria, and the MakeSpriteButton defaults. ("Share artwork" already matched; the "Pixel Art" style name is unchanged.)
- Fixed old-brand leftovers in user-visible output file names: downloaded photo is now `art-garage-<timestamp>.jpg` and the shared artwork file is `art-garage.png`. Added "art garage"/"artgarage" variants to the weak-password blocklist. (pixelgarage.net domain and info@pixelgarage.net email intentionally left unchanged.)

## 2026-12-09 — Events filter: multiselect + faceting (web)
- Events "Type" filter is now multi-select with facet counts (only event types present in the current scope/search are shown, each with a count), matching the Vehicle/Route filter menus. Active filter chips render one per selected type; Show and Sort remain single-select like their counterparts.

## 2026-12-09 — Events tab made consistent with Vehicles/Routes (web)
- Lifted the Events controls into FeedPage's shared sticky bar: Category toggle → Search box → Filter & Sort (+ Host an event button), matching the Vehicle/Route tabs.
- Moved the events scope (Upcoming/Past/Mine), type, and Near-me sort into the shared Filter & Sort menu (with Active filter chips); removed the old bespoke "Real-world meetups" heading, segmented control, near pill, inline search, and type-chip row.
- EventsPanel is now a controlled grid (parent owns scope/type/search/sort); retained Happening-now section, Interested toggle, host form, and near-me distances. Empty states now use the shared EmptyState.

## 2026-12-09 — Community page tweaks (web)
- News tab: removed the redundant "Vehicle news" heading (the tab is already labelled News).
- Feed and News tabs: moved the search box above the Filter & Sort control (Feed order is now Category → Search → Filter & Sort).

## 2026-12-09 — UI consistency pass (web)
- Adopted the standard PageHeader on Admin and Route-record pages (removed their hand-rolled copies). Kept the deliberate exceptions: Encyclopedia/Route detail pages (heading is the item name + hero/back-link) and the public profile (driver-license card, matching the owner profile).
- Formalized the pill button tier with a tokenized `.btn-pill-cozy` class and documented the rule (chunky rounded-xl for primary/structural actions, rounded-full pills for compact contextual actions). Replaced hand-rolled share / view-on-map pill strings with the token.
- Map marker-popup image placeholder now uses a Skeleton pulse (matching the app-wide image-loading vocabulary) instead of a lone spinner.

## 2026-12-09 — Vehicle overlay layout reorder (web)
- Scanned pill now overlays the bottom-right of the artwork/photo image.
- Generation bar (gen/range + generations-collected) moved to directly below the year/color/trim line.
- Rarest/spotlight pills moved onto the same line as the rarity badge, placed below the "Spotted …" line; share row now holds only the share buttons.

## 2026-12-09 — Vehicle overlay: share buttons on one line (web)
- Merged "Share artwork" and "Share photo" into a single row (left group) on the vehicle info overlay, with the spotlight pills kept on the right.

## 2026-12-09 — Share (not save) for artwork + photo; remove wallpaper (web)
- New reusable ShareImageButton (native share sheet with the image file; desktop fallback menu with "Download image").
- Replaced all "Save artwork"/"Save photo" download buttons with Share controls that include download: artwork uses the existing ShareSpriteButton (share page + Download Image); photo uses ShareImageButton ("Share photo").
- Added "Share photo" alongside "Share artwork" wherever both appear (ResultView render result, RenderStep results, VehicleInfoOverlay); CapturePanel camera-shot "Save photo" → "Share photo" (autosave setting unchanged).
- Removed the "Save wallpaper" option (WallpaperSaveButton) from all locations (ResultView, RenderStep, VehicleInfoOverlay).
- Verified: lint clean + compiles; garage vehicle overlay confirmed showing Share photo with no save/wallpaper buttons.

## 2026-12-09 — Render flow: progress replaces form + results Collect (web)
- Removed the post-render fan-art disclaimer paragraph (duplicated the footer disclaimer).
- Pressing "Render art" now hides the form (StylePicker/BackgroundPicker), Back button, and reminder, showing the full render-progress screen in their place (like scanning); when done it drops onto the results view. Wired via MakeSpriteButton onBusyChange → RenderStep `rendering` state.
- Render results view now has a single ghost (non-highlighted) Collect button (→ handleCollect → /garage); no "Collect & Scan Another".
- "Rendering art is optional" reminder now only shows on the render form, not on the results view.

## 2026-12-09 — Render art page: palette moved + relabeled (web)
- Palette options now render right beneath the uploaded-reference row (gated on an uploaded reference) instead of at the bottom of the panel.
- Relabeled: first option "Keep vehicle's palette" (hint: vehicle stays its true paint colour); second option "Use reference palette" — "Recolors the vehicle toward the reference image palette".
- Note: palette now shows only when a reference image is uploaded (previously also appeared for a named-artist prompt), matching the reference-specific wording.

## 2026-12-09 — Render art page: reposition custom reference preview (web)
- The uploaded custom-reference preview card now appears directly below the style options row (next to the Upload Reference button) instead of at the very bottom after the strength/render sections, where it felt disconnected.

## 2026-12-09 — Render art page: remove dashed borders (web)
- Upload Reference and "Name an artist or movement" buttons now use the exact same styling as the preset style options (solid border-2 border-b-4, raised bottom edge) — no dashed borders in any state.

## 2026-12-09 — Render art page tweaks 3 (web)
- Forced solid borders on the Upload Reference and "Name an artist or movement" buttons when checked/active (border-solid; dashed only when inactive).
- Moved the info (i) marker onto the Upload Reference button itself (inline span with stopPropagation so tapping it toggles the explanation without opening the file picker); removed the separate info button.

## 2026-12-09 — Render art page follow-ups (web)
- Moved the Upload Reference info (i) button to sit directly beside the Upload Reference button (in the style row); its explanation expands below the row.
- "Name an artist or movement" is now a persistent toggle button (like the Upload Reference / background custom option): it stays visible and shows an active/highlighted state when chosen, revealing the input + explanation below instead of disappearing.
- Moved the Style strength slider above the Render (Faithful / Fully painted) options.
- Verified: lint clean + compiles. (Render controls still require a member Gemini key to view live.)

## 2026-12-09 — Render art page audit (web)
- Removed "Collect" and "Collect & Scan Another" from the render page (RenderStep); collecting now happens via "Back to details". Cleaned up the dead props.
- Reminder note now reads: "Rendering art is optional — go back to Collect this spot without art and lock it in."
- StylePicker: fixed uneven dashed border on the upload tile (uniform border-2, no border-b-4); renamed "Upload style" → "Upload Reference" and added an (i) info button that expands an explanation; the artist/movement input is now hidden behind a "Name an artist or movement" option that reveals the box + explanation on click; removed the always-on upload reminder below the strength bar.
- BackgroundPicker: removed the Pattern mode entirely (mode, tab, tiles, state, PATTERNS); scene choices (Setting/Vibe) are now text chips instead of image thumbnail tiles (removed the Tile component and /bg-thumbs previews).
- Verified: lint clean + webpack compiled. NOTE: the render page's style/background controls are only reachable with a member's own Gemini key (BYOK, no owner fallback), so these could not be exercised live in the preview; verified by code review + compile.

## 2026-12-09 — Scan results rarity: info popover instead of inline text (web)
- ResultView rarity badge switched from showBlurb (inline written explanation) to the explain mode: a small info button next to the pill expands to show the score (x/100 bar) + reason. Removes the written text from the page. Reuses the existing RarityBadge explain popover.

## 2026-12-09 — Capture location picker: keep options visible + highlight selection (web)
- "Choose on map" no longer disappears once a location mode is active (removed the !enabled guard).
- Added a selected-method highlight: the chosen option (Use my location / Choose on map / Use photo location) shows border-primary + tint; others stay neutral. "Remove" clears the selection.

## 2026-12-09 — Scan results page (ResultView) audit (web)
- Rarity badge + explanation moved out of the header to just above the Traits section (shows for AI-rated records; manual/unrated records show none).
- Follow-up actions reordered to Render art → Collect → Scan Again → Abandon; removed "Collect & Scan Another"; Abandon restyled to match the others; all four now ghost style so none looks highlighted/pre-selected.
- Reminder note text changed to "Fine tune the details below".
- "Edit details" moved below the detail/stat cards.
- Cleaned up now-unused onCollectAndScan prop on ResultView (RenderStep keeps its own, unchanged).
- Verified: testing_agent iter40 (frontend, manual-capture e2e) — 6/6 assertions pass.


- Removed "(optional)" from the "Spot date & time" heading — a value (defaulting to "Now") is always saved.
- "Use my location" changed from filled primary (btn-primary-cozy) to ghost (btn-ghost-cozy) so it no longer reads as pre-selected/active; now matches the sibling "Choose on map" action.


- Root cause: records created before the frame-snapshot code shipped had no `user_avatar_frame`, and there was no backfill — so the owner's community/feed/route cards showed no glow even with a frame equipped. Header showed it (reads live user), cards did not (read the stale denormalized snapshot).
- Fix: added `/app/backend/scripts/backfill_avatar_frames.py` (safe, idempotent, per-user $set, no deletes) and ran it on the preview DB — stamps each user's current `avatar_frame` onto their car_records/routes/event_checkins (`user_avatar_frame`) and events (`creator_avatar_frame`).
- Verified (testing_agent iter39, web): feed returns `user_avatar_frame`; dejunco5's F-150 card avatar now carries `avatar-ring-owner`; 4/4 backend tests pass.
- Snapshot-on-create (scan.py/capture.py) + profile-save propagation (profile.py) already handle all future records.
- NOTE: backfill ran on PREVIEW only. Production existing records need the same script run after a deploy (or the owner re-saving their profile) — not yet authorized/applied.


- Top-right account menu button padding bumped (p-1 → py-1.5/pl-2/pr-2.5) so the equipped frame's ring no longer touches the box edges.
- Confirmed frames already applied on vehicle cards (FeedCard) and route cards (RouteCard); backend returns user_avatar_frame on feed/route payloads.


- Frame legend now an even 4-col grid (was a cramped wrap row); labels wrap/center, generous row gap so glows don't collide with labels.
- Avatar preview wrapper given `shrink-0` so it stays square (no horizontal compression on narrow screens).
- Re-spread frame colors for separation: NIGHT PHANTOM indigo→blue (#3b82f6, away from OWNER violet); LUCKY yellow→orange (#f97316, away from GOLDEN gold).
- Added a per-frame earned-reminder line beneath the legend showing the selected frame's hint (e.g. "How you earned Prism: Collect one of every vehicle type.").

## 2026-12-09 — Frames extended to event avatars (web + backend)
- Event host (creator) avatar and event check-in avatars now carry the equipped frame glow, on both the photo and the icon-fallback.
- Backend: events store `creator_avatar_frame` on create; check-ins store `user_avatar_frame`; `_public` projects `user_avatar_frame` for check-ins. Profile save propagates frame changes to `db.events` (creator_avatar_frame) and `db.event_checkins` (user_avatar_frame), matching car_records/routes propagation.
- Frontend: EventDetail.jsx applies `FRAME_CLASS` to host + check-in `<img>` and fallback `<span>`.
- No comment feature exists in the app, so "comment authors" was out of scope.
- Verified: testing_agent iter38 — 3/3 backend pytest + web UI confirm host & check-in glows (incl. icon fallback).

## 2026-12-09 — Frames show everywhere the avatar appears (web + backend)
- The equipped avatar frame (glow) now renders wherever a user's avatar shows, not just the profile card: header nav, Feed cards (spotter), Community leaderboards + the "me" row, Route cards, Route detail, and both profile license cards.
- **Backend**: denormalised `user_avatar_frame` onto `car_records` (CarRecord schema + scan/capture create) and `routes` (trips create + feed returns); propagate on profile save to car_records + routes; surfaced in the feed projection, all 6 leaderboard aggregations + `_fmt_lb`, champs/questers, and seasonal board. `/profile` + public already return `avatar_frame`.
- **Frontend**: apply `FRAME_CLASS[frame]` glow on both the `<img>` and the icon-fallback `<span>` at every avatar site (FeedCard, Layout header ×2, CommunityPanel rows + me-row, RouteCard, RouteDetailContent).
- Verified by testing_agent iteration_37 (backend 6/6) + live: admin 'prism' frame persists, leaderboard payload carries avatar_frame, header avatar renders `avatar-frame-prism` glow. Fixed the testing-agent-found HIGH bug where fallback spans (no uploaded picture) missed the glow.
- Not yet covered (lower-traffic, noted): event check-in/creator avatars and comment-author avatars — can follow if wanted.

## 2026-12-09 — Profile: rebrand, avatars→upload/vehicle, frames, AG licence, rarest-in-details (web + backend)
- **Licence card**: banner now reads "ART GARAGE" (was PIXELGARAGE); licence numbers start with **AG** (was PG). Applies to private + public profiles.
- **Avatars**: removed the preset pixel-art avatars and the special-avatar image picker. Avatar is now set via **Upload**, **From my vehicles** (pick a collected vehicle's painted artwork OR its photo — per-image tiles, user chooses), or **Remove**.
- **Frames** (replace special avatars): coloured avatar **glows** the user equips from the ones they've earned — Owner/Admin/Supporter by status + 4 unlockables (prism/monster/phantom/duck via `unlocked_avatars`; admins get all). New `lib/frames.js` + CSS glow classes (`avatar-frame-*`). Chosen frame renders as the glow on both profile cards; no frame falls back to the status ring. Frame section hidden for users with none earned.
- **Rarest find** box moved INTO the "The details" section on the private profile.
- **Backend**: `ProfileUpdate.avatar_frame`; PUT validates entitlement (`_frame_allowed`, rejects unearned → 400); `public_user` + `/users/{id}/public` return `avatar_frame`.
- **Fix**: clearing a frame (and clearing the avatar) now persists — the editor sends an empty-string sentinel instead of `null` (which the backend had read as "not provided"). Verified live: equip→persists, clear→null persists.
- Verified by testing_agent iteration_36 (11/11 backend + web) and a follow-up live round-trip for the clear-frame fix. Note: rarest-in-details placement is code-verified; the preview seed has no rarity-scored vehicles so it couldn't be shown visually.

## 2026-12-09 — Live faceting: counts reflect other selected filters (web + backend)
- Each Filter & Sort option's count now updates to reflect the OTHER filters already chosen (standard faceted search: a group applies every other group's filters + search but ignores its OWN selections, so you can keep multi-selecting within a group).
- **Backend**: `core/filters.py` gained `skip`-aware `apply_vehicle_filters`, plus `facet_match` and `facet_key` helpers. All `/feed/*-counts` and `/garage/*-counts` endpoints now accept `type,trait,livery,color,trim,style` and apply all groups except their own (livery/color-counts skip the shared "paint" group). `/encyclopedia/type-counts` respects `make` and `make-counts` respects `type`. Cache keys include the facet inputs.
- **Frontend**: FeedPage/GaragePage `loadCounts` build a per-facet query string (own group omitted) from current filter state and refetch on change; EncyclopediaBrowser cross-feeds type↔make.
- Verified by testing_agent iteration_35: 25/25 backend pytest + UI — selecting "Classic Red" collapsed Vehicle type from Car2/Truck1 to All1/Car1; selecting within a group did NOT shrink that group's own counts; no regressions, no console errors.

## 2026-12-09 — Multi-select Filter & Sort (web + backend)
- Every Filter & Sort menu now supports **multiple simultaneous category selections** (e.g. Cars + Trucks). Sort stays single-select. Semantics: OR within a group, AND across groups; "All" clears a group; "__any__" (Any trait/livery/trim) is exclusive within its group.
- **Shared**: `FilterSortMenu` gained a per-section `multi` flag (array `value`, in-component toggle logic); `ActiveFilterChips` renders one removable chip per selected value; `paintFilter` is array-aware (livery/color → comma lists, OR'd as one paint group).
- **Backend**: new `core/filters.py` (`split_multi`, `type_cond`, `apply_vehicle_filters`) used by `/feed` and `/garage`; `/routes` + `/routes/feed` accept comma `source`/`tag`; `/encyclopedia` accepts comma `type`/`make`. All build `$in`/`$or` unions. Removed dead `_feed_type_cond`.
- **Pages**: FeedPage (vehicles: type/traits/livery+colour/trim/art-style; routes: recorded-via/vibe), GaragePage (same), NewsPanel (type/source, client-side, source still type-scoped), EncyclopediaBrowser (type/make). Discover quick-links (trending vibe/trait/type/style) now seed a single-value multi selection; RoutesGrid normalises array source/tag to the query string.
- Verified by testing_agent iteration_34: backend pytest 10 passed/2 skipped (seed variety), frontend multi-select + chips + badges + union results across Feed/News/Encyclopedia/Garage, Sort confirmed single-select, no console errors.

## 2026-12-09 — News: type-scoped Source filter (web)
- In the News Filter & Sort menu, the **Source** list is now scoped to the selected **Vehicle type** — choosing a type shows only outlets that cover that type (`presentSources` derived from type-scoped articles). If the current source isn't valid for the newly chosen type, `sourceFilter` auto-resets to "all" so results never go empty.
- Verified by testing_agent iteration_33 (390px, logged in): type=All → 35 sources, Motorcycle → 3 (All/RideApart/Visordown), Car → 12; auto-reset + preservation behavior correct; no console errors.

## 2026-12-09 — News tab: Filter & Sort + Search (web)
- Replaced the News tab's inline vehicle-type pill row with the shared **Filter & Sort** menu + **Search** box, matching the Feed/Discover tabs (`NewsPanel.jsx`). Sections: Vehicle type, Source, Sort (Newest/Oldest); search matches title + source. All client-side over the full `/news` list; active-filter chips + active-count included.
- `SearchBox` now accepts an **optional `suggestUrl`** (News passes none → no suggestion dropdown, no bogus requests); existing callers unchanged.
- Verified by testing_agent iteration_32 (logged-in 390px): all 7 checks pass — filter by type/source, Newest/Oldest reorder, search + filtered empty state, old pill row gone, no console errors.

## 2026-12-09 — Discover view follow-ups (web)
- Removed the last **"Most Loved" shortcut pill**, which removes the entire `discover-section-nav` jump bar; deleted the now-dead scroll-spy effect, `scrollToSection`, and unused `sectionNavRef`/`spyLock`/`activeSection` state in `CommunityPanel.jsx`. Spotlight sections (Rarest finds, Most loved, Leaderboards) and the `?panel=` deep-link scrolling still work.
- **Top Type** stat card count wording "spots" → "spotted" (now matches Top Color).
- **Rarity pill overflow fix** on the small rarest-finds cards: added a compact `xs` size to `RarityBadge` (px-1.5 py-0.5 text-[9px] tracking-normal, h-2.5 icon) used only there; pill shrank ~95px→~80px inside the ~99px card so UNCOMMON/Legendary no longer overflow. Other RarityBadge usages untouched (still sm/md).
- Verified by testing_agent iteration_31 (logged-in 390px): all pass, no console errors.

## 2026-12-09 — Discover view UI audit (web)
- **Removed Weekly Community Challenge** from the Discover view (it already lives on Home); dropped `<WeeklyChallenge/>` render + import from `FeedPage.jsx`. SceneShowcase now sits directly above Community Pulse.
- **Removed the Rarest Finds & Leaderboards shortcut pills** from the Discover `discover-section-nav` jump bar in `CommunityPanel.jsx` — only "Most Loved" remains, and the bar now only renders when top-hearts data exists (gated on `stats && topHearts.length > 0`), so no empty nav shell. The Rarest finds grid and Leaderboards SECTIONS themselves are unchanged.
- **Top Type stat card** count wording changed from "N artworks" → "N spots" (singular "spot" at 1).
- Verified by testing_agent iteration_30 (logged-in 390px): all 3 pass, Rarest finds grid + Leaderboards sections still present, no console errors.

## 2026-12-09 — Community toggle scroll containment + Feed tab UI audit (web)
- **Community view-toggle**: added `overscroll-x-contain touch-pan-x` so a horizontal swipe across the tabs stays horizontal (parity with the Map filter row). Verified `touch-action: pan-x` / `overscroll-behavior-x: contain` on the preview.
- **Feed tab refactor** (`FeedPage.jsx`, narrow-mobile first):
  1. Removed the "Latest spots" heading (moved the `catchesRef` scroll anchor onto the Feed wrapper so spotlight/vibe deep-scrolls still work).
  2. Moved the "Following" pill INTO the Filter & Sort menu as a "People" section (Everyone / Following), gated to logged-in non-guests; now also drives an active-filter chip + activeCount.
  3. Moved the search box BELOW the category/Filter&Sort row (full-width).
  4. Moved "Events" from the top-level community-view-toggle (now Feed · Discover · News · Encyclopedia) to a Feed CATEGORY tab alongside Vehicles & Routes (`CATEGORY_OPTIONS`). `/feed?view=events` (and `?host=1`) now opens the Feed view with the Events category active; EventsPanel renders there.
  - Layout: category toggle + Filter&Sort use `flex-wrap` so the button wraps below the 3-tab toggle at 390px instead of overflowing.
  - Verified by testing_agent iteration_29: all 11 checks pass (guest + member sessions). Minor pre-existing note: at 390px the 4-tab view-toggle needs a horizontal swipe (right-edge fade working as designed).

## 2026-12-09 — Trading-card accent font matched to UI
Updated the trading-card rarity pill (the card's accent-label role) from VT323-Regular.ttf to ShareTechMono-Regular.ttf so cards match the new web UI accent font. Added /app/backend/assets/fonts/ShareTechMono-Regular.ttf (Google Fonts, OFL); services/sprites.py pill_font now loads it at ~0.26·plate_h (down from 0.3 — Share Tech Mono's caps are ~25% taller than VT323's) and centres via the glyph bounding box (font-agnostic). Vehicle name stays Fredoka. (The "ART GARAGE" text on the vehicle's plate is painted by the AI image model in each art style — not a font — so unchanged.) Verified by rendering a sample card.

## 2026-12-09 — Multi-step render progress screen + smaller progress-screen font
Mirrored the scan progress screen for the render flow, with steps that show/hide by selection.
- Backend: generate_sprite takes an on_stage async callback and emits real stages — reading_style (only with a custom reference), reading_scene (only with 'Scene from reference'), painting, finishing. _make_sprite_later persists each to car_records.sprite_stage; dispatch seeds 'preparing'; completion unsets it. Added sprite_stage to the CarRecord response model so GET /garage/{id} exposes it to the poller. Verified real stage order: reading_style→reading_scene→painting→finishing.
- Frontend: new RenderProgressOverlay.jsx mirrors ProcessingOverlay (same cozy card + stepper + progress bar). MakeSpriteButton now shows it while rendering, reading the live sprite_stage from its existing poll and computing the visible steps from the user's selections (reference style / reference scene steps appear only when used). Used by the scan Render step and the garage photo-only render.
- Fixed: the progress-screen accent font felt too big under Share Tech Mono — reduced the title text-3xl→text-2xl and steps text-xl→text-base on both the scan ProcessingOverlay and the new RenderProgressOverlay.
- Verified: backend real stage-order test (TEST_GEMINI_API_KEY), eslint clean, app loads, and a standalone visual preview confirming sizing + conditional steps. ### 2026-12-09 — Map filter row restyle
- Reformatted the map filter pills (Scans/Routes/Events/Mine/Near me) into a single rounded-2xl bordered segmented control matching the community Feed/Discover/Events toggle, with a right-edge scroll-fade hint; kept the colored legend dots.
- Added `overscroll-x-contain` + `touch-pan-x` to the row so horizontal scrolling no longer triggers vertical page scroll or pull-to-refresh.

## 2026-12-09 — Home page audit tweaks
- Daily Quest box: the two reminder lines (reroll hint + streak footer) were different sizes (`text-[11px]` vs `text-xs`) with an awkward `mt-1`. Unified both to `text-[11px]` and grouped them with even `space-y-1` spacing.
- Home CTA cards (Scan a ride / Track a route / Host an event): moved the icon onto the same row as the tag + title (was stacked above) to save vertical space.

## 2026-12-09 — UI audit: general fixes
- Back-to-top arrow now gently fades out as it nears the footer (opacity ramps 1→0 over the last ~220→48px of the page) on every page, instead of hard-cutting; replaces the old binary show/hide. Verified opacity 1 mid-page, ~0.48 near footer, 0 at bottom.
- Empty-state illustration: the checkerboard was baked into `public/mascot-car.png` as opaque pixels (showed on the muted panel and in the sign-up prompt). Rebuilt the easel sticker with a true transparent background (chroma-keyed) so it sits cleanly on any surface.
- Back-to-top arrow overlapped the footer "Terms"/legal line on desktop: footer bottom padding raised to `md:pb-24` (mobile already `pb-32`), clearing the floating button.


- Community "Rarest Finds" no longer ranks by least-common make+model count. `_rarest_rows` now returns the top 5 vehicles by AI `rarity_score` DESC, ties broken by recency (`created_at` DESC); diecast + unrated excluded. Each row carries `rarity{tier,score,reason}` (no `count`). `/community/rarest` default limit 5; cache key bumped to `community:rarest:v2:*`.
- `/community/spotlight-flags` now returns `rarest` + `rarest_rank` (1..5) instead of `rarest_count`. `/community/standings/{id}` spotlights.rarest rows carry `{rarity, rank}`.
- Frontend: CommunityPanel "Rarest finds" grid shows a `RarityBadge` tier pill per tile (not "N spotted"), 5-up; SpotlightPills shows "Rarest · #N" (FeedCard + VehicleInfoOverlay); ProfileStandings rarest chip shows "#N". Panel requests limit=5.
- Verified: testing_agent iteration_28 (backend shapes — ≤5 rows, no count/rarest_count, rank 1..N, regressions pass; web — tier pills + "Rarest · #N" rendered, no "spotted" text, 0 console errors) + main-agent seeded self-test of ordering/tiebreak/exclusions.


- "Rarest find" card on BOTH the member's own profile and public profiles: each shows the member's highest AI-rated collected vehicle (excludes diecast + unrated) with image, name, rarity tier pill and the AI reason. Backend: `GET /api/profile` and `GET /api/users/{id}/public` now return `rarest_vehicle` ({id, make, model, year, sprite_image, original_image, rarity{tier,score,reason}} or null) via `profile._rarest_vehicle`. Frontend: new `components/RarestFindCard.jsx` used by ProfilePage (below hero stats) and PublicProfilePage (above owned rides).
- Tap-to-reveal rarity explanation on the vehicle info page: `RarityBadge` gained an `explain` prop that adds an Info button; tapping opens a popover with a "Rarity X/100" meter bar and the AI reason. Wired in `VehicleInfoOverlay` (`info-rarity` block); the RarestFindCard badge uses it too.
- Verified: testing_agent iteration_27 (8/8 backend — rarest pick, diecast exclusion, null handling, both endpoints incl. anon viewer, no regressions; web UI — both profiles render the card, both popovers open/close and aren't clipped, 0 console errors).


- Rarity no longer comes from community make+model counts. `recognize_car` now returns `rarity_score` (0-100, how rare AND collectible the real vehicle is) + `rarity_reason` (short phrase); stored on the record (`CarRecord.rarity_score/rarity_reason`). Tier derived from score in `services/rarity.py` (`tier_from_score`: legendary≥82, epic≥62, rare≥42, uncommon≥24). Diecast toys and never-AI-rated vehicles have no tier (per user choice: unrated until AI identifies — no community heuristic fallback).
- Consumers switched to the stored AI rarity: `badges._rarity_badges` (Treasure Hunter / `rarity_only_one` repointed to "collect an ultra-rare real-world vehicle" = score≥95); `gamification._record_rarities` + `_REC_FIELDS` and the profile projection carry `rarity_score/reason`; community `spotlight-flags` per-vehicle rarity; `/community/rarity-lookup` deprecated → `{rarity:null}`. Frontend `ResultView` derives rarity from the recognition result (no lookup call); `rarityBlurb` now shows the AI reason instead of "N in the community".
- Migration guard: `_STICKY_RARITY_BADGES` — previously-earned rarity badges are kept on recompute so the data-source change never revokes a member's achievement even though their older vehicles are unrated until re-scanned.
- Verified: main-agent live recognition (1994 Ford F-150 → score 30, "uncommon"); in-process badge-recompute self-tests (tier thresholds, ultra≥95, diecast/unrated excluded, sticky-guard preserves earned badges); rarity-lookup returns null; frontend lint clean + bundle compiles. (testing_agent iter27 did a static review — all LGTM — but ran out of tokens before live runs, so the above was self-tested.)


- Added a text field under the style picker so members can render a vehicle in a named artist or art movement's style (e.g. "Van Gogh", "Art Deco") — an additional custom option alongside the reference-image upload (both can be combined).
- Backend: `SpriteRegenRequest.style_prompt` (max 120 chars, transient/not stored). `routes/garage.py` moderates it (`moderate_user_text`, fail-closed → 400), sets `style='custom'`, and threads it through `_make_sprite_later` → `generate_sprite` → `build_sprite_prompt`, which injects the typed style as the custom directive. Vehicle's true paint colour is kept unless `palette_source='reference'`. The reference image is still never sent to the model; `art_style` stays `custom` (so the `style_custom` badge applies).
- Frontend: `StylePicker` shows the input (`<idPrefix>-prompt-input`); typing selects Custom and reveals the Palette toggle (now generic "Keep car's colour" / "Use style palette"); selecting a preset or clearing the field reverts cleanly. Wired through SpriteControls (regen drawer), RenderStep + VehicleInfoOverlay via MakeSpriteButton.
- Verified: testing_agent iteration_26 (7/7 backend — accepts field, moderation 400, over-length 422, keyless 403, prompt injection + palette clauses; 6/6 web UI assertions, 0 console errors).


- Added 14 badges in `/app/backend/badges.py` (catalogue now 181):
  - `first_art` "First Brushstroke" — render your first AI artwork.
  - One per style (bronze): `style_pixel_art`…`style_pop_art` plus `style_custom` "Through Your Lens" (doubles as the custom-reference badge).
  - Variety milestones: `styles_3` (bronze), `styles_5` (silver), `styles_all` (diamond, all 10 styles incl. custom).
- Earned from a user's COLLECTED car_records that have finished artwork (`sprite_status=='ok'` or a `sprite_image`), keyed off the record's `art_style`. `styles_3/5/all` expose a progress bar via a new `art_styles` metric.
- Wiring: `_art_style_badges()` + `evaluate_badges`/`badge_progress` in badges.py; added `art_style`/`sprite_status`/`sprite_image` to the record projections in `services/gamification.py` and `routes/profile.py`; `garage._make_sprite_later` now calls `apply_badges` after a successful render (guarded by the generation token) so a style badge unlocks as soon as the art lands. New Lucide icons registered in `BadgeCard.jsx` (Grid3x3, Droplet, Brush, Pencil, Scissors, Triangle, LayoutGrid, Wand2).
- Verified: testing_agent iteration_25 (8/8 backend — catalogue/count, per-style + first_art on recompute, variety milestones at 3/5/10, photo-only records excluded, no regressions; web smoke clean) + main-agent synthetic evaluate_badges/progress checks.

## 2026-12-09 — Render progress polish
- Fixed the animated "…" on the render/scan progress screens reflowing the line on narrow mobile: `.retro-dots::after` now occupies a fixed `3ch` inline-block. Dropped both progress titles one step (`text-2xl`→`text-xl`).

## 2026-12-09 — Regen-drawer progress + cancel render
- The multi-step RenderProgressOverlay now also shows in the regenerate drawer (SpriteControls) while redrawing — consistent progress across the scan Render step, garage Make-art, and regen.
- Cancel render: RenderProgressOverlay has a Cancel button (POST /api/garage/{id}/sprite/cancel) on all three surfaces. Backend uses a per-render generation token (sprite_gen_id, set on dispatch): the stage callback and the final write are conditional on it, so cancelling (which clears the token) makes the running task abort before the costly image gen (verified it skips generate_image) and discard any result; the vehicle returns to photo-only (or keeps an existing sprite as 'ok'). Cancel endpoint: 404 unknown / {status:'not_generating'} idle / {status:'cancelled'} generating.
- Verified: testing_agent iteration_24 (6/6 backend — cancel branches, sprite_stage exposure, regen payload regression; frontend overlay testids + cancel wiring parity; no regressions) + main-agent real-render tests (stage order; cancel-before-painting skips image gen).

## 2026-12-08 — Filter by art style (Garage + community feed) (web + backend)
Added an "Art style" filter mirroring the existing filters, offering all styles (incl. Pixel Art).
- **Backend**: `GET /garage` and `GET /feed` accept a `style` param (matches `art_style` AND requires a sprite, so it targets artwork not photo-only spots). New `GET /garage/style-counts` and `GET /feed/style-counts` aggregations (group by `art_style`, sprite-bearing only). No data migration — every spot already has `art_style`.
- **Frontend**: `GaragePage` + `FeedPage` gain `filterStyle` state, a style-counts fetch, the `style` query param, an "Art style" section in `FilterSortMenu` (styles with counts + Palette icon via `ART_STYLES`), active-filter chip, and `activeCount`.
- Verified end-to-end (no Gemini key needed — query/UI only): Garage filter menu shows "Art style · Pixel Art (1)"; selecting it filters the grid to the pixel-art sprite with an active chip, excluding photo-only spots. Feed endpoints verified via curl (`/feed/style-counts` → {pixel_art:1}; `/feed?style=…` filters correctly). Both compile clean.

## 2026-12-08 — Render from Garage + art-style tags on cards (web)
- **Render from Garage**: a photo-only collected spot's detail (`VehicleInfoOverlay`) now shows the full Style + Background pickers above the render button (reusing `StylePicker`/`BackgroundPicker` + the style-aware `MakeSpriteButton`), defaulting to the spot's `art_style` (or last-used). Same deliberate render step as the scan flow, now for already-saved spots. Verified (browser): the picker + "Render art" controls appear on a photo-only spot.
- **Art-style tags on cards**: new `ArtStyleTag` chip (colour dot + style label) shown on every sprite-bearing card in the Garage (`Gallery`) and community feed (`FeedCard`); hidden for photo-only spots and unknown styles. No backend change needed — `/garage` (full projection) and `/feed` (exclusion projection) already return `art_style`. Verified (browser + curl): Garage card shows "PIXEL ART" on the sprite card and nothing on the photo-only card; feed returns `art_style`.

## 2026-12-08 — Two-step scan: Identify, then (optional) Render art (web + backend)
Split the scan flow into two deliberate steps per user's spec (optional render, two distinct screens, no quick shortcut).
- **Scan is now identify-only**: `ScanPage` sends `make_sprite=false`; the Style + Background pickers and the make-sprite toggle were removed from the pre-scan screen. Recognition is fast/cheap; no image spend at scan time.
- **Screen 1 (ResultView, "identify")**: shows the identified vehicle with editable make/model/year/colour/trim, traits, notes, own-toggle, and actions: **Render art →**, Collect (photo-only), Collect & Scan Another. The "Render art" entry is hidden for keyless users (can't render) and for demo/guests.
- **Screen 2 (new `RenderStep`)**: Style + Background pickers + a prominent **Render art** button (reuses the existing `/garage/{id}/sprite` render-later endpoint), then the before/after art + regenerate/remove (`SpriteControls`) + save/share/wallpaper + Collect. A back button returns to details.
- **Edits reflect in the art**: going to the render step persists detail edits via a new `PATCH /garage/{id}/details` (uncollected-only; 400 if already collected) so the render uses the corrected make/model.
- **Backend**: `make_sprite_later` now parses style/background/hint on the FIRST render too (not just regenerate); `MakeSpriteButton` accepts `style`/`background`/`label`/`className`. No change to AI spend — recognition and render were already two separate calls; rendering can now be skipped entirely.
- Verified: frontend compiles; manual-entry → identify → **photo-only collect** works end-to-end with no key (lands in Garage); new PATCH endpoint guards (404 missing / 400 locked); render entry correctly gated for keyless. NOT verified (needs a member Gemini key, as with all image-gen): identify-only AI scan, the render-step pickers/button, and actual generation — user has a key and can test the full flow.

## 2026-12-08 — Fix: chosen art style ignored on scan (fell back to pixel art) (backend)
Root cause: `routes/scan.py` `/recognize` parsed `req.style` but never copied it into the `req_data` dict handed to the background worker, so `req_data.get("style")` was always None → every initial scan rendered (and persisted) as pixel art regardless of the picker. Fix: added `"style": req.style` to `req_data`. The regenerate path was already correct. Verified: route compiles + reloads; style now reaches `generate_sprite` and `art_style` persistence. NOTE: rendered image still needs a member Gemini key to confirm visually (user has one — re-scan with Comic Ink selected).

## 2026-12-08 — Firm up per-style prompts + owner prompt preview (web + backend)
- **Shared prompt builder**: extracted `build_sprite_prompt(...)` in `services/ai.py` as the single source of truth; `generate_sprite` now calls it.
- **Removed pixel/sprite leakage** from shared clauses so non-pixel styles aren't nudged toward a sprite look: `_sprite_angle_clause` now says "artwork" (not "sprite"), and the glass/mirror highlights are style-driven ("in the same <style> style") instead of hardcoded "cel-shaded". Verified: watercolour/oil/comic/synthwave prompts contain no "sprite"/"cel-shaded"; pixel art legitimately still does via its own clause.
- **Owner/admin prompt preview**: new `GET /api/admin/style-prompt-preview` (`require_admin`) returns the exact assembled prompt + persona for any style / background mode / plate state, for a sample vehicle — NO generation, NO Gemini credits. New admin tab **Content → Art Styles** (`pages/admin/StylePromptTab.jsx`) with style chips, bg/plate toggles, copy button.
- Verified end-to-end (browser + curl, admin auth): all 5 styles return distinct ~4.4k-char prompts and the tab renders/switches correctly.

## 2026-12-08 — Multi-style artwork engine (Phase 1 of "Art Garage" idea) (web + backend)
Vehicles can now be rendered in **5 art styles**, with **Pixel Art kept as the default**. Styles: Pixel Art, Watercolour, Comic Ink, Oil Painting, Neon Synthwave. Name stays "PixelGarage" for now (rebrand deferred to a later phase per user).
- **New** `backend/services/styles.py`: style registry (id, label, noun, short, persona, style_clause, bg_style). `resolve_style` / `normalize_style_id` (defaults to pixel_art).
- `services/ai.py generate_sprite(..., style=)`: style drives the rule-2 STYLE clause, the artwork noun, the "rendered as" line, and the system persona. The pixel logo reference image is ONLY passed for pixel_art; other styles get a described emblem drawn in their own style. Branded "PIXELGARAGE" plate retained, now rendered "in the same <style> style" (per user choice).
- `services/backgrounds.py build_background_clause(..., style_bg=)`: the scene/custom/photo/pattern background clauses now say "in the SAME <style_bg> style" instead of hardcoded pixel-art.
- Schemas: `RecognizeRequest.style`, `SpriteRegenRequest.style`, `CarRecord.art_style` (default "pixel_art").
- `routes/scan.py`: persists `art_style` on the record and passes style to generation. `routes/garage.py`: regenerate accepts a new style, updates `art_style`, and passes it through `_make_sprite_later`.
- **New** `frontend/components/StylePicker.jsx` (ART_STYLES) shown on the scan screen (above the background picker) and in the regenerate drawer; last style remembered via `bgRecents` (`pg-art-style-last`).
- Backfilled all existing records (2) to `art_style=pixel_art`.
- Verified: per-style prompt assembly builds distinct clauses for all 5 styles; schemas accept `style`; CarRecord defaults correctly; frontend compiles. NOT verified: rendered image output per style and full scan→persist e2e — both require a member's paid Gemini key (unavailable in preview; testing agent can't generate either). The StylePicker sits in the same key-gated render branch as the proven BackgroundPicker.

## 2026-12-08 — "From picture" background: true pixel-art, not pixelated photo (web/backend)
Rewrote the `photo` background prompt clause in `services/backgrounds.py` so the AI REDRAWS the scene from scratch as original pixel art instead of effectively pixelating/downsampling the reference photo. New wording explicitly forbids pixelate/mosaic/blur/posterize/downsample, uses the photo only as inspiration for the kind of setting, and enforces the vehicle's cel-shaded style (limited palette, bold outlines, flat colour blocks, hard stepped shading, chunky crisp pixels). Prompt-only change; API contract unchanged. Verified the clause renders correctly via `build_background_clause('car', {'mode':'photo'})`. NOTE: rendered image output NOT verified here — requires a live scan with a member's Gemini key.

## 2026-12-08 — HEIC support + Android tab memory (web)
- **HEIC/HEIF photos**: iPhone photos (`.heic`/`.heif`) are now detected and converted to JPEG client-side via `heic2any` (dynamically imported) before preview/scan, so they reliably show a preview and scan correctly. Added a "Processing photo…" panel while converting; relaxed the image guard to accept HEIC files even when the browser reports an empty MIME type. Verified end-to-end (browser): a real `.heic` triggered the processing panel, converted to a JPEG preview (1280×800), and rendered correctly.
- **Smart default tab (Android)**: the capture screen now remembers the last-used tab (Upload or Camera) in `localStorage` (`pg-capture-tab`) and opens to it next time; persisted on tab tap.

## 2026-12-08 — Platform-aware capture input (web)
Capture screen now adapts to the device: **Android** keeps both Upload + Camera tabs (its upload picker can't reliably reach the camera); **iOS** shows a single "Add photo" picker (its file input already offers Take Photo + Photo Library); **desktop** is a single upload-only dropzone (removed the in-browser live webcam — nobody shoots Live Photos of cars via webcam). Split `IS_MOBILE` into `IS_ANDROID` / `IS_IOS`, removed the `react-webcam` path and "Capture Frame" button, and gave iOS a tap-friendly dropzone label. Verified (browser): desktop shows no tabs, no webcam, single dropzone, scan flow intact.

## 2026-12-08 — Wallpaper label: stamp make/model + PixelGarage mark (web)
Added a "Stamp name & PixelGarage mark" checkbox to the Save Wallpaper menu (`WallpaperSaveButton`, default on, remembered in localStorage `pg-wallpaper-label`). When on, `downloadWallpaper(..., opts)` draws the vehicle title (e.g. "1994 Mazda MX-5 Miata") in the Fredoka brand font over a bottom scrim, with a smaller "PixelGarage" mark beneath; font sizes scale with output size so phone/tablet/desktop all look right (`document.fonts.ready` awaited before drawing). New `vehicleTitle()` helper. Verified (browser): toggle present; rendered crop shows the title + mark correctly in-font over the scrim.

## 2026-12-08 — Wallpaper sizes: phone / tablet / desktop (web)
"Save Wallpaper" is now a size picker (shadcn DropdownMenu) offering Phone (1080×2340), Tablet (2048×2732) and Desktop (2560×1440). `downloadWallpaper(src, filename, size)` is parameterised by output dimensions (composition generalises to portrait + landscape; crisp sprite fit within 86% width / 70% height). New reusable `WallpaperSaveButton` component (dropdown + "Saved ✓" + busy state) replaces the inline buttons in both `ResultView` and `VehicleInfoOverlay`; filenames include the size (e.g. `1994-mazda-mx-5-miata-wallpaper-desktop.png`). Verified (browser): all three sizes listed; picking Desktop downloaded the correctly-named PNG and showed "Saved ✓".

## 2026-12-08 — Wallpaper: save a sprite as a phone wallpaper (web)
"Save wallpaper" button added on the scan result screen (`ResultView`) and the Garage vehicle detail (`VehicleInfoOverlay`), shown whenever a sprite exists. New `downloadWallpaper()` in `lib/download.js` composes a 1080×2340 portrait PNG entirely client-side: the sprite's scene is scaled to cover + blurred as the backdrop, a subtle top/bottom gradient adds depth, and the crisp sprite is centered on top. Loads the sprite via a blob URL so the canvas isn't tainted on cross-origin export. Transient "Saved ✓" confirmation like the other save buttons. Verified (browser): button renders; composition produces a non-tainted 1080×2340 PNG (~1.8 MB) that downloads; "Saved ✓" shows. (ResultView button uses the same util; exercised via the Garage path since a live scanned sprite needs a BYOK key.)

## 2026-12-08 — Garage: Save sprite / Save photo on collected vehicles (web)
Added "Save sprite" and "Save photo" buttons to the Garage vehicle detail overlay (`VehicleInfoOverlay`), beside the existing Share/Scan actions, reusing `lib/download.js` (`downloadImage` + `vehicleFilename`). Each shows the transient "Saved ✓" confirmation (`savedKind` state, resets on carousel move). Non-guests only. Verified (browser): both buttons render on a collected vehicle; Save photo → "Saved ✓".
Note (native share sheet): the app ALREADY uses it — `ShareSpriteButton.tryNativeImageShare` calls `navigator.share({ files: [...] })` (Web Share API L2) with the sprite's Polaroid image on mobile, falling back to the desktop share menu when file-sharing isn't supported. No change needed.

## 2026-12-08 — Capture: save sprite + "Saved ✓" confirmation (web)
- **Save Sprite:** one-tap "Save Sprite" button next to "Share Sprite" on the result screen downloads the finished pixel sprite (`save-sprite-btn`). New `lib/download.js` `downloadImage()` (fetches remote/R2 URLs as a blob so the download name sticks cross-origin; data URLs download directly) + `vehicleFilename()` for a friendly name like `2019-ford-f-150-sprite.png`.
- **Saved ✓ confirmation:** after any photo download (manual Save photo or auto-save), a transient green "Saved" badge shows on the capture preview and the button swaps to "Saved ✓" for ~2.5s; the Save Sprite button shows the same "Saved ✓" state. `CapturePanel` save logic refactored to a `savePhoto` helper driving the badge.
Verified (browser): photo Save → green "Saved" badge + "Saved ✓" button, auto-clears after 2.5s. ⚠️ The Save Sprite button needs a BYOK-scanned sprite to exercise live; it reuses the verified download path and sits in the same gated share row as the working Share button.

## 2026-12-08 — Capture: auto-save / save live-camera photos to device (web/backend)
Web browsers can't write to the device camera roll (native-only), so this is implemented as a **download**. New Settings toggle "Auto-save live photos" (`autoSaveLivePhotos`, default off) — when on, every live-camera shot (desktop webcam `capture()` or mobile native-camera input) is auto-downloaded as a JPEG; phones then offer "Save to Photos". Plus a manual "Save photo" button (`save-photo-btn`) in the capture preview, shown only for live-camera shots (tracked via `source` state; uploads already exist on-device). `CapturePanel` uses `useSettings` + a `downloadPhoto` helper. Setting added to `SettingsContext` (DEFAULTS/KEYS/coerce) and backend `SettingsUpdate` (persists to preferences, syncs across devices). Verified: `/settings` persists the key (API); Settings toggle renders/flips; live capture shows the Save photo button (browser).

## 2026-12-08 — Capture flow: colour/trim edits, last-background default, Abandon (web/backend)
- **Colour + trim quick edits:** the result-screen "Edit details" form now also edits Colour and Trim (alongside make/model/year). `CollectRequest` gained `color`/`trim`, applied in `collect_record`. Verified via API (edits applied) + browser (Colour edit updates the stat live).
- **Regenerate drawer remembers the last background:** new `getLastBackground`/`setLastBackground` in `lib/bgRecents` store the full last-picked background (any mode). `ScanPage` saves it at scan time and `SpriteControls` saves it on regenerate; the drawer defaults to it (falling back to the record's stored background).
- **Abandon:** new `abandon-btn` on the result screen (`ResultView` `onAbandon` → `ScanPage.handleAbandon`) fully resets the capture flow — discards the uncollected record, photo, choices, background, sprite toggle, location, spot date and mode — complementing "Scan Again" which now retains everything. Verified via browser (returns to a blank dropzone, no preview/result). Standing upload-rights consent is intentionally preserved (localStorage).

## 2026-12-08 — Capture flow: regenerate-sprite drawer + edit details before collect (web/backend)
**Regenerate drawer:** "Regenerate sprite" now opens a bottom drawer (`SpriteControls` + `BackgroundPicker`) where the user can pick a new background and type a free-text suggestion to guide the redraw. `POST /garage/{id}/sprite?regenerate=true` accepts `{background, hint}` (new `SpriteRegenRequest` schema); the background is validated via `validate_background` and custom scene prompts moderated via `moderate_scene_prompt`, the hint via `moderate_user_text`. `generate_sprite(..., user_hint=)` injects the hint as rule 10 that must not override fidelity (rule 1) — it can't change the identified make/model. `_make_sprite_later` takes `background`/`user_hint` overrides.
**Edit details before collect:** result screen has an "Edit details" toggle (`ResultView`) with Make/Model/Year inputs; edits update the result live (title, stats, rarity re-lookup) and are sent with collect (`CollectRequest` gained `make`/`model`/`year`, applied in `collect_record`). A dashed "collecting saves it to your Garage and locks them in" note (`collect-lock-note`) makes the lock-in explicit. Edits reset on new scan / scan-again / collect-and-scan / manual save.
Verified: collect applies make/model/year edits (API 200, values changed); regenerate parses background+hint body (403 own_key_required without a key — happy redraw needs a BYOK key); browser e2e for edit-details (title/stats/rarity updated live) + lock note present. ⚠️ Regenerate drawer's live redraw needs a scanned sprite (BYOK key) to exercise fully; endpoint + BackgroundPicker wiring verified.

## 2026-12-08 — Capture flow: keep photo on "Scan Again" + regenerate/remove sprite before collecting (web/backend)
**1. "Scan Again" keeps the photo & choices:** `CapturePanel` lost its photo on re-mount because its preview lived only in its own state. Now it accepts `initialImage`/`initialMeta` and seeds from them; `ScanPage` stores the preview (`capturePreview`) + EXIF and passes them back, so "Scan Again" returns to the capture step with the same photo, rights checkbox, background, spot date/time and location still loaded. "Collect & Scan Another" still clears the photo (it's a new vehicle). Verified via browser (manual-entry path): after Scan Again the uploaded photo and rights check persisted.
**2. Regenerate / remove sprite after scanning, before collecting:** new sprite controls on the result screen. `POST /garage/{id}/sprite?regenerate=true` redraws (clears the old sprite first so pollers wait for the fresh one, deletes the old stored file), and `DELETE /garage/{id}/sprite` removes the sprite while keeping the photo (sets `sprite_status=skipped` so "Make sprite" reappears). New `SpriteControls.jsx` (Regenerate + Remove, with polling) shown in `ResultView` when a sprite exists. Both run on the member's own Gemini key (regenerate returns 403 own_key_required without one). Verified: remove via API (sprite cleared, status skipped); regenerate endpoint returns correct 403 without a key (happy path needs a BYOK key to exercise the full redraw, same proven code path as the existing working "Make sprite").

## 2026-12-08 — Feature: "Unlocked by" indicator on badge detail (web/backend)
Badge detail card now shows which item unlocked the badge: a tappable chip (vehicle sprite / icon thumbnail + name) under the unlock date, linking to that vehicle (`/garage?focus=<id>`), route (`/routes/<id>`) or event (`/events/<id>`). Implementation: `apply_badges(user, trigger=None)` accepts a `{kind,id,label,image}` descriptor; the three item call sites pass it via new helpers `vehicle_trigger`/`route_trigger`/`event_trigger` (garage collect, trip save, event create + checkin). New badges are attributed to the triggering item via `badge_source[badge_id]` (`setdefault`, never overwritten); `GET /api/profile` serializes `source` per badge; `BadgeDetailDialog` renders the chip. Forward-only (historical badges have no source); streak/combo badges and recomputes without a trigger (garage-load, deletion, registration, theme unlock) show no chip. Verified: runtime (new badges carry the F-150 vehicle source w/ sprite image) + browser e2e (chip shows "1994 Mazda MX-5 Miata" with thumbnail, tapping jumps to the highlighted garage card).

## 2026-12-08 — Feature: Badge Earned Detail + timezone audit fixes (web/backend)
**Badge Earned Detail:** clicking an earned badge in the Badge Vault now opens a detail card (name, tier, description + "Unlocked <local date & time>", or "Earned earlier" for badges earned before this feature). Backend: `apply_badges()` now stamps `badge_earned_at[badge_id]=now` for NEWLY earned badges only (`setdefault`, never overwrites); `GET /api/profile` serializes `earned_at` on each badge. Frontend: `BadgeCard` is clickable only when earned (`onSelect`), new `BadgeDetailDialog.jsx` (responsive Dialog/Drawer, browser-local time), wired into `BadgeVault.jsx`. No vehicle link (user dropped that idea); historical badges show "Earned earlier". 
**Timezone audit fixes:** (1) streak-risk notification copy changed from "before midnight UTC" → "before the day ends" (quests actually reset at local midnight). (2) "weekend route" daily quest (`_check_route route_weekend`) now judges the weekend by the driver's LOCAL weekday via `_user_zone(user)`, not UTC.
**Audit conclusion:** daily-quest reset, quest streak day, time/holiday badges (iter134), dawn-route quest, and all on-screen dates were already local-correct. Weekly challenges, weekly leaderboard/spotlight weeks, and seasonal holiday-hunt windows stay UTC by design (shared global windows). Server/infra timestamps (email, security alerts, rate limits, exports, analytics) correctly stay UTC.
Verified: runtime check (stamp preserved for existing badge, fresh stamp for new badges, copy updated), weekend-quest local logic, and a browser e2e (vault → click earned badge → detail shows "Bronze tier" + "Earned earlier"). Backend unit file `tests/test_iter135_badge_earned_at.py` (6 pass; 3 skipped-equivalent failures were test-harness event-loop issues, re-verified manually).

## 2026-12-08 — Fix: time-based achievements now use the user's local time (backend)
Root cause: `_time_badges` and `_holiday_badges` in `badges.py` read `.hour`/`.weekday()`/`.month`/`.date()` directly off each record's `created_at`, which is always stored as UTC ISO. So a scan done just before midnight *local* time (e.g. 23:30 America/New_York = 03:30 UTC next day) read as UTC hour 3 and wrongly earned **Night Owl** ("Scan a vehicle after midnight"). Early Bird, weekend_warrior, month badges (holiday_spirit/new_year_rides), holiday-window badges and scan-day streaks had the same UTC bias.
Fix: added `_resolve_zone(tz)` + `_to_local(d, zone)` helpers; `evaluate_badges(..., tz=None)` resolves the user's saved IANA `timezone` and passes a zone into `_time_badges`/`_holiday_badges`, which convert each timestamp to local before judging hour/weekday/month/date. `services/gamification.py` `apply_badges()` now fetches the user's `timezone` and forwards `tz=`. Missing/invalid timezone falls back to UTC (backward compatible). Verified by testing_agent: 22/22 unit tests (`tests/test_iter134_timezone_local_badges.py`) — pre-midnight-local no longer earns Night Owl, genuine local night/dawn still earn, no regression on non-time badges.

## 2026-12-08 — Fix: notifications repopulating after being cleared (backend)
Root cause: `notify()` de-duplicated by checking whether a notification row with the `dedupe_key` currently EXISTS. Clearing a notification deletes the row, so any re-trigger recreated it. The chief re-trigger is the garage page, which on every load calls `POST /notifications/spotlight` (GaragePage.jsx) and re-fires `notify()` for a vehicle still in a community spotlight — so cleared spotlight notifications kept coming back. (Same class as the earlier quest-reminder repopulation.)
Fix: added a persistent `notification_log` ledger keyed by `(user_id, dedupe_key)` (unique index `notif_log_dedupe`). `notify()` now skips any key it has ever sent; the ledger persists through clearing, so cleared notifications don't repopulate. Pre-existing notifications are backfilled into the ledger on next trigger. Date/week-scoped keys still re-notify in a new period. Verified by direct reproduction (notify → clear → re-trigger ⇒ not recreated).

## 2026-12-08 — Style Leaderboard (Popular art styles this week)
- Added `GET /api/community/style-trends` (routes/community.py): ranks art styles by rendered-artwork count over the last 7 days, falling back to all-time when the week is empty; 60s cached, respects community visibility and requires a sprite.
- Added a "Popular art styles this week" section to the Community > Discover panel (CommunityPanel.jsx) showing each style ranked with a proportional bar, swatch, label and count (reuses ART_STYLES from StylePicker).
- Verified by testing_agent: 11/11 backend pytest passed, frontend section renders and matches payload, no regression to other Discover sections.

## 2026-12-08 — Clickable style leaderboard rows
- Style-leaderboard rows in Community > Discover are now buttons; tapping one jumps to the Feed view with that art style applied as the active filter (new onStyleClick handler in FeedPage, following the existing onVibeClick/onTraitClick/onTypeClick pattern).
- Verified end-to-end in the browser: clicking "Pixel Art" switches to Feed, shows the "ART STYLE: Pixel Art" active chip, and filters the grid to matching artwork.

## 2026-12-08 — Rebrand: PixelGarage → Art Garage (web)
- Renamed the app brand app-wide (header wordmark, titles/meta, manifest, PWA, emails, notifications, share OG pages + polaroid/collage stamps, digests). Domain pixelgarage.net, info@pixelgarage.net, storage path prefixes, password blocklist and MFA issuer were intentionally left unchanged.
- Full style-neutral copy pass: every user-facing "pixel-art sprite"/"sprite" string now reads "artwork/art"; "Pixel Art" kept only as the style name. Internal identifiers (sprite_image, sprite_status, mode="sprite", API routes, testids, download tokens) unchanged.
- Swapped the label/accent font VT323 → Space Mono (index.html load + tailwind token + the index.css override that was forcing VT323).
- New logo + app icons (favicon/32/180/192/512 + header + backend share badge) = cozy garage-with-easel mark; new empty-state illustration = blank canvas with a question mark on an easel. De-pixelated non-pixel imagery.
- AI render prompt: branded license plate now reads "ART GARAGE" (stacked ART/GARAGE) and every style draws the garage emblem in its own style (dropped the stale pixel-logo reference image). NOTE: actual Gemini image output was NOT tested (no member Gemini key in preview).
- Verified by testing_agent (iterations 19-20) + screenshots: backend 11/11, Space Mono effective, logo/empty-state load, no visible PixelGarage/sprite leaks on guest surfaces, style leaderboard + art-style filters still work.

## 2026-12-08 — Info-only Home hero (replaces pixel-art banner)
- Replaced the image/scene Home hero with an info-only hero: a warm brand-gradient card (border + chunky shadow) with a large faint time-of-day glyph (Sunrise/Sun/Sunset/Moon), the greeting, progress strip, holiday particles, and guest CTA. Removed the <img> background + scroll parallax.
- Greeting still changes by local time of day and active holiday (resolveGreeting unchanged); removed the now-dead resolveBanner/HOLIDAY_BANNERS helpers. The 68 pixel-art banner webp files under /public/banners are now unused (left in place, not referenced).
- Verified via screenshot: no image, night greeting + moon glyph, guest CTA present, compiles clean.

## 2026-12-08 — Tidy banners + holiday hero tint
- Deleted the 68 unused pixel-art Home banner images (/public/banners, ~15M freed).
- Home info-hero now tints its gradient + time-of-day glyph with the active festivals palette during a holiday window (from themes.js swatch), matching the greeting. Verified via mocked /api/holidays/active (Christmas -> red→green gradient, Seasons greetings copy, snow particles).
- DISCOVERED (not yet actioned): each seasonal theme still paints a full-screen PIXEL-ART scene via body::after from /public/theme-backgrounds/<holiday>.(png|jpeg) — 16 images, ~20M. This is the other holiday pixel art; flagged to user for a decision.

## 2026-12-08 — Removed holiday scene backgrounds
- Removed the festive body::before/body::after CSS block in index.css that painted a full-screen pixel-art scene per seasonal theme. Holiday themes now use their palette colours + the normal subtle backdrop + existing particles only (no scene image).
- Deleted all 16 /public/theme-backgrounds images (~20M freed). No code references remain.
- Verified via mocked Christmas holiday: data-theme=christmas, body::after has no image, snow particles present, red/green palette + tinted hero intact.

## 2026-12-08 — Hero cleanup + particles behind spotlight
- Removed the time-of-day glyph and all gradient (incl. holiday tint) from the Home info-hero; it is now a plain card. Dropped the unused TimeIcon/THEME_MAP/tint helpers.
- Added the same scoped HolidayEffects particle layer behind the SpotlightCard content, so holiday particles now render behind BOTH the hero and the "this week's spotlight" box.
- Verified via mocked Christmas holiday: hero bg none + no glyph, 40 particles in hero and 40 in the spotlight card.

## 2026-12-08 — Particles behind the cards (not over them)
- Removed the scoped HolidayEffects layers from the Home hero and SpotlightCard; both now rely on the global full-screen particle layer (z-index -1) that renders behind all content, so holiday particles sit BEHIND both cards and never over their faces.
- Verified via mocked Christmas: 0 particles inside the hero, 0 inside the spotlight card, 40 in the global background layer.

## 2026-12-08 — Spotlight card matches other cards
- Changed the "this week's spotlight" card from the translucent bg-secondary/5 + border-b-4 surface to the standard card-cozy surface (opaque bg-card, border-border, chunky shadow), keeping its accent icon/text. Now consistent with every other card.

## 2026-12-08 — Right-sized Space Mono labels
- Space Mono renders ~1px larger than the old VT323 at the same size, so reduced the label tiers wherever font-vt323 is used (56 files, scoped to those elements only): text-base→14px, text-sm→13px, text-xs→11px, text-[11px]→10px; left text-[10px] and smaller alone.
- Verified via screenshots (Home + Community Discover): labels read comfortably, no wrapping/layout breakage, hierarchy preserved.

## 2026-12-08 — Art style selector: 10 options + custom reference upload
- Added 4 presets (Pencil Sketch, Papercraft, Low-Poly 3D, Pop Art) → 9 presets; removed all colour swatches from the picker and the ArtStyleTag/leaderboard (text-only now; leaderboard bars use the primary colour).
- New "Custom" tile: upload a reference image whose ARTISTIC STYLE ONLY the AI mimics (strict prompt clause forbids copying any content/subjects). Reference is downscaled in-browser and sent one-off (NOT stored); these artworks tag art_style="custom" (label "Custom", filterable).
- Backend: styles.py 10-id registry incl custom; SpriteRegenRequest.style_ref; /garage/{id}/sprite forces+persists custom when a ref is present; generate_sprite passes the ref as a 2nd image with has_style_ref, falls back to pixel_art if custom w/o ref. Wired into RenderStep, SpriteControls regenerate, and the garage photo-only render controls.
- Verified by testing_agent iteration_21 (17/17 backend, frontend picker/upload/clear + no-swatch + no regressions). NOTE: actual Gemini render of a custom reference is UNTESTED (no member Gemini key in preview).

## 2026-12-08 — Reference-style fidelity rework + "Fully painted" render mode
Reported: custom reference renders came out as the plain photo (no style) or, after fixes, as a painterly filter sitting on top of the photo rather than a true painting. Root cause: Nano Banana treats a sharp photo input as an edit base and preserves photographic detail; passing the reference as a 2nd image made it anchor to realism even harder.
- Reference handling rewritten (services/ai.py): a vision pass `describe_style_from_reference()` writes a CONCISE style/texture/palette directive from the reference; the reference IMAGE is NO LONGER sent to the generator (only its text description) — stronger stylisation AND guarantees zero content leak. Custom now behaves like an on-the-fly preset.
- Reference render prompt reframed as an "artistic interpretation": style-led, vehicle stays recognisable, and (per user) the vehicle keeps its TRUE PAINT COLOUR — the reference palette tints only light/shadow/ambience, not the bodywork. Presets (faithful path) untouched.
- NEW per-render choice for ALL styles (presets + custom): `render_mode` "faithful" (default; edits the photo) vs "painted" (paints the vehicle FROM SCRATCH from a written brief — generate_sprite sends NO photo to the model, so it reads as a genuine painting not a stylised photo). Trade-off: painted mode is truer to style but fidelity is make/model/colour/angle, not pixel-exact; it uses a 3/4 front view and the app's clean background.
- Backend: SpriteRegenRequest.render_mode; threaded through routes/garage.py (make_sprite_later + regen) and routes/scan.py; build_sprite_prompt + generate_sprite take render_mode. Frontend: StylePicker gains a "Render" toggle (renderMode/onRenderModeChange props, testids `<idPrefix>-mode-faithful|painted`); wired into RenderStep, SpriteControls regen drawer, VehicleInfoOverlay, and MakeSpriteButton (sends render_mode:"painted").
- Verified: main agent ran REAL Gemini renders (TEST_GEMINI_API_KEY) confirming true-colour + painterly output in both modes; testing_agent iteration_22 (5/5 backend render_mode acceptance, live payload capture faithful vs painted, toggle UI + no regressions).

## 2026-12-08 — Style strength slider + custom palette toggle + 'Scene from reference'
Three render controls added (user-approved: default palette = keep original; scene-from-reference recreates the reference setting WITH reference-image moderation).
- STYLE STRENGTH slider (0-100, Subtle→Bold) for ALL styles incl custom. Maps to intensity buckets (Very subtle/Subtle/Balanced(default 60)/Strong/Maximum) woven into the style rule. Frontend emits style_strength only when ≠60.
- PALETTE toggle (custom only, shown once a reference is uploaded): 'Keep car's colour' (original, default — vehicle keeps true paint; reference palette tints only light/shadow) vs 'Use reference palette' (reference colours may recolour the vehicle). Sends palette_source.
- 'FROM REFERENCE' background mode (custom only, shown only when a style reference is present): new describe_scene_from_reference() vision pass describes the reference's SETTING (not its subject); build_sprite_prompt recreates that scene as the background redrawn in the art style — mirrors the existing 'From Photo' mode. Reference image is moderated (moderate_image_or_raise, fail-closed) in the route BEFORE dispatch when ref_scene is chosen; the reference is still never stored.
- Backend: SpriteRegenRequest.style_strength (ge0/le100) + palette_source; validate_background allows mode 'ref_scene'; generate_sprite + build_sprite_prompt take style_strength/palette_source/ref_scene_desc; threaded through routes/garage.py (+ reference moderation) and routes/scan.py (style_strength). Frontend: StylePicker gains the strength slider (all styles) + palette toggle (custom); BackgroundPicker gains the gated 'From reference' tab (hasStyleRef prop, auto-reset on ref clear); wired through RenderStep, SpriteControls, VehicleInfoOverlay, MakeSpriteButton.
- Verified: main agent REAL renders (TEST_GEMINI_API_KEY) — scene-from-reference recreated Monet's harbour as an impressionist background with the true-colour truck in it; reference-palette recoloured the truck to the Monet palette. testing_agent iteration_23 (11/11 backend accept/moderation, live payload capture for strength/palette/ref_scene, UI gating + fallbacks, no regressions).

## 2026-12-08 — Accent/label font: Space Mono → Share Tech Mono
User wanted an accent font closer to the ORIGINAL VT323 (pixel/terminal) than Space Mono. Picked Share Tech Mono (clean terminal monospace — VT323's techy character without pixelation). Swapped in public/index.html (Google Fonts), src/index.css (.font-vt323), tailwind.config.js (vt323 family), and a stale comment in SectionHeading.jsx. Kept the `font-vt323` class name as the alias. SIZING: measured cap-heights — Share Tech Mono's cap-height == Space Mono's (and ~12% narrower), so the existing (post-shrink) label sizes are already correct; no resize needed (pre-shrink VT323-era sizes would have been 25% too tall). Backend trading-card plate still uses the original VT323-Regular.ttf (unchanged). Verified: computed font-family on .font-vt323 = Share Tech Mono + home-page screenshot.

## 2026-12-07 — Tap spotted location → map (web)
The spotted location name in the vehicle detail overlay is now tappable: it jumps straight to the map centered on that spot with the vehicle's pin popup open (`/map?lat&lng&id` — same target as the "View on map" button). Verified: tapping "San Francisco, CA" opened the map on the pin.
(Note: the community cards already surface location — they flip to a map back side showing the reverse-geocoded place name with a pin and a jump-to-map button — so no separate feed location line was needed.)

## 2026-12-07 — Spotted location line in vehicle detail (web)
The vehicle detail overlay's "Spotted …" line now shows the place name (with a pin icon) next to the relative date when the spot has coordinates, e.g. "Spotted 23 hours ago · San Francisco, CA". The name is reverse-geocoded from the stored lat/lng via `/geo/reverse` (coords are stored, not the address), re-fetched as the carousel moves between vehicles, and prefixed with "near " when the location precision is obscured. Shows nothing when no location is attached. Verified in preview.

## 2026-12-07 — Slow-scan reassurance + relative dates in detail views (web)
1. **Slow-scan reassurance:** once the scan elapsed timer passes ~20s, `ProcessingOverlay` shows a gentle line ("Gemini is busy, hang tight — good scans are worth the wait.") under the timer. Verified at 21s.
2. **Relative dates in detail views:** added the "time ago, tap for full date" style to the vehicle detail overlay (`VehicleInfoOverlay` — new "Spotted …" line, plus its per-vehicle route dates) and the route detail view (`RouteDetailContent` — a "Driven" date badge in the header). Verified: vehicle detail "SPOTTED 23 HOURS AGO" (tooltip full date), route detail "23 hours ago" badge.

## 2026-12-07 — Scan elapsed timer, failure step state, relative dates everywhere
1. **Elapsed timer (web):** `ProcessingOverlay` shows a live "Ns elapsed" counter under the steps, so a long "Identifying" stage feels transparent. Freezes on failure.
2. **Step failure state (web):** when a scan fails mid-way, the overlay stays mounted, the current step turns red with an ✗ (title "Scan stopped"), the progress bar turns red, and the error message + a "Try again" button are shown. Wired via a new `scanError` state in `ScanPage` (generic errors keep the overlay; key-specific errors still toast + reset as before). Verified: Checking ✓ → Identifying ✗ → Drawing sprite pending, with message + retry.
3. **Relative dates everywhere (web):** `RelativeDate` gained a `dateOnly` option and is now used on the map pin popups (route + scan popups in `MapPage`) and the route cards (`RouteCard`), in addition to the garage/community vehicle cards. Route/driven dates use date-only; spots keep time. Verified: route card reads "23 hours ago", taps to "Dec 6, 2026".

## 2026-12-07 — Scan progress steps, relative dates, server sprite cap
1. **Real scan progress (web + backend):** the scan job now records its stage (`checking` → `identifying` → `drawing_sprite`) and the status poll returns it. `ProcessingOverlay` is now a 3-step stepper (done ✓ / active ⟳ / pending) driven by the real stage, replacing the old cosmetic rotating log lines. The "Drawing sprite" step only appears when a sprite was actually requested (`make_sprite`). Verified end-to-end: stage sequence checking→identifying→drawing_sprite, done in ~16s.
2. **Relative dates (web):** new `RelativeDate` component shows "23 hours ago" / "2 days ago" (full date for >1 month), with the full date in the tooltip and on tap (tap stops card navigation). Wired into both the garage (`Gallery`) and community (`FeedCard`) cards. `formatWhen` still used for the absolute form.
3. **Server sprite cap (backend):** `downscale_for_sprite` (new, `SPRITE_MAX_EDGE=1024`, q85) caps the reference image sent to the sprite model, so even very large photos stay fast; the stored/displayed photo is left full-resolution. Applied in `_process_scan` before `generate_sprite`.

## 2026-12-07 — Capture speed + garage card fixes (web)
1. **Slow uploads:** re-introduced client-side image downscaling in `CapturePanel` (bounded JPEG, max 1280px, q0.82) before upload. Full-res phone photos were slow both to upload AND to generate the sprite from (the sprite is built from the uploaded image), while live-camera shots are already small — this closes that gap. Verified: a 1404 KB source becomes a 406 KB / 1280×960 JPEG. (The absolute scan time is still bounded by Gemini's own recognition latency, typically ~10–20s.)
2. **Badge overlap (garage):** `ScannedTag` moved from `right-2 top-2` (under the delete button) to `bottom-2 left-2`, next to the rarity badge — matching the community card layout.
3. **Missing year:** `formatWhen` gained an optional `{ year: true }` and both vehicle cards (garage `Gallery`, community `FeedCard`) now pass it, so dates show the year (e.g. "Dec 6, 2026, 04:17 PM"). News/map date formatting left unchanged.

## 2026-12-07 — Fix: BYOK AI scans intermittently fail / hang (backend)
Reported: scanning a photo (with a personal Gemini key) often took a long time then failed.
Root cause: BYOK recognition/sprite calls go through google-genai's async (`.aio`) transport, which uses aiohttp. With the installed google-genai 2.14 + aiohttp 3.14.5, the async transport crashes on RETRY (`AssertionError: self._connector is not None`) — so whenever Gemini was slow/overloaded and the SDK retried, the call died and surfaced as a generic "AI recognition service is unavailable" 502. The retry/backoff also explains the long wait before failure.
Fix: route the google-genai calls in `services/gemini_client.py` (`generate_text`, `generate_image`) through the SYNC client via `asyncio.to_thread` (httpx transport, no aiohttp), keeping the request non-blocking. The emergentintegrations/shared-key path is unchanged.
Verified with a real BYOK Gemini key: `recognize_car` + `generate_sprite` 3/3 (incl. a 27s slow run), and the full HTTP flow (login → save key → /recognize → poll) completed DONE in ~22s identifying a 1994 Ford F-150 with sprite OK. Test key was removed from the account afterward.

## 2026-12-07 — Terminology consistency sweep (web)
Established a canonical vocabulary across the web UI and applied it app-wide:
- **Capture** = the add-a-vehicle flow / nav tab (unchanged).
- **Scan / Scan with AI** = the AI identification step (unchanged).
- **Spot / spotted** = a saved vehicle sighting (the noun) and the act of adding one.
- Retired **Snap** (→ "Take a photo" / "Spot" / "Download Image" by context) and the stray synonym **catches** (→ "spots").
Files touched (copy only, no behavior/API/route changes): ScanPage, HomePage, SharePage, GarageSharePage, GaragePage, MapPage, FeedPage, EncyclopediaBrowser, SettingsPage, SupportPage, TypeExplorer, WelcomeTour, DemoTour, ShareSpriteButton. Kept AI-action and admin-metric "scan" wording intact. Compiles clean; feed verified ("Latest spots").

## 2026-12-06r — Capture flow: datetime overflow + clearer location wording (web)
- SpotDateTime.jsx: the "Enter myself" datetime input rendered content-box so w-full + padding +
  border overflowed its card on mobile; added box-border/min-w-0/max-w-full/appearance-none. Now
  stays inside the card (verified 390/360px, no page overflow).
- LocationPicker.jsx: added a "Choose on map" button (data-testid choose-on-map) alongside "Use my
  location" so the map-pick option is discoverable (previously the map only appeared after "Use my
  location"). Verified by testing_agent. Preview — republish to ship.

## 2026-12-06q — Fix production news feed empty (serve-stale-while-revalidate + warmer) (backend)
Deployer RCA: GET /api/news built the feed in-request (34 RSS feeds + ~500-title Gemini dedup),
no warmer. A cold/expired/invalidated cache (e.g. right after a redeploy) exceeded Cloudflare's
~100s edge limit → timeout → empty News tab in production.
- services/news.py: get_news_feed() now NEVER builds in-request — serve-stale-while-revalidate:
  returns fresh cache, else the last-good "stale" copy instantly while a background rebuild runs,
  else [] (and schedules a rebuild). New keys news:feed (30m) + news:feed:stale (24h).
- Background warmer (news_warmer_loop) started on app startup + every 25m; cross-replica
  single-flight via cache rate_gate. invalidate_news_cache() keeps stale and schedules a FORCED
  rebuild chained after any in-flight one (so admin edits always land without racing).
- Bounded dedup: cap LLM classifier to 200 titles + 25s timeout → no-merge fallback.
- Added GET /health (fast) so a slow rebuild can't flap pod liveness/readiness.
- core/cache.py: added cache_get/cache_set/cache_del helpers.
- Verified: testing_agent SWR suite (test_news_swr.py) + live — /api/news 0.4s on cold cache
  (non-blocking), warms to 434 articles, /health 200. Preview — republish to apply to production;
  after redeploy confirm News loads immediately and across a 30-min+ window.

## 2026-12-06p — Fix Map filter pills overflow on mobile (web)
Map page filter row (Scans/Routes/Events/Mine/Near me) was a plain flex with no wrap/scroll, so
on narrow widths "Near me" bled off the right edge (same class as the earlier Community tab fix).
- MapPage.jsx: controls container → horizontal scroller (max-w-full, overflow-x-auto, hidden
  scrollbar) with `[&>button]:shrink-0 [&>button]:whitespace-nowrap` so pills never wrap/bleed.
- Verified by testing_agent at 390/360/desktop: no page h-overflow, row scrolls, all 5 pills
  reachable, toggles work, no desktop regression (iteration_13.json). Preview — republish to ship.
- NOTE: the paired production report "news feed not populating" is environment-specific (preview
  news works, 367 cached); dispatched to the deployer for a production RCA (Redis reachability /
  egress / cold-build ingress timeout). Not a preview-reproducible code bug.

## 2026-12-06o — Spot date/time + location sources on capture (web)
Users can now set a spot's date/time and location from one of three sources, on both capture modes
(AI scan + manual), instead of being locked to capture-time/current-GPS.
- Date/time: Now (default) | From photo EXIF | Enter myself (datetime-local, capped at now). New
  component SpotDateTime.jsx.
- Location: current GPS | photo EXIF GPS ("Use photo location" button) | pick on map (existing
  LocationPicker, now takes a photoLocation prop).
- CapturePanel.jsx reads EXIF (DateTimeOriginal/CreateDate + GPS) via exifr on uploaded photos and
  emits it; camera shots/demo carry none.
- Backend: RecognizeRequest + ManualCapture accept optional spotted_at; normalize_spotted_at()
  validates ISO and rejects future/invalid to null; stored on CarRecord. DISPLAY-ONLY — feed/map
  still order by created_at. FeedCard/Gallery/MapPage show spotted_at ?? created_at.
- Verified: testing_agent (11/11 backend, frontend flow) + main-agent EXIF upload (date + GPS
  button appear). Fixed exifr `pick` bug that was stripping GPS. Web-only, preview — republish to ship.

## 2026-12-06n — "Mine" map filter (web + mobile)
Added a filter to show only the current user's own pins on the map, on both surfaces.
- Web (MapPage.jsx): new "Mine" toggle beside Scans/Routes/Events. When active, scans and routes
  are filtered to the user's own (by user_id); events have no owner so they're hidden while Mine is
  on. The per-type toggles still narrow further. Toggle only shown to logged-in non-guests.
- Mobile ((tabs)/map.tsx): "My pins" chip under the header filters the scan points to the user's own;
  header subtitle flips to "N yours". Gated to logged-in users.
- No backend change — /map/points and /map/routes already include user_id; filtering is client-side.
- Verified: web proven to discriminate by owner (admin sees community pin but 0 with Mine → empty
  state; member sees own pin); mobile toggle appears, activates, and filters (subtitle "1 YOURS").
  Both in preview — republish to apply to production.

## 2026-12-06m — Fix "Daily quests waiting" notification repopulating after clear (backend)
Production bug: the streak-risk nudge ("Daily quests waiting" / "Don't lose your streak!") came
back on every Home load even after being cleared.
- Root cause: GET /api/quests/today fires on each Home load and, when it's >=18:00 local with quests
  unfinished, called notify_streak_risk(). notify() dedupes by checking whether a notification row
  with the same dedupe_key still EXISTS — so clearing/deleting the row let the next load recreate it.
- Fix (routes/quests.py): guard the nudge with a per-day flag `quest_state.risk_nudged`. Sent at most
  once per local day regardless of clearing; resets automatically when quest_state regenerates on a
  new day. No change to notify()/dedupe semantics elsewhere.
- Verified: deterministic repro (create → clear → reload → not recreated) + testing_agent suite
  tests/test_streak_risk_no_repopulate.py (3 tests) + existing quest/notification suites, no regressions.
- Backend-only, in preview — republish to apply to production.

## 2026-12-06l — Community tab bar scroll hint (web)
Added a right-edge fade affordance on the Community section tab bar (FeedPage.jsx) so it's obvious
more sections exist off-screen. The gradient (from-card → transparent) shows only while the bar can
scroll further and fades out at the end, driven by a scroll/resize handler. Verified at 390px:
opacity 1 at start, 0 when scrolled to Encyclopedia. Web-only, preview.

## 2026-12-06k — Fix Community tab bar overflow on mobile (web)
The Community section switcher (Feed/Discover/Events/News/Encyclopedia) in FeedPage.jsx was an
`inline-flex` with no wrap/scroll, so its 5 pills ran off the right edge on narrow viewports.
- Capped it to `max-w-full` with `overflow-x-auto` + hidden scrollbar; pills are now `shrink-0
  whitespace-nowrap`. Desktop keeps its content-width pill; mobile scrolls horizontally.
- Verified at 390px: bar right edge 374 ≤ 390, no page horizontal overflow, scroller active
  (scrollWidth 555 > clientWidth 354). Web-only, in preview.

## 2026-12-06j — Add Utility news feeds (backend)
Refilled the Utility category (emptied when its two dead feeds were pruned). Probed ~13 crane/
equipment feed candidates; added the two that return valid RSS and parse cleanly through the real
pipeline: Equipment World (equipmentworld.com/feed) and Compact Equipment (compactequip.com/feed/),
both vehicle_type "Utility" in services/news.DEFAULT_SOURCES (sort_order 21/22). Seeded via startup
upsert + news cache invalidated.
- Verified end-to-end: assembled feed cache = 402 articles incl. 20 Utility (crane/equipment topics).
- 34 active sources total. (Preview only — republish to apply to production.)

## 2026-12-06i — Prune dead RSS news feeds (backend)
Probed all 35 configured feeds live (browser UA, redirects, 10s timeout, matching the real
fetcher). 32 healthy; 3 permanently dead: whatvan (403), cranestoday (403), rermag (404).
velonews now returns a valid feed (earlier failure was transient) — kept.
- Removed whatvan, cranestoday, rermag from services/news.DEFAULT_SOURCES so they never re-seed.
- Added RETIRED_SOURCE_IDS; server.py startup now soft-disables (enabled=False) those ids in
  db.news_sources so the prune reaches already-seeded deployments (incl. prod after republish),
  reversible via the admin News panel.
- NOTE: because the backend runs with auto-reload, an interim delete_many version hot-reloaded and
  hard-deleted the 3 rows from the (preview) DB before the soft-disable version replaced it. End
  state is correct (32 clean enabled sources); rows are reconstructable from DEFAULT_SOURCES.
- CONSEQUENCE: "Utility" vehicle type now has 0 sources (both its feeds were dead) — that category
  returns an empty news list until a working Utility/equipment feed is added.
- Invalidated news:feed cache so the live feed drops the dead sources immediately.

## 2026-12-06h — Code-review triage + SHA1 intent flags (backend)
External code-review report (~780 findings) triaged against the actual code with the project's
own tooling (pyflakes, eslint, bandit). Outcome: almost all findings were false positives or
opinionated style; user chose to fix only the genuinely real items and defer the rest.
- FIXED: 2 bandit-HIGH SHA1 "weak hash" findings — routes/media.py (ETag from path) and
  services/news.py (article dedup id). Both are non-security uses; added `usedforsecurity=False`
  to signal intent and clear the findings. Digest is byte-identical, so ETags/dedup ids unchanged.
- NOT REAL (no action, by design): the "19 high-severity security issues" are bandit B105 (LOW)
  firing on the word "password" in Mongo projections like `{"password_hash":0}` — zero real
  credentials. "1 circular import" — none in backend (function-local imports already avoid cycles),
  no JS cycle detected. "39 undefined variables" — pyflakes/eslint report 0. backup.py subprocess
  is safe (fixed args, no shell, trusted env, timeout + credential redaction). random usages are
  GPS jitter / deterministic quest seeding, not security.
- DEFERRED by user decision: 216 hook-dep warnings (blanket auto-fix risks render loops),
  240/114/123 complexity/long-function refactors, type-hint coverage, file splits, 9 index-as-key
  (mostly in fixed skeleton lists where index keys are correct). Not applied on a live app.
- OBSERVATION (pre-existing, not a regression): GET /api/news cold-cache path is slow — fetches
  all RSS feeds + an AI dedup/merge, then caches 30 min; no background warmer. Several seeded feeds
  return 403/404 and could be pruned in the admin News panel.

## 2026-12-06g — BYOK Gemini-key: defense-in-depth projection (backend)
Hardening after a read-only security review of the BYOK (member Gemini key) encryption path.
Review verdict: encryption itself is solid (Fernet / AES-128-CBC + HMAC-SHA256, key from the
`BYOK_FERNET_KEY` env secret, deliberately separate from `MFA_FERNET_KEY`; ciphertext-only at
rest; never echoed or logged; only a `has_gemini_key` boolean is ever exposed). The one residual
gap: user-doc fetches weren't projecting out `gemini_api_key_enc`, so a *future* raw-doc return
could leak the ciphertext.
- services/users.py: added documented `SAFE_USER_PROJECTION = {_id:0, password_hash:0,
  gemini_api_key_enc:0}` as the default for any user read whose result may be serialized to a
  client. (Not for fetches feeding public_user()/_user_row() — they derive has_gemini_key from the
  ciphertext and whitelist their output — nor for the current_user dependency, which needs the
  ciphertext in memory for decrypt_user_key().)
- Applied it to routes/profile.py `/users/{id}/public` and services/email_change.py (confirm path),
  the two sites that build responses directly and don't need the key-presence boolean.
- Verified: backend restarts clean; GET /api/users/{id}/public returns a valid profile with no
  `gemini_api_key_enc` field. No data migration, no production changes.

## 2026-12-06f — Tailwind CSS 3 → 4 migration (web)
Completed the final (biggest) frontend major upgrade: Tailwind 3.4.17 → 4.3.5 on the web app,
using the compatibility path to preserve the custom design with zero visual regressions.
- Installed tailwindcss@4.3.5 + @tailwindcss/postcss@4.3.5 + tw-animate-css; removed tailwindcss-animate.
- src/index.css: `@tailwind` directives → `@import "tailwindcss"` + `@import "tw-animate-css"` +
  `@config "../tailwind.config.js"` (keeps the v3 JS theme config: colors, Fredoka/VT323/Nunito
  fonts, keyframes). Added a v4 border-color compat shim (restores v3 gray-ish default so bare
  `border` utilities don't turn black).
- postcss.config.js → `@tailwindcss/postcss`. KEY FIX: react-scripts hardcodes the legacy
  'tailwindcss' PostCSS plugin with `config:false` (ignores postcss.config.js), so added a craco
  webpack override (craco.config.js) that rewrites the postcss-loader plugin
  'tailwindcss' → '@tailwindcss/postcss' across all oneOf rules. Had to clear node_modules/.cache
  (stale webpack filesystem cache kept serving the old error after the fix).
- tailwind.config.js: removed the tailwindcss-animate plugin (incompatible with v4); theme/keyframes
  unchanged. Migrated the (unused) Shadcn calendar.jsx to react-day-picker v10 Chevron API.
- Verified (testing agent, iteration_10): pixel-perfect across /login /home /garage /feed /settings —
  fonts, coral theme, border-2 cards (compat shim confirmed), CTA depth, pixel background; Radix
  dropdown/switch/focus-ring animate & style correctly via tw-animate-css; 0 console errors, no
  webpack overlay. Pre-existing /notifications SPA 404 unrelated.
- Changes are preview-only; user must REPUBLISH to apply to production.
- Dependency modernization effort COMPLETE: all security vulns cleared, 28 unused packages removed,
  safe minor-upgrade pass done, and all genuinely-upgradeable majors handled (cryptography,
  timezonefinder, lucide-react, framer-motion, react-day-picker, react-resizable-panels,
  @hookform/resolvers, Tailwind 4). Remaining majors are locked by emergentintegrations/litellm/
  botocore or are low-value dev-only linters.

## 2026-12-06e — Stepped major upgrades: cryptography, timezonefinder + frontend cluster
Continued the approved major-version-behind cleanup (the ones actually upgradeable by us; the
rest are locked by emergentintegrations/litellm/botocore or dev-only).
- Backend: cryptography 50.0.0→51.0.1 (backs MFA TOTP encryption, BYOK Fernet, encrypted backups;
  all dependents allow ≥51). timezonefinder 8.2.5→9.0.0 (NOT 9.2.0 — that needs Python 3.12,
  this env is 3.11) + added timezonefinder-data==3.2026.3.post1.
- Frontend: lucide-react 0.516→1.88 (143 files, icon API stable), framer-motion 11→15,
  react-day-picker 8→10 (migrated the unused Shadcn calendar.jsx to the v10 `Chevron` API),
  react-resizable-panels 3→4, @hookform/resolvers 5→7 (unused in src).
- Verified (testing agent, iteration_9): MFA setup (otpauth URI + QR + recovery codes), event
  timezone resolution (America/New_York), cookie auth + CSRF, settings persist, and web renders
  icons + framer-motion sections across Home/Feed/Garage/Settings with 0 console errors. Suite:
  tests/test_iter133_crypto_tz_upgrade_regression.py.
- STILL PENDING (deliberately deferred — biggest/riskiest): Tailwind CSS 3→4 migration (new
  engine, @import syntax, @tailwindcss/postcss plugin, config format). Dev-only eslint/globals
  majors skipped (low value). python-dateutil blocked by botocore<3; openai/stripe/google-genai/
  protobuf/websockets locked by emergentintegrations/litellm.
- Changes are preview-only; user must REPUBLISH to apply to production.

## 2026-12-06d — Dependency cleanup + safe minor-upgrade pass
Removed unused backend packages and bumped low-risk same-major versions (user-approved).
- REMOVED 28 backend packages (unused per dependency-closure + grep): scikit-image, PyMatting,
  CairoSVG, pandas, PyJWT, passlib, rsa, oauthlib, requests-oauthlib, typer, jq, httpx2,
  lazy-importer, s5cmd + their exclusive transitive deps (scipy, numba, llvmlite, networkx,
  imageio, tifffile, cairocffi, cssselect2, tinycss2, webencodings, shellingham, truststore,
  httpcore2, lazy-loader). Sprites render via PIL only; Google sign-in already removed so
  oauthlib/requests-oauthlib unused. tzdata KEPT (ZoneInfo uses it in profile/digest/quests).
- UPGRADED (same-major, safe): fastapi 0.140→0.165.2, starlette 1.3.1→1.10.0, pydantic
  2.13.4→2.14.4 (+pydantic_core 2.50.5, typing-inspection 0.4.5), uvicorn 0.51→0.55,
  httpx 0.28.1→0.29.0, anyio 4.16.0, boto3/botocore 1.44.19, redis 8.2.0, resend 2.56.3;
  frontend react/react-dom 19.0.0→19.3.1, @tanstack/react-query 5.108.6.
- Verified (testing agent, iteration_8): 15/15 backend pass — boots, PIL share rendering
  (polaroid/sprite/collage), auth without PyJWT/passlib, pydantic 2.14 validation, boto3 media,
  admin dependencies report (removed names gone, vulnerable=0). Web UI: login + core pages,
  0 console errors. Regression suite: tests/test_iter132_dep_cleanup_regression.py.
- NOTE (pre-existing, unrelated): /community and /notifications are not top-level React routes
  in frontend/src/App.js (render NotFoundPage on direct nav). Not caused by this change.
- Changes are preview-only; user must REPUBLISH to apply to production.

## 2026-12-06c — Security: upgraded all vulnerable dependencies (admin panel alerts)
Admin dependency panel flagged 14 backend + 2 frontend packages via OSV.dev (incl. CRITICAL:
pillow, certifi, PyJWT). User approved upgrading everything, including major versions.
- Backend (requirements.txt): pillow 12.3.0→13.0.0, certifi→2026.11.20, PyJWT→2.15.1,
  oauthlib 3.3.1→4.0.1, filelock 3→4.3.3, aiohttp 3.14.3→3.14.5 (+yarl 1.25.1),
  urllib3→2.8.0, pymongo 4.17→4.20.2 (motor 3.7.1 compatible), dnspython→2.9.2,
  msgpack→1.2.4, pyasn1→0.6.5, CairoSVG→2.9.1, black→26.12.0 (dev).
- multidict kept at 6.9.1 (NOT 7.x): aiohttp 3.14.5 hard-caps multidict<7.0. 6.9.1 clears the
  OSV advisory anyway — admin report now shows 0 vulnerable.
- Frontend (package.json): axios 1.18.1→1.22.0, zod 3.24.4→4.6.7 (zod unused directly in src;
  peer of @hookform/resolvers which supports v4; our old 3.24.4 was below its floor).
- Pre-existing emergentintegrations↔litellm strict-resolver conflict is unrelated and untouched.
- Verified (testing agent, iteration_7): admin /api/admin/dependencies vulnerable=0 python & node;
  Pillow 13 polaroid/collage/sprite PNG rendering OK; cookie auth + CSRF + pymongo reads/writes OK;
  web compiles & all core pages load with 0 console errors. Regression suite:
  tests/test_iter131_dep_major_upgrade_regression.py.
- CAVEAT: oauthlib 4 (Google login) not exercised on preview (no Google test account). If Google
  sign-in is enabled in prod, do a 30-second manual sign-in smoke after republish.
- Changes are in preview only; user must REPUBLISH to apply to production.

## 2026-12-06b — Mobile: notification settings + notification tap routing
Notification preferences were NOT ported from web (SettingsPage.jsx) — fixed. Also fixed the
mobile notification tap mapper, which was broken against real backend link formats.
- Settings (`app/settings.tsx`): new "Notifications" section (authed only) with the same 8
  toggle categories as web (reactions, follows, spotlight, leaderboard, badges, quests, streaks,
  digest), saved via `PUT /settings` `{notifPrefs}`. Backend already allowlists these keys and
  they gate BOTH in-app notifications and native push — one switch controls both. Verified:
  toggling reactions off persisted across reload; reset clean.
- Tap routing: new shared mapper `src/push/linkMap.ts` (`routeForLink`) used by BOTH the in-app
  list (`app/notifications.tsx`) and push taps (`app/_layout.tsx`). Previous local mapper missed
  the real formats — follower `/u/<id>` (was `/user/`), reaction vehicle `/garage?focus=<id>`
  (was `/garage/<id>`), and sent routes/events to their index instead of detail. Now maps
  `/u/<id>`→user, `/garage?focus=`→vehicle, `/routes/<id>`→route detail, `/events/<id>`→event
  detail, `/feed?focusTile=`→vehicle, `/feed?panel=leaderboards`→leaderboard, `/scan`→capture.
  Verified all mappings against the actual links emitted by services/notifications.py.

## 2026-12-06 — Native push notifications (iOS + Android) via Emergent managed relay
Added cross-device push to the mobile app, reusing the existing in-app notification funnel so
EVERY notification type (new follower, reactions, hunt progress, quests, spotlights, events,
digests, level-ups, etc.) also delivers as a native push with zero per-event wiring.
- Backend: `services/emergent_push.py` (SuprSend relay — `register_device` + `send_emergent_push`
  + fire-and-forget `fire_native_push`). Hooked `fire_native_push` into `services/push.py`'s
  existing `fire_push()` funnel alongside web push. New route `POST /api/register-push`
  (auth-required; derives user_id from the session, never hard-fails so preview flow is unaffected).
  `EMERGENT_PUSH_KEY=placeholder` added to backend/.env (deploy pipeline swaps the real value).
- Mobile: `src/push/register.ts` (permission → `getDevicePushTokenAsync()` → POST; web/sim no-op),
  called on auth in `AuthContext.checkAuth`. `app/_layout.tsx` module-scope handler + Android
  `default` channel, warm + cold-start tap routing, and a weekly denied-permission settings nudge.
  `app.json`: added `expo-notifications` plugin + `android.googleServicesFile`.
- Verified: backend `POST /api/register-push` → 201 authed / 403 unauth; Expo preview boots clean.
- PENDING USER: upload Firebase `google-services.json` (Android package `com.emergent.iosgarageshell.j04dih`)
  and Publish → build (APNs key for iOS prompted in build UI). Push CANNOT be tested in Expo Go / preview.

## 2026-12 (fork) — Native mobile app (Expo/React Native) added — Phase 1
Added a real native mobile app in /app/mobile reusing the SAME FastAPI+MongoDB backend. User chose: real native app (not WebView), closest-possible replication of the web app, and Admin on mobile. Product spans web + backend + mobile.

Backend (additive, non-breaking):
- routes/auth.py: mobile clients send header `X-Client-Platform: mobile`; login / demo / verify-email / mfa-verify now ALSO return the raw `session_token` in the body for the app to store in the device keychain and send as `Authorization: Bearer`. Web (no header) is unchanged — token stays HttpOnly cookie. MFA challenge id also returned in body + accepted via `X-MFA-Pending` header for mobile. Bearer requests were already CSRF-exempt.
- server.py: CORSMiddleware gained `allow_origin_regex` for `*.preview.emergentagent.com` GATED to preview only (IS_LOCAL_DEV True in preview via APP_URL, False in prod). Production CORS stays locked to pixelgarage.net. Fixes the Expo web preview + browser testing being CORS-blocked; native apps aren't subject to CORS.
- tests/test_mobile_auth.py: 10 passing regression tests (mobile token echo, web non-leak, bearer on session/garage/profile/admin, admin gating, invalid token).

Mobile (Expo SDK 58, expo-router, @tanstack/react-query, expo-secure-store, expo-image-picker, react-native-maps, lucide-react-native):
- Design system mirrors web: theme.ts (warm "sunset" light + "midnight" dark palettes), fonts Fredoka (headings) / VT323 (eyebrow/pixel) / Nunito (body) bundled in assets/fonts, shared UI primitives (Text, Button, Input, Card, Screen/Loading/Empty/Error, AppHeader).
- Auth: Bearer-token AuthContext + fetch client (src/api/client.ts); screens login/register/verify/forgot/mfa; guest browsing (no login wall) matching web.
- Tabs (custom raised-center Capture bar, router.navigate hrefs): Home (greeting, capture CTA, stats, today's quests, recent garage), Map (react-native-maps native + list fallback on web), Capture (AI scan via /recognize poll + BYOK Gemini-key prompt, Manual entry, then collect to garage), Community feed (hearts via /community/react), Garage (grid + All/Owned filter).
- Stack screens: vehicle/[id] (details, owned toggle, notes, delete), profile (hub), settings, gemini-key (BYOK save/remove), change-password, badges (level + grid), admin (Overview stats/inbox/health + Users list with lock/unlock/grant/revoke, admin-gated).
- iOS permission strings added to app.json for expo-image-picker (camera + photos).

Status: Phase 1 complete and tested (testing_agent GREEN on all 11 mobile flows + 10/10 backend). Seeded preview test accounts in test_credentials.md.

Phase 2 backlog (remaining for full web parity): Routes/drive recording + live GPS tracking, Encyclopedia, Events (+RSVP/ICS), Hunts, Quests reroll & leaderboards, public profiles + follow/unfollow, notifications center, share cards, remaining Admin tabs (News sources, Security/blocked-IPs, Reports, Holidays, Dependencies, Inbox, Launch checklist, System email outbox), themes unlock/switch UI, onboarding, push notifications (needs Firebase google-services.json + build).

## 2026-12 (fork) — Mobile Phase 2: Drives, Discover, Social
Extended the native mobile app (/app/mobile) toward full web parity. All reuse the shared backend via Bearer auth; tested GREEN (testing_agent iteration_3, zero errors).

Drive tracking (Routes):
- `app/routes/index.tsx` My Drives list; `app/routes/record.tsx` live-GPS recording (expo-location watchPositionAsync → live polyline, distance/time/points, start/stop, save with name + public/private) → POST /api/routes; `app/route/[id].tsx` detail (map, stats, delete).
- Reusable `src/components/MapCanvas.tsx` (react-native-maps Polyline+markers on native, labelled placeholder on web preview) and `src/utils/geo.ts` (haversine/format) + `src/utils/location.ts` (permission-contract location helper).
- expo-location installed; iOS perms via plugin.

Discover (browse/explore hub):
- `app/discover.tsx` hub (Encyclopedia / Events / Hunts / My Drives), reachable from Home header compass + Profile menu.
- Encyclopedia `app/encyclopedia/index.tsx` (search + grid, GET /api/encyclopedia) + `[key].tsx` detail (image, generation/years, fun facts).
- Events `app/events/index.tsx` (GET /api/events) + `app/event/[id].tsx` detail with map, Interested toggle (POST /interested) and Check-in (POST /checkin with geolocation).
- Hunts `app/hunts.tsx` (GET /api/hunts/active) with per-step progress bars.

Social:
- `app/user/[id].tsx` public profile (GET /api/users/{id}/public): avatar, bio, level, Cars/Drives/Followers/Following, owned-vehicle grid, badges, Follow/Unfollow (POST /follow|/unfollow, optimistic). Private profiles show a locked card.
- Community feed card user header now taps through to the collector's public profile.
- Home stat cards got testIDs (stat-vehicles/drives/quests); Drives stat → /routes.

Notes: live GPS + native maps only run on a device/build (web preview shows placeholders). Encyclopedia/Events are empty in the preview DB (data condition). Seeded test member has 1 demo route.

Phase 3 remaining for full parity: quests reroll + leaderboards, notifications center, share cards (polaroid/collage), themes unlock/switch UI, onboarding, remaining Admin tabs (News, Security/blocked-IPs, Reports, Holidays, Dependencies, Inbox, Launch checklist, email outbox), followers/following lists, push notifications (needs Firebase + build).

## 2026-12 (fork) — Mobile Phase 3: Share Cards, Notifications, Theme Switcher
Tested GREEN (testing_agent iteration_4: themes + notifications + regression pass; share buttons verified after seed fix).

Theme Switcher:
- Rewrote `src/theme.ts` → `src/theme.tsx` into a full theme engine mirroring web lib/themes.js: THEMES registry (10 base + 8 secret), `buildPalette()` derives a full ThemeColors from a theme's {bg,primary,accent,mode} swatch (HSL parse + contrast). `ThemeProvider` (in theme.tsx, mounted in app/_layout inside AuthProvider) holds the selected theme, persists it on-device (AsyncStorage key `pg_theme_id`), and fetches GET /api/themes/unlocked. `useTheme()` now reads context (was useColorScheme); added `useThemeController()`.
- `app/themes.tsx` swatch grid (base themes + unlocked secrets + locked secrets with lock icon); applies app-wide instantly. Entry via Settings > Appearance.

Notifications Center:
- `app/notifications.tsx`: GET /api/notifications list with lucide icon-by-name, unread dots, relative time, Mark-all (POST /notifications/read-all), tap → mark read (POST /notifications/{id}/read) + route mapping (web link → mobile route). Home header bell (`home-notifications`) shows unread badge from GET /notifications/count.

Share Cards:
- `src/components/ShareCard.tsx`: fixed-palette PolaroidCard (single car) + CollageCard (garage grid) rendered off-screen; `src/utils/share.ts` captures via react-native-view-shot → expo-sharing OS share sheet (Instagram/Messages). Web preview shows an "open on your phone" info alert (native-only) instead of crashing.
- Share buttons: vehicle detail header (`vehicle-share`) and Garage header (`garage-share`, shown when non-empty).
- Installed react-native-view-shot, expo-sharing, expo-media-library.

Backend: no product changes. (Note: CarRecord.original_image is required str — real records always carry an image; a test seed with null images 500'd /garage until back-filled with real URLs.)
Test seeds: scripts/seed_mobile_test.py (accounts), scripts/seed_mobile_vehicle.py (1 collected Mazda MX-5 for the member).

Phase 4 remaining for full parity: quests reroll + leaderboards, onboarding, followers/following lists, remaining Admin tabs (News, Security/blocked-IPs, Reports, Holidays, Dependencies, Inbox, Launch checklist, email outbox), save-share-to-camera-roll, push notifications (needs Firebase + build).

## 2026-12 (fork) — Mobile Phase 4: backlog cleared (reroll, leaderboards, follows, onboarding, save-to-photos, full Admin)
Tested GREEN (testing_agent iteration_5: 6/7 pass; fixed the 1 reported bug + seeded follow data).

- Quest reroll: Home quest rows show a reroll icon (quest-reroll-<cat>) when incomplete & reroll unused → POST /api/quests/reroll.
- Leaderboards: app/leaderboard.tsx — 6 boards (collectors/explorers/spotters/diverse/badges/quests) from GET /api/community/leaderboards; rows tap to public profile; "my rank" banner. Linked from Discover hub.
- Followers/Following: app/connections.tsx (query params userId+tab) using GET /api/users/{id}/followers|/following with inline follow/unfollow; public profile Followers/Following stats now tap through.
- Onboarding: app/onboarding.tsx 3-slide intro (on-device flag pg_onboarded); app/index.tsx routes first-time signed-out visitors here.
- Save-to-Photos: src/utils/share.ts now offers Share… OR Save to Photos (expo-media-library) via an action alert; app.json gained expo-media-library + expo-location permission plugins.
- Admin: app/admin.tsx expanded from 2 → 6 scrollable tabs. New — Inbox (content reports clear + contact + bug), Security (block/unblock IP + recent events), News (35 sources: enable toggle, delete, add), System (13-item launch checklist toggles + email-outbox counts/retry). Fixed Overview Database health dot precedence bug (backend db has no `ok` key).

Installed earlier this fork: expo-location, react-native-view-shot, expo-sharing, expo-media-library, react-native-maps, expo-image-picker, lucide-react-native, react-native-svg, expo-haptics.

Remaining (not built — needs your action): PUSH NOTIFICATIONS require Firebase google-services.json + a native build (Publish); cannot be validated in Expo Go / web preview.

## 2026-08-15d — Toy Box flame texture: several redesigns based on feedback
The launch texture (rotated abstract teardrop shapes) didn't read as flames. Iterated through
several hand-drawn attempts (a rounder single-lick shape, a Font-Awesome-style fire icon, a
sinuous sharp-tipped tongue) via `mcp__visualize` previews — none landed; hand-crafted bezier
flame paths kept missing the mark. Settled on reusing the actual **Lucide `Flame` icon path**
(`node_modules/lucide-react/dist/esm/icons/flame.js`) — the same mark already used for this app's
"Flame"-icon badges (Exotic Hunter, etc.), so it's both professionally drawn and visually
consistent with the rest of the UI. Two upright copies (no rotation — flames only read as fire
when they consistently point up) tiled per 100px tile in `index.css`'s
`html[data-theme="toybox"] body::after`. Opacity then tuned down (0.09/0.08 -> 0.045/0.04) per
follow-up feedback that it was competing with foreground text — now in line with the site's other
subtle background textures (0.045-0.07 range).
- Verified: live browser check on Settings → Appearance at each iteration; final version
  confirmed subtle and legible against card content.

## 2026-08-15c — New secret theme "Toy Box" (unlocks on first Diecast scan) + Pit Lane palette fix
1. **New secret theme "Toy Box"** (`toybox`): unlocks the first time a user collects a Diecast
   record — server-computed in `routes/themes.py::_evaluate()` (mirrors the existing `gameboy`
   collect-count pattern: `db.car_records.count_documents({..., "vehicle_type": "Diecast"}) >= 1`),
   picked up automatically on the next `themes/event` sync (already fired by `ScanPage.jsx` after
   every scan) with no new frontend event needed. Blister-pack palette (cardboard cream + toy
   red-orange + blister blue) with a hot-rod flame-lick background texture (inline SVG, generic
   flame silhouette — not the Hot Wheels logo/wordmark, consistent with the app's existing
   "transformative fan art, not affiliated with any manufacturer" stance). Added to
   `SECRET_THEMES`/`THEME_META` (`routes/themes.py`), `SettingsUpdate.theme`/`lightTheme` Literals
   (`models/schemas.py` — both needed or saving the preference 422s), and `THEMES`
   (`frontend/src/lib/themes.js`) + its `[data-theme="toybox"]` CSS block (`index.css`).
   `ThemePicker.jsx` needed no changes — it already renders any unlocked `secret`-flagged theme
   generically.
2. **Pit Lane palette redesigned** (user feedback: too similar to the new Toy Box): dropped the
   orange-primary/blue-accent combo for an asphalt-gray + racing-yellow + flag-red palette — no
   hue overlap with Toy Box or any other theme. `frontend/src/lib/themes.js` swatch and
   `index.css`'s `[data-theme="pitlane"]` variables + checkered-flag texture hue updated together;
   its unlock condition (50km of routes) is unchanged.
- Verified: 37/37 tests in `test_diecast_vehicle_type.py` (2 new: first-diecast unlocks toybox,
  real-vehicle-alone does not). Live browser check on the Owner account (secret themes
  auto-unlocked for admins): Toy Box's cream/red-orange/blue palette and flame texture render
  correctly; Pit Lane's new asphalt/yellow/red palette and checkered texture render correctly and
  are now visually distinct from Toy Box; full Secret section screenshot-confirmed with both new
  swatches. Theme selector left back on Toy Box (its state on page load) after verification.

## 2026-08-15b — Diecast follow-ups: more rarity leaks, toy-specific encyclopedia content, traits
User-reported follow-ups on the same-day Diecast launch below:
1. **More rarity leaks found**: the first pass only fixed `_rarest_rows`. A user report ("seeded
   diecast fed into rarest finds") triggered a full audit turning up three more independent
   "rarest"-flavored computations that also lacked a vehicle_type filter:
   - `routes/community.py::_compute_community_stats`'s `rare` singleton field (`/community/stats`).
   - `frontend/src/components/CommunityPanel.jsx`'s "Rarest type: … spotted" stat — fixed
     client-side (filters Diecast out of the `rarestType` reduce only, NOT out of the type-count
     chips, so Diecast stays a normal filterable type bucket).
   - Two make+model **count pools** that feed real vehicles' rarity tiers: `routes/community.py::_mm_counts`
     (`/community/rarity-lookup`, `spotlight-flags`) and `services/gamification.py::_record_rarities`
     (badge/XP rarity) — a diecast twin was inflating the denominator used to score a *real* car's
     rarity, which could wrongly demote a genuinely rare real vehicle. All four now exclude
     `vehicle_type: "Diecast"`. New tests in `test_diecast_vehicle_type.py` cover all four.
2. **Vehicle-info page now shows toy content for Diecast, not the real car's**: `services/ai.py::generate_vehicle_info`
   branches on `vtype == "diecast"` — diecast prompt asks about diecast manufacturers (Hot Wheels,
   Matchbox, Maisto, Greenlight, etc.), when toy versions appeared, collecting culture, and specs
   like Common Scales/Material/Collector Value Range instead of Horsepower/Top Speed. The non-diecast
   branch is byte-identical to the prior prompt (confirmed via diff) — no behavior change for real
   vehicles.
   - **Critical companion fix**: `routes/vehicle.py`'s encyclopedia cache (`db.vehicle_info`, also the
     Vehicle Encyclopedia's backing store) keyed only on make/model/trim/generation — a diecast and
     real vehicle with identical make/model/trim/gen would have silently collided on the same cached
     entry (whichever generated first "wins" for both). Added a `type_key` field ("diecast" or "")
     to both the lookup query and the write key, with `$in: ["", None]` on the real-vehicle side so
     every pre-existing cached entry (written before this field existed) keeps matching — no
     cache-busting. New deterministic test (`TestVehicleInfoCacheKeyPartitioning`) proves the two
     entries no longer collide, without depending on a live AI call.
   - `ResultView.jsx`'s scan-result stat grid (Type/Make/Model/Year/Color/Body Style/Confidence) was
     investigated and found to already be accurate for Diecast as-is — it's identification metadata,
     not AI-generated real-world performance specs (those only exist in `VehicleInfoOverlay`'s spec
     grid, which the prompt branch above fixes). No change needed there.
3. **Diecast-specific trait pills**: added a `diecast` entry to `frontend/src/lib/vehicleTraits.js`'s
   `TYPES` map (Mint in Box, Carded, Loose, Limited Edition, Treasure Hunt, Chase Variant, First
   Edition, Error Casting, Custom, Rare) — `normalizeType`/`traitsForType`/`VehicleTraitSelector`
   already threaded `vehicleType` through generically, so no component changes were needed beyond
   the new list itself (a Diecast record previously fell through to the generic `default` real-driving
   trait set).
- Verified: 35/35 tests in `test_diecast_vehicle_type.py` (new: community-stats-rare exclusion,
  rarity-count-pool exclusion, cache-key-partitioning), no regressions in `test_vehicle_types.py`/
  `test_encyclopedia.py`. Live browser check on a seeded diecast record: Trait pills correctly show
  the new diecast-specific set (screenshot-confirmed). Live verification of the diecast info-page
  *content* itself was blocked by a live Gemini 503 "high demand" outage during this session
  (confirmed NOT specific to this change — a plain real-car `/vehicle-info` request failed
  identically) — the prompt branch and cache-partition fix are code-reviewed and unit/deterministic-
  tested but pending a live content check once the upstream API recovers. Seeded test data (real
  account + throwaway accounts) cleaned up afterward.

## 2026-08-15 — Diecast/toy vehicles as a 16th vehicle_type
Scan diecast/toy vehicles the same way as real ones, clearly demarcated (not auto-detected
as "original design vs. recreation" — infeasible to verify reliably, so all diecasts are
allowed; the type label is the demarcation).
- **AI recognition** (`services/ai.py::recognize_car`): eligibility gate now explicitly
  carves out toy/scale-model replicas (previously would have been REJECTED — a diecast
  can't literally be "ridden"). New `"Diecast"` vehicle_type with detection cues (baseplate/
  axle pegs, toy-scale proportions, diecast sheen, packaging in frame, 1:64/1:18 markings);
  make/model/year/etc. still resolve to the REAL vehicle depicted — only vehicle_type flags
  the toy.
- **Taxonomy**: `"Diecast"` added to `services/vehicle_types.py::CANONICAL_TYPES` (16 total)
  + synonyms (hot wheels, matchbox, 1:64, scale model, etc.), `badges.py::_TYPES` (own
  `type_diecast_*` tiered badges, thresholds `[1,5,15,30]`, icon `ToyBrick`),
  `frontend/src/lib/vehicleTypes.js` (Garage Types explorer / Community filter / Profile
  chip), plus 4 independently-hardcoded `TYPE_ICONS` maps (`EncyclopediaCard.jsx`,
  `EncyclopediaDetailPage.jsx`, `FeedPage.jsx`, `GaragePage.jsx`) and `BadgeCard.jsx`'s icon
  resolver. `types_all` badge bumped from "15" to "16" types.
- **Gamification exclusions** (own type-badge track, but excluded from the real-vehicle
  rarity/diversity economy): `services/rarity.py::compute_rarity` short-circuits to `None`
  for Diecast (RarityBadge, rarity badges, and rarity XP all no-op via existing null-guards);
  `badges.py::evaluate_badges`/`_badge_metrics` exclude diecast records from make-diversity
  (`makes_5/10/25`), model-diversity (`unique_5/10/25/50`), and marque-club badges
  (exotic/German/JDM/EV) while still counting diecast toward total scans, its own type
  badges, and `all_terrain`/`types_8`/`types_all`; `services/leveling.py::compute_xp`
  excludes diecast makes from the per-unique-make XP bonus.
- **Found during manual verification, fixed same-session** (not covered by the taxonomy
  files above — separate parallel computations of the same "real-vehicle collecting depth"
  concept): `routes/community.py::_rarest_rows` (the "Rarest Finds" community spotlight) and
  `routes/profile.py::get_profile` (`stats.unique_makes`/`unique_models`) both independently
  recomputed rarity/diversity from raw records with no vehicle_type filter — a seeded diecast
  topped the live Rarest Finds spotlight and inflated the Profile "Unique Makes/Models" tiles
  before these two got the same diecast exclusion.
- Diecast scans appear in the Community feed/Map exactly like any other type, demarcated by
  the same type-icon/label pattern every type already gets.
- New `backend/tests/test_diecast_vehicle_type.py` (32 tests): synonym normalization,
  `compute_rarity` short-circuit, `evaluate_badges` inclusion/exclusion boundaries, `compute_xp`
  make-bonus exclusion, badge catalogue shape, and a live-server check that
  `/api/community/rarest` excludes Diecast.
- Verified: full new test file + `test_vehicle_types.py` pass (36/36); live-reloaded dev
  backend confirmed `/api/badges` (167 total, `type_diecast_1` present) and
  `/api/community/rarest`; manual browser check on a seeded diecast record — Garage Types
  explorer shows "Diecast" with the ToyBrick icon and "2/16 types caught", no rarity-tier
  badge rendered on the diecast card, Profile "Unique Makes/Models" excluded it while
  "Total Scans" and "Types Collected" included it, Community feed showed it with no "Rarest"
  spotlight pill. Seeded test data removed afterward (real vehicle deleted via the normal
  delete-vehicle flow; throwaway test accounts cleaned up).

## Paddle SANDBOX → LIVE migration (2026-07-26) — Part 1 done
- Frontend price IDs moved from hardcoded tiers.js into env (REACT_APP_PADDLE_*_PRICE_ID) + fail-loud config, so preview=sandbox / prod=live switch needs no code edit.
- Created LIVE catalog via live API (script /app/scripts/paddle_go_live.py, reads key from .env, no secrets committed): 2 products + 4 prices mirroring sandbox ($5.99/$59.90 Pro, $9.99/$99.90 Supporter, USD, tax account_setting). Live IDs: pro prod pro_01kydvnjm0..., supp prod pro_01kydvnjqre..., prices pri_01kydvnjvw../yz06../k12f../k3gq...
- Created LIVE webhook destination → https://pixelgarage.net/api/webhook/paddle with the 4 handled events (transaction.completed, subscription.canceled, adjustment.created, adjustment.updated); live signing secret written to backend/.env.
- Switched env to live: backend PADDLE_ENV=production (base derives to api.paddle.com), live API key + webhook secret; frontend REACT_APP_PADDLE_ENV=production + live client token. (No Paddle.Environment.set to remove — init is env-driven.)
- Retain: store paddle_customer_id from subscription webhook, expose in /auth/me, pass pwCustomer:{id} to initializePaddle via setPaddleCustomer() wired in AuthContext.
- Webhook IP allowlist (core/paddle_ips.py): fetch {base}/ips (cached 6h), enforce in /webhook/paddle after signature (PADDLE_ENFORCE_IP_ALLOWLIST, default true, fail-open if list unreachable). Uses core.ratelimit.client_ip.
- Verified: live auth 200; live-secret signature verify/reject OK; IP allowlist (live IP allowed, random/localhost blocked); PricePreview renders LIVE prices on preview ($6.41/$10.69 inc tax). Checkout overlay needs approved domain (expected to not load until pixelgarage.net approved).

## Paddle live — Part 2/3 (verification readiness) (2026-07-26)
- FIX Terms §6: rewritten for auto-renewing monthly/yearly subscriptions + cancel-anytime (Paddle portal) + 30-day money-back; links to /refund.
- NEW /refund page (RefundPage.jsx) — Refund & Cancellation Policy (30-day money-back guarantee + 14-day statutory withdrawal note + how refunds issue). Route added; footer "Refunds" link (footer-refund-link) added in Layout.
- ManageMembership.jsx rewritten: removed legacy one-time/PWYW checkout + amount input + prepaid renewal toggle. Now shows plan status (Admin/Supporter/Pro/Free), "Change plan"→/subscribe, and "Manage / cancel subscription" (membership-manage-btn) opening the Paddle customer portal (only when paddle_customer_id exists).
- NEW backend POST /api/payments/portal → creates Paddle customer-portal session (POST /customers/{id}/portal-sessions), returns data.urls.general.overview. 404 if no paddle_customer_id; 502 on Paddle error. Verified: 404 (no customer), 502 wiring to LIVE Paddle (bogus id).
- Verified: /refund + Terms §6 render; Settings membership shows status + manage/cancel + change-plan; footer Refunds link on app pages.
- Audit result: Ready = HTTPS site + Terms/Privacy/Refund pages linked, PixelGarage LLC named, contact <=2 clicks, product desc + live pricing (auto-matches live catalog). Pending USER dashboard actions: submit pixelgarage.net under Checkout>Website approval; set Default Payment Link on approved domain; complete business/KYC verification; then deploy + one real live purchase + cancel/refund test.

## Security & privacy audit remediation (2026-07-26)
- SEC-001 (HIGH, FIXED): subscription webhook now derives the granted tier SOLELY from the paid price id (PADDLE_PRICE_TO_TIER); client-supplied custom_data.tier is IGNORED. Prevents paying the Pro price but claiming Supporter. services/payments.py process_subscription_transaction. Verified: Pro price->Pro even when client says supporter; Supporter price->Supporter; unknown price->no grant.
- Webhook replay hardening: _verify_paddle_signature now rejects deliveries whose ts is >5 min old. Verified fresh accepted / stale rejected.
- Retired legacy one-time /payments/checkout -> now 410 Gone (was unused dead code; only referenced by unrouted ProPage.jsx). Removes a live one-time-charge surface + the unthrottled Paddle-transaction-creation concern.
- PII log scrub: Paddle error responses no longer logged raw (may contain email); log status + parsed error.code only (_paddle_error_code).
- CORS: added https://pixelgarage.net + www to CORS_ORIGINS, removed http://localhost:3000. Verified app echoes specific allowed origin with allow-credentials and rejects unknown origins (the `*` seen via preview URL is the ingress, not the app).
- Audit PASS items (no change needed): payment endpoints all auth'd + user-scoped (no IDOR); no secrets in frontend bundle/responses (client uses only REACT_APP_PADDLE_CLIENT_TOKEN + price IDs); SSRF-hardened image fetch; HttpOnly/Secure/SameSite sessions + double-submit CSRF + HSTS/CSP; Paddle is MoR so no card data touches our servers.
- Accepted as-is (defense-in-depth, signature is primary): Paddle IP allowlist fails open if /ips unreachable.
- Open low-priority follow-ups (not confirmed issues): full NoSQL-injection trace on non-payment routes; deeper admin BFLA review.

## Security follow-ups: NoSQL sweep, admin BFLA, auto-block (2026-07-26)
- NoSQL injection sweep (non-payment routes): NO vulnerabilities found, no changes needed. Verified pattern across garage/community/trips/events/notifications/social/admin/auth: Pydantic scalar-typed inputs (no Any/dict request fields reach queries), all sort fields allowlisted via dict lookups (_SORTS/_FEED_SORTS/_ROUTE_SORTS), all user regex re.escape()'d, CSV inputs split into string lists for $in, and every user-data query scoped by user_id/ownership.
- Admin object-level authorization (BFLA) review: SOLID, no changes. Every /admin/* endpoint gated by Depends(require_admin) (403 for non-admins); founder/bootstrap account cannot be revoked/locked/deleted; admin cannot delete self; grant-pro extends (never shortens) paid access.
- ENABLED auto IP-block: security_settings.auto_block_enabled=True (threshold 10 failed logins / 15 min from one IP -> 24h temp block). Wired in auth.py login path via maybe_auto_block after each failed login. Verified: 9 failures no block, 10th triggers block, is_ip_blocked True; admins can unblock in Security tab. Runtime-read (no restart needed).

## FIX: Pro->Supporter upgrade double-billing (2026-07-26)
- Root cause: upgrading opened a NEW Paddle checkout -> a SECOND active subscription (double billing), orphaning the old one.
- Fix: existing active subscribers now change plan IN-PLACE. New backend POST /api/payments/change-plan validates target price is a known catalog price, requires user.paddle_subscription_id + subscription_status=="active", then PATCH /subscriptions/{id} with items=[new price] + proration_billing_mode=prorated_immediately + on_payment_failure=prevent_change. Entitlement still updated server-side by the resulting transaction.completed webhook (tier derived from paid price). Friendly errors for canceled/locked subs.
- Exposed paddle_subscription_id + subscription_status in /auth/me (public_user). SubscribePage.subscribe() branches: active subscriber -> change-plan (then /welcome); otherwise new checkout. Non-subscribers (incl. admin-granted Pro without a Paddle sub) still use fresh checkout.
- Verified: unknown price->400, no-active-sub->409, active+bogus sub-> reaches Paddle->friendly 502; frontend compiles.
- ACTION NEEDED: live API key currently lacks subscription scope (GET /subscriptions -> 403). Add subscription.write (+ subscription.read) to the live key for the in-place change to work in production.

## Upgrade preview + Supporter->Pro downgrade (2026-07-26)
- Live key subscription scope confirmed active (GET /subscriptions 200).
- Upgrade preview: new POST /api/payments/change-plan/preview -> PATCH /subscriptions/{id}/preview; returns net amount due now (update_summary.result: action/amount_minor/currency). Frontend shows a confirm dialog ("You'll be charged {amount} now, prorated...") before applying the in-place change. Currency formatted via Intl using the currency's own decimal rules (no hardcoded divisor).
- Downgrade Supporter->Pro: change-plan now picks proration_billing_mode by direction — upgrade/lateral = prorated_immediately; downgrade (supporter->pro) = do_not_bill (no immediate credit; plan switches at next renewal, user keeps Supporter until supporter_until lapses; next renewal's transaction.completed at the Pro price flips the tier). Downgrade uses the Pro price matching the user's stored subscription_interval.
- Captured subscription_interval (month/year) from webhook price billing_cycle; exposed subscription_interval + paddle_subscription_id + subscription_status in /auth/me.
- UI: SubscribePage Supporter panel has "Switch to Pro at next renewal" (downgrade-to-pro-btn) with a scheduled-change confirm; Settings Supporter card gained a "Change plan" link to /subscribe. Confirmations use ConfirmContext.
- Verified: preview/apply guards (400 unknown price, 409 no active sub), upgrade & downgrade both reach Paddle with correct mode (bad_request on bogus sub confirms subscription scope active); Supporter downgrade UI renders. Real proration/amount is testable with a live subscription.

## Scalability fixes: offload CPU-bound work off the event loop (2026-07-26)
- #1 bcrypt: auth.py hash_password/verify_password are now async, offloading bcrypt to asyncio.to_thread (kept _hash_password_sync/_verify_password_sync). Updated all 6 call sites in routes/auth.py + routes/profile.py to await. Verified: bcrypt round-trip correct (right pw True, wrong/garbage False); no un-awaited call sites remain. No change to hashing algorithm/cost — behavior identical, just non-blocking.
- #2 PIL image processing offloaded via asyncio.to_thread in the hot paths: routes/scan.py (validate_image, downscale_for_llm, blur_plate_regions) and services/ai.py (get_pg_logo_b64, finalize_sprite, downscale_for_llm in generate_vehicle_blurb). Low-frequency validate_image in events/profile left inline (lightweight format verify).
- Both verified via compile + backend health + auth round-trip. Feed enrichment already batched (no N+1); rate limits already Mongo-backed (multi-worker safe).

## Redis caching wired (2026-07-26)
- REDIS_URL set in backend/.env as rediss:// (Upstash, TLS). cache.py now uses shared Redis (verified: 2nd cached() call served from Redis, key present, factory ran once). Falls back to in-process if Redis unreachable.
- IMPORTANT (per Emergent support): preview .env does NOT auto-carry to production. All prod env vars (REDIS_URL, PADDLE_* live keys/secret/price IDs, REACT_APP_PADDLE_*, CORS_ORIGINS, MONGO_URL, DB_NAME, etc.) must be set SEPARATELY in the Emergent deployment settings at deploy time.
- Production DB: Emergent preview uses a managed dev DB; production requires the user to provision their own MongoDB (Atlas recommended) and set MONGO_URL/DB_NAME in the deploy env. Data is isolated preview vs prod (preview users/entitlements won't exist in prod).

## 2026-07-25m — Dependency audit + security-event logging (current session)
- DEP AUDIT (report only, no risky pinned-core upgrades per env rules):
  * Backend pip-audit: 22 advisories in litellm 1.80.0 (proxy-server CVEs — app doesn't run litellm proxy; Emergent-pinned wheel), starlette 0.37.2 (8 — coupled to pinned FastAPI, needs coordinated bump), ecdsa 0.19.2 (1 — wontfix timing side-channel). None runtime-exploitable here.
  * Frontend yarn audit: 87 (58 high) — essentially all transitive react-scripts BUILD/dev deps, not shipped in prod bundle. Fix = migrate off CRA (deferred).
  * Recommendation: only a planned, tested FastAPI+starlette bump is worth doing later; left deps as-is.
- SECURITY-EVENT LOGGING (new): core/security_log.py log_security_event() → Python 'security' logger + best-effort db.security_events collection (TTL 90d, index on event). Instrumented: login_failed + login_lockout (scope ip/account) in routes/auth.login; security_revoke_all in not_me_confirm; password_changed in profile.change_password. Never raises into the request path.
- server.py startup creates security_events indexes (event, created_at TTL 90d).
- Verified: failed login writes a login_failed doc with IP; TTL index present; backend healthy 200.

## 2026-07-25l — Record terms acceptance for Google sign-ups (current session)
- routes/auth.py google_session(): new Google account creation now also persists terms_accepted_at (UTC ISO) + terms_version "2026-07-25", closing the audit-trail gap so ALL account creation paths (email register + Google) record consent. Existing-account Google logins are unchanged (no re-consent). The register-mode UI already gates the Google button on the agreement checkbox.
- Verified: auth.py parses; backend healthy 200.

## 2026-07-25k — Terms/Privacy acceptance at sign-up + Pro checkout links (current session)
- Sign-up consent: AuthPage register mode now has a REQUIRED "I agree to the Terms of Service and Privacy Policy" checkbox (links open /terms + /privacy in new tab). Email submit is blocked client-side until checked; the "Continue with Google" button is disabled in register mode until checked (so all sign-up paths capture consent). data-testids: agree-terms-checkbox, agree-terms-label.
- Server-side: RegisterRequest.accepted_terms (bool); register() now REJECTS 400 if not accepted and RECORDS terms_accepted_at (UTC ISO) + terms_version "2026-07-25" on the user doc. AuthContext.register passes accepted_terms.
- Pro checkout: ProPage now shows a legal line under the upgrade button — "One-time purchase for 30 days of Pro (does not auto-renew). By continuing you agree to our Terms and Privacy Policy." with links. data-testid pro-legal-links.
- Verified: curl (register without accepted_terms → 400; with → 200 and terms_accepted_at/version persisted); screenshots (register checkbox blocks submit with error; Pro legal links present with correct text). Footer shows Privacy Policy · Terms.
- KNOWN GAP (minor): Google OAuth sign-ups don't yet persist terms_accepted_at server-side (only email registration does); the checkbox gate covers the UI but google-session could record it too if desired.

## 2026-07-25j — Terms of Service page (current session)
- Created frontend/src/pages/TermsPage.jsx (16 sections): eligibility (13+), accounts, acceptable use, Your Content + license, sprites/recognition IP disclaimer (matches footer fan-art disclaimer), Pro/Supporter payments (accurately: ONE-TIME $5.99 charge granting 30 days, NOT auto-renewing; Stripe; non-refundable except as required by law), advertising, privacy cross-link, third parties, termination, disclaimers (AS-IS), limitation of liability, indemnification, GOVERNING LAW = Commonwealth of Pennsylvania, USA (venue in PA courts), changes, contact info@pixelgarage.net.
- Wired route /terms in App.js; added "Terms" link to site footer (Layout.jsx, data-testid footer-terms-link) alongside the Privacy Policy link.
- Legal entity confirmed by user as "PixelGarage"; jurisdiction = Pennsylvania, USA.
- Verified: /terms renders (16 sections, mentions Pennsylvania, Privacy cross-link works); frontend compiled.
- NOTE: template accurate to implementation — recommend a legal review before production.

## 2026-07-25i — Comprehensive Privacy Policy (current session)
- Rewrote frontend/src/pages/PrivacyPage.jsx (route /privacy already existed and is linked from email footers + the cookie-consent banner) into a full, app-accurate policy: data collected (account, scans w/ plate-blur, location w/ ~500m fuzz + home-area hidden by default, content, technical/security incl. device cookie, payments), how it's used, sharing/visibility, sub-processors (Gemini, OpenAI moderation, Stripe, Resend, Google AdSense, object storage/DB, ipwho.is), advertising & cookies (AdSense opt-out links), retention (guest auto-prune ~24h; storage image persistence note), user rights (GDPR/CCPA, no data sale, opt-outs), security, children (<13), international transfer, changes, contact (info@pixelgarage.net). Effective date July 25, 2026.
- Added a "Privacy Policy" link to the site-wide footer (components/Layout.jsx, data-testid footer-privacy-link) for AdSense discoverability.
- Verified: /privacy renders (12 sections, on-brand); frontend compiled.
- NOTE: this is a solid template accurate to the implementation — recommend a legal review + confirming the legal entity name & governing-law jurisdiction before production.

## 2026-07-25h — SSRF hardening of remote image fetch (current session)
- services/storage.py: replaced the check-then-fetch remote image loader with fetch_remote_image_sync()/fetch_remote_image() that (1) only fetch http(s) hosts resolving EXCLUSIVELY to public IPs (_resolve_public_ip, incl. IPv4-mapped IPv6 unwrap), (2) PIN the connection to the vetted resolved IP via urllib3 HTTP(S)ConnectionPool → defeats DNS rebinding (no second lookup), (3) disable redirects (redirect=False) → can't be bounced to an internal host, (4) still verify TLS cert+hostname (server_hostname/assert_hostname + certifi). Both call sites now use it: storage.load_bytes_mime_sync and routes/garage.py vehicle_blurb (was raw httpx). _is_safe_remote_url kept as a back-compat boolean guard.
- Verified (direct): public https image → 200 image/png; localhost/127.0.0.1/10.0.0.5/169.254.169.254(metadata)/mongo:27017 → None; httpbin redirect-to internal → None (redirects off). Backend healthy.
- Context (analysis answered this session): storage objects are public-by-exact-URL (unauth /api/media proxy) but NON-enumerable — no list op anywhere, UUID paths, proxy rejects non-'pixelgarage/' prefixes and '..'. No user endpoint accepts an arbitrary fetch URL (avatar refs restricted, event covers rendered client-side, original_image server-set), so SSRF was already not user-reachable; this closes the theoretical redirect/rebinding gaps as defense-in-depth.

## 2026-07-25 (g) — Social links/icons
- Added app social accounts as monochrome brand icons (react-icons Simple Icons) that tint brand-orange on hover, open in a new tab (mobile opens native app when installed).
- Config-driven: frontend/src/lib/social.js (single source) → SocialLinks component (data-testid social-links; per-icon social-{name}). Accounts: Discord (reused src/lib/discord.js URL), Instagram (instagram.com/pixelgarage_app), Reddit (reddit.com/user/pixelgarage_app), Bluesky (bsky.app/profile/pixelgarage.bsky.social — corrected user typo "blsky"→"bsky", please confirm handle).
- Placement: site-wide footer (components/Layout.jsx) + every email footer ("Follow along:" text links in services/email.py _shell, since icons don't render reliably in email clients). NOTE: per user, the Home-screen social row was REMOVED (footer only on web).
- Added dependency: react-icons@5.7.0. Compiles clean; email footer render verified (Discord/Instagram/Reddit/Bluesky present).

## 2026-07-25g — Signing-secret hardening + per-account login throttle (current session)
- SIGNING SECRET (auth-token hardening): added dedicated SECRET_KEY to backend/.env and a fail-fast core.config.SIGNING_SECRET (= SECRET_KEY or RESEND_API_KEY; raises RuntimeError if neither set). Removed the hardcoded guessable fallbacks ('pixelgarage-signing' in auth.py, 'pixelgarage' in services/email.py) — a misconfigured deploy can no longer sign device cookies / 'that wasn't me' action tokens / unsubscribe tokens with a predictable value. Both auth.py._SIGN_SECRET and email.py._UNSUB_SECRET now use SIGNING_SECRET. NOTE: this rotates the signing key, so pre-existing device cookies + unsub links from before this change are invalidated (harmless; at most a one-time new-device alert on next login).
- PER-ACCOUNT LOGIN THROTTLE: login() now enforces a per-email lock ACROSS all IPs (ACCOUNT_MAX_FAILED=50 / ACCOUNT_LOCKOUT_MIN=15, configurable) in addition to the existing per-(ip,email) lock (5/15min). Blunts distributed/botnet brute force against a single account. Threshold kept high + window short to keep the victim-DoS surface small. Failed logins increment BOTH keys; a successful login clears BOTH (login_attempts identifier 'acct:<email>').
- Verified via curl: backend fail-fast intact + healthy 200; unsub/action token sign+verify roundtrip with new SECRET_KEY; seeded acct count=50 → login 429 (account lock) while a different account → 401 (unaffected); wrong pw increments both keys; correct pw → 200 + session cookie and both attempt keys cleared. Throwaway test data cleaned.
- Context: answered the user's rate-limit/JWT review — app uses opaque hashed session cookies (no JWT; alg-confusion/none N/A). These two changes close the only real items flagged (guessable-fallback signing secret; no distributed-brute-force throttle).

## 2026-07-25 (f) — Privacy Center + Profile Visibility
- PRIVACY CENTER: new Settings "Privacy" section (data-testid settings-section-privacy) grouping Profile visibility, "Show home area on public profile", and "Default location accuracy" (moved out of the Location card; the old "Data & Privacy" header renamed to "Your Data").
- PROFILE VISIBILITY (public/private): SettingsUpdate.profileVisibility Literal[public,private]. public_profile (GET /users/{id}/public): when private and viewer is not the owner and not an admin, returns only {user_id,name,picture,is_private:true}; otherwise full payload + is_private:false + profile_visibility. Owner & admins always see full. Scope = profile page only (content still shows in feed/leaderboard/spotlight). PublicProfilePage renders a minimal "This profile is private" card (data-testid public-profile-private) for restricted viewers.
- VERIFIED: backend curl + pytest (anon private->minimal no bio/badges; owner->full; admin bypass via user_is_admin; public->full) + testing agent iter119 (backend 6/6, frontend 6/6, all scenarios, no bugs, retest_needed=false; tests at backend/tests/test_privacy.py). Cleaned up duplicate viewer_id.

## 2026-07-25f — IDOR tidy-up on payments status (current session)
- GET /api/payments/status/{session_id} now verifies the session belongs to the caller (find_one payment_transactions {session_id, user_id}) and returns 404 otherwise, BEFORE any Stripe call. Defense-in-depth: crediting was already server-authoritative (bound to txn.user_id, server-defined amounts, idempotent), so this was not exploitable — the check just stops polling arbitrary session ids. routes/payments.py.
- Context: full IDOR/RLS review (this session) confirmed all object-addressed endpoints scope by {id, user_id} (or explicit creator/admin checks) and return 404 on mismatch; MongoDB has no native RLS so isolation is app-enforced (correct for Mongo), backstopped by the demo_readonly default-deny write middleware + CSRF. No other gaps found.
- Verified: curl (authed poll of bogus session → 404 'Checkout session not found'; unauth → 401; backend healthy 200).

## 2026-07-25 (e) — Home area on public profile is now opt-in
- Public profile (GET /users/{id}/public) now shows the home-area NAME only when preferences.showHomeOnProfile is true. Privacy by default: DEFAULT OFF (previously the name always showed if set). Coordinates were never exposed and still aren't.
- SettingsUpdate gained showHomeOnProfile (bool); persists via PUT /settings preferences merge.
- Settings → Data & Privacy: new "Show home area on public profile" toggle (data-testid setting-show-home; non-guests only), optimistic with rollback on failure.
- VERIFIED via curl: default → home_location null; toggle true → {name:'Portland'} with no lat/lng. Frontend compiles (Switch pattern matching existing notif/emailDigest toggles).
- NOTE: existing users who previously had a home area visible will have it hidden until they enable the toggle (intended privacy-by-default).

## 2026-07-25e — Password strength meter + weak-password blocking (current session)
- SERVER GATE (authoritative): new core/passwords.py check_password()/enforce_password_strength() blocks min<8, common/breached list, all-same-char, simple sequences, and passwords containing the user's email local-part/full email/display-name (NFKC+casefold comparison only — raw password still hashed untouched by bcrypt). Applied to POST /api/auth/register, /api/auth/reset-password, and /api/profile/change-password.
- register: strength check runs BEFORE the existence lookup (weak attempts never create a user; message is about the password so no enumeration leak). RegisterRequest.password min_length bumped 6→8 (models/schemas.py).
- reset-password: PEEKS the single-use token (find_one), runs the strength check, THEN atomically consumes — so a weak password does NOT burn the reset link (user can retry with the same email).
- change-password: strength check after current-password verify + 'must differ'.
- FRONTEND METER (UX only): new components/PasswordStrength.jsx (lightweight, no dependency) — 4-segment bar + label, mirrors server rules via exported passwordWeakReason(). Wired into AuthPage (register), ResetPasswordPage, and SettingsPage change-password; each also gates submit client-side for instant feedback. Colors: red/orange/yellow/green.
- Verified: curl (register: common/repetitive/sequence/email-substring → 400, strong → 200) + screenshot (meter weak-reason vs green 'Strong password') + testing agent iter122 backend 4/4 PASS incl. reset-token-not-burned + change-password gate; frontend meters render on reset + register.

## 2026-07-25 (d) — Email footer: Privacy + one-click Unsubscribe
- services/email.py _shell footer now always shows small Privacy ({APP_URL}/privacy), Unsubscribe, and pixelgarage.net links on EVERY email.
- Functional login-free unsubscribe: HMAC(email) token (verify_unsub_token / _unsub_token, secret = RESEND_API_KEY). Footer + List-Unsubscribe header link to GET /api/email/unsubscribe?token=... which sets preferences.emailDigest='off' and returns a small branded confirmation page (200 valid / 400 invalid). GET so no CSRF/middleware conflict.
- build_digest_html signature changed (manage_url → email) so it embeds the per-recipient unsubscribe link; digest.py + profile.py digest_preview callers updated; List-Unsubscribe headers now use the functional URL.
- VERIFIED via curl: footer contains Privacy + /api/email/unsubscribe links; token verifies + rejects tampering; valid link 200 sets emailDigest=off; invalid link 400. Backend-only change (no frontend); no regressions.

## 2026-07-25d — Enumeration hardening, new-device login alerts, reset-link rescue (current session)
- ENUMERATION HARDENING (register): POST /api/auth/register now ALWAYS returns the same generic {status:'verification_sent', email} whether the email is new or already exists — no more 409 leak. Existing accounts get a "you already have an account" email (send_account_exists_email) instead of a verification link; DuplicateKeyError race is caught and treated identically. Display-name moderation still runs up-front for everyone (not an enumeration signal). Login unchanged (already generic; the verify prompt only appears with a correct password). routes/auth.py register().
- LOGIN ALERTS (new device): on successful login/verify-email/google-session, maybe_alert_new_device() (services/security_alerts.py) recognises the device via a long-lived HMAC-signed 'pg_device' cookie (HttpOnly/Secure/SameSite=Lax, 365d). First-ever device is trusted silently; any later sign-in from an unrecognised device records a known_devices row, sets the cookie, and (background, fire-and-forget) emails a "New sign-in detected" alert (send_new_device_alert) with time, device (parsed UA), coarse location (keyless ipwho.is geo-IP), and IP. Fast path runs inline (low login latency); geo+email are backgrounded.
- "THAT WASN'T ME" (login-free): GET /api/auth/security/not-me?token= renders a NON-mutating confirmation page; POST consumes the single-use signed token (alert_tokens nonce), deletes ALL user_sessions + known_devices, and emails a password-reset link. Replay → "Already handled". Endpoint added to _GUEST_WRITE_ALLOW (authorised by the signed token, not session/CSRF). Signed tokens use auth.py issue_action_token/verify_action_token.
- SIGNING SECRET FIX: auth.py previously read RESEND_API_KEY from os.environ at import (before core.config's load_dotenv ran) and silently used the weak fallback constant. Now imports RESEND_API_KEY from core.config so device cookies + action tokens are signed with the real key consistently.
- RESET LINK RESCUE (frontend): AuthPage.jsx forgot-sent screen now has a "Didn't get it? Resend" button; tapping within a 60s cooldown shows "We already sent a link to {email} — check your inbox (it can take a minute)" (data-testid forgot-resend, forgot-again-msg). Safe — based on the user's own recent action, reveals nothing.
- New collections + indexes (server.py startup): known_devices (unique user_id+device_id, user_id), alert_tokens (nonce, user_id, TTL on expires_at_ts). Account-delete cascade (profile.py) now purges known_devices + alert_tokens.
- Verified: curl end-to-end (register no-409 identical body; not-me GET non-mutating, POST revokes sessions+devices, replay handled) + screenshot (resend cooldown note) + testing agent iter121 backend 9/9 PASS, no issues. Regressions (iter120 headers/throttle/unsubscribe, verified login) intact.

## 2026-07-25 (c) — Email logo header, Change password, Reply-To → dev@
- EMAIL BRANDING: services/email.py _shell header now embeds the PixelGarage logo (<img src={APP_URL}/logo-header.png>, publicly reachable) alongside the wordmark, so inbox messages are on-brand (alt/wordmark fallback if images blocked).
- CHANGE PASSWORD (via integration_expert/OWASP): POST /profile/change-password (authenticated + CSRF; NOT in allow-list). Verifies current password, rejects google-only + same-as-current, sets new bcrypt hash + password_changed_at, then ROTATES the current device's session (delete all user_sessions → create_session + re-set cookies) so this browser stays logged in while all other devices are revoked. Settings → new "Account Security" section (data-testid settings-section-security) with a reveal form (cp-current/cp-new/cp-confirm), shown only for !isGuest && auth_provider==='email'.
- REPLY-TO: default outbound Reply-To changed from info@ to dev@pixelgarage.net (config REPLY_TO; backend/.env). Admin-forward emails still reply-to the submitter; forwarding destination stays info@pixelgarage.net.
- VERIFIED: backend curl (change-password wrong/same/valid/no-csrf-403; new-pass login 200 + old-pass 401; email header contains logo img + reachable URL) + testing agent iter118 (backend+frontend 100%, session rotation keeps current device logged in, guest gating hides the section, no bugs, retest_needed=false).
- DEPLOY NOTE: set REPLY_TO=dev@pixelgarage.net and APP_URL=https://pixelgarage.net in the production env (APP_URL makes the email logo resolve to the live site).

## 2026-07-25c — Security audit follow-ups: forgot-password throttle, security headers, unsubscribe confirm (current session)
- FORGOT-PASSWORD THROTTLE (P1): `POST /api/auth/forgot-password` now per-IP throttled (`enforce_forgot_password_rate` in core/ratelimit.py — FORGOT_PW_MAX_PER_IP=8 / 60min, collection `forgot_pw_rate_events` with TTL). Throttle applied BEFORE any DB lookup so response/timing is identical for existing vs unknown emails (no enumeration); still returns generic {ok:true}, 429 once the cap is hit. Added a 90s per-email cooldown in `_send_password_reset` (mirrors the verification-email cooldown) to stop bombing a single known address.
- SECURITY HEADERS (P3): new `security_headers` middleware in server.py sets on ALL responses (via setdefault, won't clobber Set-Cookie): X-Content-Type-Options nosniff, X-Frame-Options DENY, Referrer-Policy strict-origin-when-cross-origin, Strict-Transport-Security max-age=31536000; includeSubDomains, X-Permitted-Cross-Domain-Policies none, and a conservative CSP (default-src 'self'; script-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'). Crawler share pages fall back to <meta refresh> since inline script is blocked.
- UNSUBSCRIBE CONFIRM (P3): the emailed link no longer mutates on GET (email scanners/prefetchers can't auto-unsubscribe). `GET /api/email/unsubscribe` now renders a confirmation page with a "Yes, unsubscribe" button; `POST /api/email/unsubscribe` performs the mutation (preferences.emailDigest='off'). Both authorised by the signed HMAC token only (login-free) — endpoint added to `_GUEST_WRITE_ALLOW` so it bypasses demo_readonly/CSRF. Emails now send RFC 8058 headers (`List-Unsubscribe` + `List-Unsubscribe-Post: List-Unsubscribe=One-Click`) via new `unsub_headers()` in services/email.py (digest.py + profile.py digest-preview updated).
- Verified: curl end-to-end (headers present incl. on JSON; GET stays non-mutating, POST flips 'daily'→'off'; 429 at request 9) + testing agent iter120 backend 11/11 PASS, no issues. Regression: register hard-gate + unverified-login 403 unaffected.

## Subscription Pricing Page — Paddle recurring (2026-07-25c)
- 2-tier recurring subscription pricing page (`/subscribe`; `/pro` now REDIRECTS here via <Navigate replace>). Files: `frontend/src/pages/SubscribePage.jsx`, `WelcomePage.jsx`, `lib/paddle.js`, `config/tiers.js`; backend `routes/payments.py`, `services/payments.py`, `core/config.py`.
- Tiers: Pro + Supporter (highlight), each with month/year Paddle catalog price IDs (4 total, created via sandbox API; IDs in tiers.js + backend .env, and MATCH each other). Monthly/Yearly toggle.
- Prices are country-localized & tax-inclusive via `Paddle.PricePreview()` — displayed EXACTLY as Paddle's `formattedTotals.total` (no frontend currency math). `GET /api/payments/geo/country` reads only valid 2-letter edge headers, returns null → client omits country → Paddle auto-detects. Internal sentinel `OTHERS` never sent to Paddle.
- Checkout: `Paddle.Checkout.open` with `settings.displayMode:"overlay"` + `variant:"one-page"`, signed-in email prefilled (`customer.email`), `customData:{user_id,tier}`, success → `/welcome` (polls /auth/me up to 8× to reflect webhook grant).
- Entitlements granted SERVER-SIDE ONLY by verified webhook (`POST /api/webhook/paddle`, HMAC-SHA256 over `ts:rawbody`). `transaction.completed`→grant/renew (idempotent per txn id; tier from custom_data or PADDLE_PRICE_TO_TIER fallback for auto-renewals); `subscription.canceled`→stop renew (access kept until period end); `adjustment` refund/chargeback→auto-revoke.
- Emoji removed: "Most love ♥" badge → lucide <Heart> icon + "Most loved" (user: no emojis anywhere).
- Verified this session:
  * Backend signed-webhook fixtures: 17/17 (invalid-sig 401, pro/supporter grant, idempotent replay, cancel keeps access, refund+chargeback revoke).
  * Frontend render: localized prices ($6.35/mo Pro, $10.59/mo Supporter; $63.49/yr, $105.89/yr), toggle, redirect /pro→/subscribe, no emoji.
  * Signed-in overlay OPENS (3 Paddle iframes, email prefill wired). NOTE: headless automation hits Paddle's own checkout bug `Invalid language tag: en-US@posix` (from checkout-CmP3dF1s.js Number.toLocaleString) — an automation-locale artifact, NOT reproducible on real browsers. Real sandbox CARD completion left for MANUAL testing (user choice).
- PRODUCTION still needs: live Paddle API key/client token/webhook secret, approved live domain + Default Payment Link, deploy, and live checkout validation.
- Yearly savings badge: "Save N mo" pill on the Yearly toggle, computed dynamically from PricePreview raw totals ((monthly*12 - yearly)/monthly, avg across tiers, rounded); shows "Save 2 mo". Testid: yearly-savings-badge.
- FIX: /subscribe is now membership-aware (was showing subscribe options to active members). Supporter + admin → status-only panel (member-status-panel, no subscribe buttons: "You're a Supporter · active until {date}" / "All perks included"). Pro-only → "You're Pro · active until {date}" banner (pro-active-banner) + Pro tier shows "Current plan" disabled while Supporter stays subscribable as an upgrade. Guest/free unchanged (both tiers subscribable). Verified via screenshot for all 4 states.

## 2026-07-25 (b) — Password reset, welcome email, digest preview, Reply-To
- PASSWORD RESET (magic link, via integration_expert/OWASP): POST /auth/forgot-password (generic {ok:true}, no enumeration; only email-provider accounts with a password get a link) + POST /auth/reset-password (collection password_resets, hashed single-use 1h token, TTL; atomic consume via find_one_and_update; sets new bcrypt hash + email_verified=true; invalidates ALL sessions + clears lockout; no auto-login). Frontend: "Forgot password?" inline screen on AuthPage + new /reset-password?token= page (ResetPasswordPage, deep-link); AuthContext forgotPassword/resetPassword. Both routes added to CSRF/guest-write allow-list; password_resets indexes in server.py.
- WELCOME EMAIL: send_welcome_email (first-scan tips) fired after email verification succeeds and on new Google account creation (best-effort, asyncio.create_task).
- DIGEST PREVIEW: POST /profile/digest-preview (authenticated + CSRF) sends a sample digest to the user's email, returns {sent,email} (200 even on send failure). Settings "Send me a test digest now" button (send-test-digest) with success/error toast.
- REPLY-TO: services/email.send_email now defaults reply_to → info@pixelgarage.net (ADMIN_INBOX); admin-forward emails still reply-to the submitter.
- VERIFIED: backend curl (forgot generic; reset happy/single-use/expired; new-pass login 200 + old-pass 401; digest-preview auth+CSRF) + testing agent iter117 (backend 11/11, frontend 100%, no bugs, retest_needed=false; regression file backend/tests/test_iter117_password_reset.py).

## 2026-07-25 — Resend email: verification, admin forwarding, digests
Added Resend integration (services/email.py; RESEND_API_KEY/RESEND_FROM/ADMIN_INBOX/APP_URL in backend/.env; from=noreply@notifications.pixelgarage.net verified & delivering).
- (1) EMAIL VERIFICATION (hard gate + magic link, fixes SEC-001): register no longer creates a session — creates user email_verified=false and emails a 24h single-use link (token stored hashed in email_verifications, TTL). New endpoints /auth/verify-email (verifies + logs in) and /auth/resend-verification (generic 200, 90s throttle). Login rejects unverified email accounts with 403 {code:email_unverified} and auto-resends. Google logins are email_verified=true; when Google matches a pre-existing UNVERIFIED password account it takes ownership + wipes password_hash (no silent merge). Existing accounts grandfathered verified on startup. Frontend: AuthPage 'Check your inbox' pending screen + resend; new /verify-email page (deep-link); AuthContext register no longer setUser.
- (2) ADMIN FORWARDING: bug/DMCA/contact (support.py) and content reports (community.py) fire-and-forward to info@pixelgarage.net with reply-to = submitter.
- (3) EMAIL DIGESTS: opt-in Settings→Notifications control (preferences.emailDigest off|daily|weekly). New core/digest._email_digests scheduler (30-min loop) sends unread-notification summaries at 6pm local (weekly=Sunday), deduped per local day, with List-Unsubscribe + manage-prefs link.
- VERIFIED: backend curl (register→verification_sent no cookies; login unverified→403; token-injected verify→200+cookies; login after verify→200; Resend real send returns message id) + digest pipeline direct test + testing agent iter116 (backend 8/8, frontend 6/6, no bugs, retest_needed=false; regression file backend/tests/test_iter116_email_verify.py).
- DEPLOY NOTE: set RESEND_API_KEY/RESEND_FROM/ADMIN_INBOX and APP_URL=https://pixelgarage.net in the production deploy env. On deploy, session-hash migration (prev change) logs everyone out once.

## 2026-07-24 (d) — Security hardening (post-audit P3 items)
Addressed 4 items from the security audit (SEC-001 email-verification deferred by user). Auth changes routed through integration_expert first.
- (1) CSRF double-submit protection on all cookie-auth state-changing requests. auth.py issues a non-HttpOnly `csrf_token` cookie (Secure, SameSite=Lax, 7d) on login/register/google-session/demo via set_csrf_cookie(); frontend/src/lib/api.js axios request interceptor reads it and sends `X-CSRF-Token` on post/put/patch/delete. server.py demo_readonly middleware validates header==cookie (hmac.compare_digest) for non-allowlisted /api writes, but ONLY for cookie auth (Bearer requests exempt — not a CSRF vector). Returns 403 code=csrf_failed on mismatch. login/register/logout/google-session/demo/support/webhook are naturally exempt (in _GUEST_WRITE_ALLOW).
- (2) Session tokens hashed at rest: auth.py hash_token() = sha256 hex. create_session stores the hash; get_current_user + logout + demo_readonly middleware hash the incoming raw token before find_one/delete. clear_session_cookie clears both cookies. NOTE: existing plaintext sessions are invalidated on deploy — users re-login once (expected, per playbook).
- (3) Public support endpoints (bug/dmca/contact) now rate-limited: core/ratelimit.py enforce_support_rate() = 10/hr per IP, backed by support_rate_events (TTL index in server.py startup). Fires 429 at the 11th request.
- (4) SSRF guard: garage.py vehicle_blurb now checks services.storage._is_safe_remote_url() before httpx.get on a stored http image URL (was the one un-guarded fetch flagged by the audit).
- Also: added /api/webhook/stripe to _GUEST_WRITE_ALLOW so the signature-verified Stripe webhook isn't blocked by the guest-write default-deny (it was previously blocked; payments relied on status polling).
- VERIFIED: backend curl (register sets both cookies; write w/o X-CSRF-Token -> 403 csrf_failed; with -> 200; wrong -> 403; guest no-cookie -> 403 demo_readonly; session stored as 64-char sha256 hex; support rate-limit 429 at #11) + testing agent iter115 (8/8 frontend flows + backend regression PASS, CSRF transparent for real UI writes, guest writes blocked, logout/re-login cycle OK, retest_needed=false).
- DEPLOY NOTE: reaches pixelgarage.net only after redeploy; on deploy all users are logged out once (session-hash migration).

## 2026-07-24 (c) — Guest empty-state fixes (Garage + Map)
- (1) Garage "blank cards" for guests: personal endpoints (/garage, /garage/type-counts, /routes, /routes/count) correctly 401 for anon, but the frontend handle401 swallowed the error leaving loading state null -> infinite skeletons. Fixed: GaragePage loadCounts catch now sets grandTotal/total/counts to empty on any error; load() catch always setItems([]). This lets the already-built guest EmptyState CTA render. Vehicles tab -> garage-empty ("Your garage starts here" + garage-guest-signup 'Create free account' + garage-scan-cta 'Try the demo scan'). Types tab -> greyed checklist (fine).
- (2) RoutesGrid: catch now always setItems([]) on 401/error; added guest branch rendering EmptyState variant='locked' (routes-empty "Your routes start here") with routes-guest-signup 'Create free account' -> promptSignup.
- (3) Map empty-state floating over sticky filter bar: the z-[400] map-empty overlay escaped the map wrapper's stacking context and painted over the z-30 map-sticky-controls. Fixed by adding Tailwind 'isolate' to the map wrapper (MapPage.jsx ~L536) so the overlay stays trapped below the sticky bar.
- VERIFIED testing agent iter114: 6/6 guest flows PASS (Vehicles/Routes/Types empty CTAs, both signup prompts open, Map sticky bar painted above empty overlay via elementFromPoint at multiple points incl. after scroll). Founder logged-in regression NOT executed (password intentionally not stored); logged-in path is the same code receiving 200 data.

## 2026-07-24 (b) — Guest-flow fixes + Pro price
- (1) Removed Demo-mode button/language from AuthPage; added "Back to browsing" link + ?mode=register support.
- (2) Fixed guest "Track a route" opening /login behind a drawer: root cause was leftover login-wall code — SignupPromptContext.goSignup (was logout+redirect) now closes the modal then navigates to /login?mode=register; and the stale handle401 setUser(false)+navigate('/login') pattern was removed from FeedPage/MapPage/GaragePage/ProfilePage/RoutesGrid/RouteDetailContent (anon 401 now shows empty, no redirect). SettingsPage delete -> logout()+/home. AuthCallback no longer setUser(false). (Note: setUser(false) is now an invalid state under the anon model — all removed.)
- (3) Fixed demo scan for anon: routes/scan.py /demo/recognize now uses optional_user (was current_user -> 401).
- (4) Pro price $3.99 -> $5.99 (core/config PRO_PACKAGES source of truth; ProPage + ManageMembership display).
- (5) Guest Pro presentation: relabeled 'Go Pro' -> 'Pro perks' for guests (header pill + account menu); ProPage guest upgrade nudges signup (promptSignup) instead of a blocked Stripe checkout; guest CTA copy 'Create a free account to go Pro'.
- (6) Landing: HomeBanner shows a guest value line + 'Create your free garage' CTA (home-guest-signup -> /login?mode=register).
- Polish: guest /profile shows a signup-nudge empty state instead of a network-error card.
- VERIFIED testing agent iter113: backend 5/5 (anon demo-recognize 200, anon react 403, PRO_PACKAGES==5.99, real-user Stripe checkout amount 5.99 server-side, account cleanup), frontend 7/7. No bugs; retest_needed false. (Console /auth/me 401 noise already eliminated by the earlier /auth/session change — no code calls /auth/me anymore.)

## 2026-07-24 — UTC audit follow-ups (admin dates, dawn quest, quest copy) — self-tested
- Admin report dates (`AdminPage.jsx` last_reported + reason history) now render via `toLocaleDateString()` (were raw UTC slices).
- Dawn daily quest fixed (option b): routes now capture `driven_local_hour` (new "Time started" input in `RouteSaveDialog`, defaults to now); `RouteCreate` schema + `trips.py` store it; `services/quests.py` `route_dawn` uses it (fallback to parsing driven_at/created_at for old routes). Previously impossible to complete because driven_at was stored as noon-UTC. Verified: hour 7/0 qualify, 14 doesn't. `driven_at` left as noon-UTC so the weekend quest is unaffected.
- `DailyQuests.jsx` helper copy: "before midnight (UTC)" → "before midnight" (day is now local).
- Remaining UTC that is INTENTIONAL (documented, not changed): weekly leaderboards/challenges/digest use ISO-week UTC (global fairness); scans_this_month + admin analytics buckets use UTC (minor); recurring-event occ_date is an internal key.

- **Streak reminder fix (A)**: the "streak at risk" nudge trigger (`routes/quests.py`) now uses the user's LOCAL hour (`local_hour(user)` in `services/quests.py`) instead of UTC — consistent with the local-day reset.
- **Timezone in Profile (B)**: `POST /api/profile/timezone` gained `manual`/`reset` flags — a manual choice is never overwritten by browser auto-detect; `reset` returns to auto. `public_user`/`/auth/me` expose `timezone` + `timezone_manual`. `AuthContext.syncTimezone` skips when `timezone_manual`. New Settings row (`setting-timezone` select + `setting-timezone-auto` reset button).
- **Local Event Times (C)**: events store `event_tz` auto-detected from map coords via `timezonefinder` (added to requirements.txt) on create/update. `eventUtils` (`eventTime`/`eventDateBadge`/`eventWhenLong`) now format in the event's tz and show a zone label only when it differs from the viewer; `eventViewerEquiv` shows "... your time" on the event detail. Wired into EventCard, EventDetail, MapPage. Existing events (no event_tz) fall back to viewer-local.
- Incident: a parallel-edit corrupted the tail of `events.py` (duplicated toggle_interested) and dropped the `_event_tz` def — both fixed and re-verified.

## 2026-07-24 — UTC → local time (4 changes) — testing agent verified (iteration 108, backend 11/11, frontend 100%)
- Context: app already displayed local time everywhere via toLocaleString (backend stores UTC). Fixed the remaining UTC spots.
- #1 `RouteSaveDialog` "driven on" default → local YYYY-MM-DD (was UTC date).
- #2 `SettingsPage` data-export filename → local date.
- #3 `AdminPage` support/bug/DMCA row timestamps → `new Date(x).toLocaleString()` (local).
- #4 Daily quests & streaks now reset on the USER'S LOCAL DAY:
  - New validated `POST /api/profile/timezone` (zoneinfo, guests no-op / demo-readonly 403).
  - `services/quests.py` `_today_for(user)` computes local date from stored IANA `timezone` (fallback UTC); `ensure_today` uses it.
  - `public_user()` + `/auth/me` now return `timezone`.
  - `AuthContext` auto-detects browser tz and syncs once when it differs.
  - `StreakRiskBanner` uses local `getHours()` and dropped "(UTC)" copy.
- Event check-ins confirmed already timezone-correct (absolute-instant comparison) — unchanged.
- Verified: tz stored/echoed, invalid tz→400, quests/today date follows local zone (Kiritimati +14 rolled to next day vs UTC), reroll + generation regression clean.
- Note: one-time harmless quest regeneration possible the first day a user's tz shifts their "today" vs the old UTC day.

## 2026-07-24 — Security audit fix: event URL validation (SEC-001) — agent-tested (API)
- Audit verdict: CONDITIONAL PASS. Core auth/authz/payments/data-exposure sound; one MEDIUM found.
- **SEC-001 (stored/reflected malicious link)**: event `url` was stored & rendered as a clickable `<a href>` with no scheme check (`javascript:`/`data:`/etc. possible). Fixed:
  - `backend/models/schemas.py`: new `_validate_web_url` field validator on `EventCreate.url` + `EventUpdate.url` — allows only http(s), prepends `https://` for scheme-less input, rejects opaque/dangerous schemes (→ 422).
  - `frontend/src/components/EventDetail.jsx`: render guard `/^https?:\/\//i.test(ev.url)` before linking.
  - Verified via API: `javascript:alert(1)` → 422; `example.com/e` → 200 normalized to `https://example.com/e`.
- Deferred P3 hardening (not yet done): throttle anonymous support/DMCA/contact POSTs; remove dead ADMIN_EMAIL/ADMIN_PASSWORD from config/.env; SSRF guard on server-side image fetch (garage.py:388); ensure prod always sets explicit CORS_ORIGINS.

## 2026-07-24 — Pro Nudge + ad-code cleanup — agent-tested (iteration 107, 100% pass)
- **New** `frontend/src/components/ProNudge.jsx`: subtle dismissible "Remove ads — Go Pro" pill (data-testid `pro-nudge`, link `pro-nudge-link`→/pro, dismiss `pro-nudge-dismiss`). Shown ONLY for logged-in non-Pro users (`!!user && !user.is_guest && !user.is_pro`) — never guests or Pro. Mounted just above `<Outlet/>` in `Layout.jsx`. Dismissal writes timestamp to localStorage `pg-pro-nudge-dismissed`; snoozes 3 days then returns.
- **Deleted** now-unused `AdSlot.jsx` and `StickyAd.jsx` (grep-verified zero references).
- **AutoAds** script format tweaked: `id="adsbygoogle-init"` for dedup + `data-ad-client` attribute (Google-recommended; silences console warning).
- Ad frequency: per user decision, NO code-side page exclusions — ad load is tuned via the AdSense dashboard slider.
- Verified: nudge shows for non-Pro/hidden for Pro+guests, dismiss+snooze persists, AutoAds still 1 script for non-Pro/guest & 0 for Pro, no console errors.

## 2026-07-24 — Pro Nudge timing gate — agent-tested (API)
- `ProNudge.jsx`: added `MIN_SCANS = 3` gate — nudge now only shows for logged-in non-Pro users once `user.scans_used >= 3` (scans this month, from `/auth/me`). Feels earned, not pushy. Verified via API that scans_used flows to 3 and eligibility flips True; hidden below threshold. NOTE: `scans_used` = scans in the current month (resets monthly, by design).

## 2026-07-24 — AdSense Auto Ads migration — agent-tested (iteration 106, 100% pass)
- **New** `frontend/src/components/AutoAds.jsx`: global loader mounted once in `Layout.jsx`. Injects the AdSense Auto Ads script (`client=ca-pub-4129938210289885`, matches `REACT_APP_ADSENSE_CLIENT` + `public/ads.txt`) exactly once, gated on `user !== null && !user.is_pro`. Guests/logged-out (non-Pro) see ads; Pro users stay ad-free. Uses `id="adsbygoogle-init"` for dedup + `data-ad-client` (Google-recommended format).
- **Removed** all manual `<AdSlot>` placements from ScanPage, MapPage, PublicProfilePage, RouteDetailPage, EventDetailPage (FeedPage/GaragePage already done) and the global `<StickyAd>` from Layout. `AdSlot.jsx` + `StickyAd.jsx` files kept in repo but unreferenced (per user: leave in place).
- Verified: 1 script for non-Pro across /home /feed /map /scan /pro (no dup on nav); 0 script for Pro; no `ad-*`/`sticky-ad-slot` elements remain; 5 pages render clean.
- NOTE: Auto Ads still require enabling in the AdSense dashboard (Ads → By site → pixelgarage.net). Preview changes need redeploy to reach production. Ad FILL depends on AdSense approval/crawl — not verifiable in preview.

## 2026-07-24 — Unified content reporting + Admin Reports tab
- REPORTING: any logged-in non-owner can flag a vehicle (FeedCard back), route (RouteDetailContent) or event (EventDetail) via a reusable reason-picker ReportDialog (Spam/Inappropriate/Wrong info/Offensive/Other) -> POST /api/report {target_type,target_id,reason}. Own-content blocked (400); missing content 404; guests read-only (403). Dedupe: one report per reporter+item (upsert refreshes reason/resurfaces).
- ADMIN: old "Events" moderation tab REMOVED, replaced by unified "Reports" tab (AdminPage.jsx). GET /api/admin/reports returns items grouped by content (type, title/summary, owner, count, reasons, last_reported). Actions: View, Clear reports (POST /api/admin/reports/clear -> archives), Delete content (DELETE /garage|/routes|/events/{id} admin override + auto-clear, hold-to-confirm). require_admin -> 403 for non-admins. Legacy POST /api/events/{id}/report removed (404).
- data-testids: report-dialog, report-reason-{spam|inappropriate|wrong-info|offensive|other}; admin-reports-list, admin-report-{type}-{id}, admin-report-view/clear/delete-{id}.
- VERIFIED: testing-agent iteration_105 — 15/15 backend pytest PASS + frontend UI flows 100% (dialog opens/submits, own-content 400, non-admin 403 + /admin redirect, legacy route 404). No issues found.
- SEED: tester@pixelgarage.app vehicle recreated (id car_6dc0e6721e1d, cloned "2011 Boeing 747", public) so the user can test non-owner vehicle reporting; tester still owns route "Coastal Sunset Cruise" + event "Saturday Cars & Coffee".

## 2026-07-24 (cont.) — Pending-report badges
- ADMIN COUNTS: GET /api/admin/counts now returns `reports` (distinct open flagged content items) and includes it in `total` (admin.py).
- NAV MENU: the existing Admin nav badge + always-visible avatar dot (Layout.jsx, fed by /admin/counts total) now reflect pending reports automatically — admins see a count without opening the Reports tab.
- REPORTS TAB: AdminPage.jsx tab strip shows a per-tab count badge (data-testid admin-tab-badge-{id}); Reports tab shows its open-report count. Clearing/deleting a report refreshes counts + pokes the nav badge (pokeBadge).
- VERIFIED: aggregation returns distinct open groups; screenshot confirmed avatar red dot + "Admin 1" in the user menu + "Reports 1" tab badge. Test data cleaned up (no throwaway admin / test reports remain).

## 2026-07-24 (cont.) — Report history (reopen cleared reports)
- BACKEND: new POST /api/admin/reports/reopen (un-archives all reports for a target). GET /api/admin/reports?archived=true lists cleared reports.
- ADMIN UI: Reports tab now has an Open/Cleared toggle (data-testid admin-reports-filter-active / admin-reports-filter-archived). Cleared items show a "Reopen" button (data-testid admin-report-reopen-{id}) instead of "Clear reports"; Delete content still available. Reopen refreshes counts + nav badge.
- VERIFIED: curl (reopen moves cleared→open, counts reflect it) + screenshots of both Open and Cleared views. Test data cleaned up.

## 2026-07-24 (cont.) — Admin: grant Pro + delete user
- GRANT PRO: POST /api/admin/users/grant-pro — sets/extends pro_until by 30 days (extends from current expiry if the user already has active Pro, so paid subs are never shortened). No revoke action (auto-expires). Guests blocked (400). Admin UI: amber "Grant Pro" button (data-testid admin-grant-pro-{user_id}) on non-admin, non-guest user rows.
- DELETE USER: POST /api/admin/users/delete — permanently deletes the account AND all their content (vehicles, routes, events + reactions/reports targeting that content, event check-ins/interest/reports, notifications, sessions, follows, payments, scan events, push subs, and reports they filed). Founder/bootstrap and the acting admin's own account are protected (400). Admin UI: red "Delete" button (data-testid admin-delete-user-{user_id}), hold-to-confirm; hidden for founder + self.
- VERIFIED: curl — grant extends 30→60d across two grants; self-delete & founder-delete rejected (400); victim delete returns counts and DB confirms full cascade purge; grant isolation (granting A leaves B untouched). Screenshot confirmed buttons render with correct gating (self-row Delete hidden, founder row shows no destructive actions). Test accounts cleaned up.

## 2026-07-24 (cont.) — Admin: Pro expiry column
- _user_row now returns pro_until + supporter_until. Users list shows the Pro end-date next to the Pro badge ("until MMM D, YYYY", data-testid admin-pro-until-{user_id}); auto-Pro accounts show "(admin)"/"(supporter)" instead of a date.
- VERIFIED: screenshot — granted user shows "Pro · until Aug 22, 2026"; admins/founder show "(admin)". Test data cleaned up.

## 2026-07-24 (cont.) — Scalability pass (indexes for recent features)
- Added missing indexes exposed by the reporting + admin user-management features (all verified via explain → IXSCAN):
  - content_reports: report_dedupe (target_type,target_id,reporter_id UNIQUE), report_open (archived,created_at desc), report_target (target_id), report_reporter (reporter_id). Previously only _id → every report create/list/count/clear/reopen/cascade-delete was a full scan.
  - car_records/routes/events: single-field `id` index. find_one({id}) is used everywhere (report create, admin report summaries, detail pages); routes/events had no id index → full scans (the admin summary fires up to 500 id lookups per load).
  - user_sessions.user_id (sessions_user): lock/delete-user delete_many({user_id}) on a fast-growing collection.
  - reactions.user_id (reaction_user): delete-user/demo-cleanup remove a user's reactions by user_id — the (target_type,target_id,user_id) index couldn't serve it.
  - payment_transactions.user_id, event_checkins.user_id: delete-user cascade.
- NOTES (acceptable, not changed): admin_list_reports does one indexed id-lookup per grouped report (bounded to 500, admin-only, now O(log n)); admin small-collection count queries (dmca/contact/bug unread) are low-volume; user_sessions has no TTL (pre-existing — sessions rely on session_token checks, orphans cleaned on user delete).

## 2026-07-24 (cont.) — Session TTL (auto-expire old sessions)
- auth.create_session now also writes expires_at_ts (a BSON Date mirror of the ISO expires_at string). SESSION_DAYS=7 unchanged.
- server.py startup: backfills expires_at_ts on legacy sessions via $toDate pipeline, then creates a TTL index `sessions_ttl` on expires_at_ts with expireAfterSeconds=0 — MongoDB now auto-deletes sessions once expired (~60s TTL-monitor granularity). App-level lazy expiry in get_current_user() is unchanged and remains authoritative (per integration_expert playbook).
- VERIFIED: TTL index present ({expires_at_ts:1}, expireAfterSeconds 0); new session doc stores expires_at_ts as a real datetime 7d out; all 5 existing sessions backfilled (0 legacy missing the field). Auth flow untouched. Probe/test data cleaned up.

## 2026-07-24 (cont.) — Security audit of recent features + fixes
- Audit (recent additions: reporting, admin reports/user-mgmt, session TTL, indexes): CONDITIONAL PASS. Authorization/injection/data-exposure/session-TTL all sound (require_admin everywhere; target_type is a pydantic Literal so no NoSQL-op injection/KeyError; founder+self delete-guards; grant-pro server-derived + guest-blocked; TTL uses future date so active sessions safe; cookies HttpOnly/Secure/SameSite=lax).
- FIXED SEC-001 (MEDIUM, report-bombing): /report now explicitly rejects guests (403; middleware already blocked, now defense-in-depth) AND enforces a per-reporter throttle (max 30 reports/60min → 429). Dedupe already caps 1 report per (reporter,item).
- FIXED SEC-002 (LOW, dedupe race): create_report wraps the upsert in try/except DuplicateKeyError → treated as success (no 500 on concurrent first-time report against the unique index).
- VERIFIED via curl: normal report 200; guest 403; invalid target_type 422 (no 500); at-cap report 429. Test data cleaned up.
- NOT CHANGED (accepted P3): report `reason` (fixed picker, 500-char cap, admin-only + React-escaped) not run through moderate_user_text; /report existence signal (404/400/200) low-impact given random UUIDs; any admin can lock/delete another non-founder admin (all admins trusted).

## 2026-07-24 (cont.) — Code review of recent features + fixes
- Code review verdict: READY WITH FIXES (1 MEDIUM + 2 LOW; no High/Critical). All fixed:
  - MEDIUM (orphaned reports inflating admin badge): vehicle/route/event DELETE handlers (garage.py, trips.py, events.py) now also content_reports.delete_many({target_type,target_id}), so deleting flagged content via ANY path (owner, FeedCard admin-delete, detail admin-delete) clears its reports. Verified: report count 1→0 after owner delete.
  - LOW (stale tab badges): AdminPage now listens for the `admin:refresh-counts` event → loadCounts(), so DMCA/Messages/Bug tab badges refresh after read/archive/mark-all-read (previously only report handlers refreshed them).
  - LOW (dead code / missing validation): removed duplicate ReportClearRequest (plain str) in admin.py; clear/reopen now use the shared models.schemas.ReportClear (Literal target_type). Unused ReportClear import wired up.
- VERIFIED: frontend parses; backend healthy; delete-clears-reports curl test passes. Test data cleaned up.

## 2026-07-24 (cont.) — Removed scan limit for free users (Pro = ad removal only)
- BACKEND: routes/scan.py no longer enforces the free-tier monthly quota (removed the 402 "used all free scans" gate). scan_events are still recorded for stats/monthly counting. auth.py /auth/me now always returns scan_limit=null (unlimited for everyone). Removed now-unused imports (FREE_SCAN_LIMIT, user_is_pro, scans_this_month) from scan.py.
- FRONTEND messaging (Pro = ads off): ProPage perks drop "Unlimited scans" (now: Remove all ads / Support running costs / Priority for future sprite styles); subtitle "An ad-free garage and members-only perks."; success + active-state copy reference ads only. ManageMembership: free plan shows "· unlimited scans", upgrade blurb "Go ad-free and back the app with Pro", active perk "An ad-free garage." ScanPage's scan-count/nudge UI is now inert (gated on scan_limit!=null, always null).
- VERIFIED: /auth/me for a free (non-pro) user returns scan_limit=null, scans_used=0; backend healthy; ProPage screenshot shows ad-focused perks with no scan-limit copy. (Live AI scan not re-run — gate removal is a pure deletion + null-limit, confirmed via response.)

## 2026-07-24 (cont.) — Guest copy cleanup + rarity badge legibility + ad review
- GUEST COPY: guest accounts are created empty (no seeded vehicles), so "pre-loaded/sample garage" wording was inaccurate. Reworded DemoTour step 1 ("live, read-only demo … sign up to build your own garage"), AuthPage demo blurb ("Browse the live community feed, map & routes. Read-only preview."), and ProfilePage guest nudge ("read-only demo profile"). Code comments describing the demo sample sprite/photo left as-is (accurate, non-user-facing).
- RARITY BADGE LEGIBILITY: lib/rarity.js tiers now use solid fills + white text (slate/emerald/sky/violet/amber-600ish) instead of 15%-opacity tints with colored text; RarityBadge adds shadow-md + ring-1 ring-black/10. Reads clearly over busy scene/photo backgrounds (Gallery cards) and still looks good in content. Verified via screenshot (RARE chip on Boeing 747 scene).
- AD REVIEW: see finish summary. Key finding: all AdSlot usages pass slot="" (no REACT_APP_ADSENSE_SLOT), so manual <ins> units can't fill — needs real ad-unit IDs (or Auto Ads) before adding more placements.

## 2026-07-24 (cont.) — Expanded ad placements + sticky anchor ad
- New AdSlot placements (all hidden for Pro, all currently slot="" pending real ad-unit IDs):
  - Community page (FeedPage): ad-community after the CommunityPanel/leaderboards block (nudge).
  - Public profile (PublicProfilePage): ad-profile at page end.
  - Route detail (RouteDetailPage): ad-route-detail at page end (page variant only, not the mobile drawer).
  - Event detail (EventDetailPage): ad-event-detail at page end.
- STICKY ANCHOR AD: new components/StickyAd.jsx — dismissible fixed bottom bar (data-testid sticky-ad, close=sticky-ad-close, unit=sticky-ad-slot), sits above the mobile bottom nav (bottom-20) / bottom-3 on desktop, z-40. Hidden for Pro / when no ADSENSE client / once dismissed (sessionStorage pg-sticky-ad-dismissed). Mounted globally in Layout. Includes the "Remove ads — Go Pro" nudge.
- VERIFIED: all files compile; screenshot confirms community ad + sticky anchor render and the sticky ad dismisses (count 1→0) and stays gone for the session.
- PENDING: user will supply AdSense ad-unit slot IDs; then wire real slot ids (env-driven) into every AdSlot so units actually fill.

## 2026-07-24 (cont.) — Ad placement finalization
- SLIM STICKY AD: AdSlot gained a `slim` prop (fixed 50px horizontal banner, tighter padding, no min/max stretch). StickyAd now uses slim + label={false} and is repositioned to bottom-[calc(6rem+safe-area)] on mobile so it clears the raised Scan button / bottom nav (previously bottom-20 was partly hidden behind the nav); bottom-3 on desktop.
- DISCOVER DOUBLE-AD FIX: ad-feed-end (FeedPage) was rendered outside the feed-view div, so it showed on Discover alongside ad-community (two bottom ads). Moved ad-feed-end inside the feed-view div — Discover now shows a single bottom ad (ad-community).
- GARAGE ROUTES AD: added ad-garage-routes-end after the RoutesGrid (the vehicles grid already had mid+end ads; the Routes tab had none). Verified via screenshot on the Routes tab.
- Full ad slot inventory (all slot="" pending real IDs, all hidden for Pro): feed top/mid/end, ad-community, scan-bottom, garage mid/end, ad-garage-routes-end, map-bottom, ad-profile, ad-route-detail, ad-event-detail, sticky-ad-slot.

## 2026-07-24 (cont.) — Pre-publish security audit + fixes
- Audit verdict: CONDITIONAL PASS. Core model sound (require_admin on all admin routes, founder/self delete guards w/ normalized email, Stripe webhook sig + server pricing, IDOR/owner scoping, coord fuzzing, path-traversal/SSRF guards, report throttle). No critical/high.
- FIXED (SEC-001, Medium — was launch-relevant): removed scan quota left AI endpoints unthrottled. Added core/ratelimit.py enforce_ai_rate (per-user 20 / per-IP 40 per rolling 10min → 429 "doing that too fast"); events in ai_rate_events with TTL (1800s) + user/ip indexes. Wired into POST /recognize, POST /vehicle-info, GET /garage/{id}/blurb (after cache/guest early-return, only when it would call AI), POST /garage/{id}/regenerate-sprite. This is an ABUSE throttle, not the removed monthly quota — normal use never hits it.
- FIXED (P3): /public/scan/{id} (community.py) now 404s a collected record whose owner is locked/guest for non-owners (matches feed/map exclusions). Verified: other→404, normal→200.
- FIXED (P3): share.py _base_url now sanitizes the X-Forwarded-Host to valid host chars (falls back to request netloc), neutralizing Host reflection into share HTML/OG tags without pinning to an allowlist (avoids breaking prod share URLs).
- NOT changed (accepted P3): support/bug/DMCA intake anonymous+unthrottled (add captcha later); registration 409 email enumeration.
- VERIFIED via curl: AI 429 at cap; locked-owner scan hidden; normal scan 200. Test data cleaned (founder-only DB).
- FIXED (UI, 2026-06): RouteSaveDialog Time started input rendered wider than Date on iOS Safari. First attempt (`!block`) did NOT fix iOS. Real root cause: iOS Safari native date/time controls impose an intrinsic width that ignores width:100%. Correct fix (scoped to RouteSaveDialog.jsx date & time inputs only): `-webkit-appearance:none; appearance:none;` + `min-width:0` + `box-sizing:border-box` (via `appearance-none w-full min-w-0` class + inline style for the webkit prefix). Global Input.jsx untouched. Parse-checked. Chromium cannot reproduce the iOS-specific bug, so user must confirm on their iPhone after deploy.
- CHANGED (Settings UI, 2026-06): (1) Timezone row desc now clarifies auto-detect reads "your device's clock (not GPS)" — decoupled from the Location toggle by design (Intl timezone is not geolocation). (2) Location card control relabeled "Default scan location" -> "Default location accuracy" (covers scans + events). (3) Appearance card: theme swatch grid is now collapsed by default behind a compact summary row (current theme mini-swatch + name + "Choose theme"/"Done" disclosure, ChevronDown); Follow-system + Holiday-themes toggles stay visible. Frontend-only (SettingsPage.jsx + THEME_MAP import), parse-checked, verified via demo-mode screenshots (collapsed + expanded). No theme logic changed.
- CHANGED (Settings UI, 2026-06): Holiday-theme toggle now renders ONLY while a holiday window is active (gated on `holiday` from useTheme / /api/holidays/active) so users are surprised by the auto-applied seasonal theme but can opt out during the window; toggle disappears when no holiday is active. Title -> "Holiday theme"; helper text made generic (no specific holidays named): "A seasonal theme is dressing up the app right now. Turn this off to use your own theme instead." Frontend-only (SettingsPage.jsx), parse-checked. Not visually verifiable currently (no active holiday window).
- CHANGED (AI models, 2026-06): Migrated ALL Gemini calls from emergentintegrations (Emergent Universal Key) to the official google-genai SDK using the USER'S OWN Gemini API key. New `services/gemini_client.py` exposes provider-routed `generate_text` / `generate_image` helpers gated by `AI_PROVIDER` env: "google" (own key, google-genai) or "emergent" (original Universal Key path, kept for one-flip revert). Refactored all 5 call sites in services/ai.py (recognize_car, generate_sprite, generate_vehicle_info, generate_vehicle_blurb, moderate_scene_prompt relevance). OpenAI omni-moderation UNCHANGED (separate key).
  - Models (AI_PROVIDER=google): vision/text = `gemini-flash-latest` (NOTE: user asked for gemini-3.5-flash, but that model returns persistent 503 UNAVAILABLE for this key; gemini-flash-latest works and currently resolves to Gemini 3.6 Flash). Image/sprite = `gemini-3.1-flash-lite-image` (Nano Banana Lite, 1K). Overridable via GOOGLE_VISION_MODEL / GOOGLE_TEXT_MODEL / GOOGLE_IMAGE_MODEL env.
  - env added to backend/.env: AI_PROVIDER=google, GEMINI_API_KEY. Installed google-genai==2.14.0 (requirements frozen).
  - Verified end-to-end against the real Google API with the user's key: text OK, vision-JSON OK, image-gen OK; full pipeline on a real photo recognized Audi TT 2018 (High conf) + produced a clean pixel-art sprite. Backend healthy.
  - REVERT: set AI_PROVIDER=emergent in .env + restart backend → back to Pro vision (gemini-3.1-pro-preview) + Nano Banana (gemini-3.1-flash-image-preview) on the Universal Key.
  - DEPLOY NOTE: AI_PROVIDER + GEMINI_API_KEY must be added to the production deploy environment before this takes effect on pixelgarage.net.
- ADDED (2026-07-24): AdSense/login-crawl support. Login form inputs (AuthPage.jsx) now have name + autocomplete attributes (email / current-password|new-password) so password managers and Google's login crawler can drive the form. Created a non-Pro review account adsense.review@pixelgarage.net / PixelAds2026! in PREVIEW (must be re-registered on PRODUCTION for the live AdSense review — DBs are separate; see test_credentials.md). Auth is POST /api/auth/login (JSON → HttpOnly session cookie); no GET login.
- VERIFIED (testing agent iter111): AI_PROVIDER=google migration end-to-end (1 real scan → recognize + sprite OK, vehicle-info + blurb OK, auth/garage/feed regression 200). Backend 8/8, frontend smoke 100%, no issues.
- CHANGED (AI cost, 2026-07-24): Removed the sprite/scene re-render capability. Deleted POST /api/garage/{id}/regenerate-sprite (routes/garage.py) — the only path that called generate_sprite outside a fresh scan. Now the ONLY way to (re)generate a sprite is to start a brand-new scan (POST /api/recognize); background/scene is chosen at scan time via the Scan page BackgroundPicker. Frontend had no UI calling the endpoint (no visible change). Removed dead imports (generate_sprite, store_if, load_bytes_sync from garage.py). Verified: endpoint now 404, backend healthy, generate_sprite referenced only in scan.py.

## 2026-07-24 — Removed the login wall (anonymous guest browsing, option B)
- Removed AdSense crawler account (adsense.review). DB is founder-only.
- All visitors now land on /home and browse as an ANONYMOUS guest — client-side sentinel user {is_guest:true, is_anonymous:true}, NO DB row, NO cookie, NO /auth/demo call (chosen: option B, the industry-standard anonymous pattern; no per-visitor DB churn).
- Backend (integration_expert-guided, default-deny): added core/deps.optional_user (synthetic anon principal on no session), applied ONLY to public READ endpoints — community.py GETs, trips.py public route reads (routes_feed/suggest/count, trending, map_routes, routes_for_vehicle, get_route), profile.public_profile. Writes stay on current_user. HARDENED demo_readonly middleware to hard-block ANY non-allowlisted write unless a valid NON-GUEST session exists (403 code=demo_readonly) — safety net so a missed read-conversion can't open an anon write hole.
- Added GET /api/auth/session (optional_user) returning 200 {authenticated, user} so the homepage detects logged-out visitors without the noisy /auth/me 401 on every load. AuthContext.checkAuth now uses it. /auth/me kept strict (401).
- Login/Register moved into the account menu: guests see "Sign in" (nav-signin -> /login) + "Create account" (nav-signup -> /login?mode=register); Log out hidden for guests. handleLogout -> /home. AuthPage redirects to /home only when user && !is_guest; supports ?mode=register. DemoBanner "Create free account" -> /login?mode=register.
- Reused existing guest UX (DemoBanner, DemoTour, sign-up nudges, guest scan = local sample sprite / no AI). NotificationBell already guards !is_guest.
- VERIFIED: testing agent iter112 (backend 12/12, frontend 100%, no bugs) + curl (anon /auth/session 200 authenticated:false; authenticated 200 true; anon reads 200; anon writes & scan 403; login bad-creds 401; real-user write 200; account delete cleanup). Frontend smoke: anon lands /home, only /auth/session 200, zero /auth/me 401 noise.
- DEPLOY NOTE: reaches pixelgarage.net only after redeploy. This directly unblocks the AdSense "behind a login" failure — no login wall + Auto Ads render for anon (non-Pro).

## 2026-07-23 — Security audit (focus: sensitive user data storage)
- AUDIT: read-only security_audit_agent run. Location privacy CONFIRMED SOUND — server-side coordinate fuzzing (~0.5km) on "approx"; exact coords never stored or returned. Passwords bcrypt+salt; session cookies HttpOnly/Secure/SameSite; account export scoped to session user only; ownership checks on all garage/route/event mutations; Stripe server-priced + webhook-signed + idempotent; CORS explicit allowlist.
- FIX (SEC-001, HIGH): owner-private `notes` field was returned to all viewers via /api/feed, /api/map/points, and /api/public/scan/{id}. Now excluded from all cross-user projections in routes/community.py; public/scan returns notes only to the owner (user_id match). Owner still sees/edits notes via /garage endpoints (scoped by user_id, unaffected).
- Verified via curl+DB seed: notes absent from feed/map-points and from public/scan for non-owner; garage owner path unchanged.
- OPEN (P3, not fixed — awaiting user decision): SEC-002 unlisted-route GPS track readable by anyone with the random uuid link (by-design link-share; no `private` visibility exists); moderation fails-open on API error; seeded demo login present in prod; no CSRF token (mitigated by SameSite=Lax); /api/media proxy is public (safe via random UUID paths — don't store truly private media there).

## 2026-07-23 — Private routes, notes privacy badges, demo/account cleanup
- ROUTE PRIVACY: added third visibility "private" (owner-only). New routes now DEFAULT to Private. Backend GET /routes/{id} returns 404 to non-owners (non-admin) for private routes so the GPS track never leaks; private/unlisted already excluded from all feeds/maps. Files: models/schemas.py (RouteCreate default="private", RouteVisibilityUpdate Literal +private), routes/trips.py (owner/admin gate).
- FRONTEND: RouteSaveDialog 3-way toggle (Private/Unlisted/Public, private preselected) + per-option helper + route-notes helper ("visible when shared/public"); RouteDetailContent cycle Private→Unlisted→Public→Private with EyeOff/Lock/Globe; RouteCard 3-state badge; VehicleInfoOverlay "Only you can see this" pill above the vehicle notes field.
- VERIFIED: backend curl (default=private, owner 200, non-owner private=404, public/unlisted=200) + testing agent iter103 frontend 100% (7/7 flows). Vehicle notes pill code-reviewed (no collected vehicle on throwaway acct to runtime-check).
- ACCOUNT CLEANUP (PREVIEW): deleted seeded demo@pixelgarage.app + 9 guest accounts and all their data via /app/scripts/cleanup_demo_accounts.py — only the founder admin remains. Blanked ADMIN_EMAIL/ADMIN_PASSWORD in backend/.env so the demo account no longer respawns on startup (demo login now 401). Guest demo-mode feature KEPT (guests auto-prune after 24h).
- PRODUCTION cleanup steps (must be done by user; preview changes don't touch prod DB):
  1. In DEPLOY env vars, remove or blank ADMIN_EMAIL and ADMIN_PASSWORD (else prod re-seeds the demo account on each restart), then redeploy.
  2. Run the cleanup script against the PROD database: from /app/backend, set MONGO_URL + DB_NAME to the PROD values and run `python /app/scripts/cleanup_demo_accounts.py --dry-run` first, then without --dry-run. It only removes demo@pixelgarage.app + guest accounts; real users + founder are preserved.

## 2026-07-23 (cont.) — Admin cleanup endpoint + permanent demo de-seed
- SERVER: removed the demo-account startup seeding block entirely from server.py (kept BOOTSTRAP_ADMIN_EMAIL founder logic). The demo account can NO LONGER respawn regardless of ADMIN_EMAIL/ADMIN_PASSWORD env values. (integration_expert consulted before the auth-seeding change.)
- NEW ENDPOINT: POST /api/admin/cleanup-demo-accounts?dry_run=true|false (routes/admin.py, require_admin). Deletes demo@pixelgarage.app + all guest accounts and their data across all user_id collections; NEVER touches the founder or real users. Returns accounts list + per-collection counts + remaining_users. Same logic as scripts/cleanup_demo_accounts.py.
- ADMIN UI: "Maintenance" card at the bottom of the Users tab (AdminPage.jsx) — data-testid admin-maintenance / admin-cleanup-preview / admin-cleanup-run / admin-cleanup-result. Preview (dry-run) shows exactly what will be deleted; the destructive "Delete demo & guest accounts" button uses a hold-to-confirm dialog and is disabled until a preview shows >0 accounts.
- VERIFIED: curl — non-admin/guest gets 403; dry-run previews without deleting; real run deletes; user verified the admin UI. Preview DB now holds only the founder.
- REVISED PROD STEPS (simpler — no DB shell needed):
  1. Redeploy production (ships the de-seed + the new admin endpoint/button).
  2. Log in as the founder on the live site, go to /admin -> Users tab -> Maintenance -> "Preview cleanup", review, then "Delete demo & guest accounts".
  3. (Optional/no longer required) blanking ADMIN_EMAIL/ADMIN_PASSWORD in deploy env is no longer necessary since the seed block was removed, but harmless to do.

## 2026-07-23 (cont.) — Self-service reset options in Settings
- NEW: POST /api/account/reset-data — deletes the user's vehicles, routes and events (+ cascades: scan_events, event_interest/checkins/reports for own events, reactions targeting deleted items). Keeps account + progress. (routes/profile.py)
- NEW: POST /api/account/reset-progress — zeroes earned_badges, xp, level, total_quests_completed, rare_quests_completed, hunts_completed, spotlight_hits, quest_streak(+best); unsets quest_state & secret_progress; deletes user's event_checkins. Keeps vehicles/routes/events. Note: badges/XP derived from kept content may re-accrue with future activity.
- UI: SettingsPage.jsx "Reset options" card (secondary/amber styling) above the red Delete-account danger zone — data-testid reset-data-btn / reset-progress-btn, each hold-to-confirm (5s). Guests blocked (disabled + backend demo_readonly 403).
- VERIFIED: curl — reset-data cleared all content+cascades; reset-progress zeroed all fields & unset quest_state/secret_progress; guest calls → 403. Frontend compiles.

## 2026-07-23 (cont.) — Admin account controls + moderation deletes
- LOCK ACCOUNTS: admin lock/unlock per user (POST /api/admin/users/lock|unlock). Locked = login blocked (403), sessions killed, content hidden from community (owner_locked flag on records/routes/events + is_locked in feeds.py filters), public profile 404. Founder can't be locked. Enforced in auth.py get_current_user + login (integration_expert consulted). Admin UI: Lock/Unlock button + "Locked" badge per user row.
- ADMIN DELETE ANY CONTENT: backend DELETE /garage/{id} & /routes/{id} allow admin override (events already did). Frontend "Delete (admin)" buttons (hold-to-confirm), gated STRICTLY on user.is_admin: vehicles = on the BACK of the flip card below the description (FeedCard.jsx, data-testid feed-admin-delete-<id>); routes = RouteDetailContent (route-admin-delete-btn); events = EventDetail (event-detail-admin-delete). Non-admins never see these. Removed the earlier unreachable overlay admin-delete.
- MAINTENANCE: /api/admin/cleanup-demo-accounts now also purges orphaned data (records/routes/events/sessions/notifications/reactions/checkins/interest whose owning user or target content no longer exists), in addition to guest accounts. UI relabeled "Clean up now".
- START FRESH: POST /api/account/start-fresh (delete all content + reset progress + onboarded=false) wired to Settings "Start fresh" button (6s hold-to-confirm) -> navigates /home to replay welcome flow.
- VERIFIED: backend curl all green (lock/unlock/hide/founder-protect, admin-delete 200 vs non-admin 404, start-fresh, orphan cleanup). Frontend flows testing-agent iter104 (lock, start-fresh, route/event admin-delete, maintenance all pass); vehicle admin-delete moved to card back per user request. Frontend compiles.
- SEED: test user tester@pixelgarage.app / Test1234! with 1 vehicle + 1 route + 1 event (see test_credentials.md).

## Sprite vignette polish + old-background remnant sweep (2026-07-22)
- New neutral-grey sprites now get a subtle premium framing via `components/SpriteVignette.jsx` (a pointer-events-none overlay, CSS `.sprite-vignette-overlay` in index.css: soft radial edge-darkening + faint 1px inner ring + inner glow). It's a CSS overlay on top of the <img>, so it applies to ALL sprites (existing + new) without touching the image itself. Shown only in sprite mode (`mode === "sprite" && hasSprite`).
- Applied on every sprite display surface: Garage cards (Gallery.jsx), Community feed cards (FeedCard.jsx front image), Garage vehicle overlay (VehicleInfoOverlay.jsx), and — added 2026-07-22 after user feedback — the Community enlarged-image pop-out Dialog (FeedCard.jsx `feed-image-vignette-{id}`, which was previously missing it). SharePage uses a backend-composited polaroid.png (own frame) and ResultView uses a before/after reveal slider, so neither takes the CSS overlay by design.
- Remnant sweep of the removed scenic-background system: confirmed clean in app source; remaining mentions are only in removal-assertion tests (`test_iter96_sprite_bg_removal.py`) + an explanatory comment. Deleted obsolete `sprite_transparent`/`shuffle-bg`/`no_bg` assertions from `tests/test_iter95_media_storage.py` (removed the whole TestShuffleBackground class + stale field checks; kept valid share/export/legacy-compat tests). Left the unrelated ambient page-texture CSS intact.
- Verified: testing_agent iter97 (feed vignette bbox matches img, sprite/photo toggle add/removes it, no remnant UI, 0 console errors; garage empty-state code-verified) + main-agent screenshot of the Community pop-out showing the vignette on a live Mitsubishi Lancer sprite. Temp test record `vignette_test_01cdba` + static preview file cleaned up. Preview-only until redeploy.

## Batch: share-snap frame, Home banner top-align, tighter scan blurb, TEST-build icon (2026-07-22)
1. **Share snap polaroid** (`routes/share.py _render_polaroid`): the sprite inside the shared/OG polaroid now uses the same on-brand look as the in-app sprite cards — rounded corners (radius 44 + rounded dark keyline, dropped the old sharp coral corner squares) and a baked soft vignette (`_apply_sprite_vignette`, numpy radial matching the CSS `radial-gradient(120% 100% at 50% 42%, transparent 56%, rgba(18,16,28,.18))` + faint inner ring). Verified via the real Jeep Grand Cherokee polaroid (HTTP 200, 1140x1420 PNG).
2. **Home banner** (`components/HomeBanner.jsx`): greeting badge/title/subtitle moved to the TOP (`justify-start` + `pt-14/pt-16` to clear the top-right stats strip) and the dark legibility scrim flipped to `bg-gradient-to-b` so the bottom of the artwork stays unobscured. Verified via screenshot (desktop): greeting top-left, stats top-right, no overlap, lower art clear.
3. **Scan-result descriptive blurb** (`services/ai.py`): tightened both `photo_description` (in `recognize_car`) and the `generate_vehicle_blurb` fallback to AT MOST 1-2 sentences that NAME the make & model and call out distinctive characteristics (was a 2-3 sentence paragraph that avoided naming make/model). Feeds `vehicle_blurb` on ResultView + top of the info overlay. The encyclopedia `summary` (generate_vehicle_info) + Garage Lore are unchanged. Prompt-only change — not runtime-tested (would burn an AI scan credit).
4. **TEST-build icon** (`lib/appEnv.js` + `index.js` + `public/test-*` + `public/test-manifest.json`): a distinct on-theme icon (cozy garage + dark "TEST" corner ribbon, generated via Nano Banana edit of the existing icon) is applied ONLY on test/preview builds. Detection is hostname-based: `*.preview.emergentagent.com` / localhost = test; production domain keeps the normal icon automatically. `applyTestBranding()` swaps favicon.ico / favicon-32 / icon-192 / apple-touch / manifest at runtime and prefixes the tab title with `[TEST]`; the in-app header/login/share logo uses `LOGO_SRC` (test-logo-header.png in test). Verified: on preview, title=`[TEST] PixelGarage…`, logo=`/test-logo-header.png`, all favicon/manifest links point to `/test-*`. Test icon files: test-icon-512/192/180, test-favicon-32/.ico, test-logo-header.

## Banner top-align + footer-tap card action (2026-07-22)
1. **Home banner** (`HomeBanner.jsx`): greeting badge/title moved to the very top row, in line with the level/streak pills — container now `justify-start px-5 pt-4 sm:px-8` (pt-4 matches the stats strip's top-4). Verified: greeting badge top=126px == stats strip top=126px (delta 0px).
2. **Footer tap = card action** (`FeedCard.jsx`, `RouteCard.jsx`): removed the blanket `onClick={e=>e.stopPropagation()}` wrapper around the card-footer (reactions + spotlight pills). Now tapping empty footer space bubbles to the card's primary action — community vehicle cards FLIP, route cards OPEN the route drawer, garage cards already opened (unchanged). Reaction buttons + spotlight pills keep their own `stopPropagation`, so tapping them still reacts/navigates without triggering the card. Verified on Community feed: empty-footer tap flips the card (transform → matrix3d(-1,…)=rotateY(180)); heart-react tap does NOT flip (transform stays rotateY(0)) and the count increments.

## Bugfix: clearing notifications froze header + bottom nav (2026-07-22)
- **Symptom** (mobile): after "Clear all" notifications, the top header and bottom tab-bar nav became unclickable until a page refresh.
- **Root cause**: `document.body.style.pointerEvents` was left stuck at `none`. The confirm dialog (`ConfirmContext`, Radix AlertDialog) was opened ON TOP of the notifications Drawer (vaul, which is Radix-Dialog-based). Radix `react-dismissable-layer` tracks the pre-modal body pointer-events in a single MODULE-LEVEL var shared across all layers; stacking two modal layers + vaul's own body writes left the body inert after the confirm closed. Desktop uses a non-modal Popover so it didn't repro there.
- **Fix** (`context/ConfirmContext.jsx`): after the confirm dialog closes, a defensive effect clears a stuck `body{pointer-events:none}` across the close-animation window (double rAF + 400ms fallback). Only clears when it's actually stuck at `none`.
- **Verified** on mobile (390px): reproduced the freeze (body pe=`none`, bottom-nav click timed out), then confirmed the fix — body pe=`''`, `bottom-nav-feed` navigates to Community, and the header bell reopens the panel; no refresh needed. Seeded test notifications cleaned up.

## Bugfix: notification drawer broken + background jumps on iOS scan page (2026-07-22)
- **Symptom (iOS narrow mobile)**: opening the notification drawer on the Scan page (during a scan, or after analysis before saving) — drawer toggles/buttons/swipes misbehaved and the underlying page jumped sporadically.
- **Cause A (bell blocked)**: the Epic/Legendary rarity `toast.success` (top-right, z~1e9, pointer-events:auto) rendered directly over the notification bell for 5s; in the small demo community almost every scan is rare, so it fired most scans. Fixed earlier by offsetting the Toaster below the sticky header (`offset`/`mobileOffset` using `--app-header-h`).
- **Cause B (background jump, the core issue)**: vaul's default scroll lock sets `position: fixed` + a top offset on <body> (`usePositionFixed`). On iOS Safari that offset is recomputed as the toolbar shows/hides while dragging/scrolling the sheet, so the background jumps. Verified confetti (pointer-events:none) does NOT block the drawer.
- **Fix**:
  - `components/ui/drawer.jsx`: `shouldScaleBackground={false}` + `noBodyStyles` on the vaul Root, so vaul never applies `position:fixed`/scaling to the body.
  - New `lib/drawerScrollLock.js`: a single MutationObserver locks page scroll with plain `overflow:hidden` on <html>+<body> (scrollbar-width compensated) ONLY while an open `[data-vaul-drawer][data-state="open"]` exists, releasing on close. Jump-free (scroll position stays put), works for controlled + uncontrolled drawers. Initialised once via `initDrawerScrollLock()` in `App.js`.
  - PullToRefresh already skips while a drawer is open (vaul still emits `data-vaul-drawer`), so no PTR interference.
- **Verified (mobile Chromium)**: open preserves scroll (y stayed 450, no jump), lock engages only while open and releases on close, body/html overflow toggles cleanly, row toggle + in-drawer scroll + uncontrolled Filter&Sort drawer all work. NOTE: the exact iOS-Safari toolbar jump can't be reproduced in the Chromium screenshot tool — the offending mechanism (position:fixed) is removed, but the user should confirm on their iPhone. Repro scan artifacts + seeded notifications cleaned up.

## Reverted the drawer/scroll-lock changes (2026-07-22)
- Per user report ("made app behavior substantially worse"), reverted everything done after the toast-height/offset fix:
  - `components/ui/drawer.jsx`: back to stock (`shouldScaleBackground=true`, no `noBodyStyles`, original `DrawerContent`).
  - `App.js`: removed `initDrawerScrollLock` import + effect.
  - Deleted `lib/drawerScrollLock.js`.
- KEPT: the sonner Toaster `offset`/`mobileOffset` (keeps the rarity toast off the header bell).
- Net state: drawer behavior is back to how it was before the iOS scroll-lock experiment. The iOS Scan-page drawer jump/interaction issue remains OPEN and needs a different approach.

## Fix: drawers broken when page scrolled + badge-vault handle + notif popover clip (2026-07-22)
- **Root cause (main bug)**: drawers opened via vaul's `DrawerTrigger` (Notification bell, Filter & Sort) broke when the page was scrolled down from the top — vaul mishandles the trigger press/position under scroll. Drawers opened via a controlled `open` prop (New Route, Profile Edit, Badge Vault) were unaffected.
- **Fix**: converted NotificationBell + FilterSortMenu mobile drawers to the controlled pattern — dropped `DrawerTrigger`, render the trigger button with `onClick={() => setOpen(true)}` and drive the Drawer via `open`/`onOpenChange` (FilterSortMenu gained local `open` state). Desktop Popover paths unchanged. Verified on feed while scrolled 500-600px: both drawers open and are fully interactive (toggle row / pick option).
- **Issue 1 (Badge Vault handle missing)**: the drag-handle grabber rendered with height 0 — in Badge Vault's tall flex column (163 badges under max-h) flexbox shrank it away. Added `shrink-0` to the handle in `components/ui/drawer.jsx` (global, safe). Verified handle now 100x8px and visible.
- **Issue 2 (notif popover overrun)**: desktop notification dropdown had rounded corners but square rows overran the bottom. Added `overflow-hidden` to the PopoverContent so the last row is clipped to the rounded corners. Verified overflow:hidden + 16px radius.
- No changes reintroduced from the reverted iOS scroll-lock experiment; the vaul body handling is stock. (The separate iOS toolbar-jump concern, if any remains, is independent of this trigger fix.)

## Fix: notification popover runs off-screen on iPhone landscape (2026-07-22)
- **Cause**: in landscape, iPhone width >= 768px so the bell uses the desktop Popover (not the drawer). Its list had a fixed `max-h-[24rem]` (384px), taller than the short landscape viewport (~390px), so with >4 notifications it overran the bottom.
- **Fix** (`NotificationBell.jsx` desktop Popover): capped the popover at `max-h-[min(32rem,var(--radix-popover-content-available-height))]`, made it a flex column, and changed the list to `flex-1 min-h-0 overflow-y-auto` so it fills the available space and scrolls internally. Verified at 844x390: popover height 335px, bottom within viewport, list scrollable, all notifications reachable.

## Fix: notification popover scroll chaining (2026-07-22)
- **Issue**: when the popover content fit (not scrollable), wheel/touch scroll passed through to the page behind.
- **Fix** (`NotificationBell.jsx` desktop Popover): added `overscroll-contain` to the PopoverContent container (a scroll container via overflow-hidden) and to the list div. Scroll is now contained even when content fits.
- **Verified** (desktop, 2 notifications, list not scrollable): wheeling over the popover left page scrollY unchanged (no chaining).
- Note: user decided NOT to move the rarity celebration toast into the result card.

## Fix: iOS notif popover scroll passthrough (real fix) + filter-badge compression (2026-07-22)
- **Scroll passthrough (iOS)**: `overscroll-contain` alone didn't hold on iOS Safari (not honored on non-scrollable elements). Made the notification `Popover` `modal` — Radix wraps it in react-remove-scroll which reliably locks the background on iOS. Verified: body overflow visible→hidden(open)→visible(closed), background scroll locked while open, page scrollable again after close, no stuck pointer-events after clear-all (ConfirmContext restore still covers the confirm-over-modal case).
- **Filter badges compressed**: with a long list, flexbox shrank the header + filter-badge row. Added `shrink-0` to both `header` and `filterBar` in `NotificationBell.jsx` so only the list scrolls. Verified at 844x390 (iPhone landscape): filter bar stays 46px (badges full size), popover fits viewport, list scrolls.

## Fix: iOS landscape notif popover mis-anchored when page scrolled (2026-07-22)
- Symptom: on iPhone landscape, opening the popover from the sticky header while scrolled down rendered it far above the viewport (as if at scroll position 0), cut off.
- Root cause: the manual scroll-lock set `overflow:hidden` on the `<html>` element. That turns the document element into a broken clipping context and corrupts Radix/Floating-UI collision detection — flip middleware pushed the popover above the trigger (translateY -484). Trigger rect was correct (viewport top=15); only the boundary calc was wrong.
- Fix (`NotificationBell.jsx` scroll-lock effect): stopped touching `<html>` overflow. Keep `body { overflow:hidden }` (enough for desktop) and, for iOS where the scroller is `<html>`, add a `passive:false` `touchmove` guard that preventDefaults background scroll but allows every touch inside `[data-testid=notif-panel]` (list scroll, filter bar, pills, swipe gestures). No react-remove-scroll, so pills stay tappable.
- Verified in Chromium @844x390 scrolled 539px: popover anchors under header (top=55), Reactions pill selects/filters, body/padding/pointer-events all reset after close, page scrolls again. iOS touch behavior needs on-device confirmation.

## Nav two-tap fix + notification grouping & swipe-hint refresh (2026-07-22)
- **Account menu two taps to open (iPhone landscape)**: landscape (width 844 > 768 mobile breakpoint) used the desktop Radix DropdownMenu, which needs two taps on touch. Added `useIsTouch()` (matchMedia `pointer: coarse`) and route ALL touch devices to the tap-friendly Drawer for the account menu (`Layout.jsx`, `useDrawerMenu = isMobile || isTouch`). Also converted that Drawer from `DrawerTrigger` to a controlled `onClick -> setMenuOpen(true)` button (proven pattern; avoids the scrolled-down DrawerTrigger bug). Desktop (fine pointer) keeps the dropdown. Verified: opens on FIRST click via coarse-pointer emulation while scrolled 700px.
- **Collapsible notification groups**: Today / This week / Earlier headers are now toggle buttons with a rotating chevron + count badge (`NotificationBell.jsx`, `collapsed` state, testids `notif-group-toggle-*`, `notif-group-count-*`). Verified collapse (10->0 rows) and re-expand.
- **Swipe-hint refresh**: `HINT_KEY` now stores a timestamp; every open records it, and the swipe hint re-shows when the last open was >= 7 days ago (`HINT_TTL`) or on first ever open (mobile only).

## Notification group memory + per-group "mark read" (2026-07-22)
- **Group memory**: collapsed date sections now persist to localStorage (`pg-notif-collapsed`), so Today/This week/Earlier stay collapsed across panel opens and sessions. Initialized from storage; written on every toggle. Verified persist-through-reopen.
- **Per-group mark-read**: each group header shows a "Read" shortcut (CheckCheck icon) when the section has unread items; tapping it marks every unread item in that section read (optimistic state + per-item POST /notifications/{id}/read), updates the unread badge, and the shortcut hides once the section is fully read. Header restructured to a flex row so the toggle and read buttons aren't nested. testid `notif-group-read-{key}`. Verified: 10->0 unread, badge cleared, button hides.

## Section bulk-clear + all-read tick (2026-07-22)
- **Per-group clear**: each date-section header now has a "Clear" shortcut (Trash icon) that dismisses every notification in that section after a confirm dialog. Optimistic removal + per-item DELETE (mirrors clearAll/dismissOne). testid `notif-group-clear-{key}`. Verified: confirm dialog opens, cancel preserves rows, no stuck pointer-events.
- **All-read tick**: when a section is collapsed AND fully read, its header shows a subtle CheckCheck tick (primary/70). testid `notif-group-allread-{key}`. Verified visible on collapsed all-read section; per-group "Read" button hides when nothing unread.
- Note: confirm dialog (AlertDialog) closes the non-modal popover behind it — same pre-existing behavior as global Clear all; acceptable.

## Notification preferences audit (2026-07-22)
- Already exist and are solid: SettingsPage has 8 category toggles (reactions, follows, spotlight, leaderboard, badges, quests, streaks, digest) + a browser Push on/off (PushToggle). Backend gates BOTH in-app + push per category via PREF_KEY/_allowed in services/notifications.py.
- Gaps/opportunities (not yet built, pending user choice): quiet hours (mute push during set times); separate in-app vs push control per category; the "pro" notif type has a backend pref key but no UI toggle.

## All-read tick on expanded sections too (2026-07-22)
- Dropped the `isCollapsed` condition — the "all read" CheckCheck tick now shows on any fully-read section header, expanded or collapsed. Verified visible on an expanded all-read Today section.

## Three mobile UI fixes (2026-07-22)
- **Home section divider**: added a subtle dashed top divider (`border-t-2 border-dashed border-border/50 pt-10`) above the three CTA tiles in HomePage.jsx, visually separating them from the Quests/Challenges/Holiday engagement section.
- **Back-to-top position**: bumped BackToTop.jsx from `bottom-24` to `bottom-32` on mobile (md:bottom-6 unchanged) so it no longer overlaps the bottom tab bar on narrow screens (~60px clearance verified at 390x700).
- **Notification drawer collapse**: added bottom padding to the scroll area (`pb-8` mobile drawer, `pb-4` desktop popover) so collapsing the bottom date section no longer jams its header + Read/Clear buttons against the screen bottom edge (verified: earlier header bottom moved from 692 to 660 in a 700px viewport → 39px gap).

## Consolidated support email (2026-07-22)
- SupportPage.jsx now uses a single SUPPORT_EMAIL = dev@pixelgarage.net for all contact links (removed the old info@ general and dmca@ copyright addresses). Copy updated so the one email covers general questions, bug reports, and copyright notices. Verified: only mailto:dev@pixelgarage.net renders on /support.
- Note: backend/.env VAPID_SUBJECT is still mailto:info@pixelgarage.net — that's a technical push-service contact, not a user-facing support address, so left unchanged.

## Sprite background rebuild — chosen at scan time, one AI call (2026-07-22)
- New user-facing feature: before submitting a scan, users pick a sprite background. It's baked into the single sprite-generation AI call (vehicle-rendering rules unchanged), so it flows everywhere sprite_image appears (garage, feed, profile, share) with zero new storage/fields.
- Modes: Default (unchanged neutral studio grey) / Color (solid, freeform react-colorful wheel + hex, scrim added) / Gradient (vertical, two color stops, scrim) / AI Scene (setting + vibe presets + audited free text; vehicle placed at realistic scale/orientation with contact shadow).
- Files:
  - backend/services/backgrounds.py (NEW): presets (6 settings, 6 vibes), validate_background(), build_background_clause() -> (framing, background) prompt clauses. Scene forces square 1:1 composition to avoid letterbox bars.
  - backend/services/ai.py: generate_sprite(image_b64, car, background=None) now composes framing+background clauses dynamically; added moderate_scene_prompt() (Gemini text classify for obscenity + relevance, fails open).
  - backend/routes/scan.py: /recognize accepts background, validates it and moderates custom scene text BEFORE reserving quota; passes through job -> generate_sprite. garage regenerate-sprite unchanged (default bg).
  - backend/models/schemas.py: RecognizeRequest.background: Optional[dict].
  - frontend/src/components/BackgroundPicker.jsx (NEW) + wired into ScanPage.jsx (non-guest only); index.css color-wheel sizing. react-colorful added.
- Verified: picker UI across all 4 modes (screenshots); validate_background + build_background_clause unit tests; moderation (clean allowed, obscene/gore rejected); FULL end-to-end scene scan -> recognized Audi TT, generated a cel-shaded pixel sprite correctly placed on a coastal road w/ lighthouse at golden hour, realistic scale + shadow. Default/color/gradient share the same verified pipeline (clause-level verified, not each image-generated to save scan quota).
- Note: scene moderation only runs when custom free-text is present; presets are trusted.

## Background follow-ups: recents, scene feed filter, scene retry (2026-07-22)
- **Recent Colors/Gradients**: new frontend/src/lib/bgRecents.js (localStorage, max 6). BackgroundPicker shows a "Recent" swatch row in Color and Gradient modes for one-tap reuse; ScanPage + ResultView push a recent when a color/gradient bg is used. Verified: swatches render + clicking applies (#0A84FF).
- **Community Scene Filter**: car_records now store bg_mode (schemas.py + set in scan.py). /feed accepts scene=true -> filters bg_mode=="scene". FeedPage adds a "Background: All / Scenes" filter section (label "Scenes" per user), threaded through load/useEffect/loadMore + activeCount. Verified: backend filter (seeded scene vs default), frontend section + active chip/badge.
- **Scene Retry**: garage POST /garage/{id}/regenerate-sprite now accepts an optional background (validated + scene-text moderated), re-forges from the stored original photo, updates sprite_image + bg_mode. ResultView adds a "Try another background" button -> dialog with BackgroundPicker + Apply (uses spriteOverride to live-update the shown sprite). Verified: endpoint 400 invalid-hex, 400 obscene-scene, 404 not-owned (all before AI cost); success path reuses verified generate_sprite/validate_background. Dialog UI wired from verified components (not screenshotted — requires a live scan to reach ResultView).

## Reroll removal, scan-button move, forge->render, scene gallery (2026-07-22)
- **Removed re-rolls** (abuse prevention): deleted the "Try another background" button + dialog from ResultView; reverted /garage/{id}/regenerate-sprite to the plain default re-render (no background param, no ReforgeRequest/validate/moderate). Users re-scan if unhappy.
- **Scan & Analyze moved to bottom**: CapturePanel no longer owns the submit button — it lifts {image, canScan} to ScanPage via onChange. ScanPage renders one "Scan & Analyze" button (data-testid scan-analyze-btn) at the very bottom, after the background picker and location choices; disabled until a photo is present and rights confirmed.
- **"forge/forging" -> "render"**: ResultView label, ScanPage/ProcessingOverlay/Share/GarageShare copy, homeBanner, and share.py OG descriptions. (Left "fire-and-forget" untouched.)
- **Scene Gallery**: new components/SceneGallery.jsx — a "Recent Scenes" horizontal showcase at the top of the Community vehicles feed, fetching /feed?scene=true&sort=newest&limit=12; self-hides when empty; thumbnails link to the owner's profile; "See all" flips the feed's Background filter to Scenes. Hidden when already filtering scenes or searching.
- Verified: scan button at bottom + disabled state + old button gone; no 'forge' text on feed; scene gallery renders (incl. a real user's live scene); backend imports clean; frontend compiles.

## Scene of the Week + cohesive Discover Scenes module (2026-07-22)
- Backend: GET /community/scene-of-week -> most-reacted scene (bg_mode=scene) in the last 7 days via db.reactions aggregate, fallback newest; returns {featured (with reaction counts via attach), total}; returns featured=null until >=3 scenes exist.
- Frontend: new components/SceneShowcase.jsx = "Scene of the Week" hero (FEATURED ribbon, name, creator, heart count, tap->owner profile) stacked directly above the REUSED SceneGallery "Recent Scenes" strip, so it reads as one cohesive module. Hidden entirely until total>=3 scenes.
- Placement per user: SceneShowcase added to the Community DISCOVER tab (above CommunityPanel). The Vehicles feed keeps its existing standalone Recent Scenes strip unchanged.
- Verified: endpoint picks most-reacted (seeded Mazda RX-7 w/ 3 hearts over newer Honda NSX; total 5); Discover renders hero + strip cohesively (incl. a real user's live neon-scene Jeep). Seed records + reactions cleaned up.

## Scenes of the Week refactor — top 3 + winner notification + scene popout (2026-07-22)
- Backend: GET /community/scene-of-week now returns {scenes: [top 3], total}. Ranked by reactions in the last 7 days (ties broken by newest created_at), filled with newest scenes when fewer than 3 reacted ones exist. _SCENE_PROJ now includes user_picture. Shows as few as 1 scene (threshold dropped from >=3).
- Backend: new notify_scene_of_week() + _maybe_notify_scene_winner() nudges the #1 scene driver, deduped once per ISO week (dedupe_key scene_week:{id}:{week}). Fires lazily on Discover load (matches existing spotlight pattern; no scheduler). Skips guest/persona owners.
- Frontend: SceneShowcase.jsx rewritten -> "Scenes of the Week" top-3 grid (Featured badge on #1 only, heart count chip, driver avatar+name). Removed the embedded SceneGallery so Recent Scenes lives ONLY on the Vehicles feed.
- Frontend: new components/ScenePopout.jsx = sprite zoom dialog (mirrors FeedCard image popout). Tapping a scene card (both Scenes of the Week and Recent Scenes) opens it; avatar/name click stops propagation and navigates to the driver's public profile.
- Frontend: SceneGallery.jsx cards now open the popout on tap and show driver avatars next to names.
- Verified (agent): API returns 3 items, correct tie-break by newest, avatars present, winner notif deduped (1 after repeat calls). UI screenshots confirm top-3 grid with Featured badge + avatars, no Recent Scenes in Discover, and scene popout opens with sprite + driver row. Seed data cleaned.

## Unified media popout + inline scene reactions + strip layout (2026-07-22)
- New components/MediaPopout.jsx = single shared popout for vehicle & scene sprites: zoomed image (+ Sprite/Photo toggle when both exist), driver avatar+name (tap -> public profile, stops propagation), and an inline ReactionBar so drivers can heart straight from the popout.
- FeedCard image dialog replaced by MediaPopout (now also shows driver avatar+name + reactions, matching scenes). Passes its shared mode/setMode so card and popout stay in sync. Deleted old ScenePopout.jsx.
- SceneShowcase "Scenes of the Week" reworked into a horizontal scroll strip that mirrors Recent Scenes (same w-36 cards) instead of the 3-col grid; keeps Featured badge on #1 + heart chip + driver avatar.
- MediaPopout derives display mode each render (sprite if available else photo) to avoid stale init when opened with a null item.
- Verified (agent, preview): strip layout renders; scene popout shows image + driver + inline reactions and heart toggles live (2->3, persisted); feed card popout shows Sprite/Photo toggle + driver + reactions. Seed data + test reactions cleaned.

## Real-time reaction sync between card and popout (2026-07-22)
- ReactionBar now accepts optional onChange(counts, mine) and re-syncs its internal state from controlled counts/myReaction props (JSON-compared to avoid clobbering optimistic updates). Backward compatible for all existing usages.
- FeedCard lifts reaction state (reactions/my_reaction) and shares it with both the card-front ReactionBar and the MediaPopout, so reacting in either place updates the other instantly.
- MediaPopout accepts reactions/myReaction/onReactionChange overrides and forwards them to its ReactionBar.
- SceneShowcase & SceneGallery update both the scenes list and the open popScene on reaction, so the Scenes-of-the-Week heart chip updates live.
- Verified (agent, preview): hearted the Taycan in its popout -> card chip updated to 1 immediately on close. Seed data + test reactions cleaned.

## App-wide reaction sync across all locations (2026-07-22)
- New context/ReactionsContext.jsx = global reaction store keyed by `${targetType}:${targetId}` (ReactionsProvider wraps the app in App.js). Server was already consistent; this keeps every on-screen copy in sync client-side.
- ReactionBar now reads/writes this store (falling back to its initial props until an entry exists), so the SAME vehicle/scene shown in the feed grid, Recent Scenes, Scene of the Week and any popout all reflect the same counts + my_reaction instantly after a react — no refresh, no per-component drift.
- SceneShowcase heart chip reads the store too. Removed the now-redundant per-component onReactionChange/lifted-state plumbing from FeedCard, SceneShowcase, SceneGallery and MediaPopout.
- Verified (agent, preview): hearted a scene in its Scene-of-the-Week popout -> SoW card chip = 1 AND the same record's feed-card reaction bar = 1 after switching tabs, with no reload. Seed data + reactions cleaned.

## Reaction store seeding on fetch (2026-07-22)
- ReactionsContext gained seedReactions(records, targetType="vehicle") — first-write-wins batch seed that never clobbers an existing entry.
- Feed list (FeedPage load), Recent Scenes (SceneGallery) and Scenes of the Week (SceneShowcase) now seed the store when their data arrives, so counts are already unified on first paint even when two lists loaded seconds apart (no tap required). Effects depend on the stable seedReactions ref to avoid refetch loops.
- Verified (agent, preview): a seeded Porsche 911 with 2 hearts showed "2" on BOTH its feed-card reaction bar and its Scene-of-the-Week chip with no clicks/refresh. Seed data cleaned.

## Fix: color/gradient sprite backgrounds now fill the whole frame (2026-07-22)
- Root cause: services/sprites.py _pad_to_square filled the square padding with the render's corner-average color, which was white when the AI left light margins -> white bars (horizontal or vertical depending on the photo's orientation). The result slider also letterboxed the square sprite.
- Backend: _pad_to_square now fills padding with the EXACT chosen background — solid hex for color mode, a reconstructed vertical gradient for gradient mode (row-aligned so portrait renders blend seamlessly); default/scene keep corner-average. finalize_sprite takes the validated `background` (passed from generate_sprite). Added _hex_rgb/_bg_canvas helpers.
- Backend prompt (backgrounds.py): color & gradient clauses now demand the background fill the ENTIRE frame edge-to-edge as a SQUARE 1:1 composition with NO white borders/margins/panels/letterbox.
- Frontend: BeforeAfterSlider images + ResultView sprite are now aspect-square (max-w-md) so a square sprite fills with no cream (bg-muted) letterbox bars.
- Verified: unit test (color pad = exact hex on all corners; gradient pad = correct top/bottom; default unchanged; square untouched) AND real AI end-to-end — color sprite 1024² with purple corners (intended edge vignette), gradient sprite 1024² blue->navy top/bottom, both edge-to-edge with no white bars.

## Sprite angle now follows the submitted photo (2026-07-22)
- Removed type-specific camera-angle logic in services/ai.py (_SPRITE_SIDE_PROFILE, _SPRITE_TOP_HERO and the branching in _sprite_angle_clause). The function now returns a single clause instructing the AI to match the SAME camera angle/orientation/viewpoint as the vehicle in the reference photo (no forced 3/4 front / side / top-hero per type).
- All other sprite rendering rules (cel-shaded pixel-art style, ~85% centered framing, glass, mirrors, backgrounds) are unchanged.
- Verified: real AI run on a pure side-profile Lamborghini photo now produces a side-profile sprite (previously the default 'Car' type forced a 3/4 front angle). Style/framing preserved.

## Sprite angle: explicitly preserve left/right facing (2026-07-22)
- User saw the AI mirror a side-profile vehicle (left->right). Strengthened _sprite_angle_clause to explicitly preserve the exact LEFT/RIGHT facing direction and forbid mirroring/flipping/reversing, on top of matching the photo's camera angle.
- Verified: 2 real AI runs on a left-facing Lamborghini photo both produced left-facing sprites (no flip). Style/framing/background unchanged.

## Sprite fidelity clause for exact vehicle matching (2026-07-22)
- Added a fidelity_clause to generate_sprite: reproduce the SPECIFIC vehicle in the photo (not a generic model) — exact body shape/proportions/stance, exact paint colour & finish (gloss/matte/metallic/two-tone), and distinctive details (wheel/rim design, spoiler/body kit, roof type, grille, head/taillight shapes); don't add/omit features; omit license-plate text.
- Explicitly instructs to keep everything in the SAME cel-shaded pixel-art style — stylised, NOT photorealistic — so styling is unaffected.
- All other rules (style clause, angle/facing, framing, glass, mirrors, background) unchanged.
- Verified: real AI render of a blue McLaren 570S matched paint, wheels, side intake, skirt, taillights and proportions, kept correct left facing, and retained full pixel-art styling.

## New background option: "From Photo" (environment-inspired scene) (2026-07-22)
- backgrounds.py: added mode "photo" to validate_background ({"mode":"photo"}, no params) and a build_background_clause branch that recreates the real-world environment visible in the reference photo (setting, surroundings, time of day, lighting) as a cohesive cel-shaded pixel-art scene around the vehicle — square 1:1 edge-to-edge, no people/text/logos/plates copied, vehicle drawing unchanged. Uses scene-style realistic framing. Padding falls back to corner-average (same as scene/default).
- BackgroundPicker.jsx: added a "From Photo" mode tab (Camera icon), preview swatch and description; pick() emits {mode:"photo"}. No extra controls needed.
- Verified: real AI render (blue McLaren) recreated the photo's building/lot environment in matching pixel-art style with correct color/wheels/left-facing, square edge-to-edge; validate/clause unit-checked; UI shows and selects the new tab on /scan.

## Privacy: automatic license-plate blurring + plate-text obfuscation in sprites (2026-07-22)
- Plate detection folded into the EXISTING recognize_car vision call (no extra AI call / cost / latency): added a "plate_boxes" field (array of normalized {x0,y0,x1,y1} 0..1) to its prompt/schema.
- ai.py: sanitize_plate_boxes() clamps the boxes; blur_plate_regions() pixelates those regions on the full-res photo with PIL (no AI), with an ~8% pad; safely returns the original on any miss/failure so a scan never breaks.
- scan.py worker now stores/displays the plate-blurred original (original_image) while still generating the sprite from the un-blurred photo (so the AI can render plate colours while obscuring characters).
- Sprite prompt (ai.py fidelity_clause): now renders any text/decals/badges/livery lettering faithfully EXCEPT the license plate — plate drawn in correct shape/colours/position but characters obscured (illegible/scrambled). "From Photo" background clause updated to obscure only plate characters and not reproduce recognizable people (other text allowed).
- Verified: real recognize_car returned a plate box for a BMW; blur pixelated exactly that region; backend healthy. Applies to newly scanned vehicles only.

## Fix: plate text still legible in sprites -> reliable detection + sprite from blurred source (2026-07-22)
- Problem: sprites still rendered readable plates (e.g. "9GY8232") because (a) the sprite was generated from the UN-blurred photo, and (b) the free-form {x0,y0,x1,y1} "fractions" plate_boxes format was unreliable — the model sometimes returned unnormalized coords (e.g. y=5352) which got rejected, so no blur applied.
- Fix 1 (reliability): recognize_car now requests Gemini's native box_2d = [ymin,xmin,ymax,xmax] on a 0-1000 grid. sanitize_plate_boxes parses box_2d (÷1000), bare 4-lists, and legacy dicts. Verified reliable across 3 plate photos (VW, OUTATIME, BMW).
- Fix 2 (deterministic): the sprite is now generated from the plate-BLURRED photo (stored_b64), so the model never sees the real plate characters and cannot copy them — it still draws a plausible plate shape/colour from the pixelated region. Blur pad widened 0.08 -> 0.12.
- Verified end-to-end on a readable-plate VW Golf ("B 117 X1A"): plate_boxes parsed correctly, source photo pixelated, and the resulting sprite's plate is illegible (was fully legible before). Applies to newly scanned vehicles.

## OpenAI moderation added as safety layer (pending account billing) (2026-07-22)
- moderate_scene_prompt is now two-layer: (1) OpenAI omni-moderation-latest for content SAFETY, then (2) existing Gemini check for RELEVANCE. Both fail OPEN on error so a scan is never blocked by an outage.
- Added OPENAI_API_KEY to backend/.env and core/config.py; _openai_moderation_flagged() calls https://api.openai.com/v1/moderations via httpx.
- STATUS: code verified working (auth OK), but the provided OpenAI key returns persistent HTTP 429 "Too Many Requests" (no rate-limit headers) => the OpenAI account has no active billing/quota. The endpoint is free but OpenAI requires billing set up to allow API access. Until billing is enabled, the OpenAI layer fails open and the Gemini layer handles moderation (verified: Gemini correctly rejects nsfw/gore/hate/off-topic/gibberish). Once the account has quota, the OpenAI layer activates automatically with no code change.

## OpenAI moderation now ACTIVE (billing enabled) (2026-07-22)
- User enabled billing on the OpenAI account; /v1/moderations now returns 200.
- Verified end-to-end: OpenAI layer flags nsfw (sexual), gore (violence), hate -> rejected; Gemini layer still catches off-topic ("change the vehicle") and gibberish; clean scenes pass both. Two-layer moderation (safety via OpenAI + relevance via Gemini) fully operational.

## Branded PixelGarage plate replaces obscured plate in sprites (2026-07-22)
- fidelity_clause updated: instead of rendering the license plate as an illegible pixelated smudge, the sprite now REPLACES the registration characters with the clean stylised text "PIXELGARAGE" (branded plate), keeping the plate's shape/colours/position. Real number never seen (sprite still generated from the plate-blurred photo) or shown.
- Stored original photo still gets the pixelated plate blur (privacy) — only the sprite gets the branded plate.
- Verified: real render of a VW Golf shows a legible "PIXELGARAGE" plate in place of the real one. Applies to newly scanned vehicles.

## Stylized branded PixelGarage plate (colors + logo, shape-adaptive) (2026-07-22)
- fidelity_clause plate design upgraded: keep the real plate's outline/size/aspect/shape/mounting position (adapts to US wide, EU long, square/JDM, motorcycle plates) but restyle the FACE as a PixelGarage plate — cream/off-white base, thin terracotta-orange border, bold terracotta-orange "PIXELGARAGE" text (stacked "PIXEL"/"GARAGE" when short/square), and a small pixel-art garage emblem (house + terracotta roll-up door, matching the app logo) at the left like a registration seal. Real number never shown. Stays cel-shaded pixel-art.
- Verified: real renders — VW Golf shows single-line PIXELGARAGE + emblem on a wide plate; BMW shows stacked PIXEL/GARAGE + emblem on a compact plate (shape-adaptive confirmed).

## Exact logo + exact brand colors on the PixelGarage plate (2026-07-22)
- Bundled the app logo at backend/assets/pixelgarage_logo.png; get_pg_logo_b64() loads+caches a ~256px PNG.
- generate_sprite now passes the logo as a SECOND reference image (same call, ~fraction-of-a-cent extra input tokens, NO new AI call). logo_clause instructs the model to reproduce that exact logo at the left of the plate like a registration seal (falls back to a described emblem if the asset is missing).
- Plate now uses EXACT sampled hex: cream base #FBEFD9, terracotta border + text #E2744F, dark brown text outline #4D3939. Still shape-adaptive (stacks PIXEL/GARAGE when short/square) and cel-shaded.
- Verified: real VW render shows the actual PixelGarage garage emblem + PIXELGARAGE text in exact brand colors. Applies to newly scanned vehicles.

## Moderation: no-people rendering + OpenAI photo moderation (2026-07-22)
- generate_sprite prompt now forbids ANY people/humans (drivers, passengers, pedestrians, bystanders; seats left empty) in both sprites AND scenes; ANIMALS explicitly allowed. Verified: neon parking-garage scene rendered with no people (a cat appeared - animals OK).
- Added openai_moderate_image_flagged() (omni-moderation image_url input) on the SUBMITTED photo. Runs in the scan worker before recognition; if flagged, the job is set to error ("This photo can't be used...") and the reserved scan quota is refunded. Fails open on error. This is in ADDITION to the existing Gemini relevance gate (recognize_car -> vehicle_type=None rejects non-vehicles).
- Verified: safe car + benign beach photos pass image moderation; endpoint returns results without error (text NSFW/gore already confirmed flagged earlier).

## AI call review — P1/P2 optimizations (2026-07-22)
- Added TEXT_FAST_MODEL="gemini-3.5-flash" (config). Verified via integration_expert + empirical test that gemini-3.5-flash, .with_params(temperature=...) and extra_body generationConfig.response_mime_type=application/json all work through emergentintegrations.
- P1 (cheaper model for lightweight calls): moderate_scene_prompt relevance check -> gemini-3.5-flash; generate_vehicle_blurb -> gemini-3.5-flash. (generate_vehicle_blurb is already lazy/cached via stored vehicle_blurb; only the fallback path now uses Flash. generate_vehicle_info stays Pro but is Mongo-cached.)
- P2 (determinism + JSON reliability): recognize_car and generate_vehicle_info now use temperature=0.2 + response_mime_type application/json; moderate_scene_prompt uses temperature=0.1 + JSON mime. Reduces field drift and JSON parse failures (extract_json kept as backstop).
- Verified end-to-end: recognize returns valid JSON + correct plate box; scene mod allows clean / rejects nsfw (OpenAI) + off-topic (Flash); blurb quality intact on Flash; vehicle_info returns 8 specs/summary/3 facts. Backend healthy.
- P3 (sprite prompt length/priority) intentionally deferred per user — to revisit next.

## 2026-07-21 — Vehicle of the Week: expanded to 33 categories (+ body-type support)
- `backend/spotlights.py` catalogue grown 10 → 33. New matcher kinds: `body` (matches the free-text `body_type` field) and `age` (year-band, min/max years old).
- Marques (9): JDM, German, Italian, Supercar/exotic, + American, British, French, Korean, Swedish (imported from badges.py sets).
- Vehicle types — one per canonical type (13): Motorcycle, Scooter, Bicycle, Truck, Van, Bus, Boat, Utility (Heavy Machinery), Tractor, Recreation (Powersport), Airplane (Aircraft), Helicopter, Train. (Car is represented via the body/marque/fuzzy categories.)
- Body styles (6, via `body_type`): SUV, Coupe, Drop-Top/convertible, Hot Hatch, Wagon, Pickup.
- Fuzzy/age (5): EV, Kei (curated models), Classic (≥25y), + Youngtimer (15–24y), Fresh Off the Lot (≤1y).
- Verified: 16-case matcher unit test all-pass; `/spotlight/active` serves correctly. No frontend change needed (card reads label/blurb/progress). Deterministic weekly rotation `week % 33`.

## 2026-07-21 — Home reorg: grouped Seasonal + Daily/Weekly sections
- Restructured Home per design blueprint (`/app/design_guidelines.json`). Order: StreakRiskBanner → HomeBanner → **Seasonal** section → **Daily & Weekly** section → CTA tiles (WeeklyChallenge moved up from below the tiles).
- New `SectionHeading` + `RevealSection` (`components/SectionHeading.jsx`): VT323 eyebrow + Fredoka title + lucide icon; reduced-motion-safe fade/slide-up via framer-motion `whileInView`.
- `SeasonalSection.jsx` ("What's in Season"): owns the `/hunts/active` fetch; renders a 2-col grid (HolidayHunt primary + Spotlight secondary) when a hunt is active, else the always-present Spotlight full-width. `HolidayHunt.jsx` refactored to presentational (`{hunt}` prop, `h-full`). `SpotlightCard.jsx` → icon-left responsive layout, `h-full`.
- `DailyWeeklySection.jsx` ("Daily & Weekly", logged-in only): 2-col grid of DailyQuests + WeeklyChallenge (added `className` passthrough to WeeklyChallenge for `h-full`).
- Semantic tokens only; amber(primary)/teal(secondary) balanced across the two seasonal cards. Verified both states via screenshots (off-season full-width spotlight; Christmas override → 2-up hunt+spotlight).

## 2026-07-21 — Seasonal engagement suite: Hunts, Seasonal Leaderboards, Vehicle of the Week
All three hook the single collect-evaluation site in `routes/garage.py` (guarded by newly-collected), exclude guests, and thread new XP terms through `services/leveling.py:compute_xp` + `services/gamification.py:apply_badges`.

**Seasonal Leaderboards** (ephemeral)
- `holidays.py`: `active_window_range()` + `_window_dt()` resolve concrete UTC start/end for the active window (handles wrap); `SEASONAL_METRIC` maps holiday→"hauls"/"miles".
- `GET /api/community/seasonal-leaderboard` → `{active:{id,label,metric,ends_at,board[5],me}}` or `{active:null}`. Aggregates car_records (count) or routes ($sum distance_km) filtered by `created_at` in-window. Resets automatically (only queries current window).
- Frontend: festive board card in `CommunityPanel.jsx` above Leaderboards (only when active). Verified via override + seeded record ("Halloween Hauls").

**Holiday Hunts**
- `hunts.py` (HUNT_DEFS for halloween/christmas/stpatricks/holi/diwali) + `services/hunts.py` (`get_active_hunt`, `evaluate_hunt`, per-step counters, `hunt_state` on user, `hunts_completed` bump on completion). `GET /api/hunts/active`.
- Reward: reusable `holiday_hunter` badge (badges.py) + 75 XP/completion. Completion notification.
- Frontend: `HolidayHunt.jsx` multi-step card on Home. Verified full flow via override + seeded collects (badge + progress + Complete state).

**Vehicle of the Week**
- `spotlights.py`: deterministic weekly rotation by ISO week (`active_spotlight`), 10 categories incl. fuzzy **Kei** (curated `KEI_MODELS` make+model keywords) and **Classic** (earliest year ≥25 yrs old). `matches_spotlight`.
- `services/spotlights.py`: `get_active_spotlight` (weekly progress), `evaluate_spotlight` (weekly `spotlight_progress` + all-time `spotlight_hits`). `GET /api/spotlight/active`.
- Reward: reusable `spotlight_spotter` badge + 30 XP/matching collect.
- Frontend: `SpotlightCard.jsx` on Home. Verified via live "EV of the Week" + seeded Tesla collect (badge + "1 spotted").

New routers registered in `server.py`: `hunts_router`, `spotlights_router`. Demo account test data cleaned + badges recomputed after each verification.

## 2026-07-21 — Garage Whisperer badge + secret-theme renames
- New badge `garage_whisperer` ("Garage Whisperer", Wrench icon, gold) — earned by warming up the garage (banner tap easter egg). `evaluate_badges` now takes `secret_progress` and awards it from the `garage_warmed` flag; `apply_badges` passes it and is invoked right after a `warm_garage` event so the badge (and XP) land immediately. Added `Wrench` to `BadgeCard` icon map.
- Secret-theme label renames (ids unchanged, so unlock state/CSS intact): Japanese Garage → **Cozy Garage** (`jgarage`), Game Boy DMG → **Retro Ride** (`gameboy`), Arcade Noir → **Getaway Car** (`noir`). Updated `lib/themes.js` labels + backend `THEME_META`.
- Verified: warm_garage now grants `garage_whisperer` (checked in DB); renamed labels render in Settings → Secret. Demo account restored to clean state.

## 2026-07-21 — New secret theme "Japanese Garage" (banner-tap unlock)
- New secret theme `jgarage` (dark) inspired by the Tanaka Motors banner: warm charcoal-brown bg, amber-lantern primary, neon-teal accent, cozy lantern-glow backdrop. Added to `lib/themes.js` (secret) + `[data-theme="jgarage"]` block & `body::after` backdrop in `index.css`.
- Unlock: **tap the Home banner 5× ("warm up the garage")** — each tap plays a new `rev` chiptune SFX + a subtle shake (reduced-motion safe); the 5th fires `fireThemeEvent("warm_garage")`. Implemented in `HomeBanner.jsx`.
- Backend `routes/themes.py`: added `jgarage` to `SECRET_THEMES` + `THEME_META`; new `warm_garage` event sets `secret_progress.garage_warmed`; `_evaluate` unlocks `jgarage` from that flag (guests excluded, admins auto-unlocked).
- Verified: API unlock idempotent; full UI flow (5 taps → unlock toast → selectable in Settings → theme renders). Demo account state restored to clean afterward.

## 2026-07-21 — Time/holiday-responsive Home greeting + April Fools prank gag
- `lib/homeBanner.js`: added `resolveGreeting({holidayId,holidayLabel,firstName,now})`. Holidays win with ONE message for the whole window (16 holiday greetings incl. aprilfools); otherwise copy follows the time bucket (dawn/day/sunset/night) with distinct badge + title + subtitle.
- `HomeBanner.jsx`: badge/title/subtitle now driven by `resolveGreeting` (was hardcoded "Rev up / Welcome back").
- `ScanPage.jsx`: subtle one-day April Fools gag (`data-testid="april-fools-gag"`) — dismissible "Rubber Duck Protocol" callout, shown only while the `aprilfools` holiday is active (respects `PG_HOLIDAY_OVERRIDE`) and once per year via localStorage `pg-april-gag`.
- Verified via override screenshots: holiday greeting + gag render on Apr-1 sim; time-of-day greeting ("Rev up") shows when no holiday active; override removed after.

## 2026-07-21 — Added April Fools' Day holiday (full parity)
- New holiday `aprilfools`, active only **April 1** (`_FIXED (4,1,4,1)`), added to `HOLIDAYS` (effect confetti, region Global) in `backend/holidays.py`.
- Badge `hol_aprilfools` ("Prankster's Parade", PartyPopper, gold) in `backend/badges.py` — counts toward Globetrotter.
- Theme `aprilfools` (light, season) in `lib/themes.js` (playful magenta/cyan/yellow) + `HOLIDAY_EFFECT: confetti`; CSS `[data-theme="aprilfools"]` variable block + festive tiled app background in `index.css`.
- Banner set: `public/banners/holidays/aprilfools/{dawn,day,sunset,night}.webp`, generated as **edits of the exact base Tanaka Motors scene** (per requirement) with prank decorations (googly-eyed lanterns, jester bunting, rubber chicken, "SALE ¥1" gag, jester-hatted mechanic, confetti); registered in `HOLIDAY_BANNERS`.
- Verified via `PG_HOLIDAY_OVERRIDE=aprilfools` (temporary): theme, confetti, background pattern, and banner all render; override removed afterward. Auto-applies on Apr 1 like other holidays.

## 2026-07-21 — Admin Holiday Calendar tab + Mid-Autumn priority fix
- Added `holiday_calendar(year)` to `backend/holidays.py`: chronological windows for a given year, resolving variable holidays from the per-year tables so the calendar auto-refreshes annually; entries whose tables have run out are flagged `known:false` (TBD).
- New admin endpoint `GET /api/admin/holiday-calendar?year=` (require_admin) returns holidays (with date labels, region, effect, priority, active flag), `active_id`, and coverage status.
- New AdminPage "Holidays" tab (`data-testid="admin-holidays"`): year prev/next + "This year", coverage-refresh warning banner, and per-holiday cards (dates, region, effect, priority, "Live now" badge). Chronological order.
- Reordered HOLIDAYS priority so **Mid-Autumn (priority 12) wins over Oktoberfest (13)** on the Sep 23–27 overlap (was reversed).
- Verified: endpoint tested via cookie-auth curl (2026 + out-of-table 2031 → TBD), screenshot of tab confirmed.

## 2026-07-20 — Personas fully retired (dead code removed)
- User confirmed personas will never be used again. Removed all persona logic from live code:
  - `core/feeds.py`: dropped `persona` from known/route/user filters (kept guest exclusion).
  - `routes/events.py`: deleted `_persona_scope()` (the unused-`user`-arg helper) and its usages; `/events` + `/events/map` now query `{status:active}`; removed the persona 404 guard in `get_event`.
  - `core/digest.py`, `services/notifications.py`, `routes/community.py` (maybe_notify_rarest, _resolve_spotlight_owner), `routes/trips.py` (trending notify): removed `persona` projections/guards, kept `is_guest`/`guest`.
  - Deleted obsolete persona tests `tests/test_demo_personas.py` and `tests/test_trending_route.py`; trimmed old persona assertions in `tests/test_get_route_trending_rank.py` (guest now sees the same live public routes as real users).
- Only unrelated "personal"/"personal watercraft" strings and leakage-guard comments remain. Verified: backend healthy, 39 passed / 3 skipped (empty-DB trending skips).

## 2026-07-20 — Guest persona-gating audit + /map/routes fix (testing_agent verified)
- Audited events + scans + routes for lingering guest persona-gating. Found ONE: `routes/trips.py` `/map/routes` still filtered guests to `persona:True` (also cleaned `_trending_ranked` earlier). Fixed → both use `route_filter(user, {"visibility":"public"})` for all viewers.
- Confirmed clean: events (`/events`, `/events/map`, `/events/{id}` via `_persona_scope` = non-persona for all) and scans (`/feed`, `/map/points`, `/public/scan` via `known_filter`). Dummy scan (`/demo/recognize`) preserved.
- testing_agent (iteration_78): created a real public route + event as the demo user, verified a guest sees them identically across all endpoints, then deleted them (live DB untouched). 15/15 parity + 22/22 regression pass, no issues. New test file `tests/test_guest_live_parity.py`.
- Note: "demo mode" and "guest mode" are the SAME feature (is_guest=true, auth_provider="demo") — no functional difference; "Demo Mode" is just the user-facing name.

## 2026-07-20 — Guest mode follow-up: empty-community states + cleanup
- **Fixed** `routes/trips.py`: `map_routes` and `_trending_ranked` still gated guests to `persona:True` routes (would show nothing). Guests now see live public routes/trending like everyone.
- **Empty-community welcome states** (guests/early visitors no longer hit blank pages): Feed `feed-empty` hero ("The community garage is just getting started" + guest signup nudge / real-user "Scan the first ride"); Garage guest empty-state (added earlier); Map `map-empty` overlay copy. Feed guest banner rewritten from misleading "Sample Community — demo drivers" to honest "You're browsing the live community in read-only demo mode."
- **Cleanup** — deleted obsolete one-off scripts tied to the retired personas/old-guest/demo-showcase flows: `seed_personas.py`, `scripts_gen_routes.py`, `recover_demo_garage.py`, `rerender_showcase.py`, `recomposite_showcase.py`, `demo_route_paths.py`. None were imported at runtime. Kept `demo_assets.py` (live dummy scan), `reframe_transparent.py` (generic sprite migration) and admin QA seeders (`seed_admin_test.py`, `seed_admin_generations.py`).
- **Rewrote** `tests/test_demo_mode.py` for the new model (guest holds no data, reads live community, writes → 403 demo_readonly, dummy scan preserved, real-user writes unblocked). 22/22 pass.

## 2026-07-20 — Guest mode reworked: read-only view of the LIVE app (no personas/clones)
- **New model:** guests browse the SAME real community data every signed-in user sees. No persona data, no demo-account cloning. Write attempts nudge to register.
- Backend `core/feeds.py`: `known_filter`/`route_filter`/`user_filter` now filter identically for ALL viewers (real, non-guest, non-persona). Removed guest `persona:True` special-casing.
- Backend `routes/community.py` `map/points`: removed guest persona+own-scan special case; guests use `known_filter` like everyone.
- Backend `routes/events.py`: `_persona_scope` returns live (non-persona) events for all; `get_event` hides only legacy persona events.
- Backend `routes/auth.py`: removed `_seed_guest` (demo-car/route cloning) + `DEMO_SOURCE_EMAIL`. Guest accounts now hold no data; still `is_guest=True`, read-only via the existing `demo_readonly` middleware (unchanged), and 24h-pruned.
- Frontend `Layout.jsx`: guest clicks on **Profile**/**Settings** (nav menu, desktop + mobile) fire a toast nudge instead of navigating.
- Frontend `GaragePage.jsx`: guest empty-state ("Your garage starts here") with a Create-free-account nudge + "Try the demo scan" link.
- **Preserved:** static dummy scan (`demo_assets.py` + `/demo/recognize`) used only in guest mode; persistent Demo Mode banner; existing write-nudges (reacts, host event, save route, edit profile) which already show toasts.
- Verified: guest feed/map/stats/leaderboards/events → 200; guest write (react) → 403 `demo_readonly`→toast; guest Garage empty-state + Profile nav nudge render; real user (demo@pixelgarage.app) reads + writes unaffected (422 validation, not 403).

## 2026-07-20 — Reverted interrupted guest-demo rebuild (cleanup)
- The prior guest-demo rebuild seed (`seed_guest_demo.py`) was interrupted mid-run; it had written exactly ONE persona set before stopping: user "Pixel Pete" (`persona_afa9ccf58d`) + 1 vehicle + 1 route + 1 event. No rogue seed process was running.
- **Cleanup (user-approved):** deleted all `persona: true` artifacts (0 reactions, 1 event, 1 route, 1 car_record, 1 user) in dependency-safe order. Verified 0 dependents in event_interest/checkins/reports/scan_events/notifications/user_sessions.
- Deleted the attempted-rebuild source file `/app/backend/seed_guest_demo.py`. Kept `demo_route_paths.py` (shared by seed_personas/recover_demo_garage/scripts_gen_routes).
- **Kept** the event persona-gating edits in `routes/events.py` per user (option a) — harmless with no persona data, hides persona events from real users.
- **Final DB baseline:** 2 users only (Demo Driver `demo@pixelgarage.app`, Founder `darkeyedjunco510@icloud.com`); 0 car_records, 0 routes, 0 events, 0 persona users. Static `demo_assets.py` guest scan untouched.
- Verified: `/api/events`, demo login, guest demo session all 200; landing page loads.

## 2026-07-20 — Chroma key switched to magenta (fixes green cars + window bleed)
- ROOT CAUSE of two real-world failures: the chroma-GREEN key erased green car bodies (subject shares the key colour) and let green foliage bleed through glass survive as enclosed blobs. Switched the whole pipeline to a **magenta (RGB 255,0,255) chroma key** — vehicles/reflections are never magenta.
  - Prompt (services/ai.py): render on flat magenta bg AND render all glass as OPAQUE tinted panels (never see-through), so no key colour leaks through windows.
  - Keying (services/sprites.py `green_screen_cutout`): per-pixel key on `min(R,B)-G` with despill — strips the backdrop and any leaked key colour, while sparing every common car colour (green, blue, red, white, silver, purple). Verified via synthetic tests (all bodies preserved; magenta window-bleed removed) and one real re-forge (HTTP 200).
- Existing green/blue sprites can be repaired with the Re-forge button (re-runs the magenta pipeline).


- Added an auto "suspect sprite" detector (`_sprite_suspect` in services/sprites.py): flags a cutout when its largest border-disconnected transparent hole exceeds 35% of the vehicle bbox (i.e. an erased body). Small enclosed gaps (bike wheels, windows) stay well under, avoiding false alarms. Stored as `sprite_suspect` on the record and returned by scan + regenerate. Results page shows a nudge banner ("This sprite looks incomplete — try re-forging") with an inline Re-forge when flagged.
- Removed the duplicate "Download Sprite" button from the scan Results page (Share Sprite covers it).
- BUG FIX (green vehicles rendering blank/white): `green_screen_cutout` (services/sprites.py) keyed out *every* green-dominant pixel, so a genuinely green car body was erased along with the chroma background. Rewrote it to remove only green **connected to the image border** (border-seeded PIL flood fill) — a vehicle's dark cel outline encloses interior paint, so green cars keep their colour. Color-agnostic; non-green subjects unaffected. Also fixed a latent read-only `Image.fromarray` bug (needs `.copy()` for floodfill). Verified with synthetic green + red tests.
- NEW `POST /api/garage/{id}/regenerate-sprite` (owner-only): re-forges the sprite from the stored original photo through the corrected keying, preserving the current background. Handles both data-URL and remote-URL originals. Verified end-to-end (HTTP 200, fresh sprite).
- Added a **Re-forge** button on the scan Results page, alongside Scan Again / Collect / Collect & Scan Another (non-guest, with a confirm). (Initially placed on the vehicle-info overlay, then moved per user preference.)

## 2026-07-19 — Snap sharing polish
- `/s/:id` share landing page now renders the branded Snap (Polaroid) as its hero image instead of the raw sprite (OG already used it).
- Tightened the frame's branding block: `pixelgarage.net` tucked directly under the logo/wordmark, sitting close to the card bottom.
- Share menu item renamed "Download Polaroid" → "Download Snap" (avoid the trademarked term in user-facing copy).


- NEW branded pixel-art "Polaroid" for shared sprites: the sprite (on its background) framed in a cream instant-film card with dark edge + coral hairline, pixel corner blocks, caption (make/model in Fredoka, year·type in VT323), the real header logo + "PixelGarage" wordmark, and `pixelgarage.net` beneath — with a subtle tilt + soft shadow on warm paper. Rendered server-side with PIL (`_render_polaroid` in routes/share.py). Bundled Fredoka + VT323 TTFs and the header logo in backend/assets.
- Endpoint `GET /api/s/{share_id}/polaroid.png`; the OG/Twitter preview on the share page now uses the Polaroid (996-based → 1140×1420).
- Share flow upgraded (`ShareSpriteButton`): native share sheet WITH the Polaroid image file on mobile; a desktop menu with Copy link / Download Polaroid / Share on X / Facebook / WhatsApp. Wired into the scan Result screen and the vehicle detail overlay (existing share buttons replaced).
- Verified: Polaroid renders (screenshot approved by user), OG dimensions updated, desktop share menu opens on vehicle detail (screenshot).

## 2026-07-19 — Fuzzy radius circles + drawer-swipe fix
- FUZZY RADIUS CIRCLE: obscured locations now render a dashed ~500m theme-colored circle around the pin so the approximate-area intent is obvious. Added on the event-creation map (`EventLocationPicker`, event-pin color), the scan capture map (`LocationPicker`, primary color), and the main `MapPage` for both obscured scans and obscured events. `/events/map` now returns `precision`; added shared `themeColor()` helper in mapUtils (resolves CSS var → concrete hsl for Leaflet SVG paths).
- DRAWER SWIPE FIX: the event-creation map inside the mobile bottom Drawer no longer closes the drawer when you pan the map — added `data-vaul-no-drag` to the map container (vaul 1.1.2 honors it via `.closest('[data-vaul-no-drag]')`).
- Verified: fuzzy circle renders on the event form (screenshot); `/events/map` returns precision + fuzzed coords via curl. Drawer fix uses the canonical vaul mechanism (mobile-gesture, not exercised by desktop automation).

## 2026-07-19 — Consolidated event Location box + Exact/Fuzzy precision
- Merged the two location inputs into a SINGLE "Location" box. The one search field is a typeahead that doubles as the disambiguation chooser (rich rows: bold city/state label + full address, viewport-biased), places the map pin on select, shows the picked place + address line, and supports "drop a pin on the map" + drag (reverse-geocoded). Removed the old separate "Exact address" box + Find button.
- NEW Exact/Fuzzy public-location toggle (like scans). Default seeded from Settings `defaultPrecision` (then event value on edit). Backend `_apply_precision()` in events.py: obscured → `fuzz_coord` (~500m offset, 3-dp round) + drops the street address; exact → verbatim. `EventLocation.precision` added to schema; create + update apply it.
- Verified: backend via curl (exact verbatim, obscured fuzzed + address null); frontend 7/7 via testing_agent (iteration_77) incl. settings default, WYSIWYG persistence, and fuzzy hiding the address in UI + storage.

## 2026-07-19 — Viewport-biased geocoding
- `/geo/search` now accepts optional `viewbox` ("west,north,east,south") + `bounded` (0=prefer, 1=restrict), forwarded to Nominatim. The event map reports its current bounds (`ViewportReporter` on moveend/zoomend) up to EventForm, which passes them as a soft viewbox on BOTH the place search and the address "Find". Result: matches near the visible map area / last-picked city float to the top of the chooser. Verified: "350 Fifth Avenue" top hit moves from Ottawa (unbiased) to a NY-area match when biased to an NYC viewport.

## 2026-07-19 — Address disambiguation chooser
- The event-form "Find" now shows a **match chooser** when the geocoder returns several results: each row shows a bold City/State/Country label (via `placeLabelFromAddress`) with the full address beneath, so users pick the exact place instead of an auto-chosen (possibly wrong) top hit. Single match auto-pins; zero shows the not-found toast. Selecting a match places the pin (WYSIWYG). Testids: `event-address-results`, `event-address-result-<i>`.

## 2026-07-19 — Event location entry: WYSIWYG map picker + robust address lookup
- ROOT CAUSE of "exact location not persisting": `EventForm.submit()` silently re-ran `/geo/search` on the typed address and overwrote the chosen coords with `hits[0]` — for ambiguous addresses this landed the pin in the wrong city with no way to see/fix it.
- FIX: submit now saves the exact pin coordinates shown on the map (WYSIWYG) — no re-geocode, no fallback. Verified: POST response coords == GET detail coords bit-exact across search-pick and address-find flows (iteration_76, 6/6 PASS).
- NEW: interactive Leaflet map in the event form (`EventLocationPicker.jsx`) — click to drop / drag to fine-tune the event pin; drag/click reverse-geocodes (zoom=18) to keep name+address in sync. "Or drop a pin on the map" reveals the map without searching.
- ROBUST ADDRESS: exact-address field gets a "Find" button (or Enter) that geocodes with clear feedback — success on 1 hit, "closest match, drag the pin" on multiple, error on none. `/geo/reverse` now takes an optional `zoom` (3-18, default 10) so existing city-label callers are unaffected.
- Added an sr-only DialogDescription to silence a pre-existing Radix a11y warning.

## 2026-07-19 — "Starting soon" check-in reminder
- New fast (5-min) engagement loop `_checkin_reminders()` in `core/digest.py`: ~15 min before an event's next occurrence, everyone who marked Interested gets a "Starting soon — check in!" notification (type `event`, icon `MapPinCheck`, link to the event). Dedupe per event+occurrence-minute; recurrence-aware. Runs alongside the existing daily engagement scheduler via a second asyncio task.
- Added `notify_event_starting()` in `services/notifications.py`; registered `MapPinCheck` icon in NotificationBell.
- Verified: fires once (dedupe), skips far-future events (direct DB test).

## 2026-07-19 — Event Check-ins V1 + event-creation badges + "Happening Now"
- CHECK-INS V1: New `event_checkins` collection. `POST /api/events/{id}/checkin` (window: 1h before start → end; geofence 1km → `verified:true`, out-of-range still allowed as `verified:false`; dedupe by event_id + occurrence_date) and `DELETE /api/events/{id}/checkin`. `GET /api/events/{id}` + list now return `can_checkin`, `is_happening`, `occurrence_date`, `checkin_count`, `is_checked_in`, and up to 8 `checkins[]` avatars. Social feed surfacing intentionally excluded per user.
- GAMIFICATION: added tiered badges — hosting (`host_1/5/10`) and check-ins (`checkin_1/5/15`). `evaluate_badges()` now takes `events_created` + `checkins`; `apply_badges()` counts them. Host badge awarded on event creation, check-in badge on first check-in (both sticky). New lucide icons registered in BadgeCard.
- UI: EventDetail check-in section ("I'm here"/"You're here", verified shield on avatars, live count). EventsPanel "Happening Now" strip pinned atop Upcoming (deduped from grid). EventCard "Live" pill when `is_happening`.
- Verified: backend via curl (verified/unverified/dedupe/uncheckin/cleanup); frontend 8/8 via testing_agent (iteration_75).

## Trim surfaced across app + blurb on Scan Results (2026-07-19)
- AI already returned `trim` in `recognize_car`; now persisted and displayed end-to-end.
- Backend: added `CarRecord.trim` (models/schemas.py); `scan.py` persists `trim` from the AI response (hidden when blank/unknown). `demo_assets.py DEMO_SCAN_CAR` now includes `trim:"GT"` + a `vehicle_blurb` so the demo scan showcases both.
- Frontend: new `formatTrim(item)` helper in `lib/mapUtils.js` (filters unknown/n-a/none/null/empty).
  - `ResultView.jsx`: Trim stat tile in the stat grid (between Model and Year) + renders the vehicle-specific `vehicle_blurb` as an italic left-border blockquote (`data-testid=result-vehicle-blurb`).
  - `VehicleInfoOverlay.jsx`: trim segment (`info-trim`) appended to the year · color/livery line, only when present.
  - `Gallery.jsx` (`gallery-trim-<id>`) & `FeedCard.jsx` (`feed-trim-<id>`): trim appended to the sub-line, only when present.
- User choices: trim HIDDEN when blank; Trim shown as a tile alongside existing tiles.
- Verified: testing agent iter63 — backend 2/2, frontend 7/7 PASS (demo endpoint returns trim=GT + blurb; overlay/gallery/feed correctly hide trim when absent across 8 garage vehicles + 10 feed cards; 0 console errors). Fixed a transient ResultView JSX/ReferenceError during dev.

## Trim filter facet — Garage + Community feed (2026-07-19)
- Added a "Trim" filter facet (Award icon) to the vehicle tab of BOTH My Garage and Community feed, mirroring the existing Traits/Livery-Color facets. Appears only when ≥1 in-scope vehicle has a trim; includes an "Any trim" option; combines with search + other filters; active-filter chip + reset supported.
- Backend garage.py: `GET /garage` now accepts `trim` param (exact match; `__any__` = has any trim); new `GET /garage/trim-counts` (declared before `/garage/{record_id}`).
- Backend community.py: `GET /feed` now accepts `trim` param; new `GET /feed/trim-counts`.
- Frontend GaragePage.jsx & FeedPage.jsx: filterTrim/trimCounts/trimTotal state, trim-counts fetch, trim param threaded through load()/loadMore, Trim section in the filter-sort menu, activeCount includes trim.
- Seed: set trims on 5 demo@pixelgarage.app vehicles (911 GT3=GT3, Supra=GT, F-150=Raptor, Wrangler=Rubicon, Model S=Plaid) so the facet is visible in garage, demo clones, and community feed.
- Verified: testing agent iter64 — backend 4/4 + frontend 6/6 PASS (section renders on both pages, filtering narrows to correct vehicle, chip shows/clears, 0 console errors). Absence path is code-guarded by `trimEntries.length > 0`.

## 4 new vehicle types: Bicycle, Scooter, Utility, Recreation (2026-07-19)
- Promoted 4 categories out of "Other" into first-class vehicle types with full support (existing "Other" records left as-is, no migration).
  - Bicycle (pedal cycles), Scooter (kick/electric scooters + mopeds/Vespa), Utility (forklifts, excavators, bulldozers, loaders, skid-steers/Toro, cranes), Recreation (golf carts, side-by-sides/UTVs, ATVs, snowmobiles, jet skis, go-karts).
- Recognition (`services/ai.py`): `vehicle_type` enum expanded to 15 values + explicit classification rules per new type; farm Tractor stays distinct from Utility.
- Badges (`badges.py`): added tiered per-type badges (bicycle/scooter/utility/recreation → Spotter/Collector/Fanatic at 1/5/15). `types_all` now requires all 15 types; `_secret_badges` land set updated. Total badges 131.
- Traits (`vehicleTraits.js`): distinct trait sets for scooter (Electric/Moped/Kick/Commuter/Retro…), utility (Industrial/Heavy-Duty/Construction…), recreation (Off-Road/Snow/Water/Sporty…); bicycle set already existed. `normalizeType()` maps new type strings + keyword synonyms (forklift/excavator→utility, golf cart/UTV/snowmobile/jet ski→recreation, scooter/moped/vespa→scooter, chopper→motorcycle).
- Icons: TYPE_ICONS on GaragePage + FeedPage → Bicycle:Bike, Scooter:Zap, Utility:Forklift, Recreation:Mountain; BadgeCard ICONS gained Forklift + Mountain. Type filters on Garage & Community feed pick up new types automatically (generic vehicle_type filter).
- Seed: 4 on-brand pixel sprites generated + 4 sample vehicles seeded on demo@pixelgarage.app (Pinarello Dogma, Segway Ninebot, Toyota Forklift 8-Series, Club Car Onward) so the types/badges/traits/filters are visible in garage, demo clones, and community feed.
- Verified: testing agent iter65 — backend 7/7 + frontend 9/9 PASS (labels, sprites, filter menus on both pages, profile badges earned/locked, scooter/utility trait sets, trim-facet regression, 0 console errors).

## Type Explorer (Garage tab + Profile chip + Community breakdown) (2026-07-19)
- Option A — New "Types" tab in My Garage: a checklist grid of all 15 canonical vehicle types (caught = lit + count badge; missing = greyed). Tapping a tile opens a short SPOTLIGHT modal (type blurb, your count, next-badge progress, sprite thumbnails of your catches, "View all in garage" → filters Vehicles tab to that type; empty-state "Scan one" CTA when 0). New: lib/vehicleTypes.js (canonical catalogue + caughtTypeCount/nextThreshold), components/TypeExplorer.jsx. CategoryToggle now takes an optional `options` prop.
- Profile summary chip: "Types Collected" tile shows X/15 (from /garage/type-counts) and links to /garage?tab=types.
- Option C — Community Discover: "Vehicle types across the community" breakdown (per-type counts from /feed/type-counts, rarest type highlighted); clicking a chip switches to Feed view + filters the vehicle feed to that type.
- Verified: testing agent iter66 — 7/7 frontend scenarios PASS, no regressions on /garage (Vehicles/Routes/Types), /feed, /profile.

## Terminology: "Style" → "Type" consistency (2026-07-19)
- Discover "Top Style" pulse tile relabeled to "Top Type" (it aggregates vehicle_type). testid stat-top-style → stat-top-type. Verified on Discover ("TOP TYPE · Car").
- Left unchanged (genuinely different meanings): ProPage "sprite styles" (art style), AI-prompt "body style"/"graphic style"/"video-game style", CSS RANK_STYLE constants.

## Type-aware sprite rendering + framing + text allowed (2026-07-19)
- generate_sprite (services/ai.py) camera angle is now TYPE-AWARE via _sprite_angle_clause():
  - Default (car/truck/van/bus/motorcycle/scooter/tractor/utility/recreation/train): 3/4 FRONT-from-above (unchanged).
  - Side-profile 3/4 for bicycle/boat/airplane/helicopter (emphasize full length/silhouette + front).
  - Top-down hero angle for "other" (flat/oddball rides).
- Standardized framing clause: subject "fills roughly 85% of the frame, centered" for consistent thumbnails.
- Removed the "No text" rule entirely (user OK with text given copyright protections); kept "No watermark, single vehicle." for both livery and non-livery paths. Dropped the old text_rule branch.
- Verified by re-rendering the 5 affected types with the new prompt — bicycle/boat/airplane/helicopter/other all frame better and read more clearly. Prompt-only change; no schema/API impact; affects future scans.

## Demo garage: improved sprites + boat/airplane/helicopter added (2026-07-19)
- Swapped seeded new-type sprites to the improved high-quality renders: Pinarello Dogma (side-profile bicycle), Segway Ninebot (scooter, re-rendered), Toyota Forklift (utility), Club Car Onward (recreation).
- Added 3 new demo vehicles to demo@pixelgarage.app so the Types explorer showcases more variety: Sea Ray Sundancer (Boat), Airbus A320 (Airplane), Airbus Helicopters H145 (Helicopter) — using the type-aware side-profile renders. Demo account now at 10/15 types caught; new type badges earned (boat/airplane/helicopter tier 1).
- Fix: initial sprite-swap matched by make='Toyota' and accidentally overwrote the Toyota Supra (Car) sprite; restored the Supra's original sprite + pexels photo from recover_demo_garage.py.

## Secret-theme overlays consistency + persistence fix (2026-07-19)
- All 6 secret themes now hide the default car-pattern (body::before) and render their own distinctive body::after overlay (previously only gameboy/trailblazer/blueprint did):
  - Neon Cruise: synthwave perspective grid + magenta horizon glow.
  - Pit Lane: subtle racing checkered-flag weave (repeating-conic-gradient).
  - Arcade Noir: amber arcade dot-matrix.
  - Trailblazer: replaced the concentric-circle gradient with an AI-generated authentic topographic contour-line texture (terracotta lines, transparent PNG, cover) per user reference.
  - (gameboy scanlines + blueprint grid unchanged.)
- CRITICAL FIX (from testing iter67): SettingsUpdate Pydantic model rejected the 6 secret theme ids in the theme/lightTheme/darkTheme Literals → PUT /api/settings 422 → secret theme reverted on reload. Added the 6 ids to all three Literals; verified PUT now returns 200 for gameboy/neon → persists across reload.
- Verified via screenshots: all 4 overlays render and replace the vehicle background; theme applies + persists.

## Supporter tier + Manage Membership (2026-07-19)
- New recurring-style **Supporter** pass: custom server-validated amount (min $9.99 / 30 days) via the Emergent Stripe BYOK flow. Renewable pass like Pro (one-time payment, no auto-charge). `POST /api/payments/checkout` now accepts `package_id: "supporter_monthly"` + `amount`; validates >= $9.99 (400 otherwise); Stripe session confirmed.
- Backend: `services.users.user_is_supporter()`; `user_is_pro()` now returns True for supporters and admins (Supporter includes all Pro perks). `public_user` + public-profile endpoint expose `is_supporter`, `supporter_until`, `supporter_renew`. `services.payments`: `grant_supporter()` extends `supporter_until` by 30d; `process_paid_session` branches on metadata `purpose` (supporter vs pro_upgrade); new `supporter_welcome` notification copy.
- `POST /api/membership/renewal {renew}` — toggles Supporter renewal reminders (downgrade path). Passes never auto-charge, so turning it off just stops reminders and lets perks lapse at `supporter_until` (current period preserved). Verified 200.
- Frontend: `ManageMembership.jsx` in Settings (new "Membership" section) — renders per-tier: Free (Pro + Supporter cards), Pro (status + Upgrade to Supporter), Supporter (thank-you + renewal toggle + top-up), Admin (all-perks note). Single custom amount input, $9.99 min.
- Flair: `TierPills.jsx` (Admin/Supporter/Pro badges, redundant-lower-tier hiding) + `lib/tier.js` `ringClass()`. New CSS `.avatar-ring-supporter` (gold) / `.avatar-ring-admin` (teal) applied on ProfilePage + PublicProfilePage avatars. Supporter Heart pill in gold.
- Avatars: generated + stored `/avatars/av_supporter.png` (Golden Cruiser) and `/avatars/av_admin.png` (Chrome Warden); ProfileEditor shows an unlockable "Special avatars" row — Golden Cruiser for supporters+admins, Chrome Warden admin-only (unlock-only, user opts in). ProPage success toast is supporter-aware.
- Verified via curl (validation, Stripe session, renewal) + screenshots (free/supporter/pro membership cards, gold ring, Supporter pill, special-avatar unlock gating).

## Train preset + 4 Easter-egg special avatars (2026-07-19)
- New standard preset avatar: Train (`/avatars/av11.png`, pixel-art locomotive matching preset style). PRESET_AVATARS 10 → 11 in ProfileEditor.
- Re-rendered the Supporter (Golden Cruiser, now with a crown on the roof) and Admin (Chrome Warden) avatars as proper pixel-art vehicle sprites to match presets (earlier cartoon/robot versions replaced).
- New unlockable Easter-egg avatars (mirror the secret-theme system): `prism` (Prism Racer — collect all 15 vehicle types), `monster` (Trailhog — log 100 km), `phantom` (Night Phantom — collect 25 vehicles), `duck` (Lucky Duck — give 25 reactions). Sprites: `/avatars/av_{prism,monster,phantom,duck}.png`.
- Backend `routes/avatars.py`: `GET /api/avatars/unlocked` + `POST /api/avatars/sync` (server-verifiable evaluation; admins auto-unlock all, guests none; per-account `unlocked_avatars`; celebratory `avatar`-type notification on unlock). Registered in server.py.
- Frontend `lib/avatars.js` (SPECIAL_AVATARS registry w/ gate: supporter|admin|unlock + hints). SettingsContext now tracks `unlockedAvatars`, syncs on session start and on every fireThemeEvent (any activity re-evaluates), toasts newly unlocked. ProfileEditor renders the "Special avatars" row gated by tier OR unlock list (data-testid `avatar-special-{id}`).
- Verified: /avatars/sync correctly unlocked `duck` after 25 reactions (end-to-end); editor shows 11 presets + all 4 easter-egg avatars; temporary demo-account test data reverted.

## Founder prestige status (2026-07-19)
- New top-tier **Founder** status (prestige, not unlockable). The bootstrap-admin (app owner) is ALWAYS a Founder via `services.users.user_is_founder`; the creator can grant/revoke Founder on other accounts from the Admin → Users panel (`POST /api/admin/users/grant-founder` + `/revoke-founder`; owner cannot be revoked).
- Founder is cosmetic (does NOT auto-grant Pro/Supporter perks): unique avatar, ring, and pill.
- Avatar: `/avatars/av_founder.png` — "Founder's Roadster", an obsidian art-deco roadster with amethyst-violet trim + violet headlight glow on a royal-violet bg (pixel-art style). Gated `gate: "founder"` in lib/avatars.js; shown in ProfileEditor Special avatars for Founders (and admins).
- Ring: `.avatar-ring-founder` — amethyst (#8b5cf6) with an **animated pulsing halo** (only avatar with motion; respects reduced-motion). Ring priority: Founder > Admin > Supporter (lib/tier.js).
- Pill: violet Founder pill (Gem icon) rendered FIRST, stacks with other pills (e.g. Founder + Admin). Added to TierPills; ProfilePage/PublicProfilePage guards + public-profile & admin `_user_row` now expose `is_founder`.
- Admin Users list: violet Founder badge + Make/Revoke Founder buttons (testids `admin-{grant,revoke}-founder-{uid}`); "Owner" badge retained as the immutable-owner marker.
- Verified: grant-founder endpoint (200, is_founder=true), profile shows violet ring + Founder pill first then Admin; temporary demo test data reverted. Bug caught & fixed during build: an admin.py edit had dropped the `class ItemUpdate` line (NameError) — restored.

## Driver's License profile header redesign (2026-07-19)
- Redesigned the top of BOTH own (`ProfilePage`) and public (`PublicProfilePage`) profiles into a cozy retro pixel-art "PixelGarage State Driver License" via a new shared `components/LicenseCard.jsx`.
- Card: amber state banner ("PIXELGARAGE / STATE DRIVER LICENSE") with app-logo seal + Edit button (own only) or DL tag (public); framed license PHOTO (avatar keeps its tier ring); field grid — Driver name, Class (Founder/Admin/Supporter/Pro/Driver), License No. (stable hash of user_id → "PG XXXX XXXX"), Dream Car, Garage; quoted bio; footer "endorsements" (Vehicles/Routes/Badges) + faux barcode. App logo (`/icon-192.png`) used as a faint rotated watermark + diagonal line texture.
- Preserved testids: `{profile,public}-name`, `-dream-car`, `-home`, `-avatar`, `-bio`, tier pill ids, `edit-profile-btn`; added `{profile,public}-license`. Removed the old `public-routes-logged` chip (route count now in footer).
- Uses theme tokens so it adapts to light/dark + all secret themes. Verified on own profile (empty dream/garage → "—") and public Founder profile (pills + violet ring + populated fields).

## Events system — backend + data model (2026-07-19)
- New real-world vehicle events feature (backend only; UI to be designed next). Any signed-in user creates events (guests blocked by demo-readonly middleware); RSVP is a single "Interested" toggle; admins moderate.
- Models (`schemas.py`): EventCreate/Update/Report/StatusUpdate + EventLocation. Types: Cars & Coffee / Show / Meet / Track Day / Auction / Cruise / Other.
- `routes/events.py`: POST /events, GET /events (scope=upcoming|past|all|mine, type filter, near-me via lat/lng/radius_km haversine sort), GET /events/map (lightweight pins), GET/PUT/DELETE /events/{id} (owner or admin), POST /events/{id}/interested (toggle + rolling creator notification), POST /events/{id}/report. Admin: GET /admin/events (+report_count/interested_count), POST /admin/events/status (active|hidden|cancelled), GET /admin/event-reports. Public reads use optional auth; hidden events 404 to non-owner/non-admin.
- Collections: `events`, `event_interest` (unique event_id+user_id), `event_reports`. Indexes added in server.py startup.
- Notifications: `notify_event_interest` (rolling "N interested in X" to creator, icon Calendar) + `notify_event_reminder`; daily `_event_reminders` scheduler tick (core/digest.py) pings Interested users for events starting within 24h (dedupe per event+day). Added `Calendar` to NotificationBell ICONS.
- Verified via curl: create + time validation (400), list/upcoming/near-me/map, get, update, interested on/off, report, admin list/hide/reports, hidden→404 for anon. Test data reverted.
- PENDING (next): frontend UI — Events tab (list + create dialog reusing place picker), diamond map pin + legend entry, event detail, admin moderation panel. RSVP decided as "Interested"-only; event map marker = diamond.

## Events: exact-address pin + search (2026-07-19)
- `EventForm.submit()` now geocodes the optional **exact address** via `/geo/search` and uses those precise coords for `location.lat/lng`, so the map pin and the detail "View on map" land on the exact spot (falls back to the picked place if the address can't be resolved). Added a helper hint under the field. Verified: geocode of "1600 Pennsylvania Ave NW" → 38.8976/-77.0366; testing agent iter74 confirmed the pin lands there.
- **Events search**: `EventsPanel` gained an `events-search` box (with clear button) that filters the loaded events client-side across title / location name / address / type / description. Verified iter74 (4/4 PASS).
- Replaced the 10 generic backgrounds with **3 subtle, type-inspired patterns per vehicle type** (15 types × 3 = 45), generated deterministically with PIL (`scripts/make_type_backgrounds.py`) in 3 neutral cozy palettes (cream / sage-grey / blue-grey), low-contrast so they never compete with sprites or themes. Motifs are type-themed (car=tread/lanes/wheels, airplane=clouds/contrails/planes, boat=waves/portholes, train=tracks, etc.). Old `bg_grad_*`/`bg_pat_*` deleted.
- `services/sprites.py`: `BACKGROUNDS_BY_TYPE` + `backgrounds_for_type(vtype)` (with synonym map incl. SUV→car); `composite_on_background(..., vtype=, exclude=)` and `finalize_sprite(green, vtype)` now pick from the recognized type's set. `generate_sprite` passes `car['vehicle_type']`.
- **Shuffle now stays within the type's 3 backgrounds** — `POST /garage/:id/shuffle-bg` uses the record's `vehicle_type`; `GET /demo/shuffle-bg` uses Car. Verified via curl (truck→only bg_truck_*, demo→only bg_car_*).
- Migrated all 17 demo vehicles (re-composited from stored cutouts, **no AI**) onto type-appropriate backgrounds and re-seeded the 5 personas; demo scan (`/demo/recognize`) composites the Car cutout on a Car background. Old baked backgrounds replaced.
- Verified visually (airplane sprite on airplane pattern, clean keying) and via curl across live + demo.
- **Shuffle Background** button (`shuffle-bg-btn`) on the Scan RESULTS page re-rolls the sprite's background from the stored transparent cutout — no AI call. Real users: `POST /garage/:id/shuffle-bg` (updates the uncollected record; `exclude` avoids repeating the current bg; **409 once collected — backgrounds lock on collect**). Guests: `GET /demo/shuffle-bg`.
- **Demo scan now uses the new flow**: pre-seeded transparent cutout (`backend/assets/demo/demo_cutout.png`, generated once offline) composited on a random cozy background at request time via `GET /demo/recognize` — still zero AI at runtime. `composite_demo()` + `composite_on_background(exclude=)` added to `services/sprites.py`.
- Verified: curl (demo recognize/shuffle vary + exclude, real shuffle re-composite, collected→409) and testing agent iter72 (5/5 guest E2E PASS).
- **Nano Banana (gemini-3.1-flash-image-preview) can't output true alpha** (returns JPEG); verified empirically. So `generate_sprite` now prompts for a solid chroma-GREEN background, and `services/sprites.py` chroma-keys it out (numpy greenness key + green-spill despill + autocrop) into a transparent PNG cutout.
- The cutout is composited (centered, ~82% of a 1024² canvas) onto a **random 1-of-10 pre-made background**: 5 soft gradients (cream-peach, sage-cream, dusty-blue-lavender, sand-terracotta, grey-off-white) + 5 subtle patterns (sunburst, graph-grid, checkerboard, diagonal-stripes, polka-dots), stored in `/app/backend/assets/sprite_bgs/`. All neutral/low-contrast, cozy-retro, theme-safe.
- `generate_sprite` now returns `{sprite (composited), sprite_transparent, sprite_bg}`; `CarRecord` gained `sprite_transparent` + `sprite_bg`. `scan.py`, `seed_admin_generations.py`, `seed_personas.py` updated accordingly.
- **Migrated all 17 demo vehicles** (regenerated from their original photos) and **re-seeded the 5 personas**. Verified visually (clean keying, no green fringe, wheel-gaps show bg) and via a live end-to-end scan (BMW 3 Series → cream-peach gradient).
- Scripts: `scripts/make_patterns.py` (PIL diagonal/polka), `scripts/migrate_demo_sprites.py`, `scripts/preview_sprites.py`, `scripts/test_transparency.py`.
- **Recurring events**: hosts pick None/Daily/Weekly/Biweekly/Monthly with an optional "Repeats until" date. Backend `routes/events.py` computes the NEXT occurrence (recurrence-aware `_occurrence`/`_advance` using dateutil.relativedelta for monthly); `_public` now returns `next_start_at`/`next_end_at`/`is_recurring`/`is_past`; `list_events` + `events_map` filter/sort by the computed next occurrence (recurring events roll forward and stay "Upcoming" until `recurrence_until`). Reminder scheduler (`core/digest._event_reminders`) is recurrence-aware (dedupe per occurrence day).
- **Calendar export**: `GET /api/events/{id}/ics` returns a VCALENDAR (RRULE for recurring: FREQ + INTERVAL=2 for biweekly + UNTIL; LOCATION uses exact address). Frontend "Add to calendar" button (`event-detail-calendar`) on the detail page opens it.
- **Exact address (optional)**: `EventLocation.address`; `event-address-input` in the form (prefilled from the picked place's full display name); shown on cards (under place name) and detail; used as ICS LOCATION.
- **Admin moderation UI**: new "Events" tab in `AdminPage.jsx` (`admin-tab-events`) — status filter (all/active/hidden/cancelled), event rows with interested count + red report badge + listed report reasons, and Hide/Cancel/Restore actions (POST /admin/events/status). Uses existing GET /admin/events + /admin/event-reports.
- **Mobile form drawer**: `EventForm.jsx` is now responsive — bottom Drawer on ≤767px, centered Dialog on desktop (both `event-form`).
- **Time-input fit**: global CSS `input[type=datetime-local]/[type=date] { max-width:100%; min-width:0; box-sizing:border-box }` + `grid-cols-1 sm:grid-cols-2` — verified via bounding boxes at 390/900/1440px (no overflow/overlap).
- **Type icons**: event card + detail headers use a type-specific lucide icon (Coffee/Trophy/Users/Flag/Gavel/Route/Calendar) via `eventTypeIcon`; map pins/popup keep the diamond.
- **Host avatar/link**: detail "Hosted by" line (`event-detail-host`) shows host avatar + name, navigates to `/u/<creator_id>`.
- Verified: curl (recurrence rolls forward, upcoming inclusion, .ics RRULE, admin hide/restore) + testing agent iter69 (9/9) & iter70 (7/7), 0 bugs. Demo account admin flag was temporarily set for admin-UI testing then reverted.
- Integrated the already-built Event components into the app (user choices: Events tab in Community + diamond map pins; detail view RESPONSIVE like Routes — mobile bottom drawer, desktop dedicated `/events/:id` page; Host button only in the Events tab; default landing filter "Near me").
- **Community page** (`FeedPage.jsx`): added a 3rd view tab "Events" (`community-view-events`) next to Feed & Discover; handles `?view=events`. Renders new `components/EventsPanel.jsx` — scope toggle (Upcoming/Past/Mine), event-type filter chips, "Near me" (auto-on when location available), "Host an event" button (opens `EventForm`; guests get a sign-up toast), grid of `EventCard`s with interested-toggle.
- **Responsive detail**: new `context/EventDrawerContext.jsx` (`openEvent(id,{from,onChanged})`) mirrors RouteDrawerContext — mobile (≤767px) opens a bottom `event-drawer` with `EventDetail`; desktop navigates to new `pages/EventDetailPage.jsx` at `/events/:id`. `EventDetail` updated to accept `onClose` (closes drawer on delete instead of navigating) and its "View on map" now deep-links `/map?lat&lng&eid=`.
- **Map page** (`MapPage.jsx`): added "Events" filter toggle (`map-filter-events`, diamond swatch), renders diamond event pins (`eventIcon`) from `GET /events/map` with an `EventPopup` (type/title/date + View details → `openEvent`), includes events in the "Near me" nearest list (labeled Event), and auto-opens the event popup on arrival via `?eid=`. Intro copy updated to mention diamonds.
- `App.js`: added `/events/:id` route + `EventDrawerProvider`.
- Verified: testing agent iter68 — 12/13 spec bullets PASS (Community tab, cards, interested toggle, desktop page nav, EventForm create, mobile drawer, map toggle/pins/popup, view-on-map round-trip, guest read-only), 0 critical bugs. 1 env-limited (near-me nearest list needs real geolocation) + 1 minor (guest host-btn toast capture flake; write correctly blocked, handler code-identical to the verified-working interested toast). Seed events created via demo account.

## 2026-07 — Full 22-category security posture re-audit + fixes
Independent re-audit of the whole app against memory/SECURITY_CHECKLIST.md (not just a diff),
using parallel read-only sweeps (BOLA/ownership across every route, injection/XSS, SSRF,
file-upload/moderation ordering) plus manual verification of headers, webhook, crypto, deps,
and admin gating. Checklist claims held up; fixed what didn't:
1. **MFA bypass via Google OAuth** — `/auth/google-session` issued a full session without ever
   checking `mfa_enabled`, so an MFA-enabled admin could skip 2FA entirely by signing in with
   Google instead of a password. Extracted the MFA-challenge logic from `/auth/login` into a
   shared `_mfa_challenge_or_none()` helper and call it from both session-issuing routes.
   Frontend: `AuthCallback.jsx` now redirects to `/login?mfa=1` on an `mfa_required` response
   instead of treating it as a logged-in user; `AuthPage.jsx` reads that param to show its
   existing MFA-code step.
2. **Silent moderation blackout, no alert** — `OPENAI_API_KEY` going missing (dropped/rotated
   key, env var typo) silently disables content moderation with no page, only a passive admin
   panel line. `services/integrations_health.py`'s `_evaluate_and_alert` now fires a warning on
   any `ok/configured → not_configured` regression, not just `down`/`degraded`.
3. **Credential leak via subprocess logging** — `core/backup.py` logged raw `mongodump` stderr
   and exception text on failure, either of which can embed the Mongo URI's `user:pass@`. Added
   a `_redact()` helper and applied it to both logging sites.
4. **Unused dependency** — removed `passlib` from `requirements.txt` (never imported; `bcrypt`
   is used directly).
5. **BOLA hardening** — `routes/garage.py`'s `vehicle_blurb` update now filters by
   `{id, user_id}` like every other mutation in the file, instead of relying solely on an
   earlier find in the same handler (not currently exploitable, but inconsistent).

Verified: `py_compile`/`ast.parse` on all touched Python files; manual trace of the redaction
regex against realistic mongodump failure strings; manual read-through of both changed JSX
files (no frontend build tooling available in this sandbox to run a real lint/build).

Follow-up (same day): added `backend/tests/test_ssrf_remote_image_fetch.py` — 20 pure unit
tests against `services/storage.py`'s SSRF guard (`_ip_is_public`, `_resolve_public_ip`,
`fetch_remote_image_sync`), no live backend/network required. Ran the full suite locally
(20/20 pass) and validated it actually catches regressions via 3 mutation checks (filter-not-
refuse on a mixed public/private DNS response, and re-enabling redirects both correctly failed
the suite before being reverted).

## 2026-07 — Review follow-ups on the admin MFA / backup hardening below
Independent security review of the 2026-06 MFA + backup work below found 6 issues; fixed all:
1. An encrypted DB backup had been committed to git; `.gitignore` only excluded specific old
   filenames, not the directory. Untracked the file and switched to a blanket
   `backups/*.archive.gz*` pattern.
2. `/auth/mfa/setup` and `/auth/mfa/disable` re-verified the admin's password without
   consulting the `/auth/login` account lockout — a stolen session cookie was an unthrottled
   password-guessing oracle. Both now check/record against the same `acct:<email>` counter.
3. A correct password always minted a fresh 5-guess MFA challenge, so the 5-attempt cap didn't
   bound total TOTP guesses over time. Added an account-level `mfa:<email>` failure counter
   (same thresholds as password lockout) and reuse of a still-valid challenge instead of
   replacing it on every `/auth/login` call.
4. `mfa_challenges` had no TTL index (every other single-use token collection in this codebase
   does) — abandoned login challenges were never cleaned up. Added `expires_at` TTL index.
5. `MFA_RECOVERY_PEPPER` defaulted to `""` instead of gating MFA like `MFA_FERNET_KEY` does —
   an operator who forgot to set it would silently get unpeppered recovery-code hashes. Now
   disables MFA with a logged error if the pepper is missing.
6. The TOTP replay guard (`mfa_last_step`) was check-then-write, allowing two concurrent
   requests with the same valid code to both succeed. Made the claim atomic via
   `find_one_and_update`.

Verified: `python3 -m py_compile` + `ast.parse` on all touched files. No live Mongo/backend
available in this session to re-run the e2e suite — flagging for a follow-up manual pass
before merge.

## 2026-07 — Sprite framing + mirror-material fixes — user-verified
- **Square framing restored.** `services/sprites.py::finalize_sprite` now centers each AI render on a square canvas, padding with the render's own studio-grey (sampled from the corners). Fixes non-square renders getting cropped by the `object-cover` square card containers. Vehicle rendering untouched.
- **Side mirrors no longer rendered as tinted glass.** The sprite prompt (`services/ai.py`) previously told the model to render "windshield, windows and mirrors" all as glass; removed mirrors from the glass clause and added: "Render the side mirrors as solid body-coloured housings (at most a small reflective mirror face) — NOT as tinted window glass." Only mirror material changes; framing/angle/style unchanged.
- User tested and verified both on preview.

## 2026-07 — Sprite background system redesign (fixes production OOM) — agent-tested (iter 96, 0 issues)
The scan/sprite pipeline used to render the car on a plain grey studio background, then run the **rembg / BiRefNet neural model (~224 MB, onnxruntime)** to key it out and composite it onto a pre-made "cozy" background. That model OOM-killed the production pod on scan (Cloudflare 520). Per user direction, the whole background system was removed and the AI render is now used **as-is on its neutral studio-grey background** — sprite generation (model, prompt, framing, angle) is UNCHANGED.
- **Removed rembg + onnxruntime** (uninstalled; dropped from requirements) → fixes the production OOM/520 and slims the image.
- `services/sprites.py` reduced to `finalize_sprite(render_src) -> {"sprite": <png data url>}` — no segmentation, no compositing. Deleted `composite_on_background`, `segment_cutout`, `frame_cutout`, `composite_demo`, background loaders.
- Deleted assets: all 45 `assets/sprite_bgs/*.png` (~60 MB), `assets/demo/demo_cutout.png`, and 5 dead bg scripts (`make_type_backgrounds.py`, `make_patterns.py`, `reframe_transparent.py`, `migrate_demo_sprites.py`, `preview_sprites.py`).
- Removed `sprite_transparent` / `sprite_bg` population (scan/garage), the `/garage/{id}/shuffle-bg` and `/demo/shuffle-bg` endpoints (now 405), and `no_bg` from share flows (`share.py`, ShareSpriteButton, ShareGarageDialog).
- Frontend: removed all background toggles + "Shuffle Background" from `ResultView.jsx`, `FeedCard.jsx`, `VehicleInfoOverlay.jsx`, `ShareGarageDialog.jsx`; kept the Sprite/Photo `CardMediaToggle`. `/demo/recognize` returns the static `DEMO_SCAN_CAR` sprite.
- Investigated gpt-image-1 as an alt (to keep transparency): the Emergent `OpenAIImageGeneration` wrapper is **text-to-image only** (no reference-image input, no `background=transparent`), so it cannot reproduce the image-to-image sprites — rejected in favour of this simpler neutral-background approach.
- Verified: real scan produces `sprite_image` (data URL) with null `sprite_bg`/`sprite_transparent`; removed endpoints 405; guest demo sprite present; 0 console errors; quota refund intact. Report `/app/test_reports/iteration_96.json`.

## 2026-06-18 — Route visibility toggle + real-street demo routes
- ROUTE VISIBILITY TOGGLE: the Public/Unlisted pill on RouteDetailPage is now an owner-only switch (`route-visibility-toggle`) with optimistic update + toast. New backend `PUT /api/routes/{id}/visibility` (owner-scoped, Literal public|unlisted → 422 on invalid). Non-owners/guests see a static pill.
- REAL-STREET DEMO/PERSONA ROUTES: replaced the straight diagonal point generator (seed_personas.py + recover_demo_garage.py) with street-following geometry from OSRM. 7 diverse routes in distinct cities (SF Ocean Beach→Presidio, Chicago Loop, Tail of the Dragon NC, LA Sunset Blvd, Barcelona Gothic, Malibu PCH→Santa Monica, Lower Manhattan loop), 49 pts each with real distances. Stored as static `backend/demo_route_paths.py` (generated by `scripts_gen_routes.py`) so seeds reproduce them; DB updated in place (personas + demo account + stale guest clones).
- Verified: toggle flips Public↔Unlisted and persists; Pacific Coast Cruise renders along the actual PCH on the Leaflet map.

## 2026-06-18 — New notification types (P0/P1/P2) + notification preferences
- P0 REACTION notifications: when someone reacts (heart/rock/eyes) to your vehicle or route, the owner gets a rolling, batched notification ("N people reacted to your Porsche 911 GT3"). Triggered in `POST /api/community/react` (only on add/change, not removal). Excludes self, guest & persona owners. Upserts one notification per item (dedupe `reaction:{type}:{id}`). Icon Heart; links to /garage (vehicle) or /routes/{id} (route). Verified e2e.
- P0 LEADERBOARD standings: weekly notification to top-10 users of the quest leaderboard ("You're #N on the leaderboard!"). Verified generates correctly.
- P1 PRO lifecycle: welcome on paid session (`services/payments.process_paid_session`, dedupe per session), plus scheduled "expiring soon" (pro_until within 3 days) and "expired" reminders. (Pro is a time-limited pass, not a Stripe subscription — so reminders are time-based, not webhook-based.)
- P2 WEEKLY RECAP digest: "This week: N new rides, N routes, N km on the road." Verified.
- SCHEDULER `core/digest.py` (`start_engagement_scheduler` in server.py): daily tick; dedupe keys keep weekly items (digest/leaderboard by ISO week) and pro reminders (by date) to once each. Mirrors the backup scheduler pattern.
- NOTIFICATION PREFERENCES: `SettingsUpdate.notifPrefs` (Dict[str,bool]) stored in `user.preferences.notifPrefs`; `notify()` gates every type via `PREF_KEY` + `_allowed()` (reaction has its own gate). Settings page has a "Notifications" section (8 toggles: reactions, spotlight, leaderboard, badges, quests, streaks, digest, pro; `setting-notif-{key}`), account-synced, hidden for guests. Verified: muting reactions blocks the notification; toggles persist to /auth/me.
- SKIPPED collection-milestone notifications per user (already covered by badges).
- FILTER PILLS updated to cover all types: All / Reactions / Spotlights / Leaderboard / Badges / Quests / Streaks / Recap / Pro (`notif-filter-{key}`), each with live unread counts; bar scrolls horizontally. Verified each pill filters correctly.

## 2026-06-18 — Notification drawer: filters + date grouping + load-more
- Enhanced the existing NotificationBell (drawer on mobile / popover on desktop) instead of building a separate activity page (would have duplicated the drawer).
- FILTER CHIPS: All / Badges / Quests / Spotlights / Streaks (`notif-filter-{key}`). Streaks maps to types `streak,streak_risk`. Changing a filter reloads page 1.
- DATE GROUPING: items bucketed into Today / This week / Earlier with sticky subheaders (`notif-group-{today|week|earlier}`).
- LOAD MORE: paginated (`notif-load-more`, PAGE=20) with a "Load more (N)" button that appends the next page; disappears when exhausted.
- UNREAD COUNT BADGES on chips (`notif-filter-count-{key}`): `GET /notifications/count` now returns `by_type` (unread grouped by type); each chip shows its unread count (Streaks = streak+streak_risk). Live-updates on read/mark-all/clear via optimistic byType + count refresh. Verified: All 11 / Badges 4 / Quests 2 / Spotlights 3 / Streaks 2.
- PER-ROW READ/UNREAD TOGGLE (`notif-toggle-{id}`): a right-side circle button on each notification (filled CircleDot = unread, hollow Circle = read) flips read state IN PLACE without navigating (stopPropagation). New backend `POST /notifications/{id}/unread` mirrors `/read`. Row changed from `<button>` to `role=button` div so the toggle isn't a nested button. Badge + chip counts update live. Verified: read 3→2, unread 2→3, no navigation, panel stays open.
- SWIPE GESTURES (mobile, `NotificationRow`): swipe RIGHT = dismiss (delete), swipe LEFT = toggle read/unread. Native non-passive touch listeners (attached always; only fire on touch devices) with a horizontal/vertical direction lock so vertical scroll still works. Reveals a destructive "Dismiss" layer (left) and primary "Read/Unread" layer (right) behind the row; rows made fully opaque (dropped translucent bg-primary/5 → unread now shown via left accent border) so layers don't bleed. New backend `DELETE /notifications/{id}`. Post-swipe click is suppressed for 350ms so a swipe never triggers navigation.
- FIRST-OPEN SWIPE HINT: on the first mobile drawer open (localStorage `pg-notif-swipe-hint-seen`), the top row plays a one-shot wiggle (CSS `@keyframes notif-swipe-hint`, respects prefers-reduced-motion) revealing both action layers to teach the gesture.
- FIX (title overlap): notification titles used `truncate` (nowrap) and overflowed into the toggle; changed to `block break-words` so long titles/long unbroken words wrap. Verified: 3-line + 100-char single-word titles wrap with no overlap.
- FIX (layer bleed on mobile): row `hover:bg-muted/60` was translucent and `:hover` sticks after tap on touch devices, so the Dismiss/Read layers bled through. Changed to opaque `hover:bg-muted`; sticky group header `bg-card/95`→`bg-card`. Verified hovered row bg is fully opaque (rgb, no alpha).
- Verified (desktop harness, synthetic touch): swipe-left toggles read (badge 4→3, no nav), swipe-right dismisses (removed, count 4→3, no nav), opaque rows. NOTE: bottom-sheet Drawer + hint render only <768px which the screenshot harness (fixed 1920px) can't emulate — those mobile-only visuals verified by code, to be confirmed on-device.
- BACKEND `GET /notifications` now accepts `offset` + `type` (comma list → `$in`) and returns `total` alongside `items`/`unread`. Default limit 50→20.
- Mark-all-read disabled keys off global `unread`; Clear-all off `total`.
- Verified on demo (26 seeded notifs): Badges filter=13, Streaks=3, load-more 20→26 reveals Earlier group and hides the button. Seed data cleaned up after.

## 2026-06-18 — Notification deep-link edge cases (badge on profile + rarest/loved disambiguation)
- BUG 1: Tapping a badge notification while ALREADY on /profile didn't open the vault/center the badge — ProfilePage deep-link effect had `[]` deps. Fixed: effect now keys off the `?badge=` param value so it re-runs on client-side navigation. (BadgeVault's own `[open, focusId]` centering already handled re-focus.)
- BUG 2: A vehicle in BOTH Rarest Finds and Most Loved always centered on Rarest — `querySelector("rarest-X, top-heart-X")` returns the first DOM match (rarest renders first). Fixed: spotlight link now carries `focusKind` (rarest|loved); `services/notifications.py notify_spotlight` emits it, and CommunityPanel prefers that section's selector (falls back to the other if absent).
- Verified on mobile (390x844): badge-notif-from-bell while on /profile opens vault + centers badge at 0px; focusKind=rarest centers Rarest Finds (0px, loved off 154px); focusKind=loved centers Most Loved (0px, rarest off -154px). User confirmed tested.

## 2026-06-18 — Spotlight notification centering fix + admin notification seed
- Seeded admin account (darkeyedjunco510@icloud.com) with 9 notifications (7 unread / 2 read) across 5 types (badge, quest, streak, streak_risk, spotlight) incl. 2 long-body entries for wrapping/centering stress tests.
- ROOT CAUSE of "spotlight doesn't center on Community": two issues —
  1. CODE: tapping a spotlight notification while ALREADY on the Community page (Feed view) didn't switch to Discover — `view` was read from `?view=` only once on mount. Added a `useEffect` in FeedPage.jsx to sync `view` whenever the `?view=` param changes.
  2. CODE: CommunityPanel focus effect had `[]` deps (ran once on mount) so a new `?focusTile=` after mount was ignored, and it tried to center while the panel could be `display:none`. Changed deps to `[focusTile]` (re-runs per param change) and added an `el.offsetParent !== null` visibility guard so it keeps polling until the tile is visible, then centers.
- SEED DATA: added real heart reactions to demo cars (Porsche 5♥, Skyline 3♥, Tesla 2♥) so the "Most Loved" section populates for real viewers (previously only personas had hearts, which real users can't see) — otherwise a Most-Loved spotlight had no tile to center on. Re-seeded the admin's 3 spotlight notifications with valid `focusTile` ids matching their bodies.
- Verified on mobile (390x844): fresh-load deep-link centers at 0px; tapping the spotlight notification from the bell while already on the Community page switches to Discover and centers the tile at 0px, visible + highlighted.

## 2026-06-18 — Geo-proxy location labels fixed (was broken on frontend)
- BUG: Gallery.jsx, FeedPage.jsx, ProfileEditor.jsx called `${API}/api/geo/...` but `API` already = `${BACKEND_URL}/api` → requests hit `/api/api/geo/...` → 404. Location labels NEVER resolved on cards/feed/profile search; they silently fell back to raw coordinates. Fixed to `${API}/geo/...`.
- Forced English Nominatim responses (`Accept-Language: en` header in `backend/routes/geo.py`) so labels aren't localized (e.g. Tokyo was "杉並区, 13" → now "Suginami, Japan").
- Centralized label formatting in `lib/mapUtils.js placeLabelFromAddress()` (used by all 3 call sites): US → "City, CA" (ISO state code); non-US → "City, State/Country" (no more meaningless numeric subdivision codes).
- Verified in demo garage: cards show "Los Angeles, CA", "Suginami, Japan", "New York, NY".

## 2026-06-18 — Demo garage sprites re-rendered to match user-sprite style
- Regenerated all 10 demo-account garage sprites (Porsche 911 GT3, Toyota Supra, Ford F-150, Jeep Wrangler, Ducati Panigale V4, VW Beetle, Tesla Model S, Land Rover Defender, Piaggio Vespa, Nissan Skyline R34).
- Old sprites were SIDE-PROFILE with gradient/two-tone backgrounds + text (e.g. "SUPRA", tire branding) — did NOT match how real user sprites render.
- New sprites mirror the exact `services/ai.py generate_sprite` prompt: 3/4 FRONT angle viewed slightly from ABOVE, flat solid dark background, cel-shaded, NO text/watermark. Generated via Gemini Nano Banana (image_generation_tool).
- Updated demo cars' `sprite_image` + `original_image` in DB, then re-ran `backend/seed_personas.py` to propagate the new sprites onto the 5 personas' vehicles.
- Note: demo SCAN car ("Sunset Cruiser" Honda Civic, `demo_assets.py`) was already correct-style — left unchanged.
- Verified via screenshot (demo-mode garage renders new front-angle sprites).

## 2026-06 — Security hardening: admin MFA + login-lockout tune + encrypted backups
Consulted integration_expert before any auth code (MFA). All three user-approved.

### (a) Login brute-force lockout tuned
- `ACCOUNT_MAX_FAILED` 50 → 15 (per-account across all IPs; env-overridable). Bounds a single account to ~60 failed tries/hr regardless of IP while keeping victim-DoS surface small.
- Did NOT default the IP auto-block on: per OWASP guidance from integration_expert, defaulting it risks shared-NAT/proxy false positives + DoS. Kept opt-in (admin can enable). This revises my earlier suggestion.

### (b) Admin TOTP MFA (2FA)
- New `services/mfa.py` (pyotp TOTP + Fernet-encrypted secret at rest; recovery codes stored as peppered SHA-256 hashes). Optional: disabled gracefully if MFA_FERNET_KEY unset.
- `routes/auth.py`: login gate — admins with mfa_enabled get {mfa_required:true} + short-lived HttpOnly `mfa_pending` cookie instead of a session; endpoints GET/POST /api/auth/mfa/{status,setup,activate,verify,disable}. verify accepts a single-use-per-step TOTP or a one-time recovery code; 5 wrong attempts/challenge → 429. `/api/auth/mfa/verify` added to guest-write allowlist (pre-session). Shared `_issue_login_session` helper.
- Enrollment is OPT-IN (admins log in normally until they enable; enforced once enabled) — safe rollout, won't lock out the founder. Can be made mandatory later.
- Frontend: AuthPage MFA step (data-testid mfa-step), AuthContext.mfaVerify, SecurityTab MfaCard (enable via password → QR + 10 recovery codes → activate; inline disable form).
- Env added (backend/.env, gitignored): MFA_ISSUER, MFA_FERNET_KEY, MFA_RECOVERY_PEPPER.
- Fixes during build: motor returns naive datetimes → added `_expired()` tz-coercion; don't consume the TOTP step at activation (replay guard is login-only) so an immediate first login works.
- Verified: backend e2e (requests+pyotp, 6/6: setup/activate wrong+right, login→mfa_required, verify wrong+right, recovery once+reuse-blocked). Frontend testing_agent iter131 = 7/7 flows PASS incl. non-admin regression (no MFA prompt).

### (c) Encrypted DB backups + checklist Category 22
- `core/backup.py`: nightly mongodump now Fernet-encrypted at rest (BACKUP_ENCRYPTION_KEY) → *.archive.gz.enc (0600), plaintext deleted post-encryption; /app/backups chmod 0700; retention handles both .gz/.enc. Falls back to gzip + WARNING if key unset. Purged 6 legacy plaintext snapshots. Verified: new backup encrypts + decrypts to valid gzip.
- Added SECURITY_CHECKLIST.md "Category 22 — Backup Security" (notes /app is ephemeral → not durable DR; ship .enc off-container for real DR).

### Deploy note
Set MFA_ISSUER, MFA_FERNET_KEY, MFA_RECOVERY_PEPPER, BACKUP_ENCRYPTION_KEY in the Deploy UI for production (they're gitignored). Env keys were generated fresh for preview.

## 2026-06 — Paddle SANDBOX smoke test (preview) — PASS
- Webhook secret corrected to the real signing secret (pdl_ntfset_..._<random>). API key scopes updated by user.
- Verified: (1) backend in sandbox mode (PADDLE_ENV=sandbox, base https://sandbox-api.paddle.com); (2) sandbox API key authenticates and now has transactions/subscriptions/customers read+write scopes (all GET probes 200) — the endpoints the app calls (portal-sessions, subscription PATCH); prices:read not granted but the app never calls /prices; (3) webhook signature verification correct with the new secret — against the app directly: wrong secret→401 "Invalid signature", correct secret→403 "Source IP not allowed" (signature passed, then IP allowlist blocks the non-Paddle test IP; real Paddle IPs will reach 200); (4) frontend on sandbox (test_ client token + sandbox price IDs), /pro page renders plans with no Paddle.js init errors.
- NOT exercised (needs a human in a browser): full end-to-end paid checkout via the Paddle sandbox overlay (test card 4242…) → webhook → entitlement grant; and portal/change-plan against a real active sandbox subscription (none exists yet). Recommend one manual sandbox checkout to confirm the entire loop.

## 2026-06 — Preview switched to Paddle SANDBOX (preview .env only; production unaffected)
- Repointed PREVIEW Paddle from live → sandbox in backend/.env (PADDLE_ENV=sandbox, sandbox API key, sandbox product/price IDs, PADDLE_API_BASE=https://sandbox-api.paddle.com) and frontend/.env (REACT_APP_PADDLE_ENV=sandbox, test_ client token, sandbox price IDs). Restarted both services. Config verified: PADDLE_ENV=sandbox, API base sandbox, price→tier map loads. .env is gitignored → production deploy (Deploy UI env vars) is NOT affected; production must keep live Paddle values.
- OPEN ITEM (user action, not code): the sandbox API key is UNDER-SCOPED — authenticates (GET /event-types 200) but 403 "forbidden" on /transactions, /subscriptions, /customers, which the app calls (POST /transactions checkout, PATCH /subscriptions, POST /customers/{id}/portal-sessions). Paid flows will 403 until the sandbox key is granted transactions + subscriptions + customers (read+write) scopes in Paddle sandbox → Developer Tools → Authentication.
- OPEN ITEM (verify): PADDLE_WEBHOOK_SECRET was set to the provided value `ntfset_...` which looks like a notification-destination ID, not the signing secret (live one was `pdl_ntfset_..._<random>`). If webhook signature verification fails, replace with the destination's actual signing secret and point the sandbox notification destination at https://web-review-36--8740drk2.preview.emergentagent.com/api/webhook/paddle.

## 2026-06 — Code review of session changes + fixes
- **Functional code review** of the session's changes (bcrypt 5 auth path, Tier-1 requirements pins, weekly dep-report email, integrations heartbeat retry+persistence, admin endpoint, CORS guard, DependenciesTab UI). Verdict: READY WITH FIXES.
- **Fixed MEDIUM — motor pin drift**: `requirements.txt` still read `motor==3.3.1` while the tested/running env had `3.7.1` (the earlier edit was rolled back by the pre-existing whole-file install-check). A fresh deploy would have installed motor 3.3.1 against pymongo 4.17.0 (untested combo). Corrected to `motor==3.7.1`; verified all 22 other pins match the installed versions.
- **Fixed LOW — weekly report claim-before-build**: `send_weekly_dep_report` claimed the ISO-week before building the report, so a network blip during `build_report` burned that week's digest. Reordered to check inbox → build report → atomic weekly claim → enqueue, so a failed build never burns the week while the claim still dedupes across replicas right before send. Verified: first send works, same-week second call deduped.
- **Closed test-adequacy gap**: added `backend/tests/test_dep_report_and_health.py` (4 tests, all pass) covering weekly-claim dedup, force-bypass-no-claim, retry-before-alert (transient suppressed / persistent alerted), and status-persists-across-restart recovery-note firing. Note for future test authors: repo runs async via asyncio.run() per test, so the module-global motor client must be rebound to the current loop (see `_db()` helper) — reusing the app's import-time client across asyncio.run() loops raises "Event loop is closed".

## 2026-06 — Security audit (21-category checklist) + 2 P3 hardening fixes
- **Full read-only security audit** against /app/memory/SECURITY_CHECKLIST.md (21 categories) + the 3 recent changes (bcrypt 5 password path, weekly dep-report admin email, integrations heartbeat Mongo persistence). **Result: PASS — no Critical/High/Medium findings.** Verified: bcrypt 72-byte truncation symmetric on hash+verify (no bypass/entropy loss), dep-report endpoint admin-gated + all email data `_esc()`-escaped + no secrets rendered, health probes never log/store/return OPENAI_API_KEY (persisted state is name→status only). Core auth/authz/CSRF/payment-HMAC/injection/SSRF/secrets controls all intact.
- **Fixed both P3 hardening notes:**
  - `core/config.py`: production boot guard now also rejects `CORS_ORIGINS='*'` (credentialed CORS with wildcard is unsafe) in addition to the existing localhost/dev-default rejection.
  - `services/dependency_report.py`: advisory `href` URL in the weekly report email now wrapped in `_esc()` (defense-in-depth; source is trusted OSV.dev and email is admin-only, but consistent escaping prevents any attribute-breakout).
- Verified: py_compile OK, backend restarted clean, `GET /api/` 200.

## 2026-06 — Integrations heartbeat: persist status across restarts (recovery-note pairing)
- **Problem:** `_last_status` was in-memory only, so if a provider went down and the process restarted, the new process had no memory of the outage and never emitted the paired "recovered" note — leaving a lone "DOWN" alert with no "back up" follow-up.
- **Fix (services/integrations_health.py):** best-effort Mongo persistence in `integration_health_state` (`_id="integration_last_status"`). `_hydrate_last_status()` loads the map on the first evaluation after boot; `_persist_last_status()` upserts it after every heartbeat evaluation. Recovery detection now works across restarts. Safe by design: writes/reads are best-effort (a Mongo hiccup never breaks the heartbeat), and existing alert throttling (throttle_key/throttle_sec) dedupes across replicas so last-write-wins on the shared doc is harmless. Storage-pressure level left in-memory (out of scope).
- Verified: py_compile OK; unit test simulates down→persist→restart(in-memory wiped)→ok and confirms the recovery note fires from persisted state; test doc cleaned up; backend restarted clean.


- **Investigated a critical "OpenAI moderation DOWN" alert**: root cause was a single transient `ConnectTimeout` at 11:23:24 UTC during a backend restart (from the dependency-upgrade work). Not a real outage — key valid, api.openai.com reachable, live probe ok 3/3, real moderation call works, all 8 integrations healthy. Moderation is fail-closed so no unmoderated content could slip through during the ~1s blip.
- **Fix (services/integrations_health.py)** so restart-time blips don't page:
  - (a) `_evaluate_and_alert` now re-verifies any down/degraded result via `_confirm_status` (up to 2 retries, 2s apart) BEFORE alerting — a failure must persist across retries to fire. The admin panel's on-demand `check_all()` stays retry-free/fast.
  - (b) `_check_openai` HTTP timeout 6→10s; `_run_one` wrapper cap 8→13s so the slowest probe's own timeout isn't cut short (a premature cap looked like an outage).
  - Added `_CHECK_MAP` (name→fn) to support targeted re-probes.
- Verified: py_compile OK; unit test confirms a transient (fails once, ok on retry) is suppressed with NO alert while a persistent failure still fires a critical alert; live OpenAI probe ok in 432ms; backend restarted clean, heartbeat running.

## 2026-06 — Weekly dependency-report admin email + pydantic assessment
- **Weekly dependency report email** (user request): every Monday 09:00 UTC the backend emails the admin inbox (ADMIN_INBOX, default info@pixelgarage.net) a summary of outdated backend/frontend packages + any open OSV advisories. Vulnerable packages are highlighted (red box, severity + advisory links) and the subject line is prefixed with ⚠ + count when any exist.
  - `services/dependency_report.py`: `send_weekly_dep_report(force=False)` (atomic per-ISO-week claim in `dep_report_state` so restarts/replicas send at most once/week; force bypasses for testing), `_dep_report_email_html()` (reuses services/email `_shell`/`_esc`), `_report_loop()`/`start_weekly_dep_report()`/`stop_weekly_dep_report()` (hourly wake, weekday+hour gate).
  - Wired into `server.py` startup/shutdown alongside the existing dep-vuln monitor.
  - Admin endpoint `POST /api/admin/dependencies/send-report` (admin-gated, force=True) for on-demand test sends.
  - Frontend `DependenciesTab.jsx`: "Email report" button (data-testid `deps-email-report`) + note that the report auto-sends every Monday.
  - Verified: direct function call built a 15.9KB HTML email and enqueued it to the durable outbox (info@pixelgarage.net, vulnerable=0); test doc cleaned up. Endpoint returns 403 unauthenticated. py_compile OK, frontend compiled (1 pre-existing warning).
- **Pydantic bump — NO-OP (already latest)**: pydantic is at 2.13.4, which is the newest release on PyPI. It hard-pins `pydantic-core==2.46.4`; the standalone pydantic-core 2.47.0 has no matching pydantic release yet, so forcing it breaks the pin (the Rust core is version-locked to pydantic). Left as-is — the stack is already fully modern.
- **Remaining outdated packages — advised HOLD**: openai (2.x major, constrained by emergentintegrations), litellm (custom emergent wheel pin, ledger #24/#30), protobuf 7.x + grpcio/grpcio-status (major, transitive via google/grpc), google-ai-generativelanguage 0.12 (pinned by google-generativeai 0.8.6), huggingface_hub 1.25 (touches rembg AI-segmentation stack). These form an interdependent AI/LLM cluster pinned by emergentintegrations; bumping one risks breaking the others. tqdm 4.70.0 / google-api-core 2.33 / s5cmd are trivial/low-value and can wait.

## 2026-06 — Tier-1 dependency upgrades + bcrypt 5.0.0 (user-approved 1a/2a/3a/4a)
- **Backend upgraded** (same-major patch/minor): aiohttp 3.14.3, annotated-types 0.8.0, boto3/botocore 1.43.56, certifi 2026.7.22, filelock 3.32.0, google-auth 2.56.2, hf-xet 1.5.2, ImageIO 2.37.4, pandas 3.0.5, platformdirs 4.11.0, proto-plus 1.28.2, regex 2026.7.19, s3transfer 0.19.2, tqdm 4.69.1, typer 0.27.0, websockets 16.1.1, yarl 1.24.5. DB drivers (large same-major jumps, user chose 1a): **motor 3.3.1→3.7.1, pymongo 4.6.3→4.17.0**.
- **bcrypt 4.1.3 → 5.0.0** (MAJOR, auth-critical). Consulted integration_expert first. bcrypt 5 raises `ValueError` on >72-byte passwords (bcrypt 4 silently truncated). Fix in `backend/auth.py`: `_hash_password_sync`/`_verify_password_sync` now `password.encode('utf-8')[:72]` before `bcrypt.hashpw`/`checkpw` — preserves historical truncation-equivalence so old hashes still verify and long passwords never 500.
- **pydantic_core reverted to 2.46.4**: pydantic 2.13.4 hard-pins it; upgrading to 2.47.0 broke the pin (upgrading pydantic itself is out of Tier-1 scope).
- **Deliberately EXCLUDED** (majors / parent-constrained / ledger cautions): openai (2.x, emergentintegrations-constrained), protobuf 7.x, litellm, grpcio/grpcio-status, google-ai-generativelanguage, huggingface_hub. Frontend majors skipped: eslint 10, @eslint/js, eslint-plugin-react-hooks 7, globals, framer-motion 12, dotenv 17.
- **Frontend upgraded** (via yarn, same-major): ~27 @radix-ui/* minor bumps, @tanstack/react-query 5.101.4, @hookform/resolvers 5.5.7, date-fns 4.4.0, dayjs 1.11.21, eslint-plugin-react 7.37.5, autoprefixer 10.5.4.
- **requirements.txt**: edited targeted pins only (NOT full pip freeze) to preserve the custom litellm wheel URL line. The whole-file install-check ResolutionImpossible (emergentintegrations vs litellm-custom-pin, stripe-not-installed) is a PRE-EXISTING conflict (ledger #23/#30/#40), not caused by these edits; the running env installed cleanly via direct pip install.
- **Verified**: py_compile OK; direct auth unit test (normal + >72-byte no-raise + truncation-equivalence); HTTP register(98-byte pw)→verify→login-correct 200 / login-wrong 401; backend clean startup; feed 200; testing_agent iter130 = 100% backend (4/4) + 100% frontend (Radix Dialog/DropdownMenu open clean); OSV re-scan = 0 vulnerable (Python 159 / Node 78). Regression suite: `backend/tests/test_iter130_dep_upgrade_regression.py`.
- **Note**: a cleanup script inadvertently ran `db.user_sessions.delete_many({})` (ledger #43) — harmless but all preview users incl. founder must re-login. Do NOT repeat; delete only the target user's own sessions.

## 2026-06 — Fixed production deployment failure (readiness timeout)
- **Symptom:** production deploy failed with "deployment failed to become ready: timeout waiting for the condition"; preview was healthy.
- **Root cause:** `.gitignore` (lines 131-133) contained `.env`, `.env.*`, `*.env`, which excluded `backend/.env` + `frontend/.env` from the deploy. The production container started with no env config → `os.environ['MONGO_URL']` KeyError on import → the uvicorn worker crash-looped → the container never became ready → K8s readiness timeout.
- **Fix:** removed the three `.env` patterns from `.gitignore`. `git check-ignore` now returns nothing for the env files and `git status` shows them tracked, so they ship with the deploy (Emergent injects/overrides platform values like the Atlas `MONGO_URL` and `REACT_APP_BACKEND_URL`). Other secret patterns (`*.pem`, `*.key`, `*token.json*`, `*credentials.json*`, `memory/test_credentials.md`) remain ignored.
- Confirmed the code itself boots under production config: `backend/.env` has all boot-guard-required keys (PADDLE_ENV=production, PADDLE_* keys + 4 price IDs, SECRET_KEY, non-localhost CORS_ORIGINS) and preview runs healthy. Re-ran deployment agent → PASS, no blockers.

## 2026-06 — Removed legacy Stripe integration (pre-publish cleanup)
- Payments run entirely on Paddle; the old Stripe path was already retired (`/payments/checkout` returns 410). Removed the remaining dead Stripe references:
  - `core/config.py`: deleted the unused `STRIPE_API_KEY` (never referenced anywhere).
  - `backend/.env`: removed `STRIPE_API_KEY=sk_test_emergent`.
  - `server.py`: removed the dead `/api/webhook/stripe` entry from the CSRF/guest-write bypass allowlist (no handler existed for it).
  - `requirements.txt`: uninstalled the `stripe` package and re-froze.
  - Tests: deleted the Stripe-only `tests/test_iter113_price_and_guest_flows.py`, removed the obsolete `TestStripeCheckout` class + docstring mention from `tests/test_monetization.py`, and cleaned a Stripe comment in `test_starlette_upgrade_regression.py`.
- Verified: config + server import clean, backend restart health 200, Paddle webhook still routes (401 on bad signature), retired checkout still guarded. No frontend Stripe usage (only unrelated "pixel-art stripes" copy).
- Note: `STRIPE_API_KEY` should NOT be set in the production deployment env (it's now unused).

## 2026-06 — Code-review fixes (functional hardening)
- **Email send timeout (MEDIUM):** `services/email.py` send now wraps `resend.Emails.send` in `asyncio.wait_for(..., timeout=20)`, so a stalled/half-open connection fails + re-queues instead of blocking the sequential outbox worker (which gates verification/reset emails).
- **Scan orphan guard (LOW/MED):** `routes/scan.py` `_process_scan` now claims the job first (`status processing→done`) and only inserts the `car_records` doc when the claim matched — so a scan finishing right after the reaper timed it out no longer leaves an uncollected orphan record. Verified: reaped-job claim no-ops, live-job claim succeeds.
- **Media byte-counter (LOW):** `routes/media.py` `_cache_put` recomputes `_cache_bytes` from cache contents each write, so the LRU size counter can't drift under concurrent same-path misses.
- **Geo cache LRU (LOW):** `services/geo.py` re-keys a refreshed entry (pop+set) so bounded eviction is a proper oldest-first LRU.
- **Graceful shutdown (LOW):** added `stop_email_worker()` / `stop_scan_reaper()` and call them (plus pool/executor shutdown) in `server._run_shutdown`, cancelling background loops cleanly on reload.
- **UsersTab deps comment (LOW):** documented the intentional `search` omission from the segment effect's deps.
- Verified: backend imports + health 200, media 200, frontend compiles, orphan-guard claim logic unit-checked.

## 2026-06 — P3 hardening: allowlist notifPrefs keys
- Post-audit hardening (audit P3 #2): `SettingsUpdate.notifPrefs` (`models/schemas.py`) now has a `field_validator` that filters to the 9 known notification-category keys (reactions, follows, spotlight, leaderboard, badges, quests, streaks, digest, pro). Arbitrary / dotted / `$`-prefixed keys are silently dropped before they can be merged into the user's stored `preferences` (defense-in-depth; only ever affected the user's own prefs). Unit-verified: `evil.$key`/`preferences.is_admin`/unknown dropped, legit keys pass. No behavior change for real clients.

## 2026-06 — Post-audit hardening + Launch checklist panel (tested, iteration_128)
- **Share/OG URL hardening (P3):** `routes/share.py` `_base_url` now returns the trusted `APP_URL` and ignores the client `X-Forwarded-Host`/`-Proto` headers, so a crafted header can't rewrite share links or point OG image URLs at another host. Verified via curl: forged `X-Forwarded-Host: evil.example` → OG/canonical still use APP_URL. (Removed now-unused `re` import.)
- **Reset Referrer Guard:** new `frontend/src/lib/useNoReferrer.js` injects `<meta name="referrer" content="no-referrer">` while mounted (removed on unmount); called by `ResetPasswordPage` + `VerifyEmailPage` so the single-use token in the URL can't leak via the Referer header to ads/images/analytics. Verified meta present on those pages and removed after navigating away.
- **Webhook Watch:** `services/ops_alerts.alert()` gained a `severity` field (persisted to `ops_events`); the Paddle webhook IP-allowlist fail-open now records `severity="critical"`. The admin System panel shows a prominent red banner (`admin-ops-critical-banner`) + red-styled event rows when any critical ops event exists, so a silent control-degradation is impossible to miss.
- **Launch Checklist panel:** new admin `Launch` tab (`admin/LaunchTab.jsx`) — a server-owned 18-item go-live checklist (`LAUNCH_CHECKLIST` in `routes/admin.py`, grouped: Payments / Config & env / Security & infra / Ops & legal) with a progress bar. `GET /admin/launch-checklist` + `POST /admin/launch-checklist/toggle` (admin-only, item_id validated against `_LAUNCH_IDS`, persisted in `launch_checklist` with updated_by/at). Optimistic toggle with server persistence.
- Testing agent iteration_128: backend 6/6 (admin-only gating, 18 items/4 groups, toggle round-trip persistence, unknown-id 400, severity in system-health), frontend all flows pass (Launch CRUD + persistence, no-referrer meta inject/remove, System severity, anon /admin redirect, all 9 tabs load), zero issues.

## 2026-06 — Comprehensive security audit (pre-launch) + P1 fix
- Ran a full read-only security audit (14 categories: IDOR/BOLA, mass-assignment, client-side enforcement, rate limiting, session/CSRF, SSRF, NoSQL injection, enumeration, password hashing, OWASP Top 10, XSS, secret exposure, payments/webhook integrity, headers/CORS). Verdict: **CONDITIONAL PASS** — broadly strong, one HIGH finding fixed before launch.
- **FIXED (HIGH/P1) — email-link Origin poisoning → account takeover:** `routes/auth.py` built verification & password-reset links from the attacker-controllable `Origin` header (`request.headers.get("origin") or APP_URL`) in register, login-verify, forgot-password, and resend flows. An attacker could trigger a real reset email carrying a valid token but pointing at their own site. **Fix (per integration_expert):** all four sites now build links from the trusted `APP_URL` only — never from request headers, not even validated against CORS. Verified live: a forged `Origin: https://evil.example` produced a verification link on the `APP_URL` host, not the attacker host.
- **Remaining P3 hardening (not launch-blocking, not yet applied):** (1) `share.py` `_base_url` honors client `X-Forwarded-Host` (char-validated only, no allowlist) for OG/share URLs — no tokens exposed; pin to APP_URL/allowlist if desired. (2) Paddle webhook IP allowlist intentionally fails open if Paddle's `/ips` endpoint is unreachable — accepted risk (HMAC signature + 5-min freshness are primary controls; ops alert fires).
- Audit verified-good controls: opaque hashed session tokens + CSRF double-submit, all `/api/admin/*` gated by require_admin, Paddle webhook HMAC + freshness + server-derived tier from paid price ID, IP-pinned no-redirect SSRF fetch, media proxy prefix/`..` guards, owner-scoped IDOR across garage/routes/events/profile/social, strict Pydantic (no protected-field mass-assignment), escaped Mongo regex + sort/field allowlists, non-spoofable right-anchored XFF, escaped email/share HTML with nonce-CSP, no dangerouslySetInnerHTML, only publishable keys in the frontend bundle, prod boot guard.

## 2026-06 — Scaling hardening before launch (P1/P2)
- **Dedicated I/O thread pool** (`core/executors.py`, `run_io`): object-storage uploads, `/api/media` reads and remote-image fetches now run on a separate `ThreadPoolExecutor` (size via `STORAGE_POOL_WORKERS`, default 32) instead of the shared default executor. Image-traffic bursts can no longer starve the CPU work on the default pool (bcrypt on login/register, image validate/blur). Wired into `storage.store_value/store_bytes/fetch_remote_image` and `routes/media._get`; shut down in the server lifespan.
- **Scan-job stale reaper** (`routes/scan._scan_reaper_loop`, started in lifespan): proactively fails + refunds scans orphaned by a mid-flight worker restart whose client stopped polling (the status poll already handled the lazy case). Runs every 60s over jobs `processing` longer than `SCAN_JOB_TIMEOUT_SEC`, mirroring the email-outbox durability pattern.
- **Geo weather cache cap** (`services/geo.py`): the in-process weather cache now prunes expired entries and caps at `_WEATHER_CACHE_MAX` (2000) so distinct coordinates can't grow it unbounded.
- Verified: backend restarts clean, `/api/media` 200 (+ in-proc cache hit), `/feed` 200, email worker + scan reaper both log "started".

## 2026-06 — AdminPage split into per-tab components + System 30s auto-refresh (tested)
- **Why**: the ~1,565-line `frontend/src/pages/AdminPage.jsx` was a monolith where a new tab could easily miss its own data loader (flagged by testing agent).
- **Frontend**: extracted every tab into `frontend/src/pages/admin/` — `shared.jsx` (TABS, Badge, StatCard, Sparkline, ItemActions, InboxToolbar, `useInbox` hook, `pokeBadge`) + `UsersTab / ReportsTab / HolidaysTab / DmcaTab / ContactTab / BugTab / SecurityTab / SystemTab`. Each tab self-loads its data on mount, so no tab can miss a loader.
- `AdminPage.jsx` is now a slim orchestrator: auth guard, tab nav, badge counts (`/admin/counts` + `admin:refresh-counts` window event), renders the active tab from a `TAB_COMPONENTS` map.
- **System auto-refresh**: `SystemTab` polls `/admin/system-health` + `/admin/email-outbox` every 30s **only while mounted** (interval cleared on unmount). A `filterRef` keeps the poll reading the current outbox filter; `setFilter` helper keeps state + ref in sync so the selected filter persists across auto-refresh. Manual Refresh button retained.
- All existing `data-testid`s and handlers/API calls preserved. Verified in `test_reports/iteration_127.json`: all 8 tabs load their own data, rapid tab switching + logout redirect OK, selected outbox filter persists across a full 32s auto-refresh cycle, zero console errors.

## 2026-06 — Custom branded 404 page
- Replaced the silent `*` → `/home` redirect with a friendly branded 404 (`frontend/src/pages/NotFoundPage.jsx`): PixelGarage logo (via `LOGO_SRC`), a big pixel-font "404", "This road leads nowhere" copy, and "Back home" (/home) + "Explore the community" (/feed) CTAs. Public route so logged-out visitors see it too.
- **Playful sprite**: fetches a batch of public sprites from `/feed` (public `optional_user` endpoint) and shows a random one in a card with a "You found a wild {make} {model} instead" caption. **Tap the sprite** (or the "Roll another" button) to roll a new random car — picks from the cached batch (no re-fetch), always different from the current one. Graceful no-op if the feed is empty/unreachable. `data-testid`s: notfound-page, notfound-logo-img, notfound-sprite-img, notfound-sprite-btn, notfound-shuffle-btn, notfound-home-btn, notfound-explore-btn. Verified on screen (tap changed Morgan Aero 8 → Jeep Wrangler).

## 2026-06 — Brand consistency sweep (single logo source)
- Audited every branded screen: login, reset-password, verify-email, share (sprite + garage), app header, and legal pages already pulled the logo from `@/lib/appEnv` `LOGO_SRC` (auto-switches production ↔ TEST-badged preview logo).
- **Only drift**: the share "not found" (404) branches in `SharePage.jsx` and `GarageSharePage.jsx` showed no logo — added `<img src={LOGO_SRC}>` (data-testids `share-notfound-logo` / `garage-share-notfound-logo`). Verified on screen.
- No dedicated global 404 page exists; the `*` route redirects to `/home` by design.

## 2026-06 — Correct logo on legal pages + email headers
- **Bug**: Privacy / Terms / Refund pages showed a generic `Gauge` lucide icon instead of the real PixelGarage logo.
- **Fix**: all three now render `<img src={LOGO_SRC}>` (from `@/lib/appEnv`, same source the app header uses) so they auto-switch between the production logo and the TEST-badged preview logo.
- **Email headers** (`backend/services/email.py` `_shell`): logo now derived via new `LOGO_URL` — mirrors the frontend logic (preview/localhost → `test-logo-header.png`, production → `logo-header.png`) instead of hardcoding `logo-header.png`. Both assets verified reachable (200).

## 2026-06 — Payments migrated Stripe → Paddle (Merchant of Record) — sandbox-verified
- **Why**: global digital-goods sales; Paddle (MoR) handles tax/VAT/GST + is legal reseller. Chosen over self-filing.
- **Backend**:
  - `core/config.py` + `backend/.env`: `PADDLE_ENV`, `PADDLE_API_BASE`, `PADDLE_API_KEY` (`pdl_sdbx_apikey_…`), `PADDLE_WEBHOOK_SECRET` (`pdl_ntfset_…`), `PADDLE_PRO_PRODUCT_ID`, `PADDLE_SUPPORTER_PRODUCT_ID`. (Secrets in git-ignored .env only.)
  - `routes/payments.py`: `create_checkout` creates a Paddle transaction (httpx) with inline non-catalog price (amount fixed server-side: Pro $5.99, Supporter custom ≥$9.99), `custom_data`={user_id,session_id,purpose}; returns `{transaction_id, session_id}`. `POST /webhook/paddle` verifies `Paddle-Signature` HMAC over `ts:rawbody`, grants on `transaction.completed`, and **auto-revokes on refund/chargeback** (`adjustment.created/updated`, action refund|chargeback). `/payments/status/{id}` reads our webhook-driven row (IDOR-scoped). Membership renewal unchanged.
  - `services/payments.py`: `process_paid_session` (idempotent CAS grant) + new `revoke_grant`/`process_refunded_transaction` (reduces pro/supporter window by granted days, floored to now; idempotent).
  - `server.py`: added `/api/webhook/paddle` to guest-write allowlist (server-to-server, HMAC-authed, bypasses CSRF/demo_readonly).
  - Stripe code fully removed from payments route.
- **Frontend**: `@paddle/paddle-js` + `lib/paddle.js` (singleton init, overlay open, client callback is UI-only — grants are webhook-only). ProPage + ManageMembership open the Paddle **overlay** with the returned transaction_id (no redirect). Terms/Privacy updated: payments processed by **Paddle (Merchant of Record)**; legal entity now **PixelGarage, LLC**. `frontend/.env`: `REACT_APP_PADDLE_ENV`, `REACT_APP_PADDLE_CLIENT_TOKEN`.
- **Paddle dashboard setup done**: products created, Default Payment Link set to preview `/pro` (sandbox), webhook destination → `/api/webhook/paddle` with transaction.completed + adjustment.* events.
- **Verified (sandbox)**: real transaction creation for Pro + Supporter via our endpoint; Paddle.js overlay opens live; webhook grant / idempotency / bad-signature 401 / refund→auto-revoke / min-amount 400 all pass. (Couldn't drive a card payment in headless automation — Paddle's iframe crashes on the automation's `en-US@posix` locale; not a real-user issue. Webhook grant path verified independently with signed payloads.)
- **GO-LIVE TODO (user)**: create LIVE Paddle keys + product/price + webhook destination (`https://pixelgarage.net/api/webhook/paddle`), set LIVE Default Payment Link to `https://pixelgarage.net/pro`, approve the domain, then swap `.env` values (backend `PADDLE_*` to live, `PADDLE_API_BASE=https://api.paddle.com`, frontend `REACT_APP_PADDLE_ENV=production` + live client token) and deploy.

## 2026-06 — Unified contact email to info@pixelgarage.net — self-tested
- SupportPage.jsx: `SUPPORT_EMAIL` and the bug-modal description changed `dev@pixelgarage.net` → `info@pixelgarage.net` (covers the two "Prefer email?" mailto links + modal copy).
- backend/core/config.py `REPLY_TO` default and backend/.env `REPLY_TO` changed `dev@pixelgarage.net` → `info@pixelgarage.net` (so all outbound transactional emails reply-to info@). ADMIN_INBOX already info@.
- Left the technical sender `RESEND_FROM = noreply@notifications.pixelgarage.net` unchanged (verified Resend domain — must not be info@).
- Verified: config loads REPLY_TO/ADMIN_INBOX=info@; grep shows no remaining dev@/support@/contact@ in non-test source; Support page screenshot shows info@pixelgarage.net.

## 2026-06 — Auto-block threshold (auto-block offenders) — tested
- Failed logins from an IP now auto-block it once a configurable threshold is crossed, so admins don't have to watch the panel.
- `core/ip_blocklist.py`: `security_settings` singleton doc (`auto_block_enabled`, `auto_block_threshold`, `auto_block_window_min`, `auto_block_hours`) with `get_security_settings` / `update_security_settings` (values clamped: threshold 2–1000, window 1–1440m, hours 1–168). `maybe_auto_block(ip)` counts `login_failed` security_events for the IP within the window and blocks via `block_ip(...,"system","auto",...)` when the count ≥ threshold.
- `routes/auth.py` login: after logging `login_failed`, calls `maybe_auto_block(ip)` (best-effort, wrapped) and logs `login_ip_blocked` scope=auto if it fires.
- `routes/admin.py`: `GET`/`POST /admin/security/settings` (require_admin).
- AdminPage Security tab: "Auto-block offenders" card at top — a Switch toggle + (when enabled) Failed-logins / Within-minutes / Block-for-hours inputs + Save.
- **Default is DISABLED** (opt-in) so it never blocks real traffic unexpectedly.
- Verified: helper logic (below/at threshold, clamp, disabled short-circuit) + live end-to-end through the real `/api/auth/login` (3 fails → auto-block → next login 403) + UI screenshot. All temp data reset to disabled default.

## 2026-06 — Lifespan migration + Auto-block offenders (admin IP blocklist) — tested
- **Lifespan migration**: server.py moved from deprecated `@app.on_event("startup"/"shutdown")` to a FastAPI `@asynccontextmanager lifespan` (calls `_run_startup()` / `_run_shutdown()`). Transparent — object storage init, all index creation, and schedulers still run. Verified live + testing_agent iteration_124.
- **Admin IP blocklist ("Auto-block Offenders")** — designed via integration_expert (Mongo-only, no 3rd party):
  - `core/ip_blocklist.py`: `blocked_ips` collection (unique `ip`, TTL on `expires_at`); `is_ip_blocked` checks `expires_at>now` (defensive vs TTL lag); `block_ip` upsert (idempotent), `unblock_ip`, `list_blocked_ips`. Startup creates the indexes.
  - `routes/auth.py` login: `is_ip_blocked(ip)` guard at the TOP (before lockout/find_user/bcrypt) → 403 "temporarily blocked" + logs `login_ip_blocked` security_event.
  - `routes/admin.py`: `GET /admin/security/blocked-ips`, `POST /admin/security/block-ip` (hours clamped 1–168; self-lockout guard → 400 code=`self_lockout` unless `confirm_self_lockout`), `POST /admin/security/unblock-ip`. All require_admin.
  - AdminPage Security tab: "Block 24h"/"Unblock" per Top-Offending-IP row, a "Currently blocked IPs" panel (expiry + unblock), and an "IP blocked" stat card. Self-lockout confirmed via dialog.
  - Verified: testing_agent iteration_124.json → **14/14 backend pass**, zero issues. UI screenshot-verified.

## 2026-06 — Suspicious IP insights + FastAPI/Starlette dependency upgrade — tested
- **Top offending IPs panel** in Admin → Security: `GET /api/admin/security-events` now also returns `top_ips` (aggregates `login_failed`+`login_lockout` by IP → failed/lockout counts, distinct targeted accounts, last-seen; top 8, sorted). New panel in AdminPage renders it above the event list; clicking a row filters to failed logins. UI screenshot-verified (6→3→1 ordering, "2 accounts" grouping, lockout badge).
- **Dependency upgrade (staged)**: FastAPI 0.110.1 → 0.140.0, Starlette 0.37.2 → 1.3.1 (major), uvicorn 0.25.0 → 0.51.0. Pydantic unchanged (2.13.4, already ≥2.9). requirements.txt pins updated.
  - Baseline smoke captured before upgrade; post-upgrade smoke identical (health 200, anon session 200, admin unauth 401, me unauth 401, weak register 422).
  - Backend boots clean; deprecated `@app.on_event` startup/shutdown still run under Starlette 1.3 (object storage + schedulers confirmed).
  - Regression: testing_agent iteration_123.json → **16/16 backend pass**, zero issues. Covered middleware order, cookie Set-Cookie attrs, CSRF double-submit, auth lifecycle, admin security-events/top_ips, payments IDOR, demo_readonly.
  - Security: `pip-audit` now shows **0 advisories** for fastapi/starlette/uvicorn (was ~22). Remaining litellm/ecdsa advisories are transitive via the emergent-managed litellm wheel (mostly proxy-server CVEs, not used here) — intentionally not bumped.
  - NOTE: full `pip install -r requirements.txt` still hits a pre-existing litellm-wheel resolver conflict (fails identically on the pre-upgrade backup) — handled by the platform's emergentintegrations install flow; unrelated to this upgrade.
  - FUTURE: migrate `@app.on_event` → FastAPI lifespan before the next major Starlette bump (works now, but deprecated).

- New `GET /api/admin/security-events?event=&limit=` (admin-gated) returns recent entries from the 90-day-TTL `security_events` collection + per-type summary counts. Verified end-to-end via temp-admin session: 200 + summary + event filter works, unauth → 401.
- AdminPage.jsx: added a "Security" tab (Activity icon) with 4 stat cards (Failed login / Lockout / Sessions revoked / Password changed), event-type filter pills, and a scrollable audit list showing event badge, timestamp, email/user_id/scope/ip/agent. UI smoke-tested via screenshot (5 seeded events rendered correctly).
- Untracked existing test reports: `git rm --cached test_reports/*.json test_reports/pytest/*.xml` (files remain on disk; car.jpg/.gitkeep/setup_pro_user.py kept tracked). `test_reports/` added to .gitignore so future reports aren't committed.

## 2026-06 — Test-source credential hygiene + test_reports gitignore — self-tested
- Removed all hardcoded account-password literals (`Demo1234!`, `Test1234!`, `PixelAds2026!`) from backend test fixtures (conftest.py + ~14 test files). Tests now read from env vars (`DEMO_PASSWORD`, `TEST_USER_PASSWORD`, `ADSENSE_REVIEW_PASSWORD`) with empty/random-strong fallbacks — no plaintext secrets in tracked source.
- Added `test_reports/` to `.gitignore` going forward.
- Verified: all test files compile, conftest imports clean. Did NOT recreate the purged demo/AdSense accounts.

## 2026-06 — Dream Ride: free-text + moderation — agent-tested
- **Frontend** (`ProfileEditor.jsx`): replaced the two make/model dropdowns with a single free-text "Dream ride" input (`dream-ride-input`, 60 char max). Pre-fills from legacy `dream_car` for existing users. `LicenseCard.jsx` now prefers a new `dreamRide` prop (falls back to legacy `dream_car`); passed from ProfilePage + PublicProfilePage. Removed unused `CAR_MAKES` import.
- **Backend**: `ProfileUpdate.dream_ride: Optional[str]` (max 60). `PUT /api/profile` moderates it via new `services/ai.py::moderate_profile_text` (OpenAI omni-moderation, safety-only, fails open, no relevance check so any real/fictional dream vehicle is fine) → HTTP 400 on unsafe text. `dream_ride` added to profile serializers (`services/users.py::public_user`, `routes/profile.py` public profile).
- Verified via curl: safe value ("1967 Shelby GT500") saves; unsafe text rejected with 400; UI shows the text field (no dropdowns) and the value renders on the license card.

## 2026-06 — "car"→"ride" terminology + full emoji removal — applied
- **Terminology**: replaced generic user-facing "car"/"cars" with "ride"/"rides" — ProfilePage & LicenseCard & ProfileEditor ("Dream Car"→"Dream Ride"), ProfileStandings & CommunityPanel (leaderboard unit "cars"→"rides"), WelcomeTour ("cars you spot", "Scan your first car"), SupportPage placeholder. **Kept "Car"** where it's the specific vehicle TYPE (VehicleInfoOverlay default type, "car, bike, boat, plane" type enumerations in Scan/Home/ResultView, "kei cars" category, "Cars & Coffee" event name, and the `Car` lucide icon / `dream-car` testids).
- **Emoji removal**: eliminated ALL user-facing pictographic emoji app-wide — frontend toasts/copy (🔓 unlocks, 💛 supporter, 🦆 April Fools, 🎉 collage/event/checkin, 👑/✨ rarity finds) and backend notification templates (🎉💛🔥🥇🏆👑). Typographic arrows (→) left as-is (not emoji). Verified zero remaining across frontend (jsx/js) and backend (py).
- Both services healthy (200/200).

## 2026-06 — App-wide text/language consistency audit — applied
Audited user-facing copy (toasts, placeholders, empty states, headings, terminology, brand, emoji) across all pages/components.
- **Clean already**: no "Forge/Forging" leftovers (all "Render"), support email consistent (dev@pixelgarage.net), brand consistent ("PixelGarage"), no stale "AI Scene" (now "Scenes"), no orphaned removed-feature copy.
- **Fixed — error toast pattern** normalized to the dominant "Couldn't …. Please try again." across AdminPage ("Action failed"→descriptive), GaragePage ("Delete failed"), RoutesGrid + RouteDetailContent (route delete), EventsPanel + EventDetail ("Try again."→"Please try again."), VehicleInfoOverlay (notes/traits/ownership).
- **Fixed — success toast punctuation**: "Event deleted." → "Event deleted" to match the no-trailing-period short-confirmation style ("Notes saved", "Traits saved", "Route deleted", "Profile updated").
- **Left intentionally** (flagged for user): emoji appear only on celebratory/milestone toasts (👑 legendary, ✨ epic, 🎉 published/checked-in, 💛 supporter, 🔓 unlock) — a consistent "delight" pattern, not on mundane confirmations. Terminology "drivers" (people) / "rides"/"cars" (casual) / "vehicles" (system/technical) is largely context-appropriate.

## 2026-06 — Vibe thumbnails + Custom background tab — agent-tested
- **Vibe thumbnails**: replaced the CSS vibe tiles with 11 generated pixel-art mood thumbnails (`/frontend/public/bg-thumbs/vibe-*.jpg`, ~176KB) matching the setting tiles' polish.
- **"AI Scene" renamed to "Scenes"** in the picker.
- **New "Custom" background tab**: moved the free-text entry out of Scenes' "More options" into its own tab. Backend adds `mode="custom"` (`services/backgrounds.py`): `validate_background` requires a non-empty prompt; `build_background_clause` renders the described background whether it's a scene, colour, gradient, or pattern (fills frame edge-to-edge for non-scene descriptions, places vehicle naturally for scenes). Scenes mode no longer sends a prompt.
- **Safety moderation** now runs for BOTH scene and custom prompts (`routes/scan.py` trigger broadened); `moderate_scene_prompt` relevance wording broadened to allow colours/gradients/patterns/textures (still rejects NSFW/unsafe/off-topic). Verified: gradient + pattern descriptions allowed, explicit text rejected.
- Verified UI: Scenes tab label, Custom tab textarea + helper + char counter, vibe thumbnails load (naturalWidth>0), trigger summary reflects "Custom"/"Scenes".

## 2026-06 — Background picker redesign — testing-agent verified (19/19 frontend checks)
Redesigned the Scan-page "Sprite background" element (design blueprint via design agent) to stop it dominating the page.
- **Collapsed by default**: a compact summary trigger (`customize-background-trigger`, shows e.g. "AI Scene · Duotone") opens an overlay — Dialog on desktop, Drawer on mobile (`background-overlay`). Scan button is no longer pushed far down.
- **Background vs Finish split**: `services/backgrounds.py` refactored so Duotone/Card are now a separate **finish** (post-effect) composable on top of ANY background mode, not standalone modes. `validate_background` accepts modes default|color|gradient|scene|photo|pattern + finish none|duotone|card (duotone needs palette). `sprites.py::finalize_sprite` applies the finish; scan worker computes card rarity when `finish=="card"`. `ScanPage.jsx` now sends the background when mode≠default OR a finish is set.
- **Progressive disclosure**: AI Scene keeps Popular + Setting + Vibe primary; Time of day, Weather and free-text are behind a "More options" Collapsible (`bg-more-options`).
- **Visual thumbnails**: 12 generated cohesive pixel-art SETTING thumbnails in `/frontend/public/bg-thumbs/*.jpg` (~224KB total); Vibe/Pattern/Duotone use CSS tiles.
- A11y: added sr-only Dialog/Drawer descriptions (silences Radix warning).
- Verified by testing agent: all 19 checks pass (collapse, overlay, 6 tabs, 12 settings + 11 vibes, progressive disclosure, composable finish, summary reflection, persist on reopen, Surprise me, all thumbnails load). Mobile Drawer variant not explicitly tested by agent (self-verified via media-query path).

## 2026-06 — New background modes + scene modifiers — agent-tested (real renders)
Added three new background modes and three scene enhancements.
- **Pattern mode** (`services/backgrounds.py::PATTERNS`): flat pixel-art patterns — carbon fiber, checkered, halftone, retro grid, camo, blueprint. Prompt-based.
- **Duotone mode** (`DUOTONES`): a two-colour luminance map (synthwave, blueprint, sepia, noir) applied to the WHOLE render in post via `services/sprites.py::_apply_duotone` (AI renders on neutral bg, then filtered).
- **Card mode**: AI renders on a neutral bg, then `sprites.py::_render_card` wraps it in a PixelGarage trading-card frame (terracotta border, cream matte, nameplate with year/make/model + rarity pill). Rarity computed in the scan worker via `services/rarity.py::compute_rarity` (community count of make+model) and passed as `card_meta` through `generate_sprite` → `finalize_sprite`. Output stays square.
- **Scene modifiers**: optional **Time of day** (`TOD`: day/dusk/night) and **Weather** (`WEATHER`: rain/snow/fog) layer onto any setting/vibe in the scene clause. **Surprise me** button (frontend) picks a random setting+vibe.
- `models/schemas.py`/`routes/scan.py`: `validate_background` handles the new modes/modifiers; scan worker computes card rarity.
- `components/BackgroundPicker.jsx`: new mode tabs (Pattern, Duotone with swatches, Card note), Time-of-day + Weather chip rows, and Surprise-me button.
- Verified: backend validation/rejection + clause generation for all new modes; real AI renders for pattern (checkered), duotone (synthwave), and card (nameplate + EPIC pill); and UI renders/interacts (screenshots).

## 2026-06 — Popular scene presets (one-tap) — agent-tested
Surface the most-used setting+vibe combos as one-tap presets in the AI Scene picker.
- `models/schemas.py` + `routes/scan.py`: scans now persist `bg_setting` / `bg_vibe` on the CarRecord (scene mode only) so combos are aggregatable.
- `routes/scan.py`: new `GET /api/backgrounds/popular` — Mongo aggregation over scene scans grouped by (setting, vibe), sorted by count, holiday scenes excluded; fills up to 5 with curated defaults (`services/backgrounds.py::DEFAULT_SCENE_PRESETS`) when usage is thin. `preset_is_valid` drops combos referencing removed keys.
- `components/BackgroundPicker.jsx`: fetches `/backgrounds/popular` and renders a "Popular" chip row (flame icon) above Setting; tapping a preset applies its setting+vibe in one tap.
- Verified: endpoint returns defaults cold, real combos rank by usage ahead of defaults with holiday excluded + dedup (temp-record test), and the row renders + applies in the UI (screenshot).

## 2026-06 — More scene presets — agent-tested
Expanded AI Scene background presets in `services/backgrounds.py` (SETTINGS/VIBES) and mirrored the keys/labels in `components/BackgroundPicker.jsx`.
- **New settings:** forest_road, parking_garage, gas_station, industrial, alpine_village, countryside (now 12 total).
- **New vibes:** blue_hour, rainy, foggy, autumn, cyberpunk_rain (now 11 total).
- Verified: new keys validate, inject into the scene clause, and render as chips (screenshot).

## 2026-06 — Holiday vibe (seasonal AI Scene theming) — agent-tested
Added a special **Holiday** vibe to the AI Scene background picker that only appears during an active holiday window and injects that holiday's theming into the sprite scene. **Uses the canonical `backend/holidays.py` registry** (the app-wide source of truth for windows/labels/badges/effects) rather than a private table, so it stays in sync with the rest of the app (badges, hunts, themes, seasonal leaderboards) and honors `PG_HOLIDAY_OVERRIDE` for founder preview.
- `services/backgrounds.py`: `get_active_holiday()` now wraps `holidays.active_holiday()`. Added `HOLIDAY_SCENE_THEMES` keyed by canonical holiday id (nye, christmas, kwanzaa, lunar, carnival, eid, holi, stpatricks, hanami, aprilfools, diwali, muertos, midautumn, oktoberfest, midsummer, halloween) — pixel-art scene wording only; unlisted ids get a generic festive fallback. `validate_background` accepts `vibe="holiday"`, resolves the active holiday and stores its canonical id (`holiday`), or drops the vibe if the window has closed. `build_background_clause` injects the resolved theme.
- `routes/scan.py`: new public `GET /api/backgrounds/active-holiday` → `{holiday:{key,label}|null}`.
- `components/BackgroundPicker.jsx`: fetches the active holiday on mount and renders a Holiday chip (party-popper icon) after the standard vibes ONLY when one is active; selecting it sets `vibe="holiday"`.
- Verified: canonical detection + override (Halloween/Diwali) inject correct theming into the scene clause, endpoint returns null out-of-window, and the chip renders + selects (screenshot with simulated window).

## 2026-06 — Sprite prompt restructured by priority (fixes AI ignoring rules) — agent-tested (real renders)
The sprite prompt in `services/ai.py::generate_sprite` was one long paragraph; the image model (Nano Banana) dropped rules buried in the middle. Rebuilt it as an explicit **numbered priority list** in the user's chosen order, with the top constraints reinforced in a closing "ABOVE ALL" line.
- **Priority order:** 1 EXACT VEHICLE/fidelity · 2 PIXEL-ART STYLE · 3 ANGLE & FACING · 4 BACKGROUND · 5 FRAMING · 6 LICENSE PLATE (conditional) · 7 NO PEOPLE · 8 GLASS & MIRRORS · 9 HOUSEKEEPING (single vehicle, no watermark/text, square 1:1 edge-to-edge).
- **Glass + mirrors combined** into one rule (#8).
- **Livery clause removed** — redundant with fidelity (#1) and plate (#6) per user.
- **Trimmed duplicated wording** in `services/backgrounds.py::build_background_clause`: removed the repeated "SQUARE 1:1 / no letterbox bars / no watermark / single vehicle" phrasing from every mode clause since rule #9 now covers it globally. Color/gradient modes keep "colour/gradient reaches every edge" (the bar-fix intent).
- Verified with real renders: plate car (BMW M2) → faithful sprite + branded PixelGarage plate, no people, front-facing; no-plate bike → coastal golden-hour scene, no invented plate, left-facing to match source. Preview only; not yet user-confirmed on device.

## 2026-06 — No-plate sprite fix — user-verified on real scan
Branded PixelGarage plate instruction was unconditional, so the model invented plates on vehicles with none. Gated plate/logo prompt on `sanitize_plate_boxes(car['plate_boxes'])`: plate detected → branded PixelGarage plate; none detected → explicit "do NOT add/invent any plate". User confirmed fixed via a real scan.

## 2026-06 — Code-review fixes (payment race, stuck-scan refund, toasts, cleanup) — self-tested
- **MEDIUM: Pro/Supporter double-grant race fixed.** `services/payments.py::process_paid_session` now uses an atomic compare-and-swap (`update_one({session_id, payment_status:{$ne:"paid"}}, ...)`) and only grants the tier when `modified_count == 1`. Prevents the Stripe webhook + browser status-poll from both passing the old non-atomic check-then-act guard and stacking `_extend_window` (2× purchased days). Verified: two concurrent `process_paid_session` calls extend `pro_until` by exactly `PRO_DAYS` (30, not 60).
- **LOW: stuck scan job now refunds its reserved quota.** New `SCAN_JOB_TIMEOUT_SEC` (default 130, < the 150s frontend poll cap). `routes/scan.py::recognize_status` fails any job stuck `processing` past the timeout (atomic `processing→error` CAS) and deletes the job_id-keyed `scan_events` reservation — so a worker restart mid-scan no longer silently burns a free-tier scan until the 100-day TTL. Worker's success/failure transitions are also `status:"processing"`-guarded to avoid resurrecting a timed-out job. Verified via poll on a seeded stale job (status→error, reservation deleted).
- **LOW: friendlier API error toasts.** Wrapped raw `err.response.data.detail` in `formatApiError` in `EventForm.jsx`, `DailyQuests.jsx`, `EventDetail.jsx`, `ShareGarageDialog.jsx`, `ScanPage.jsx` so FastAPI 422 validation arrays render as readable text instead of `[object Object]`.
- **LOW: removed unused imports** (`os` in `auth.py`; `base64` in `routes/profile.py`, `routes/scan.py`, `routes/share.py`) via ruff.

## 2026-06 — Register throttle + confirmed proxy hop count (follow-up hardening) — self-tested
- **Registration rate limit (per client IP).** `POST /api/auth/register` (`routes/auth.py`) now throttles sign-ups: reservation-first insert into a new `register_attempts` collection, then count within a rolling window; over the cap → HTTP 429 ("Too many sign-ups from this network…"). Config in `core/config.py`: `REGISTER_MAX_PER_IP` (default 10), `REGISTER_WINDOW_MIN` (default 60). TTL index (`ts`, window+10min) auto-cleans; `ip` index for counts. Closes the top residual cost-abuse vector (scripts minting many accounts for free AI). Verified: 10 succeed, 11th+ → 429; cleaned up after.
- **TRUSTED_PROXY_HOPS default 1 → 3 (empirically confirmed).** Diagnosed the Emergent ingress XFF chain: `X-Forwarded-For = "<real-client>,<cloudflare-node>,<gcp-lb>"` — the true client is the 3rd entry from the right (stable), `CF-Connecting-IP` is NOT forwarded to origin, and Cloudflare rejects spoofed CF headers (error 1000). With the old default of 1, `_client_ip` returned the CONSTANT gcp-lb IP for every request, making login lockout effectively global-per-email — a lockout-DoS vector (anyone could lock any account by email). Now keyed to the real client IP; still spoof-proof (injected leftmost XFF entries never reach position -3). Verified: 5×401→429, spoofed leftmost XFF still 429. Override via `TRUSTED_PROXY_HOPS` env if production topology differs.

## 2026-06 — Security hardening pass (SEC-001/002/003 + P3) — agent-tested 15/15
Post-audit remediation. No Critical/High existed; closed the Medium + P3 findings.
- **SEC-001 — paid AI endpoint (vehicle-info) capped by account.** `POST /api/vehicle-info` (`routes/vehicle.py`) now returns `{guest_locked: true, specs:[], summary:'', fun_facts:[]}` (HTTP 200, **no AI call**) for guests on a cache miss; guests still receive already-cached entries. Only signed-in (non-guest) accounts trigger `generate_vehicle_info`. Frontend `VehicleInfoOverlay.jsx` renders a friendly locked message (`data-testid="info-guest-locked"`) explaining specs/lore are for signed-in drivers. User decision: policy = require account (option 1).
- **SEC-002 — free-scan quota race closed.** `POST /api/recognize` (`routes/scan.py`) now uses a **reservation-first** pattern: insert a `scan_events` row keyed to `job_id`, then re-count; if `used > FREE_SCAN_LIMIT` delete the reservation and 402. Worker `_process_scan` no longer inserts `scan_events` and **refunds** (deletes the job_id-keyed reservation) on failure. Verified: 8 concurrent requests at 19/20 → exactly 1×200 + 7×402, count converges to exactly 20.
- **SEC-003 — bounded/validated image ingestion.** New `services/images.py::validate_image()` — base64 decode (`validate=True`) + Pillow `verify()`, format allowlist (JPEG/PNG/WEBP), 12 MB base64 / 9 MB raw / 40 MP caps, `Image.MAX_IMAGE_PIXELS` decompression-bomb guard; raises 400/413. Applied to scan `image_base64`, profile avatar data URLs (`routes/profile.py`), and event cover data URLs (`routes/events.py`).
- **P3 — admin search regex escape.** `routes/admin.py list_users` now `re.escape()`s the 80-char-capped search across both email+name `$regex` clauses (prevents injection/ReDoS). `.*` → literal, 0 results.
- **P3 — login-lockout IP hardening.** `routes/auth.py::_client_ip()` reads X-Forwarded-For from the **RIGHT** by `TRUSTED_PROXY_HOPS` (default 1, `core/config.py`), so a client-injected leftmost XFF can't spoof/bypass the `{ip}:{email}` brute-force key. Verified: spoofed leftmost XFF still 429.
- **P3 — profile picture validation.** `routes/profile.py::_validate_picture_ref()` allows only `/avatars/` presets, our media URLs (`/api/media/`, `pixelgarage/`), the unchanged existing value, or empty; rejects arbitrary external URLs. Data-URL avatars are `validate_image`'d before object-storage upload.
- **P3 — storage SSRF guard.** `services/storage.py::_is_safe_remote_url()` blocks loopback/link-local/private/reserved/multicast/unspecified hosts on the (dormant) http(s) fetch in `load_bytes_mime_sync`.
- Tests: `backend/tests/test_iter95_security_hardening.py` (15/15). Report: `/app/test_reports/iteration_95.json`. Guest-locked overlay frontend check marked not-testable (community has 0 collected records post 2026-07-20 reset).

## 2026-06 — Holiday date-table refresh reminder
- Added a self-reminder in `backend/holidays.py`: `COVERAGE_UNTIL` (=2030), `table_needs_refresh()` and `coverage_status()`. From **2029** it logs a startup WARNING nagging to extend `_VARIABLE`, and `GET /api/holidays/active` returns a `coverage` object.
- Added a **Founder-only in-app banner** (`HolidayTableReminder.jsx`, mounted in `Layout`) shown when `coverage.needs_refresh` is true — amber notice naming the exact file/holidays to update. Gated on `user.is_admin`; invisible to everyone else and non-blocking. `ThemeContext` now exposes `coverage`. Verified render via temporary force, then reverted.

## 2026-06 — Holiday themes v2: illustrated backgrounds, extended dates, effects moved behind content
- **Date tables extended through 2030** (`holidays.py` `_VARIABLE`) for lunar/variable holidays, using verified dates (web-checked): Lunar NY, Diwali (fixed a bad 2028 date: Oct 17 not Nov), Eid al-Fitr, Holi, Mid-Autumn, Carnival (Mardi Gras). 2030 is the practical horizon (Eid gets moon-sighting-uncertain beyond ~5 yrs). TODO note to extend yearly remains.
- **Illustrated per-holiday app backgrounds**: replaced the CSS-gradient backdrops with 15 generated cozy pixel-art scenes (decorated edges/corners, calm low-contrast centers), hosted on the CDN and referenced in `index.css` `body::after` with a subtle light/dark scrim for text readability.
- **Particle effects moved behind content**: `.holiday-fx` z-index 20 → -1 and the festive `body::after` → -2, so the layering is background image (-2) < particles (-1) < app content. Particles now drift between the elements and the background instead of over the UI.
- Verified live (Halloween override): illustrated scene renders behind readable content cards, banner + auto-apply intact, fx z-index -1 confirmed.

## 2026-06 — Holiday themes, badges & festive effects (15 holidays)
- Holidays: Lunar New Year, Diwali, Día de los Muertos, Christmas, Eid al-Fitr, Cherry Blossom (Hanami), Rio Carnival, Oktoberfest, Kwanzaa, Halloween, Holi, Mid-Autumn, Midsummer, New Year's Eve, St. Patrick's Day.
- **Backend** `holidays.py` (single source of truth): activation windows (fixed + per-year variable tables through 2028 — TODO extend yearly), `active_holiday()` with priority ordering, `GET /api/holidays/active` (public), and `PG_HOLIDAY_OVERRIDE=<id>` env hook for founder testing / scheduled promos.
- **Badges** (`badges.py`): 15 `hol_*` gold badges (awarded for any scan whose `created_at` falls in that window, via `_holiday_badges`) + `hol_globetrotter` diamond meta-badge (5 holiday badges). New lucide icons (Flower, PartyPopper, Beer, Ghost, Clover, Sun) added to `BadgeCard.jsx` + `PublicProfilePage.jsx` icon maps. Unit-verified: Halloween/Christmas-dated scans earn the right badges; June earns none.
- **Themes** (`themes.js` + `index.css`): 15 `season:true` palettes, each with a festive app background (`body::after` replacing the vehicle-grid `body::before`).
- **Effects** (`HolidayEffects.jsx` + CSS keyframes): parameterized falling/rising particle engine (snow, confetti, petals, embers, stars, clovers, lanterns, bats); hidden under reduced-motion.
- **Auto-apply model (per user spec):** NOT permanent. Off-window the themes don't exist. When a window opens the theme auto-applies for ALL users (guests included); users can disable via Settings → Appearance "Holiday themes" toggle, or override by manually picking another theme (per-holiday dismiss). Founder/admin sees all 15 in a Settings "Seasonal" section year-round for testing; regular users see only the currently-active one. `ThemeContext` handles the override; `HolidayBanner` announces it (dismiss stored per holiday+year).
- Verified end-to-end via `PG_HOLIDAY_OVERRIDE=halloween`: theme auto-applied for demo user, festive bg, 26 bat particles, banner, and Settings seasonal section all correct.

## 2026-06 — Discord community links
- Added a community Discord invite (`lib/discord.js` → `DISCORD_URL`, official brand glyph in `components/DiscordIcon.jsx`, blurple #5865F2) with label "Join the Discord" in three spots per user choice:
  - **Community/Feed page** (`FeedPage.jsx`): a CTA banner card below the intro (`discord-cta-feed`).
  - **Support page** (`SupportPage.jsx`): first item in the action list as an alt help channel (`discord-cta-support`).
  - **Onboarding** (`WelcomeTour.jsx`): a "Join the Discord" link on the final Community step (`welcome-tour-discord`).
  - All open `https://discord.gg/F58Q7HkkB8` in a new tab. Verified Feed + Support render with correct href/icon.

## 2026-06 — "Share my profile" on own Profile page
- Added a **Share my profile** button (top-right of `/profile`, non-guests only) that shares the user's public profile URL `/u/{userId}` via the unified `ShareMenu` (native sheet on mobile → Copy link + X/Facebook/WhatsApp/Instagram on desktop). No backend needed — the public profile page already exists. Verified on desktop.
- Dropped Events V2 from the roadmap per user request.

## 2026-06 — Unified share menus + Instagram option
- Introduced a shared share system so every surface behaves/looks the same:
  - `lib/socialShare.js`: `openSocialShare(network,{url,text})` for X / Facebook / WhatsApp (web intents) + **Instagram** (no web intent exists → copies link and toasts "paste it into your Instagram story/bio/DM").
  - `components/ShareOptions.jsx`: the unified list (Copy link → optional extra items → X / Facebook / WhatsApp / Instagram), plus reusable `ShareMenuItem`.
  - `components/ShareMenu.jsx`: generic link-share control (native share sheet on mobile → unified dropdown on desktop); supports `disabled`/`tooltip`.
- Wired in:
  - **Events** (`EventDetail.jsx`) and **Routes** (`RouteDetailContent.jsx`): removed their bespoke inline `share()` (link-only) and now use `<ShareMenu>` — so both gained the full Copy-link + social menu (incl. Instagram) on desktop.
  - **Sprite share** (`ShareSpriteButton.jsx`): menu now rendered via `ShareOptions` (keeps native image share + Download Snap), gaining Instagram.
  - **Garage collage** (`ShareGarageDialog.jsx`): after "Create & share link" it now reveals an inline `ShareOptions` panel (Copy link + Open preview + socials incl. Instagram) instead of only native-share/clipboard.
- Verified on desktop (headless): Garage dialog ready-panel and Route detail dropdown both show Copy link + X/Facebook/WhatsApp/Instagram (Instagram item present). Frontend compiled clean.

## 2026-06 — Scan Results page reordered (ResultView.jsx)
- New top-to-bottom order per user request: (1) car name + action buttons (Scan Again / Collect / Collect & Scan Another / Re-forge*), (2) photo/sprite viewer with Shuffle Background + Share Sprite buttons and the fan-art disclaimer, (3) "I own this vehicle" toggle, (4) vehicle info tiles, (5) vehicle paragraph (blurb), (6) trait pills, (7) notes entry. Demo sign-up nudge sits right below the sprite viewer for guests. Margins normalised to `mt-6` for moved blocks. User verified correct.

## 2026-06 — Background removal switched from chroma-key to neural segmentation (rembg / BiRefNet)
- ROOT CAUSE (permanent): colour chroma-keying can NEVER be reliable — any key colour collides with vehicles of that colour (green key → green cars erased; magenta key → magenta/pink cars erased). This was a whack-a-mole with no winning colour.
- FIX: replaced colour keying with **content-based neural subject segmentation** using `rembg` + the `birefnet-general-lite` model (highest-quality edges that fit the container; `birefnet-general` at ~1GB OOMs). The model identifies the vehicle as the salient foreground regardless of paint colour, so cutouts are clean for EVERY colour (green, magenta, white, black, etc.).
  - `services/sprites.py`: new `segment_cutout(img)` (lazy-loaded, reused rembg session `birefnet-general-lite`, `post_process_mask=True`, autocrop). Old `green_screen_cutout` (magenta keying) removed. `finalize_sprite` now uses `segment_cutout`.
  - `services/ai.py` sprite prompt: render on a plain uniform neutral light-grey studio background (no longer magenta); glass still rendered OPAQUE so no interior holes. Removed the "no magenta on the vehicle" constraint.
  - Added deps to requirements.txt: rembg==2.0.77, onnxruntime==1.27.0, pymatting, scikit-image, scipy, numba, llvmlite, imageio, networkx, tifffile, pooch, lazy-loader, flatbuffers.
- VERIFIED end-to-end: real scan of a **lime green Lamborghini Gallardo** → `sprite_suspect: False`, full green body preserved, opaque windows, clean edges (the exact reported failure case). Also validated finalize_sprite on a black car (no artifacts). ~11s CPU inference per sprite (model loaded once at first use).
- The `sprite_suspect`/Re-forge feature remains as a safety net but rarely triggers now.

## 2026-06 — UI polish
- Replaced app branding icon with a new cute pixel-art retro garage icon.
  - Regenerated icon (previous session URL expired).
  - Overwrote PWA icons: `frontend/public/icon-192.png`, `icon-512.png`, `icon-180.png`.
  - Added `frontend/public/logo-header.png` and used it in `Layout.jsx` header (replaced Gauge lucide icon).
- Verified UI text: footer ("...powered by Gemini Vision + Nano Banana"), scan page copy, "Capture & Analyze" button, and no vehicle summary sentence on ResultView.
- Replaced app icon on the login/AuthPage too (was still the old Gauge icon).

## 2026-06 — Scan flow + mobile nav overhaul
- Header: nav tabs + Pro + logout collapse into a hamburger dropdown menu on mobile (<md); full nav on desktop. Fixes crowded mobile header.
- Scan page copy: "Scan and collect any ride" / "you scan it, we identify it, you collect it in your PixelGarage" / button "Scan & Analyze".
- Processing overlay: title now "Analyzing…", vehicle-agnostic non-repeating log lines, added a cozy retro striped progress bar along the bottom of the box. Removed the "SCANNING CHASSIS // IDENTIFYING VEHICLE" loading toast.
- Decoupled recognition from saving (backend `collected` flag):
  - `/recognize` now creates an uncollected record (not shown in garage/feed/map/profile). Still counts toward the monthly scan limit.
  - New `POST /api/garage/{id}/collect` marks it collected and awards badges.
  - Garage/feed/map/profile/public-scan queries filter `collected != false`.
- ResultView now shows 3 actions: **Scan Again** (no save), **Collect** (save -> garage), **Collect & Scan Another** (save -> new scan). Verified e2e (Audi TT RS scan -> collect -> appears in garage).

## 2026-06 — Auto-delete uncollected scans
- Uncollected scans are now deleted immediately: on "Scan Again" (frontend DELETE) and defensively at the start of every `/recognize` (delete_many uncollected for the user). At most one transient uncollected record exists.
- Decoupled monthly scan-limit counting from records: added `scan_events` collection logged on each `/recognize`; `scans_this_month` now counts `scan_events` (so deleting uncollected records doesn't let users bypass the free-scan cap). Note: this reset historical usage counts (pre-existing users start fresh this month).
- Renamed location label "Tag capture location" -> "Tag scan location".

## 2026-06 — Sprite angle & style
- Changed `generate_sprite` prompt in server.py from flat side-profile to a 3/4 FRONT angle viewed slightly from above, with stronger cel-shaded pixel-art styling (bold outlines, flat color bands, crisp aliased edges). Verified live e2e (Audi TT RS scan renders new angle/style).

## 2026-06 — Per-card media toggle (garage + feed)
- New reusable `CardMediaToggle` component (Sprite/Photo segmented pill) added to each vehicle card.
- Garage (`Gallery.jsx`): removed hover-to-show-sprite; each card now has its own toggle (defaults to Sprite). Delete button is now always visible (mobile-friendly).
- Feed (`FeedPage.jsx`): removed the global `MediaToggle`; each card toggles independently (defaults to Sprite).
- `MediaToggle` retained (still used on Map page). Verified live on both pages.

## 2026-06 — Toggle animation, map default, garage cutoff
- Sprite/Photo toggle now cross-fades the image (`animate-in fade-in duration-300`, keyed on mode) on garage + feed cards.
- Map page: removed the Sprite/Photo toggle; popups always show the sprite (fallback to photo). Deleted unused `MediaToggle.jsx`.
- Garage cutoff fix: cards changed from `aspect-[4/3]` to `aspect-square` so square sprites fit without `object-cover` cropping. Verified live.
- Follow-up: garage cards now fully match the feed — `aspect-video` image area + `lg:grid-cols-3` grid (dropped the 4-col layout). Resolves remaining perceived cutoff by making garage render identically to feed.

## 2026-06 — Feed card flip
- Feed cards now flip on click/tap (CSS 3D flip, no library). Front keeps sprite/photo + make/model/year/color and a "FLIP" hint; removed driver/date from front.
- Back layout: driver name+icon top-left, date/time underneath, mini Leaflet map on the right, location coords underneath the map. When no location: a box with a pin + "No location available".
- Mini map renders lazily only when a card is flipped (perf); `InvalidateSize` refreshes Leaflet after the flip. Verified live (located + no-location cases).

## 2026-06 — Feed card back: place names + richer content
- Added lazy client-side reverse geocoding (OpenStreetMap Nominatim, zoom=10 city-level) to show a friendly place name (e.g., "East Marlborough Township, PA") instead of raw coords; falls back to coords if geocoding fails.
- Back now shows: larger circular driver avatar + "Spotted by [name]", date/time, the AI one-sentence vehicle description, mini map, and city-level place name. Verified live.
- AI `description` prompt changed to a general make/model summary (typical characteristics/reputation), not the specific pictured vehicle. Applies to new scans only.

## 2026-06 — Tap mini map -> Map page
- Clicking/tapping a located feed card's mini map opens `/map?lat&lng&id` (click-capture overlay stops the flip).
- MapPage reads focus params (`useSearchParams`): centers + zooms (15) on the scan and auto-opens that marker's popup via `markerRefs`. Verified live (MSC World America -> Longwood Gardens).

## 2026-06 — Located flag on garage cards
- Added the same "located"/"approx" MapPin flag (from feed) to garage cards, positioned bottom-right of the image so it doesn't collide with the delete button or Sprite/Photo toggle. Verified live.

## 2026-06 — Profile editor
- New Edit button on Profile page opens a `ProfileEditor` dialog (`/app/frontend/src/components/ProfileEditor.jsx`).
- Avatar: 10 pre-made pixel-art avatars (`/frontend/public/avatars/av1..10.png`, themed like the app icon) + custom upload (downscaled to 256px, stored as base64 in user.picture).
- Driver name: editable; on save propagates to all the user's scans via `update_many` on car_records (feed "Spotted by", etc.).
- Bio: max 250 chars (Pydantic-validated, 422 on overflow) with live counter.
- Dream car: dependent Make -> Model dropdowns from `/frontend/src/lib/carData.js`.
- Garage/home location: generalized city search via Nominatim (city/state only, no exact address).
- Backend: `PUT /api/profile` (update_profile) + `public_user` now returns bio/dream_car/home_location. Tested end-to-end (iteration_11.json, 10/10 frontend pass, backend verified by curl). No bugs.

## 2026-06 — Profile v2 (email, avatars, public profiles)
- Email change: editor has email + current-password fields (email accounts only). `PUT /api/profile` verifies bcrypt password (403 wrong, 409 taken, 400 for google accounts) against full user doc.
- Avatars: regenerated 10 borderless pixel-art avatars; all avatar displays now circular & borderless (header, profile, editor, feed, map). Custom upload still supported.
- Avatar propagation: added `user_picture` to CarRecord; set on /recognize; propagated to records on profile save; Feed/Map show driver avatar. Backfilled legacy records (linked user_id + user_picture by matching user_name -> users; 0 orphans remain).
- Map cards: added "Spotted by" + small circular avatar (mirrors feed).
- Public profiles: new `GET /api/users/{id}/public` + `/u/:userId` page (avatar, name, collected count, dream car, garage location [name only], badges as a ROW). Clicking a driver avatar/name on Feed or Map opens it. Frontend guards against missing user_id (no broken /u/undefined).
- Profile page: "Garage Location:" label prefix.
- Verified: backend via curl (email flow + public endpoint) + live (map->public profile, avatar propagation, spotted-by). iteration_12 flagged legacy user_id=None which is now fixed & re-verified live.

## 2026-06 — Fixes: garage card location + feed flip overlays
- Garage cards: removed the "Located" chip; located scans now show date/time above the reverse-geocoded location (city, region + pin) in the bottom-right.
- Feed flip bug: the Sprite/Photo toggle and located chip persisted (mirrored) through the flip animation. Fixed by gating both on an `overlayVisible` state — hidden on flip start, restored only via `onTransitionEnd` when back on the front face. Verified by testing_agent (iteration_13, 100%, no mirrored flash, regressions pass). Added data-testid to CardMediaToggle wrapper.

## 2026-06 — Vehicle info pages (Garage)
- Clicking a garage card opens a full-screen overlay (`VehicleInfoOverlay.jsx`, rendered via React portal to document.body so it sits above the header).
- Contents: full uncut image (object-contain) with Sprite/Photo toggle; chunky two-color make+model; year/range; AI spec chips (styled like scan stat cards); one-paragraph Wikipedia-style summary; 2-3 fun facts under "Garage Lore".
- Backend: `POST /api/vehicle-info` (Gemini via existing LlmChat pattern, `generate_vehicle_info`) returns {specs[], summary, fun_facts[]} adapted to vehicle type; cached in `db.vehicle_info` by make|model (generate-once). Client also caches per make/model per session.
- Carousel: infinite prev/next arrows + swipe + keyboard (←/→), Escape/X to close. Gallery cards get onOpen; toggle/delete stopPropagation.
- Verified by testing_agent (iteration_14, 100%, all flows incl. wrap-around + portal hit-test). Backend curl-verified (Porsche 911 -> 7 specs).
- Mobile fix: carousel arrows were vertically-centered (top-1/2) and overlapped the info content on narrow screens. Now responsive — bottom-left/right corners on mobile (bottom-5), vertically-centered sides on desktop (sm:top-1/2); content gets pb-28 on mobile. Verified by testing_agent (iteration_15, 100%, mobile + desktop).
- Mobile arrows v2: user wanted them PINNED to the viewport bottom. Root cause: overlay's `backdrop-blur` created a containing block trapping `position:fixed` children (they scrolled with content). Fix: render the mobile nav as a SIBLING of the blurred overlay inside the same portal to document.body, so `fixed` anchors to the viewport. `pointer-events-none` on the row + `pointer-events-auto` on buttons keeps taps/scroll passing through the gap. Verified by testing_agent (iteration_16, 100%, Δy=0 after scroll; desktop unchanged).

## 2026-06 — Backend refactor for maintainability
- Split monolithic `backend/server.py` (931 lines) into a clean package layout:
  - `core/`: `config.py` (env/constants), `db.py` (Mongo client), `deps.py` (`current_user`)
  - `models/schemas.py`: all Pydantic request/response models
  - `services/`: `ai.py` (recognize/sprite/vehicle-info + image helpers), `users.py` (pro/quota/public_user), `payments.py` (grant_pro/process_paid_session)
  - `routes/`: `auth.py`, `scan.py`, `garage.py`, `profile.py`, `vehicle.py`, `community.py`, `payments.py` (each an APIRouter)
  - `server.py` is now a 77-line bootstrap: app, CORS, router includes, startup indexes + demo seed, shutdown.
- API surface unchanged (all `/api/*` paths identical). Verified via curl: root, badges(12), no-auth 401, login/me/profile/garage/feed. Existing pytest suite untouched and compatible.

## 2026-06 — Routes feature (track & share drives)
- New backend module `routes/trips.py` + `services/geo.py`:
  - `POST /api/routes` (name, notes, points[], source live|manual|gpx, vehicle_id?, visibility public|unlisted, driven_at) — server computes haversine distance, attaches Open-Meteo weather at start (free, no key, 5-min cache), denormalizes owned vehicle.
  - `GET /api/routes` (my routes), `GET /api/routes/feed` (public only), `GET /api/routes/{id}` (full, unlisted = link-only), `DELETE /api/routes/{id}` (owner only), `GET /api/weather`.
  - Pydantic Literal validation on source/visibility (422 on bad values). New `db.routes` collection + indexes.
- Frontend: nav "Routes" tab; `RoutesPage` (My Routes / Explore tabs + New Route chooser), `RouteRecordPage` (Live GPS watchPosition record / Manual map-draw / GPX import), `RouteSaveDialog`, `RouteDetailPage` (map, stats, weather, vehicle, driver, share link, delete). `RouteMap` (Leaflet polyline) + `routeUtils` (haversine, GPX parse, formatters, weather icons).
- Note: browser background GPS tracking is not possible; Live mode records only while the app is foregrounded (documented in UI).
- Verified: testing_agent iteration_18 — 17/17 backend pytest + all frontend flows pass, no regressions from the earlier server.py refactor.

## 2026-06 — Garage scaling (server-side pagination, Option A)
- `GET /api/garage?type=&sort=&skip=&limit=` now filters/sorts server-side and paginates (page size 24, max 50). Removes the old 500-record cap. `sort=make|type` uses case-insensitive collation; `type=Car` includes legacy records with missing vehicle_type.
- New `GET /api/garage/type-counts` -> {total, counts{}} powers the filter chips accurately across the whole collection (declared before /garage/{id} so it isn't captured as a record id).
- Frontend GaragePage: loads counts once, loads list per-page, reloads page 0 on filter/sort change, "Load more" (garage-load-more) appends. Delete refreshes counts.
- Verified: backend curl (type-counts, pagination, case-insensitive make sort, Car filter, route ordering) + frontend screenshots (filter + sort). Load-more logic mirrors the already-tested Feed pattern.

## 2026-06 — Search on Garage & Feed
- Backend: `GET /api/garage?q=` and `GET /api/garage/type-counts?q=` + `GET /api/feed?q=` — case-insensitive regex match. Garage searches make/model/year/color/body_type; feed also matches user_name. Search combines with the garage type filter via $and; type-counts reflect the searched subset.
- Frontend: debounced (350ms) search boxes on GaragePage (garage-search-input) and FeedPage (feed-search-input) with clear buttons; chips/counts update to the searched subset; grandTotal preserved for empty-garage detection. Added a request-id guard so a stale response can't overwrite a newer search.
- Bug fix: AdSense async TagError ("adsbygoogle.push ... already have ads") on Feed — caused by AdSlot remounting when search reset items to null. Fixed by mounting AdSlot once above the results branch.
- Verified: testing_agent iteration_19 — 24/24 backend pytest + all frontend search flows + AdSense regression (7 sequential searches, 0 errors/overlays). No regressions.

## 2026-06 — Search now index-backed ($text)
- Replaced the O(N) case-insensitive regex search with a MongoDB `$text` index on car_records (make, model, color, body_type, user_name), created in server.py startup (name record_text). Serves both Garage and Feed search.
- Search uses quoted PHRASE queries ($search: '"<q>"') to keep all-terms-adjacent semantics and avoid $text's default OR-tokenization (which had matched a no-match hyphenated query on the global feed).
- Behavior change: whole-word matching now (e.g. "porsche", "911", multi-word "911 gt3 rs" work; partial fragments like "porsch" no longer match). `year` dropped from search fields ($text indexes strings only; numeric years never matched the old regex either).
- Verified: pytest tests/test_search_feature.py 24/24 pass; curl confirms porsche(7)/911(2)/"911 gt3 rs"(1)/panamera(5)/boeing(1)/audi(1), feed porsche(11).

## 2026-06 — Search autocomplete
- New shared SearchBox component with a suggestion dropdown + keyboard nav (Arrow/Enter/Escape), clear button, and suppress-after-pick. Used on Garage and Feed.
- Backend: services/search.py suggest_terms + GET /api/garage/suggest & GET /api/feed/suggest — SUBSTRING (partial) match on make/model, returns distinct makes then 'make model' combos ranked by frequency (top 8). Bridges the whole-word $text gap: typing 'porsch' suggests 'Porsche', picking it runs the fast $text search.
- Placeholders set to "Search make or model…" to match what suggestions cover; blurTimer cleanup on unmount; route-ordering guard comment added.
- Verified: testing_agent iteration_20 — 48/48 backend pytest (new test_suggest_feature.py + prior search tests) + all frontend autocomplete/keyboard/clear/feed/AdSense flows. Zero bugs.

## 2026-06 — Optional notes on scans
- Added an optional `notes` field to car_records + `PUT /api/garage/{id}/notes` (owner-only, max 1000 chars, blank clears to null).
- Frontend: new "My Notes" section in the Garage VehicleInfoOverlay, rendered below Garage Lore (fun facts). Editable textarea with char counter + Save (disabled unless changed); shows toast on save; parent garage items update so notes persist across carousel navigation/reopen.
- Verified: curl (set/persist/clear/404) + screenshots (renders below fun facts, save → "Notes saved" toast, button disables). Demo test note cleaned up.

## 2026-06 — Mark vehicles as "Owned"
- Backend: added `owned` bool to car_records. POST /api/garage/{id}/collect accepts optional {owned} (backward compatible). New PUT /api/garage/{id}/owned toggle (owner-only). GET /api/users/{id}/public now returns owned_vehicles (collected+owned+sprite, newest 60, sprite_image $nin [None,'']).
- Frontend: "I own this vehicle" toggle in scan ResultView (sent on collect); "OWNED" chip on garage cards (Gallery); owned toggle in the garage info overlay; public profile "OWNED RIDES" section with small sprite thumbnails.
- Public profile sprites: new lib/spriteBg.js removes the baked-in solid dark background via an edge flood-fill (preserves dark vehicle bodies) → sprites render transparent with no card, just vehicle + name.
- Verified: testing_agent iteration_21 (17/17 backend owned tests + all frontend flows, 0 bugs) + screenshots of the transparent OWNED RIDES row across varied sprites (red/white/black/green).

## 2026-06 — Owned chip + flood-fill fixes
- Moved the garage "OWNED" chip out of the image into the card footer's bottom-right (stacked above location when present) so it no longer clutters the sprite/photo.
- Fixed public-profile sprite background removal eating dark car bodies: lowered flood-fill tolerance 46→34 in lib/spriteBg.js. Verified on black Panamera (body preserved) plus red/white/green sprites (bg fully removed) via magenta-composite inspection.

## 2026-06 — Sprite background: matte-fringe fix
- The tolerance-34 flood fill left a grey anti-aliased halo around each sprite on the public profile. Added a hysteresis pass to lib/spriteBg.js: after the safe flood (tol 34), erode up to 2px into pixels still near the bg color (tolHigh 90). Removes the fringe without eroding the (differently colored) car body. Verified on red/white/black/green sprites — halo gone, black Panamera body intact.

## 2026-06 — Reverted sprite background removal
- Per user request, removed the client-side sprite background-removal feature (deleted lib/spriteBg.js). Public profile "OWNED RIDES" sprites now render in their card-cozy frames with original backgrounds, as before. Rest of the Owned feature unchanged.

## 2026-06 — Additional AdSense placements
- Injected AdSlot units: Feed (top/mid/end), Garage (mid interleaved after first half when >6 items, end), Scan/Map/Routes (bottom).
- Fixed missing `AdSlot` import in pages/RoutesPage.jsx (would crash the Routes page).
- Verified via authenticated screenshots: all slots render, no adsbygoogle TagError in console. Ads hidden for Pro users.

## 2026-06 — Unified Filter & Sort menus
- New reusable `FilterSortMenu` popover (components/FilterSortMenu.jsx) with an active-filter count badge.
- Garage: removed the vehicle-type pills and standalone sort dropdown; replaced with the unified menu (type + sort).
- Feed: added the menu (vehicle type + sort). Backend `/api/feed` now accepts `type` & `sort`; added `/api/feed/type-counts`.
- Routes: added a routes-specific menu — "Recorded via" (all/live/manual/gpx) + sort (newest/oldest/longest/shortest). Backend `/api/routes` and `/api/routes/feed` now accept `sort` & `source`.
- Verified: curl (feed type-counts/filter/sort, routes sort/source) + screenshots (Boat filter → 2 cards, active badge, all popovers render).

## 2026-06 — Reset filters link
- FilterSortMenu now shows a "Reset filters" link (top of popover) whenever any section differs from its default; clicking resets all sections to defaults. Sections pass `defaultId` (type/source="all", sort="newest"). Applied on Garage, Feed, Routes. Verified via screenshots.

## 2026-06 — Vehicle-sprite background pattern
- Replaced the radial-gradient dot background texture (body::before) with a tiled SVG data-URI of chunky 16-bit vehicle silhouettes (car, truck, motorcycle, plane, boat), small enough to read as an allover pattern. Kept the original subtle tinting: foreground-tone + coral primary-tone sprites at ~5-7% alpha; separate light/dark tiles. 260x180 repeating tile. Applies app-wide. Verified both themes via screenshot.

## 2026-06 — Background: legible line-art sprites + parallax
- Replaced the chunky pixel silhouettes with crisp Lucide line-art vehicle icons (car, truck, bike, plane, sailboat) for much better legibility; kept subtle foreground + coral-primary tinting, separate light/dark tiles, 260x180 repeat.
- Added gentle scroll parallax: App.js scroll listener sets --bg-shift = -scrollY*0.15 (rAF-throttled); body::before uses background-position: 0 var(--bg-shift). Verified: shift updates 0 -> -180px on scroll; both themes render.

## 2026-06 — Background grid + subtler tint
- Rearranged the vehicle-sprite background into a regular 3x3 grid (60px cells, 180px repeating tile) with an alternating foreground/coral checkerboard tint (mirrors the old two-layer dot spacing).
- Reduced icon alpha to ~0.045-0.055 to minimize interference with foreground text. Parallax drift retained. Verified both themes.

## 2026-06 — Non-vehicle rejection rules
- Tightened recognize_car AI prompt with an eligibility rule: a subject qualifies only if a person can ride/board it AND it has multiple moving parts. Bicycles/scooters/surreys/skateboards/golf carts etc. -> classified (Other if no specific type). Push mowers, skis, snowboards, sleds, hand tools, appliances -> rejected (vehicle_type="None", no sprite, not collectible).
- Verified live: skateboard -> Other (sprite made); push mower -> None; skis -> None.

## 2026-06 — Friendly non-vehicle rejection UI
- Scan toast for rejected items now reads "That's not something you can ride!" with description "Try a car, bike, boat, plane, or other vehicle with moving parts."
- ResultView unknown-state redesigned: eyebrow "not a rideable vehicle", heading "Hmm, can't add that one", plus an explanatory line; sprite placeholder text updated. Collect is still disabled for rejected scans.

## 2026-06 — Contextual rejection nudge
- recognize_car now returns a "hint" field: on rejection, a short playful sentence naming what was seen and suggesting a related rideable (e.g. horse -> carriage/surrey). Added hint to CarRecord schema; scan.py stores it only for rejected scans.
- ResultView rejection message and Scan toast now show the AI hint when present (fallback to generic copy). Verified live: horse -> None + hint "That's a horse — try a horse-drawn carriage or a surrey instead!".

## 2026-06 — Settings page
- New Settings page (/settings) + SettingsContext (localStorage): theme (light/dark), reduced motion (a11y), default card view (sprite/photo), default scan location precision (exact/approx), distance units (km/mi).
- Nav: Settings added as last item (rightmost horizontal / bottom vertical); removed the header light/dark toggle.
- Wired prefs: Gallery & FeedCard initial media, ScanPage precision init, routeUtils.formatDistance units; reduced-motion adds html.reduce-motion class (disables parallax + minimizes animations), reset immediately on toggle.
- Tested by testing agent (iteration_22): 100% frontend pass after fixing a missing useSettings import in FeedPage.jsx.

## 2026-06 — Settings sync + temp units + delete account
- Settings now sync to the account (server-side): added `preferences` on user doc, `PUT /api/settings`, and `/auth/me`/login/register return preferences. SettingsProvider moved inside AuthProvider; hydrates from server on login (server wins), still localStorage-backed for logged-out/offline. Theme also synced (ThemeContext exposes setTheme; SettingsContext.setThemeSynced persists it).
- Temperature units (C/F): new tempUnit pref + formatTemp() in routeUtils reading pg-temp-unit; RouteDetailPage weather uses it. Distance + Temperature combined into one "Units" card in Settings.
- Delete account: DELETE /api/account purges car_records, routes, scan_events, user_sessions, payment_transactions, login_attempts (by email), and the user doc, then clears the session cookie. Settings page has a danger section + confirmation dialog; on confirm clears user and routes to /login. Verified via curl (register temp user -> PUT settings -> me returns prefs -> DELETE -> me 401 + login 401).

## 2026-06 — Export my data
- GET /api/account/export now returns a ZIP (data.json with metadata + scans/ folder of separate photo - GET /api/account/export returns full JSON dump (account + all scans incl. photos/sprites + all routes + counts). Settings page "Export my data" row downloads it as pixelgarage-export-<date>.json client-side. Verified: 200, ~9.4MB for 12 scans, fast. (Fixed a transient profile.py corruption during edit.) sprite image files; each scan has a "files" map). Settings "Export my data" downloads pixelgarage-export-<date>.zip. Verified: 200 application/zip, 7MB / 23 entries for 12 scans.

## 2026-06 — Badge Vault overlay + mystery badges
- Removed the inline Badge Vault from the profile page; it now opens as an overlay (BadgeVault.jsx Dialog) when the "Badges" stat tile is clicked/tapped.
- Overlay sorts earned badges first (full detail); unearned badges render as mystery cards (dashed blank shape + "?", "?????", no name/description) to spark discovery. Public profile badge display unchanged (uses its own markup, earned-only).

## 2026-06 — Badge unlock celebration
- Added canvas-confetti. On collect, if new_badges returned: fire a two-sided confetti burst (skipped under reduced-motion) + a celebratory toast featuring the badge name(s) — single: "Badge unlocked: {name}!"; multiple: "N badges unlocked!" with names in the description.
- New badge ids stored in localStorage (lib/badges.js); Profile "Badges" tile shows an "N new" indicator, cleared when the vault overlay opens. Verified indicator + clear e2e via injected localStorage.

## 2026-06 — Routes across Feed, Map & Garage
- Backend: /routes & /routes/feed now return a downsampled `path` (<=50 pts); new GET /map/routes returns public routes (start pin + path + driver info).
- Route page is now recording-only (live / draw / GPX option cards); removed Explore + My Routes tabs and filter menu.
- New components: RoutePreview (SVG minimap), RouteFlipCard (flip: preview→details+Driven by+View route), RoutesGrid (self-contained fetch+filter+paginate), CategoryToggle.
- Feed & Garage: Vehicles/Routes toggle; per-category filter/sort (vehicles: type+sort; routes: source+sort). Feed routes = public (with driver); Garage routes = the user's own.
- Map: public routes as teal square pins (vs coral scan dots) + Scan/Route legend; route popup shows minimap, name, distance/duration, date/time, and "Driven by" driver + avatar.
- Tested (iteration_23): 100% backend (24/24) + 100% frontend, no bugs. Vehicle regressions intact ("Spotted by" kept for scans).

## Garage collage share — "No background" option (2026-06)
- Added a background on/off option to the "Share your garage" collage (parity with the single-sprite share). `ShareGarageDialog.jsx`: new `share-garage-nobg-toggle` pill (only shown when at least one shareable vehicle has a `sprite_transparent` cutout); picker thumbnails reflect the toggle; toggling clears any minted link so a fresh collage is generated. `POST /garage/share-collage` now takes `no_bg`.
- Backend (`routes/share.py`): `GarageShareRequest.no_bg`; persists `garage_share_no_bg` on the user; `_collage_src(rec,no_bg)` picks `sprite_transparent` when off (falls back to composited if a record has no cutout). `GET /garage-share/{id}` returns `no_bg` + the chosen sprite src; `GET /gs/{id}/collage.png` OG image uses the same source. `GET /garage/shareable` now also returns `sprite_transparent` for the picker preview.
- Verified via curl (demo account): no_bg=true → transparent sprite (len 909382), no_bg=false → composited (len 1604070); collage.png renders 200 in both modes. Showcase sprite re-render remains PAUSED per user. Demo test collage cleaned up. UI toggle NOT self-verified (user will test).

## BG toggle consistency + stable sprite framing (2026-06)
- Fixed 3 items: (1) Garage collage share BG pill was inverted — now highlights primary when background is ON ("With background") and greys when OFF, matching the garage-overlay/feed toggles. (2) Scan-results "Hide/Show background" button had no toggle color — converted to the same primary-fill pill (`result-bg-toggle`), showing "Background"/"No Background". (3) Removing the background no longer resizes the sprite window.
- Root cause of #3: `sprite_transparent` was the tight autocropped rembg cutout (arbitrary aspect), while `sprite_image` is a 1024² composited canvas. `services/sprites.py`: added `_place_cutout` + `frame_cutout`; `finalize_sprite` now stores the transparent sprite framed on a 1024² canvas at the same scale/position as the composite. Migrated all existing records via `backend/reframe_transparent.py` (idempotent; scanned=77 updated=77). Verified both sprites are 1024×1024 and the vehicle sits in the identical frame on toggle (screenshot).

## Share-snap wordmark font match (2026-06)
- Fixed the Polaroid "share snap" PixelGarage wordmark rendering thinner than the header. Root cause: `_brand_font` in `routes/share.py` called `set_variation_by_axes([100, weight])`, but the Fredoka variable font axes are ordered [Weight, Width] — so 100 landed in Weight (clamped to 300/thin) and the intended weight landed in Width. Corrected to `set_variation_by_axes([weight, 100])` and bumped the wordmark call to `_brand_font(38, 700)` to match the header's Fredoka `font-bold` (700).
- Verified: font-render comparison (300/600/700) confirms 700 is properly bold; backend import + Polaroid endpoint 200. User to confirm on their share snap.

## Admin Users tab — stats grid, Founder-only pill, profile links (2026-06)
- Combined the "Founder"/"Owner" pills into a single "Founder" pill (founder reserved for bootstrap admin only via services/users.py user_is_founder). No "Owner" pill remains anywhere in the Users list.
- Added a user-statistics summary grid to the Admin > Users tab backed by GET /api/admin/user-stats: {total_users, active_7d, active_30d, new_7d, new_30d, admins, pro, guests_online}. Active counts intersect active sessions with existing real (non-guest) user IDs so orphaned sessions can't inflate the number beyond total_users.
- User avatars and driver names in the Users list are now clickable and navigate to the public profile (/u/:userId).
- Authorization: /api/admin/user-stats returns 401 (unauthenticated), 403 (non-admin), 200 (admin) — verified.
- Verified: testing agent iter79 — backend 100% (new tests/test_admin_users_and_stats.py, 9 pass), frontend 100% (stats grid renders, single Founder pill, avatar+name -> /u/:userId). No bugs.
- Cleanup done: reverted the temporary demo-account admin elevation used for testing; purged all 80 stale guest/demo accounts + sessions; removed throwaway test_*@pixelgarage.io accounts. DB now holds exactly 2 real users (demo + founder/bootstrap admin) and 0 guests.

## Admin Users stats — sparklines + Supporters tile (2026-06)
- GET /api/admin/user-stats now returns a 14-day `trend` {days, signups, active, registered} and a `supporters` count (users with supporter_until in the future).
- AdminPage.jsx: new SVG `Sparkline` component; StatCard accepts an optional `trend`. Sparklines added to Registered (cumulative), Active·7d (daily distinct actives) and New·30d (daily signups). Added a "Supporters" tile (Heart) and a "Guests online" tile; grid relaid to lg:grid-cols-4 (8 tiles). testids: admin-stat-supporters, admin-stat-guests, admin-stat-{registered|active-7d|new-30d}-spark.
- Verified: backend curl returns trend arrays + supporters; screenshot confirms sparklines render on the 3 tiles + Supporters tile shows. Temporary demo admin elevation reverted after; DB clean (2 real users, 0 guests).

## Admin stats — clickable segment filters (2026-06)
- Admins / Pro / Supporters stat tiles are now clickable to filter the Users list to that segment (toggle off / Registered tile / Clear-filter button resets to all). Active tile shows a primary ring.
- Backend GET /admin/users accepts `segment` (all|admins|pro|supporters); role segments fetch the full set then filter on computed flags (is_admin/is_pro/is_supporter). Added is_supporter to the user row.
- Verified: curl (admins/pro return both seed admins, supporters empty) + screenshot (active ring + "Filtered to Admins" indicator + Clear filter). testids: admin-segment-active, admin-segment-clear. Temp demo admin reverted; DB clean.

## Fix — non-canonical vehicle_type ("SUV") normalization (2026-06)
- Root cause: the app supports exactly 15 canonical vehicle types (Car, Motorcycle, Scooter, Bicycle, Truck, Van, Bus, Utility, Tractor, Recreation, Boat, Airplane, Helicopter, Train, Other). The recognition model occasionally ignored the enum and returned a body-style/synonym (e.g. "SUV", "Crossover", "Pickup", "Sedan"), and scan.py stored it verbatim — creating orphan categories that don't match the Garage/Community type filters, Profile breakdown, or badge counting.
- Fix: new services/vehicle_types.py `normalize_vehicle_type()` (canonical set + synonym/body-style map, unknown-vehicle fallback -> "Other"); wired into routes/scan.py so the recognized vehicle_type is coerced onto the canonical set before persisting (body_type still keeps the specific style e.g. "SUV"). Strengthened the ai.py recognition prompt to explicitly classify SUVs/crossovers/sedans/coupes as "Car" and put the body style in body_type.
- Verified: unit checks (SUV/Crossover/Sedan->Car, Pickup->Truck, Yacht->Boat, Jet->Airplane, Golf Cart/Snowmobile->Recreation, unknown->Other), backend imports OK. No DB migration needed (car_records currently empty).

## Body Type on scan results + vehicle overlay (2026-06)
- Scan results (ResultView) already showed a "Body Type" stat tile — unchanged.
- VehicleInfoOverlay: reverted the added body_type display. It briefly lived on the meta line, then as a dedicated spec tile, but that duplicated the AI-generated "Body Style" spec tile already shown in the grid. Final state: overlay keeps only the existing AI "Body Style" tile (no custom body_type tile). Scan results (ResultView) still shows its own "Body Type" stat tile — unchanged.
- Verified via screenshot with a temp seeded Jeep Grand Cherokee (body_type "SUV"); temp record removed after.

## Sprite glass — reverted opaque-window safeguard (2026-06)
- The sprite prompt (services/ai.py generate_sprite) forced ALL glass to render as OPAQUE tinted panels. That was a legacy safeguard for the OLD chroma-key background removal, where see-through windows let the studio background show through and got punched into transparent holes.
- The current flow uses rembg neural segmentation (BiRefNet), which keeps the whole vehicle as one connected subject regardless of window transparency — so see-through glass no longer risks holes. Relaxed the clause to render realistic stylized see-through glass (tinted, reflective, subtle interior/sky hint) instead of flat opaque panels, while still forbidding the plain studio background from showing through (to keep cutouts clean).
- Prompt-only change; ai.py imports OK. NOT visually verified — requires a live sprite generation (Universal Key credits) to confirm the look.

## Photo-based values authoritative in overlay + trim/generation-aware encyclopedia (2026-06)
- User report: info on the scan-results tiles vs the vehicle info overlay could disagree. Root cause: scan-results tiles come from the photo RECOGNITION record; the overlay spec grid came from a separate generic /vehicle-info encyclopedia call keyed only on make/model/year. Overlapping fields (Body style, generation, year_range) diverged.
- Fix (overlay = photo authoritative): VehicleInfoOverlay now renders the recognized body_type as the single "Body Style" tile (data-testid info-body-style), strips any encyclopedia "body style"/"body type" spec, and the info-generation chip prefers the recognized generation/year_range over the encyclopedia's.
- Fix (encyclopedia relevance): POST /api/vehicle-info now accepts trim, generation, year_range; generate_vehicle_info targets that specific generation/trim in its prompt (and no longer requests a generic Body style spec); cache is now trim- AND generation-aware (key mm|range|gen|trim; year-window fallback only when generation unknown). Frontend sends trim/generation/year_range and keys its in-memory cache on them.
- Verified: testing agent iter80 — backend 100% (5/5, tests/test_vehicle_info_trim_gen.py: new fields accepted, trim/gen produce distinct cache entries, same params hit cache), frontend 100% (Body Style tile shows recognized "Coupe", info-generation shows "S550 · 2015-2023", no duplicate tile, encyclopedia specs/summary still load). Added a small hardening (drop year-window from cache query when generation known). QA seed + ford|mustang test cache cleaned up. Note: an uncollected founder test-scan record was removed during testing (no user-facing impact — uncollected recognitions never enter the garage/feed).

## Overlay specs caption — photo vs generation-typical (2026-06)
- Added an italic caption below the VehicleInfoOverlay spec grid (data-testid info-specs-caption): "Reference figures typical for the {generation} generation — Body Style is read from your photo." (falls back to "this model" when no generation). Shown only once the encyclopedia specs load, so users clearly see which values are photo-specific (Body Style) vs generation-general reference figures.
- Verified via screenshot (Ford Mustang GT / S550): caption renders, Body Style tile shows recognized "Coupe" first, no duplicate body-style spec, encyclopedia summary is generation-specific. QA seed + cache cleaned up.

## Photo-specific tile — camera icon + theme-aware accent (2026-06)
- VehicleInfoOverlay Spec tile gained optional `Icon` + `accent` props. The recognized "Body Style" tile now shows a lucide Camera icon top-right (data-testid info-body-style-icon) plus an accent: thicker left border (border-l-4 border-primary) and a ring (ring-2 ring-primary/25), marking it as read-from-your-photo vs the generation-typical reference tiles.
- Accent is THEME-AWARE: uses Tailwind primary tokens (border-primary/ring-primary/text-primary → hsl(var(--primary))), so it recolors across all 10 themes; nothing hardcoded.
- Verified via screenshot (default theme): camera icon + gold ring/left-border on the Body Style tile, distinct from neighbors. Removed the temporary /public/icon-preview.html mockup and cleaned up QA seed + cache.

## Web Push Notifications (PWA) — Feature F (2026-06)
- Self-hosted VAPID web push (no external provider). VAPID keys in backend/.env (VAPID_PUBLIC_KEY/PRIVATE_KEY/SUBJECT); pywebpush 2.3.0.
- Backend: services/push.py (send_push_to_user, fire_push fire-and-forget, 404/410 subscription cleanup); routes/push.py (GET /push/vapid-public-key, POST /push/subscribe, POST /push/unsubscribe, GET /push/status, POST /push/test). push_subscriptions collection + unique (user_id,endpoint) index.
- Delivery layer on notify(): fire_push() called inside services/notifications.notify() AND the rolling reaction/event-interest inserts, so ALL existing notification types (badge/quest/streak/spotlight/pro/digest/leaderboard/reaction/event) also push when the tab is closed. Respects existing notifPrefs (notify() already gates).
- Frontend: public/sw.js (push + notificationclick handlers), lib/push.js (register SW, subscribe/unsubscribe, permission), components/PushToggle.jsx (device-level toggle in Settings > Notifications, denied/unsupported states). SW registered on login via NotificationBell.
- Verified: testing agent iter81, 12/12 backend + frontend. NOTE: real browser push DELIVERY can't be automated (needs real permission grant); API contract + graceful failure + toggle rendering all verified.

## Per-vehicle Rarity Score — Feature C (2026-06)
- Rarity tier per vehicle relative to community make+model counts (rarer = fewer) + marque boost (exotic +38, German/JDM +10, EV +8, livery +6). Tiers: Common/Uncommon/Rare/Epic/Legendary.
- Backend: services/rarity.py (compute_rarity); routes/community.py — spotlight-flags now returns a 'rarity' object per id, new GET /community/rarity-lookup?make=&model=&vehicle_type=&livery= (single, used on scan reveal), _mm_counts helper (community make+model counts via $toLower aggregation).
- Frontend: lib/rarity.js (tier config, semantic fixed colors like medals), components/RarityBadge.jsx. Rendered on Gallery card image (gallery-rarity-<id>), VehicleInfoOverlay (info-rarity-badge, with blurb), and ResultView scan reveal (result-rarity-badge, fetches rarity-lookup). GaragePage already batch-fetches spotlight-flags → rarity flows through the existing spotlight map (no new fetch).
- Verified: testing agent iter81 — Ferrari 488 → Legendary, 6× Honda Civic → common-ish.

## Weekly Community Challenge — Feature G (2026-06)
- One shared, rotating community goal per ISO week (deterministic by week number, 10-challenge catalogue in services/challenge.py). Scan challenges (marque/type/color) and route challenges (count/distance/tag). Communal complement to Daily Quests.
- Backend: services/challenge.py (active_challenge, challenge_progress with community total, personal 'me' contribution, top-5 contributors, percent, completed, ends_at); GET /community/challenge (readable by real users AND guests). Week bounds = Monday 00:00 UTC.
- Frontend: components/WeeklyChallenge.jsx (progress bar, countdown, your-contribution pill, contributor avatars, completed state). Rendered on HomePage (below Daily Quests) and FeedPage Discover view (above Community Pulse).
- Verified: testing agent iter81 — endpoint shape, guest-readable, contributor/total/me aggregation, UI renders on Home + Discover.

## Follow/Following system + Rarity badges + Epic/Legendary reveal (2026-06)
- FOLLOW (one-way, Twitter-style, no approval): follows collection (unique follower_id+following_id). routes/social.py: POST /users/{id}/follow (self-follow 400, guest/missing 404, notify_follow on new), POST /users/{id}/unfollow (idempotent), GET /users/{id}/followers, GET /users/{id}/following (hydrated: name/picture/is_following/is_me). public_profile now returns followers_count, following_count, is_following (viewer-aware).
- FEED "Following" filter: GET /feed?following=true and GET /routes/feed?following=true restrict to user_ids the viewer follows (short-circuit [] when following nobody). FeedPage 'Following' toggle (data-testid feed-following-toggle) for real users, wired to vehicles feed + RoutesGrid (following prop).
- Follow notification: services/notifications.notify_follow (type 'follow', UserPlus icon, link /u/{followerId}); flows through notify() -> also web push. PREF_KEY['follow']='follows' (default on); Settings 'New followers' category. NotificationBell 'Followers' filter chip + UserPlus icon.
- Frontend PublicProfilePage: Follow/Following button (optimistic, guest nudge), Followers/Following count chips opening a FollowList dialog (aria-describedby added).
- RARITY BADGES (4): rarity_legendary_1 'First Legend', rarity_legendary_3 'Rarity Royalty', rarity_epic_5 'Epic Collector', rarity_only_one 'Treasure Hunter'. badges.py _rarity_badges + evaluate_badges rarities arg; gamification._record_rarities computes per-record rarity from community counts and passes to evaluate_badges (recomputed on collect/delete/route change). Added Gem icon to BadgeCard.
- EPIC/LEGENDARY SCAN REVEAL: ResultView fetches /community/rarity-lookup and fires celebrate() confetti + toast.success only when tier is epic/legendary.
- Verified: testing agent iter82 — 19/19 backend, 100% frontend, 0 bugs, all seeded data + demo badges cleaned/restored. Regression pack: /app/backend/tests/test_follow_rarity_badges.py (run without xdist).

## Driver XP + Level system & Badge progress bars (2026-06)
- XP/LEVELS (deterministic, recompute-from-state like badges — idempotent, abuse-proof): services/leveling.py (compute_xp, level_from_xp = floor(sqrt(xp/50)) min 1, level_info, title_for, TIER_XP, RARITY_XP). XP sources: +20/collected vehicle, +15/distinct make, rarity bonus (+10 rare/+25 epic/+50 legendary), routes (+15 +1/km cap +30), +25/quest, +30/event host, +15/checkin, badge XP by tier. Titles: Rookie(1-4)/Enthusiast(5-9)/Collector(10-14)/Veteran(15-19)/Ace(20-29)/Legend(30+).
- apply_badges now also computes+stores xp/level, returns 3-tuple (earned, new_badges, level_up), and fires notify_level_up (type 'level', web push) ONLY when level increases AND xp was already initialized (had_xp guard prevents backfill spam). Updated all call sites (garage/trips/events).
- One-time XP backfill for existing users in GET /profile (uses data already fetched). /profile returns 'level' object; collect + route responses return 'level_up'; public_profile returns 'level'.
- BADGE PROGRESS BARS: badges.py badge_progress + _badge_metrics + _PROGRESS_SPECS (32 count-based badges -> {current,target}). /profile badges each carry 'progress'. BadgeCard reveals in-progress locked badges (name + bar, data-testid badge-progress-<id>) instead of the '?????' mystery card; untouched badges stay mystery.
- Frontend: components/LevelProgress.jsx (level ring + title + XP bar, on ProfilePage), lib/badges.js announceLevelUp (confetti + toast) wired into ScanPage collect + RouteSaveDialog; PublicProfilePage public-level-pill; NotificationBell TrendingUp icon for 'level'.
- Verified: testing agent iter83 — 11/11 backend, 100% frontend, 0 bugs; deterministic XP confirmed stable across recomputes; demo baseline restored. Regression pack: /app/backend/tests/test_xp_levels_progress.py (run serially -n 0).

## Cozy-retro polish — Sound FX + retro loaders + mascot empty states (2026-06)
- SOUND (A): frontend/src/lib/sfx.js — Web Audio API chiptune engine (no asset files). setSfxEnabled/isSfxEnabled/playSfx/initSfxUnlock. AudioContext resumes on first user gesture. SFX: click/toggle/scan/collect/xp/quest/badge/levelup/react/error. SettingsContext DEFAULTS.sound=true (ON by default), pg-sound localStorage key, server-persist for real users. Settings 'Sound effects' Row + Switch (data-testid=setting-sound). Wired into ScanPage (scan/collect), ReactionBar (react), lib/badges.js (badge/levelup). Click SFX RESTRICTED to primary/major action buttons only (submit, .bg-primary, or opt-in .sfx-click) — not every tap.
- LOADERS (E): components/RetroLoader.jsx (bouncing pixel Car + blinking LOADING, data-testid=retro-loader, role=status, reduced-motion aware via CSS). Replaced spinners in ProcessingOverlay (hero scan, retro-bounce Car + Recognizing + striped progress bar), Garage, Profile, ProfileStandings, Map, RoutesGrid, DailyQuests, WeeklyChallenge, ProtectedRoute, CommunityPanel (Pulse/boards/preview dialog). Submit-button spinners intentionally left standard.
- EMPTY STATES (D): components/EmptyState.jsx uses /mascot-car.png (FACELESS pixel-art hatchback, transparent PNG via rembg). Used in Garage + Routes empty states. Guest garage keeps its bespoke Warehouse card by design.
- CSS: retro-bounce / retro-loader-slide / retro-dots keyframes in index.css with prefers-reduced-motion opt-outs.
- Verified: testing agent iter84 (86% — found /profile crash: RetroLoader used but not imported) → fixed import → iter85 retest 100%, /profile loads clean in both demo + logged-in modes, sound toggle default-ON + persistence PASS, mascot image valid faceless PNG, retro loaders render (no blank UI), demo browsing OK.

## Navigation IA refactor — Home replaces Routes + route launcher relocated (2026-06)
- NAV: lib/nav.js CORE_LINKS is now Home · Map · Scan(center) · Community · Garage (removed top-level Routes, added Home). Keeps mobile bottom bar balanced 2·center·2 and gives Home a real nav entry (was logo-only). Shared by Layout desktop nav + BottomTabBar.
- ROUTE CREATION relocated into Garage → Routes tab: new components/NewRouteButton.jsx (primary 'New route' button [data-testid=new-route-btn] → ResponsiveModal [data-testid=new-route-dialog] with 3 options: new-route-live/manual/gpx + hidden gpx-file-input). autoOpen prop opens it once (ref-guarded) when ?new=1. Guests are gated (button hidden; entry shows signup nudge via goSignup). GaragePage renders it when category==='routes' && !guest.
- App.js: /routes now <Navigate to='/garage?tab=routes' replace/>; /routes/new (RouteRecordPage) + /routes/:id unchanged. Deleted pages/RoutesPage.jsx (launcher relocated).
- HOME (HomePage.jsx): Daily Quests moved ABOVE the action tiles. Tiles now 3-up (sm:grid-cols-2 lg:grid-cols-3): Scan a ride, Track a route (→ /garage?tab=routes&new=1 auto-opens new-route dialog), Host an event ([data-testid=home-host-event-card] → /feed?view=events&host=1).
- HOST EVENT: EventsPanel gained autoHost prop (opens host form once via ref guard); FeedPage passes autoHost={?host===1}. Community Events 'Host an event' button unchanged.
- Verified: testing agent iter87 — 11/11 acceptance criteria PASS on desktop (1920) + mobile (390, bottom bar balance confirmed), logged-in + guest; 0 console errors.
- DEFERRED (design_guidelines.json backlog, not yet done): standardize ALL empty states on <EmptyState> variants (locked/filtered), <PageHeader> component w/ 1-line subtitle, demo-mode nudge consolidation, Community tab flattening (Vehicles/Routes into toolbar), CountBadge contrast, AdSlot height constraints.

## UI standardization pass — P0/P1/P2 from design review (2026-06)
- P1 PageHeader: new components/PageHeader.jsx (icon chip + H1 + single ≤80-char subtitle + optional action). Applied to Community(FeedPage, testid community-header), Map(map-header), Garage(garage-header, Share btn as action). Long multi-line descriptions removed.
- P1 EmptyState: rewrote components/EmptyState.jsx → chunky card-cozy wrapper + mascot, variants: default / locked (mascot + lock badge) / filtered (compact mascot). Applied: Garage guest empty (locked, garage-empty) + filtered (garage-filter-empty); Community feed-empty + feed-search-empty; Map map-empty (filtered, compact overlay card); RoutesGrid routes-empty (filtered when searching).
- P0 nudge consolidation: new context/SignupPromptContext.jsx → useSignupPrompt().promptSignup(msg) shows ONE reusable signup interception modal (signup-prompt-modal, mascot + Create free account + Keep exploring). Provider wired in App.js. Replaced scattered toasts/inline nudges: Layout guestIntercept + dropdown Profile/Settings, NewRouteButton guest, EventsPanel host guest, Garage guest empty CTA, Feed empty guest CTA. Removed the inline dashed community-sample-flag nudge (top demo-banner is now the only persistent guest prompt). NewRouteButton mounted for guests too so guest route-create entries (incl. /garage?tab=routes&new=1 autoOpen) fire the modal.
- P2 CountBadge: CategoryToggle count pills now have 2px border + higher-contrast bg + text-xs VT323.
- P2 AdSlot: ins capped at maxHeight 280; ad-feed-top only renders when feed has items (never above the empty-state CTA).
- Verified: testing agent iter88 (10/11) → fixed guest new-route modal → iter89 100% (4/4). Desktop 1440 + mobile 390, guest + logged-in, 0 console errors.

## Copy / naming consistency pass — review findings A–E (2026-06)
- A (stale text): RouteRecordPage + RouteDetailPage back link 'Back to Routes' → 'Back to routes' (no top-level Routes page exists post-refactor).
- B (header standardization): migrated ScanPage, SettingsPage, SupportPage, ProPage to the shared <PageHeader> (icon + H1 + single-line subtitle). Support keeps the email contact link (support-contact-email) just beneath. Pro gained a subtitle 'Unlimited scans, no ads, and members-only perks.'
- C (page names): Garage page title 'My Garage' → 'Garage' (matches nav + other plain-noun titles).
- D (action verbs): NewRouteButton dialog title 'Add a route' → 'New route' (matches the trigger button). Home tile CTAs made parallel: 'Start scanning' / 'Start a route' / 'Start planning' (event CTA no longer duplicates its title).
- E (vocabulary): kept the intentional layered vocabulary (vehicle = canonical noun, sprite = pixel-art form, ride = casual flavor, catch/caught = gamified) — no mass rename.
- Verified: testing agent iter90 — 8/8 frontend checks pass, 0 UI bugs, 0 console errors (logged-in + guest). Smoke-screenshot confirmed Scan header + Home parallel CTAs render.

## Post-scan Go Pro conversion nudge (2026-06)
- ScanPage: after a successful scan, FREE (non-guest, non-Pro) users see [data-testid=scan-limit-nudge] above the ResultView — Crown icon + 'N free scans left this month' (or 'That was your last free scan this month' at 0) + subtext + [data-testid=scan-nudge-pro-btn] 'Go Pro' → /pro. Prominent primary tint when scansLeft<=2, subtle card otherwise.
- Top usage bar [data-testid=scan-usage] now hidden on the result screen (status==='done') so only ONE quota indicator shows at a time. Derived showScanCount + scansLeft added.
- Guests/Pro users never see the nudge. Verified: testing agent iter91 — 7/7 pass, real scan (Porsche Panamera), 0 console errors, test scan discarded (not collected).

## Theming consistency review + fix (2026-06)
- Reviewed theming: all structural UI uses HSL CSS-variable tokens (background/foreground/card/primary/secondary/muted/accent/border/destructive) defined per [data-theme] in index.css — adapts across all 30+ themes (light/dark/secret/seasonal).
- FIXED (real bug): EmptyState.jsx mascot backdrop used hardcoded cream bg-[hsl(40_38%_94%)] (no dark variant) → changed to bg-muted (theme-aware). Verified in dark theme via screenshot.
- Reviewed all non-token colors — the rest are INTENTIONAL semantic/brand palettes that correctly stay constant for recognizability and already carry dark: variants where needed: rarity tiers (lib/rarity.js), leaderboard medals gold/silver/bronze (MapPage/CommunityPanel), role/tier badges Founder-purple/Pro-gold (TierPills/AdminPage/ManageMembership), brand logos Discord #5865F2 + Google G (AuthPage), map start/end/current markers green/red/blue (RouteMap/RoutePreview/mapUtils), holiday particle palettes (HolidayEffects), and image scrims bg-black/xx over photos. Route pins already tokenized via hsl(var(--route-pin)). No action needed on these.

## Dynamic cozy pixel-art Home banner (2026-06)
- Feature: full-width welcome HERO at top of Home that changes by local TIME OF DAY (dawn 5-8 / day 8-17 / sunset 17-20 / night 20-5) and swaps to a holiday-specific scene when a recognized holiday is active. Greeting ('Rev up, <name>!' + Welcome-back pill + subtitle) overlaid on the banner with legibility scrims. Gentle scroll parallax (disabled under reduced motion). Holiday particle effects layer around/behind + in front.
- Art: cozy Japanese street-corner AUTO GARAGE (wood siding, noren, Japanese signage 自動車整備/モーターズ, paper lanterns, string lights, complementary warm-pink/teal NEON — lit at dawn/sunset/night, off in day). One locked master scene relit via image-to-image editing so all times of day share the identical building/street; each of the 15 holidays edited from those 4 bases to add decor while preserving building + time-of-day lighting + neon state.
- Assets: /public/banners/{dawn,day,sunset,night}.webp (4 base) + /public/banners/holidays/<id>/<bucket>.webp for 15 holidays x 4 = 60. Total 64 webp (1264x848). Holiday ids: lunar, diwali, muertos, christmas, eid, hanami, carnival, oktoberfest, kwanzaa, halloween, holi, midautumn, midsummer, nye, stpatricks.
- Code: components/HomeBanner.jsx (h-72/sm:h-80/lg:h-96, object-position center 80% bottom-biased crop, data-testid=home-banner + data-bucket), lib/homeBanner.js (timeBucket + HOLIDAY_BANNERS set + resolveBanner), HolidayEffects.jsx gained scoped+place props, index.css .holiday-fx-scoped override, HomePage.jsx renders <HomeBanner/> replacing old text greeting.
- Verified: testing agent iter92 — 7/7 frontend outcomes pass (guest + logged-in), all base+holiday assets 200, reduced-motion safe, 0 console errors. Christmas & Halloween holiday overrides visually confirmed by main agent.

## Daily Quests + Weekly Challenges expansion (2026-06)
- Daily Quests: catalogue grown 35 -> 50 (now 28 scan + 22 route). New scan quests: Golden Hour (yellow), Zest (orange), British Steel (British marque), K-Wave (Korean marque), High Rider (SUV body), Drop the Top (convertible body), Timeless (classic 25+ yrs), Plug In (EV). New route quests: Century Ride (>=50km), Long Hauler (>=100km), Round Trip (loop, start/end within 0.5km), Weekend Warrior (UTC weekend), Dawn Patrol (UTC <9am), Storyteller (route notes present), Time Trial (>=30min duration_sec — replaces the requested "Double Feature" since routes hold only ONE attached vehicle).
- Weekly Community Challenges: catalogue grown 10 -> 30. New scan: Supercharged(EV), Kei Craze(kei), British Invasion, Bonjour(French), K-Wave(Korean), Scandi Style(Swedish), Muscle Up(American), Set Sail(Boat), Sky High(Airplane), SUV Surge(body), Long-Roof Love(wagon body), Vintage Vault(classic age), Livery Hunt(livery). New route: Coastal Cruise, Summit Seekers(twisty), City Sprints, Marathon Miles(distance), GPX Gurus(source=gpx), Scenic Society, Live & Direct(source=live).
- Impl: services/quests.py reuses spotlights._BODY_KEYWORDS + is_classic + badges marque/EV sets; new _check_scan kinds (scan_body/scan_age/scan_ev) and _check_route kinds (route_loop via core.feeds.distance_km, route_weekend/route_dawn via _parse_dt UTC, route_notes via description, route_duration). services/challenge.py _scan_criteria_stages gained body(regex)/age_min(regexFind+$toInt year, guards _yr>0)/kei($or make+model regex)/livery matchers; _route_total/_route_contrib gained source filter; active_challenge already uses len(CHALLENGES). WeeklyChallenge.jsx ICONS map extended with 15 new lucide icons (fallback Trophy).
- Decisions: Double Feature -> Time Trial; Storyteller checks notes (stored as description, already unified + labeled "Notes" in UI at creation); Dawn Patrol/Weekend Warrior use UTC.
- Verified: testing agent iter93 100% — 18 new tests (catalogue counts, all 15 quest matchers, all 20 challenge ids, both endpoint wire contracts, rotation determinism, guest read-only) + 22/22 regression green. Frontend renders both quest tiles + weekly card, 0 console errors. Main agent also live-tested aggregation matchers against seeded DB (vintage_vault/kei_craze/suv_surge/livery_hunt/british_invasion all correct) and cleaned up. No seed data left behind.

## Quest rewards, reroll, streak milestones, more hunts + native camera (2026-06)
- **Streak Milestones**: new keepsake badges quest_streak_7 "Streak Keeper" (gold) + quest_streak_30 "Streak Legend" (diamond), awarded from persistent `quest_streak_best` (survives a broken streak). Hitting a 7/30-day quest streak fires a bigger multi-stage confetti (lib/badges.js celebrateBig) + distinct toast via announceQuests(completed, streakMilestone).
- **Quest Rewards**: 13 rarer quests (classic, EV, exotic/italian marque, convertible, yellow/orange, 50/100km, loop, dawn, duration, gpx) grant +15 bonus XP each on completion. Tracked via `rare_quests_completed` counter fed into deterministic compute_xp (idempotent).
- **Quest Reroll**: one reroll/day. POST /api/quests/reroll {cat} swaps a single incomplete quest for a fresh one (deterministic seed avoids repeat), sets quest_state.reroll_used. GET /api/quests/today now returns reroll_used. DailyQuests.jsx shows a RefreshCw swap button (sibling of the row button — valid HTML) + hint; hidden once used or on completed quests. Errors: guest/bad_cat/used/done -> friendly 400.
- **3 new Holiday Hunts** (5 -> 8, half of 16 holidays): Lunar New Year "Lunar Parade" (2 red + any 3), Oktoberfest "Autobahn Fest" (2 German marques + any 3), New Year's Eve "Countdown Cruise" (2 white/silver + any 3).
- **Native camera (mobile)**: CapturePanel detects mobile (UA) and defaults the Camera tab to an "Open Camera" CTA that triggers the OS camera via a hidden `<input type=file accept=image/* capture=environment>` (real zoom/flash/focus). Desktop keeps the in-app react-webcam + Capture Frame. data-testid native-camera-input / open-native-camera.
- Contract change: evaluate_quests now returns {completed, streak_milestone} (was a bare list); garage.py + trips.py updated to return quest_streak_milestone.
- Verified: testing agent iter94 100% (18 new tests + regression) — reroll endpoint edge cases, live UI reroll swap+toast+hide, streak badge award, rare XP delta, 8 hunts, off-season null, desktop CapturePanel intact, 0 console errors. Main agent also verified streak-7 milestone -> Streak Keeper award and all 3 hunts resolve. Cleaned all test data. NOTE: pre-existing test_daily_quests collect-array test fails only because the demo garage is empty from a prior DB reset — unrelated to this batch.

## Scalability hardening (2026-06)
- **Compound indexes** (server.py startup): car_records feed_recent [guest,collected,created_at], garage_recent [user_id,collected,created_at], user_created [user_id,created_at]; routes routes_user_recent [user_id,created_at], routes_feed_recent [guest,created_at]. Matches the hot feed/garage/challenge/seasonal query shapes.
- **In-process async TTL cache** (core/cache.py, 60s) applied to viewer-independent hot reads: community leaderboards (_leaderboard_rows split into cached wrapper + _compute_leaderboard_rows), community stats (_compute_community_stats, ~13 aggregations), and quests leaderboard (cached ranked list). Per-user rank ('me') is still computed live from cached rows, so correctness is preserved; boards no longer re-run full-collection scans on every Community visit.
- **Nearest-sort feed memory fix** (get_feed): distance sort previously pulled up to 2000 FULL docs (incl. base64 images) into memory to paginate in Python. Now loads only {id,lat,lng} to rank/paginate, then fetches full docs (with images) for just the returned page (≤50). Response shape unchanged. Verified ordering + images present for the page via seeded data.
- Quest leaderboard hard cap raised 5000->20000 (cached, so cost is amortized).
- Verified: all affected endpoints (/api/community/leaderboards, /api/community/stats, /api/quests/leaderboard, /api/feed?sort=nearest) return 200 with unchanged shapes; indexes confirmed created; seeded test data cleaned up.
- DEFERRED (need dedicated, tested efforts): (a) move base64 images (original_image/sprite_image/sprite_transparent) out of Mongo to object storage — biggest win but touches the AI/sprite pipeline + needs data migration; (b) per-card feed image lazy-load — couples to the per-card photo/no-bg toggle UX.

## Object storage migration — images out of MongoDB (2026-06) [Scalability item A]
- **New services/storage.py**: Emergent object storage wrapper (init once, put/get, 403 key-refresh retry). store_value()/store_bytes() upload and return a compact media URL '/api/media/pixelgarage/...'; load_bytes_sync()/load_bytes_mime_sync() are backward-compatible readers (resolve data URL | media URL/path | http | bare base64).
- **New routes/media.py**: GET /api/media/{path} public proxy — streams stored bytes, only under the 'pixelgarage/' prefix, long Cache-Control.
- **Writes migrated**: scan.py (recognize) uploads original+sprite+transparent in parallel (asyncio.gather) and stores media URLs instead of base64; garage.py regenerate-sprite + shuffle-bg upload results to storage.
- **Readers made URL-aware**: services/sprites.py _decode, routes/share.py (_decode_data_url + _resolve_sprite_bytes), routes/profile.py _decode_data_url (export). Old base64 records still work via the compat loader.
- **server.py**: init_storage() best-effort at startup; media_router registered.
- No data migration needed — DB confirmed EMPTY of images (0 car_records, 0 base64 avatars, 0 events) at migration time, so every new scan writes straight to object storage. Backward-compat loader is a zero-risk safety net (also covers the demo scan flow which uses inline/static images).
- Verified: storage round-trip (upload PNG -> /api/media serves valid image); shuffle-bg composites from a media-URL sprite; account/export decodes both media-URL and legacy base64 records. FULL end-to-end real AI scan confirmed: recognized 'Honda Civic', all 3 image fields stored as /api/media URLs (not base64), and each media URL served valid bytes (jpeg 1.2MB original, png 1.35MB sprite). Test record + orphan cleanup done.
- INFRA NOTE: preview k8s ingress overrides Cache-Control to no-store on /api responses, so browser caching of /api/media isn't active in preview. In production, front /api/media with a CDN / allow Cache-Control passthrough so repeat image views are cached (media paths are immutable UUIDs). Also: object store has no delete API — deleted/uncollected records leave harmless orphan objects; a periodic prefix-scan cleanup can be added later.
- FOLLOW-UP (not done): migrate user avatar pictures + event cover_image to object storage too (smaller/fewer than car images).

## Media caching + orphan prevention + avatar/cover migration (2026-06)
- **Caching (routes/media.py)**: added ETag (derived from the immutable UUID path) + If-None-Match -> 304 revalidation, `Cache-Control: public, max-age=31536000, immutable`, and a bounded in-process LRU byte cache (256 items / 96MB) so hot images serve from memory without re-hitting the object store. Verified: 304 works even though the preview ingress still overrides Cache-Control to no-store (ETag passes through; a production CDN gets full caching).
- **Orphan prevention**: confirmed the object store has NO delete API (DELETE -> 405), so orphans can't be reclaimed. Fix = prevention: images now upload to storage at COLLECT time (garage.py collect_record), not at recognize. Pre-collect scans keep inline base64 (transient, replaced on next scan) and never create storage objects. shuffle-bg reverted to inline (pre-collect only); regenerate-sprite uses storage only when the record is already collected (services/storage.store_if). Verified end-to-end: pre-collect fields = BASE64, post-collect = /api/media URLs serving valid images.
- **Avatars + event covers migrated**: profile.py update_profile pushes base64 data-URL avatar uploads to object storage (keeps the denormalized user_picture on every scan tiny); events.py create/update pushes base64 cover_image via _store_cover. Preset avatar paths / plain URLs pass through untouched.
- Remaining rare orphans (deleting a collected car, re-forging a post-collect sprite) can't be reclaimed via API — documented; low frequency.

## Scalability batch — caching/recompute/queue/TTL (2026-06)
- **[2] Pluggable shared cache (core/cache.py)**: cached() now uses Redis when REDIS_URL is set (shared across workers/replicas), else falls back to the per-process store — same API, no caller changes. Redis client added to requirements (redis==8.0.1). Graceful degradation on any Redis error. Verified: in-process fallback coalesces misses; Redis inactive without REDIS_URL. Set REDIS_URL at deploy once running >1 replica. (Media byte LRU stays in-process by design.)
- **[3] Badge/XP recompute cap raised 2000 -> 20000** (records + routes) in apply_badges, with lean no-image projections — removes the practical correctness cliff for power users. NOTE: still an O(n)-per-action full recompute; a fully incremental badge/XP engine remains the long-term fix (documented, deferred).
- **[5] AI concurrency guard (services/ai.py)**: module-level asyncio.Semaphore (AI_MAX_CONCURRENCY, default 6) wraps recognize_car + generate_sprite LLM calls so a burst of scans can't overwhelm the backend or blow provider rate limits. Full async job-queue + status polling remains the heavier future option.
- **[6] scan_events TTL**: insert now writes a BSON Date `ts`; added TTL index (expireAfterSeconds=100 days) so the quota-tracking collection can't grow unbounded. Verified index present.
- **[4] Leaderboard/stats materialization — analysis, deferred**: the cost is the $group scan over all records on cache miss; $limit on output is cosmetic (doesn't reduce the scan) and would regress tail-rank behavior. The 60s cache already covers current + near-term scale. TRUE fix = a periodically-refreshed materialized leaderboard collection; recommend building when the community is large rather than now (premature for current scale, adds a background-job failure surface).
- Verified: backend healthy, storage init OK, /api/community/leaderboards + /stats + /quests/leaderboard all 200 through the rewritten cache.

## Async scan jobs (2026-06) [scaling: unblock workers during AI scans]
- POST /api/recognize now enqueues a background job (asyncio.create_task) and returns {job_id, status:"processing"} immediately (~0.24s) instead of holding the worker for the ~40s AI recognize+sprite work. Quota check + validation + prior-uncollected cleanup happen synchronously before enqueue; scan_events (usage) is still logged only after recognize succeeds (unchanged quota semantics).
- New GET /api/recognize/status/{job_id}: returns processing | {done, record, new_badges} | {error, detail}. Job state persists in a scan_jobs collection so any worker/replica can serve the poll (DB-backed, replica-safe). scan_jobs has a unique id index + 24h TTL.
- Frontend ScanPage: POST -> poll status every 2s (150s cap) -> render result; same toasts/theme events/quota refresh as before. Guest/demo flow unchanged (separate synchronous /demo/recognize, no AI credits).
- Verified end-to-end: POST latency 0.24s (was ~40s), job completed via 12 polls (~42s bg), recognized 'Honda Civic', pre-collect images inline base64 (orphan prevention intact). Test record/job cleaned up. Frontend polling logic compiled clean; not exercised through the browser (to avoid burning a scan credit) but mirrors the verified backend contract.
- NOTE: the background task runs on the worker that accepted the POST; if that worker restarts mid-job the job stays 'processing' and the frontend times out with a retry message (24h TTL prunes the stuck doc). A true distributed queue (Celery/RQ/Arq) is the next step only if you need cross-replica worker distribution / restart durability.

## Moderation across remaining text-entry fields (2026-06 fork)
- Extended the existing safety-moderation pattern (OpenAI `omni-moderation-latest`, fails OPEN on outage/missing key) — previously only on Dream Ride + custom scene/background — to ALL remaining public/persistent user-authored free text.
- New generic helper `services/ai.py:moderate_user_text(text, reject_message)` (safety-only; `moderate_profile_text` now delegates to it). Each call site guards on non-empty stripped text and returns HTTP 400 with a FIELD-SPECIFIC message on rejection.
- Wired into: profile **bio** + **display name** (`routes/profile.py`); vehicle **notes** (`routes/garage.py` collect + `PUT /garage/{id}/notes`); route **name** + **notes/description** (`routes/trips.py` create + `PUT /routes/{id}/notes`); event **title** + **details/description** (`routes/events.py` create + `PUT /events/{id}`).
- Intentionally NOT moderated (private/internal, per user): event report reason, support/DMCA messages.
- Verified: testing agent iter99 — 11/11 executed pass, 1 skipped by design (vehicle-notes test skipped only because demo garage is empty; code-reviewed identical). Field-specific 400 messages confirmed live for bio/name/note/route name/route notes/event title/event details. Test file: `backend/tests/test_moderation_iter99.py`. All test artifacts cleaned up.

## Edit Moderation Sweep — registration display name gap closed (2026-06 fork)
- Full sweep of ALL write endpoints (POST/PUT/PATCH) confirmed every public/persistent user free-text field is moderated. Found ONE gap: the display name set at sign-up (`POST /auth/register`) bypassed the profile-name moderation added earlier.
- Added `moderate_user_text` check on the registration name (content-safety only; NO change to auth mechanics — hashing/sessions/throttle/lockout untouched). Unsafe name → 400 "That display name isn't allowed..."; safe name → 200.
- Confirmed NOT free-text (no moderation needed): `/themes/event` (enum event string), Google OAuth name (trusted provider), vehicle-info make/model (validated/cached). Support/bug/DMCA messages remain intentionally unmoderated (private/internal, per user).
- Verified live via curl: unsafe reg name → 400, safe reg name → 200; test accounts cleaned up.

## Unified exact/fuzzy location UI across scans & events (2026-06 fork)
- Extracted a shared `components/PrecisionToggle.jsx` (the events-style control): "How precise should the public location be?" label + Exact (MapPin) / Fuzzy (EyeOff) pill toggle + explanatory helper line. Props allow per-surface testids and help wording.
- `LocationPicker.jsx` (scan) now uses it — replacing the old two-button ShieldOff/ShieldCheck "Exact/Obscured" toggle. Keeps the scan map's dashed radius circle (primary, ~500 m). Scan-appropriate helper wording ("exact spot" instead of "address"). Toggle now shows only after a pin is placed.
- `EventForm.jsx` now renders the same shared component (verbatim extraction; testids event-precision-exact/obscured preserved). Its EventLocationPicker dashed circle unchanged.
- Result: both surfaces present an identical exact/fuzzy control + the dotted radius circle. Verified via screenshot on Scan (Exact = no circle "The exact pin is shown to everyone."; Fuzzy = dashed orange circle + "Only an approximate area (~500 m)..."). Frontend compiled clean.

## Precision toggle copy + settings-respect (2026-06 fork)
- Removed "(~500 m)" from the approximate-location helper text in both scan and event pickers.
- Renamed the toggle's second option "Fuzzy" → "Approx." to match the Settings "Default scan location" wording.
- Scan now RESPECTS the saved `defaultPrecision` setting even when it arrives via async account hydration after the page mounts (added a `useEffect` syncing precision to `settings.defaultPrecision`). Events already read it on form-open. Both location surfaces also stay gated by `locationEnabled` (scan picker + events near-me/browse) as before.
- Verified e2e: set Settings default to Approx → Scan opened with Approx pre-selected + dashed circle + "Only an approximate area is shared — the exact spot stays private." Demo account default reset to exact.

## Unit-of-measure audit — dynamic distance/temperature everywhere (2026-06 fork)
- Audited every distance/temperature display. `formatDistance`/`formatTemp` (lib/routeUtils.js) already read the persisted `pg-distance-unit` / `pg-temp-unit` settings, so all route cards, route detail/record, profile stats, community distance stat + seasonal board, vehicle-overlay routes, map route popup, and Near-Me distances were already dynamic.
- Fixed 2 hardcoded spots:
  - MapPage trending-routes board showed raw `${t.distance_km} km` → now `formatDistance(t.distance_km)` (respects km/mi + rounds).
  - Event "distance away" formatter was miles-only (`fmtMiles`) → rewrote + renamed to `fmtDistanceAway` (lib/eventUtils.js) to honor the km/mi setting; updated EventCard import/usage.
- All weather temperatures already flow through `formatTemp` (°C/°F). Verified formatter output for both units.
- INTENTIONALLY LEFT in km (fixed goal/threshold copy, not user data): badge descriptions ("Drive 100 km total."), the distance quest text ("Log a route of {d} km or more"), and the Trailhog avatar hint ("Log 100 km of routes."). Converting these to non-round mi values would misrepresent fixed thresholds — flagged to user as a separate decision.

## Non-car event types (2026-06 fork)
- Added 6 event types covering vehicle types beyond cars: **Bike Night** (Bike icon), **Group Ride** (Waypoints), **Off-Road** (Mountain), **Fly-In** (Plane), **On the Water** (Sailboat), **Rally** (Timer). Inserted after Cruise, before Other.
- Frontend: `lib/eventUtils.js` EVENT_TYPES + EVENT_TYPE_ICONS (new lucide imports). EventForm type picker + EventsPanel type filter consume EVENT_TYPES, so both update automatically.
- Backend: extended `EventType` Literal in `models/schemas.py`.
- Verified: created a "Bike Night" event (200, type persisted), invalid type rejected (422), cleaned up. Frontend compiles.

## Design/UI audit + polish pass (2026-06 fork)
- Ran a comprehensive design/UI audit (design_agent). Blueprint saved to /app/design_guidelines.json (audit_blueprint, P0/P1/P2).
- Finding: the app's "Cozy Retro Game" system already satisfied most P0/P1 items (card-cozy, btn-*-cozy, cozy EmptyState, drawer drag handle, safe-area bottom bar, standardized PageHeader). Implemented the genuine net-new gaps:
  - Global keyboard `:focus-visible` ring for all interactive elements (index.css) using `--ring`.
  - Chunky toast styling (App.js Toaster): border-bottom 4px + soft shadow to match the tactile identity.
  - Larger tap targets: notification bell 36px→40px (h-10 w-10); reaction buttons px-2 py-0.5 → px-2.5 py-1.5.
- Intentionally skipped (recorded in blueprint): collapsible precision toggle (user wants it visible), Garage filter-pill conversion (deliberate compact menu), bulk hex removal (remaining inline colors are intentional semantic map/rarity/medal colors).
- Verified: testing agent iter100 — frontend 100%, zero issues. Bell 40x40, reactions 47x30, focus ring = 2px --ring, cozy identity intact in light + Deep Sea dark, mobile 390x844 clean.

## Skeleton loaders + dark-theme contrast sweep (2026-06 fork)
### Skeleton loaders (replaced spinners/RetroLoader with chunky pulse skeletons)
- New `components/Skeleton.jsx`: Skeleton, SkeletonStatGrid, SkeletonRows, SkeletonCard, SkeletonFeedGrid, SkeletonSpotlight. `animate-pulse` auto-disabled under global `.reduce-motion`.
- Home spotlight (`SpotlightCard`): distinguishes loading (undefined) vs no-spotlight (null); shows SkeletonSpotlight while loading.
- Home dailies: `DailyQuests` + `WeeklyChallenge` loaders → skeletons.
- Community: Feed grid (`FeedPage`) → SkeletonFeedGrid; `CommunityPanel` Pulse stats → SkeletonStatGrid, Leaderboards → SkeletonRows, spotlight dialog → SkeletonCard.
- RetroLoader left in place on out-of-scope surfaces (Profile, Garage, Map, RoutesGrid, ProfileStandings).
- Verified via throttled screenshots: Feed grid, Discover Pulse + Leaderboards skeletons render correctly.

### Dark-theme contrast sweep (border depth)
- Lifted `--border`/`--input` LIGHTNESS (hue+saturation unchanged, so no palette change) so the chunky border-b-4 depth reads clearly.
- Main dark themes: midnight, deepsea, terminal, campfire, crimson (Δ ~11-12 → ~17).
- Dark holiday themes: lunar, diwali, muertos, christmas, eid, carnival, kwanzaa, halloween, midautumn, nye + secret jgarage.
- Left as-is: neon/blueprint/noir (already Δ16-19); gameboy (intentional monochrome LCD, border deliberately darker than card); all light themes.
- Verified in deepsea dark: card edges + Discord card now show clear tactile depth.

## Skeleton rollout (remaining surfaces) + dark-theme contrast QA (2026-06 fork)
### Skeletons applied to all remaining content loaders
- RoutesGrid, GaragePage (vehicles + inner grid), EventsPanel, ProfileStandings (2-col rows), NotificationBell list, EventDetail, RouteDetailContent, TypeExplorer, ProfilePage, PublicProfilePage.
- Added `SkeletonProfile` (header + stat tiles + collection grid) to components/Skeleton.jsx.
- KEPT spinners where appropriate (not converted): all inline button/action spinners (Save, reroll, locate, check-in, share, delete, export…), RetroLoader on MapPage (map canvas) and ProtectedRoute (app-boot/auth gate), plus AuthCallback/Admin/Share landings.
- Verified: Garage skeleton grid renders (throttled screenshot); frontend compiles clean.

### Dark-theme contrast QA pass
- Computed WCAG ratios for all 20 dark themes. Text-on-card is healthy everywhere: foreground/card ≥ 9.99:1, muted-foreground/card ≥ 6.68:1. Accent-colored text on cards ≥ 3:1 (bold/large usage) — no changes needed.
- Button color pairs surfaced 2 genuine readability failures (light text on medium-color bg): eid primary CTA (2.79) and christmas accent (2.92). Fixed by darkening ONLY the respective *-foreground → 6.0 and 5.6 (accent-text-on-card unaffected).
- Left as-is: gameboy (intentional monochrome LCD, low-contrast greens are authentic); destructive button pairs (3.5-4.48, pass AA for bold text).

## Skeleton rollout — regression verified (2026-06 fork)
- Testing agent iter101: frontend 100%, zero console errors, no regressions. Every page (Home, Scan, Community Feed/Discover/Events, Map, Garage Vehicles/Routes/Types, Profile, Settings) renders; skeletons transition to real content or valid empty-states (no stuck skeletons); notification popover + vehicle/route/event detail dialogs load; Deep Sea dark theme good contrast; mobile 390x844 no overflow.
- Note: "Midnight" = base `.dark` (picker label differs); all dark themes verified working.

## Staggered fade-in + delay-based loading dev tool (2026-06 fork)
- Removed the universal always-on force-loading hack.
- New opt-in dev tool (frontend/src/lib/api.js), OFF by default: `?loadingDelay=<ms>` delays every non-auth GET by that many ms (persists; cap 15s), so you can watch skeleton -> staggered fade-in on each navigation. Turn off with `?loadingDelay=0`. Auth calls excluded.
- Added staggered entrance animation: `pg-card-in` keyframe + `.stagger-children` (nth-child animation-delay up to ~480ms) in index.css. Applied to content grids: Community feed (both halves), Garage vehicle Gallery, RoutesGrid, and Events (happening + upcoming). Auto-disabled under global `.reduce-motion`.
- Verified: garage shows skeleton during a 1.5s delay then content/empty-state; `?loadingDelay=0` clears the flag; compiles clean.

## Removed loading-delay dev tool (2026-06 fork)
- Stripped the temporary `?loadingDelay` dev block from frontend/src/lib/api.js. Normal instant loading restored; no leftover references. The staggered fade-in (`.stagger-children`) and skeleton components remain as shipped features. Verified Home loads content instantly; compiles clean.

## Section stagger extended (2026-06 fork)
- Applied `.stagger-children` to Home Daily Quests list (components/DailyQuests.jsx) and Discover leaderboard `<ol>` (components/CommunityPanel.jsx) so rows reveal with the same staggered rhythm as the content grids. Reduce-motion guarded. Compiles clean.

## Rarest/Most-Loved stagger (2026-06 fork)
- Applied `.stagger-children` to the Discover "Rarest finds" and "Most loved" grids (components/CommunityPanel.jsx) for full staggered-reveal consistency. Compiles clean.

## Scalability audit + index hardening (2026-06 fork)
- AUDIT of DB access, caching, pagination, N+1 patterns.
- FIXED (zero-risk, applied): added missing indexes on fast-growing collections in server.py —
  reactions: (target_type,target_id,user_id) + (reaction); scan_events: (user_id,created_at) + (job_id).
  Previously reactions counts/summarize/toggle and monthly-quota counts did full-collection scans.
- Verified indexes created; backend healthy.
- OPEN RECOMMENDATIONS (need approval — behavior/API changes):
  1. Cache community rarest + Most-Loved aggregations (60s) like stats/leaderboards already are.
  2. Feed "nearest" sort loads up to 3000 docs and paginates in Python — cap breaks past 3000; add 2dsphere + $near.
  3. Skip-based feed pagination is O(skip); switch to keyset (created_at cursor) for deep pages.
  4. Process-local cache has no max-size/eviction; invalidate() clears local only (Redis relies on TTL). Provision REDIS_URL before horizontal scaling.
  5. profile export loads to_list(10000) scans/routes; batch/stream for very large accounts.

## Scalability improvements implemented (2026-06 fork)
- CACHING (60s, viewer-agnostic keys): feed count endpoints (type/trait/livery/color/trim-counts, keyed by search q), community Rarest (_rarest_rows) and Most-Loved (_top_hearts_items). Cuts repeated heavy aggregations, incl. per-batch spotlight_flags calls.
- KEYSET PAGINATION: feed "newest" sort now pages by (created_at,id) cursor via before/before_id params instead of skip (O(page) deep scroll). Backend + FeedPage.jsx updated; other sorts keep skip. New index car_records (created_at,-1),(id,-1) 'feed_keyset'.
- GEO SORT: feed "nearest" now uses $geoNear on a 2dsphere index ('car_geo') instead of loading 3000 rows + Python sort. New scans write a GeoJSON 'geo' point; startup backfills geo from lat/lng. Text-search + nearest combo keeps bounded light-scan fallback (can't combine $text + $geoNear).
- INDEXES: reactions (target_type,target_id,user_id)+(reaction); scan_events (user_id,created_at)+(job_id).
- EXPORT: /account/export streams scans one-at-a-time (no all-images-in-memory) and removed the silent 10k-row cap.
- CACHE: process-local store now has a 500-entry cap with expiry-based eviction.
- Verified: testing agent iter102 — backend 23/23, frontend 100%, no regressions. Keyset pages have no duplicate ids; $geoNear orders near-before-far; export returns valid zip.
- DEPLOYMENT NOTE: set REDIS_URL in the deploy env before running multiple backend pods (cache.py falls back to process-local otherwise; correct but not shared across replicas).

## Security P3 hardening + scaling improvements (2026-06)
- Security audit (12 vuln classes) PASSED: no Critical/High/Medium; only 3 P3 items.
- P3 #1 DONE: login/register user-enumeration TIMING fixed — added auth.DUMMY_PASSWORD_HASH ($2b$12$); login runs bcrypt even for missing/passwordless accounts, register runs dummy bcrypt on existing-account branch. Verified: non-existent vs existing-wrong-pw login medians both ~0.09s. Response messages already generic (confirmed: no "wrong password" vs "no account" distinction anywhere).
- P3 #2 DONE: CSP nonce for the 2 share HTML pages (routes/share.py /s + /gs) so the inline redirect <script> runs under CSP; meta-refresh fallback retained. Verified header nonce == body nonce.
- P3 #3 (TRUSTED_PROXY_HOPS=3): no code change — POST-DEPLOY verification steps recorded in ACTION_ITEMS.md (failed logins from known IP -> check Admin Security Events logged IP).
- Scaling: core/db.py explicit Motor maxPoolSize=50 (env-tunable); cache.py DistSem (Redis ZSET+Lua distributed AI concurrency limiter, global not per-worker) + rate_gate; services/ai.py uses _AI_SEMAPHORE.slot(); services/ops_alerts.py emails ADMIN_INBOX (throttled) on webhook failure / Paddle IP fail-open / refund-chargeback.
- Regression: iteration_125.json 11/11 backend tests PASS (health, timing-safe auth, anti-enum register, forgot-pw generic, webhook signature guard, authed /auth/me, cached community reads).
- Clarified (Emergent support): prod DB is Emergent-managed by default (bring-your-own Atlas only for dedicated high-scale). Full manual prod env-var list (~27 must-set) recorded in ACTION_ITEMS.md.

## Durable email queue + render offload (2026-06)
- Durable email outbox: services/email.py `email_outbox` collection + background worker (started in server.py lifespan). Retries w/ exponential backoff (6 attempts), atomic claim (multi-worker safe), stale-lease requeue, TTL purge, ops-alert on permanent failure. `fire_email` + all transactional senders now enqueue. Verified: sent in 2s, backoff on Resend reject, registration path routes through queue.
- Render offload: core/render_pool.py ProcessPoolExecutor (RENDER_POOL_WORKERS=2, thread fallback) for PIL polaroid/collage; render_cache collection caches PNG bytes (polaroid 24h / collage 1h TTL). Verified: cache hit ~8x faster (2.1s→0.26s). New indexes in server.py: outbox_due, outbox_ttl, render_cache_key, render_cache_ttl. New prod env (optional): RENDER_POOL_WORKERS, MONGO_MAX_POOL_SIZE.

## Admin System panel + CDN-for-shares (2026-06)
- CDN-for-shares: routes/share.py _resolve_share_image now uploads rendered polaroid/collage PNGs to OBJECT STORAGE and 302-redirects /api/s/{id}/polaroid.png & /api/gs/{id}/collage.png to the immutable /api/media CDN path (falls back to inline bytes if storage down). render_cache stores media_url instead of bytes. Verified 302→/api/media→200 image/png. NOTE: preview ingress forces Cache-Control:no-store (known artifact); prod ingress honors the app's immutable header.
- Admin System panel (AdminPage.jsx 'System' tab): health cards (Redis status+latency, DB ping+pool size+connections, email-queue backlog, share-cache count), recent ops-events list, and email-outbox viewer with per-row + retry-all-failed. Backend: GET /admin/system-health, GET /admin/email-outbox, POST /admin/email-outbox/retry (require_admin). ops_alerts.alert() now persists to db.ops_events (TTL 30d).
- Verified: testing_agent iteration_126.json — backend 6/6, frontend 100% (health cards, ops events, outbox filters, per-row + retry-all, refresh; CDN redirect; endpoint 401/403 protection). Retry proven: seeded failed email → retry → sent.

## 2026-06 (fork) — Security audit fixes SEC-001/002/003 (categories 7–10)
- SEC-001: per-IP throttle on POST /api/auth/resend-verification (core/ratelimit.py `enforce_resend_verification_rate`, 8/IP/hr, TTL collection resend_verify_rate_events). Called FIRST before any account lookup — generic {"ok":true}, no enumeration. Verified: 8x200 then 429; identical body real vs fake email.
- SEC-002: stored/served image Content-Type now derived from actual bytes via Pillow (services/storage._sniff_image_mime), not the client data-URL MIME label. Covers avatars/events/garage. Verified: spoofed data:image/jpeg around PNG bytes serves as image/png.
- SEC-003: per-user MONTHLY scan cost backstop SCAN_MONTHLY_CEILING=165 (env-tunable) in routes/scan.py::recognize via scans_this_month(), enforced after enforce_ai_rate but before any AI work → 429. Scanning otherwise stays unlimited (product decision). Verified via seeded 165 scan_events → 429.
- SECURITY_CHECKLIST.md extended with categories 7–10 (rate limiting/cost, file upload, error/info leakage, CORS/headers).
- Testing: testing_agent iteration_129.json 4/4 backend pass, no issues; pytest suite backend/tests/test_sec_fixes_iter129.py (idempotent, self-cleaning).

## 2026-06 (fork) — Admin scan-usage panel (scans-per-user this month)
- New GET /api/admin/scan-usage (require_admin): current-calendar-month scans grouped by user — total scans, distinct scanners, near-ceiling (≥80%) and at-ceiling counts, plus top 15 users with counts (email/name resolved). Reuses month_start()/scan_events, SCAN_MONTHLY_CEILING.
- Admin System tab (SystemTab.jsx) now shows a "Scan usage this month" section: 4 stat cards + ranked per-user list with color-coded progress bars (amber ≥80%, red at/over ceiling). Auto-refreshes with the 30s System poll. testids: admin-scan-usage, scan-usage-total/ceiling/near/at, scan-usage-top, scan-usage-row-N.
- Self-tested: endpoint returns correct aggregation/buckets (curl as temp admin); System tab screenshot confirmed rendering. All seeded test data + temp admin cleaned up.

## 2026-06 (fork) — User-facing monthly scan meter
- New GET /api/scan/usage (current_user): returns {used, ceiling, remaining} for the signed-in user this calendar month (SCAN_MONTHLY_CEILING=165, scans_this_month).
- ScanPage.jsx: live meter for all real (non-guest) users — "N of 165 scans left this month" with a progress bar (primary → amber at ≤15% remaining → red at 0 with "resets on the 1st"). Loads on mount and refetches after each successful scan. testids: scan-monthly-meter, scan-meter-remaining, scan-meter-bar.
- Self-tested: endpoint returns correct used/remaining (curl as temp user with 152 seeded scans → remaining 13); Scan page screenshot confirmed amber near-limit meter. Test data cleaned up.

## 2026-06 (fork) — Full 21-category security audit (read-only)
- Ran comprehensive security_audit_agent across all 21 requested categories. VERDICT: PASS — no Critical/High/Medium. 4 P3 defense-in-depth notes, all pre-existing intentional trade-offs (moderation fail-open, Paddle IP allowlist fail-open w/ HMAC+freshness+ops alert, legacy Content-Type neutralized by CSP+nosniff, ICS lone-\r). No code changes made.
- SECURITY_CHECKLIST.md extended to full 21 categories (added 11–21) + audit provenance section.

## 2026-06 (fork) — Moderation now FAILS CLOSED (all safety checks)
- services/ai.py: safety moderation (_openai_moderation_flagged, openai_moderate_image_flagged) now raises ModerationUnavailable on provider error instead of returning "safe". moderate_user_text / moderate_scene_prompt fail closed (return allowed=False + "safety check temporarily unavailable"). Image scan in routes/scan.py fails the job + refunds quota on ModerationUnavailable. AI blurb is blanked. "No API key" still = moderation disabled (allow). Scene-prompt Gemini RELEVANCE layer (not a safety gate) stays fail-open.
- Verified via simulated outage: all 4 helpers fail closed, empty text still allowed. Applies everywhere moderate_* is called (scan, garage, events, profile, trips, auth).

## 2026-06 (fork) — Image moderation on avatar/event uploads + Admin Integrations Health
- Fail-CLOSED image content moderation extended to avatar (routes/profile.py) and event-cover (routes/events.py) uploads via new services/ai.moderate_image_or_raise(): downscales + OpenAI omni-moderation, raises 400 if flagged, 503 if the safety check can't run. Verified: clean image passes, simulated outage → 503.
- New GET /api/admin/integrations-health (require_admin): concurrent bounded probes of MongoDB, Redis, Object storage, OpenAI moderation (live), AI provider (config), Paddle (live authenticated), Resend (outbox-derived — send-only keys 401 on mgmt endpoints), VAPID (config). Returns {name, category, status(ok/configured/degraded/not_configured/down), detail, latency_ms}.
- Admin System tab: new "Integrations health" panel — color-coded status cards + Re-check button + last-checked time. Loads on mount + manual re-check only (NOT in the 30s poll, since it makes live external calls). testids: admin-integrations, admin-integrations-refresh, integration-<name>.
- Verified: endpoint returns all 8 integrations correctly (curl as temp admin); System-tab screenshot confirmed rendering. Temp admin cleaned up.

## 2026-06 (fork) — Moderation outage alert
- services/ai.py: when OpenAI moderation errors (fail-closed path), both _openai_moderation_flagged and openai_moderate_image_flagged now fire a throttled CRITICAL ops alert via services.ops_alerts.alert (throttle_key="moderation_outage", 10-min throttle) before raising ModerationUnavailable. This persists an ops_event (shows in Admin System panel critical banner + events) and emails ADMIN_INBOX, so a fail-closed moderation outage is visible immediately. Verified via simulated outage → critical ops_event created.

## 2026-06 (fork) — Integrations health heartbeat (auto-alert)
- Extracted integration probes into services/integrations_health.py (check_all) — reused by GET /api/admin/integrations-health.
- Background heartbeat (start_integrations_heartbeat, wired into server.py lifespan) probes all 8 integrations every 5 min and, via _evaluate_and_alert, raises a throttled ops alert: CRITICAL on "down", WARNING on "degraded" (per-provider 15-min throttle), and an INFO recovery note when a provider clears. Alerts show in Admin System panel + email ADMIN_INBOX.
- Refined Resend health to RECENT failures (last 6h) so stale outbox history no longer keeps it perpetually "degraded".
- Verified: endpoint 200 with all 8 providers; alert decision fires critical/warning/recovery correctly (simulated). Temp admin cleaned up.

## 2026-06 (fork) — Admin Dependencies tab
- New services/dependency_report.py: parses requirements.txt (installed) + package.json/node_modules (installed), queries PyPI + npm registry concurrently (bounded, 6h cache, ?refresh forces rebuild) for latest versions, and flags status (up_to_date/outdated/major_outdated/unknown) via packaging.version.
- New GET /api/admin/dependencies (require_admin).
- New Admin "Dependencies" tab (DependenciesTab.jsx, wired in AdminPage.jsx + TABS): Backend/Frontend sections with summary counts (Major/Update/Current/Unknown), sorted rows showing installed → latest + color-coded badges, "Updates only" filter, total-updates chip, and Re-check button. Loads on mount.
- Verified: report builds in ~1.4s (161 py / 78 node; 89 updates found); endpoint 200; screenshot confirmed tab renders correctly. Temp admin cleaned up.

## 2026-06 (fork) — Dependencies tab: OSV.dev vulnerability cross-reference
- services/dependency_report.py now cross-references every installed version against OSV.dev (POST /v1/querybatch + per-advisory /v1/vulns detail for severity/summary). Rows get vulnerable/advisories/max_severity; vulnerable packages sort to the top (highest severity first). Summary adds a "vulnerable" count.
- DependenciesTab.jsx: red "N vulns" header chip, security-advisory banner, "Vuln" summary count, vulnerable rows get a red border + severity chip (CRITICAL/HIGH/MODERATE/LOW) + clickable OSV.dev advisory links (GHSA/PYSEC/CVE).
- Verified: report built in ~2s and correctly flagged real advisories (ecdsa/axios/postcss, all HIGH); screenshot confirmed banner + pinned vulnerable row with advisory links render. Temp admin cleaned up.

## 2026-06 (fork) — Patched HIGH-severity vulnerable deps + dep-vuln monitor
- Patched all 3 OSV-flagged HIGH advisories (verified safe):
  - axios 1.16.0 → 1.18.1 (fixes GHSA-gcfj-64vw-6mp9 + 2 more; same major).
  - postcss 8.5.10 → 8.5.23 (fixes GHSA-6g55-p6wh-862q/GHSA-r28c-9q8g-f849 source-map path-traversal; updated devDependency + all 5 resolutions pins).
  - ecdsa (Minerva timing attack, NO upstream fix) — removed by uninstalling python-jose (required by nothing, imported nowhere) which orphaned ecdsa. rsa/pyasn1 kept (used by google-auth). requirements.txt refreshed via pip freeze.
  - Re-scan confirms 0 vulnerable packages (was 3). Frontend recompiled; app API calls verified working post-axios-bump.
- New background dependency-vulnerability monitor (services/dependency_report.py start_dep_vuln_monitor, wired into server.py lifespan, 12h interval): rebuilds the OSV report and raises a throttled CRITICAL/WARNING ops alert when a NEW advisory appears (persists seen IDs in db.dep_vuln_seen; first run seeds baseline silently). Verified: baseline run = no alert, injected new CVE = critical alert.

## 2026-06 (fork) — DB storage usage on admin System Database card
- system-health db_info now includes storage from dbStats: used/total (prefers filesystem fsUsedSize/fsTotalSize; falls back to DB_QUOTA_MB env plan quota), remaining, percent, DB dataSize, objects.
- SystemTab Database card renders used/total + a color-coded progress bar (green<75, amber>=75, red>=90), "N free · volume/plan · DB data N". Falls back to data-size + a DB_QUOTA_MB hint when no total is available.
- Verified: card shows 5.0/9.7 GB, 51.6%, 4.7 GB free, DB data 25.2 MB (screenshot). Temp admin cleaned up.

## 2026-06 (fork) — DB storage-pressure ops alert
- services/integrations_health.check_storage_pressure() (called each heartbeat, ~5min): reads dbStats used/total (filesystem or DB_QUOTA_MB) and fires a throttled WARNING at >=80% / CRITICAL at >=90% DB/volume usage, plus an INFO recovery note when it drops back under 80%. Throttle 1h; tracks last level to avoid spam.
- Verified: 51% = no alert, 95% = critical, recovery fires on drop.

## 2026-06 (fork) — Separate Storage card (capacity + category breakdown)
- Removed the storage meter from the Database card (reverted to ping/pool/conns); removed the now-unused db_info.storage block from system-health.
- New GET /api/admin/storage (require_admin): total capacity (volume fsTotalSize or DB_QUOTA_MB), used split into Database / Other files / Free, percent, and a per-function Database breakdown (Vehicles/Users & auth/Scans/Comms/Media cache/Payments/Other) via grouped collStats (storageSize+index + doc counts).
- New full-width Storage card in the System tab: stacked capacity bar + legend + category breakdown grid, with a note that uploaded images live in object storage. Loads on mount + 30s poll + Refresh.
- Verified: endpoint returns correct breakdown (5.1/9.7 GB, DB 4.6 MB); screenshot confirmed card renders. Temp admin cleaned up.

## 2026-06 (fork) — Object-storage usage indicator
- The Emergent object store exposes GET /objects (path+size per object, is_truncated; no working continuation cursor). Added services/storage.object_storage_usage() (run in I/O executor): requests prefix=<app>/ with high max_keys, sums bytes, groups by 2nd path segment into Originals/Sprites/Avatars/Event covers/Share cards/Other. Optional OBJSTORE_QUOTA_MB gives a capacity bar/percent; else shows used + category-proportioned bar. Flags truncated listings.
- /api/admin/storage now returns object_storage {ok,total_bytes,count,truncated,categories,total_capacity,percent}.
- Storage card gained an "Object storage (images)" section: total used + file count, bar, and per-category breakdown.
- Verified: endpoint returns 31.6 MB / 55 files (Sprites 25MB/28, Originals 6MB/21, ...); screenshot confirmed rendering. Temp admin cleaned up.

## 2026-06 (fork) — OBJSTORE_QUOTA_MB placeholder + launch-checklist item
- Set conservative OBJSTORE_QUOTA_MB=5120 (5 GB placeholder) in backend/.env → object-storage section now shows a capacity bar + % (31.6 MB / 5 GB = 0.6%). MUST be replaced with the real Emergent quota (via support@emergent.sh); also add to production Deploy env vars.
- Added launch-checklist item "storage_quota" (Security & infra group): confirm real object-storage + DB quotas and set OBJSTORE_QUOTA_MB / DB_QUOTA_MB (currently placeholder). Checklist now 19 items.
- Note: object-storage pressure alert NOT enabled yet — would false-fire against the placeholder quota; enable once the real number is set.
- Verified: quota applied (endpoint total_capacity 5 GB, 0.6%), checklist item present; screenshot confirmed capacity bar. Temp admin cleaned up.

## 2026-12 — Map world view fix + per-type capture pins
- Fix: at low zoom the padded viewport went past ±540° longitude, /map/view rejected it (422) and the map kept stale markers from another world copy (Americas missing). MapPage now sends whole-world bounds when the span is ≥360°, otherwise shifts w/e into range, and draws every item on the world copy nearest the map centre, so each item appears once, including across the antimeridian.
- Regression: scripts/p21/cluster_check.py "world wrap" pans 4 steps east at z2 (1440) and asserts every marker is on screen and none repeat.
- Capture pins show the vehicle-type icon from lib/vehicleTypes.js (generic car when unknown), one cached divIcon per type. vehicle_type was already in the pin payload; no API change. Toggle/legend/clusters unchanged.

## 2026-12 — Card line polish (owner batch)
- Route card + route info page: Driven line uses the `Route` icon (dictionary "driven date" → Route); info page details now distance → duration → weather → Driven · place.
- Event cards: line 1 = Info + type · repeat (type/repeat pills removed); line 2 = Calendar date · time · pin place · distance. The pill row only renders for Ended/Live/Private.
- Inline MapPin (INFO_INLINE_ICON_CLASS) before every card place: vehicle, route, event, landmark, check-in and the Garage passport list.
- Landmark + check-in cards: member and date removed; category is a detail line (category icon + label) under the name instead of a pill (shared LandmarkCardDetails in LandmarksPanel.jsx).

## 2026-12 — Landmark feed per landmark, pin alignment, event host names
- Community → Landmarks: one card per visible landmark with check-ins ("N check-ins"); Newest/Oldest by the stored `last_checkin_at`; A–Z, Nearest, Most loved, Most visited at landmark level; filters/search on landmarks; photo = newest non-private member photo else landmark thumb. `CheckinCard` removed. Tests in test_phase28_landmarks.py updated (feed shape, photo choice, sorts, index plan).
- `CardDetail pin`: landmark place lines align with the other row icons.
- Event card footer: `CardFooter wrap`, tighter count spacing; typical host names show in full on one line at 390 and 1440.

## 2026-12 — Owner batch: landmark place line, Mine, edge fades, Vehicle of the Week removed
- Landmark info page: place uses the shared `InfoPlace` (inline pin, link colour, opens the map) on a "Checked in <date> · place" line like vehicle/route; vehicle + route pages use the same component. More Info hides the website fact and ends with the dashed divider.
- Map Mine: shows own events (creator) and own approved landmark suggestions; /map/view, /map/nearest and /map/home `mine` counts updated; test_phase21 test added.
- `ScrollRow`: shared edge fades on every horizontal scroller (replaces the two one-off right-edge hints); `CompactRow` replaces `COMPACT_ROW_CLASS`.
- Removed the weekly "This week's spotlight" (Vehicle of the Week): SpotlightCard, SkeletonSpotlight, GET /api/spotlight/active, services/spotlights.py (per-collect evaluate), the rotation catalogue in backend/spotlights.py. Kept spotlight_hits XP and the Spotlight Spotter badge for members who earned them.

## 2026-12 — Guest challenge, Spotlight Spotter retired, toolbar/card/landmark polish
- Guest Home shows the Weekly Challenge read-only with a sign-up button (import cycle via SignupPromptContext fixed).
- Spotlight Spotter badge retired: migration 2026-12-21_retire_spotlight_spotter (holders, badge XP via apply_badges, unlock notifications); report in app_meta.
- Toolbar heights/radius unified; Feed view toggle + Map row rounded-xl; landmark avatars open profiles; Check in moved to InfoActions; one divider after More Info.
- HeartCount (read-only, live) on vehicle, route, event and landmark cards; landmark footer comments · hearts · check-ins icon.
- Weekly challenge contributors link to profiles; private members are returned anonymously and not linked.

## 2026-12 — "In your passport" opens the Passport
- Landmark page: the stamped state links to Garage → Landmarks → Passport with `focus`, scrolled to and highlighting the stamp (GarageLandmarks reads `view`/`focus`).

## 2026-12 — Garage toolbar row; Route driven / Driven in as detail lines
- Garage routes/events/landmarks: Filter & Sort at natural width beside the search on phones.
- Vehicle page "Route(s) driven" and route page "Driven in" are detail lines above the Spotted at / Passes callout (shared `InfoLink`, `joinNodes`).
