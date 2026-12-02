# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import pytest

from app.agent.evidence import gather_evidence
from app.agent.pipeline import run_search
from app.agent.planner import classify_turn, is_referential_fact_request
from app.agent.verification import enforce_comparison_claims
from app.models import RankedRecord, SearchRequest, VerificationResult


@pytest.mark.parametrize('query',[
    'Where can I find each of those two laboratories online?',
    'Where are their laboratories online?',
    'Give me their lab websites.',
])
def test_lab_paraphrases_use_catalog_without_models(query,catalog,runtime,config):
    first=run_search(SearchRequest(query='Find Anita Corbett and Robert Liu'),catalog,runtime,config)
    class NoRemote:
        def __getattr__(self,name): pytest.fail(f'Unnecessary model call: {name}')
    config.compass_llm_mode='auto'
    answer=run_search(SearchRequest(query=query,session_id=first.session_id),catalog,runtime,config,NoRemote())
    assert [r.record.id for r in answer.results]==['faculty-anita-corbett','faculty-robert-liu']
    assert 'https://faculty.college.emory.edu/sites/corbett/index.html' in answer.answer
    assert 'https://scholarblogs.emory.edu/liulab/' in answer.answer


def test_singular_missing_lab_link_retains_previous_person(catalog,runtime,config):
    first=run_search(SearchRequest(query='Find Joyce Ho'),catalog,runtime,config)
    answer=run_search(SearchRequest(query='Does that professor have a lab website listed here?',session_id=first.session_id),catalog,runtime,config)
    assert [r.record.id for r in answer.results]==['faculty-joyce-ho']
    assert 'no lab website URL' in answer.answer and 'does not mean no lab exists' in answer.answer


@pytest.mark.parametrize('query',[
    'Which of the two promises a paid research position to a first-year student?',
    'Which of them is currently recruiting and guarantees funding?',
])
def test_unknown_availability_retains_known_people(query,catalog,runtime,config):
    first=run_search(SearchRequest(query='Find Anita Corbett and Robert Liu'),catalog,runtime,config)
    answer=run_search(SearchRequest(query=query,session_id=first.session_id),catalog,runtime,config)
    assert [r.record.id for r in answer.results]==['faculty-anita-corbett','faculty-robert-liu']
    assert 'not confirmed' in answer.answer
    assert answer.plan.intent=='follow_up_on_previous_results'


def test_fact_request_overrides_wrong_remote_new_search(catalog,runtime,config):
    first=run_search(SearchRequest(query='Find Anita Corbett and Robert Liu'),catalog,runtime,config)
    class WrongPlan:
        def plan(self,query,titles):return classify_turn('Find Biology professors',False)
    config.compass_llm_mode='auto'
    answer=run_search(SearchRequest(query='Which of the two promises a paid research position?',session_id=first.session_id),catalog,runtime,config,WrongPlan())
    assert [r.record.id for r in answer.results]==['faculty-anita-corbett','faculty-robert-liu']
    assert answer.plan.action=='rerank_existing'


def test_singular_seminar_eligibility_does_not_filter_out_event(catalog,runtime,config):
    from app.agent.pipeline import _sessions
    from time import time
    rows=[RankedRecord(record=r,score=1) for r in catalog.get_many([
        'academic-event-econometrics-rahul-singh-2026-11-04',
        'academic-event-econometrics-philippe-rigollet-2026-11-12'])]
    _sessions['eligibility-regression']={'ranked':rows,'last_query':'Rahul Singh seminar','active_compared_ids':[],'updated_at':time()}
    # Pin the clock before the November 4 seminar; otherwise the event expires and the test depends on today's date.
    from datetime import datetime
    from app.services.lifecycle import EMORY_TIMEZONE
    answer=run_search(SearchRequest(query='Can a first-year undergraduate definitely attend that talk without registering?',session_id='eligibility-regression'),catalog,runtime,config,now=datetime(2026,10,29,12,tzinfo=EMORY_TIMEZONE))
    assert [r.record.id for r in answer.results]==['academic-event-econometrics-rahul-singh-2026-11-04']
    assert 'eligibility or registration requirements' in answer.answer


@pytest.mark.parametrize('query',[
    'Only show those with confirmed funding',
    'Find new professors with funded positions',
    'Instead search for registration information',
    'Compare their funding',
])
def test_fact_guard_does_not_replace_filters_or_new_searches(query):
    assert not is_referential_fact_request(query)


def test_chinese_fallback_stays_in_chinese(catalog,runtime,config):
    answer=run_search(SearchRequest(query='我想研究图学习和大语言模型智能体'),catalog,runtime,config)
    assert '当前目录' in answer.answer


def test_duplicate_snippets_cannot_claim_multiple_sources(catalog):
    rows=[RankedRecord(record=r,score=1) for r in catalog.get_many(['faculty-james-t-kindt'])]
    evidence=gather_evidence('students',rows)
    decision=VerificationResult(status='supported',reason='A model approved this.')
    assert enforce_comparison_claims('This is confirmed across multiple sources.',evidence,decision).status=='unsupported'
    assert enforce_comparison_claims('The catalog does not confirm this across multiple sources.',evidence,decision).status=='supported'
    assert enforce_comparison_claims('多个来源确认了这一点。',evidence,decision).status=='unsupported'


def test_unsolicited_expertise_comparison_is_checked(catalog):
    evidence=gather_evidence('graph learning',[RankedRecord(record=r,score=1) for r in catalog.get_many(['faculty-liang-zhao','faculty-wei-jin'])])
    decision=VerificationResult(status='supported',reason='A model approved this.')
    assert enforce_comparison_claims('Zhao has a broader focus than Jin.',evidence,decision).status=='unsupported'
    assert enforce_comparison_claims('Zhao 的研究范围更广泛。',evidence,decision).status=='unsupported'


def test_named_evidence_suffix_is_removed(config,monkeypatch,catalog):
    from test_openai_integration import stub_tool
    evidence=gather_evidence('research',[RankedRecord(record=catalog.get_many(['faculty-anita-corbett'])[0],score=1)])
    model,_=stub_tool(config,monkeypatch,[{'paragraphs':[{'text':'Anita Corbett studies RNA binding proteins. Evidence: E1, E2.','citations':['E1','E2']}],'insufficiency_note':''}])
    answer=model.answer('Anita Corbett',classify_turn('Anita Corbett',False),evidence,[])
    assert 'Evidence: E1' not in answer


@pytest.mark.parametrize('answer',[
    'Robert Liu has a lab located in Rollins 2131.',
    'Robert Liu has made significant contributions to neuroscience.',
    'Robert Liu 在神经科学领域有显著贡献。',
    'Robert Liu 在神经科学领域有显著的研究。',
    'Robert Liu does not emphasize privacy in his research.',
])
def test_catalog_does_not_establish_unasked_prestige_or_location_labels(answer,catalog):
    evidence=gather_evidence('research',[RankedRecord(record=catalog.get_many(['faculty-robert-liu'])[0],score=1)])
    decision=VerificationResult(status='supported',reason='A model approved this.')
    assert enforce_comparison_claims(answer,evidence,decision).status=='unsupported'


@pytest.mark.parametrize('query,expected',[
    ('我想研究图学习',True),('请用英文回答图学习的问题',False),
    ('请用英语介绍图学习',False),('Explain graph learning in Chinese',True),
    ('Find faculty working in Chinese literature',False),
])
def test_explicit_response_language_takes_precedence(query,expected):
    from app.agent.evidence import wants_chinese_prose
    assert wants_chinese_prose(query)==expected


@pytest.mark.parametrize('query,expected',[
    ('For the October 28 CPD resume workshop, tell me the start time and place.',['career_event']),
    ('Find an upcoming career workshop',['career_event']),
    ('Find an academic workshop',['academic_event']),
    ('Find a workshop',['academic_event','career_event']),
])
def test_workshop_type_is_grounded_in_user_request(query,expected):
    from app.agent.planner import ground_department_filters
    from app.models import SearchFilters,TurnPlan
    bad=TurnPlan(intent='new_search',action='retrieve_new',reason='Model picked wrong type',query_text=query,
                 filters=SearchFilters(record_types=['academic_event']))
    assert ground_department_filters(query,bad).filters.record_types==expected


def test_timeout_stops_later_remote_stages_but_next_request_can_retry(config,monkeypatch):
    import httpx
    from openai import APITimeoutError
    from app.agent import llm_tools as module
    calls=[]
    class Remote:
        def __init__(self,**kwargs): pass
        def with_structured_output(self,schema,**kwargs):self.schema=schema;return self
        async def ainvoke(self,messages):
            calls.append(True)
            if len(calls)==1:raise APITimeoutError(request=httpx.Request('POST','https://example.invalid'))
            return self.schema(status='supported',reason='Recovered')
    monkeypatch.setattr(module,'ChatOpenAI',Remote)
    first=module.LLMTools(config)
    with pytest.raises(APITimeoutError):first.check_connection()
    with pytest.raises(ConnectionError):first.check_connection()
    assert len(calls)==1
    assert module.LLMTools(config).check_connection()
    assert len(calls)==2


def test_asking_for_faculty_who_run_workshops_does_not_switch_to_events():
    from app.agent.planner import ground_department_filters
    from app.models import SearchFilters,TurnPlan
    plan=TurnPlan(intent='new_search',action='retrieve_new',reason='Find faculty',query_text='Find professors who run workshops',
                  filters=SearchFilters(record_types=['faculty']))
    assert ground_department_filters(plan.query_text,plan).filters.record_types==['faculty']


def test_chinese_empty_result_after_outage_is_not_presented_as_no_catalog_match(catalog,runtime,config):
    class Unavailable:
        _connection_failed=True
        def plan(self,*args):raise ConnectionError('unavailable')
        def decompose(self,*args):raise ConnectionError('unavailable')
    config.compass_llm_mode='auto'
    response=run_search(SearchRequest(query='我想研究图学习和大语言模型智能体'),catalog,runtime,config,Unavailable())
    assert '服务暂时无法连接' in response.answer
    assert '不表示目录中没有匹配内容' in response.answer


def test_shared_budget_stops_new_stages_and_next_question_recovers(config, monkeypatch):
    from types import SimpleNamespace
    from app.agent import llm_tools as module
    clock = [100.0]
    monkeypatch.setattr(module, 'time', SimpleNamespace(monotonic=lambda: clock[0]))
    config.compass_llm_request_timeout = 1
    calls = []

    async def reply(self, schema, instruction, payload):
        calls.append(True)
        return schema(status='supported', reason='Test response')

    monkeypatch.setattr(module.LLMTools, '_ainvoke', reply)
    first = module.LLMTools(config)
    assert first.check_connection()
    clock[0] += 1.01
    with pytest.raises(TimeoutError, match='budget exhausted'):
        first.check_connection()
    with pytest.raises(ConnectionError):
        first.check_connection()
    assert len(calls) == 1
    assert module.LLMTools(config).check_connection()
    assert len(calls) == 2


@pytest.mark.parametrize('stage_timeout,request_timeout', [(0.5, 2), (2, 0.5)])
def test_deadline_cancels_real_sdk_transport_and_closes_client(config, monkeypatch, stage_timeout, request_timeout):
    import asyncio
    import httpx
    from time import perf_counter
    from app.agent import llm_tools as module
    clients, cancelled, requests = [], [], []
    real_client = httpx.AsyncClient

    async def stalled(request):
        requests.append(request.url.path)
        try:
            await asyncio.sleep(10)
        finally:
            cancelled.append(True)
        raise AssertionError('Transport should have been cancelled')

    class TestClient(real_client):
        def __init__(self, **kwargs):
            super().__init__(transport=httpx.MockTransport(stalled), **kwargs)
            clients.append(self)

    monkeypatch.setattr(module.httpx, 'AsyncClient', TestClient)
    config.openai_api_key = 'offline-test-key'
    config.compass_llm_timeout = stage_timeout
    config.compass_llm_request_timeout = request_timeout
    tool = module.LLMTools(config)
    began = perf_counter()
    with pytest.raises(TimeoutError):
        tool.check_connection()
    assert perf_counter() - began < 4
    assert len(requests) == 1  # No SDK retry after cancellation.
    assert cancelled == [True]
    assert clients[0].is_closed
    with pytest.raises(ConnectionError):
        tool.check_connection()
    assert len(requests) == 1


@pytest.mark.parametrize('field', ['compass_llm_timeout', 'compass_llm_request_timeout'])
@pytest.mark.parametrize('value', [0, -1, float('inf'), float('nan')])
def test_invalid_timeout_settings_are_rejected(field, value):
    from pydantic import ValidationError
    from app.settings import Settings
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{field: value})


def test_laboratory_homepage_for_that_person_retains_joyce(catalog, runtime, config):
    first = run_search(SearchRequest(query='Find Joyce Ho'), catalog, runtime, config)
    response = run_search(SearchRequest(query='Is a laboratory homepage included in the catalog for that person?',
                                       session_id=first.session_id), catalog, runtime, config)
    assert [r.record.id for r in response.results] == ['faculty-joyce-ho']
    assert 'no lab website URL' in response.answer


@pytest.mark.parametrize('draft', [
    'Kai Shu does not specifically research healthcare data privacy.',
    'His focus is less on privacy than Xiong.',
    'Both professors have not confirmed the availability of student positions.',
])
def test_omitted_topics_and_openings_do_not_establish_real_world_negatives(draft, catalog):
    evidence = gather_evidence('privacy', [RankedRecord(record=r, score=1)
                               for r in catalog.get_many(['faculty-kai-shu', 'faculty-li-xiong'])])
    decision = enforce_comparison_claims(draft, evidence, VerificationResult(status='supported', reason='Test approval'))
    assert decision.status == 'unsupported'


def test_event_catalog_fallback_keeps_times_and_location(catalog, runtime, config):
    from datetime import datetime
    response = run_search(SearchRequest(query='What time and room are listed for the Rahul Singh econometrics seminar on November 4, 2026?'),
                          catalog, runtime, config, now=datetime.fromisoformat('2026-10-28T12:00:00-04:00'))
    assert '16:00 EST' in response.answer
    assert '17:15 EST' in response.answer
    assert 'Atwood 240' in response.answer


def test_event_field_question_retains_resume_workshop(catalog, runtime, config):
    from datetime import datetime
    response = run_search(SearchRequest(query='Where is the CPD resume workshop on October 28, what time does it begin, and who is it for?'),
                          catalog, runtime, config, now=datetime.fromisoformat('2026-10-28T12:00:00-04:00'))
    assert 'career-event-cpd-788033e3e2cb4008' in [r.record.id for r in response.results]
    assert '17:30 EDT' in response.answer
    assert '102A' in response.answer
    assert 'undergraduate' in response.answer


@pytest.mark.parametrize('draft', [
    "Kai Shu's focus does not specifically address healthcare data privacy.",
    'Li Xiong is currently on sabbatical at the Paris Institute for Advanced Study.',
])
def test_negative_scope_and_current_whereabouts_require_explicit_evidence(draft, catalog):
    evidence = gather_evidence('privacy', [RankedRecord(record=r, score=1)
                               for r in catalog.get_many(['faculty-kai-shu', 'faculty-li-xiong'])])
    assert enforce_comparison_claims(draft, evidence, VerificationResult(status='supported', reason='Test approval')).status == 'unsupported'


def test_gendered_model_prose_falls_back_without_guessing_identity(config, monkeypatch, catalog):
    from test_openai_integration import stub_tool
    evidence = gather_evidence('research', [RankedRecord(record=r, score=1)
                               for r in catalog.get_many(['faculty-li-xiong'])])
    model, _ = stub_tool(config, monkeypatch, [{'paragraphs': [{'text': 'He studies privacy.', 'citations': ['E1']}], 'insufficiency_note': ''}])
    with pytest.raises(ValueError, match='gendered pronouns'):
        model.answer('Li Xiong', classify_turn('Li Xiong', False), evidence, [])


def test_comparison_fallback_can_describe_evidenced_neural_connection(catalog, runtime, config):
    first = run_search(SearchRequest(query='Find Anita Corbett and Robert Liu'), catalog, runtime, config)
    response = run_search(SearchRequest(query='Compare those two', session_id=first.session_id), catalog, runtime, config)
    assert 'neural or neuronal research' in response.answer


def test_supervision_fallback_states_requested_fit_is_unconfirmed(catalog, runtime, config):
    response = run_search(SearchRequest(query='Can Ken Mandelberg supervise a project on RNA-binding proteins based on his listed research?'), catalog, runtime, config)
    assert 'do not establish whether' in response.answer
    assert 'specific research project' in response.answer


def test_model_cannot_deny_explicit_event_time_evidence(catalog):
    rows = [RankedRecord(record=r, score=1) for r in catalog.get_many(['academic-event-econometrics-rahul-singh-2026-11-04'])]
    evidence = gather_evidence('time', rows)
    decision = enforce_comparison_claims('The source does not confirm these times explicitly.', evidence, VerificationResult(status='supported', reason='Test approval'))
    assert decision.status == 'unsupported'


def test_both_evidence_sources_is_not_two_independent_sources(catalog):
    rows = [RankedRecord(record=r, score=1) for r in catalog.get_many(['academic-event-econometrics-rahul-singh-2026-11-04'])]
    evidence = gather_evidence('attendance', rows)
    decision = enforce_comparison_claims('Both evidence sources confirm the event schedule.', evidence, VerificationResult(status='supported', reason='Test approval'))
    assert decision.status == 'unsupported'


@pytest.mark.parametrize('time_text,valid', [('4:00 PM', False), ('4:00 PM EST', True)])
def test_generated_event_time_preserves_timezone(config, monkeypatch, catalog, time_text, valid):
    from test_openai_integration import stub_tool
    rows = [RankedRecord(record=r, score=1) for r in catalog.get_many(['academic-event-econometrics-rahul-singh-2026-11-04'])]
    evidence = gather_evidence('time', rows)
    model, _ = stub_tool(config, monkeypatch, [{'paragraphs': [{'text': f'The seminar starts at {time_text}.', 'citations': ['E1']}], 'insufficiency_note': ''}])
    if valid:
        assert 'EST' in model.answer('What time?', classify_turn('What time?', False), evidence, [])
    else:
        with pytest.raises(ValueError, match='timezone'):
            model.answer('What time?', classify_turn('What time?', False), evidence, [])


@pytest.mark.parametrize('draft,expected', [
    ('Their shared interest in neuronal dysfunction and neural systems connects them.', 'unsupported'),
    ('They share an interest in neural research.', 'supported'),
])
def test_shared_topic_must_be_grounded_for_each_person(draft, expected, catalog):
    rows = [RankedRecord(record=r, score=1) for r in catalog.get_many(['faculty-anita-corbett', 'faculty-robert-liu'])]
    evidence = gather_evidence('compare', rows, comparison=True)
    decision = enforce_comparison_claims(draft, evidence, VerificationResult(status='supported', reason='Test approval'))
    assert decision.status == expected
