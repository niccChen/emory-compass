# AI usability testing (Sprint 10)

We did not have time for in-person student sessions before the Dec 9 showcase. We ran the same six tasks from `docs/STUDENT_TESTING.md` with 10 AI-simulated testers instead. These are simulated sessions, not real student data, and every place we show them says so.

Log (Google Sheet, Peter's Drive): EXAMPLE (simulated by AI) Emory Compass Student Testing Log
https://docs.google.com/spreadsheets/d/1Tp7T0_e4Dh5uzhTGlxTaHEnv9Xmzyj_VChviX8Ow8BE/edit

## How we ran it

1. We clicked through all six tasks on the real app and wrote down every label, button and screen in one brief.
2. Ten AI agents each played one tester (A1 to A10) with a different class year, major and interest, working only from that brief. Each returned the observer log rows and the four follow-up answers.
3. We checked every row against the app, fixed details that did not match, and filled the log. The Summary tab totals everything.
4. We fixed the top two problems, then re-ran T4 and T5 with the same 10 profiles on the fixed screens.

## Round 1 results

| Task | Done | Done with help | Median time |
|---|---|---|---|
| T1 Create an account | 10 | 0 | 100 s |
| T2 Find and save an event | 10 | 0 | 39 s |
| T3 Add a next step | 10 | 0 | 45 s |
| T4 Remind me 5 days before | 8 | 2 | 79 s |
| T5 Turn off one email | 9 | 1 | 22 s |
| T6 Ask about an event | 10 | 0 | 39 s |

Average ease of setting up reminders: 3.9 out of 5.

Top sticking points:
- **Save profile was out of sight.** It sat below the whole Message center table. Two testers needed a hint, and most others asked "did that save?"
- **Message center columns.** One tester flipped the MY SPACE switch when they meant email.
- **T5 wording.** Emails a student does not pick at sign-up start off, so "turn off one kind of email" could point at a switch that is already off. T5 now reads "Turn off one of the emails you picked at sign-up."

## Fixes

- **Sticky save bar** on My profile. As soon as anything changes, the save row stays at the bottom of the screen with "Unsaved changes", and shows "Saved" afterwards (`frontend/lib/save-status.ts`, `ProfilePanel.tsx`).
- **Clearer columns.** Message center columns are now "Show in My Space" and "Send by email".

## Round 2 (T4 and T5 after the fixes)

| Task | Median before | Median after | Needed help before | Needed help after |
|---|---|---|---|---|
| T4 | 79 s | 51 s | 2 | 0 |
| T5 | 22 s | 18 s | 1 | 0 |

Average ease: 3.9 → 4.1.

Still open: all 10 testers looked for a "5 days before" option before finding Another time. Next step is a 5 days preset.
