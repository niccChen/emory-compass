"use client";

import Image from "next/image";
import Link from "next/link";
import { Fragment, useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowUp, ArrowUpRight, CheckCheck, GitCompareArrows, LoaderCircle, RotateCcw } from "lucide-react";
import { searchCompass } from "@/lib/api";
import type { SearchResponse } from "@/lib/types";
import { OpportunityCard } from "@/components/OpportunityCard";
import { getWorkingResults, saveConversation, saveConversationHandoff } from "@/lib/compass-conversation";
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
  const sources = new Set(response.evidence.map((item) => item.source_url));
  return <div className="home-chat-answer">{response.answer.split(/(\[[^\]\n]+\]\(https?:\/\/[^\s)]+\))/g).map((part, index) => {
    const match = part.match(/^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/);
    return match && sources.has(match[2])
      ? <a key={index} href={match[2]} target="_blank" rel="noreferrer">{match[1]}</a>
      : <Fragment key={index}>{part}</Fragment>;
  })}</div>;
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
  useEffect(() => {
    let previous: string | null | undefined;
    const listener = supabase?.auth.onAuthStateChange((_event, session) => {
      const user = session?.user.id || null;
      if (previous !== undefined && previous !== user) {
        ownerEpoch.current++; setTurns([]); setSessionId(""); setQuery(""); setError(""); setLoading(false);
      }
      previous = user; setOwner(user);
    });
    return () => listener?.data.subscription.unsubscribe();
  }, []);

  function handoff(compare = false) {
    if (!turns.length && !query) return;
    const results = getWorkingResults(turns);
    const snapshot = { sessionId, turns, draft: query, results, selectedIds: compare ? results.slice(0, 2).map(({ record }) => record.id) : [] };
    if (!owner) saveConversation(snapshot);
    saveConversationHandoff(owner, snapshot);
  }

  async function send(question: string, nameChoices?: Record<string, string>, displayQuestion?: string, action: SearchAction = "auto") {
    question = question.trim();
    if (!question || loading) return;
    setLoading(true);
    const epoch = ownerEpoch.current;
    setError("");
    try {
      const response = await searchCompass(question, sessionId, { name_choices: nameChoices, action });
      if (epoch !== ownerEpoch.current) return;
      setSessionId(response.session_id);
      setTurns((previous) => [...previous, { query: displayQuestion || question, response }]);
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
        {turns.length > 0 && <button className="chat-reset" disabled={loading} aria-label="Start a new conversation" title="New conversation" onClick={() => { setTurns([]); setSessionId(""); setError(""); }}><RotateCcw size={17} /></button>}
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
            {index === turns.length - 1 && response.results.length >= 2 && <Link className="home-compare-link" href="/ask" onClick={() => handoff(true)}><GitCompareArrows size={16} />Compare these results<ArrowUpRight size={14} /></Link>}
            {response.alignment.length > 0 && <details className="chat-result-details"><summary>Supporting evidence</summary>{response.alignment.map((item, number) => <div key={number}><strong>{item.requirement_text}</strong><blockquote>{item.evidence}</blockquote><a href={item.source_url} target="_blank" rel="noreferrer">Original source</a></div>)}</details>}
            {!response.needs_clarification && <SearchDetails response={response} />}
          </article>)}
          {loading && <p className="chat-loading" role="status"><LoaderCircle size={16} /> Searching sources and checking the evidence...</p>}
          {error && <div className="error-box" role="alert">{error}<br />Check that the Compass backend is running, then try again.</div>}
        </div>
      </div>
      <form onSubmit={submit} className="home-chat-form">
        <label className="sr-only" htmlFor="home-question">Your question for Compass</label>
        <div className="home-chat-input"><textarea id="home-question" ref={input} value={query} onChange={(event) => setQuery(event.target.value)} placeholder={turns.length ? "Ask a follow-up question..." : "I'm interested in research on..."} rows={2} maxLength={4000} /><button type="submit" disabled={loading || !query.trim()} aria-label="Send question">{loading ? <LoaderCircle size={19} className="spin" /> : <ArrowUp size={21} />}</button></div>
        <div className="chat-input-note"><span><CheckCheck size={13} /> Answers with source evidence</span><Link href="/ask" onClick={() => handoff()}>Full workspace <ArrowUpRight size={12} /></Link></div>
      </form>
    </section>
  );
}
