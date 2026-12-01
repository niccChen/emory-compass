# Student workspace

`/plan` is the existing personal planner, now labeled **My Space** in the main navigation. Sign-in still redirects here. The account path uses the existing `profiles`, `saved_items`, `external_opportunities`, and `tasks` tables and their ownership policies. The notification-preference migration adds one private field to `profiles`.

- **Overview:** saved opportunities and pending/completed tasks. **Due in 7 days** counts pending task/personal deadlines from today through today + 6. **On the horizon** shows the earliest four pending deadlines across all dates, including overdue and dates beyond seven days. Overdue deadlines are labeled. Finished opportunities and completed tasks do not contribute pending deadlines.
- **My tasks:** tasks from all saved opportunities, ordered by deadline. Add, edit, complete/reopen, and delete tasks. Each task belongs to an existing saved opportunity.
- **Saved opportunities:** search by title, organization, or notes; filter by resource type and status; sort by deadline or title. Manage status, personal deadline, notes, and per-opportunity tasks. Save an external link or remove an opportunity and its tasks.
- **My profile:** signed-in students provide their name, major/program (including Undecided), and expected graduation year. Research and career interests are optional personal profile notes and are not applied as search constraints. Browser-only guest profiles remain optional.
- **Reminder preferences:** students choose the channel and one or more lead times: 30, 14, 7, 3 or 1 day before a deadline, plus one optional **Another time** value.

Registration collects the three basic details together with email/password. The details travel in account metadata and are copied into missing `profiles` fields when My Space first loads, including after email confirmation. Existing profile edits take precedence. Older accounts with incomplete basics open the profile form automatically; saving the required details returns to the overview. These registration fields continue to use the existing profile columns.

## Reminder preferences

Students manage reminder channels from **My profile**:

- **In-site reminders** show a deadline banner when a deadline is overdue or reaches one of the student's selected lead times.
- **Email reminders** store the student's opt-in preference for a future scheduled email sender. Email delivery itself is not part of this change.
- **No reminders** clears the other channels and turns all reminders off.
- Reminder timing is stored on the private profile and applies to both saved-opportunity deadlines and task due dates.
- Each visible in-site reminder can be **marked as read**, or the current group can be **dismissed all** at once. This hides only that day's occurrence, so the same deadline can appear again at the next selected reminder time. Overdue reminders can return on a later day.

Signed-in preferences and read states are stored privately in Supabase. Guest preferences and read states stay in that browser's local storage. SMS is intentionally excluded because it would require collecting phone numbers and configuring a messaging provider.

## Undergraduate major options

Both registration and My Profile share the major selector in `frontend/components/MajorSelect.tsx`. Options are stored in `frontend/data/undergraduate-programs.json`, reviewed against the **2026–2027** official catalog on **October 27, 2026**. The list has 84 program names plus **Undecided / Exploring**, grouped by school. BA/BS entries for the same subject are combined; catalog-listed joint/co-majors keep their qualifiers. Minors, graduate degrees, and business area depths are not presented as standalone majors.

Sources:

- [Emory College bachelor's programs](https://college.catalog.emory.edu/dept/prog/all) — select the Bachelor's Programs tab. Individual degree-page URLs are retained in the data file. NBB's display name uses “Neuroscience and Behavioral Biology,” as used in the catalog requirement text, rather than the listing's “Behavior Biology” spelling.
- [Goizueta undergraduate BBA curriculum](https://goizueta.emory.edu/undergraduate-business-degree/curriculum) — Business Administration.
- [School of Nursing traditional BSN](https://www.nursing.emory.edu/degrees-programs/nursing/traditional-bachelor-science-nursing) — Nursing.

This is a reviewed local snapshot, with no runtime dependency on catalog availability. Existing free-text majors remain visible as “previously saved” until the student chooses a listed option; loading the profile does not overwrite them. Choosing a major describes the student's current or intended program, without asserting admission to that program.

Without a signed-in account, data persists in this browser. Guest profile data is kept separate from account profiles. The existing plan/task import on sign-in is preserved. Account changes clear visible data and prevent stale responses from updating another student's workspace.

Dates are interpreted as calendar dates; the overview uses `America/New_York`, including daylight saving transitions. Personal deadlines do not establish official application deadlines or event times.

## Validation

Run `npm test`, `npm run typecheck`, and `npm run build` in `frontend`. On machines where only the Next.js WASM compiler is available, use `npm run dev -- --webpack` and `npm run build -- --webpack`.

Browser checks should cover saving a catalog resource, editing a profile, creating/completing/editing tasks, adding an external opportunity, changing saved-item status/notes/deadline, filtering, deletion, refresh persistence, and narrow-screen layouts. Browser-local testing does not verify live Supabase connectivity; account storage requires the existing frontend Supabase environment configuration.

### Shared project connection check — October 27, 2026

Verified the existing project's live schema in the Supabase dashboard: `profiles`, `saved_items`, `external_opportunities`, `tasks`, and `conversations` all exist. RLS is enabled on these tables. The inspected profile policy uses `auth.uid() = id` for both access and write checks.

Configured this checkout's ignored `frontend/.env.local` with the existing project URL and publishable key. Read-only API checks returned HTTP 200 for Auth settings and all five table endpoints (`select=id&limit=0`, without reading student records). Email login and sign-up are enabled. The local frontend now displays sign-in controls.

These checks did not change the cloud schema or student data and do not replace an authenticated end-to-end test of profile edits, persistence, and separation between two student accounts. Supabase dashboard sign-in and the app's student sign-in are separate sessions.
