# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.main import app, get_catalog
from app.settings import get_settings
from app.agent.pipeline import _sessions


def test_restore_rehydrates_only_current_public_catalog_and_keeps_order(catalog, config):
    app.dependency_overrides[get_catalog] = lambda: catalog
    app.dependency_overrides[get_settings] = lambda: config
    try:
        with TestClient(app) as client:
            response = client.post('/api/search/restore', json={
                'record_ids': ['faculty-jinho-choi', 'fake-private-record', 'faculty-eugene-agichtein', 'faculty-jinho-choi'],
                'compared_ids': ['faculty-eugene-agichtein', 'fake-private-record', 'faculty-jinho-choi'],
                'last_query': 'Find professors',
            })
            assert response.status_code == 200
            data = response.json()
            assert data['record_ids'] == ['faculty-jinho-choi', 'faculty-eugene-agichtein']
            assert data['unavailable_ids'] == ['fake-private-record']
            state = _sessions[data['session_id']]
            assert [r.record.id for r in state['ranked']] == data['record_ids']
            assert state['active_compared_ids'] == ['faculty-eugene-agichtein', 'faculty-jinho-choi']
            assert state['ranked'][0].record == catalog.get_many(['faculty-jinho-choi'])[0]
            assert client.post('/api/search/restore', json={'record_ids': ['x'] * 21}).status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_restore_recreates_ambiguity_without_model_calls(catalog, config):
    app.dependency_overrides[get_catalog] = lambda: catalog
    app.dependency_overrides[get_settings] = lambda: config
    try:
        with TestClient(app) as client:
            response = client.post('/api/search/restore', json={'clarification_query': 'Compare Eugene Agichtein and Liu'})
            assert response.status_code == 200
            state = _sessions[response.json()['session_id']]
            assert state['pending_names']['resolutions'][-1].status == 'ambiguous'
    finally:
        app.dependency_overrides.clear()


def test_reviewed_events_have_future_times_and_sources(catalog):
    from app.services.lifecycle import get_lifecycle_status
    reviewed = [r for r in catalog.list_all() if str(r.last_verified_at) == '2026-10-27' and r.record_type.endswith('_event')]
    assert len(reviewed) == 4
    now = datetime(2026, 10, 27, 16, tzinfo=ZoneInfo('America/New_York'))
    for record in reviewed:
        assert record.event_start > now
        assert record.event_end > record.event_start
        assert get_lifecycle_status(record, now) == 'active'
        assert str(record.source_url).startswith('https://')
