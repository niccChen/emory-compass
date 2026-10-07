# Event ingestion (review only)

Run from the repository root, with the existing backend dependencies installed:

```sh
.venv/bin/python scripts/build_events.py --output /tmp/compass-event-review.json
# Smaller trial:
.venv/bin/python scripts/build_events.py --source CPD-01 --limit 5 --output /tmp/compass-event-review.json
# Focused offline tests (does not require agent models):
.venv/bin/python tests/test_build_events.py
```

The script reads event-category rows from `docs/SOURCE_REGISTRY.csv`. It never writes to Supabase, seed_catalog.json, faculty data, or verification dates. Career resources use the separate build_resources.py script; see RESOURCE_INGESTION.md.

## Current coverage

- CPD-01: discovers public event details linked from the registry landing page; extracts title, description, location, registration link, and explicit UTC start/end from the official page's calendar export link. It does not fetch Google Calendar or Handshake. No calendar pagination yet; the report states this coverage and flags the detail-page limit.
- DDS-10: extracts dated lecture paragraphs as incomplete leads and follows the linked calendar page. Embedded Trumba calendars are detected and reported as requiring manual review, not parsed.
- DDS-11: follows linked DataFest and DataBlitz overview pages on the same host and extracts dated announcements. Historical archive pages are not traversed.
- URP-01: follows the linked symposium page and extracts separately labelled reception and symposium blocks with explicit dates, start/end times and Atlanta venues. Local times use America/New_York; this interpretation is recorded in review_notes for confirmation. Past events are marked expired. Individual presentation roster rows are not catalog events.
- Academic traversal is one hop on known official event routes, bounded by --limit. Inspected pages and extraction counts are reported. Zero results are not proof that no events exist.
- Academic leads are not valid catalog records: a reviewer must confirm the year, actual start/end, timezone, title and location. No default end time or guessed year is supplied.

## Review

`candidates` contains CPD and supported symposium records with `new`, `changed`, `unchanged`, `expired`, or `needs_information` status. `changes` shows before/after values. Existing IDs are reused by ID, or normalized source URL for CPD. Academic URL fallback also requires matching title and start time to distinguish events on the same page; ambiguous matches are blocked for manual review. New CPD IDs use the page's stable event identity, with URL fallback. Redirects cannot leave the source host.

`last_fetched_at` is fetch time only. A new candidate has `last_verified_at: null`; existing candidates retain their previous verification date. Every candidate has `published: false` in its review envelope. Even complete candidates require human review; new candidates intentionally cannot yet pass OpportunityRecord validation until verification is recorded.

Review source excerpts, times, eligibility, cancellations and registration requirements on the linked page. Check the report's `sources[].errors` and coverage limitations. After approval, set the record's `last_verified_at` to the actual review date and merge selected records into the **full** `backend/data/seed_catalog.json`, preserving unrelated records. Validate with the existing project tests, then follow `DATA_GUIDE.md` to publish. Do not pass this report directly to the Supabase loader: that loader publishes the complete repository catalog and unpublishes missing records.

An expired candidate is not a new upcoming event. Failed fetches never delete existing records. Scheduling and a review UI are later steps; this version is manually invoked. Relevant field comparison excludes webpage navigation and fetch timestamps.
