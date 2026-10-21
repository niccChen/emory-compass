import { Fragment, type ReactNode } from "react";
import type { SearchResponse } from "@/lib/types";
import { safeSourceUrl } from "@/lib/compass-conversation";

function inlineText(text: string, sources: Set<string>, nested = false): ReactNode {
  return text.split(/(\[[^\]\n]+\]\([^\s)]+\)|\*\*[^*\n]+\*\*|`[^`\n]+`)/g).map((part, index) => {
    const link = part.match(/^\[([^\]]+)\]\(([^\s)]+)\)$/);
    if (link) {
      const href = safeSourceUrl(link[2]);
      return href && sources.has(href)
        ? <a key={index} href={href} target="_blank" rel="noreferrer">{link[1]}</a>
        : <Fragment key={index}>{link[1]}</Fragment>;
    }
    if (part.startsWith("**") && part.endsWith("**")) return <strong key={index}>{nested ? part.slice(2, -2) : inlineText(part.slice(2, -2), sources, true)}</strong>;
    return <Fragment key={index}>{part.replace(/^`|`$/g, "")}</Fragment>;
  });
}

export function CompassAnswer({ response }: { response: SearchResponse }) {
  const sources = new Set(response.evidence.map((item) => safeSourceUrl(item.source_url)).filter((url): url is string => !!url));
  return <div className="compass-answer">{response.answer.split(/\n\s*\n/).map((paragraph, index) => {
    const lines = paragraph.split("\n");
    if (lines.every((line) => /^\s*(?:[-*]|\d+\.)\s+/.test(line))) {
      return <ul key={index}>{lines.map((line, number) => <li key={number}>{inlineText(line.replace(/^\s*(?:[-*]|\d+\.)\s+/, ""), sources)}</li>)}</ul>;
    }
    return <p key={index}>{lines.map((line, number) => <Fragment key={number}>{number > 0 && <br />}{inlineText(line.replace(/^#{1,6}\s+/, ""), sources)}</Fragment>)}</p>;
  })}</div>;
}
