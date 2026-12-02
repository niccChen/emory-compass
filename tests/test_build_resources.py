# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Focused offline resource ingestion tests, no agent runtime required."""
import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import build_resources as m

SOURCE = {'Source ID': 'DDS-13', 'Source name': 'Careers in Data Science and AI',
          'Category': 'Career resource', 'Official URL': 'https://datascience.emory.edu/undergraduate/career-pathways/index.html'}
HTML = '''<div id="main-column"><h1>Careers</h1><p>Students can explore data science career pathways and prepare their skills.</p>
<p>Specific programs have their own eligibility rules.</p><a href="build-your-skills.html">Build skills</a>
<a href="https://emory.joinhandshake.com/">Handshake</a><nav><p>Navigation should not become evidence or affect change detection.</p></nav></div>'''
NOW = datetime(2026,10,7,tzinfo=timezone.utc)

class ResourceTests(unittest.TestCase):
    def report(self, html=HTML, existing=None):
        return m.run([SOURCE], existing or [], loader=lambda url: html, now=NOW)

    def test_evidence_and_no_fake_dates(self):
        item = self.report()['candidates'][0]
        r = item['record']
        self.assertEqual(item['status'], 'new')
        self.assertFalse(item['published'])
        self.assertIsNone(r['last_verified_at'])
        self.assertIsNone(r['event_end'])
        self.assertEqual(r['summary'], r['source_excerpt'])
        self.assertNotIn('Navigation', item['evidence']['content_text'])
        self.assertTrue(item['evidence']['related_links'][0]['url'].endswith('/build-your-skills.html'))

    def test_change_detection_and_preserved_verification(self):
        old = self.report()['candidates'][0]['record']
        old.update(id='legacy-id', last_verified_at='2026-09-01', tags=['reviewed'])
        item = self.report(existing=[old])['candidates'][0]
        self.assertEqual(item['status'], 'unchanged')
        self.assertEqual(item['record']['id'], 'legacy-id')
        self.assertEqual(item['record']['last_verified_at'], '2026-09-01')
        changed = self.report(HTML.replace('own eligibility', 'new eligibility'), [old])['candidates'][0]
        self.assertEqual(changed['status'], 'changed')
        self.assertIn('source_passages', changed['changes'])
        self.assertIn('own eligibility', old['source_passages'][0])
        self.assertEqual(self.report(HTML.replace('Navigation should', 'New menu should'), [old])['candidates'][0]['status'], 'unchanged')

    def test_failures_and_ambiguous_identity(self):
        self.assertTrue(self.report('<html>Login required</html>')['sources'][0]['errors'])
        old = self.report()['candidates'][0]['record']
        item = self.report(existing=[old, dict(old,id='duplicate')])['candidates'][0]
        self.assertEqual(item['status'], 'needs_information')
        report = m.run([SOURCE], [old], loader=lambda url: (_ for _ in ()).throw(OSError('offline')), now=NOW)
        self.assertTrue(report['sources'][0]['errors'])
        self.assertEqual(report['candidates'], [])

    def test_only_registry_url_is_fetched(self):
        calls=[]
        def loader(url):
            calls.append(url)
            return HTML
        m.run([SOURCE], [], loader=loader, now=NOW)
        self.assertEqual(calls,[SOURCE['Official URL']])

    def test_other_source_layouts(self):
        for sid,html in [('DDS-14','<main><div class="main-content">'),('CPD-02','<div id="content"><div class="entry-content">')]:
            r,e=m.parse_resource(html+'<h2>Resources</h2><p>Official guidance for students using career services at Emory University.</p></div>',dict(SOURCE,**{'Source ID':sid}))
            self.assertEqual(r['record_type'],'career_resource')
            self.assertEqual(e['page_heading'],'Resources')

if __name__ == '__main__': unittest.main()
