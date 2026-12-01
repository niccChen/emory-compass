/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowUp, ArrowUpRight, BookOpen, CalendarDays, Check, Compass, GitCompareArrows, GraduationCap, LoaderCircle, Plus, Search, ShieldCheck, SlidersHorizontal, Sparkles, X } from "lucide-react";
import { searchWithRecovery, restoreSearch } from "@/lib/api";
import { submitOnEnter } from "@/lib/submit-on-enter";
import { supabase } from "@/lib/supabase";
import { ConversationConflictError, archiveHistory, listHistory, readHistory, writeHistory, writeGuestHistory, canRestoreGuestLegacy, importGuestHistory, CAPTURE_GUEST_CHAT, type HistoryEntry } from "@/lib/conversation-history";
import type { RankedRecord, SearchAction, SearchResponse } from "@/lib/types";
import { getWorkingResults, loadConversation, loadConversationHandoffEntry, MAX_CONVERSATION_TURNS, safeSourceUrl, saveConversation, type ConversationTurn } from "@/lib/compass-conversation";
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
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [historyId, setHistoryId] = useState("");
  const [owner, setOwner] = useState<string | null>(null);
  const [historyError, setHistoryError] = useState("");
  const [saveStatus, setSaveStatus] = useState<"saved" | "saving" | "error" | "conflict">("saved");
  const [showArchived, setShowArchived] = useState(false);
  const [switching, setSwitching] = useState(false);
  const persisted = useRef(new Map<string, string>());
  const needsRestore = useRef(false);
  const ownerRef = useRef<string | null>(null);
  const searchEpoch = useRef(0);
  const saveQueue = useRef<Promise<unknown>>(Promise.resolve());
  const inFlight = useRef(false);
  const input = useRef<HTMLTextAreaElement>(null);
  const latestTurn = useRef<HTMLDivElement>(null);
  const shouldScroll = useRef(false);

  const guestSnapshot = useRef({ ready: false, id: "", snapshot: { sessionId: "", turns: [] as ConversationTurn[], draft: "", selectedIds: [] as string[], results: [] as RankedRecord[] } });
  guestSnapshot.current = { ready: ready && !owner, id: historyId, snapshot: { sessionId, turns, draft: query, selectedIds, results } };
  function captureGuest() {
    const current = guestSnapshot.current;
    if (ownerRef.current !== null || !current.ready || !current.id || (!current.snapshot.turns.length && !current.snapshot.draft.trim())) return;
    saveConversation(current.snapshot);
    writeGuestHistory(current.id, current.snapshot);
  }
  useEffect(() => {
    const capture = (event: Event) => {
      try { captureGuest(); }
      catch (error) { event.preventDefault(); setHistoryError(error instanceof Error ? error.message : "Your browser conversation could not be saved."); }
    };
    window.addEventListener(CAPTURE_GUEST_CHAT, capture);
    return () => window.removeEventListener(CAPTURE_GUEST_CHAT, capture);
  }, []);

  function applySnapshot(saved: ReturnType<typeof loadConversation>, storedId?: string) {
    if (saved && storedId) persisted.current.set(storedId, JSON.stringify({ sessionId: saved.sessionId, turns: saved.turns,
      draft: saved.draft, selectedIds: saved.selectedIds, results: saved.results || getWorkingResults(saved.turns) }));
    setQuery(saved?.draft || ""); setSessionId(saved?.sessionId || ""); setTurns(saved?.turns || []);
    setResults(saved?.results || getWorkingResults(saved?.turns || [])); setSelectedIds(saved?.selectedIds || []);
    setError(""); setHistoryError(""); setSaveStatus("saved"); setAction("auto"); needsRestore.current = true;
  }

  useEffect(() => {
    let disposed = false, revision = 0;
    async function initialize(user: string | null) {
      const token = ++revision;
      searchEpoch.current++; inFlight.current = false; setPending(null);
      ownerRef.current = user;
      setReady(false); setOwner(user); setHistory([]); applySnapshot(null);
      try {
        if (user) await importGuestHistory(user, true);
        const rows = await listHistory(user);
        const active = localStorage.getItem(`compass.ask.active.${user || "guest"}`);
        const selected = active ? rows.find(r => r.id === active && !r.archived) : rows.find(r => !r.archived);
        const legacy = !user && !rows.length && canRestoreGuestLegacy() ? loadConversation() : null;
        const handoff = loadConversationHandoffEntry(user);
        const saved = handoff?.snapshot || (selected ? await readHistory(user, selected.id) : legacy);
        if (disposed || token !== revision) return;
        const storedId = handoff ? handoff.historyId : selected?.id;
        setHistory(rows); setHistoryId(storedId || crypto.randomUUID()); applySnapshot(saved, handoff ? undefined : storedId);
        setHistoryError(""); setReady(true);
      } catch (err) {
        if (disposed || token !== revision) return;
        setHistoryError(err instanceof Error ? err.message : "Could not load conversations.");
        // A cloud read failure must not silently fall back to another user's local history.
        setHistoryId(crypto.randomUUID()); setReady(true);
      }
    }
    if (!supabase) void initialize(null);
    else {
      let lastUser: string | null | undefined;
      const { data } = supabase.auth.onAuthStateChange((_event, session) => {
        const user = session?.user.id || null;
        if (user !== lastUser) {
          if (lastUser === null && user) { try { captureGuest(); } catch { /* Canonical or rescued browser data is retained for retry. */ } }
          lastUser = user; void initialize(user);
        }
      });
      return () => { disposed = true; data.subscription.unsubscribe(); };
    }
    return () => { disposed = true; };
  }, []);

  useEffect(() => {
    if (!ready) return;
    const snapshot = { sessionId, turns, draft: query, selectedIds, results };
    if (!owner) {
      if (ownerRef.current !== null) return;
      saveConversation(snapshot);
      if (historyId && (turns.length || query.trim() || persisted.current.has(historyId))) {
        try {
          const fingerprint = JSON.stringify(snapshot);
          if (persisted.current.get(historyId) !== fingerprint) {
            const row = writeGuestHistory(historyId, snapshot);
            persisted.current.set(historyId, fingerprint);
            setHistory(old => [row, ...old.filter(item => item.id !== row.id)]); setHistoryError(""); setSaveStatus("saved");
          }
        } catch (error) { setSaveStatus("error"); setHistoryError(error instanceof Error ? error.message : "Browser conversation was not saved."); }
      }
      return;
    }
    try { localStorage.setItem(`compass.ask.active.${owner}`, historyId); }
    catch { setHistoryError("Browser storage is unavailable; keep this tab open until your conversation syncs."); }
    const timer = setTimeout(() => { void persistCurrent().catch(() => undefined); }, 600);
    return () => clearTimeout(timer);
  }, [ready, owner, historyId, query, sessionId, turns, selectedIds, results]);

  async function persistCurrent() {
    if (!historyId || (!turns.length && !query.trim() && !persisted.current.has(historyId))) return;
    const snapshot = { sessionId, turns, draft: query, selectedIds, results };
    const fingerprint = JSON.stringify(snapshot);
    if (persisted.current.get(historyId) === fingerprint) { await saveQueue.current.catch(() => undefined); return; }
    setSaveStatus("saving");
    const operation = saveQueue.current.catch(() => undefined).then(() => writeHistory(owner, historyId, snapshot));
    saveQueue.current = operation;
    try {
      const row = await operation;
      persisted.current.set(historyId, fingerprint);
      if (ownerRef.current === owner) { setHistory(old => [row, ...old.filter(r => r.id !== row.id)]); setHistoryError(""); setSaveStatus("saved"); }
    } catch (err) {
      if (ownerRef.current === owner) {
        setSaveStatus(err instanceof ConversationConflictError ? "conflict" : "error");
        setHistoryError(err instanceof Error ? err.message : "Conversation was not saved.");
      }
      throw err;
    }
  }

  const currentFingerprint = JSON.stringify({ sessionId, turns, draft: query, selectedIds, results });
  const unsaved = ready && Boolean(turns.length || query.trim() || persisted.current.has(historyId)) && persisted.current.get(historyId) !== currentFingerprint;
  useEffect(() => {
    if (!unsaved && !pending) return;
    const leaving = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ""; };
    const navigate = (event: MouseEvent) => {
      const link = (event.target as Element)?.closest?.("a");
      if (!link || link.target === "_blank" || link.origin !== location.origin || link.pathname === location.pathname) return;
      event.preventDefault(); event.stopPropagation();
      setHistoryError("Your latest changes are not saved yet. Save or keep a copy before leaving this page.");
      if (saveStatus !== "conflict") void persistCurrent().catch(() => undefined);
    };
    window.addEventListener("beforeunload", leaving);
    document.addEventListener("click", navigate, true);
    return () => { window.removeEventListener("beforeunload", leaving); document.removeEventListener("click", navigate, true); };
  }, [unsaved, pending, currentFingerprint, historyId, owner, saveStatus]);

  async function keepCopy() {
    if (switching || inFlight.current) return;
    setSwitching(true);
    try {
      await saveQueue.current.catch(() => undefined);
      const id = crypto.randomUUID();
      const snapshot = { sessionId, turns, draft: query, selectedIds, results };
      const row = await writeHistory(owner, id, snapshot);
      if (ownerRef.current !== owner) return;
      persisted.current.set(id, JSON.stringify(snapshot));
      setHistoryId(id); setHistory(old => [row, ...old]); setSaveStatus("saved"); setHistoryError("");
    } catch (err) { setSaveStatus("error"); setHistoryError(err instanceof Error ? err.message : "Copy could not be saved."); }
    finally { setSwitching(false); }
  }

  async function reloadLatest() {
    if (switching || inFlight.current) return;
    if (unsaved && !window.confirm("Discard the changes in this tab and load the latest saved conversation? Choose Cancel to keep your draft and save a copy instead.")) return;
    setSwitching(true);
    try {
      await saveQueue.current.catch(() => undefined);
      const snapshot = await readHistory(owner, historyId);
      if (ownerRef.current !== owner) return;
      applySnapshot(snapshot, historyId);
    } catch (err) { setHistoryError(err instanceof Error ? err.message : "Could not reload conversation."); }
    finally { setSwitching(false); }
  }

  async function openConversation(id: string) {
    if (inFlight.current || switching || id === historyId) return;
    setSwitching(true);
    try {
      await persistCurrent();
      const snapshot = await readHistory(owner, id);
      setHistoryId(id); applySnapshot(snapshot, id);
    } catch (err) { setHistoryError(err instanceof Error ? err.message : "Could not open conversation."); }
    finally { setSwitching(false); }
  }

  async function archiveConversation(entry: HistoryEntry) {
    if (switching || inFlight.current) return;
    setSwitching(true);
    try {
      await persistCurrent(); await archiveHistory(owner, entry.id, !entry.archived);
      setHistory(old => old.map(r => r.id === entry.id ? { ...r, archived: !entry.archived } : r));
      if (entry.id === historyId && !entry.archived) { setHistoryId(crypto.randomUUID()); applySnapshot(null); }
    } catch (err) { setHistoryError(err instanceof Error ? err.message : "Could not archive conversation."); }
    finally { setSwitching(false); }
  }

  useEffect(() => {
    if (shouldScroll.current && !pending) {
      shouldScroll.current = false;
      latestTurn.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [turns, pending]);

  async function send(question: string, nextAction: SearchAction = "auto", ids: string[] = [], nameChoices?: Record<string, string>, displayQuestion?: string) {
    const submitted = question.trim();
    if (!submitted || inFlight.current || switching || !ready) return;
    if (nextAction === "compare" && (ids.length < 2 || ids.length > 4)) return;
    if (nextAction === "similar" && ids.length !== 1) return;
    inFlight.current = true;
    const epoch = searchEpoch.current;
    setPending({ query: submitted, action: nextAction }); setError("");
    try {
      let contextId = sessionId;
      const restoreContext = async () => {
        if (epoch !== searchEpoch.current) throw new Error("Conversation changed.");
        const last = turns.at(-1)?.response;
        const lastSearch = [...turns].reverse().find(t => t.response.plan.intent === "new_search")?.query || "";
        const restored = results.length || last?.needs_clarification ? await restoreSearch(results.map(r => r.record.id),
          last?.comparison?.record_ids || [], lastSearch,
          last?.needs_clarification ? last.name_resolution_query || turns.at(-1)!.query : "") : "";
        if (epoch !== searchEpoch.current) throw new Error("Conversation changed.");
        needsRestore.current = false;
        setSessionId(restored);
        return restored;
      };
      if (needsRestore.current && nextAction !== "new_search") contextId = await restoreContext();
      const response = await searchWithRecovery(submitted, contextId,
        { action: nextAction, selected_record_ids: ids, name_choices: nameChoices }, restoreContext,
        () => epoch === searchEpoch.current);
      if (epoch !== searchEpoch.current) return;
      needsRestore.current = false;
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
      if (epoch !== searchEpoch.current) return;
      const message = reason instanceof Error ? reason.message : "Unable to reach Compass. Please try again.";
      setError(message === "Failed to fetch" ? "Compass is unavailable right now. Your conversation is still here; please try again." : message);
    } finally { if (epoch === searchEpoch.current) { inFlight.current = false; setPending(null); } }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void send(query, action);
  }

  function toggleSelection(id: string) {
    setSelectedIds((previous) => previous.includes(id) ? previous.filter((item) => item !== id) : previous.length < 4 ? [...previous, id] : previous);
  }

  async function newConversation() {
    if (inFlight.current || switching) return;
    setSwitching(true);
    try { await persistCurrent(); } catch { setSwitching(false); return; }
    setHistoryId(crypto.randomUUID()); needsRestore.current = false;
    setTurns([]); setResults([]); setSelectedIds([]); setSessionId(""); setQuery(""); setError(""); setAction("auto");
    setSwitching(false);
    input.current?.focus();
  }

  const selected = results.filter(({ record }) => selectedIds.includes(record.id));
  const latest = turns.at(-1)?.response;
  const loading = !!pending || switching;
  return <div className="content-page ask-workspace">
    <header className="workspace-heading"><div><p className="eyebrow">YOUR CURIOSITY. A CLEARER DIRECTION.</p><h1>Ask Compass</h1><p>Find people and opportunities. Compare your options. Keep exploring.</p></div><button className="workspace-reset" onClick={newConversation} disabled={loading || !ready}><Plus size={17} />New conversation</button></header>

    <div className="search-note" role="status" aria-live="polite">
      {!ready ? "Loading conversations…" : saveStatus === "conflict" ? "Not saved — another tab changed this conversation."
        : saveStatus === "error" ? "Save failed. Your changes are still in this tab."
        : saveStatus === "saving" ? "Saving…" : unsaved ? "Unsaved changes…" : owner ? "Saved to your account" : "Saved in this browser"}
      {(saveStatus === "error" || (unsaved && saveStatus !== "conflict")) && <button type="button" disabled={loading} onClick={() => void persistCurrent().catch(() => undefined)}>Retry save</button>}
      {(saveStatus === "conflict" || saveStatus === "error") && <><button type="button" disabled={loading} onClick={() => void keepCopy()}>Keep draft as a copy</button><button type="button" disabled={loading} onClick={() => void reloadLatest()}>Reload latest</button></>}
    </div>
    <details className="conversation-history"><summary>Conversation history ({history.filter(r => !r.archived).length})</summary>
      <p>{owner ? "Saved to your account and available on your other devices." : "Saved in this browser. Sign in to move browser conversations into your account."} Up to {MAX_CONVERSATION_TURNS} recent questions per conversation.</p>
      <label><input type="checkbox" checked={showArchived} onChange={e => setShowArchived(e.target.checked)} /> Show archived conversations</label>
      <ul>{history.filter(r => r.archived === showArchived).map(entry => <li key={entry.id}>
        <button disabled={loading || !ready || entry.id === historyId || entry.archived} onClick={() => void openConversation(entry.id)} aria-current={entry.id === historyId ? "true" : undefined}>{entry.title}</button>
        <time dateTime={entry.updatedAt}>{new Date(entry.updatedAt).toLocaleDateString()}</time>
        <button disabled={loading || !ready} onClick={() => void archiveConversation(entry)}>{entry.archived ? "Restore" : "Archive"}</button>
      </li>)}</ul>
      {!history.some(r => r.archived === showArchived) && <p>No conversations here yet.</p>}
    </details>
    {historyError && <div role="alert" className="error-box">{historyError}</div>}

    {!turns.length && !pending && <section className="compass-welcome" aria-label="Start exploring">
      <div className="welcome-lead"><span className="welcome-icon"><Compass size={28} /></span><div><h2>One question is just the beginning.</h2><p>Search across faculty, events, and career resources. Then select results to compare them side by side or find something similar.</p></div></div>
      <div className="workspace-examples">{examples.map(({ icon: Icon, label, query: example, hint }) => <button key={label} disabled={!ready} onClick={() => { setQuery(example); input.current?.focus(); }}><Icon size={21} /><strong>{label}<ArrowUpRight size={16} /></strong><span>{hint}</span></button>)}</div>
      <div className="workspace-steps"><span><b>1</b> Search in your own words</span><span><b>2</b> Select 2–4 results to compare</span><span><b>3</b> Refine or discover more</span></div>
    </section>}

    {turns.length > 0 && <section className="workspace-transcript" aria-label="Your conversation">
      <div className="conversation-heading"><h2>Your conversation</h2><span>{owner ? "Account conversation" : "Browser conversation"} · {turns.length} {turns.length === 1 ? "question" : "questions"}</span></div>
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
        <div className="workspace-input"><Search size={20} /><textarea id="compass-question" onKeyDown={submitOnEnter} disabled={switching} ref={input} value={query} onChange={(event) => setQuery(event.target.value)} placeholder={action === "refine" ? "For example: focus on natural language processing" : turns.length ? "Ask a follow-up, compare by a specific topic, or start a new search…" : "Search for professors, topics, events, or career resources…"} rows={2} maxLength={4000} /><button type="submit" disabled={loading || !ready || !query.trim()} aria-label={action === "refine" ? "Refine results" : "Send question"}>{loading ? <LoaderCircle size={21} className="spin" /> : <ArrowUp size={21} />}</button></div>
        <div className="composer-note"><span><ShieldCheck size={13} /> Answers grounded in catalog sources</span><span>{turns.length ? "Your conversation stays here as you explore." : "Try a name, an interest, or a question."}</span></div>
      </form>
    </div>
  </div>;
}
