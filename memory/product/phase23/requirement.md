# Phase 23: Group progress + style weeks + challenge XP
Version: phase-23 · Web only. See ../overview.md (F-37, F-38, F-39).

## Goal
Show progress toward each gold style-group badge, add a rotating "style week" to the existing Weekly Challenge, and give a standard XP reward for contributing to any weekly challenge.

## Owner decisions
- Group progress uses the EXISTING badge progress standard (the "X of Y" progress bar shown on badges like Getting Started) on each gold group badge. No new section.
- Style weeks are part of the existing Weekly Challenge rotation (services/challenge.py), not a separate card.
  - Every 3rd ISO week is a style week. The other weeks rotate through the existing 30 goals in their existing order, so each keeps its turn.
  - The featured look rotates automatically through all 27 looks (every look except Custom), with no repeats until every look has had a turn. Deterministic, no randomness.
  - Community target, e.g. "Render 20 artworks in Claymation this week" (the target number is the builder's choice, stated in the report).
  - During a style week, the featured look carries a tag in the style picker. There's no notification.
- XP: a standard **50 XP** for each member who contributes at least once to the active weekly challenge in a given week. This applies to every challenge, style weeks included, once per member per week. (Interpreted: the owner's 50 XP for style weeks becomes the standard amount for all challenges; awarded for weeks from release onward, with no back-pay for earlier weeks.)

## Functional requirements
- REQ-269 [always] Each gold style-group badge shall show the standard badge progress "N of M" bar counting the group's looks the member has rendered.
- REQ-270 [always] Every 3rd ISO week, the active Weekly Challenge shall be a style week.
- REQ-271 [always] On non-style weeks, the challenge shall rotate through the existing goals in their existing order.
- REQ-272 [always] Successive style weeks shall feature each of the 27 non-Custom looks once before any look repeats.
- REQ-273 [always] A style week's community progress shall count artworks rendered in the featured look during that week.
- REQ-274 [state] While a style week is active, the style picker shall tag the featured look as this week's challenge look.
- REQ-275 [unwanted] If no style week is active, then the picker shall show no challenge tag.
- REQ-276 [event] When a member first contributes to the active weekly challenge in a week, the system shall add 50 XP to that member's total.
- REQ-277 [unwanted] If the member contributes again in the same week, then the system shall add no further XP.
- REQ-278 [always] The system shall send no notification when a style week starts.

## Quality requirements
Q-254  Tag: XP.Trust
       Scale: members whose XP drops or double-counts challenge weeks after release
       Meter: backend test (repeat contribution, recompute, re-render)
       Must: 0 · Plan: 0
Q-255  Tag: Challenge.Rotation
       Scale: repeated looks before all 27 have featured, across a simulated 81 weeks
       Meter: backend test
       Must: 0 · Plan: 0
