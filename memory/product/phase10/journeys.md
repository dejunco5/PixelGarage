# Phase 10 journeys

- JRN-90 — steps: desktop, open a vehicle from the Community feed, a route from Routes, an event from Events. — expected: all three open as the same centred panel over the page with an X; same title/pill/heading styles; section order Media → Title → Actions → Content → People → Comments → Manage.
- JRN-91 — steps: 390px phone, open the same three. — expected: all three open as the same pull-up drawer; swipe down, backdrop and Back close it; tab bar never covers content.
- JRN-92 — steps: open `/routes/<id>`, `/events/<id>` and `/feed?focus=<vehicleId>` directly. — expected: each shows the panel/drawer over a background page; Back/X closes to that page.
- JRN-93 — steps: from a vehicle open its route, then the route's "Driven in" vehicle; press Back twice. — expected: returns route → vehicle → page.
- JRN-94 — steps: as owner in Garage open own vehicle, own route, own event. — expected: editing tools (notes, traits/vibes, visibility, owned, Edit) and Delete all present, Delete/visibility in Manage.
- JRN-95 — steps: as another member open each type in Community. — expected: People row "Spotted by / Driven by / Hosted by"; Report in Manage; no owner tools.
- JRN-96 — steps: as admin (non-creator) open each type. — expected: Report + Delete (admin) in Manage.
- JRN-97 — steps: signed out, open a route and an event link. — expected: existing sign-up nudge/locked states shown as today.
- JRN-98 — steps: compare the before/after element inventory for every variant (type × context × viewer × width). — expected: nothing missing (Q-21); only position/style changed.
- JRN-99 — steps: regression: comments, hearts, report dialog, event photos upload/hearts, check-in, interested, calendar, GPX, navigate, render artwork, notes save, visibility change, delete confirm (hold-to-confirm), estimated labels, retry states, Back layering. — expected: all work as before.
