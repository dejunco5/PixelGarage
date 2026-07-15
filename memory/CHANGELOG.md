# Changelog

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
