# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Read registered career-resource pages into unpublished review candidates."""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from build_events import fetch, text, canonical

ROOT = Path(__file__).resolve().parents[1]
SELECTORS = {'DDS-13': '#main-column', 'DDS-14': 'main .main-content',
             'CPD-02': '#content .entry-content'}


def registry(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return [row for row in csv.DictReader(stream) if row['Category'] == 'Career resource']


def parse_resource(html, source):
    sid, url = source['Source ID'], source['Official URL']
    if sid not in SELECTORS:
        raise ValueError('No resource adapter for ' + sid)
    soup = BeautifulSoup(html, 'html.parser')
    content = soup.select_one(SELECTORS[sid])
    if content is None:
        raise ValueError('Resource content not found; inspect changed page structure')
    for node in content.select('script, style, nav, footer, header, aside, #main-sidebar, .sr-only'):
        node.decompose()
    heading = content.select_one('h1, h2')
    paragraphs = list(dict.fromkeys(text(p) for p in content.select('p') if len(text(p)) >= 40))
    if not heading or not paragraphs:
        raise ValueError('Missing resource heading or descriptive text')
    # An extractive introduction, not an AI claim about jobs or eligibility.
    intro = paragraphs[0]
    if len(intro) > 2000:
        raise ValueError('Introductory paragraph unexpectedly long; inspect page structure')
    links = []
    seen = set()
    for a in content.select('a[href]'):
        target = urljoin(url, a['href'])
        p = urlsplit(target)
        if p.scheme not in ('http', 'https') or not p.hostname or p.username or p.password:
            continue
        if target not in seen and text(a):
            seen.add(target)
            links.append({'title': text(a), 'url': target})
    record = {'id': 'career-resource-' + sid.lower(), 'record_type': 'career_resource',
              'title': source['Source name'], 'organization': 'Emory University',
              'department': 'Data and Decision Sciences' if sid.startswith('DDS-') else None,
              'summary': intro, 'source_excerpt': intro, 'source_name': source['Source name'],
              'source_url': url, 'tags': [], 'audience': [], 'source_passages': [],
              'event_start': None, 'event_end': None, 'location': None,
              'contact_url': None, 'registration_url': None, 'last_verified_at': None}
    return record, {'page_heading': text(heading), 'content_text': text(content), 'related_links': links}


def candidate(record, evidence, source, existing, now):
    matches = [r for r in existing if r.get('record_type') == 'career_resource'
               and (r['id'] == record['id'] or canonical(r['source_url']) == canonical(record['source_url']))]
    issues = ['Multiple existing resource matches; resolve identity manually'] if len(matches) > 1 else []
    old = matches[0] if len(matches) == 1 else None
    proposed = dict(record)
    if old:
        proposed['id'] = old['id']
        for field in ('tags', 'audience', 'last_verified_at', 'department', 'contact_url'):
            proposed[field] = old.get(field, proposed[field])
    # Compare the whole relevant content as well as the introduction. Raw HTML,
    # navigation and fetch dates must not trigger changes.
    proposed['source_passages'] = [evidence['content_text']] + [link['title'] + ': ' + link['url'] for link in evidence['related_links']]
    fields = ('title', 'summary', 'source_excerpt', 'source_passages')
    changes = {k: {'before': old.get(k), 'after': proposed[k]} for k in fields
               if old and old.get(k) != proposed[k]}
    return {'status': 'needs_information' if issues else ('new' if not old else ('changed' if changes else 'unchanged')),
            'published': False, 'source_id': source['Source ID'], 'last_fetched_at': now.isoformat(),
            'issues': issues, 'changes': changes, 'record': proposed, 'evidence': evidence,
            'review_notes': ['General career guidance, not a verified job vacancy. Confirm applicability and eligibility before publishing.']}


def run(sources, existing, loader=fetch, now=None):
    now = now or datetime.now(timezone.utc)
    report = {'generated_at': now.isoformat(), 'review_required': True, 'candidates': [], 'sources': []}
    for source in sources:
        result = {'source_id': source['Source ID'], 'url': source['Official URL'],
                  'last_fetched_at': None, 'errors': [],
                  'coverage': 'One record per registered resource page. Related links retained but not fetched; no authenticated listings.'}
        report['sources'].append(result)
        try:
            html = loader(source['Official URL'])
            result['last_fetched_at'] = now.isoformat()
            record, evidence = parse_resource(html, source)
            report['candidates'].append(candidate(record, evidence, source, existing, now))
        except Exception as exc:
            result['errors'].append(str(exc))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', action='append', help='Resource Registry ID; repeat to select several')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sources = registry(ROOT / 'docs/SOURCE_REGISTRY.csv')
    if args.source:
        unknown = set(args.source) - {s['Source ID'] for s in sources}
        if unknown:
            parser.error('Unknown career-resource IDs: ' + ', '.join(sorted(unknown)))
        sources = [s for s in sources if s['Source ID'] in args.source]
    output = args.output.resolve()
    # Reports are never published inputs and must not overwrite code or a registry.
    if output.suffix != '.json' or output.is_relative_to(ROOT):
        parser.error('Use a .json output outside the repository, e.g. /tmp/compass-resources.json')
    existing = json.loads((ROOT / 'backend/data/seed_catalog.json').read_text())
    report = run(sources, existing)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(f"Wrote {len(report['candidates'])} resource candidates to {output}")
    if any(s['errors'] for s in report['sources']):
        print('Some sources need attention; inspect sources[].errors.')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
