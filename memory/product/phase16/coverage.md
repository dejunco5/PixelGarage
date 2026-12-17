# Phase 16 surface coverage checklist (REQ-197, Q-38)

Derived from `frontend/src/App.js` routes, `pages/`, `pages/admin/`, and a grep of `components/` for dialogs, drawers, portals, sheets, popovers, empty/error states, toasts and tours, plus `backend/services/email.py` for email templates.
Legend: `[x]` = restyled to the Phase 16 tokens (type scale, data font, button/pill system, icon dictionary), checked by `scripts/style_guard.py` (0 violations), and reviewed in the browser where it renders on demo data. `[ ]` = not done yet.
How it is reviewed: the guard checks every file in `frontend/src`, so each row is covered by the code sweep. The "Seen" column lists the browser passes: 390/1440 in light, dark, paper, noir, gameboy and holiday themes, plus layout at 320/768.

## Routes / pages
| | Route | Page / component | Seen |
|---|---|---|---|
| [x] | `/` (signed out), `/home` | HomePage (hero, stats, quests, streak, news) || 1440 light (member); sweep 320/390/768/1440 (admin, guest) |
| [x] | `/login` `/register` `/signup` | AuthPage || 390 light (login); sweep 320/390/768 |
| [x] | `/verify-email` | VerifyEmailPage || guard only (needs token) |
| [x] | `/confirm-email-change` | ConfirmEmailChangePage || guard only (needs token) |
| [x] | `/reset-password` | ResetPasswordPage || guard only (needs token) |
| [x] | `/privacy` `/terms` | PrivacyPage, TermsPage || sweep 320/390/768 (guest /privacy) |
| [x] | `/s/:shareId` | SharePage (vehicle/route share page) || 390 light (/s/B5RqqSKeJLA) |
| [x] | `/gs/:shareId` | GarageSharePage || guard only (no garage share link in demo data) |
| [x] | `/capture` `/scan` | ScanPage (+ scan result, collect confirm) || 1440 light /capture; sweep 320/390/768 |
| [x] | `/garage` (vehicles / routes / events tabs) | GaragePage, Gallery, RoutesGrid, EventsPanel || 390 light; sweep 320/390/768/1440 (all three tabs) |
| [x] | `/feed` (feed / routes / events / discover / encyclopedia / news views) | FeedPage, FeedCard, CommunityPanel, EncyclopediaBrowser, NewsPanel || Discover 390 in midnight/paper/noir/gameboy/terminal/christmas; feed + Filter & Sort 1440; sweep all views |
| [x] | `/feed?view=encyclopedia&section=landmarks`, `/feed?tab=landmarks` (Phase 28) | LandmarkLibrary, LandmarksPanel (check-ins feed), GarageLandmarks search/filters, LandmarkDetail About / More Info / Manage hide | 320/390 guest + member, 1440 admin (light) |
| [x] | `/map` | MapPage, MapPopups || 390 light (guest); sweep 320/390/768/1440 |
| [x] | `/routes` `/routes/new` | RouteRecordPage (live / draw / import), RouteSaveDialog || 1440 light /routes/new; sweep 320/390/768 |
| [x] | `/routes/:id` | RouteDetailPage → RouteDetailContent || info inventory 390/1440 (0 missing); comments-divider checks |
| [x] | `/encyclopedia/:key` | EncyclopediaDetailPage || card inventory 390/1440 (0 missing) |
| [x] | `/encyclopedia/model/:modelKey` | EncyclopediaModelPage || card inventory 390 (0 missing) |
| [x] | `/events/new` | EventCreatePage, EventForm || guard only |
| [x] | `/events/:id` | EventDetailPage → EventDetail || 1440 light; info inventory (0 missing) |
| [x] | `/settings` | SettingsPage (all panels below) || 1440 light, confirm dialog 390; sweep 320/390/768/1440 |
| [x] | `/guide/gemini-key` | KeyGuidePage || guard only |
| [x] | `/profile` | ProfilePage (stats, Rarest Finds, standings, badge vault) || 1440 light (admin), editor 390; sweep |
| [x] | `/u/:userId` | PublicProfilePage || guard + sweep (via profile links) |
| [x] | `/support` | SupportPage || sweep 320/390/768/1440 |
| [x] | `/whats-new` | WhatsNewPage || sweep 320/390/768/1440 |
| [x] | `/admin` | AdminPage (tabs below) || System 1440 light; sweep overview/system/users/security 320/390/768/1440 |
| [x] | `*` | NotFoundPage || 390 light; sweep |

## Admin tabs
| | Tab | File |
|---|---|---|
| [x] | Overview | admin/OverviewTab.jsx (+ UsageLimits, RecentComments) |
| [x] | Users | admin/UsersTab.jsx |
| [x] | Reports | admin/ReportsTab.jsx |
| [x] | Inbox | admin/InboxTab.jsx |
| [x] | Holidays | admin/HolidaysTab.jsx |
| [x] | News sources | admin/NewsSourcesTab.jsx |
| [x] | Security | admin/SecurityTab.jsx (+ KeyGenerator) |
| [x] | System | admin/SystemTab.jsx |
| [x] | Dependencies | admin/DependenciesTab.jsx |
| [x] | What's New | admin/WhatsNewTab.jsx |
| [x] | Shared admin pieces | admin/shared.jsx |

## Settings panels
| | Panel |
|---|---|
| [x] | Appearance (theme, background picker, holiday themes) |
| [x] | Motion, sound, default card view, auto-save, timezone |
| [x] | Location and Units |
| [x] | Notifications (per-kind toggles, email digest) |
| [x] | Account (email change, password, Gemini key) |
| [x] | Privacy (profile visibility, home area, location accuracy) |
| [x] | Data (export) |
| [x] | Danger zone (delete content, reset progress, start fresh, delete account) and its confirm dialogs |

## Dialogs, drawers, sheets, popovers, overlays
| | Component |
|---|---|
| [x] | InfoShell (route/event drawer), VehicleInfoOverlay, CommunityVehicleInfo |
| [x] | ResponsiveModal (shared modal/drawer) |
| [x] | BackgroundPicker |
| [x] | BadgeDetailDialog, BadgeVault |
| [x] | CollectConfirmDialog |
| [x] | CreateMenu |
| [x] | FilterSortMenu (Garage + Community filters) |
| [x] | EventForm dialogs, EventPhotos (lightbox + photo comments) |
| [x] | MediaPopout |
| [x] | NotificationBell panel |
| [x] | ProfileEditor |
| [x] | RarityBadge info popover |
| [x] | RenderSheet (artwork render) |
| [x] | ReportDialog |
| [x] | RouteSaveDialog |
| [x] | ShareGarageDialog, ShareMenu, ShareImageButton, ShareSpriteButton |
| [x] | SpriteControls |
| [x] | TypeExplorer |
| [x] | WhatsNewPopup |
| [x] | Layout (header, nav, mobile bottom bar, account menu), PullToRefresh |
| [x] | CommunityPanel popovers (Discover stat sheets) |
| [x] | Confirm dialogs (lib/openDialog) |

## Tours / onboarding
| | Step |
|---|---|
| [x] | WelcomeTour: welcome, scan, Gemini key (conditional), art & rarity, collect & level up, community/map/routes, privacy |
| [x] | DemoTour (guest): welcome, scan, community, map & routes, … |
| [x] | Onboarding hints/tips (lib/tips) |

## Empty / error / loading states
| | Component |
|---|---|
| [x] | EmptyState (shared), LoadError, Skeletons |
| [x] | Garage empty (vehicles/routes/events), RoutesGrid, EventsPanel |
| [x] | Feed / Discover / Encyclopedia / News empty states |
| [x] | Map empty states (MapEmptyState) |
| [x] | Comments empty, EventPhotos empty, SpottedInCommunity, ProfileStandings, TypeExplorer, ShareGarageDialog, NotificationBell empty |
| [x] | WhatsNewPage empty, NotFoundPage |

## Toasts
| | Item |
|---|---|
| [x] | Sonner toaster styling (components/ui/sonner) and the toast calls in all files (shared component; text only) |

## Email templates (backend/services/email.py)
| | Template |
|---|---|
| [x] | Shared shell `_shell` + `_btn` (every email) |
| [x] | Verification, email-change confirm/notice/changed, password reset, welcome, account exists, new-device alert, admin forward, digest |

## Verification record (2026-12-16)
- `python3 scripts/style_guard.py`: **0 violations**, 7 justified allow-list entries (shadcn primitives plus 6 backend-keyed emblem/glyph maps).
- Before/after inventories on the demo data. Info pages (`inventory.py`): **0 missing**. Cards and encyclopedia (`card_inventory.py`): **0 missing**. Discover (`discover_inventory.py`): **0 content missing from the restyle**. Its diff shows 2 one-for-one swaps per viewport inside ranked rows ("Most loved", "Most discussed", "Trending vibes") plus "only 1 spotted" → "Only 1 spotted" (the normal-case fix). The swaps come from heart/comment ties at the top-N cut: the live `/community/top-hearts` API returns the same set the after-page shows, so they aren't caused by the restyle.
- Computed-style sweep `scripts/info_review/p16_sweep.py` (admin + guest, 21 + 6 pages) at 320, 390, 768 and 1440: **no sideways scroll anywhere, no text under 11px**. What's left: data-font text that starts lowercase is only raw data values (user agents, ids, emails). Non-data-font numbers are only model names ("911", "240") and details-line distances, which stay Nunito by rule.
- Themes checked at 390: sunny (light), midnight (dark), paper, noir, gameboy, terminal and christmas (holiday), plus 1440 midnight.
- Not opened in the browser (they need a token or link the demo data doesn't have): verify-email, confirm-email-change, reset-password, the garage share page, event create, the Gemini key guide. They are covered by the guard and by shared components that were seen elsewhere.
- Emails: `_shell`/`_btn` sizes moved onto the scale (22 title, 14 body, 12 fine); `tests/test_weekly_health_email.py` and `test_iter116_email_verify.py` pass on the isolated runner.


---
# Phase 17 colour pass (round 2: colour roles; REQ-200–212)

**How it was applied.** Same surface list as above, now with a colour column. Every `[x]` row in the tables above got the colour pass through these code sweeps:
- **Palette and hex.** Every hard-coded palette class and hex value is now a theme token. Amber/yellow/orange → `warning`, emerald/green/lime/teal → `success`, red/rose → `destructive`, and the rest go to neutral tokens. `dark:` palette variants were dropped because the tokens already adapt. Toy/Fictional kind pills, the admin role pills, password strength and the admin "configured" status are converted. The Supporter pill moved to accent.
- **Secondary.** Secondary is now only for time and place: dates, places and the details-line date accent. Kickers, Settings headings and icon tiles, overlays and status were re-roled to neutral, success or accent (97 places). `btn-secondary-cozy` is retired; its 7 uses are now ghost.
- **Primary.** Non-interactive primary is re-roled (185 places, via `scripts/p17/primary_roles.py`). In celebration files it became accent; elsewhere decorative icons went to muted-foreground and text, tints and borders to the neutral tokens. Interactive and selected elements keep primary.
- **Accent.** Accent is celebration only: streaks, XP/level, badges and "New", Hall of fame, quest completion, spotlight, weekly challenge, standings, licence card, What's New and Supporter.
- **Rarity pills.** All rarity pills are outlined: an opaque tint, a coloured border and coloured text, with no fill. They can't read as buttons, and legendary gold stays distinct from the filled primary in pitlane, noir and carnival.
- **Map pins.** Route, event and vehicle (primary) pins are distinct in every theme; the script checks this.

**Checks.** `scripts/theme_contrast.py`: 34 themes, **0 failures**. It checks AA text pairs (4.5), role colours on background/card (3, for icons and bold labels), accent distinctness and pin distinctness. `scripts/style_guard.py`: **0 violations** (new rules color-palette, color-hex, role-secondary, role-accent, role-button; allow-list 14 entries, each with a reason). Visual checks: Home at 390 in sunny, midnight, pitlane, carnival, gameboy and christmas; at 1440, Community feed in noir, Discover Hall of fame in paper, Settings in terminal and vehicle info in pitlane (screenshots in `test_reports/phase17/`).

**Inventories (before/after on demo data, `test_reports/phase17/`).** Info pages: 0 missing. Cards and encyclopedia: 0 missing. Discover: 0 lost to the colour pass. The diff is again one-for-one swaps in ranked or time-window rows ("Most discussed", "Most loved", "Trending vibe" twisty→chill, "Trending colour" Guards Red→Black, which rolls over 7 days), and it changes only DOM membership, which a colour-class change can't affect.

**Theme value changes.** Made only by `theme_fix_p17.py`, so a value changed only where a check failed: accent 33 (lightness only, no hue rotations), destructive 19 (+26 foregrounds), secondary 11, primary 7, muted-foreground 4. Light coral/teal primaries keep their hue and now carry dark button text. Map pins were rotated in 26 themes where a pin matched primary or the other pin. Pre-change values: `scripts/p17/index.css.before`.

## 34-theme colour table
| Theme | Mode | Primary | Secondary | Accent | Warning | Success | Min text contrast | Result |
|---|---|---|---|---|---|---|---|---|
| sunny | light | 13 68% 60% | 151 28% 48% | 37 83% 43% | 38 68% 40% | 145 68% 31% | 4.6 | pass |
| mint | light | 168 55% 40% | 145 38% 45% | 95 45% 43% | 38 55% 38% | 145 55% 32% | 4.6 | pass |
| coastal | light | 205 78% 52% | 190 45% 46% | 45 90% 37% | 38 78% 40% | 145 78% 33% | 4.6 | pass |
| blossom | light | 332 62% 60% | 275 45% 65% | 45 90% 37% | 38 62% 41% | 145 62% 32% | 4.6 | pass |
| paper | light | 24 52% 44% | 95 25% 46% | 38 58% 29% | 38 55% 38% | 145 55% 32% | 4.5 | pass |
| midnight | dark | 27 87% 67% | 173 58% 45% | 43 74% 52% | 38 87% 60% | 145 87% 52% | 4.7 | pass |
| deepsea | dark | 195 85% 55% | 220 60% 62% | 175 70% 40% | 38 85% 60% | 145 85% 52% | 4.8 | pass |
| terminal | dark | 140 62% 48% | 90 45% 52% | 55 78% 58% | 38 62% 60% | 145 62% 52% | 4.8 | pass |
| campfire | dark | 25 90% 58% | 5 68% 58% | 45 85% 73% | 38 90% 60% | 145 90% 52% | 4.6 | pass |
| crimson | dark | 345 80% 60% | 280 55% 62% | 320 70% 75% | 38 80% 60% | 145 80% 52% | 4.5 | pass |
| neon | dark | 322 90% 62% | 190 90% 55% | 190 95% 40% | 38 90% 60% | 145 90% 52% | 4.5 | pass |
| pitlane | light | 48 96% 33% | 355 76% 46% | 355 76% 31% | 38 90% 38% | 145 90% 32% | 4.5 | pass |
| blueprint | dark | 196 90% 58% | 180 60% 55% | 180 70% 40% | 38 90% 60% | 145 90% 52% | 4.5 | pass |
| trailblazer | light | 18 62% 46% | 95 26% 44% | 95 30% 29% | 38 62% 41% | 145 62% 32% | 4.5 | pass |
| noir | dark | 45 90% 58% | 0 0% 70% | 45 90% 43% | 38 90% 60% | 145 90% 52% | 4.5 | pass |
| gameboy | light | 120 34% 26% | 96 38% 35% | 96 42% 11% | 38 55% 36% | 145 55% 32% | 4.9 | pass |
| jgarage | dark | 32 92% 60% | 182 58% 48% | 182 58% 63% | 38 90% 60% | 145 90% 52% | 4.5 | pass |
| toybox | light | 8 82% 54% | 210 80% 52% | 45 90% 36% | 38 82% 40% | 145 82% 32% | 4.5 | pass |
| lunar | dark | 0 78% 52% | 45 85% 55% | 45 90% 70% | 38 78% 60% | 145 78% 52% | 4.6 | pass |
| diwali | dark | 32 95% 55% | 300 55% 60% | 300 60% 75% | 38 90% 60% | 145 90% 52% | 4.6 | pass |
| muertos | dark | 28 92% 56% | 315 65% 60% | 315 70% 75% | 38 90% 60% | 145 90% 52% | 4.6 | pass |
| christmas | dark | 354 70% 52% | 140 45% 45% | 140 45% 60% | 38 70% 60% | 145 70% 52% | 4.7 | pass |
| eid | dark | 158 60% 42% | 45 85% 60% | 45 85% 45% | 38 60% 60% | 145 60% 52% | 4.6 | pass |
| hanami | light | 335 65% 62% | 120 30% 48% | 120 30% 33% | 38 65% 40% | 145 65% 32% | 4.6 | pass |
| aprilfools | light | 320 85% 60% | 190 90% 39% | 48 95% 35% | 38 85% 40% | 145 85% 32% | 4.6 | pass |
| carnival | dark | 48 95% 55% | 150 65% 45% | 150 65% 60% | 38 90% 60% | 145 90% 52% | 4.6 | pass |
| oktoberfest | light | 210 75% 47% | 40 85% 40% | 40 85% 25% | 38 75% 40% | 145 75% 33% | 4.5 | pass |
| kwanzaa | dark | 0 72% 52% | 140 55% 45% | 140 55% 60% | 38 72% 60% | 145 72% 52% | 4.7 | pass |
| halloween | dark | 25 92% 55% | 280 60% 60% | 280 60% 75% | 38 90% 60% | 145 90% 52% | 4.8 | pass |
| holi | light | 320 80% 58% | 180 70% 37% | 180 70% 22% | 38 80% 40% | 145 80% 33% | 4.5 | pass |
| midautumn | dark | 38 90% 60% | 20 80% 55% | 20 80% 40% | 38 90% 60% | 145 90% 52% | 4.6 | pass |
| midsummer | light | 90 50% 38% | 48 90% 36% | 48 90% 21% | 38 55% 38% | 145 55% 32% | 4.6 | pass |
| nye | dark | 45 90% 60% | 280 70% 62% | 280 70% 77% | 38 90% 60% | 145 90% 52% | 4.6 | pass |
| stpatricks | light | 140 60% 33% | 45 85% 38% | 45 85% 23% | 38 60% 41% | 145 60% 32% | 4.6 | pass |


## Round 3 — visual interest (Phase 18, 2026-12-16)
Requirements REQ-213–221, journeys JRN-177–184.
- [x] Section headings → `<SectionHeading>` with kicker (`lib/kickers.js`) + accent: Home (Daily & Weekly, Daily Quests, Seasonal), Discover (Leaderboards, Highlights, Trending, By the numbers, Hall of fame, Coming up), Profile (Rarest Finds, standings, spotlights), Settings (appearance, location, units, account, privacy, notifications, danger zone), Admin tabs (attention, maintenance, security, system storage, reports), Support, Legal (privacy, terms), info pages (Manage, Comments), Photos, Scenes. 37 headings converted by `scripts/p18/headings.py` plus DiscoverSection and Home's sections. Card titles (h3) stay card titles; Home lane cards are card titles.
- [x] Stat boxes → `<StatBox>`: Profile stat tiles, Discover "By the numbers", profile leaderboard standings, Admin overview (`StatCard` adapter), Admin security summary, Admin system health + scan usage. Home hero streaks are inline chips, not boxes (unchanged).
- [x] Display numerals that aren't boxes → `.data-display`: level badge, 404, licence signature, encyclopedia/vehicle fun-fact numbers.
- [x] Celebrations: one merged accent burst ≤1.5 s, non-blocking, static frame under reduced motion (badges, level-up, quest/streak).
- [x] Brand exception recorded (vehicle-title model, wordmark "Garage" in primary): PRD, CODE_ATLAS, allow-list.
- [x] Guard: `heading-shared`, `stat-shared`, `brand-primary`. `style_guard.py` 0, `theme_contrast.py` 0.
- [x] Visual: 320/390/768/1440 × sunny (light), midnight (dark), paper, noir, gameboy, pitlane, christmas over Home, Discover, Profile, Settings, Admin System: 0 sideways overflow (`test_reports/phase18/shots.json`, screenshots in `test_reports/phase18/shots/`).
- [x] Inventory before/after (info, cards, Discover): see CHANGELOG for the result.

## Round 3b — icon sizes and button pairing (Phase 18b, 2026-12-17)
- [x] Icon tokens lg/xl/feature/feature-lg, with context rules in CODE_ATLAS; 111 icons resized from pre-design-pass sizes. Guard: only token classes.
- [x] Pairing heights (32/40/48), toolbar actions btn-sm, composer buttons btn-md, close buttons btn-icon-sm (guard), delete-confirm buttons, notifications panel (pills and btn-sm both 32px), map swatch.
- [x] Comment row: ⋯ menu top-right, heart in actions, same height.
- [x] Browser sweep `p18b_sweep.py` over every surface here plus Settings, profile, the Discover jump bar, encyclopedia list and entry, vehicle/settings delete-confirm dialogs, notifications and the create menu, at 390 and 1440: 0 flags.
