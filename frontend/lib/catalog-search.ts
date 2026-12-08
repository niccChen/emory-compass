import type { OpportunityRecord } from "./types";

const researchAbbreviations: Record<string, string> = {
  nlp: "natural language processing",
  ai: "artificial intelligence",
  ml: "machine learning",
  llm: "large language model",
  llms: "large language models",
  hci: "human computer interaction",
};

function normalizeSearchText(text: string): string {
  return text.toLowerCase()
    .replace(/[-–—]/g, " ")
    .replace(/\b(nlp|ai|ml|llms?|hci)\b/g, (term) => researchAbbreviations[term])
    .replace(/\s+/g, " ")
    .trim();
}

export function matchesCatalogQuery(record: OpportunityRecord, query: string): boolean {
  const needle = normalizeSearchText(query);
  if (!needle) return true;
  const fields = [record.title, record.department, record.summary, ...record.tags];
  return fields.some((field) => normalizeSearchText(field ?? "").includes(needle));
}
