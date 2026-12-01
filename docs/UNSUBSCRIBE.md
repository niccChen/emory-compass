# One-click unsubscribe (Sprint 9)

Every Compass email ends with an unsubscribe link, and mail apps show their own Unsubscribe button. Neither needs a sign-in.

## How it works

- Each email gets a signed link for its own category. Deadline reminders use `deadline_reminders`, message center emails use their category, and the test email uses `all`.
- The link opens a small page (`unsubscribe-page/index.html`, hosted on GitHub Pages). It offers two buttons: stop this kind of email, or turn off every Compass email.
- The page calls the `unsubscribe` Edge Function. The function checks the HMAC signature (`UNSUBSCRIBE_SECRET`) and then runs `unsubscribe_email()` with the service role.
- One category: that category's email switch in My profile · Message center turns off. The My Space switch stays on.
- All email: `email` is removed from `notification_channels`. In-site reminders keep working.
- Every unsubscribe is logged in `email_unsubscribes` with its source (`link` or `one_click`).
- Emails also carry `List-Unsubscribe` and `List-Unsubscribe-Post` headers (RFC 8058). Gmail, Outlook and Apple Mail then show their own button, which posts straight to the function and needs no page.

A signed link cannot be edited to unsubscribe someone else. Opening the link only checks it; nothing changes until a button is pressed. That way, school email scanners that pre-open links can't unsubscribe anyone.

## Why a separate page

Supabase Edge Functions on the free default domain rewrite `text/html` to plain text, so the function cannot show buttons itself. The website currently runs only on localhost. The page is one static file, so any static host works.

## Setup

1. Apply `supabase/migrations/20261120000000_email_unsubscribe.sql`.
2. Make a public GitHub repo (for example `compass-unsubscribe`). Add `unsubscribe-page/index.html` as `index.html`, then turn on Settings → Pages (branch `main`, folder `/`).
3. Add two Edge Function secrets:
   - `UNSUBSCRIBE_SECRET`: a long random value. Changing it breaks links in emails already sent.
   - `UNSUBSCRIBE_PAGE_URL`: the Pages address, for example `https://USER.github.io/compass-unsubscribe/`.
4. Deploy `unsubscribe` with Verify JWT **off**, then redeploy `send-email-reminders` and `send-test-email`.

`send-email-reminders` and `send-test-email` refuse to send when either secret is missing, so no email goes out without a working link.

## Tests

- `supabase/functions/unsubscribe/handler_test.ts`: signatures, link check, both buttons, one-click, forged links
- `tests/sql/unsubscribe_test.sql`: category vs all, logging, permissions
- Email footers: `email_test.ts`, `email_messages_test.ts`, `send-test-email/handler_test.ts`
