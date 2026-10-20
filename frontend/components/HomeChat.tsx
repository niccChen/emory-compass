"use client";

import Image from "next/image";
import Link from "next/link";
import { Fragment, useRef, useState, type FormEvent } from "react";
import { ArrowUp, ArrowUpRight, CheckCheck, LoaderCircle, RotateCcw } from "lucide-react";
import { searchCompass } from "@/lib/api";
import type { SearchResponse } from "@/lib/types";
import { OpportunityCard } from "@/components/OpportunityCard";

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

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = query.trim();
    if (!question || loading) return;
    setLoading(true);
    setError("");
    try {
      const response = await searchCompass(question, sessionId);
      setSessionId(response.session_id);
      setTurns((previous) => [...previous, { query: question, response }]);
      setQuery("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to reach Compass. Please try again.");
    } finally {
      setLoading(false);
    }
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
            <CitedAnswer response={response} />
            <div className={`verification-row verification-${response.verification.status}`}><CheckCheck size={16} /><strong>{response.verification.status.replaceAll("_", " ")}</strong><span>{response.verification.mode} check</span></div>
            <p className="chat-verification-reason">{response.verification.reason}</p>
            {response.warnings.length > 0 && <div className="agent-notices">{response.warnings.map((warning) => <p key={warning}>{warning}</p>)}</div>}
            <div className="chat-source-list">{response.evidence.filter((evidence, number, all) => all.findIndex((item) => item.source_url === evidence.source_url) === number).map((evidence) => <a key={evidence.source_url} href={evidence.source_url} target="_blank" rel="noreferrer">{evidence.source_name}<ArrowUpRight size={12} /></a>)}</div>
            {response.results.length > 0 && <details className="chat-result-details"><summary>Explore and save {response.results.length} results</summary>{response.results.map((result) => <OpportunityCard key={result.record.id} record={result.record} />)}</details>}
            <details className="chat-result-details"><summary>Evidence alignment &amp; agent process</summary>{response.alignment.map((item, number) => <div key={number}><strong>{item.requirement_text}</strong><blockquote>{item.evidence}</blockquote><a href={item.source_url} target="_blank" rel="noreferrer">Original source</a></div>)}<ol>{response.trace.map((stage) => <li key={stage.stage}><strong>{stage.stage}</strong>: {stage.detail}</li>)}</ol></details>
          </article>)}
          {loading && <p className="chat-loading" role="status"><LoaderCircle size={16} /> Searching sources and checking the evidence...</p>}
          {error && <div className="error-box" role="alert">{error}<br />Check that the Compass backend is running, then try again.</div>}
        </div>
      </div>
      <form onSubmit={submit} className="home-chat-form">
        <label className="sr-only" htmlFor="home-question">Your question for Compass</label>
        <div className="home-chat-input"><textarea id="home-question" ref={input} value={query} onChange={(event) => setQuery(event.target.value)} placeholder={turns.length ? "Ask a follow-up question..." : "I'm interested in research on..."} rows={2} maxLength={4000} /><button type="submit" disabled={loading || !query.trim()} aria-label="Send question">{loading ? <LoaderCircle size={19} className="spin" /> : <ArrowUp size={21} />}</button></div>
        <div className="chat-input-note"><span><CheckCheck size={13} /> Answers with source evidence</span><Link href="/ask">Full workspace <ArrowUpRight size={12} /></Link></div>
      </form>
    </section>
  );
}
