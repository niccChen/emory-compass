# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import time

import pytest

from app.agent.names import resolve_names
from app.agent.pipeline import SESSION_TTL_SECONDS, _sessions, run_search
from app.models import SearchRequest


def search(query, catalog, runtime, config, **kwargs):
    return run_search(SearchRequest(query=query, **kwargs), catalog, runtime, config)


@pytest.mark.parametrize("name", ["Jinho D. Cho", "Jihno Choi", "Jinho Choii", "Jinho Choj", "jinho d. cho",
                                  "Jnho D. Cho", "Jnho Choi", "Jihno Cho"])
def test_typo_keeps_both_professors_and_explains_correction(name, catalog, runtime, config):
    result = search(f"Find Eugene Agichtein and {name}", catalog, runtime, config)
    assert [r.record.id for r in result.results] == ["faculty-eugene-agichtein", "faculty-jinho-choi"]
    correction = next(row for row in result.name_resolutions if row.status == "corrected")
    assert correction.matched_name == "Jinho Choi"
    assert correction.input_text == name
    assert not result.needs_clarification
    compared = search("Compare those", catalog, runtime, config, session_id=result.session_id)
    assert compared.comparison.record_ids == [r.record.id for r in result.results]


def test_multiple_typos_are_resolved_independently(catalog, runtime, config):
    result = search("Find Eugene Agichteim and Jihno Choi", catalog, runtime, config)
    assert len(result.results) == 2
    assert [r.status for r in result.name_resolutions] == ["corrected", "corrected"]


def test_ambiguous_surname_asks_then_resumes_original_pair(catalog, runtime, config):
    first = search("Find Eugene Agichtein and Wang", catalog, runtime, config)
    assert first.needs_clarification and not first.results
    row = next(row for row in first.name_resolutions if row.status == "ambiguous")
    assert {person.title for person in row.candidates} == {"Lili Wang", "Yao Wang"}
    choice = next(person for person in row.candidates if person.title == "Yao Wang")
    result = search(first.name_resolution_query, catalog, runtime, config, session_id=first.session_id,
                    name_choices={row.mention_id: choice.record_id})
    assert [r.record.title for r in result.results] == ["Eugene Agichtein", "Yao Wang"]
    assert next(row for row in result.name_resolutions if row.status == "confirmed").matched_name == "Yao Wang"
    compared = search("Compare those", catalog, runtime, config, session_id=result.session_id)
    assert compared.comparison.record_ids == [r.record.id for r in result.results]


def test_typed_full_name_resumes_comparison_and_retains_other_person(catalog, runtime, config):
    first = search("Compare Eugene Agichtein and Liu", catalog, runtime, config)
    assert first.needs_clarification
    result = search("Fang Liu", catalog, runtime, config, session_id=first.session_id)
    assert not result.needs_clarification
    assert result.comparison is not None
    assert [r.record.title for r in result.results] == ["Eugene Agichtein", "Fang Liu"]


def test_two_ambiguities_can_be_resolved_in_separate_turns(catalog, runtime, config):
    first = search("Find Liu and Wang", catalog, runtime, config)
    unresolved = [row for row in first.name_resolutions if row.status == "ambiguous"]
    assert len(unresolved) == 2
    second = search(first.name_resolution_query, catalog, runtime, config, session_id=first.session_id,
                    name_choices={unresolved[0].mention_id: unresolved[0].candidates[0].record_id})
    assert second.needs_clarification
    remaining = next(row for row in second.name_resolutions if row.status == "ambiguous")
    final = search(second.name_resolution_query, catalog, runtime, config, session_id=second.session_id,
                   name_choices={remaining.mention_id: remaining.candidates[0].record_id})
    assert not final.needs_clarification
    assert len(final.results) == 2
    assert all(row.status == "confirmed" for row in final.name_resolutions)


def test_clarification_preserves_prior_results_and_rejects_foreign_choice(catalog, runtime, config):
    previous = search("Find CS professors", catalog, runtime, config)
    first = search("Find Liu", catalog, runtime, config, session_id=previous.session_id)
    assert [r.record.id for r in _sessions[first.session_id]["ranked"]] == [r.record.id for r in previous.results]
    with pytest.raises(ValueError, match="not a candidate"):
        search(first.name_resolution_query, catalog, runtime, config, session_id=first.session_id,
               name_choices={first.name_resolutions[0].mention_id: "faculty-eugene-agichtein"})


def test_stale_clarification_cannot_inject_record(catalog, runtime, config):
    first = search("Find Liu", catalog, runtime, config)
    row = first.name_resolutions[0]
    _sessions[first.session_id]["updated_at"] = time.time() - SESSION_TTL_SECONDS - 1
    with pytest.raises(ValueError, match="expired"):
        search(first.name_resolution_query, catalog, runtime, config, session_id=first.session_id,
               name_choices={row.mention_id: row.candidates[0].record_id})


def test_clarification_does_not_load_assets_or_call_llm(catalog, config, monkeypatch):
    import app.agent.pipeline as module
    def fail(*args, **kwargs):
        pytest.fail("Identity clarification must not load an embedding model or call an LLM.")
    monkeypatch.setattr(module, "load_runtime", fail)
    monkeypatch.setattr(module, "LLMTools", fail)
    config.compass_llm_mode = "required"
    result = run_search(SearchRequest(query="Find Wang"), catalog, settings=config)
    assert result.needs_clarification


def test_near_tie_requires_confirmation_instead_of_wrong_automatic_match(catalog):
    base = catalog.list_all()[0]
    records = [base.model_copy(update={"id": "a", "title": "Jinho Choi"}),
               base.model_copy(update={"id": "b", "title": "Jinho Chow"})]
    row = resolve_names("Find Jinho Cho", records)[0].resolution
    assert row.status == "ambiguous"
    assert {p.record_id for p in row.candidates} == {"a", "b"}


@pytest.mark.parametrize("query", ["Find professors who deal with artificial intelligence", "Find professors studying cell wall", "Find career resources", "Show upcoming career events"])
def test_topic_searches_do_not_trigger_name_correction(query, catalog):
    assert resolve_names(query, catalog.list_all()) == []


def test_unknown_second_person_is_not_silently_dropped(catalog, runtime, config):
    result = search("Find Eugene Agichtein and John Nobody", catalog, runtime, config)
    assert result.needs_clarification
    assert next(row for row in result.name_resolutions if row.status == "not_found").input_text == "John Nobody"


def test_unknown_name_reply_restores_original_comparison(catalog, runtime, config):
    first = search("Compare Eugene Agichtein and John Nobody", catalog, runtime, config)
    result = search("Jinho D. Cho", catalog, runtime, config, session_id=first.session_id)
    assert result.comparison is not None
    assert [r.record.title for r in result.results] == ["Eugene Agichtein", "Jinho Choi"]


def test_two_error_near_tie_does_not_choose_a_person(catalog):
    base = catalog.list_all()[0]
    records = [base.model_copy(update={"id": "a", "title": "Jinho Choi"}),
               base.model_copy(update={"id": "b", "title": "Jinho Chow"})]
    assert resolve_names("Find Jnho Cho", records)[0].resolution.status == "ambiguous"


def test_new_search_cancels_old_clarification(catalog, runtime, config):
    first = search("Find Wang", catalog, runtime, config)
    row = first.name_resolutions[0]
    search("Find Jinho Choi", catalog, runtime, config, session_id=first.session_id)
    with pytest.raises(ValueError, match="expired"):
        search(first.name_resolution_query, catalog, runtime, config, session_id=first.session_id,
               name_choices={row.mention_id: row.candidates[0].record_id})
