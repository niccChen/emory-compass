/*
 * THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
 * A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
 * - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
 */

import { Fragment, type ReactNode } from "react";
import type { SearchResponse } from "@/lib/types";
import { safeSourceUrl } from "@/lib/compass-conversation";

function inlineText(text: string, sources: Set<string>, labels: Map<string, string>, nested = false): ReactNode {
  return text.split(/(\[[^\]\n]+\]\([^\s)]+\)|\*\*[^*\n]+\*\*|`[^`\n]+`|https?:\/\/[^\s<>]+)/g).map((part, index) => {
    const link = part.match(/^\[([^\]]+)\]\(([^\s)]+)\)$/);
    if (link) {
      const href = safeSourceUrl(link[2]);
      return href && sources.has(href)
        ? <a key={index} href={href} target="_blank" rel="noreferrer">{labels.get(link[1]) || link[1]}</a>
        : <Fragment key={index}>{link[1]}</Fragment>;
    }
    if (part.startsWith("**") && part.endsWith("**")) return <strong key={index}>{nested ? part.slice(2, -2) : inlineText(part.slice(2, -2), sources, labels, true)}</strong>;
    if (/^https?:\/\//.test(part)) {
      const clean = part.replace(/[.,;!?]+$/, "");
      const href = safeSourceUrl(clean);
      if (href && sources.has(href)) return <Fragment key={index}><a href={href} target="_blank" rel="noreferrer">{clean}</a>{part.slice(clean.length)}</Fragment>;
    }
    return <Fragment key={index}>{part.replace(/^`|`$/g, "")}</Fragment>;
  });
}

export function CompassAnswer({ response }: { response: SearchResponse }) {
  const sources = new Set(response.evidence.flatMap((item) => [safeSourceUrl(item.source_url), safeSourceUrl(item.link_url)]).filter((url): url is string => !!url));
  const labels = new Map(response.evidence.map(item => [`${item.record_id} ${item.source}`, item.title || response.results?.find(r => r.record.id === item.record_id)?.record.title || "Source"]));
  return <div className="compass-answer">{response.answer.split(/\n\s*\n/).map((paragraph, index) => {
    const lines = paragraph.split("\n");
    if (lines.every((line) => /^\s*(?:[-*]|\d+\.)\s+/.test(line))) {
      return <ul key={index}>{lines.map((line, number) => <li key={number}>{inlineText(line.replace(/^\s*(?:[-*]|\d+\.)\s+/, ""), sources, labels)}</li>)}</ul>;
    }
    return <p key={index}>{lines.map((line, number) => <Fragment key={number}>{number > 0 && <br />}{inlineText(line.replace(/^#{1,6}\s+/, ""), sources, labels)}</Fragment>)}</p>;
  })}</div>;
}
