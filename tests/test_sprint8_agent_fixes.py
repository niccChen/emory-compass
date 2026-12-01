# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Sprint 8 fixes for the two failure modes found in the 2026-11-09 independent evaluation."""
from datetime import date, datetime

import pytest

from app.agent.planner import ground_department_filters, widen_event_types
from app.agent.verification import strip_unsupported_advice
from app.models import EvidenceSnippet, SearchFilters, TurnPlan

# Fixed clock (the evaluation time) so these tests do not depend on today's date.
EVAL_NOW = datetime.fromisoformat("2026-11-10T10:00:00-05:00")


def plan_with(types, query):
    return TurnPlan(intent="new_search", action="retrieve_new", reason="Model picked a type", query_text=query,
                    filters=SearchFilters(record_types=types))


# 1. Event types --------------------------------------------------------------------------------

@pytest.mark.parametrize("query,picked,expected", [
    # I03: the planner chose academic events, but the master's session is stored as a career event.
    ("When and where is the master's info session for computer science and data science?",
     ["academic_event"], ["academic_event", "career_event"]),
    ("Is there a data science talk next week?", ["academic_event"], ["academic_event", "career_event"]),
    ("Any events this week?", ["career_event"], ["career_event", "academic_event"]),
    # A student who names the type keeps it, even if the model picked the other one.
    ("Any career fairs coming up?", ["academic_event"], ["career_event"]),
    ("Is there a CPD networking night?", ["academic_event", "career_event"], ["career_event"]),
    ("When is the econometrics seminar?", ["academic_event", "career_event"], ["academic_event"]),
    ("Find academic events about chemistry", ["career_event"], ["academic_event"]),
    # Non-event searches are untouched.
    ("Find NLP professors", ["faculty"], ["faculty"]),
    ("Where do I look up info sessions?", ["career_resource"], ["career_resource"]),
    ("Anything about resumes?", [], []),
    # Other types the model chose are kept alongside events.
    ("Internship info sessions and resources", ["career_resource", "academic_event"],
     ["career_resource", "academic_event", "career_event"]),
])
def test_event_types_follow_the_student_not_the_storage_label(query, picked, expected):
    assert ground_department_filters(query, plan_with(picked, query)).filters.record_types == expected


def test_both_named_types_search_both():
    assert widen_event_types("career or academic events in November", ["career_event"]) == ["career_event", "academic_event"]


@pytest.mark.parametrize("query,expected", [
    ("For the October 28 CPD resume workshop, tell me the start time and place.", ["career_event"]),
    ("Find a workshop", ["academic_event", "career_event"]),
])
def test_existing_workshop_rule_is_unchanged(query, expected):
    assert ground_department_filters(query, plan_with(["academic_event"], query)).filters.record_types == expected


def test_master_info_session_is_retrieved(catalog, runtime, config):
    from app.agent.pipeline import run_search
    from app.models import SearchRequest
    response = run_search(SearchRequest(query="When and where is the master's info session for computer science and data science?"),
                          catalog, runtime, config, now=EVAL_NOW)
    assert "career-lgs-masters-cs-data-science-economics-2026-11-17" in [r.record.id for r in response.results]


# 2. Advice under a citation ----------------------------------------------------------------------

SMBC = ("SMBC Resume Review Workshop. Invite-only virtual resume workshop from SMBC with tips relevant to the financial "
        "industry. Listed eligibility is sophomore (second-year) undergraduates; participation is confirmed by the employer.")
RESUME = ("What to Include in Your Resume. Emory guidance on resume sections and presenting education, experience and skills. "
          "By the time you reach your junior and senior year at Emory, your resume should reflect your collegiate experience.")


def test_invented_register_instruction_is_removed():  # I01
    text = ("The workshop will provide tips relevant to the financial industry and is invite-only, confirmed by the employer. "
            "Make sure to register to secure your participation.")
    assert strip_unsupported_advice(text, SMBC) == (
        "The workshop will provide tips relevant to the financial industry and is invite-only, confirmed by the employer.")


def test_general_resume_advice_is_removed():  # I10
    text = ("While specific key experiences, formats, or prioritized sections for a junior year resume are not detailed, "
            "it's important to include any internships, leadership roles, or significant projects that demonstrate your "
            "growth and capabilities.")
    assert strip_unsupported_advice(text, RESUME) == ""


def test_supported_advice_and_facts_are_kept():
    evidence = "Laney info session. Registration is required. Pathways Center, Torch & Trumpet Rooms."
    text = "The session is in the Pathways Center. Registration is required, so make sure to register."
    assert strip_unsupported_advice(text, evidence) == text
    fact = "By junior year, your resume should reflect your collegiate experience."
    assert strip_unsupported_advice(fact, RESUME) == fact  # "should" in a fact is not advice to the student


def test_chinese_facts_are_kept():
    text = "Megan Cole是生物系的教学教授。她的研究兴趣包括本科生研究经验。"
    assert strip_unsupported_advice(text, "Megan Cole Teaching Professor") == text


def test_answer_drops_advice_but_keeps_citation(config, monkeypatch):
    from app.agent import llm_tools as module
    snippet = EvidenceSnippet(record_id="career-smbc-resume-review-workshop-2026-11-18", title="SMBC Resume Review Workshop",
                              source_name="Emory CPD Events", source_url="https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/",
                              source_excerpt=SMBC, matched_fields=["summary"], relevance_score=1.0,
                              last_verified_at=date(2026, 11, 9), source="catalog_profile")
    output = module.AnswerOutput(paragraphs=[
        module.AnswerParagraph(text="The SMBC Resume Review Workshop is invite-only for sophomore undergraduates. "
                                    "Make sure to register to secure your participation.", citations=["E1"])],
        insufficiency_note="")
    config.openai_api_key = "offline-test-key"
    tool = module.LLMTools(config)
    monkeypatch.setattr(tool, "_invoke", lambda *args, **kwargs: output)
    answer = tool.answer("finance events for sophomores", plan_with(["career_event"], "x"), [snippet], [])
    assert "register" not in answer.lower()
    assert answer.startswith("The SMBC Resume Review Workshop is invite-only for sophomore undergraduates.")
    assert "](https://cpd.emory.edu/events/2026/11/18/smbc-resume-review-workshop/)" in answer


def test_answer_with_only_advice_falls_back(config, monkeypatch):
    from app.agent import llm_tools as module
    snippet = EvidenceSnippet(record_id="resource-resume-guide", title="What to Include in Your Resume",
                              source_name="Emory CPD", source_url="https://cpd.emory.edu/resources/what-to-include-in-your-resume/",
                              source_excerpt=RESUME, matched_fields=["summary"], relevance_score=1.0,
                              last_verified_at=date(2026, 11, 9))
    output = module.AnswerOutput(paragraphs=[module.AnswerParagraph(
        text="It's important to include internships and leadership roles.", citations=["E1"])], insufficiency_note="")
    config.openai_api_key = "offline-test-key"
    tool = module.LLMTools(config)
    monkeypatch.setattr(tool, "_invoke", lambda *args, **kwargs: output)
    with pytest.raises(ValueError):
        tool.answer("resume", plan_with([], "x"), [snippet], [])


# 3. "it" after an answer about one record (I04 in the 2026-11-17 re-test) ----------------------

from app.agent.planner import refers_to_single_subject


@pytest.mark.parametrize("query,expected", [
    ("Do I need to sign up for it?", True),
    ("Is that event in person?", True),
    ("Does the session cost anything?", True),
    ("Do I need to sign up for them?", False),
    ("Are both of those virtual?", False),
    ("Find workshops like it", False),
    ("Compare it with the first one", False),
    ("Any other events this week?", False),
])
def test_single_subject_follow_ups(query, expected):
    assert refers_to_single_subject(query) is expected


def test_it_means_the_record_the_previous_answer_was_about(catalog, runtime, config):
    from app.agent import pipeline
    from app.models import SearchRequest
    first = pipeline.run_search(SearchRequest(query="When and where is the master's info session for computer science and data science?"),
                                catalog, runtime, config, now=EVAL_NOW)
    session = pipeline._sessions[first.session_id]
    lgs = "career-lgs-masters-cs-data-science-economics-2026-11-17"
    # Simulate the re-test: the search kept two events but the answer was only about the master's session.
    other = next(r for r in catalog.list_all() if r.id == "academic-dds-happy-hour-court-backlog-2026-11-20")
    ranked = [r for r in first.results if r.record.id == lgs]
    from app.models import RankedRecord
    session["ranked"] = ranked + [RankedRecord(record=other, score=0.1)]
    session["answer_ids"] = [lgs]
    follow = pipeline.run_search(SearchRequest(query="Do I need to sign up for it?", session_id=first.session_id),
                                 catalog, runtime, config, now=EVAL_NOW)
    assert [r.record.id for r in follow.results] == [lgs]
    assert "Registration is required" in follow.answer or "registration" in follow.answer.lower()
    assert "Happy Hour" not in follow.answer


def test_answered_ids_are_recorded_from_citations():
    from app.agent.pipeline import answered_record_ids
    from app.models import RankedRecord
    from app.services.catalog import load_catalog
    records = load_catalog("backend/data/seed_catalog.json").list_all()[:3]
    ranked = [RankedRecord(record=r, score=1.0) for r in records]
    answer = f"Text [{records[1].id} catalog_profile](https://example.edu/x)"
    assert answered_record_ids(answer, ranked) == [records[1].id]
    assert answered_record_ids("No citations here.", ranked) == []
