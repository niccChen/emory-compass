# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from app.agent.event_dates import ground_event_month
from app.agent.pipeline import run_search
from app.agent.retrieval import filter_records
from app.models import SearchFilters, SearchRequest, TurnPlan

EASTERN = ZoneInfo('America/New_York')
NOW = datetime(2026, 11, 30, 12, tzinfo=EASTERN)


def plan(types=None):
    return TurnPlan(intent='new_search', action='retrieve_new', query_text='rewritten', reason='test',
                    filters=SearchFilters(record_types=types or ['academic_event'], upcoming_only=True))


@pytest.mark.parametrize('query,now,year,month', [
    ('Any academic events this November?', NOW, 2026, 11),
    ('Any events this month?', NOW, 2026, 11),
    ('Any events next month?', datetime(2026,12,31,23,tzinfo=EASTERN), 2027, 1),
    ('Talks in January 2027', NOW, 2027, 1),
    ('Events in 2027 January', NOW, 2027, 1),
    ('Events next November', NOW, 2027, 11),
    ('下个月有学术活动吗', NOW, 2026, 12),
    ('2027年3月有什么讲座', NOW, 2027, 3),
    ('Any events this month?', datetime(2026,12,1,2,tzinfo=timezone.utc), 2026, 11),
])
def test_month_windows_use_eastern_and_roll_over(query, now, year, month):
    filtered = ground_event_month(query, plan(), now).filters
    assert filtered.event_start_from == datetime(year,month,1,tzinfo=EASTERN)
    assert filtered.event_start_until > filtered.event_start_from
    assert filtered.event_start_until.day == 1


def test_month_window_uses_start_exclusive_end_and_dst(catalog):
    filters = ground_event_month('Events in March 2027', plan(), NOW).filters
    assert filters.event_start_from.utcoffset() == timedelta(hours=-5)
    assert filters.event_start_until.utcoffset() == timedelta(hours=-4)
    base = next(r for r in catalog.list_all() if r.record_type == 'academic_event')
    dates = [filters.event_start_from - timedelta(seconds=1), filters.event_start_from,
             filters.event_start_until - timedelta(seconds=1), filters.event_start_until]
    records = [base.model_copy(update={'id':str(i),'event_start':d,'event_end':d+timedelta(minutes=30)}) for i,d in enumerate(dates)]
    assert [r.id for r in filter_records(records,filters,NOW)] == ['1','2']


def test_faculty_month_mentions_are_not_event_filters():
    result = ground_event_month('Find faculty studying November weather and seminar pedagogy', plan(['faculty']), NOW)
    assert result.filters.record_types == ['faculty']
    assert result.filters.event_start_from is None


def test_model_invented_month_bounds_are_removed():
    p=plan()
    p.filters.event_start_from = NOW
    assert ground_event_month('Show academic events',p,NOW).filters.event_start_from is None


def test_november_does_not_return_spring_events(catalog,runtime,config):
    result=run_search(SearchRequest(query='Are there any academic events still upcoming this November? Please give the date and source, or say if none are listed.'),catalog,runtime,config,now=NOW)
    assert result.plan.filters.event_start_from == datetime(2026,11,1,tzinfo=EASTERN)
    assert not result.results
    assert 'No matching catalog records' in result.answer
    assert 'November 2026' in result.answer
    assert '2027' not in result.answer


def test_december_event_search_cannot_rank_spring_candidates(catalog,runtime,config):
    result=run_search(SearchRequest(query='Show upcoming career events in December 2026'),catalog,runtime,config,now=NOW)
    assert result.results
    assert all(r.record.event_start.astimezone(EASTERN).month == 12 and r.record.event_start.year == 2026 for r in result.results)


def test_model_cannot_escape_event_month_by_inventing_faculty_type():
    result = ground_event_month('Show academic events this November', plan(['faculty']), NOW)
    assert result.filters.record_types == ['academic_event', 'career_event']
    assert result.filters.event_start_from.month == 11


@pytest.mark.parametrize('query', ['May I attend this event?', 'May we register for this seminar?', 'May you show upcoming events?'])
def test_modal_may_does_not_become_a_month_filter(query):
    result = ground_event_month(query, plan(), NOW)
    assert result.filters.event_start_from is None
    assert result.filters.event_start_until is None


def test_may_remains_a_valid_month_in_date_context():
    result = ground_event_month('Show events in May 2027', plan(), NOW)
    assert result.filters.event_start_from == datetime(2027, 5, 1, tzinfo=EASTERN)


def test_modal_may_can_precede_a_real_month_constraint():
    result = ground_event_month('May I see events in December 2026?', plan(), NOW)
    assert result.filters.event_start_from == datetime(2026, 12, 1, tzinfo=EASTERN)
