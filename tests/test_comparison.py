# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import pytest

from app.agent.pipeline import run_search
from app.agent.retrieval import mentioned_faculty
from app.models import SearchRequest


def search(query, catalog, runtime, config, **kwargs):
    return run_search(SearchRequest(query=query, **kwargs), catalog, runtime, config)


def test_named_pair_with_middle_initial_and_comparison(catalog, runtime, config):
    first = search("Find Eugene Agichtein and Jinho D. Choi", catalog, runtime, config)
    ids = [r.record.id for r in first.results]
    assert ids == ["faculty-eugene-agichtein", "faculty-jinho-choi"]
    compared = search("Compare selected", catalog, runtime, config, session_id=first.session_id,
                      action="compare", selected_record_ids=ids[::-1], top_k=1)
    assert compared.comparison.record_ids == ids[::-1]
    assert len(compared.results) == 2
    assert all([v.record_id for v in row.values] == ids[::-1] for row in compared.comparison.rows)
    assert {s.record_id for s in compared.evidence} == set(ids)


@pytest.mark.parametrize("query", ["Find professors who deal with artificial intelligence", "Find professors studying cell wall"])
def test_topic_words_are_not_names(query, catalog):
    assert mentioned_faculty(query, catalog.list_all()) == []


def test_compare_requires_real_session_and_valid_selection(catalog, runtime, config):
    with pytest.raises(ValueError, match="expired"):
        search("Compare selected", catalog, runtime, config, action="compare", selected_record_ids=["a", "b"])
    first = search("Find CS professors", catalog, runtime, config)
    with pytest.raises(ValueError, match="current search"):
        search("Compare selected", catalog, runtime, config, action="compare", session_id=first.session_id,
               selected_record_ids=[first.results[0].record.id, "foreign"])


def test_comparison_followup_keeps_selected_pair(catalog, runtime, config):
    first = search("Find CS professors", catalog, runtime, config)
    ids = [r.record.id for r in first.results[-2:]]
    search("Compare selected", catalog, runtime, config, action="compare", session_id=first.session_id,
           selected_record_ids=ids)
    followup = search("Compare those for NLP", catalog, runtime, config, session_id=first.session_id)
    assert followup.comparison.record_ids == ids


def test_direct_named_comparison_and_similar_excludes_reference(catalog, runtime, config):
    first = search("Compare Eugene Agichtein and Jinho Choi", catalog, runtime, config)
    assert first.comparison is not None and len(first.results) == 2
    reference = first.results[0].record.id
    similar = search("Find similar professors", catalog, runtime, config, action="similar",
                     session_id=first.session_id, selected_record_ids=[reference])
    assert reference not in {r.record.id for r in similar.results}


def test_excluded_name_is_not_forced_into_results(catalog, runtime, config):
    result = search("Find NLP professors excluding Eugene Agichtein", catalog, runtime, config)
    assert "faculty-eugene-agichtein" not in {r.record.id for r in result.results}
