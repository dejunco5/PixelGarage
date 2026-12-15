# Phase 14: information shown twice (REQ-161, JRN-136)

> **Owner approval, 2026-12-15:** D-1 to D-8 approved as below and implemented the same day (see CHANGELOG).
> - **D-1 – D-4:** the type line shows just the vehicle type, on cards and on the vehicle info page. The year stays in the details line ("Year unknown" fallback), and Toy/Fictional stays as the coloured pill.
> - **D-5:** the Located/Approx tag appears only when no place name is stored.
> - **D-6:** a no-cover event card uses a plain striped pattern.
> - **D-7:** the model page details line is "Spotted by N members" only.
> - **D-8:** the count moved into the heading "Spotted in the community · N members", and the separate line was removed.

This report reviews the cards, info pages and encyclopedia pages after Phase 13. Nothing has been removed: under the PRD rule, **no existing content may be removed without the owner's approval.** For each duplicate, pick a fix or "keep as is". The rows are in suggested priority order.

| # | Where | What shows twice | Proposed fix |
|---|---|---|---|
| D-1 | **Vehicle cards**: Garage (`Gallery.jsx` GalleryCard) and Community (`FeedCard.jsx`) | **Year.** It appears in the type line ("CAR · 1987") and again in the details line ("1987 · Guards Red"). | Drop the year from the card type line, so it reads "CAR · TOY". The details line keeps "1987 · colour", or "Year unknown" when there's none. |
| D-2 | **Vehicle cards**: Garage and Community | **Toy / Fictional.** It appears in the type line ("CAR · TOY") and again as the Toy/Fictional pill. | Keep the pill, which is coloured and easier to scan. Drop the kind from the card type line, so with D-1 the type line is just the vehicle type. |
| D-3 | **Vehicle info page** (`VehicleInfoOverlay.jsx` title block) | **Year.** It appears in the type line (`info-type-line`, added in Phase 13 per the decision) and in the year details line (`info-year`). | Same as D-1: the type line shows type · kind only, and the year stays in the details line. |
| D-4 | **Vehicle info page** | **Toy / Fictional.** It appears in the type line and again as the kind pill (`info-kind`). | Same as D-2: drop the kind from the type line and keep the pill. |
| D-5 | **Garage card** (`Gallery.jsx`) | **Location.** The new "Spotted (date) · (place)" line (Phase 14) and the Located / Approx pill both say the vehicle has a location. "near (place)" and "Approx" both say it's approximate. | Show the Located/Approx pill only when there's no stored place name, i.e. older spots. Or keep the pill and drop it once every spot has a place. |
| D-6 | **Event card** (`EventCard.jsx`) | **Event type.** With no cover photo, the cover placeholder is the type icon, and the type pill shows the same icon plus the label. | Keep as is: the icon is only a visual placeholder. Or show a plain pattern placeholder instead of the type icon. |
| D-7 | **Encyclopedia model page** (`EncyclopediaModelPage.jsx`) | **Number of versions.** The details line says "N versions in the encyclopedia… Pick one to read more", and the "Versions" section right below lists the same N versions. | Shorten the details line to "Spotted by N members" only, since the Versions section shows the count. Or keep the count and drop "Pick one to read more". |
| D-8 | **Encyclopedia entry page** (`EncyclopediaDetailPage.jsx`) | **Who spotted it.** The "Spotted by N members" details line and the "Spotted in the community" section, which shows those members' vehicles with a "See all" link. | Keep as is: one is a count in the summary, the other is the content. Or move the count into the section heading ("Spotted in the community · N members"). |

Checked and **not** duplicates:
- Vehicle info "Generation · years" pill: this is the generation range, not the vehicle's year.
- "N interested" pill next to the Interested button: one is the count, the other is the action.
- Route card "Driven in (vehicle)" line and the route info page's "Driven in" section: these are on different surfaces.
- Event recurrence: it's a pill on the card and a details line on the info page, which are different surfaces.
- Encyclopedia list card "N versions" pill.
- Top events tile.
