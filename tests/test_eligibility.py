# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Sprint 9: answers about events always say who can attend when the catalog lists a limit (I01)."""
from datetime import date, datetime

import pytest

from app.agent.eligibility import add_eligibility, eligibility_facts, sentence
from app.models import EvidenceSnippet, RankedRecord

EVAL_NOW = datetime.fromisoformat("2026-11-10T10:00:00-05:00")
SMBC_ID = "career-smbc-resume-review-workshop-2026-11-18"
FIRST_YEAR_ID = "career-smbc-financial-services-first-year-2026-11-19"
LGS_ID = "career-lgs-masters-cs-data-science-economics-2026-11-17"
OPEN_ID = "career-grad-school-application-drop-ins-2026-11-20"


@pytest.fixture
def records(catalog):
    return {record.id: record for record in catalog.list_all()}


def ranked(record):
    return RankedRecord(record=record, score=1.0, semantic_score=1.0, keyword_score=1.0, rerank_score=1.0)


def snippet_for(record):
    return EvidenceSnippet(record_id=record.id, title=record.title, source_name=record.source_name,
                           source_url=record.source_url, source_excerpt=record.summary, matched_fields=["summary"],
                           relevance_score=1.0, last_verified_at=date(2026, 11, 9), source="catalog_profile")


def cite(record):
    return f"[{record.id} catalog_profile]({record.source_url})"


def test_invite_only_class_year_and_employer_limits_are_found(records):
    assert eligibility_facts(records[SMBC_ID]) == [
        "invite-only, for sophomore undergraduates", "the employer confirms who can take part"]
    assert eligibility_facts(records[FIRST_YEAR_ID]) == ["invite-only, for first-year undergraduates"]


def test_registration_required_is_found(records):
    assert eligibility_facts(records[LGS_ID]) == ["registration is required"]


def test_open_events_and_non_events_get_nothing(records):
    assert eligibility_facts(records[OPEN_ID]) == []  # "all students"
    faculty = next(r for r in records.values() if r.record_type == "faculty")
    assert eligibility_facts(faculty) == []


def test_sentence_reads_naturally():
    assert sentence("SMBC Resume Review Workshop", ["invite-only, for sophomore undergraduates",
                                                    "the employer confirms who can take part"]) == (
        "SMBC Resume Review Workshop is invite-only, for sophomore undergraduates, "
        "and the employer confirms who can take part.")
    assert sentence("Master's Info Session", ["registration is required"]) == "Master's Info Session: registration is required."


def test_i01_answer_that_leaves_out_invite_only_gets_the_line(records):
    smbc = records[SMBC_ID]
    answer = f"The SMBC Resume Review Workshop on Nov 18 covers resume tips for finance. {cite(smbc)}"
    out = add_eligibility(answer, [ranked(smbc)], [snippet_for(smbc)], [SMBC_ID])
    assert out.startswith(answer)
    assert out.endswith(
        "- **Who can attend**: SMBC Resume Review Workshop is invite-only, for sophomore undergraduates, "
        f"and the employer confirms who can take part. {cite(smbc)}")


def test_answer_that_already_says_it_is_left_alone(records):
    smbc = records[SMBC_ID]
    answer = ("The SMBC Resume Review Workshop is invite-only for sophomore undergraduates, "
              f"and SMBC confirms participation. {cite(smbc)}")
    assert add_eligibility(answer, [ranked(smbc)], [snippet_for(smbc)], [SMBC_ID]) == answer


def test_generic_words_and_dates_do_not_count_as_already_stated(records):
    ares = records["career-ares-campus-recruiting-info-session-2026-12-02"]
    answer = f"Ares holds a session for students on December 2. {cite(ares)}"
    out = add_eligibility(answer, [ranked(ares)], [snippet_for(ares)], [ares.id])
    assert "**Who can attend**: Ares: Campus Recruiting Virtual Information Session is for sophomores graduating" in out


def test_only_cited_events_get_a_line(records):
    smbc, first_year = records[SMBC_ID], records[FIRST_YEAR_ID]
    answer = f"SMBC has a resume workshop. {cite(smbc)}"
    out = add_eligibility(answer, [ranked(smbc), ranked(first_year)], [snippet_for(smbc), snippet_for(first_year)], [SMBC_ID])
    assert "first-year" not in out
    assert out.count("Who can attend") == 1


def test_each_limited_event_gets_its_own_line(records):
    smbc, first_year, lgs = records[SMBC_ID], records[FIRST_YEAR_ID], records[LGS_ID]
    answer = f"Two SMBC sessions. {cite(smbc)} {cite(first_year)} And a master's session. {cite(lgs)}"
    out = add_eligibility(answer, [ranked(r) for r in (smbc, first_year, lgs)],
                          [snippet_for(r) for r in (smbc, first_year, lgs)], [SMBC_ID, FIRST_YEAR_ID, LGS_ID])
    lines = out.split("\n\n")[-1].split("\n")
    assert len(lines) == 3
    assert [line.split("**")[1] for line in lines] == ["Who can attend", "Who can attend", "Registration"]


def test_no_limits_means_no_change(records):
    drop_in = records[OPEN_ID]
    answer = f"Drop-ins run before December 1 deadlines. {cite(drop_in)}"
    assert add_eligibility(answer, [ranked(drop_in)], [snippet_for(drop_in)], [OPEN_ID]) == answer


def test_chinese_answers_get_a_chinese_line(records):
    smbc = records[SMBC_ID]
    out = add_eligibility(f"SMBC 简历工作坊。{cite(smbc)}", [ranked(smbc)], [snippet_for(smbc)], [SMBC_ID], chinese=True)
    assert "**参加资格**：SMBC Resume Review Workshop" in out


def test_pipeline_adds_the_line_to_a_finance_question(catalog, runtime, config):
    """End to end in offline mode: the catalog fallback answer for I01 now states the limits."""
    from app.agent.pipeline import run_search
    from app.models import SearchRequest
    response = run_search(SearchRequest(query="Are there finance recruiting events for sophomores coming up?"),
                          catalog, runtime, config, now=EVAL_NOW)
    cited = [r.record.id for r in response.results if f"[{r.record.id} " in response.answer]
    limited = [rid for rid in cited if eligibility_facts(next(r.record for r in response.results if r.record.id == rid))]
    assert limited, "expected at least one cited event with a listed limit"
    from app.agent.eligibility import _already_stated
    for rid in limited:
        record = next(r.record for r in response.results if r.record.id == rid)
        # Either the answer said it or the added line did: every limit is in the final answer.
        assert _already_stated(response.answer, record, eligibility_facts(record)), rid


def test_registration_only_events_get_a_registration_label(records):
    """When signing up is the only limit, the line is labeled Registration, not Who can attend (I03 re-check)."""
    lgs = records[LGS_ID]
    answer = f"The Laney master's info session is on Nov 17 at 5:30 PM. {cite(lgs)}"
    out = add_eligibility(answer, [ranked(lgs)], [snippet_for(lgs)], [LGS_ID])
    assert out.endswith(f"- **Registration**: {lgs.title} requires registration. {cite(lgs)}")
    assert "Who can attend" not in out


def test_registration_only_line_in_chinese(records):
    lgs = records[LGS_ID]
    out = add_eligibility(f"硕士信息会。{cite(lgs)}", [ranked(lgs)], [snippet_for(lgs)], [LGS_ID], chinese=True)
    assert f"**报名**：{lgs.title}需要报名" in out and "参加资格" not in out


def test_limited_events_with_registration_keep_who_can_attend(records):
    uta = records["career-uta-atlanta-site-visit-2027-01-29"]
    out = add_eligibility(f"UTA visit on Jan 29. {cite(uta)}", [ranked(uta)], [snippet_for(uta)], [uta.id])
    assert "**Who can attend**" in out and "registration is required" in out
