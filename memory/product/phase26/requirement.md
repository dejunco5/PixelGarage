# Phase 26: Landmark suggestions + admin review
Version: phase-26 · Web only. See ../overview.md (F-42). Builds on Phase 25 (landmarks collection, info page, check-in).

## Goal
Members can suggest a missing landmark. It stays hidden until an admin approves it, and approved suggestions become normal landmarks that credit the member.

## Decisions (owner-approved plan, defaults filled in where marked "interpreted")
- Fixed categories only: the 11 existing ones. There's no "gas station"/"mechanic" option.
- Required fields: name, category, location, "Why is this special?" (20–280 characters). Optional: one photo (object storage, moderated).
- Location: the member drops a pin on a map, or searches a place (one-at-a-time Nominatim lookups through the existing limiter are allowed; never in bulk), or uses "My location". The place name comes from one reverse lookup on submit.
- Minimum level to suggest: level 5 (interpreted from "e.g. level 5").
- Limit: 3 pending suggestions per member and 5 submissions per day (interpreted).
- Duplicate check: before submitting, show existing landmarks or pending suggestions within 300 m, or with a similar name within 2 km. The member can open one, or continue with "It's a different place".
- Admin review queue lives in the existing admin area. It shows each suggestion's details, a map, possible duplicates, and the member's level and history. Actions:
  - Approve, with optional edits to name, category, position and check-in radius.
  - Reject, with a preset reason (Not a landmark · Already listed · Wrong location · Not appropriate · Other) plus an optional note.
- On approval: the suggestion becomes a landmark with the category's default check-in range, a single-point check-in, the member's photo as media (or the placeholder), and the credit "Suggested by <member>" (counted but not named for private members). The suggester is its creator, so Share in Manage is available to them (creator-only rule) and to admins. The suggester gets +50 XP, once per approved landmark (interpreted: reuses the standard 50 XP amount).
- Notifications: "Landmark approved!" / "Landmark suggestion reviewed" go to the suggester. These are always on, like appeal decisions, because they answer the member's own request (interpreted).
- Members can see their own suggestions and statuses in Garage → Landmarks under a "Suggestions" section, and can withdraw a pending one.
- Entry points: "Suggest a landmark" in the New (create) menu, and a link at the end of Community → Landmarks.

## Functional requirements
- REQ-315 [state] While a member is level 5 or above, the system shall offer "Suggest a landmark" in the New menu and Community → Landmarks.
- REQ-316 [unwanted] If a member below level 5 opens the suggest action, then the system shall explain that suggesting unlocks at level 5 and save nothing.
- REQ-317 [event] When a member submits a suggestion with a name, category, location and a 20–280 character reason, the system shall save it as pending and hide it from everyone except that member and admins.
- REQ-318 [unwanted] If any required field is missing or invalid, then the system shall show what's missing and save nothing.
- REQ-319 [event] When the location is set, the system shall show existing landmarks or pending suggestions within 300 m, or with a similar name within 2 km, before submission.
- REQ-320 [unwanted] If the member already has 3 pending suggestions, or has made 5 submissions today, then the system shall refuse with a clear message.
- REQ-321 [event] When a photo is attached, the system shall store it in object storage and moderate it as for check-in photos.
- REQ-322 [always] The admin area shall list pending suggestions, oldest first, with their details, map position, possible duplicates and the suggester's level.
- REQ-323 [event] When an admin approves, optionally after editing, the system shall create a landmark that appears on the map, feed and info pages with the "Suggested by" credit, and notify the suggester.
- REQ-324 [event] When an admin rejects with a reason, the system shall mark the suggestion rejected and notify the suggester with the reason.
- REQ-325 [event] When a suggestion is approved, the system shall add 50 XP to the suggester exactly once; the XP survives recompute.
- REQ-326 [event] When a member withdraws a pending suggestion, the system shall remove it from the queue.
- REQ-327 [always] Garage → Landmarks shall show the member's suggestions with their status (Pending · Approved · Not approved + reason).
- REQ-328 [always] Approved suggested landmarks shall support check-in, photos, hearts and comments exactly as Phase 25 landmarks do.
- REQ-329 [always] Only admins shall be able to list, approve or reject suggestions (server-enforced).
- REQ-330 [always] Account deletion shall remove the member's pending suggestions. Approved landmarks stay, with the credit shown as a deleted member (interpreted).

## Quality requirements
Q-262  Tag: Review.Trust
       Scale: pending suggestions visible to non-admins other than their author
       Meter: backend test
       Must: 0 · Plan: 0
Q-263  Tag: Device.Layout
       Scale: overlap/cut-off on the suggest form, the admin queue and the suggestions list at 390 and 1440
       Meter: browser screenshots
       Must: 0 · Plan: 0
