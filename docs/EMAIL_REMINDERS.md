# Email deadline reminders

Students can select **Email reminders** and choose lead times in My Space. A scheduled Supabase Edge Function sends reminders for saved opportunities, external opportunities, and incomplete tasks.

The same daily run also sends the message center categories (overdue alerts, daily summary, new matches, event changes) according to each student's toggles. See [MESSAGE_CENTER.md](MESSAGE_CENTER.md).

## What is implemented

- `email_reminder_deliveries` records each reminder occurrence and prevents duplicates.
- `claim_email_reminders` finds reminders due on the Emory calendar date and safely claims a batch.
- `send-email-reminders` sends through Resend and records successful or failed attempts.
- Failed deliveries can be retried up to three times. Completed tasks are excluded.
- `email_message_deliveries` and `claim_email_messages` do the same for the message center categories; items for one student and category are sent together in one email.

## One-time setup

1. Create a Resend API key and verify the sender/domain used by the project.
2. Add these Edge Function secrets in Supabase:

   - `RESEND_API_KEY`
   - `REMINDER_FROM_EMAIL` (for example, `Emory Compass <reminders@example.org>`)
   - `EMAIL_REMINDER_CRON_SECRET` (a long random value)
   - `APP_URL` (the deployed website URL; email buttons open its `/plan` page)

3. Apply the database migration and deploy the function:

   ```sh
   supabase db push
   supabase functions deploy send-email-reminders
   ```

   Keep **Verify JWT** on. The cron call passes the project's public anon key as the bearer token, and the function still rejects any request without the cron secret. (The dashboard editor deploy uses a single-file bundle of `index.ts` and `email.ts`; the repo files stay the source of truth.)

4. Store the project URL, the anon key and the same cron secret in Supabase Vault, then schedule a daily invocation from **Integrations → Cron**. Run it in the morning; the function calculates the date in `America/New_York`.

   ```sql
   select vault.create_secret('https://PROJECT_REF.supabase.co', 'email_reminder_project_url');
   select vault.create_secret('SAME_LONG_RANDOM_VALUE', 'email_reminder_cron_secret');
   select vault.create_secret('LEGACY_ANON_KEY', 'email_reminder_anon_key');

   select cron.schedule(
     'send-email-reminders-daily',
     '0 13 * * *',
     $$
     select net.http_post(
       url := (select decrypted_secret from vault.decrypted_secrets where name = 'email_reminder_project_url')
         || '/functions/v1/send-email-reminders',
       headers := jsonb_build_object(
         'Content-Type', 'application/json',
         'Authorization', 'Bearer ' || (select decrypted_secret from vault.decrypted_secrets where name = 'email_reminder_anon_key'),
         'x-cron-secret', (select decrypted_secret from vault.decrypted_secrets where name = 'email_reminder_cron_secret')
       ),
       body := '{}'::jsonb
     );
     $$
   );
   ```

The Edge Function secret and Resend key must never be committed to GitHub or placed in browser-side environment variables.
