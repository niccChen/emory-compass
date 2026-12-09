# Emory Compass User Guide

Emory Compass helps Emory students find faculty to work with, academic and career events, and internship
resources, then keep track of what to do next. Every result links to the official Emory page it came from.

**Open it at <https://emorycompass.com>.** Nothing to install: it works in any modern browser on a laptop or a
phone.

This guide takes about five minutes to read. It covers the three pages in the top navigation:
**Explore**, **Ask Compass**, and **My Space**, and ends with answers to common questions.

> Emory Compass is an independent student project, not an official Emory University service. Before you
> apply, register or email someone, open the original source to confirm eligibility, deadlines and details.

## Do I need an account?

No. You can use everything without signing in; your saved items, tasks and conversations then stay in this
browser only.

Sign in when you want your plan on any device and email reminders:

1. Click **Sign in** (top right) and choose **Create account**.
2. Use your **@emory.edu** email. Other addresses are not accepted.
3. Fill in your name, undergraduate major (or *Undecided*) and expected graduation year, choose which emails
   you want, and click the link in the confirmation email.

Anything you saved as a guest in this browser can be brought into your account after you sign in.

## Explore: browse the catalog

Use Explore when you want to look around.

![Explore page with the search box, type filters and catalog cards.](assets/guide-explore.png)

- **Search** by topic, name or keyword, for example *NLP*, *consulting* or *Handshake*.
- **Filter** with the chips: *All*, *Research*, *Academic events*, *Career events*, *Internship resources*.
- Each card shows where the information came from and when it was last checked. **Needs re-verification**
  means the source is due for another check, so confirm it on the original page.
- Event cards show **Who can attend** when the source lists an audience, plus **Invite-only** or
  **Registration required** when they apply. Past events are hidden.
- Open **Source evidence** to read the exact passage from the official page.
- Click **Save to My Space** to keep a card for later.

## Ask Compass: ask in your own words

Use Ask Compass when you know what you want but not where to find it.

![Ask Compass answering a question about NLP professors, with source links and result cards to compare.](assets/guide-ask.png)

1. Type a question and press **Enter** (use **Shift+Enter** for a new line). Try:
   - *Find Computer Science professors working on natural language processing.*
   - *Career events about consulting in January.*
   - *Professors in Biology who study neuroscience.*
2. Compass answers from the same catalog as Explore and links every claim to its source. It does not search the
   live web, so "no match" means the catalog has nothing on it yet, not that the opportunity does not exist.
3. Keep going with a follow-up, such as *only the ones who work on AI in healthcare*.
4. Work with the result cards:
   - **Select to compare** two to four cards, then **Compare selected** for a side-by-side view of what they have
     in common and what sets them apart.
   - Select one card and choose **Find similar** to see related people or opportunities.
   - **Refine results** to narrow the current list without starting over.
5. Each conversation is saved. Use **New conversation** to start fresh and **Conversation history** to reopen,
   **Archive** or **Restore** earlier ones.

## My Space: turn ideas into a plan

My Space keeps everything you are working toward. It has four tabs.

![My Space overview with counts of saved opportunities and tasks, next steps and upcoming deadlines.](assets/guide-my-space.png)

**Overview.** Counts of saved opportunities and tasks, what is due in the next 7 days, and your next deadlines
*On the horizon*. Reminder banners appear here; use **Mark as read** for one or **Dismiss all**. Panels for
**New for you** (new catalog items matching your major or interests) and **Event updates** (a saved event changed
time or place; click **Got it** once you've seen it) show up when there is something to report.

**Saved opportunities.** Everything you saved from Explore or Ask Compass. For each item you can:

- set a status: *Interested*, *Preparing*, *Contacted*, *Applied*, *Attended* or *Completed*;
- add a personal deadline and notes;
- **Add task** for concrete next steps with their own due dates.

Use **Add opportunity** to save something that is not in the catalog, such as an internship posting, with its
link, organization, deadline and notes. Search, filter by type or status, and sort by deadline or title.

**My tasks.** All your tasks in one list, ordered by deadline. Check them off as you go.

**My profile.** Your name, major or program, graduation year, and optional research or career interests. Here
you also choose how Compass reminds you:

- **In-site reminders**, **Email reminders**, or both (or **No reminders**), and how far ahead: 30, 14, 7, 3 or
  1 days before a deadline, or another time you choose.
- **Message center:** for each kind of message (deadline reminders, overdue alerts, a daily summary, new matches,
  event changes), choose whether it appears in My Space, arrives by email, or both.
- **Send me a test email** to check that Compass emails reach your inbox.

Every email has an unsubscribe link at the bottom. It works without signing in and lets you stop one kind of
email or all of them.

## Tips

- Start broad, then narrow with a follow-up instead of rewriting your question.
- Save as you go; it is easier to compare options in My Space later.
- Add tasks with dates, such as *email Prof. X*, *update resume* or *submit application*, so reminders can help.
- If something looks wrong or out of date, trust the official source and let the team know.

## Common questions

**My first search takes a long time or fails.**
The server sleeps after a long quiet period and needs a minute or two to wake up. Wait a moment and try again.
Ask Compass answers usually take 10–30 seconds because Compass reviews the evidence before it replies.

**I didn't get the confirmation email.**
Check your Emory spam or quarantine folder, wait a few minutes, and make sure you signed up with an `@emory.edu`
address.

**What does "Needs re-verification" mean?**
The team last checked that record against its official page more than 45 days ago. The information may still be
correct, but open **Source evidence** or the original link and confirm it before you act on it.

**Compass can't find a professor, event or program I know exists.**
The catalog is a curated selection, not every Emory page. "No match" means Compass doesn't have it yet. Search the
department's site directly, and tell the team so it can be added.

**An event I saved disappeared from Explore.**
Past events are hidden from Explore and Ask Compass. If you saved it, it stays in My Space.

**I saved things before signing in. Are they lost?**
No. Guest items stay in this browser, and Compass offers to bring them into your account after you sign in. On a
different browser or device, guest items won't appear.

**How do I stop the emails?**
Click the unsubscribe link at the bottom of any Compass email, or change your choices under **My profile →
Message center**.

**Something on a card is wrong.**
Trust the official source, and let the team know so the record can be corrected.

## Privacy

- Signed-in data (plans, tasks, conversations, settings) is stored in the project's Supabase database. Row-level
  security lets only you read or change your own records.
- Guest data stays in your browser's local storage and is not sent to the database.
- Questions you ask are sent to the Compass API to search the catalog. When the team has enabled OpenAI, your
  question and the matching catalog passages are also sent to OpenAI to write the answer.
- Compass never applies, registers or sends messages on your behalf.
