# Message center

Students choose, for each kind of message, whether it appears in My Space, arrives by email, or both. The settings live in **My profile → Message center**, below the reminder method and timing choices.

| Category | My Space | Email | Default |
| --- | --- | --- | --- |
| Deadline reminders | Banner on Overview at the selected lead times | One email per reminder time | On / On |
| Overdue alerts | Banner on Overview while overdue | One email the day after the deadline | On / On |
| Daily summary | Not offered (Overview already is the summary) | One morning email: overdue items plus everything due in the next 7 days | Off |
| New for you | "New for you" panel on Overview | One email listing new matches | On / Off |
| Event changes | "Event updates" panel on Overview | One email listing changed saved events | On / On |

A column only works when its reminder method is also selected (In-site reminders, Email reminders). **No reminders** still turns everything off. Email requires sign-in. Guests keep their settings in the browser.

## How each category decides

- **New for you**: catalog records with an `added_on` date in the last 14 days (7 days for email), not expired, not already saved, whose title, department, summary or tags contain the student's major or one of their research/career interests (3+ characters; "Undecided" never matches). Records from the original catalog have no `added_on` and are never announced. Each record is emailed at most once.
- **Event changes**: when a student saves a catalog event, the database stores the event's start, end and location (`saved_items.event_snapshot`; guests store the same snapshot in the browser). If the catalog later shows a different time or place, or the event leaves the catalog, the student sees it. **Got it** stores the current values so the same change is not shown again. Events that simply ended are not reported.
- **Overdue alerts** and **Daily summary** cover saved items, external opportunities and unfinished tasks. Completed or attended items are skipped.

## Data model

Migration `supabase/migrations/20261109000000_message_center.sql`:

- `profiles.notification_categories` (jsonb, validated by `valid_notification_categories`); `notification_enabled()` applies the channel rule and defaults.
- `catalog_records.added_on`, loaded from `added_on` in `backend/data/seed_catalog.json`.
- `saved_items.event_snapshot`, filled by a trigger on insert; existing saved events are backfilled with their current values.
- `claim_email_reminders()` now respects the Deadline reminders email toggle.
- `email_message_deliveries` ledger and `claim_email_messages()` for the four new email categories. Each item is claimed once (unique per student, category and item), failed sends retry up to three times, and items for one student and category go out in one email.

`added_on` is excluded from the search-index fingerprint, so adding it does not require rebuilding the index on its own.

## Deploy order

1. Apply the migration (SQL editor or `supabase db push`). The frontend reads `notification_categories` and `event_snapshot`, so deploy it after the migration.
2. Load the catalog (`make load`) so new records get `added_on`.
3. Redeploy the `send-email-reminders` Edge Function (see EMAIL_REMINDERS.md).

## Validation

- `tests/sql/run_sql_tests.sh`: applies every migration to a throwaway Postgres with a small Supabase stand-in and runs 30 checks (defaults, validation, channel rules, each category, de-duplication, retries, RLS, students cannot run the claim function).
- `frontend/tests/message-center.test.cjs`: settings normalization, channel rule, guest persistence, New for you and Event updates logic.
- `supabase/functions/send-email-reminders/email_messages_test.ts`: grouping and email copy, including HTML escaping and safe links. Run with `deno test`.
- `tests/test_added_on.py`: `added_on` parsing, API output and index fingerprint.

## Email choices at sign-up (Sprint 8)

Create account has an optional "Emails from Compass" step with one checkbox per email-capable kind, all unchecked. Following the Sprint 7 review, nothing is emailed unless the student picks it. The choices travel with the sign-up details (`compass_profile.email_categories`) and are applied the first time the student opens My Space (`applySignupEmailChoices` in `frontend/lib/profile.ts`): picking any turns on the email channel for exactly those kinds; picking none leaves email off. Unknown or malformed values are ignored. Tests: `frontend/tests/signup-email-choices.test.cjs`.

## Send me a test email (Sprint 8)

Below the Message center table, a signed-in student with Email reminders saved can email themselves one sample that lists which kinds they get by email.

- `supabase/functions/send-test-email` (Verify JWT on). The recipient is always the verified account's own Emory address, never a value from the request. Unconfirmed or non-Emory accounts are refused.
- `email_test_sends` and `claim_test_email()` (migration `20261117000000_test_emails.sql`) allow one test email per 10 minutes and 5 per day per student; a failed send does not use up the 10 minutes. Students can read only their own rows and cannot claim or insert.
- The button stays disabled for guests, when Email reminders is off, and while switch changes are unsaved.
- Tests: `supabase/functions/send-test-email/handler_test.ts` (11) and `tests/sql/test_email_test.sql` (11).
- With the free Resend sender, the email only reaches the Resend account owner; other students see "could not be sent" until a sending domain is verified.

Deploy: apply the migration, then deploy `send-test-email` (dashboard editor or `supabase functions deploy send-test-email`). It reuses the `RESEND_API_KEY`, `REMINDER_FROM_EMAIL` and `APP_URL` secrets.
