# Showcase demo script (Dec 9, about 2.5 minutes)

One person talks, one person drives the laptop. Everything is live on the deployed site with an empty account, so nothing is staged. Two features need a saved past event or a real email, so the talker points to their slide screenshots instead.

## Before we start

- Use the deployed site, <https://emorycompass.com>. Ten minutes before, open <https://lucylqccc-emory-compass-api.hf.space/api/health> once: a free Space that slept takes 1–2 minutes to wake.
- Backup: the laptop set up as in `docs/STUDENT_TESTING.md` (git pull, `make assets`, `make api`, `make frontend`) on `http://localhost:3000`.
- Chrome Incognito window open on the live site, zoom at 125% so the room can read it.
- Signed in to a team account with nothing saved yet, so My Space starts empty. Email settings need an account.
- Rehearse both questions below once that morning. Answers come from the live AI, so check they still cite the events listed here.
- Slides open in another window on the screenshot slides for Past events and Unsubscribe, and one closing slide with the site URL (**emorycompass.com**), the GitHub repository (github.com/niccChen/emory-compass) and the docs (User guide, Deployment, Sustainability).

## Script

| Time | Talker says | Driver does |
|---|---|---|
| 0:00 | "Emory students find events, faculty and career help across dozens of department pages. Emory Compass puts them in one place and answers questions with a source for every claim. It's live: anyone with the link can use it, on a laptop or a phone." | Home page on screen, URL visible in the address bar |
| 0:15 | "Say I'm interested in museums. I just ask." | Ask: **Any museum or arts internship info sessions coming up?** |
| 0:30 | "It found The Met's internship info sessions from Career and Professional Development. Every line links to the official page, and it says who can attend." | Hover the source link on the Dec 11 session |
| 0:45 | "I want to go, so I save it." | Click Save on the Dec 11 session |
| 1:00 | "My Space keeps what I saved. I add a next step, and Compass reminds me before the deadline." | Open My Space, add task "Register for Met session", due Dec 10 |
| 1:15 | "Reminders show up in the site, and by email if I choose. Each email has a one-click unsubscribe." | Open My profile, show Message center. Talker points to the Unsubscribe slide |
| 1:30 | "Events I saved that already happened move to a Past section, so My Space shows what is still ahead." | Talker points to the Past events slide |
| 1:40 | "The catalog is checked against official pages. This sprint we added spring seminars and career events." | Ask: **Are there career events for seniors interested in policy or government?** |
| 1:55 | "We ran 10 AI-simulated testers through six tasks, then fixed what tripped them up. More than 500 automated tests run on every push, and each release rebuilds and checks the server image." | Switch to the testing results slide |
| 2:10 | "We built it to last. We cut the AI calls per conversation by about a third, it can run with no AI at all, and it's hosted for free on servers that sleep when nobody uses them. The repo has a user guide, a deployment guide and a maintenance plan, so the next team can keep the catalog fresh." | Closing slide: URL, repo, docs |

## If something goes wrong

- An answer is slow: keep talking over the 1:00 line, then come back to it.
- The AI answer is missing The Met: use Explore and type "museum" in the search box instead.
- The live site is slow to wake: switch the browser to the localhost backup and continue.
- Everything is down: switch to the slides and walk through the screenshots in the same order.
