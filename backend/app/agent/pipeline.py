from __future__ import annotations

import time
import uuid

from app.agent.answering import grounded_answer
from app.agent.evidence import gather_evidence
from app.agent.planner import classify_turn
from app.agent.retrieval import rank_records
from app.agent.verification import verify_answer
from app.models import OpportunityRecord, SearchRequest, SearchResponse
from app.services.catalog import CatalogRepository


SESSION_TTL_SECONDS = 3600
_sessions: dict[str, dict] = {}


def _session(session_id: str) -> tuple[str, dict]:
    now = time.time()
    for key in [key for key, value in _sessions.items() if now - value["updated_at"] > SESSION_TTL_SECONDS]:
        _sessions.pop(key, None)
    sid = session_id or str(uuid.uuid4())
    state = _sessions.setdefault(sid, {"working_ids": [], "updated_at": now})
    state["updated_at"] = now
    return sid, state


def run_search(request: SearchRequest, catalog: CatalogRepository) -> SearchResponse:
    sid, state = _session(request.session_id)
    working_records = catalog.get_many(state["working_ids"])
    plan = classify_turn(request.query, has_context=bool(working_records))

    pool: list[OpportunityRecord]
    if plan.action in {"filter_working_set", "reuse_context"} and working_records:
        pool = working_records
    else:
        pool = catalog.list_all()

    effective_top_k = 2 if plan.intent == "compare_previous_results" else request.top_k
    results = rank_records(
        query=request.query,
        records=pool,
        filters=plan.filters,
        profile_interests=request.profile_interests,
        top_k=effective_top_k,
    )
    evidence = gather_evidence(results)
    answer = grounded_answer(request.query, plan, results, evidence)
    verification = verify_answer(answer, [item.record for item in results], evidence)
    state["working_ids"] = [item.record.id for item in results]

    return SearchResponse(
        session_id=sid,
        plan=plan,
        answer=answer,
        results=results,
        evidence=evidence,
        verification=verification,
    )
