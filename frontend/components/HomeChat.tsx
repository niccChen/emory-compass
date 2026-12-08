/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowUp, ArrowUpRight, CheckCheck, GitCompareArrows, LoaderCircle, RotateCcw } from "lucide-react";
import { searchWithRecovery, restoreSearch } from "@/lib/api";
import { submitOnEnter } from "@/lib/submit-on-enter";
import type { SearchResponse } from "@/lib/types";
import { OpportunityCard } from "@/components/OpportunityCard";
import { CompassAnswer } from "@/components/CompassAnswer";
import { getWorkingResults, saveConversation, saveConversationHandoff, MAX_CONVERSATION_TURNS, type Conversation } from "@/lib/compass-conversation";
import { CAPTURE_GUEST_CHAT, ConversationConflictError, readGuestHistory, writeGuestHistory, writeHistory } from "@/lib/conversation-history";
import { supabase } from "@/lib/supabase";
import { NameResolutionPanel } from "@/components/NameResolutionPanel";
import { SearchDetails, SearchNotes, SearchRecovery } from "@/components/SearchGuidance";
import type { SearchAction } from "@/lib/types";

const prompts = [
  { label: "Find a research mentor", query: "Find Emory faculty working on artificial intelligence and natural language processing." },
  { label: "Discover career events", query: "Show upcoming Emory career events and workshops." },
  { label: "Explore internship resources", query: "Where can I find internship resources and Handshake at Emory?" },
];

function CitedAnswer({ response }: { response: SearchResponse }) {
  return <div className="home-chat-answer"><CompassAnswer response={response} /></div>;
}

function hasUnsavedChanges(snapshot: Conversation, savedFingerprint: string): boolean {
  return Boolean(snapshot.turns.length || snapshot.draft.trim() || savedFingerprint)
    && JSON.stringify(snapshot) !== savedFingerprint;
}

export function HomeChat() {
  const [query, setQuery] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [turns, setTurns] = useState<Array<{ query: string; response: SearchResponse }>>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const input = useRef<HTMLTextAreaElement>(null);
  const [owner, setOwner] = useState<string | null>(null);
  const ownerEpoch = useRef(0);
  const ownerRef = useRef<string | null | undefined>(undefined);
  const historyId = useRef("");
  const [saveStatus, setSaveStatus] = useState<"saved" | "saving" | "error" | "conflict">("saved");
  const [renderedFingerprint, setRenderedFingerprint] = useState("");
  const savedFingerprint = useRef("");
  const saveQueue = useRef<Promise<unknown>>(Promise.resolve());
  const liveSnapshot = useRef({ sessionId, turns, draft: query, selectedIds: [] as string[], results: getWorkingResults(turns) });
  liveSnapshot.current = { sessionId, turns, draft: query, selectedIds: [], results: getWorkingResults(turns) };
  function markSaved(fingerprint: string) {
    savedFingerprint.current = fingerprint;
    setRenderedFingerprint(fingerprint);
    setSaveStatus("saved");
  }
  function captureGuest() {
    const snapshot = liveSnapshot.current;
    if (ownerRef.current !== null || (!snapshot.turns.length && !snapshot.draft.trim() && !savedFingerprint.current)) return;
    historyId.current ||= crypto.randomUUID();
    saveConversation(snapshot);
    writeGuestHistory(historyId.current, snapshot);
    sessionStorage.setItem("compass.home.guest.active", historyId.current);
    markSaved(JSON.stringify(snapshot));
  }
  useEffect(() => {
    let previous: string | null | undefined;
    const activate = (user: string | null) => {
      if (previous === user) return;
      if (previous === null && user) { try { captureGuest(); } catch { /* Retained browser/rescue copy can be retried. */ } }
      ownerEpoch.current++;
      if (previous !== undefined) { setTurns([]); setSessionId(""); setQuery(""); setError(""); setLoading(false); historyId.current = ""; markSaved(""); }
      ownerRef.current = user;
      if (!user) {
        try {
          const storedId = sessionStorage.getItem("compass.home.guest.active");
          const saved = storedId ? readGuestHistory(storedId) : null;
          historyId.current = saved ? storedId! : crypto.randomUUID();
          if (saved) { setTurns(saved.turns); setSessionId(saved.sessionId); setQuery(saved.draft); }
        } catch { setError("Browser history could not be read. Keep this tab open."); }
      }
      previous = user; setOwner(user);
    };
    const listener = supabase?.auth.onAuthStateChange((_event, session) => activate(session?.user.id || null));
    if (!supabase) activate(null);
    const capture = (event: Event) => {
      try { captureGuest(); }
      catch { event.preventDefault(); setError("Your browser conversation could not be saved. Keep this tab open and try again."); }
    };
    window.addEventListener(CAPTURE_GUEST_CHAT, capture);
    return () => { listener?.data.subscription.unsubscribe(); window.removeEventListener(CAPTURE_GUEST_CHAT, capture); };
  }, []);
  async function persistHome(asCopy = false) {
    const snapshot = liveSnapshot.current, who = ownerRef.current, epoch = ownerEpoch.current;
    if (who === undefined || (!snapshot.turns.length && !snapshot.draft.trim() && !savedFingerprint.current)) return;
    const fingerprint = JSON.stringify(snapshot);
    if (!asCopy && fingerprint === savedFingerprint.current) return;
    if (asCopy) historyId.current = crypto.randomUUID();
    historyId.current ||= crypto.randomUUID();
    const id = historyId.current;
    setSaveStatus("saving");
    const operation = saveQueue.current.catch(() => undefined).then(() => writeHistory(who, id, snapshot));
    saveQueue.current = operation;
    try {
      await operation;
      if (epoch === ownerEpoch.current && id === historyId.current) {
        markSaved(fingerprint);
      }
    } catch (reason) {
      if (epoch === ownerEpoch.current) setSaveStatus(reason instanceof ConversationConflictError ? "conflict" : "error");
    }
  }
  useEffect(() => {
    if (!owner && ownerRef.current === null) {
      try { captureGuest(); }
      catch { setSaveStatus("error"); setError("Your browser conversation could not be saved. Keep this tab open and try again."); }
      return;
    }
    const timer = setTimeout(() => { void persistHome(); }, 600);
    return () => clearTimeout(timer);
  }, [owner, sessionId, turns, query]);
  const homeDirty = hasUnsavedChanges(liveSnapshot.current, renderedFingerprint);
  useEffect(() => {
    if (!homeDirty && !loading) return;
    const shouldBlock = () => loading || hasUnsavedChanges(liveSnapshot.current, savedFingerprint.current);
    const leaving = (event: BeforeUnloadEvent) => {
      if (!shouldBlock()) return;
      event.preventDefault(); event.returnValue = "";
    };
    const navigate = (event: MouseEvent) => {
      const link = (event.target as Element)?.closest?.("a");
      if (!link || link.target === "_blank" || link.origin !== location.origin || link.pathname === location.pathname || !shouldBlock()) return;
      event.preventDefault(); event.stopPropagation();
      setError("Your latest changes are not saved yet. Save or keep a copy before leaving this page.");
      if (saveStatus !== "conflict") void persistHome();
    };
    window.addEventListener("beforeunload", leaving);
    document.addEventListener("click", navigate, true);
    return () => { window.removeEventListener("beforeunload", leaving); document.removeEventListener("click", navigate, true); };
  }, [homeDirty, loading, query, turns, sessionId, saveStatus]);

  function handoff(compare = false): boolean {
    if (!turns.length && !query) return true;
    const results = getWorkingResults(turns);
    const snapshot = { sessionId, turns, draft: query, results, selectedIds: compare ? results.slice(0, 2).map(({ record }) => record.id) : [] };
    if (!owner) {
      try { historyId.current ||= crypto.randomUUID(); writeGuestHistory(historyId.current, snapshot); saveConversation(snapshot); }
      catch { setError("Your browser conversation could not be saved. Keep this tab open and try again."); return false; }
    }
    if (owner && (homeDirty || saveStatus === "saving")) { void persistHome(); setError("Saving your conversation. Please open the workspace again once saved."); return false; }
    saveConversationHandoff(owner, snapshot, historyId.current || undefined);
    return true;
  }

  async function send(question: string, nameChoices?: Record<string, string>, displayQuestion?: string, action: SearchAction = "auto") {
    question = question.trim();
    if (!question || loading) return;
    setLoading(true);
    const epoch = ownerEpoch.current;
    setError("");
    try {
      const restoreContext = async () => {
        if (epoch !== ownerEpoch.current) throw new Error("Conversation changed.");
        const last = turns.at(-1)?.response;
        const results = getWorkingResults(turns);
        const lastSearch = [...turns].reverse().find(t => t.response.plan.intent === "new_search")?.query || "";
        const restored = await restoreSearch(results.map(r => r.record.id), last?.comparison?.record_ids || [],
          lastSearch, last?.needs_clarification ? last.name_resolution_query || turns.at(-1)!.query : "");
        if (epoch !== ownerEpoch.current) throw new Error("Conversation changed.");
        setSessionId(restored);
        return restored;
      };
      const response = await searchWithRecovery(question, sessionId, { name_choices: nameChoices, action },
        restoreContext, () => epoch === ownerEpoch.current);
      if (epoch !== ownerEpoch.current) return;
      setSessionId(response.session_id);
      setTurns((previous) => [...previous, { query: displayQuestion || question, response }].slice(-MAX_CONVERSATION_TURNS));
      if (!nameChoices) setQuery((draft) => draft.trim() === question ? "" : draft);
    } catch (reason) {
      if (epoch !== ownerEpoch.current) return;
      setError(reason instanceof Error ? reason.message : "Unable to reach Compass. Please try again.");
    } finally {
      if (epoch === ownerEpoch.current) setLoading(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void send(query);
  }

  return (
    <section className="home-chat" aria-label="Chat with Compass">
      <header className="home-chat-header">
        <div className="guide-avatar"><Image src="/dooley-chibi-black.png" alt="" width={1254} height={1254} sizes="125px" /></div>
        <div><h2>Meet your Compass.</h2><p>Your academic &amp; career guide</p></div>
        {turns.length > 0 && <button className="chat-reset" disabled={loading || homeDirty || saveStatus === "saving"} aria-label="Start a new conversation" title="New conversation" onClick={() => { historyId.current = crypto.randomUUID(); markSaved(""); sessionStorage.removeItem("compass.home.guest.active"); setTurns([]); setSessionId(""); setError(""); }}><RotateCcw size={17} /></button>}
      </header>
      <div className="home-chat-body">
        <div className="chat-intro"><span className="chat-label">COMPASS</span><h3>Where would you<br />like to go next?</h3><p>Tell me what you&apos;re curious about. I&apos;ll help you find faculty, events, and career resources, with sources you can check.</p></div>
        {turns.length === 0 && <div className="starter-prompts"><p>A FEW PLACES TO START</p>{prompts.map((prompt) => <button key={prompt.label} onClick={() => { setQuery(prompt.query); input.current?.focus(); }}>{prompt.label}<ArrowUpRight size={16} /></button>)}</div>}
        <div className="home-chat-transcript" aria-live="polite" aria-relevant="additions">
          {turns.map(({ query: question, response }, index) => <article className="home-chat-turn" key={index}>
            <p className="user-bubble">{question}</p>
            <span className="chat-label">COMPASS</span>
            <NameResolutionPanel response={response} disabled={loading || index !== turns.length - 1} onChoose={(mentionId, recordId, name, original) => void send(response.name_resolution_query || question, { [mentionId]: recordId }, `Use ${name} for “${original}”`)} />
            <CitedAnswer response={response} />
            {!response.needs_clarification && response.evidence.length > 0 && <><div className={`verification-row verification-${response.verification.status}`}><CheckCheck size={16} /><strong>{response.verification.status.replaceAll("_", " ")}</strong><span>{response.verification.mode} check</span></div>
            <p className="chat-verification-reason">{response.verification.reason}</p></>}
            <SearchNotes response={response} />
            <SearchRecovery response={response} disabled={loading || index !== turns.length - 1} onSearch={(question) => void send(question, undefined, undefined, "new_search")} />
            <div className="chat-source-list">{response.evidence.filter((evidence, number, all) => all.findIndex((item) => item.source_url === evidence.source_url) === number).map((evidence) => <a key={evidence.source_url} href={evidence.source_url} target="_blank" rel="noreferrer">{evidence.source_name}<ArrowUpRight size={12} /></a>)}</div>
            {response.results.length > 0 && <details className="chat-result-details"><summary>Explore and save {response.results.length} results</summary>{response.results.map((result) => <OpportunityCard key={result.record.id} record={result.record} />)}</details>}
            {index === turns.length - 1 && response.results.length >= 2 && <Link className="home-compare-link" href="/ask" onClick={event => { if (!handoff(true)) event.preventDefault(); }}><GitCompareArrows size={16} />Compare these results<ArrowUpRight size={14} /></Link>}
            {response.alignment.length > 0 && <details className="chat-result-details"><summary>Supporting evidence</summary>{response.alignment.map((item, number) => <div key={number}><strong>{item.requirement_text}</strong><blockquote>{item.evidence}</blockquote><a href={item.source_url} target="_blank" rel="noreferrer">Original source</a></div>)}</details>}
            {!response.needs_clarification && <SearchDetails response={response} />}
          </article>)}
          {loading && <p className="chat-loading" role="status"><LoaderCircle size={16} /> Searching sources and checking the evidence...</p>}
          {error && <div className="error-box" role="alert">{error}</div>}
        </div>
      </div>
      <div role="status" className="search-note">
        {saveStatus === "conflict" ? "Not saved — this conversation changed elsewhere." : saveStatus === "error" ? "Save failed. Keep this page open." : saveStatus === "saving" ? "Saving…" : homeDirty ? "Unsaved changes…" : owner ? "Saved to your account" : "Saved in this browser"}
        {saveStatus === "error" && <button onClick={() => void persistHome()}>Retry save</button>}
        {saveStatus === "conflict" && <button onClick={() => void persistHome(true)}>Keep draft as a copy</button>}
      </div>
      <form onSubmit={submit} className="home-chat-form">
        <label className="sr-only" htmlFor="home-question">Your question for Compass</label>
        <div className="home-chat-input"><textarea id="home-question" onKeyDown={submitOnEnter} ref={input} value={query} onChange={(event) => setQuery(event.target.value)} placeholder={turns.length ? "Ask a follow-up question..." : "I'm interested in research on..."} rows={2} maxLength={4000} /><button type="submit" disabled={loading || !query.trim()} aria-label="Send question">{loading ? <LoaderCircle size={19} className="spin" /> : <ArrowUp size={21} />}</button></div>
        <div className="chat-input-note"><span><CheckCheck size={13} /> Answers with source evidence</span><Link href="/ask" onClick={event => { if (!handoff()) event.preventDefault(); }}>Full workspace <ArrowUpRight size={12} /></Link></div>
      </form>
    </section>
  );
}
