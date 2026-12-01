/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

"use client";

import type { SearchResponse } from "@/lib/types";
import { safeSourceUrl } from "@/lib/compass-conversation";

type Props = {
  response: SearchResponse;
  disabled?: boolean;
  onChoose?: (mentionId: string, recordId: string, name: string, input: string) => void;
};

export function NameResolutionPanel({ response, disabled = false, onChoose }: Props) {
  const rows = (response.name_resolutions || []).filter((row) => row.status !== "exact");
  if (!rows.length) return null;
  return <div className="name-resolution-panel" aria-label="Professor name matching">
    {rows.map((row) => <section key={row.mention_id} className={`name-resolution name-${row.status}`}>
      {row.status === "corrected" && <p>Showing results for <strong>{row.matched_name}</strong> — matched from “{row.input_text}”.</p>}
      {row.status === "confirmed" && <p>Using <strong>{row.matched_name}</strong> for “{row.input_text}”, as you selected.</p>}
      {row.status === "not_found" && <p>I couldn’t find “<strong>{row.input_text}</strong>” in this catalog. Check the spelling or try a fuller name.</p>}
      {row.status === "ambiguous" && <>
        <h3>Who did you mean by “{row.input_text}”?</h3>
        <p>Choose a professor to continue your original request. You can also type their full name.</p>
        <div className="name-candidates">{row.candidates.map((person) => {
          const url = safeSourceUrl(person.source_url);
          return <div key={person.record_id} className="name-candidate">
            <button type="button" disabled={disabled || !onChoose} onClick={() => onChoose?.(row.mention_id, person.record_id, person.title, row.input_text)}>
              <strong>{person.title}</strong><span>{person.department || "Emory faculty"}</span><span className="candidate-action">Use this professor →</span>
            </button>
            {url && <a href={url} target="_blank" rel="noreferrer" aria-label={`View official profile for ${person.title}`}>View official profile ↗</a>}
          </div>;
        })}</div>
      </>}
    </section>)}
  </div>;
}
