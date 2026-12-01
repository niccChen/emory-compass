/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import Link from "next/link";
import type { SearchResponse } from "@/lib/types";

function technicalWarning(warning: string): boolean {
  return warning.startsWith("The reranker uses illustrative") || warning.startsWith("LLM ");
}

export function SearchNotes({ response }: { response: SearchResponse }) {
  const visible = response.warnings.filter((warning) => !technicalWarning(warning));
  const aiUnavailable = response.warnings.some((warning) => warning.startsWith("LLM "));
  return <>
    {aiUnavailable && response.results.length > 0 && <p className="catalog-coverage-note">AI review wasn’t available for every step; some checks used basic matching.</p>}
    {visible.length > 0 && <aside className="agent-notices" aria-label="Search notes">{visible.map((warning) => <p key={warning}>{warning}</p>)}</aside>}
  </>;
}

export function SearchDetails({ response }: { response: SearchResponse }) {
  if (!response.warnings.length && !response.trace.length) return null;
  return <details className="trace-panel search-technical-details">
    <summary>Search details</summary>
    <p>Compass covers selected Emory resources. Catalog summaries may paraphrase sources; check the original pages for current details.</p>
    {response.warnings.length > 0 && <div className="technical-search-notes"><h3>Technical notes</h3>{response.warnings.map((warning) => <p key={warning}>{warning}</p>)}</div>}
    {response.trace.length > 0 && <ol>{response.trace.map((step, index) => <li key={`${step.stage}-${index}`}><strong>{step.stage}</strong><p>{step.detail}</p></li>)}</ol>}
  </details>;
}

export function SearchRecovery({ response, disabled = false, onSearch }: {
  response: SearchResponse; disabled?: boolean; onSearch?: (query: string) => void;
}) {
  if (response.results.length || response.needs_clarification) return null;
  const suggestions = response.suggested_searches || [];
  return <section className="search-recovery" aria-label="Ways to continue searching">
    <h3>{suggestions.length ? "Try another direction" : "Keep exploring"}</h3>
    {suggestions.length > 0 && <>
      <p>Choose a broader search. A related direction may not cover your original topic.</p>
      <div className="search-suggestions">{suggestions.map((suggestion) => <button type="button" key={suggestion.query}
        disabled={disabled || !onSearch} title={suggestion.explanation} onClick={() => onSearch?.(suggestion.query)}>
        <strong>{suggestion.label} <span aria-hidden="true">↗</span></strong><span>{suggestion.explanation}</span>
      </button>)}</div>
    </>}
    <Link href="/explore">Explore the catalog <span aria-hidden="true">→</span></Link>
  </section>;
}
