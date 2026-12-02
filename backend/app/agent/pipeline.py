# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from __future__ import annotations

import re
import time
import uuid
from datetime import datetime
from threading import RLock

from app.agent.event_dates import ground_event_month
from app.agent.answering import grounded_answer, lab_links
from app.agent.eligibility import add_eligibility
from app.agent.comparison import build_comparison, comparison_answer, comparison_evidence
from app.agent.evidence import answer_evidence, build_requirement_chart, decompose_query_heuristic, gather_evidence, navigation_field, simple_catalog_request
from app.agent.llm_tools import LLMTools
from app.agent.planner import classify_turn, enrich_query_with_context, ground_department_filters, has_positional_reference, is_referential_navigation, is_referential_fact_request, refers_to_single_subject, resolve_references, search_query_for_plan
from app.agent.names import EXCLUSION, corrected_query, resolve_names
from app.agent.retrieval import excluded_faculty, filter_records, mentioned_faculty, query_without_exclusions
from app.agent.relevance import relevant_records
from app.agent.search_recovery import suggested_searches
from app.agent.runtime import AgentRuntime, AssetError, load_runtime
from app.agent.verification import enforce_source_checks, enforce_comparison_claims, verify_answer_heuristic, verify_evidence_heuristic
from app.models import QueryRequirement, RankedRecord, SearchFilters, SearchRequest, SearchResponse, StageTrace, TurnPlan, VerificationResult
from app.services.catalog import CatalogRepository
from app.services.lifecycle import get_current_time
from app.settings import Settings, get_settings


SESSION_TTL_SECONDS = 3600
_sessions: dict[str, dict] = {}
_session_lock = RLock()


class SearchSessionExpiredError(ValueError):
    """A client must restore its catalog context before retrying this turn."""


def _session(session_id: str, *, allow_missing: bool = False) -> tuple[str, dict]:
    with _session_lock:
        now = time.time()
        for key in [k for k, value in _sessions.items() if now - value["updated_at"] > SESSION_TTL_SECONDS]:
            _sessions.pop(key, None)
        if session_id and session_id not in _sessions and not allow_missing:
            raise SearchSessionExpiredError("This search session is missing or expired. Restore the saved conversation and retry.")
        sid = session_id if session_id in _sessions else str(uuid.uuid4())
        state = _sessions.setdefault(sid, {"ranked": [], "last_query": "", "active_compared_ids": [], "answer_ids": [], "updated_at": now})
        return sid, {**state, "ranked": list(state["ranked"])}


def answered_record_ids(answer: str, results: list[RankedRecord]) -> list[str]:
    """Records the answer actually cited, in result order."""
    cited = {match for match in re.findall(r"\[([^\]\s]+) [a-z_]+\]\(https?://", answer)}
    return [r.record.id for r in results if r.record.id in cited]


def run_search(request: SearchRequest, catalog: CatalogRepository, runtime: AgentRuntime | None = None,
               settings: Settings | None = None, llm=None, now: datetime | None = None) -> SearchResponse:
    now = now if now is not None else get_current_time()
    settings = settings or get_settings()
    sid, state = _session(request.session_id, allow_missing=request.action == "new_search")
    pending = state.get("pending_names")
    choices = dict(request.name_choices)
    # A plain-name reply can also answer the agent's clarification question.
    if pending and not choices and request.action == "auto":
        unknown = [row for row in pending["resolutions"] if row.status == "not_found"]
        reply = resolve_names(request.query, filter_records(catalog.list_all(), SearchFilters(), now))
        if (len(unknown) == 1 and len(reply) == 1 and reply[0].resolution.matched_name
                and request.query.strip() == reply[0].resolution.input_text):
            # Replace just the unresolved slot, retaining the other professor,
            # original compare intent, and any already confirmed choices.
            original = pending["request"]["query"]
            slot = next(m for m in resolve_names(original, filter_records(catalog.list_all(), SearchFilters(), now))
                        if m.resolution.mention_id == unknown[0].mention_id)
            query = original[:slot.start] + reply[0].resolution.matched_name + original[slot.end:]
            request = SearchRequest(**{**pending["request"], "query": query, "session_id": sid})
            # Confirmed ambiguous slots keep their original mention IDs because
            # replacement changes text length, not the number/order of names.
            choices = dict(pending["choices"])
            pending = {**pending, "request": request.model_dump(exclude={"name_choices"})}
        matches = [(row.mention_id, option.record_id) for row in pending["resolutions"]
                   if row.status == "ambiguous" for option in row.candidates
                   if option.title.casefold() == request.query.strip().casefold()]
        if len(matches) == 1:
            choices = dict(matches)
    if choices:
        if not pending:
            raise ValueError("This name clarification has expired. Please send your original search again.")
        allowed = {row.mention_id: {option.record_id for option in row.candidates}
                   for row in pending["resolutions"] if row.status == "ambiguous"}
        if any(key not in allowed or value not in allowed[key] for key, value in choices.items()):
            raise ValueError("That person is not a candidate for this name. Please select one of the suggested professors.")
        choices = {**pending["choices"], **choices}
        request = SearchRequest(**{**pending["request"], "session_id": sid, "name_choices": choices})
    original_query = request.query
    mentions = resolve_names(original_query, filter_records(catalog.list_all(), SearchFilters(), now))
    # Only clarify names requested positively; exclusions still get rewritten so
    # an excluded misspelled full name cannot accidentally enter search results.
    exclusion = EXCLUSION.search(original_query)
    for mention in mentions:
        row = mention.resolution
        if row.mention_id in choices:
            option = next((option for option in row.candidates if option.record_id == choices[row.mention_id]), None)
            if option is None:
                raise ValueError("The catalog changed. Please send your original search again.")
            mention.resolution = row.model_copy(update={"status": "confirmed", "matched_record_id": option.record_id,
                                                        "matched_name": option.title})
    resolutions = [m.resolution for m in mentions if not exclusion or m.start < exclusion.start()]
    unresolved = [row for row in resolutions if row.status in {"ambiguous", "not_found"}]
    if unresolved:
        with _session_lock:
            _sessions[sid] = {**state, "updated_at": time.time(), "pending_names": {
                "request": request.model_dump(exclude={"name_choices"}), "choices": choices,
                "resolutions": resolutions,
            }}
        question = ("I found more than one possible professor. Which person did you mean? "
                    "Choose below and I’ll continue your original request.") if any(row.candidates for row in unresolved) else (
                    "I couldn’t identify every requested professor in this catalog. Please check the highlighted name "
                    "or provide a fuller name so I can continue your request.")
        return SearchResponse(session_id=sid, plan=classify_turn(original_query, bool(state["ranked"])),
                              answer=question, results=[], evidence=[],
                              verification=VerificationResult(status="unsupported", mode="heuristic",
                                  reason="Waiting for the student to clarify a faculty identity; no research answer generated."),
                              name_resolutions=resolutions, needs_clarification=True, name_resolution_query=original_query)
    request = request.model_copy(update={"query": corrected_query(original_query, mentions)})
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

    previous = state["ranked"]
    if request.action not in {"auto", "new_search"} and not previous:
        raise ValueError("This search session is missing or expired. Run a search again before comparing, refining, or finding similar records.")
    previous_by_id = {r.record.id: r for r in previous}
    active_ids = state.get("active_compared_ids", [])
    active_previous = [previous_by_id[rid] for rid in active_ids if rid in previous_by_id] or previous
    selected_ids = request.selected_record_ids
    if len(set(selected_ids)) != len(selected_ids):
        raise ValueError("Select distinct records; a record cannot be selected twice.")
    if any(record_id not in previous_by_id for record_id in selected_ids):
        raise ValueError("A selected record is not in the current search results. Run the search again and select current results.")
    if request.action == "compare" and not 2 <= len(selected_ids) <= 4:
        raise ValueError("Select between 2 and 4 records to compare.")
    if request.action == "similar" and len(selected_ids) > 1:
        raise ValueError("Select one reference record to find similar results.")

    heuristic_plan = classify_turn(request.query, bool(previous))
    titles = [r.record.title for r in active_previous] + [r.matched_name for r in resolutions if r.matched_name]
    link_only = navigation_field(request.query) == "lab_url" and simple_catalog_request(request.query, titles, links=True)
    identity_only = simple_catalog_request(request.query, titles) and bool(
        resolutions or request.action == "compare" or previous and heuristic_plan.intent == "compare_previous_results")
    direct_comparison_records = []
    if request.action == "auto" and classify_turn(request.query, True).intent == "compare_previous_results":
        direct_comparison_records = mentioned_faculty(request.query, filter_records(catalog.list_all(), SearchFilters(), now))
        if not 2 <= len(direct_comparison_records) <= 4 or (previous and all(
                record.id in previous_by_id for record in direct_comparison_records)):
            direct_comparison_records = []
    if request.action == "new_search":
        plan, plan_mode = invoke("planning", lambda: llm.plan(request.query, []),
                                 lambda: classify_turn(request.query, False))
        plan = plan.model_copy(update={"intent": "new_search", "action": "retrieve_new",
                                      "reason": "Start a fresh catalog search for the chosen direction."})
    elif request.action == "compare":
        plan = TurnPlan(intent="compare_previous_results", action="rerank_existing",
                        reason="Compare the explicitly selected records in selection order.", query_text=request.query)
        plan_mode = "explicit"
    elif identity_only and direct_comparison_records:
        plan = heuristic_plan.model_copy(update={"action": "retrieve_new", "filters": SearchFilters(),
                                                 "reason": "Compare the exact catalog identities named by the student."})
        plan_mode = "name_lookup"
    elif identity_only and previous and heuristic_plan.intent == "compare_previous_results":
        plan, plan_mode = heuristic_plan, "catalog_reference"
    elif link_only and previous and not resolutions:
        plan = TurnPlan(intent="follow_up_on_previous_results", action="rerank_existing", query_text=request.query,
                        reason="Read known lab URL metadata for the previous people.")
        plan_mode = "catalog_navigation"
    elif request.action == "auto" and resolutions and heuristic_plan.intent == "new_search" and not direct_comparison_records:
        plan = heuristic_plan
        plan_mode = "catalog_names"
    else:
        plan, plan_mode = invoke("planning", lambda: llm.plan(request.query, [r.record.title for r in active_previous[:5]]),
                                 lambda: heuristic_plan)
        if request.action in {"similar", "refine"}:
            intent, action = (("similar_opportunity_search", "retrieve_new") if request.action == "similar"
                              else ("aspect_filter", "rerank_existing"))
            plan = plan.model_copy(update={"intent": intent, "action": action,
                                          "reason": f"Explicit {request.action} action on the current results."})
        elif direct_comparison_records:
            plan = classify_turn(request.query, True)
            plan = plan.model_copy(update={"action": "retrieve_new", "filters": SearchFilters(),
                                          "reason": "Retrieve and compare the exact named profiles."})
            plan_mode = "name_lookup"
        elif previous and heuristic_plan.intent == "compare_previous_results":
            # A clear comparison request must not be reinterpreted as fresh retrieval.
            plan = heuristic_plan
            plan_mode = "heuristic" if plan_mode == "heuristic" else "llm+intent_guard"
    if not previous and plan.action != "retrieve_new":
        plan = plan.model_copy(update={"action": "retrieve_new", "intent": "new_search"})
    if (request.action == "auto" and previous and is_referential_navigation(request.query)
            and heuristic_plan.intent == "follow_up_on_previous_results"
            and (plan.intent != "follow_up_on_previous_results" or plan.action != "rerank_existing"
                 or plan.query_text != request.query or plan.filters != heuristic_plan.filters)):
        plan = plan.model_copy(update={"intent": "follow_up_on_previous_results", "action": "rerank_existing",
                                       "reason": "Keep previous people for this referential link request.",
                                       "query_text": request.query, "filters": heuristic_plan.filters})
        plan_mode += "+context_guard"
    fact_follow_up = (request.action == "auto" and previous and not resolutions
                      and is_referential_fact_request(request.query))
    if fact_follow_up:
        plan = plan.model_copy(update={"intent":"follow_up_on_previous_results", "action":"rerank_existing",
                                       "query_text":request.query, "filters":SearchFilters(),
                                       "reason":"Check requested facts about prior subjects without requiring missing facts for retrieval."})
        plan_mode += "+fact_context_guard"
    # "it" means the record the previous answer was about: the only one it cited, or the
    # top-ranked one when it listed several. The search may also have kept other records
    # (e.g. a second event found by a wider search) that the student never asked about.
    answered_ids = [rid for rid in state.get("answer_ids", []) if rid in previous_by_id]
    single_subject = (request.action == "auto" and bool(previous) and not resolutions and not selected_ids
                      and bool(answered_ids) and refers_to_single_subject(request.query))
    if single_subject:
        plan = plan.model_copy(update={"intent":"follow_up_on_previous_results", "action":"rerank_existing",
                                       "query_text":request.query, "filters":SearchFilters(),
                                       "reason":"Keep the one subject the previous answer was about."})
        plan_mode += "+subject_guard"
        fact_follow_up = True
    plan = ground_department_filters(request.query, plan)
    plan = ground_event_month(request.query, plan, now)
    semantic_query = search_query_for_plan(plan.query_text.strip() or request.query, plan)
    reference = None
    context_results = active_previous
    excluded_ids = {record.id for record in excluded_faculty(request.query, catalog.list_all())}
    if excluded_ids:
        semantic_query = query_without_exclusions(semantic_query)
    if plan.intent == "similar_opportunity_search" and previous:
        named = mentioned_faculty(request.query, [r.record for r in previous])
        reference = previous_by_id[selected_ids[0]] if selected_ids else previous_by_id[named[0].id] if named else active_previous[0]
        context_results = [reference]
        if not plan.filters.record_types:
            plan = plan.model_copy(update={"filters": plan.filters.model_copy(update={"record_types": [reference.record.record_type]})})
    effective_query = enrich_query_with_context(semantic_query, plan, context_results, state["last_query"])
    if request.profile_interests and plan.action == "retrieve_new":
        effective_query += "\nProfile interests: " + "; ".join(request.profile_interests)
    if identity_only or link_only:
        requirements = [QueryRequirement(label="R1", text=request.query)]
        decomposition_mode = "catalog_query"
    else:
        requirements, decomposition_mode = invoke("decomposition", lambda: llm.decompose(request.query),
                                                   lambda: decompose_query_heuristic(request.query))
    trace.append(StageTrace(stage="plan", mode=plan_mode, detail=f"{plan.intent}; {plan.action}; decomposition={decomposition_mode}"))
    top_k = request.top_k
    comparison = None
    named_candidates = []
    is_comparison = plan.intent == "compare_previous_results" and bool(previous) and not direct_comparison_records
    if is_comparison:
        if not selected_ids:
            named = mentioned_faculty(request.query, catalog.list_all())
            if named:
                selected_ids = [record.id for record in named]
                if any(record_id not in previous_by_id for record_id in selected_ids):
                    raise ValueError("Search for all named records first, then compare them from the same search results.")
            else:
                referenced = resolve_references(request.query, active_previous)
                selected_ids = ([r.record.id for r in referenced] if has_positional_reference(request.query)
                                else active_ids or [r.record.id for r in previous[:2]])
        if not 2 <= len(selected_ids) <= 4:
            raise ValueError("Comparison needs between 2 and 4 results. Search for both records or select at least two cards.")
        candidates = [previous_by_id[record_id].record for record_id in selected_ids]
        if len(filter_records(candidates, SearchFilters(), now)) != len(candidates):
            raise ValueError("A selected record has expired. Run the search again before comparing.")
        trace.append(StageTrace(stage="recall", mode="working_set", detail=f"Comparing {len(candidates)} selected records in selection order; no fresh corpus retrieval."))
    elif plan.action == "retrieve_new":
        recall_k = max(top_k * 4, 12)
        # Rank the whole (exact, small) index and filter before truncating, so a department or type
        # filter cannot empty the pool just because no matching record made the unfiltered top-k.
        ranked = runtime.index.search(effective_query, len(runtime.index.records))
        eligible = filter_records([record for record, _ in ranked], plan.filters, now)
        eligible = [record for record in eligible if record.id not in excluded_ids]
        if reference is not None:
            eligible = [r for r in eligible if r.id != reference.record.id]
        if direct_comparison_records:
            named_candidates = direct_comparison_records
        elif plan.intent == "new_search":
            named_candidates = mentioned_faculty(request.query, filter_records(catalog.list_all(), plan.filters, now))
            named_candidates = [record for record in named_candidates if record.id not in excluded_ids]
            if not named_candidates:
                # A named seminar speaker is an explicit subject, not a broad event search.
                event_names = []
                for record in eligible:
                    if record.record_type not in {"academic_event", "career_event"} or ":" not in record.title:
                        continue
                    name = record.title.rsplit(":", 1)[-1].strip()
                    words = name.split()
                    if len(words) >= 2 and all(word[0].isupper() for word in words) and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", request.query, re.I):
                        event_names.append(record)
                if event_names:
                    named_candidates = sorted(event_names, key=lambda record: request.query.casefold().index(record.title.rsplit(":", 1)[-1].strip().casefold()))
        candidates = named_candidates or eligible[:recall_k]
        trace.append(StageTrace(stage="recall", mode="faiss", detail=f"IndexFlatIP; requested={recall_k}; ranked={len(ranked)}; eligible={len(eligible)}; kept={len(candidates)}"))
    else:
        working_set = ([previous_by_id[record_id] for record_id in selected_ids] if selected_ids else
                       previous if request.action != "auto" else active_previous)
        working_set = resolve_references(request.query, working_set)
        if single_subject:
            working_set = [previous_by_id[answered_ids[0]]]
        candidates = filter_records([r.record for r in working_set], plan.filters, now)
        candidates = [record for record in candidates if record.id not in excluded_ids]
        trace.append(StageTrace(stage="recall", mode="working_set", detail=f"Reused {len(candidates)} previous records; no fresh corpus retrieval."))

    # Gate the user's topic, not profile interests or appended previous titles.
    # Similarity-only requests intentionally use the referenced profile as topic.
    relevance_query = semantic_query
    if reference is not None:
        relevance_query = reference.record.summary + " " + " ".join(reference.record.tags)
    before_gate = len(candidates)
    contextual = plan.action != "retrieve_new"
    navigation_referents = (contextual and plan.intent == "follow_up_on_previous_results"
                           and navigation_field(request.query) == "lab_url" and (link_only or is_referential_navigation(request.query)))
    gate_mode = "comparison_referents" if is_comparison else "named_records" if named_candidates else "context_topic" if contextual else "search_topic"
    if navigation_referents or fact_follow_up:
        gate_mode = "navigation_referents"
    if not is_comparison and not named_candidates and not navigation_referents and not fact_follow_up:
        candidates = relevant_records(relevance_query, candidates, plan.filters, runtime.reranker.encoder,
                                      contextual=contextual)

    preserve_referents = contextual and plan.intent in {
        "compare_previous_results", "follow_up_on_previous_results"}
    if is_comparison:
        # Selection is a user decision, not a relevance score. Keep all columns,
        # even if top_k is smaller or the comparison mentions an unrelated aspect.
        results = [previous_by_id[record_id] for record_id in selected_ids]
        comparison = build_comparison(results)
        rank_mode = "selected_records" if request.action == "compare" else "preserve_referents"
    elif plan.action == "reuse_context" or preserve_referents:
        ids = {r.id for r in candidates}
        results = [r for r in working_set if r.record.id in ids][:top_k]
        rank_mode = "preserve_referents" if preserve_referents else "reuse_context"
    else:
        results = runtime.reranker.rank(effective_query, candidates, len(candidates) if named_candidates else top_k)
        if named_candidates:
            ranked_by_id = {r.record.id: r for r in results}
            results = [ranked_by_id[r.id] for r in named_candidates][:max(top_k, len(named_candidates))]
        if direct_comparison_records:
            comparison = build_comparison(results)
        rank_mode = "learned_linear"
    trace.append(StageTrace(stage="rerank", mode=rank_mode, detail=f"Relevance gate={gate_mode}; kept={len(candidates)}/{before_gate}; results={len(results)}; "
                            + ("preserved prior order and scores" if preserve_referents else "dense_score + bm25_score + field_lexical_score")))
    chart = [] if link_only else build_requirement_chart(requirements, results)
    alignment_modes = set()
    verified_chart = []
    if chart and llm is not None and hasattr(llm, "verify_evidence_batch"):
        def verify_batch():
            decisions = llm.verify_evidence_batch(chart)
            if len(decisions) != len(chart):
                raise ValueError("Evidence verification batch did not return one decision per row.")
            return decisions
        decisions, mode = invoke("evidence verification", verify_batch,
                                 lambda: [verify_evidence_heuristic(row) for row in chart])
        checked = zip(chart, decisions, [mode] * len(chart), strict=True)
    else:
        checked = [(row, *invoke("evidence verification", lambda row=row: llm.verify_evidence(row),
                                 lambda row=row: verify_evidence_heuristic(row))) for row in chart]
    for row, decision, mode in checked:
        alignment_modes.add(mode)
        verified_chart.append(row.model_copy(update={"verification": decision.status,
                              "verification_reason": decision.reason, "verification_mode": mode}))
    trace.append(StageTrace(stage="align", mode="bm25+" + "/".join(sorted(alignment_modes or {"heuristic"})),
                            detail=f"{len(requirements)} requirements; {len(verified_chart)} passage matches."))
    evidence = comparison_evidence(results) if comparison else answer_evidence(gather_evidence(request.query, results))
    # Alignment rows sent to the generator must refer to the same evidence used by the final verifier.
    evidence_by_key = {(s.record_id, s.source): s for s in evidence}
    answer_chart = [r.model_copy(update={"evidence": evidence_by_key[(r.record_id, r.source)].source_excerpt})
                    for r in verified_chart if (r.record_id, r.source) in evidence_by_key]
    if evidence:
        fallback = lambda: comparison_answer(comparison, results, evidence) if comparison else grounded_answer(request.query, plan, results, evidence)
        if link_only and not comparison:
            answer, answer_mode = fallback(), "catalog_links"
        else:
            answer, answer_mode = invoke("generation", lambda: llm.answer(request.query, plan, evidence, answer_chart), fallback)
        mixed_links = navigation_field(request.query) == "lab_url" and not link_only and not comparison
        if mixed_links:
            answer += "\n\n" + lab_links(results, evidence)
        if answer_mode == "catalog_links":
            decision, verify_mode = verify_answer_heuristic(answer, evidence), "heuristic"
        else:
            decision, verify_mode = invoke("answer verification", lambda: llm.verify_answer(request.query, answer, evidence),
                                            lambda: verify_answer_heuristic(answer, evidence))
        verification = enforce_source_checks(answer, evidence, decision.model_copy(update={"mode": verify_mode}))
        verification = enforce_comparison_claims(answer, evidence, verification)
        if verification.status == "unsupported" and answer_mode == "llm":
            trace.append(StageTrace(stage="verify", mode=f"draft_{verify_mode}", detail=verification.reason))
            warnings.append("AI draft did not pass the evidence check; showing catalog evidence instead.")
            answer = fallback()
            if mixed_links:
                answer += "\n\n" + lab_links(results, evidence)
            answer_mode = "catalog_evidence"
            verification = enforce_source_checks(answer, evidence, verify_answer_heuristic(answer, evidence))
            verify_mode = "heuristic"
        # Invite-only or class-year limits on a cited event are always shown, after the
        # evidence check, as a fixed line built from the catalog record itself.
        from app.agent.evidence import wants_chinese_prose
        answer = add_eligibility(answer, results, evidence, answered_record_ids(answer, results),
                                 chinese=wants_chinese_prose(request.query))
    else:
        answer = grounded_answer(request.query, plan, [], [])
        if plan.filters.event_start_from is not None:
            from app.agent.evidence import wants_chinese_prose
            month = plan.filters.event_start_from
            answer = (f"当前目录在{month.year}年{month.month}月没有找到符合条件的活动。这不代表相关活动不存在；请查阅官方来源，或尝试其他月份。"
                      if wants_chinese_prose(request.query) else
                      f"No matching catalog records were retrieved for {month.strftime('%B %Y')}. "
                      "This does not mean no events exist; check official sources or try another month.")
        if getattr(llm, '_connection_failed', False):
            from app.agent.evidence import wants_chinese_prose
            answer = ("语义搜索服务暂时无法连接，当前无法完成检索。请稍后重试；这不表示目录中没有匹配内容。"
                      if wants_chinese_prose(request.query) else
                      "The semantic search service could not be reached. Please retry; this does not establish that the catalog has no matches.")
        verification = verify_answer_heuristic(answer, [])
        answer_mode = verify_mode = "heuristic"
    trace.append(StageTrace(stage="synthesise", mode=answer_mode, detail=f"Answer from {len(evidence)} bounded evidence snippets."))
    trace.append(StageTrace(stage="verify", mode=verify_mode, detail=verification.reason))
    keep_working_set = is_comparison or (previous and not results and plan.intent != "new_search")
    if keep_working_set and not results:
        warnings.append("No results matched this refinement. Your previous search results are preserved; try a broader follow-up.")
    with _session_lock:
        _sessions[sid] = {"ranked": previous if keep_working_set else results,
                          "last_query": request.query if plan.intent == "new_search" or direct_comparison_records else state["last_query"],
                          "active_compared_ids": comparison.record_ids if comparison else active_ids if keep_working_set else [],
                          "answer_ids": state.get("answer_ids", []) if keep_working_set else answered_record_ids(answer, results),
                          "updated_at": time.time()}
    return SearchResponse(session_id=sid, plan=plan, answer=answer, results=results, evidence=evidence,
                          verification=verification, warnings=warnings, requirements=requirements,
                          alignment=verified_chart, trace=trace, effective_query=effective_query, comparison=comparison,
                          name_resolutions=resolutions,
                          suggested_searches=suggested_searches(request.query, plan, catalog.list_all(), now) if not results else [])
