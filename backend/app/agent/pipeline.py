from __future__ import annotations

import time
import uuid
from datetime import datetime
from threading import RLock

from app.agent.answering import grounded_answer
from app.agent.evidence import answer_evidence, build_requirement_chart, decompose_query_heuristic, gather_evidence
from app.agent.llm_tools import LLMTools
from app.agent.planner import classify_turn, enrich_query_with_context, resolve_references, search_query_for_plan
from app.agent.retrieval import filter_records
from app.agent.relevance import relevant_records
from app.agent.runtime import AgentRuntime, AssetError, load_runtime
from app.agent.verification import enforce_source_checks, verify_answer_heuristic, verify_evidence_heuristic
from app.models import SearchRequest, SearchResponse, StageTrace
from app.services.catalog import CatalogRepository
from app.services.lifecycle import get_current_time
from app.settings import Settings, get_settings


SESSION_TTL_SECONDS = 3600
_sessions: dict[str, dict] = {}
_session_lock = RLock()


def _session(session_id: str) -> tuple[str, dict]:
    with _session_lock:
        now = time.time()
        for key in [k for k, value in _sessions.items() if now - value["updated_at"] > SESSION_TTL_SECONDS]:
            _sessions.pop(key, None)
        sid = session_id if session_id in _sessions else str(uuid.uuid4())
        state = _sessions.setdefault(sid, {"ranked": [], "last_query": "", "updated_at": now})
        return sid, {**state, "ranked": list(state["ranked"])}


def run_search(request: SearchRequest, catalog: CatalogRepository, runtime: AgentRuntime | None = None,
               settings: Settings | None = None, llm=None, now: datetime | None = None) -> SearchResponse:
    now = now if now is not None else get_current_time()
    settings = settings or get_settings()
    runtime = runtime or load_runtime(catalog, str(settings.resolve_path(settings.compass_index_dir)),
                                      str(settings.resolve_path(settings.compass_reranker_path)), settings.compass_embedding_model)
    warnings, trace = [], []
    if settings.compass_llm_mode == "required" and not settings.openai_api_key and llm is None:
        raise AssetError("OPENAI_API_KEY is required in COMPASS_LLM_MODE=required.")
    if settings.compass_llm_mode != "off" and llm is None and settings.openai_api_key:
        llm = LLMTools(settings)
    if settings.compass_llm_mode == "off":
        llm = None
    if llm is None:
        warnings.append("LLM is unavailable or disabled; planning, decomposition, generation and verification use heuristic fallbacks.")
    if runtime.reranker.metadata.get("label_provenance") == "illustrative_seed_labels":
        warnings.append("The reranker uses illustrative seed labels; retrieval quality has not been evaluated on a held-out Emory dataset.")

    def invoke(stage, remote, fallback):
        if llm is None:
            return fallback(), "heuristic"
        try:
            return remote(), "llm"
        except Exception as exc:
            if settings.compass_llm_mode == "required":
                raise AssetError(f"LLM {stage} failed; no heuristic substitution in required mode.") from exc
            warnings.append(f"LLM {stage} failed ({type(exc).__name__}); used heuristic fallback.")
            return fallback(), "heuristic"

    sid, state = _session(request.session_id)
    previous = state["ranked"]
    plan, plan_mode = invoke("planning", lambda: llm.plan(request.query, [r.record.title for r in previous[:5]]),
                             lambda: classify_turn(request.query, bool(previous)))
    if not previous and plan.action != "retrieve_new":
        plan = plan.model_copy(update={"action": "retrieve_new", "intent": "new_search"})
    effective_query = enrich_query_with_context(search_query_for_plan(request.query, plan), plan, previous)
    if request.profile_interests and plan.action == "retrieve_new":
        effective_query += "\nProfile interests: " + "; ".join(request.profile_interests)
    requirements, decomposition_mode = invoke("decomposition", lambda: llm.decompose(request.query),
                                               lambda: decompose_query_heuristic(request.query))
    trace.append(StageTrace(stage="plan", mode=plan_mode, detail=f"{plan.intent}; {plan.action}; decomposition={decomposition_mode}"))
    top_k = request.top_k
    if plan.action == "retrieve_new":
        recall_k = max(top_k * 4, 12)
        # Rank the whole (exact, small) index and filter before truncating, so a department or type
        # filter cannot empty the pool just because no matching record made the unfiltered top-k.
        ranked = runtime.index.search(effective_query, len(runtime.index.records))
        eligible = filter_records([record for record, _ in ranked], plan.filters, now)
        candidates = eligible[:recall_k]
        trace.append(StageTrace(stage="recall", mode="faiss", detail=f"IndexFlatIP; requested={recall_k}; ranked={len(ranked)}; eligible={len(eligible)}; kept={len(candidates)}"))
    else:
        # Resolve positional references before sorting or applying constraints.
        referenced = resolve_references(request.query, previous)
        candidates = filter_records([r.record for r in referenced], plan.filters, now)
        trace.append(StageTrace(stage="recall", mode="working_set", detail=f"Reused {len(candidates)} previous records; no fresh corpus retrieval."))

    before_gate = len(candidates)
    contextual = plan.action != "retrieve_new"
    if contextual and plan.intent == "compare_previous_results":
        # The selected subjects are the comparison's referents, not a new
        # research search. Preserve them even if their specialties differ.
        gate_mode = "comparison_referents"
    else:
        # Do not let appended profile interests or previous titles make an
        # unsupported new topic appear relevant.
        relevance_query = search_query_for_plan(request.query, plan)
        if plan.intent == "similar_opportunity_search" and previous:
            relevance_query = previous[0].record.summary
        candidates = relevant_records(relevance_query, candidates, plan.filters,
                                      runtime.reranker.encoder, contextual=contextual)
        gate_mode = "context_topic" if contextual else "search_topic"

    preserve_referents = plan.action != "retrieve_new" and plan.intent in {
        "compare_previous_results", "follow_up_on_previous_results"}
    if plan.action == "reuse_context" or preserve_referents:
        ids = {r.id for r in candidates}
        results = [r for r in previous if r.record.id in ids][:top_k]
        rank_mode = "preserve_referents" if preserve_referents else "reuse_context"
    else:
        results = runtime.reranker.rank(effective_query, candidates, top_k)
        rank_mode = "learned_linear"
    trace.append(StageTrace(stage="rerank", mode=rank_mode, detail=f"Relevance gate={gate_mode}; kept={len(candidates)}/{before_gate}; results={len(results)}; "
                            + ("preserved prior order and scores" if preserve_referents else "dense_score + bm25_score + field_lexical_score")))
    chart = build_requirement_chart(requirements, results)
    alignment_modes = set()
    verified_chart = []
    for row in chart:
        decision, mode = invoke("evidence verification", lambda row=row: llm.verify_evidence(row),
                                lambda row=row: verify_evidence_heuristic(row))
        alignment_modes.add(mode)
        verified_chart.append(row.model_copy(update={"verification": decision.status,
                              "verification_reason": decision.reason, "verification_mode": mode}))
    trace.append(StageTrace(stage="align", mode="bm25+" + "/".join(sorted(alignment_modes or {"heuristic"})),
                            detail=f"{len(requirements)} requirements; {len(verified_chart)} passage matches."))
    evidence = answer_evidence(gather_evidence(request.query, results,
                              comparison=plan.intent == "compare_previous_results"))
    # Alignment rows sent to the generator must refer to the same evidence used by the final verifier.
    evidence_keys = {(s.record_id, s.source) for s in evidence}
    answer_chart = [r for r in verified_chart if (r.record_id, r.source) in evidence_keys]
    if evidence:
        answer, answer_mode = invoke("generation", lambda: llm.answer(request.query, plan, evidence, answer_chart),
                                     lambda: grounded_answer(request.query, plan, results, evidence))
        decision, verify_mode = invoke("answer verification", lambda: llm.verify_answer(request.query, answer, evidence),
                                        lambda: verify_answer_heuristic(answer, evidence))
        verification = enforce_source_checks(answer, evidence, decision.model_copy(update={"mode": verify_mode}))
    else:
        answer = grounded_answer(request.query, plan, [], [])
        verification = verify_answer_heuristic(answer, [])
        answer_mode = verify_mode = "heuristic"
    trace.append(StageTrace(stage="synthesise", mode=answer_mode, detail=f"Answer from {len(evidence)} bounded evidence snippets."))
    trace.append(StageTrace(stage="verify", mode=verify_mode, detail=verification.reason))
    with _session_lock:
        _sessions[sid] = {"ranked": results, "last_query": request.query, "updated_at": time.time()}
    return SearchResponse(session_id=sid, plan=plan, answer=answer, results=results, evidence=evidence,
                          verification=verification, warnings=warnings, requirements=requirements,
                          alignment=verified_chart, trace=trace, effective_query=effective_query)
