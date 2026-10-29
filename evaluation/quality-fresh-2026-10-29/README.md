# Frozen diagnostic — 2026-10-29

Twelve prompts and rubric were frozen before execution; freeze.json records suite/catalog hashes. Baseline uses dbe9ab0. Final uses local answer, lab-navigation and named-seminar improvements. Once inspected and used for fixes, this suite is regression, not a fresh independent accuracy estimate.

Developer review: baseline 8/12, final 12/12. Four baseline issues: unsupported comparison claims, invented relevance to the student's major, contradictory event location, and an unrequested extra event in follow-up. Same-agent review is not independent human gold. A teammate can review baseline-answers.md and final-answers.md using suite.json without relying on the model verifier. No teammate has been contacted or claimed to have reviewed.

Answer characters: 7552 → 5190 (31.3% reduction); mean elapsed seconds: 4.941 → 3.723. Single runs, not a statistical performance estimate. N10/N11 still have some repetitive limitation text. Raw responses and call metadata contain only synthetic prompts and public catalog content.

The interrupted sandbox baseline attempt remains under ignored evaluation/runs/fresh-2026-10-29-baseline; its networking failures are not quality results. Completed baseline-live, after and final runs are preserved. No original failure output was rewritten.
