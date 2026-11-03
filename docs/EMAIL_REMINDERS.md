# Email deadline reminders

Students can select **Email reminders** and choose lead times in My Space. A scheduled Supabase Edge Function sends reminders for saved opportunities, external opportunities, and incomplete tasks.

## What is implemented

- `email_reminder_deliveries` records each reminder occurrence and prevents duplicates.
- `claim_email_reminders` finds reminders due on the Emory calendar date and safely claims a batch.
- `send-email-reminders` sends through Resend and records successful or failed attempts.
- Failed deliveries can be retried up to three times. Completed tasks are excluded.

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
   supabase functions deploy send-email-reminders --no-verify-jwt
   ```

4. Store the project URL and the same cron secret in Supabase Vault, then schedule a daily invocation from **Integrations → Cron**. Run it in the morning; the function calculates the date in `America/New_York`.

   ```sql
   select vault.create_secret('https://PROJECT_REF.supabase.co', 'email_reminder_project_url');
   select vault.create_secret('SAME_LONG_RANDOM_VALUE', 'email_reminder_cron_secret');

   select cron.schedule(
     'send-email-reminders-daily',
     '0 13 * * *',
     $$
     select net.http_post(
       url := (select decrypted_secret from vault.decrypted_secrets where name = 'email_reminder_project_url')
         || '/functions/v1/send-email-reminders',
       headers := jsonb_build_object(
         'Content-Type', 'application/json',
         'x-cron-secret', (select decrypted_secret from vault.decrypted_secrets where name = 'email_reminder_cron_secret')
       ),
       body := '{}'::jsonb
     );
     $$
   );
   ```

The Edge Function secret and Resend key must never be committed to GitHub or placed in browser-side environment variables.
