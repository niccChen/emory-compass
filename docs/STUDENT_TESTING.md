# Student testing kit (Sprint 10)

> Sprint 10 update: we did not run in-person sessions. We ran these six tasks with 10 AI-simulated testers instead, fixed the top two problems and re-ran the affected tasks. See `docs/AI_TESTING.md`. The kit stays here for future sessions.

A 10-minute in-person session with each of 3 to 5 Emory students who are not on the team, run on one team laptop. We watch where they get stuck, fix the top problem, and report what we saw at the showcase.

Log everything in the Google Sheet **Emory Compass Student Testing Log (Sprint 10)** (Peter's Drive): https://docs.google.com/spreadsheets/d/1WqlxF5hlyAePlD_JQzQ8bUkRU4lxpwHfNwR_yIXrl3g/edit

## Roles

Two teammates per session.

- **Facilitator** reads the script and the tasks aloud and starts a timer for each task. Does not help unless the participant is stuck for about a minute.
- **Observer** types into the Sheet during the session: time, result and what the participant said.

## Set up the laptop (once, 15 minutes before the first session)

1. In the repo folder, get the latest code and rebuild the search index. The index has to match the catalog, so this step is required after every pull:

   ```bash
   cd ~/Downloads/emory-compass
   git pull
   make assets
   ```

2. Start the site in two terminal windows:

   ```bash
   make api          # window 1, leave it running
   make frontend     # window 2, leave it running
   ```

3. Open Chrome and go to `http://localhost:3000`. Ask Compass one question to confirm answers come back.
4. Open the Sheet on the observer's own laptop or phone, not the test laptop.
5. Close every other tab and app on the test laptop. Turn off notifications.

## Between participants (2 minutes)

1. Click **Sign out** in Compass.
2. Open a new Chrome **Incognito** window (Cmd+Shift+N) and go to `http://localhost:3000`. This clears anything a guest saved.
3. Close the previous Incognito window.

## What to say (read aloud)

> We are testing Emory Compass, not you. There are no wrong answers. Please think out loud as you go: say what you are looking for and what you expect to happen. We will not help unless you are stuck for about a minute. This takes about 10 minutes. We write down what happens but not your name or email.

## Tasks

Read one task at a time, start the timer, and stop it when the "Done when" column is true. The same list is on the Sheet's Tasks tab.

| # | Task (read this) | Done when |
|---|---|---|
| T1 | Create an account. Choose any emails you would actually want. | Lands on My Space |
| T2 | Find an upcoming event you might go to and save it. | Event shows in Saved opportunities |
| T3 | Add a next step for that event, due next week. | Task shows in My tasks with the date |
| T4 | Make Compass remind you 5 days before your deadlines. | "Another time" set to 5 and saved |
| T5 | Turn off one of the emails you picked at sign-up. | A "Send by email" switch in Message center is off and saved |
| T6 | Ask Compass a question about an event this month. | Gets an answer with a source link |

## How to fill in the Sheet

**Observer log tab.** One row per participant per task. P1 to P5 and T1 to T6 are already filled in.

- **Time (s)**: seconds from the end of reading the task to "Done when".
- **Result**: pick from the dropdown.
  - Done: they finished with no help.
  - Done with help: you gave a hint or pointed at something.
  - Not done: they gave up, or you stopped the task after 3 minutes.
- **Where they hesitated or got stuck**: their words in quotes, plus what they clicked first. Example: "Is this the save button?" clicked the card title first.
- **Observer**: your first name.

**Follow-up tab.** After the six tasks, ask these and type the answers in the participant's row:

1. On a scale of 1 to 5, how easy was it to set up reminders? Why?
2. Which emails did you pick at sign-up, and why those?
3. What was the most confusing moment?
4. Would you use this during the semester? What would make you use it more?

**Summary tab.** It fills in by itself. After the last session, the team fills the three yellow cells: the most common sticking point, the one fix we made from it, and what we would test next.

## Rules

- Write P1 to P5 only. No names, emails or anything personal in the Sheet.
- Do not use the "Send me a test email" button. The free Resend sender only delivers to the Resend account owner, so it fails for anyone else.
- Participants keep their accounts. If someone asks for theirs to be deleted, tell the team, and we delete it in Supabase.

## After all sessions

1. Look at the Summary tab. The task with the most "Done with help" and "Not done" is the top sticking point.
2. Post it in the team chat with the participants' quotes from the Observer log.
3. We fix that one thing and put the Summary numbers and the fix in the Sprint 10 slides.
