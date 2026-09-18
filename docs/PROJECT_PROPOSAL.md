# Project Micro-Charter

## Code Name

Emory Academic & Career Compass

## Mission

Help Emory students discover, evaluate, and act on research opportunities, internship resources, and academic or career events through one clear, source-grounded platform.

## Vision

An Emory where students can turn an academic or career goal into concrete next steps without navigating fragmented faculty pages, department calendars, Career Center pages, and Handshake alone.

## Elevator Pitch

A student can ask, “I am a second-year CS student interested in NLP research and internship preparation.” Compass identifies relevant faculty, official research pages, upcoming events, and verified career resources, then lets the student save those results, set deadlines, and track the next action in one workspace.

## Business Value

Opportunity information already exists, but it is distributed across websites and difficult to revisit. Compass reduces repeated searching, makes sources inspectable, and turns discovery into a persistent personal plan.

## Customers

The primary users are Emory undergraduate students exploring faculty research, department events, career events, and internship preparation. Academic advisors and career coaches are potential secondary users.

## Project Scope

- Two or three departments, beginning with Computer Science and expanding only after the ingestion workflow is stable
- Curated faculty research profiles without recruiting-status claims
- Selected public academic and CPD career events
- Official internship and Handshake guidance, without scraping private postings
- Natural-language navigation over verified records
- Student login, saved records, external opportunity links, deadlines, statuses, notes, and tasks

## Explicit Non-Goals

- Complete coverage of every Emory professor or event
- Automated claims that a faculty member is recruiting
- Scraping private Handshake job listings
- Applying to an internship or sending an email on a student's behalf
- Replacing academic advising or professional career guidance

## Metrics

- At least 90% of published records open the correct official source
- 100% of public catalog records contain a source URL and verification date
- Search intent accuracy of at least 85% on a held-out query set
- Users can find and save a relevant record in under two minutes
- Unsupported-answer rate below 5% in the evaluation prompt set
- Stale and expired events are not presented as upcoming

## Milestones

1. Shared schema, authentication, and source inventory
2. Faculty/event catalog and Explore interface
3. Search, filtering, evidence, and verification
4. My Plan, external internships, deadlines, and tasks
5. Conversational planner and multi-turn follow-ups
6. Admin review, usability testing, deployment, and final evaluation

## Risks

- Source pages use inconsistent formats and can change without notice.
- Event information expires quickly.
- Handshake content is authenticated and unsuitable for a public crawler.
- LLM answers can exceed the stored evidence.
- Attempting university-wide coverage would exceed the semester scope.

## Tradeoff

The project prioritizes verified, inspectable coverage of a small number of sources over broad but unreliable aggregation. New departments are added only after the core discovery and planning workflow works end to end.
