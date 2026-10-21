"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowUp, ArrowUpRight, BookOpen, CalendarDays, Check, Compass, GitCompareArrows, GraduationCap, LoaderCircle, Plus, Search, ShieldCheck, SlidersHorizontal, Sparkles, X } from "lucide-react";
import { searchCompass } from "@/lib/api";
import type { RankedRecord, SearchAction, SearchResponse } from "@/lib/types";
import { getWorkingResults, loadConversation, MAX_CONVERSATION_TURNS, safeSourceUrl, saveConversation, type ConversationTurn } from "@/lib/compass-conversation";
import { CompassAnswer } from "@/components/CompassAnswer";
import { OpportunityCard } from "@/components/OpportunityCard";
import { NameResolutionPanel } from "@/components/NameResolutionPanel";
import { SearchDetails, SearchNotes, SearchRecovery } from "@/components/SearchGuidance";

const examples = [
  { icon: GraduationCap, label: "Find research mentors", query: "Find Eugene Agichtein and Jinho D. Choi", hint: "Find two professors, then compare their research." },
  { icon: CalendarDays, label: "Discover campus events", query: "Show upcoming academic talks and career workshops at Emory", hint: "Look for talks, workshops, and career events." },
  { icon: BookOpen, label: "Explore career resources", query: "Where can I find internship resources through Emory?", hint: "Find a useful starting point for your next step." },
];

function ComparisonTable({ response }: { response: SearchResponse }) {
  const comparison = response.comparison;
  if (!comparison) return null;
  const names = new Map(response.results.map(({ record }) => [record.id, record.title]));
  return <section className="compass-comparison" aria-label="Side-by-side comparison">
    <div className="comparison-title"><GitCompareArrows size={20} /><h2>Side by side</h2><span>{comparison.record_ids.length} results</span></div>
    <div className="comparison-scroll" tabIndex={0} role="region" aria-label="Comparison table. Scroll horizontally to see all columns.">
      <table><caption className="sr-only">Compare selected results using information from their official sources.</caption><thead><tr><th scope="col">Compare by</th>{comparison.record_ids.map((id) => <th scope="col" key={id}>{names.get(id) || id}</th>)}</tr></thead>
        <tbody>{comparison.rows.map((row) => <tr key={row.label}><th scope="row">{row.label}</th>{comparison.record_ids.map((id) => {
          const value = row.values.find((item) => item.record_id === id);
          const source = safeSourceUrl(value?.source_url);
          return <td key={id}><p>{value?.text || "Not stated in the sources."}</p>{source && <a href={source} target="_blank" rel="noreferrer">View source <ArrowUpRight size={12} /></a>}</td>;
        })}</tr>)}</tbody>
      </table>
    </div>
    {(comparison.shared_topics.length > 0 || comparison.differences.length > 0) && <div className="comparison-notes">
      {comparison.shared_topics.length > 0 && <div><h3>In common</h3><div className="tags">{comparison.shared_topics.map((topic) => <span key={topic}>{topic}</span>)}</div></div>}
      {comparison.differences.length > 0 && <div><h3>What sets them apart</h3><ul>{comparison.differences.map((difference) => <li key={difference}>{difference}</li>)}</ul></div>}
    </div>}
  </section>;
}

function ResponseContent({ response, disabled = false, onChoose, onSearch }: { response: SearchResponse; disabled?: boolean; onChoose?: (mentionId: string, recordId: string, name: string, input: string) => void; onSearch?: (query: string) => void }) {
  const sources = response.evidence.filter((item, index, all) => safeSourceUrl(item.source_url) && all.findIndex((source) => source.source_url === item.source_url) === index);
  return <div className="compass-response-content">
    <div className="compass-reply-label"><Compass size={18} /><strong>COMPASS</strong><span>{response.needs_clarification ? "One quick clarification" : !response.results.length ? "No direct match" : response.verification.mode === "llm" ? "AI evidence review" : "Catalog evidence check"}</span></div>
    <NameResolutionPanel response={response} disabled={disabled} onChoose={onChoose} />
    <CompassAnswer response={response} />
    <ComparisonTable response={response} />
    <SearchNotes response={response} />
    <SearchRecovery response={response} disabled={disabled} onSearch={onSearch} />
    {sources.length > 0 && <div className="compass-source-links" aria-label="Answer sources"><span>Sources</span>{sources.map((item) => <a key={item.source_url} href={safeSourceUrl(item.source_url)!} target="_blank" rel="noreferrer">{response.results.find(({ record }) => record.id === item.record_id)?.record.title || item.source_name}<ArrowUpRight size={12} /></a>)}</div>}
    {!response.needs_clarification && response.evidence.length > 0 && <details className="compass-evidence"><summary><ShieldCheck size={15} /> Check the supporting evidence</summary>
      <p className={`verification-row verification-${response.verification.status}`}><strong>{response.verification.status.replaceAll("_", " ")}</strong><span>{response.verification.reason}</span></p>
      {response.alignment.length > 0 && <div className="alignment-scroll"><table><thead><tr><th>What you asked for</th><th>Supporting passage</th><th>Source</th></tr></thead><tbody>{response.alignment.map((row, index) => <tr key={`${row.record_id}-${index}`}><td>{row.requirement_text}</td><td>{row.evidence}</td><td>{safeSourceUrl(row.source_url) ? <a href={safeSourceUrl(row.source_url)!} target="_blank" rel="noreferrer">{response.results.find(({ record }) => record.id === row.record_id)?.record.title || row.source}</a> : row.source}<small>{row.verification.replaceAll("_", " ")}</small></td></tr>)}</tbody></table></div>}
    </details>}
    {!response.needs_clarification && <SearchDetails response={response} />}
  </div>;
}

export default function AskPage() {
  const [query, setQuery] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [turns, setTurns] = useState<ConversationTurn[]>([]);
  const [results, setResults] = useState<RankedRecord[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [action, setAction] = useState<SearchAction>("auto");
  const [pending, setPending] = useState<{ query: string; action: SearchAction } | null>(null);
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const inFlight = useRef(false);
  const input = useRef<HTMLTextAreaElement>(null);
  const latestTurn = useRef<HTMLDivElement>(null);
  const shouldScroll = useRef(false);

  useEffect(() => {
    const saved = loadConversation();
    if (saved) {
      setQuery(saved.draft); setSessionId(saved.sessionId); setTurns(saved.turns);
      setResults(saved.results || getWorkingResults(saved.turns)); setSelectedIds(saved.selectedIds);
    }
    setReady(true);
  }, []);

  useEffect(() => {
    if (ready) saveConversation({ sessionId, turns, draft: query, selectedIds, results });
  }, [ready, query, sessionId, turns, selectedIds, results]);

  useEffect(() => {
    if (shouldScroll.current && !pending) {
      shouldScroll.current = false;
      latestTurn.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [turns, pending]);

  async function send(question: string, nextAction: SearchAction = "auto", ids: string[] = [], nameChoices?: Record<string, string>, displayQuestion?: string) {
    const submitted = question.trim();
    if (!submitted || inFlight.current || !ready) return;
    if (nextAction === "compare" && (ids.length < 2 || ids.length > 4)) return;
    if (nextAction === "similar" && ids.length !== 1) return;
    inFlight.current = true;
    setPending({ query: submitted, action: nextAction }); setError("");
    try {
      const response = await searchCompass(submitted, sessionId, { action: nextAction, selected_record_ids: ids, name_choices: nameChoices });
      setSessionId(response.session_id);
      setTurns((previous) => [...previous, { query: displayQuestion || submitted, response, action: nextAction }].slice(-MAX_CONVERSATION_TURNS));
      const isComparison = nextAction === "compare" || response.plan.intent === "compare_previous_results";
      if (!response.needs_clarification && !isComparison && (response.results.length || response.plan.intent === "new_search")) {
        setResults(response.results); setSelectedIds([]);
      } else if (isComparison && !results.length) {
        setResults(response.results); setSelectedIds(response.comparison?.record_ids || []);
      }
      // Keep text typed while an action button was running, and every submitted query in the transcript.
      if (nextAction === "auto" || nextAction === "refine") setQuery((draft) => draft.trim() === submitted ? "" : draft);
      setAction("auto"); shouldScroll.current = true;
    } catch (reason) {
      const message = reason instanceof Error ? reason.message : "Unable to reach Compass. Please try again.";
      setError(message === "Failed to fetch" ? "Compass is unavailable right now. Your conversation is still here; please try again." : message);
    } finally { inFlight.current = false; setPending(null); }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void send(query, action);
  }

  function toggleSelection(id: string) {
    setSelectedIds((previous) => previous.includes(id) ? previous.filter((item) => item !== id) : previous.length < 4 ? [...previous, id] : previous);
  }

  function newConversation() {
    if (inFlight.current) return;
    setTurns([]); setResults([]); setSelectedIds([]); setSessionId(""); setQuery(""); setError(""); setAction("auto");
    input.current?.focus();
  }

  const selected = results.filter(({ record }) => selectedIds.includes(record.id));
  const latest = turns.at(-1)?.response;
  const loading = !!pending;
  return <div className="content-page ask-workspace">
    <header className="workspace-heading"><div><p className="eyebrow">YOUR CURIOSITY. A CLEARER DIRECTION.</p><h1>Ask Compass</h1><p>Find people and opportunities. Compare your options. Keep exploring.</p></div><button className="workspace-reset" onClick={newConversation} disabled={loading || !ready}><Plus size={17} />New conversation</button></header>

    {!turns.length && !pending && <section className="compass-welcome" aria-label="Start exploring">
      <div className="welcome-lead"><span className="welcome-icon"><Compass size={28} /></span><div><h2>One question is just the beginning.</h2><p>Search across faculty, events, and career resources. Then select results to compare them side by side or find something similar.</p></div></div>
      <div className="workspace-examples">{examples.map(({ icon: Icon, label, query: example, hint }) => <button key={label} disabled={!ready} onClick={() => { setQuery(example); input.current?.focus(); }}><Icon size={21} /><strong>{label}<ArrowUpRight size={16} /></strong><span>{hint}</span></button>)}</div>
      <div className="workspace-steps"><span><b>1</b> Search in your own words</span><span><b>2</b> Select 2–4 results to compare</span><span><b>3</b> Refine or discover more</span></div>
    </section>}

    {turns.length > 0 && <section className="workspace-transcript" aria-label="Your conversation">
      <div className="conversation-heading"><h2>Your conversation</h2><span>Recent {turns.length === 1 ? "question" : `${turns.length} questions`} saved in this tab</span></div>
      {turns.map((turn, index) => <article className={`workspace-turn ${index === turns.length - 1 ? "latest-turn" : "previous-turn"}`} key={`${index}-${turn.query}`}>
        <div ref={index === turns.length - 1 ? latestTurn : undefined} className="workspace-question"><span>YOU{turn.action === "compare" ? " · COMPARE" : turn.action === "similar" ? " · FIND SIMILAR" : turn.action === "refine" ? " · REFINE" : ""}</span><p>{turn.query}</p></div>
        {index === turns.length - 1 ? <ResponseContent response={turn.response} disabled={loading} onSearch={(question) => void send(question, "new_search")} onChoose={(mentionId, recordId, name, original) => void send(turn.response.name_resolution_query || turn.query, "auto", [], { [mentionId]: recordId }, `Use ${name} for “${original}”`)} /> : <details className="previous-answer"><summary>View answer{turn.response.comparison ? " and comparison" : ` and ${turn.response.results.length} results`}</summary><ResponseContent response={turn.response} disabled />{turn.response.results.length > 0 && <details className="archived-results"><summary>Results from this search</summary><div className="card-grid">{turn.response.results.map(({ record }) => <OpportunityCard key={record.id} record={record} />)}</div></details>}</details>}
      </article>)}
    </section>}

    {results.length > 0 && <section className="workspace-results" aria-labelledby="working-results-title">
      <div className="working-results-heading"><div><p className="eyebrow">YOUR CURRENT RESULTS</p><h2 id="working-results-title">A few possibilities to explore.</h2><p>Select 2–4 to compare, or select one to find similar results.</p></div><span>{results.length} results</span></div>
      {latest && !latest.results.length && <p className="no-new-results">{latest.needs_clarification ? "Choose the professor above to continue. Your previous results are kept here." : "No new matches for that request. Your previous results are kept here so you can try another direction."}</p>}
      <div className="workspace-selection" aria-label="Result actions"><div className="selection-summary"><GitCompareArrows size={20} /><div><strong>{selected.length ? `${selected.length} of 4 selected` : "Which options would you like to compare?"}</strong><span>{selected.length === 1 ? "Choose one more to compare, or find similar results." : selected.length >= 2 ? "Compare research, focus areas, and source evidence." : "Select cards below to get started."}</span></div></div><div className="workspace-action-buttons"><button className="compare-button" disabled={loading || selected.length < 2} onClick={() => void send(`Compare ${selected.map(({ record }) => record.title).join(" and ")}`, "compare", selectedIds)}><GitCompareArrows size={16} />Compare selected{selected.length > 0 && ` (${selected.length})`}</button><button disabled={loading || selected.length !== 1} onClick={() => void send(`Find results similar to ${selected[0].record.title}`, "similar", selectedIds)}><Sparkles size={16} />Find similar</button><button disabled={loading} onClick={() => { setAction("refine"); input.current?.focus(); }}><SlidersHorizontal size={16} />Refine results</button></div>{selected.length > 0 && <div className="selected-records">{selected.map(({ record }) => <button key={record.id} disabled={loading} onClick={() => toggleSelection(record.id)} aria-label={`Remove ${record.title} from selection`}>{record.title}<X size={13} /></button>)}<button className="clear-selection" disabled={loading} onClick={() => setSelectedIds([])}>Clear</button></div>}</div>
      <div className="card-grid selectable-results">{results.map(({ record }) => {
        const checked = selectedIds.includes(record.id);
        return <div key={record.id} className={`selectable-result ${checked ? "is-selected" : ""}`}><label className="result-select"><input type="checkbox" checked={checked} onChange={() => toggleSelection(record.id)} disabled={loading || (!checked && selectedIds.length >= 4)} /><span>{checked ? <Check size={14} /> : <Plus size={14} />}{checked ? "Selected for comparison" : "Select to compare"}</span><span className="sr-only">{record.title}</span></label><OpportunityCard record={record} /></div>;
      })}</div>
    </section>}

    {pending && <div className="workspace-pending" role="status"><p className="pending-question">{pending.query}</p><span><LoaderCircle size={18} className="spin" />{pending.action === "compare" ? "Comparing your selected sources…" : pending.action === "similar" ? "Finding more possibilities…" : "Finding relevant sources…"}</span></div>}
    <div className="workspace-composer">
      {error && <div className="error-box" role="alert">{error}<p>Your draft and previous results have been kept. Try sending again.</p></div>}
      <form onSubmit={submit}>
        <div className="composer-label"><label htmlFor="compass-question">{action === "refine" ? "What would make these results a better fit?" : turns.length ? "Where would you like to go next?" : "What are you curious about?"}</label>{action === "refine" && <button type="button" onClick={() => setAction("auto")}><X size={13} />Cancel refine</button>}</div>
        <div className="workspace-input"><Search size={20} /><textarea id="compass-question" ref={input} value={query} onChange={(event) => setQuery(event.target.value)} placeholder={action === "refine" ? "For example: focus on natural language processing" : turns.length ? "Ask a follow-up, compare by a specific topic, or start a new search…" : "Search for professors, topics, events, or career resources…"} rows={2} maxLength={4000} /><button type="submit" disabled={loading || !ready || !query.trim()} aria-label={action === "refine" ? "Refine results" : "Send question"}>{loading ? <LoaderCircle size={21} className="spin" /> : <ArrowUp size={21} />}</button></div>
        <div className="composer-note"><span><ShieldCheck size={13} /> Answers grounded in catalog sources</span><span>{turns.length ? "Your conversation stays here as you explore." : "Try a name, an interest, or a question."}</span></div>
      </form>
    </div>
  </div>;
}
