# Phase 7 — Usage-limit warnings in Admin → System

phase-7. See `../overview.md` (F-16). Background: on 2026-12-14 test runs exhausted the shared OpenAI key's token allowance (100k tokens, ~30-day window), silently blocking production moderation until the owner added credit.

Goal: the owner sees in Admin → System, before it happens, when an outside service is close to its usage limit.

## Functional requirements
- REQ-76 [event] When the backend receives a response from OpenAI moderation (real moderation calls and the 5-minute health probe), the system shall record the rate-limit headers it carries (requests and tokens: limit, remaining, reset), without making any extra calls.
- REQ-77 [event] When the backend receives a response from Resend, the system shall record the quota headers it carries (`x-resend-monthly-quota`, `x-resend-daily-quota` when present), without extra calls.
- REQ-78 [unwanted] If a provider answers 429 (rate limit or quota), then the system shall record the time, provider and error type.
- REQ-79 [always] The system shall compute, per provider and limit window, the share used (used ÷ limit) and the reset time. For Resend the monthly and daily limits come from env `RESEND_MONTHLY_LIMIT` / `RESEND_DAILY_LIMIT` when the headers give only "used". (interpreted)
- REQ-80 [state] While any limit window lasting 1 hour or longer is at least 80% used, Admin → System shall show a yellow "Approaching limit" warning naming the provider, the % used and when it resets. (interpreted: short per-minute windows are ignored, as they recover by themselves)
- REQ-81 [state] While any such window is at least 95% used, or the provider returned a 429 in the last hour, Admin → System shall show a red "Limit reached" warning with the same details and a one-line fix hint (e.g. "Add credit in OpenAI → Settings → Billing").
- REQ-82 [always] Admin → System shall show a "Usage limits" card listing each tracked provider (OpenAI moderation, Resend email, Database storage, Object storage) with % used, reset time and last-updated time; providers with no data yet show "No data yet".
- REQ-83 [always] Database and object storage rows shall reuse the existing DB_QUOTA_MB / OBJSTORE_QUOTA_MB gauges and thresholds (warning 80%, critical 90%).
- REQ-84 [event] When usage drops back below the warning level (window reset or credit added), the system shall clear the warning automatically.
- REQ-85 [always] Usage readings shall be stored per environment (preview and production share credentials but keep separate records) and kept for 30 days. (interpreted)

### Phase 7b — OpenAI early warnings via Admin usage API (owner-approved follow-up)
- REQ-85a [always] About once an hour the system shall read this calendar month's moderation usage (input tokens, requests) from OpenAI's `GET /v1/organization/usage/moderations` using `OPENAI_ADMIN_KEY`, in production only (preview reads on demand from Admin → System at most once per hour). (interpreted)
- REQ-85b [always] The OpenAI row shall show month-to-date tokens against a monthly budget from env `OPENAI_MODERATION_MONTHLY_BUDGET` (default 100000), with the same yellow 80% / red 95% rules and the reset date (1st of next month).
- REQ-85c [unwanted] If today's moderation tokens exceed 5× the average of the previous 7 days (and at least 2,000 tokens), then Admin → System shall show a yellow "Unusual spike" warning for OpenAI. (interpreted)
- REQ-85d [unwanted] If `OPENAI_ADMIN_KEY` is missing or rejected, then the OpenAI row shall say "Admin key missing/invalid" and fall back to the 429-only behaviour.
- REQ-85e [always] Resend monthly % shall use `RESEND_MONTHLY_LIMIT` (owner set 50000, Pro plan; no daily limit).

## Quality requirements
```
Q-15 Tag: Usage.ExtraCalls
     Scale: additional outbound calls made only to read usage
     Meter: code review + request count over 15 min
     Must: 0
     Plan: 0
Q-16 Tag: Usage.Freshness
     Scale: minutes between a provider response and the Admin card reflecting it
     Meter: admin page after a probe / send
     Must: ≤ 6
     Plan: ≤ 1
```
