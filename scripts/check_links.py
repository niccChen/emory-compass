# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Check registered source availability; never change catalog verification or publication."""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]


class ReviewRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urlsplit(req.full_url), urlsplit(newurl)
        if new.scheme != 'https' or new.hostname != old.hostname or new.username or new.password or new.port not in (None, 443):
            raise ValueError('Redirect to another host or unsupported URL; review manually')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def probe(url):
    """Use a small GET: some official sites reject HEAD. Do not download page bodies."""
    try:
        parsed = urlsplit(url)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None, 443):
            raise ValueError('Expected a registered HTTPS URL')
        request = Request(url, headers={'User-Agent': 'EmoryCompass/0.1 (source link check)'})
        with build_opener(ReviewRedirect()).open(request, timeout=15) as response:
            return {'status': 'reachable', 'http_status': response.status, 'final_url': response.url}
    except HTTPError as exc:
        code = exc.code
        exc.close()
        status = 'broken' if code in (404, 410) else 'needs_review'
        return {'status': status, 'http_status': code, 'detail': str(exc)}
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        return {'status': 'needs_review', 'http_status': None, 'detail': str(exc)}


def check_sources(rows, previous, now, checker=probe, force=False):
    results, state, checked = [], {}, 0
    for row in rows:
        key, url = row['Source ID'], row['Official URL']
        interval = int(row['Suggested re-check interval (days)'])
        if interval < 1 or key in state:
            raise ValueError('Registry intervals must be positive and IDs unique')
        old = previous.get(key)
        due = True
        if old and old.get('url') == url:
            last = datetime.fromisoformat(old['last_link_checked_at'])
            if last.utcoffset() is None:
                raise ValueError('Link check timestamp must include timezone')
            # Transient failures and broken links are retried the next day.
            days = interval if old['status'] == 'reachable' else 1
            due = now >= last + timedelta(days=days)
        if force or due:
            result = {**checker(url), 'id': key, 'url': url,
                      'last_link_checked_at': now.isoformat()}
            checked += 1
        else:
            result = dict(old)
        state[key] = result
        results.append({**result, 'name': row['Source name'],
                        'interval_days': interval, 'checked_this_run': force or due})
    return {'generated_at': now.isoformat(), 'checked_count': checked,
            'sources': results}, state


def summary(report):
    problems = [r for r in report['sources'] if r['status'] != 'reachable']
    lines = ['# Source link checks', '',
             f"Checked {report['checked_count']} sources this run; {len(problems)} need attention.", '',
             'Availability only: a successful request does not verify page content.', '']
    for r in problems:
        lines.append(f"- {r['id']}: {r['status']} (HTTP {r.get('http_status') or 'unavailable'}). {r['url']}")
    return '\n'.join(lines) + '\n'


def read_sources(conn):
    from psycopg.rows import dict_row
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("""select id, name, url, recheck_interval_days,
            last_link_checked_at, link_checked_url, link_status, link_http_status,
            link_final_url, link_error from public.sources
            where layer = 'entry_point' and status <> 'retired' order by id""")
        sources = cur.fetchall()
    rows, previous = [], {}
    for source in sources:
        key = source['id']
        rows.append({'Source ID': key, 'Source name': source['name'] or key,
                     'Official URL': source['url'],
                     'Suggested re-check interval (days)': source['recheck_interval_days']})
        if source['last_link_checked_at'] and source['link_status']:
            previous[key] = {'id': key, 'url': source['link_checked_url'],
                'last_link_checked_at': source['last_link_checked_at'].isoformat(),
                'status': source['link_status'], 'http_status': source['link_http_status'],
                'final_url': source['link_final_url'], 'detail': source['link_error']}
    return rows, previous


def save_results(conn, report):
    saved = 0
    with conn.cursor() as cur:
        for result in report['sources']:
            if not result['checked_this_run']:
                continue
            # Do not attach an old result if a teammate edits the URL during the check,
            # and do not let an older concurrent run overwrite a newer result.
            cur.execute("""update public.sources set last_link_checked_at=%s,
                link_checked_url=%s, link_status=%s, link_http_status=%s,
                link_final_url=%s, link_error=%s
                where id=%s and url=%s and layer='entry_point' and status <> 'retired'
                and (last_link_checked_at is null or last_link_checked_at < %s)""",
                (result['last_link_checked_at'], result['url'], result['status'],
                 result.get('http_status'), result.get('final_url'), result.get('detail'),
                 result['id'], result['url'], result['last_link_checked_at']))
            saved += cur.rowcount
    return saved


def main():
    from dotenv import load_dotenv
    import psycopg
    load_dotenv(ROOT / '.env', override=False)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--dry-run', action='store_true', help='Read and check without saving to Supabase')
    args = parser.parse_args()
    if args.output.resolve() == ROOT or ROOT in args.output.resolve().parents:
        parser.error('Output must be outside the repository')
    db_url = os.environ.get('COMPASS_LINK_CHECK_DB_URL')
    if not db_url:
        parser.error('Set COMPASS_LINK_CHECK_DB_URL in the environment or project .env; no local fallback is used')
    try:
        with psycopg.connect(db_url, connect_timeout=15, autocommit=True) as conn:
            rows, previous = read_sources(conn)
            report, _ = check_sources(rows, previous, datetime.now(timezone.utc), force=args.force)
            report['dry_run'] = args.dry_run
            report['saved_count'] = 0
            if not args.dry_run:
                with conn.transaction():
                    report['saved_count'] = save_results(conn, report)
    except psycopg.Error:
        # Connection exceptions can contain credentials: keep them out of CI logs.
        raise SystemExit('Database operation failed. Check COMPASS_LINK_CHECK_DB_URL, permissions, network and the link-check migration.') from None
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    rendered = summary(report)
    print(rendered)
    print(f"Saved {report['saved_count']} results to Supabase (dry run: {args.dry_run}).")
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as stream:
            stream.write(rendered)


if __name__ == '__main__':
    main()
