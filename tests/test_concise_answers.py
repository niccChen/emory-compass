# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from datetime import datetime

from app.agent.pipeline import run_search
from app.models import SearchRequest


def test_recorded_lab_followup_returns_link_without_repeating_profile(catalog, runtime, config):
    first = run_search(SearchRequest(query='Find Eugene Agichtein'), catalog, runtime, config)
    answer = run_search(SearchRequest(query='Which lab link is recorded for him?', session_id=first.session_id), catalog, runtime, config)
    assert 'https://ir.cs.emory.edu/' in answer.answer
    assert 'Research interests:' not in answer.answer
    assert [r.record.id for r in answer.results] == ['faculty-eugene-agichtein']


def test_named_seminar_does_not_add_an_unrequested_speaker(catalog, runtime, config):
    answer = run_search(SearchRequest(query='What is the date and location of the Philippe Rigollet econometrics seminar?'),
                        catalog, runtime, config, now=datetime.fromisoformat('2026-10-29T10:00:00-04:00'))
    assert [r.record.id for r in answer.results] == ['academic-event-econometrics-philippe-rigollet-2026-11-12']
