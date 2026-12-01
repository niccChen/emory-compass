# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Fetch registered event pages into a review-only JSON report. Never writes the catalog or DB."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
EVENT_PATH = re.compile(r'^/events/\d{4}/\d{2}/\d{2}/[^/]+/$')
MONTH = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}\b', re.I)
CATEGORIES = {'Academic events': 'academic_event', 'Career events': 'career_event'}


def text(node):
    return ' '.join(node.get_text(' ', strip=True).split()) if node else ''


def canonical(url):
    p = urlsplit(url)
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip('/') + '/', p.query, ''))


def allowed(url, host):
    p = urlsplit(url)
    return p.scheme == 'https' and p.hostname == host and not p.username and not p.password and p.port in (None, 443)


class ScopedRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl, urlsplit(req.full_url).hostname):
            raise ValueError('Redirect left registered source host')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if not allowed(url, urlsplit(url).hostname):
        raise ValueError('Only public HTTPS source URLs are supported')
    request = Request(url, headers={'User-Agent': 'EmoryCompass/0.1 (public event review)'})
    with build_opener(ScopedRedirect()).open(request, timeout=25) as response:
        if 'html' not in response.headers.get('Content-Type', ''):
            raise ValueError('Expected HTML')
        data = response.read(4_000_001)
        if len(data) > 4_000_000:
            raise ValueError('Page exceeds 4 MB limit')
        return data.decode('utf-8', errors='replace')


def registry(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return [r for r in csv.DictReader(stream) if r['Category'] in CATEGORIES]


def cpd_links(html, base):
    soup = BeautifulSoup(html, 'html.parser')
    links = []
    for a in soup.select('a[href]'):
        url = urljoin(base, a['href'])
        if allowed(url, urlsplit(base).hostname) and EVENT_PATH.fullmatch(urlsplit(url).path):
            url = canonical(url)
            if url not in links:
                links.append(url)
    return links


def parse_cpd(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    title = text(soup.select_one('h1.entry-title'))
    paragraphs = [text(p) for p in soup.select('.primary-entry-content .entry-content p') if text(p)]
    if not title or not paragraphs:
        raise ValueError('Missing title or description; page structure may have changed')
    # Calendar export on the official detail page contains explicit UTC start AND end.
    start = end = None
    for a in soup.select('.calendar-links a[href]'):
        p = urlsplit(a['href'])
        if p.hostname != 'www.google.com' or p.path != '/calendar/event':
            continue
        dates = parse_qs(p.query).get('dates', [''])[0]
        if re.fullmatch(r'\d{8}T\d{6}Z/\d{8}T\d{6}Z', dates):
            start, end = [datetime.strptime(v, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).isoformat() for v in dates.split('/')]
            break
    location = None
    for item in soup.select('.entry-meta-item'):
        label = text(item.select_one('.screen-reader-text'))
        if label == 'Location:':
            location = text(item)[len(label):].strip()
    registration = soup.select_one('#rsvp-cta a.rsvp-button[href]')
    link = urljoin(url, registration['href']) if registration else None
    if link and urlsplit(link).scheme not in ('https', 'http'):
        link = None
    event = soup.select_one('[id^="event-"][class~="type-event"]')
    key = event.get('id') if event else canonical(url)
    return {'id': 'career-event-cpd-' + hashlib.sha256(key.encode()).hexdigest()[:16],
            'title': title, 'summary': ' '.join(paragraphs), 'source_excerpt': paragraphs[0],
            'source_url': canonical(url), 'event_start': start, 'event_end': end,
            'location': location, 'registration_url': link}


# Only follow known event routes directly linked by the registered official pages.
ACADEMIC_ROUTES = {
    'DDS-10': re.compile(r'^/news/calendar\.html$'),
    'DDS-11': re.compile(r'^/news/(?:DataFest|DataBlitz)\.html$'),
    'URP-01': re.compile(r'^/undergraduate-research/(?:summer-programs|research-support)/[^/]*symp[^/]*\.html$'),
}


def academic_links(html, base, sid):
    soup = BeautifulSoup(html, 'html.parser')
    main = soup.select_one('main')
    if main is None:
        return []
    links = []
    for a in main.select('a[href]'):
        url = urljoin(base, a['href'])
        p = urlsplit(url)
        if allowed(url, urlsplit(base).hostname) and ACADEMIC_ROUTES[sid].fullmatch(p.path):
            url = urlunsplit((p.scheme, p.netloc, p.path, '', ''))
            if url != base and url not in links:
                links.append(url)
    return links


def parse_symposium(html, url):
    """Read the two explicitly dated blocks, not individual presentation rows."""
    from zoneinfo import ZoneInfo
    soup = BeautifulSoup(html, 'html.parser')
    main = soup.select_one('main')
    if main is None:
        return []
    title = text(main.select_one('h1'))
    events = []
    # This campus adapter interprets the advertised Atlanta venue time in Eastern
    # time. Preserve that interpretation in the review envelope for confirmation.
    pattern = re.compile(r'([A-Za-z]+ \d{1,2}, \d{4}),\s*(\d{1,2}(?::\d{2})?)\s*(am|pm)?\s*[–—-]\s*(\d{1,2}(?::\d{2})?)\s*(am|pm)', re.I)
    for label in main.find_all('p'):
        name = text(label).rstrip(':')
        if name not in ('Opening Reception', 'Symposium'):
            continue
        block = label.find_next_sibling('p')
        if block is None:
            continue
        lines = [' '.join(v.split()) for v in block.get_text('\n', strip=True).splitlines() if v.strip()]
        match = pattern.search(lines[0]) if lines else None
        if not match:
            continue
        day, start, ampm, end, end_ampm = match.groups()
        def stamp(clock, period):
            fmt = '%B %d, %Y %I:%M%p' if ':' in clock else '%B %d, %Y %I%p'
            return datetime.strptime(day + ' ' + clock + period, fmt).replace(tzinfo=ZoneInfo('America/New_York')).isoformat()
        # The abbreviated 5–7pm form is only accepted if it is an increasing
        # same-period range. Ambiguous cross-noon ranges remain incomplete.
        start_at = stamp(start, ampm or end_ampm)
        end_at = stamp(end, end_ampm)
        if datetime.fromisoformat(end_at) <= datetime.fromisoformat(start_at):
            continue
        location = ' '.join(lines[1:])
        if 'Atlanta' not in location:
            continue
        year = datetime.fromisoformat(start_at).year
        identity = f'{urlsplit(url).path}|{year}|{name}'
        excerpt = text(block)
        events.append({'id': 'academic-event-urp-' + hashlib.sha256(identity.encode()).hexdigest()[:16],
                       'title': title + ' — ' + name, 'summary': excerpt,
                       'source_excerpt': excerpt, 'source_url': url,
                       'event_start': start_at, 'event_end': end_at,
                       'location': location, 'registration_url': None})
    return events


def parse_academic(html, url):
    """Extract dated text as incomplete leads; never invent year, time or event duration."""
    soup = BeautifulSoup(html, 'html.parser')
    main = soup.select_one('main')
    if main is None:
        raise ValueError('No main content found')
    leads = []
    for p in main.select('p, table tr'):
        if p.name == 'p' and p.find_parent('table'):
            continue
        excerpt = text(p)
        if MONTH.search(excerpt):
            section = p.find_parent(class_='section')
            heading = text(section.select_one('h2')) if section else ''
            leads.append({'title': excerpt, 'source_excerpt': excerpt,
                          'source_url': url, 'section': heading,
                          'issues': ['Confirm event year, timezone-aware start/end, title and location before creating a record.']})
    return list({(v['section'], v['source_excerpt']): v for v in leads}.values())


def candidate(event, source, existing, now):
    record = dict(event, record_type=CATEGORIES[source['Category']],
                  organization='Emory Career and Professional Development' if source['Source ID'] == 'CPD-01' else 'Emory University',
                  department=None, source_name=source['Source name'], tags=[], audience=[], source_passages=[])
    old_matches = [r for r in existing if r['record_type'] in CATEGORIES.values()
                   and (r['id'] == record['id'] or (canonical(r['source_url']) == canonical(record['source_url'])
                        and (source['Source ID'] == 'CPD-01' or (r.get('title') == record['title']
                             and r.get('event_start') == record['event_start']))))]
    issues = []
    old = old_matches[0] if len(old_matches) == 1 else None
    if len(old_matches) > 1:
        issues.append('Multiple existing matches; resolve identity manually')
    if old:
        record['id'] = old['id']
        for field in ('tags', 'audience', 'department', 'source_passages'):
            record[field] = old.get(field, [] if field != 'department' else None)
    record['last_verified_at'] = old.get('last_verified_at') if old else None
    try:
        start, end = [datetime.fromisoformat(record[k]) for k in ('event_start', 'event_end')]
        if start.utcoffset() is None or end.utcoffset() is None or end < start:
            raise ValueError('Invalid time range')
    except (TypeError, ValueError):
        issues.append('Missing or invalid explicit start/end times; do not guess an end time')
        end = None
    fields = ('title', 'summary', 'event_start', 'event_end', 'location', 'registration_url', 'source_excerpt')
    def comparable(k, value):
        if k in ('event_start', 'event_end') and value:
            try:
                return datetime.fromisoformat(value).astimezone(timezone.utc)
            except (ValueError, TypeError):
                return value
        return value
    changes = {k: {'before': old.get(k), 'after': record.get(k)} for k in fields
               if old and comparable(k, old.get(k)) != comparable(k, record.get(k))}
    status = 'needs_information' if issues else ('expired' if end <= now else ('new' if not old else ('changed' if changes else 'unchanged')))
    return {'status': status, 'published': False, 'source_id': source['Source ID'],
            'last_fetched_at': now.isoformat(), 'issues': issues, 'changes': changes, 'record': record}


def run(sources, existing, limit=20, loader=fetch, now=None):
    now = now or datetime.now(timezone.utc)
    report = {'generated_at': now.isoformat(), 'review_required': True, 'candidates': [], 'leads': [], 'sources': []}
    for source in sources:
        url, sid = source['Official URL'], source['Source ID']
        outcome = {'source_id': sid, 'url': url, 'last_fetched_at': None, 'errors': []}
        report['sources'].append(outcome)
        try:
            html = loader(url)
            outcome['last_fetched_at'] = now.isoformat()
            if sid == 'CPD-01':
                links = cpd_links(html, url)
                outcome.update(discovered=len(links), processed=min(len(links), limit), truncated=len(links) > limit,
                               coverage='Only detail links on the current registry landing page; no calendar pagination.')
                if not links:
                    outcome['errors'].append('No event detail links found; check page structure')
                for link in links[:limit]:
                    try:
                        if loader is fetch:
                            time.sleep(0.3)
                        report['candidates'].append(candidate(parse_cpd(loader(link), link), source, existing, now))
                    except Exception as exc:
                        outcome['errors'].append({'url': link, 'error': str(exc)})
            else:
                links = academic_links(html, url, sid)
                outcome.update(discovered=len(links), processed=min(len(links), limit),
                               truncated=len(links) > limit, pages=[], lead_count=0)
                pages = [(url, html)]
                for link in links[:limit]:
                    try:
                        if loader is fetch:
                            time.sleep(0.3)
                        pages.append((link, loader(link)))
                    except Exception as exc:
                        outcome['errors'].append({'url': link, 'error': str(exc)})
                outcome['coverage'] = 'Registered page plus one hop of allowed official event detail routes; no archives or external calendars.'
                for page_url, page_html in pages:
                    dynamic = '$Trumba.addSpud' in page_html
                    events = parse_symposium(page_html, page_url) if sid == 'URP-01' else []
                    leads = [] if events else parse_academic(page_html, page_url)
                    outcome['pages'].append({'url': page_url, 'candidate_count': len(events),
                                             'lead_count': len(leads), 'dynamic_calendar': dynamic})
                    for event in events:
                        item = candidate(event, source, existing, now)
                        item['review_notes'] = ['Timezone interpreted as America/New_York from the Atlanta venue; confirm before approval.']
                        report['candidates'].append(item)
                    report['leads'].extend(dict(v, source_id=sid, last_fetched_at=now.isoformat()) for v in leads)
                    outcome['lead_count'] += len(leads)
                    if dynamic:
                        outcome['errors'].append({'url': page_url, 'error': 'Embedded Trumba calendar requires manual review; calendar events were not extracted.'})
                if not outcome['lead_count'] and not any(p['candidate_count'] for p in outcome['pages']):
                    outcome['errors'].append('No dated events extracted; manual review required, not proof there are no events')

        except Exception as exc:
            outcome['errors'].append(str(exc))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', action='append', help='Registry source ID; repeat to select several')
    parser.add_argument('--limit', type=int, default=20, help='Max detail pages per source (1-100)')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sources = registry(ROOT / 'docs/SOURCE_REGISTRY.csv')
    if args.source:
        unknown = set(args.source) - {s['Source ID'] for s in sources}
        if unknown:
            parser.error('Unknown event source IDs: ' + ', '.join(sorted(unknown)))
        sources = [s for s in sources if s['Source ID'] in args.source]
    if not 1 <= args.limit <= 100:
        parser.error('--limit must be between 1 and 100')
    output = args.output.resolve()
    if output == (ROOT / 'backend/data/seed_catalog.json').resolve() or output.is_relative_to((ROOT / 'backend/data').resolve()):
        parser.error('Review reports must be outside backend/data to protect published inputs')
    existing = json.loads((ROOT / 'backend/data/seed_catalog.json').read_text())
    report = run(sources, existing, args.limit)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(f"Wrote {len(report['candidates'])} candidates and {len(report['leads'])} incomplete leads to {output}")
    if any(s['errors'] for s in report['sources']):
        print('Some sources need attention; inspect sources[].errors in the report.')


if __name__ == '__main__':
    main()
