# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Contracts spanning the local context fixes and incoming UI agent features."""
import pytest

from app.agent.pipeline import run_search
from app.models import SearchRequest


@pytest.mark.parametrize("query,positions", [
    ("Compare the first and third results.", [0, 2]),
    ("Compare the second and third results.", [1, 2]),
    ("Compare the first three results.", [0, 1, 2]),
])
def test_positional_comparison_populates_ui_table(catalog, runtime, config, query, positions):
    first = run_search(SearchRequest(query="Find CS professors", top_k=3), catalog, runtime, config)
    assert len(first.results) == 3
    response = run_search(SearchRequest(query=query, session_id=first.session_id, top_k=3),
                          catalog, runtime, config)
    expected = [first.results[i].record.id for i in positions]
    assert [r.record.id for r in response.results] == expected
    assert response.comparison.record_ids == expected
    assert "Difference in the supplied descriptions" in response.answer
    for i in positions:
        assert first.results[i].record.title in response.answer
        assert str(first.results[i].record.source_url) in response.answer


def test_lab_navigation_after_ui_selection_keeps_selected_subjects(catalog, runtime, config):
    first = run_search(SearchRequest(query="Find CS professors", top_k=3), catalog, runtime, config)
    selected = [r.record.id for r in first.results[1:]]
    compared = run_search(SearchRequest(query="Compare selected", session_id=first.session_id,
                                       action="compare", selected_record_ids=selected), catalog, runtime, config)
    response = run_search(SearchRequest(query="Which of those has a lab website?", session_id=compared.session_id),
                          catalog, runtime, config)
    assert [r.record.id for r in response.results] == selected
    assert response.trace[1].mode == "working_set"
    for r in response.results:
        assert r.record.title in response.answer
        if r.record.lab_url:
            assert str(r.record.lab_url) in response.answer
        else:
            assert "no lab website URL is available" in response.answer
