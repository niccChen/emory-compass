# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import pytest
from fastapi.testclient import TestClient

from app.agent.pipeline import SearchSessionExpiredError, _sessions, run_search
from app.models import SearchRequest


def test_lost_auto_session_requires_restore_before_assets_or_models(catalog, config, monkeypatch):
    import app.agent.pipeline as pipeline
    def forbidden(*args, **kwargs):
        pytest.fail("Expired session must fail before loading assets or calling models")
    monkeypatch.setattr(pipeline, 'load_runtime', forbidden)
    with pytest.raises(SearchSessionExpiredError, match='expired'):
        run_search(SearchRequest(query='Where are their laboratories online?', session_id='lost-session'), catalog, settings=config)


def test_explicit_new_search_can_replace_lost_session(catalog, runtime, config):
    response = run_search(SearchRequest(query='Find Joyce Ho', session_id='lost-session', action='new_search'), catalog, runtime, config)
    assert [r.record.id for r in response.results] == ['faculty-joyce-ho']
    assert response.session_id != 'lost-session'


def test_api_restore_retries_original_compare_and_preserves_selection(catalog, runtime, config, monkeypatch):
    import app.main as main
    from app.settings import get_settings
    monkeypatch.setattr(main, 'run_search', lambda request, catalog, settings, now: run_search(request, catalog, runtime, settings, now=now))
    main.app.dependency_overrides[main.get_catalog] = lambda: catalog
    main.app.dependency_overrides[get_settings] = lambda: config
    try:
        with TestClient(main.app) as client:
            first = client.post('/api/search', json={'query': 'Find Anita Corbett and Robert Liu'}).json()
            ids = [r['record']['id'] for r in first['results']]
            _sessions.pop(first['session_id'])  # Simulated API restart/TTL cleanup.
            payload = {'query': 'Compare these two', 'action': 'compare', 'session_id': first['session_id'], 'selected_record_ids': ids}
            expired = client.post('/api/search', json=payload)
            assert expired.status_code == 409
            assert expired.json()['detail']['code'] == 'search_session_expired'
            restored = client.post('/api/search/restore', json={'record_ids': ids, 'compared_ids': ids, 'last_query': 'Find Anita Corbett and Robert Liu'})
            assert restored.status_code == 200
            payload['session_id'] = restored.json()['session_id']
            retry = client.post('/api/search', json=payload)
            assert retry.status_code == 200
            assert retry.json()['comparison']['record_ids'] == ids
            payload['selected_record_ids'] = ['faculty-joyce-ho', ids[0]]
            assert client.post('/api/search', json=payload).status_code == 400
    finally:
        main.app.dependency_overrides.clear()
