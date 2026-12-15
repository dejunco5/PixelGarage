# Phase 8 — Spotting streak + streaks in the Home hero

phase-8. See `../overview.md` (F-17). Existing: quest streak (`user.quest_streak {count,last_date}`, `quest_streak_best`; both daily quests done; services/quests.py:293-310; StreakRiskBanner; Streak Keeper/Legend badges) and scan "days in a row" badges `streak_3/7/30` computed from the longest run of distinct local dates of collected records (services/badges.py:145-147, 332-339). The Home hero (components/HomeBanner.jsx) shows only an unlabeled quest-streak flame when > 0.

Goal: members see both their spotting streak and quest streak at the top of Home, and one reminder protects both.

## Functional requirements
- REQ-86 [always] The system shall compute a member's current spotting streak as the number of consecutive local days, ending today or yesterday, on which they collected at least one vehicle; photo-only (not collected) scans shall not count.
- REQ-87 [always] The system shall compute a member's best spotting streak as their longest such run, using the same rule as the existing `streak_3/7/30` badges, so the counter and badges always agree.
- REQ-88 [always] Day boundaries shall use the member's saved time zone, falling back to UTC, the same as quests and badges.
- REQ-89 [state] While a member is signed in, the Home hero shall show two labeled streaks side by side: "Spotting streak" and "Quest streak", each with its current count.
- REQ-90 [state] While a streak is 0, the hero shall show it as "Start a streak" instead of hiding it. (interpreted)
- REQ-91 [event] When a member taps or focuses a hero streak, the system shall show its best run and what counts (spotting: collect a vehicle each day; quest: finish both daily quests).
- REQ-92 [always] The Profile page shall show the current and best spotting streak next to the existing quest streak.
- REQ-93 [state] While either streak is above 0 and today's requirement is not yet met, the existing streak-risk banner shall become one shared "Keep your streaks alive" reminder listing which streaks are at risk, with the existing Scan / Route actions.
- REQ-94 [state] While the shared reminder shows, the system shall send at most one streak-risk notification per day covering both streaks (replacing, not adding to, the quest-only one). (interpreted)
- REQ-95 [always] The existing 3/7/30-day spotting badges and quest-streak badges and XP rules shall stay unchanged; no new badges.
- REQ-96 [event] When a member deletes a collected vehicle, the system shall recompute the spotting streak from the remaining records. (interpreted, same as badges)

## Quality requirements
```
Q-17 Tag: Streak.Consistency
     Scale: members whose best spotting streak disagrees with their streak_3/7/30 badges
     Meter: backend test over seeded histories
     Must: 0
     Plan: 0
Q-18 Tag: Streak.Notify
     Scale: streak-risk notifications per member per day
     Meter: backend test with both streaks at risk
     Must: ≤ 1
     Plan: ≤ 1
```
