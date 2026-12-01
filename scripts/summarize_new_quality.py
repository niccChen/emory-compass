# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Summarize frozen new-quality runs after explicit catalog-based review."""
import hashlib
import argparse
import json
import re
import statistics
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extra-version', action='append', default=[])
    parser.add_argument('--output', default='metrics.json')
    args = parser.parse_args()
    root = Path('evaluation/quality-new-2026-10-28')
    suite_bytes = (root/'suite.json').read_bytes()
    suite = json.loads(suite_bytes)
    freeze = json.loads((root/'freeze.json').read_text())
    assert hashlib.sha256(suite_bytes).hexdigest() == freeze['suite.json']
    assert hashlib.sha256((root/'catalog.json').read_bytes()).hexdigest() == freeze['catalog.json']
    reviews = json.loads((root/'review.json').read_text())
    for version in args.extra_version:
        reviews[version] = json.loads((root/f'{version}-review.json').read_text())['cases']
    metrics = {}
    for version in ['before','after',*args.extra_version]:
        run = json.loads(Path(f'evaluation/runs/new-quality-2026-10-28-{version}-live/results.json').read_text())
        assert run['suite_sha256'] == freeze['suite.json']
        assert run['catalog_sha256'] == freeze['catalog.json']
        assert [r['id'] for r in run['cases']] == [c['id'] for c in suite['cases']]
        rows = []
        for case, row in zip(suite['cases'],run['cases']):
            response = row.get('response',{})
            review = reviews[version][case['id']]
            assert isinstance(review['task_correct'],bool) and isinstance(review['unsupported_assertion'],bool)
            assert review['notes']
            ids = [r['record']['id'] for r in response.get('results',[])]
            allowed = {(f"{s['record_id']} {s['source']}",s['source_url']) for s in response.get('evidence',[])}
            pairs = re.findall(r'\[([^\]]+)\]\((https?://[^\s)]+)\)',response.get('answer',''))
            rows.append({'id':case['id'],'seconds':row['seconds'],'calls':len(row['calls']),
                'task_correct':review['task_correct'],'unsupported_assertion':review['unsupported_assertion'],
                'target_hit':bool(set(case['target_ids']) & set(ids[:5])) if case['target_ids'] else None,
                'emitted_source_pairs':len(pairs),'exact_source_pairs':sum(p in allowed for p in pairs),
                'model_call_errors':sum('error_type' in c for c in row['calls']),
                'request_error':row.get('error_type'),
                'fallback':any('fallback' in w.lower() for w in response.get('warnings',[]))
                    or any(t.get('stage') == 'synthesise' and t.get('mode') == 'catalog_evidence'
                           for t in response.get('trace',[])),
                'notes':review['notes']})
        latencies = [r['seconds'] for r in rows]
        with_targets = [r for r in rows if r['target_hit'] is not None]
        metrics[version] = {'cases':len(rows),'task_correct':sum(r['task_correct'] for r in rows),
            'unsupported_answers':sum(r['unsupported_assertion'] for r in rows),
            'target_hits':sum(r['target_hit'] for r in with_targets),'target_cases':len(with_targets),
            'total_seconds':round(sum(latencies),3),'mean_seconds':round(statistics.mean(latencies),3),
            'median_seconds':round(statistics.median(latencies),3),
            'model_calls':sum(r['calls'] for r in rows),
            'model_call_errors':sum(r['model_call_errors'] for r in rows),
            'request_errors':sum(bool(r['request_error']) for r in rows),
            'fallback_answers':sum(r['fallback'] for r in rows),
            'source_pairs':sum(r['emitted_source_pairs'] for r in rows),
            'exact_source_pairs':sum(r['exact_source_pairs'] for r in rows),'rows':rows}
    (root/args.output).write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n')
    for version,values in metrics.items():
        print(version,json.dumps({k:v for k,v in values.items() if k!='rows'},ensure_ascii=False))


if __name__ == '__main__':
    main()
