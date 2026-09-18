"use client";

import { FormEvent, useState } from "react";
import { ArrowUp, Bot, ShieldCheck } from "lucide-react";
import { searchCompass } from "@/lib/api";
import type { SearchResponse } from "@/lib/types";
import { OpportunityCard } from "@/components/OpportunityCard";

const examples = [
  "Find Computer Science professors working on natural language processing",
  "Show upcoming career events related to consulting",
  "Where should I look for internships through Emory?",
];

export default function AskPage() {
  const [query, setQuery] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [response, setResponse] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submit(event?: FormEvent) {
    event?.preventDefault();
    if (!query.trim() || loading) return;
    setLoading(true); setError("");
    try {
      const data = await searchCompass(query, sessionId);
      setSessionId(data.session_id); setResponse(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed.");
    } finally { setLoading(false); }
  }

  return (
    <div className="content-page ask-page">
      <header className="page-heading">
        <p className="eyebrow">Ask in your own words</p>
        <h1>Ask Compass</h1>
        <p>The assistant searches verified records first, then explains the results with official sources.</p>
      </header>
      <div className="example-row">{examples.map((example) => <button key={example} onClick={() => setQuery(example)}>{example}</button>)}</div>
      <form className="ask-box" onSubmit={submit}>
        <Bot size={22} />
        <textarea value={query} onChange={(event) => setQuery(event.target.value)} placeholder="What are you hoping to find?" rows={2} />
        <button type="submit" aria-label="Search" disabled={loading}><ArrowUp size={19} /></button>
      </form>
      {loading && <div className="agent-status">Planning → searching verified sources → checking evidence...</div>}
      {error && <div className="error-box">{error}</div>}
      {response && (
        <section className="agent-response">
          <div className="verification-row"><ShieldCheck size={18} /><strong>{response.verification.status}</strong><span>{response.verification.reason}</span></div>
          <p className="agent-answer">{response.answer}</p>
          <div className="trace-line">Intent: {response.plan.intent} · Action: {response.plan.action}</div>
          <div className="card-grid">{response.results.map((item) => <OpportunityCard record={item.record} key={item.record.id} />)}</div>
        </section>
      )}
    </div>
  );
}

