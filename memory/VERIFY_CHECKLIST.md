# Owner verification checklist (2026-12-06)
(needs key) = a test account with a real Gemini key; (billing) = that key has Google billing on.

## Email changes
1. Settings > Profile: change email (current password) -> email unchanged, "Pending: new@" shown with Resend / Cancel.
2. New inbox: "Confirm your new email" -> page waits for "Confirm new email" button -> email switches.
3. Old inbox: "Email change requested" -> "This wasn't me, cancel it" -> "Yes, cancel it" -> change stops; old confirm link now fails.
4. Resend link, then use the ORIGINAL old-inbox cancel link -> still works.
5. Reuse a confirm link -> "invalid or already used".

## Capture
6. Menu shows Capture; /scan opens Capture.
7. Without key: photo -> defaults to "Enter details myself"; "Scan with AI" shows add-key prompt.
8. Manual: drag over a plate (Undo/Clear work) -> Save details -> result screen -> Collect -> in garage, plate blurred, no Scanned tag, no Make sprite button.
9. Phone photo taken upright -> blur lands on the plate.
10. (needs key) Scan with AI: sprite switch on/off (background picker hides when off); choice remembered on next visit.
11. (needs key) Sprite off -> result shows "Make sprite" -> sprite drawn (billing) or billing notice.
12. (needs key) Garage > manual vehicle > "Scan this photo" -> confirm -> details replaced, Scanned tag, notes kept.
13. (needs key) Scanned tag on AI vehicles in garage, community, detail view, result screen.

## Gemini key messages
14. Save a deliberately wrong key -> scan -> "Google rejected your Gemini key" + Update key.
15. (needs key, no billing) Scan with sprite on -> photo saved + billing notice.

## Diecast
20. Encyclopedia: toy entry never shows a real-car picture and vice versa.
21. Daily quests: "Collect a diecast" appears over time; a toy doesn't complete colour/marque quests.

## Welcome tour
22. New account: 5 steps incl. "Bring your own AI key"; paste key in tour works; guide button opens key guide; last button "Get my free key" (no key) / "Scan your first ride" (has key). Owner account: no key step.

## Settings & account
23. Export ZIP -> "Preparing..." -> downloads automatically; button becomes Download ZIP for 24h; second export same day blocked with next-available time.
24. Delete a test account -> its events, follows, likes disappear for others.
25. Shared device: sign out, sign in as another user -> no previous push alerts, likes or notification badge.

## Review fixes (spot checks)
26. /register and /signup open sign-up.
27. Notification bell clears when opened; only new ones re-badge.
28. Offline / airplane mode on Garage, Community, Encyclopedia -> "Couldn't load right now" + Try again.
29. Admin: lock a user -> their share links, routes and events show "not found".
30. Scan note that breaks rules -> clear message, scan not collected.

## Admin / background
31. Admin > System > email queue: "expired" filter exists.

## Still to do (publishing)
32. Full test review of today's work. 33. Step 14 readiness + clear preview test data + publish. 34. Owner two-step sign-in after publish. 35. Connect pixelgarage.net + www redirect. 36. Top up Emergent balance (deferred).
