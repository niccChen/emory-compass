# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import pytest

from test_openai_integration import stub_tool
from app.agent.evidence import answer_evidence, gather_evidence, simple_catalog_request
from app.agent.pipeline import run_search
from app.agent.planner import classify_turn
from app.agent.verification import enforce_source_checks
from app.models import QueryRequirement, RankedRecord, SearchRequest, VerificationResult


def test_plan_and_requirements_share_one_call_without_cross_query_leak(config, monkeypatch):
    llm, calls = stub_tool(config, monkeypatch, [{
        "intent":"new_search", "action":"retrieve_new", "reason":"Topic search", "record_types":["faculty"],
        "departments":[], "topics":["machine learning"], "upcoming_only":False,
        "search_query":"professors machine learning", "requirements":["Research in machine learning"],
    }, {"requirements":["Research in biology"]}])
    query = "I am interested in machine learning"
    llm.plan(query, [])
    assert [row.text for row in llm.decompose(query)] == ["Research in machine learning"]
    assert len(calls) == 1
    assert llm.decompose("Find Biology professors")[0].text == "Research in biology"
    assert len(calls) == 2


def test_combined_plan_retains_more_than_four_explicit_conditions(config,monkeypatch):
    requirements=["Computer Science department","machine learning","healthcare applications","privacy","undergraduate opportunities"]
    llm,calls=stub_tool(config,monkeypatch,[{
        "intent":"new_search","action":"retrieve_new","reason":"Multiple explicit conditions", "record_types":["faculty"],
        "departments":["Computer Science"],"topics":["machine learning","healthcare","privacy"],"upcoming_only":False,
        "search_query":"CS machine learning healthcare privacy undergraduate opportunities","requirements":requirements,
    }])
    query="Find CS faculty working on ML, healthcare and privacy with undergraduate opportunities"
    llm.plan(query,[])
    assert [r.text for r in llm.decompose(query)] == requirements
    assert len(calls) == 1


def test_answer_renders_exact_source_links_from_trusted_handles(config, monkeypatch, catalog):
    record = catalog.get_many(["faculty-jinho-choi"])[0]
    evidence = answer_evidence(gather_evidence("Jinho Choi", [RankedRecord(record=record,score=1)]))
    llm, calls = stub_tool(config, monkeypatch, [{"paragraphs":[
        {"text":"Jinho Choi studies conversational AI.", "citations":["E1","E1"]}
    ], "insufficiency_note":"No lab website is listed."}])
    answer = llm.answer("Find Jinho Choi", classify_turn("Find Jinho Choi",False), evidence, [])
    assert "No lab website is listed." in answer
    assert answer.count(f"[{evidence[0].citation}]({evidence[0].source_url})") == 1
    assert enforce_source_checks(answer,evidence,VerificationResult(status="supported",reason="test")).status == "supported"
    assert calls[0][1]["evidence"][0]["id"] == "E1"


@pytest.mark.parametrize("text,refs,note", [
    ("A catalog claim",["E1"],"No source links were provided."),
    ("A catalog claim. Source URLs are unavailable.",["E1"],""),
    ("目录中的信息。",["E1"],"未提供来源链接。"),
    ("Invented professor",["E999"],""), ("Uncited claim",[],""),
    ("See https://example.com/invented",["E1"],""),
    ("See [here](https://example.com)",["E1"],""),
    ("A catalog claim",["E1"],"See https://example.com"),
])
def test_unknown_handles_and_model_generated_links_are_rejected(text,refs,note,config,monkeypatch,catalog):
    evidence = gather_evidence("research",[RankedRecord(record=catalog.list_all()[0],score=1)])
    llm, _ = stub_tool(config,monkeypatch,[{"paragraphs":[{"text":text,"citations":refs}],"insufficiency_note":note}])
    with pytest.raises(ValueError):
        llm.answer("Find professors",classify_turn("Find professors",False),evidence,[])


def test_swapped_person_url_is_rejected_even_with_positive_model_judge(catalog):
    records = catalog.get_many(["faculty-jinho-choi","faculty-eugene-agichtein"])
    evidence = gather_evidence("research",[RankedRecord(record=r,score=1) for r in records])
    first = evidence[0]
    other = next(s for s in evidence if s.record_id != first.record_id)
    answer = f"Jinho Choi studies NLP [{first.citation}]({other.source_url})"
    assert enforce_source_checks(answer,evidence,VerificationResult(status="supported",reason="incorrect judge")).status == "unsupported"


@pytest.mark.parametrize("query",["Give me their lab websites.","Which of those has a lab website?","What are their lab URLs?","Where are their lab websites?"])
def test_pure_lab_navigation_never_calls_a_model(query,catalog,runtime,config):
    first = run_search(SearchRequest(query="Find Eugene Agichtein and Jinho Choi"),catalog,runtime,config)
    class NoRemote:
        def __getattr__(self,name): pytest.fail(f"Catalog navigation must not call a model: {name}")
    config.compass_llm_mode = "auto"
    response = run_search(SearchRequest(query=query,session_id=first.session_id),catalog,runtime,config,NoRemote())
    assert "https://ir.cs.emory.edu/" in response.answer and "https://emorynlp.org/" in response.answer
    assert any(t.mode.startswith("catalog_navigation") for t in response.trace)
    assert response.verification.mode == "heuristic"


@pytest.mark.parametrize("query",[
    "Give me their lab websites and tell me who guarantees funding",
    "Give me their lab websites and explain who is currently recruiting",
    "Compare their lab websites for my interest in NLP",
    "Find professors studying biology and their lab websites",
    "Give me their lab websites 并告诉我谁在招学生",
])
def test_link_fast_path_never_drops_additional_conditions(query):
    assert not simple_catalog_request(query,[],links=True)


def test_mixed_link_and_funding_request_still_uses_semantic_answer(catalog,runtime,config):
    first = run_search(SearchRequest(query="Find Eugene Agichtein and Jinho Choi"),catalog,runtime,config)
    class Model:
        called = False
        def plan(self,query,titles): return classify_turn(query,True)
        def decompose(self,query): return [QueryRequirement(label="R1",text="funding guarantees")]
        def verify_evidence_batch(self,rows): return [VerificationResult(status="unsupported",reason="Not stated") for _ in rows]
        def answer(self,query,plan,snippets,chart):
            self.called = True
            s=snippets[0]
            return f"These records do not confirm funding guarantees. [{s.citation}]({s.source_url})"
        def verify_answer(self,*args): return VerificationResult(status="supported",reason="Unknown, not a guarantee")
    config.compass_llm_mode="auto"; model=Model()
    response = run_search(SearchRequest(query="Give me their lab websites and tell me who guarantees funding",session_id=first.session_id),catalog,runtime,config,model)
    assert model.called and "do not confirm funding" in response.answer
    assert not any(t.mode == "catalog_links" for t in response.trace)


def test_event_evidence_includes_exact_times_location_and_audience(catalog):
    event=catalog.get_many(["career-event-cpd-788033e3e2cb4008"])[0]
    evidence=answer_evidence(gather_evidence("upcoming resume workshop",[RankedRecord(record=event,score=1)]))
    assert "2026-10-28 17:30 EDT" in evidence[0].source_excerpt
    assert "2026-10-28 18:30 EDT" in evidence[0].source_excerpt
    assert "undergraduate students" in evidence[0].source_excerpt and "Pathways Center" in evidence[0].source_excerpt


def test_positive_judge_cannot_approve_unsupported_expertise_rankings(catalog):
    from app.agent.verification import enforce_comparison_claims
    from app.agent.comparison import comparison_evidence
    evidence = comparison_evidence([RankedRecord(record=r,score=1) for r in catalog.get_many(["faculty-jinho-choi","faculty-eugene-agichtein"])])
    judge=VerificationResult(status="supported",reason="Overconfident judge")
    assert enforce_comparison_claims("Agichtein has broader expertise than Choi.",evidence,judge).status == "unsupported"
    assert enforce_comparison_claims("The catalog does not establish who has broader expertise.",evidence,judge).status == "supported"


def test_repeated_handle_suffix_and_gender_guess_are_not_displayed(config,monkeypatch,catalog):
    record=catalog.get_many(["faculty-jinho-choi"])[0]
    evidence=gather_evidence("research",[RankedRecord(record=record,score=1)])
    llm,_=stub_tool(config,monkeypatch,[{"paragraphs":[{"text":"Jinho Choi studies NLP. Her research includes conversational AI. E1, E2","citations":["E1","E2"]}],"insufficiency_note":""}])
    answer=llm.answer("Find Jinho Choi",classify_turn("Find Jinho Choi",False),evidence,[])
    assert "Her research" not in answer and "Jinho Choi's research" in answer
    assert " E1" not in answer and "E2" not in answer


def test_legitimate_enzyme_name_is_not_mistaken_for_a_citation(config,monkeypatch,catalog):
    evidence=gather_evidence("research",[RankedRecord(record=catalog.list_all()[0],score=1)])
    llm,_=stub_tool(config,monkeypatch,[{"paragraphs":[{"text":"The topic is enzyme E1","citations":["E1"]}],"insufficiency_note":""}])
    assert "enzyme E1" in llm.answer("enzyme E1",classify_turn("enzyme E1",False),evidence,[])
