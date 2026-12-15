# Phase 9 — Combined Monday health update email

phase-9. See `../overview.md` (F-18). Existing: weekly dependency report email to ADMIN_INBOX, Mondays 09:00 UTC, per-ISO-week claim in `dep_report_state` (services/dependency_report.py:307-309, 414-462; manual send POST /admin/dependencies/send-report); live DOWN/recovered ops alerts logged in `ops_events` (services/ops_alerts.py) from the 5-minute heartbeat (services/integrations_health.py); storage pressure checks; phase-7 usage readings.

Goal: one Monday email tells the owner whether everything stayed healthy last week, alongside the add-on report.

## Functional requirements
- REQ-97 [always] The Monday 09:00 UTC report shall become one combined "Weekly health update" email containing a service-health section followed by the existing add-ons section.
- REQ-98 [always] The service-health section shall list Database, Object storage, Cache (Redis), Email (Resend) and Content checks (OpenAI moderation), each as "Healthy all week" or "N outages, total downtime Xh Ym" for the past 7 days, derived from `ops_events` DOWN/recovered pairs. (interpreted)
- REQ-99 [unwanted] If a service is still down when the email is built, then the system shall show it as "Down now (since <time>)" at the top of the section.
- REQ-100 [always] The section shall include current usage-limit levels from phase 7 (% used and reset per provider) and database / object storage space used.
- REQ-101 [always] The email subject shall state the overall result, e.g. "Art Garage weekly health: all healthy" or "… 2 issues".
- REQ-102 [always] The combined email shall be sent from production only; preview shall not send it automatically. (interpreted; preview shares the email account)
- REQ-103 [event] When an admin uses the existing manual "send report" action, the system shall send the combined email to ADMIN_INBOX (also allowed from preview for testing).
- REQ-104 [always] The email shall keep the existing once-per-ISO-week guarantee.

## Quality requirements
```
Q-19 Tag: Health.Accuracy
     Scale: services whose reported outage count/downtime differs from ops_events
     Meter: backend test with seeded DOWN/recovered events
     Must: 0
     Plan: 0
Q-20 Tag: Health.Duplicates
     Scale: weekly emails sent per ISO week across environments
     Meter: backend test + scheduler claim check
     Must: 1
     Plan: 1
```
