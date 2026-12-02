# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Offline tests. Run directly without loading the agent's heavyweight test fixtures."""
import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

spec = importlib.util.spec_from_file_location('build_events', Path(__file__).resolve().parents[1] / 'scripts/build_events.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SOURCE = {'Source ID': 'CPD-01', 'Source name': 'CPD Events', 'Category': 'Career events', 'Official URL': 'https://cpd.emory.edu/events/'}
URL = 'https://cpd.emory.edu/events/2026/10/07/example/'
HTML = '''<div id="event-123" class="type-event"><h1 class="entry-title">Example talk</h1>
<div class="primary-entry-content"><div class="entry-content"><p>Meet the team.</p></div></div>
<div class="entry-meta-item"><span class="screen-reader-text">Location:</span>Room 10</div>
<div class="calendar-links"><a href="https://www.google.com/calendar/event?dates=20261007T200000Z/20261007T210000Z">Calendar</a></div>
<div id="rsvp-cta"><a class="rsvp-button" href="https://emory.joinhandshake.com/events/123">Attend</a></div></div>'''
NOW = datetime(2026, 10, 7, 12, tzinfo=timezone.utc)

class EventsTests(unittest.TestCase):
    def event(self):
        return m.parse_cpd(HTML, URL)

    def test_cpd_explicit_utc_and_evidence(self):
        event = self.event()
        self.assertEqual(event['event_end'], '2026-10-07T21:00:00+00:00')
        self.assertEqual(event['source_excerpt'], 'Meet the team.')
        self.assertEqual(event['location'], 'Room 10')
        self.assertIn('joinhandshake', event['registration_url'])
        result = m.candidate(event, SOURCE, [], NOW)
        self.assertEqual(result['status'], 'new')
        self.assertIsNone(result['record']['last_verified_at'])
        self.assertFalse(result['published'])

    def test_existing_identity_and_verification_are_preserved(self):
        old = m.candidate(self.event(), SOURCE, [], NOW)['record']
        old.update(id='existing-event', last_verified_at='2026-10-01', event_start='2026-10-07T16:00:00-04:00')
        result = m.candidate(self.event(), SOURCE, [old], NOW)
        self.assertEqual(result['status'], 'unchanged')
        self.assertEqual(result['record']['id'], 'existing-event')
        self.assertEqual(result['record']['last_verified_at'], '2026-10-01')
        updated = dict(self.event(), location='Room 20')
        result = m.candidate(updated, SOURCE, [old], NOW)
        self.assertEqual(result['status'], 'changed')
        self.assertEqual(result['changes']['location']['before'], 'Room 10')
        self.assertEqual(old['location'], 'Room 10')

    def test_missing_reversed_and_expired_times(self):
        for end in (None, '2026-10-07T19:00:00+00:00', '2026-10-07T21:00:00'):
            self.assertEqual(m.candidate(dict(self.event(), event_end=end), SOURCE, [], NOW)['status'], 'needs_information')
        at_end = datetime(2026, 10, 7, 21, tzinfo=timezone.utc)
        self.assertEqual(m.candidate(self.event(), SOURCE, [], at_end)['status'], 'expired')

    def test_stable_id_when_title_changes(self):
        self.assertEqual(self.event()['id'], m.parse_cpd(HTML.replace('Example talk', 'New title'), URL)['id'])

    def test_discovery_stays_on_source_and_deduplicates(self):
        html = f'<a href="{URL}">A</a><a href="{URL}#x">B</a><a href="https://evil.test/events/2026/10/07/x/">C</a><a href="https://emory.joinhandshake.com/events/123">D</a>'
        self.assertEqual(m.cpd_links(html, SOURCE['Official URL']), [URL])
        self.assertFalse(m.allowed('https://cpd.emory.edu.evil.test/a', 'cpd.emory.edu'))

    def test_fetch_failure_is_reported_without_mutation(self):
        existing = [{'id': 'keep'}]
        def fail(url):
            raise OSError('offline')
        report = m.run([SOURCE], existing, loader=fail, now=NOW)
        self.assertTrue(report['sources'][0]['errors'])
        self.assertEqual(existing, [{'id': 'keep'}])

    def test_limit_and_no_handshake_fetch(self):
        visited = []
        def loader(url):
            visited.append(url)
            return f'<a href="{URL}">A</a><a href="{URL.replace("example", "second")}">B</a>' if url == SOURCE['Official URL'] else HTML
        report = m.run([SOURCE], [], limit=1, loader=loader, now=NOW)
        self.assertEqual(len(report['candidates']), 1)
        self.assertTrue(report['sources'][0]['truncated'])
        self.assertEqual(visited, [SOURCE['Official URL'], URL])

    def test_academic_incomplete_dates_are_leads_not_records(self):
        html = '<main><div class="section"><h2>2026-2027 Series</h2><div class="wysiwyg"><p>October 19 Speaker. Title TBD</p></div></div></main>'
        leads = m.parse_academic(html, 'https://datascience.emory.edu/news/events.html')
        self.assertEqual(len(leads), 1)
        self.assertNotIn('event_end', leads[0])
        self.assertEqual(leads[0]['section'], '2026-2027 Series')

class AcademicTests(unittest.TestCase):
    URL = 'https://college.emory.edu/undergraduate-research/summer-programs/summer-symp.html'
    HTML = """<main><h1>Summer 2026 Symposium</h1>
    <p><strong>Opening Reception:</strong></p><p>Wednesday, July 29, 2026, 5 – 7pm<br>Cannon Chapel<br>Atlanta, GA</p>
    <p><strong>Symposium:</strong></p><p>Thursday, July 30, 2026, 10 am – 3 pm<br>Student Center<br>Atlanta, GA</p></main>"""
    SOURCE = {'Source ID': 'URP-01', 'Source name': 'Symposia', 'Category': 'Academic events',
              'Official URL': 'https://college.emory.edu/undergraduate-research/research-support/symposia.html'}

    def test_two_events_on_one_page_and_expiry(self):
        events = m.parse_symposium(self.HTML, self.URL)
        self.assertEqual(len(events), 2)
        self.assertNotEqual(events[0]['id'], events[1]['id'])
        self.assertEqual(events[0]['event_start'], '2026-07-29T17:00:00-04:00')
        self.assertEqual(events[1]['event_end'], '2026-07-30T15:00:00-04:00')
        old = m.candidate(events[0], self.SOURCE, [], NOW)['record']
        second = m.candidate(events[1], self.SOURCE, [old], NOW)
        self.assertEqual(second['record']['id'], events[1]['id'])
        self.assertEqual(second['status'], 'expired')

    def test_no_invented_end_time_or_year(self):
        self.assertEqual(m.parse_symposium(self.HTML.replace('2026,', '').replace(' – 7pm', '').replace(' – 3 pm', ''), self.URL), [])

    def test_detail_discovery_and_fetch(self):
        landing = f'<main><a href="{self.URL}">Next symposium</a><a href="https://evil.test/symp.html">Bad</a><a href="https://college.emory.edu/unrelated.html">Other</a></main>'
        calls = []
        def loader(url):
            calls.append(url)
            return landing if url == self.SOURCE['Official URL'] else self.HTML
        report = m.run([self.SOURCE], [], loader=loader, now=NOW)
        self.assertEqual(len(report['candidates']), 2)
        self.assertEqual(calls, [self.SOURCE['Official URL'], self.URL])
        self.assertTrue(report['candidates'][0]['review_notes'])
        self.assertFalse(report['candidates'][0]['published'])

    def test_inline_datablitz_date_and_dynamic_calendar(self):
        leads = m.parse_academic('<main><p>DataBlitz 2026 is April 24.</p></main>', 'https://datascience.emory.edu/news/DataBlitz.html')
        self.assertEqual(len(leads), 1)
        source = dict(self.SOURCE, **{'Source ID': 'DDS-10', 'Official URL': 'https://datascience.emory.edu/news/events.html'})
        report = m.run([source], [], loader=lambda url: '<main></main><script>$Trumba.addSpud({})</script>', now=NOW)
        self.assertTrue(report['sources'][0]['pages'][0]['dynamic_calendar'])
        self.assertTrue(report['sources'][0]['errors'])
        self.assertEqual(report['candidates'], [])

if __name__ == '__main__':
    unittest.main()
