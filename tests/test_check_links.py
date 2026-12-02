# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import importlib.util
import io
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError

spec = importlib.util.spec_from_file_location('check_links', Path(__file__).resolve().parents[1] / 'scripts/check_links.py')
links = importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)
NOW = datetime(2026, 10, 7, tzinfo=timezone.utc)


def row(interval=7, url='https://example.edu/events'):
    return {'Source ID': 'E-1', 'Source name': 'Events', 'Official URL': url,
            'Suggested re-check interval (days)': str(interval)}


def healthy(url):
    return {'status': 'reachable', 'http_status': 200, 'final_url': url}


def test_initial_check_and_interval_boundary():
    report, state = links.check_sources([row()], {}, NOW, healthy)
    assert report['checked_count'] == 1
    for elapsed, expected in [(6, 0), (7, 1)]:
        report, _ = links.check_sources([row()], state, NOW + timedelta(days=elapsed), healthy)
        assert report['checked_count'] == expected
    assert links.check_sources([row(30)], state, NOW + timedelta(days=7), healthy)[0]['checked_count'] == 0


def test_changed_url_and_force_recheck():
    _, state = links.check_sources([row()], {}, NOW, healthy)
    assert links.check_sources([row(url='https://example.edu/new')], state, NOW, healthy)[0]['checked_count'] == 1
    assert links.check_sources([row()], state, NOW, healthy, force=True)[0]['checked_count'] == 1


def test_failure_retry_and_recovery_do_not_change_verification():
    source = {**row(), 'Last checked': '2026/10/1'}
    _, state = links.check_sources([source], {}, NOW, lambda u: {'status': 'needs_review'})
    report, state = links.check_sources([source], state, NOW + timedelta(days=1), healthy)
    assert report['checked_count'] == 1
    assert state['E-1']['status'] == 'reachable'
    assert source['Last checked'] == '2026/10/1'
    assert 'last_verified_at' not in state['E-1']


def test_http_errors_are_not_all_dead_links(monkeypatch):
    class Opener:
        def open(self, request, timeout):
            raise error
    monkeypatch.setattr(links, 'build_opener', lambda *a: Opener())
    for code, expected in [(404, 'broken'), (410, 'broken'), (403, 'needs_review'), (429, 'needs_review'), (503, 'needs_review')]:
        error = HTTPError('https://example.edu', code, 'test', {}, io.BytesIO())
        assert links.probe('https://example.edu')['status'] == expected
    error = URLError('timeout')
    assert links.probe('https://example.edu')['status'] == 'needs_review'


def test_external_redirect_requires_review():
    import pytest
    from urllib.request import Request
    with pytest.raises(ValueError, match='Redirect'):
        links.ReviewRedirect().redirect_request(Request('https://example.edu'), None, 302, '', {}, 'https://other.edu/login')


class FakeConnection:
    def __init__(self, rows=()):
        self.rows = rows
        self.calls = []
        self.rowcount = 1

    def cursor(self, **kwargs):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def execute(self, sql, params=None):
        self.calls.append((sql, params))

    def fetchall(self):
        return self.rows


def test_database_state_drives_schedule_and_url_changes():
    conn = FakeConnection([{'id': 'E-1', 'name': 'Events', 'url': 'https://example.edu/events',
        'recheck_interval_days': 7, 'last_link_checked_at': NOW,
        'link_checked_url': 'https://example.edu/events', 'link_status': 'reachable',
        'link_http_status': 200, 'link_final_url': None, 'link_error': None}])
    rows, previous = links.read_sources(conn)
    assert links.check_sources(rows, previous, NOW, healthy)[0]['checked_count'] == 0
    conn.rows[0]['url'] = 'https://example.edu/new'
    rows, previous = links.read_sources(conn)
    assert links.check_sources(rows, previous, NOW, healthy)[0]['checked_count'] == 1


def test_database_writes_only_link_fields_for_checked_sources():
    report, _ = links.check_sources([row()], {}, NOW, healthy)
    conn = FakeConnection()
    assert links.save_results(conn, report) == 1
    sql, params = conn.calls[0]
    assignments = sql.split('set', 1)[1].split('where', 1)[0]
    fields = {part.split('=')[0].strip() for part in assignments.split(',')}
    assert fields == {'last_link_checked_at', 'link_checked_url', 'link_status',
                      'link_http_status', 'link_final_url', 'link_error'}
    assert 'id=%s and url=%s' in sql
    assert 'last_link_checked_at < %s' in sql
    report['sources'][0]['checked_this_run'] = False
    assert links.save_results(conn, report) == 0
    assert len(conn.calls) == 1
