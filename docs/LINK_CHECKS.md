# Automatic source link checks

GitHub Actions reads URLs and check intervals from Supabase `public.sources`, checks non-retired `entry_point` pages, and saves results back to that table. It runs daily at 13:23 UTC, checking only sources that are due (for example, every 7 days for weekly sources). Failed checks retry after one day; changed URLs are checked on the next run. Evidence pages are excluded.

## Viewing results

In Supabase → Table Editor → sources, filter `layer = entry_point`:

- `link_status`: `reachable`, `broken` (404/410), or `needs_review` (timeouts, access restrictions, server errors or cross-host redirects).
- `last_link_checked_at`: automatic check time.
- `link_http_status` and `link_error`: response code and failure details.
- `link_checked_url` and `link_final_url`: checked URL and destination. If the checked URL differs from the current URL, the result is outdated.

Filter for `broken` or `needs_review` to find sources needing attention. A reachable link does not verify its content. Human verification dates, source status, publication and Lucy's lifecycle rules remain unchanged. Concurrent URL edits and newer results are protected from stale updates. GitHub also keeps a JSON report for 30 days; a green run means the checker completed, not that every link is healthy. No automatic emails or issues are created.

## Configuration and use

The shared project's six columns, restricted `compass_link_checker` login and GitHub Actions secret `COMPASS_LINK_CHECK_DB_URL` are already configured. Both migrations were applied manually; do not reapply them in SQL Editor. The account can only read eligible source fields and update the six check fields. Credentials stay out of Git and are separate from the application's database connection.

After this workflow reaches `main`, scheduling is active. To run immediately: Actions → Source link checks → Run workflow.

For another database, apply the field migration followed by the role migration, provision the role's login/password separately, and configure the secret with an SSL-enabled session-pooler connection using username `compass_link_checker.<project-ref>`.

For local use, set `COMPASS_LINK_CHECK_DB_URL` in an ignored `.env` and run:

```sh
.venv/bin/python scripts/check_links.py --output /tmp/source-link-report.json
```

Use `--dry-run` to avoid writes or `--force` to check all eligible sources. Missing configuration/database failures stop the run. The CSV is reference/import material, not the live source; coordinate `load_supabase.py` imports so they do not overwrite teammates' online metadata edits.

Validated on 2026-10-07: 57 reachable sources saved with the restricted account; forbidden writes and user-data access denied; 77 tests passed, 1 skipped.
