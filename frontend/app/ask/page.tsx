"use client";

import { FormEvent, Fragment, useState } from "react";
import { ArrowUp, Bot, ShieldCheck } from "lucide-react";
import { searchCompass } from "@/lib/api";
import type { SearchResponse } from "@/lib/types";
import { OpportunityCard } from "@/components/OpportunityCard";

const examples = [
  "Find Computer Science professors working on natural language processing",
  "Show upcoming career events related to consulting",
  "Where should I look for internships through Emory?",
];

function AnswerText({ response }: { response: SearchResponse }) {
  const sources = new Set(response.evidence.map((item) => item.source_url));
  const parts = response.answer.split(/(\[[^\]\n]+\]\(https?:\/\/[^\s)]+\))/g);
  return <div className="agent-answer">{parts.map((part, index) => {
    const match = part.match(/^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/);
    return match && sources.has(match[2])
      ? <a key={index} href={match[2]} target="_blank" rel="noreferrer">{match[1]}</a>
      : <Fragment key={index}>{part}</Fragment>;
  })}</div>;
}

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
        <p>Find relevant records, compare your requirements with source passages, and inspect the evidence behind each answer.</p>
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
          <div className={`verification-row verification-${response.verification.status}`}><ShieldCheck size={18} /><strong>{response.verification.status.replaceAll("_", " ")}</strong><span>{response.verification.reason}</span></div>
          <p className="plan-note">{response.verification.mode === "llm" ? "AI evidence review. Open the sources to confirm important details." : "Heuristic evidence check. This answer has not received semantic review by an LLM."}</p>
          <AnswerText response={response} />
          {response.warnings.length > 0 && <aside className="agent-notices" aria-label="Search limitations">{response.warnings.map((warning) => <p key={warning}>{warning}</p>)}</aside>}
          {response.evidence.length > 0 && <div className="evidence-links"><h2>Sources used in this answer</h2>{response.evidence.map((item) => <a key={`${item.record_id}-${item.source}`} href={item.source_url} target="_blank" rel="noreferrer">{item.record_id} · {item.source}</a>)}</div>}
          {response.alignment.length > 0 && <details className="alignment-panel" open><summary>Your requirements and supporting passages</summary><div className="alignment-scroll"><table><thead><tr><th>Requirement</th><th>Result / source</th><th>Passage</th><th>Evidence check</th></tr></thead><tbody>{response.alignment.map((row) => <tr key={`${row.record_id}-${row.requirement_label}`}><td>{row.requirement_text}</td><td><a href={row.source_url} target="_blank" rel="noreferrer">{response.results.find((item) => item.record.id === row.record_id)?.record.title || row.record_id}</a><small>{row.source}</small></td><td>{row.evidence}</td><td><strong>{row.verification.replaceAll("_", " ")}</strong><small>{row.verification_reason}</small><small>{row.verification_mode === "llm" ? "AI review" : "Lexical check"}</small></td></tr>)}</tbody></table></div></details>}
          <details className="trace-panel"><summary>How this answer was produced</summary><ol>{response.trace.map((step) => <li key={step.stage}><strong>{step.stage}</strong> · {step.mode}<p>{step.detail}</p></li>)}</ol></details>
          <div className="card-grid">{response.results.map((item) => <OpportunityCard record={item.record} key={item.record.id} />)}</div>
        </section>
      )}
    </div>
  );
}
