# Phase 14: Approval rule, preview demo data, place and trending on cards

Version: phase-14 · See `../overview.md` F-25–F-28.

## Decisions (confirmed with the user)
- The standing rule "nothing may be removed" is replaced by **"nothing may be removed without the owner's approval."** The builder looks for information that now shows twice (cards, info pages, encyclopedia) and **lists it for approval**. It removes nothing in this phase.
- Demo data is owned by a set of new demo members plus the existing member.test and admin.test accounts.
- All images are free stock or placeholder images, with no AI calls.
- Demo data stays in preview until the owner asks for it to be removed. A one-step cleanup is ready for that.
- There are no real records, so place names need no backfill. Only spots saved from now on get one.

## Functional requirements
- REQ-160 [always] The system docs (PRD standing rules, CODE_ATLAS) shall state "No existing content may be removed without the owner's approval" in place of the old no-removal rule.
- REQ-161 [always] The builder shall deliver a duplicate-information report that lists each place where the same information shows twice, with its location and a proposed fix. Nothing is removed (interpreted).
- REQ-162 [always] The preview demo seed shall create demo members whose emails are all `@example.com`, and those members shall be able to sign in with documented test passwords.
- REQ-163 [always] The preview demo seed shall cover every user-facing feature with realistic data (interpreted):
  - Garage vehicles across rarities, Toy/Fictional kinds, body styles, private/public, and owned/scanned/located/approx.
  - Artwork and photos.
  - Community feed with hearts and comments.
  - Routes, including vehicle links, weather and trending.
  - Events in every state: upcoming, live, ended, private, recurring, with check-ins, photos and a recap.
  - Encyclopedia entries and grouped models with body styles and similar vehicles.
  - Badges, quests, spotting/quest streaks and leaderboard positions.
  - Notifications, follows/interests, and reports for the admin queue.
- REQ-164 [always] The demo seed shall make no OpenAI, Gemini, moderation or Resend calls.
- REQ-165 [unwanted] If the seed is run against a non-preview environment, then the seed shall refuse to run with a clear message.
- REQ-166 [always] The demo seed shall be idempotent: running it twice leaves one copy of the data.
- REQ-167 [event] When the owner runs the one-step cleanup, the system shall delete every demo record and demo image and leave member.test and admin.test as they were before seeding.
- REQ-168 [unwanted] If automated tests or review scripts clean up their own data, then they shall leave the demo data in place.
- REQ-169 [event] When a spot with a location is saved, the system shall store its place name once with the vehicle.
- REQ-170 [unwanted] If the reverse lookup fails, then the system shall save the vehicle without a place name, with no error shown to the user.
- REQ-171 [always] Vehicle cards (Garage and Community) shall show "Spotted (date) · (place)" when a place name is stored.
- REQ-172 [state] While a vehicle's location is obscured, the system shall show the place as "near (place)" without revealing the exact spot, as on the info page.
- REQ-173 [always] Community route cards shall show the "#N trending" pill for trending routes, matching the route info page.

## Quality requirements
```
Q-30  Tag: Privacy.ObscuredLocation
      Scale: cards that reveal a more precise place than the info page for obscured vehicles
      Meter: browser + API check on seeded obscured vehicles
      Must: 0
      Plan: 0
Q-31  Tag: Performance.Lists
      Scale: extra network calls per card list render for place/trending
      Meter: browser network log
      Must: 0 per-card lookups
      Plan: 0
Q-32  Tag: Data.Safety
      Scale: demo or test records left in preview after cleanup; non-example.com demo emails
      Meter: Mongo count after cleanup
      Must: 0
      Plan: 0
Q-33  Tag: Visual.Demo
      Scale: seeded items showing broken or stretched images
      Meter: browser check at 390 and 1440px
      Must: 0
      Plan: 0
```
