# PatentAgent to Compass Adaptation Map

| PatentAgent capability | Compass implementation | Status |
|---|---|---|
| Turn planner | Faculty, event, career-resource, comparison, and filter intents | Adapted |
| Working-set reuse | Follow-up filtering and comparison within current records | Adapted |
| Persistent patent index | Supabase catalog with optional semantic index later | Replaced |
| PatentSBERTa recall | Structured filters and explainable lexical retrieval | Replaced |
| Patent linear reranker | Topic, department, type, profile, and freshness scoring | Replaced |
| Claim decomposition | Student constraint extraction | Replaced |
| Evidence snippets | Official source excerpt, URL, and verification date | Adapted |
| Grounded answer | Results generated only from catalog records | Adapted |
| Token-overlap verifier | Source, title, URL, date, and freshness checks | Replaced |
| One-hour memory session | Temporary conversation working set | Adapted |
| No user persistence | Supabase profiles, saved items, internships, and tasks | New |
| Patent benchmark | Search, grounding, freshness, and usability evaluation | Replaced |

The product pipeline remains `plan -> retrieve -> rank -> evidence -> answer -> verify`, but all domain-specific data, models, and prompts have been removed.

