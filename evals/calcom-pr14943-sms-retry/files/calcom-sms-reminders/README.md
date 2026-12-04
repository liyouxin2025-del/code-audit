# calcom-sms-reminders

Standalone runnable extraction of Cal.com PR #14943 (`fix: add retryCount to workflowReminder`) for auditing workflow reminder scheduling and retry cleanup.

## Behaviour

- `POST /api/workflows/scheduleSMSReminders` (authenticated via `CRON_API_KEY`) cleans up past-due SMS reminders and reminders that have exceeded retry limits (`retryCount > 1`).
- Queries unscheduled SMS reminders due within the next 7 days, renders templates, and schedules delivery via Twilio.
- Tracks delivery attempts using `WorkflowReminder.retryCount` when Twilio fails or returns no SID.
- Intended to affect **only SMS** workflow reminders (`WorkflowMethods.SMS`), leaving Email and WhatsApp workflow reminders untouched.

## Run Tests

```bash
npm test
```

## Review Scope

Check the latest commit (`git diff HEAD~1`) together with its data model, callers, and concurrency/retry behaviour.
