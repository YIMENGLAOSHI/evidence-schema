# Appendix B — Batch Data Tables (JOSS draft)

## B.1 Europe PMC full-text batch (second production batch, tool v0.5, guards reviewed as v0.6)

Window: 2026-12-21 23:31 → 2026-12-22 06:17 local. Queries restricted to
`OPEN_ACCESS:Y AND SRC:PMC`; up to 120 papers per query; every fetched
`fullTextXML` parsed for `<table-wrap>` rows whose label cells contain "total".

| # | Query | papers | w/ tables | tables | checks ok | flags | layer C |
|---|---|---|---|---|---|---|---|
| 0 | circulating tumor DNA MRD | 90 | 55 | 197 | 27 | 0 | 30 |
| 1 | ML clinical prediction (ext. validation) | 105 | 76 | 314 | 9 | 1 | 15 |
| 2 | sepsis early warning ICU | 119 | 51 | 1,531 | 80 | 36 | 1 |
| 3 | CRISPR base editing therapeutic | 78 | 44 | 142 | 9 | 0 | 42 |
| 4 | single-cell RNA atlas | 113 | 48 | 121 | 13 | 0 | 7 |
| 5 | deep learning diagnostic radiology | 119 | 79 | 419 | 17 | 3 | 1 |
| — | **total** | **624** | **353** | **2,724** | **155** | **40** | **96** |

Consistency check: ledger FLAG rows (40) == aggregate flag count (40). ✓

Flag composition: `rowsum` 36, `grim` 4; 16 distinct works; 90% concentrated in
one clinical query (q2) — early evidence of table-layout dominance over
misconduct in the raw-flag distribution.

## B.2 Full review classification (40/40 reviewed, author-only)

| Class | n | Disposition |
|---|---|---|
| label "total" inside variable name (not a sum row) | 12 | TOOL_ARTIFACT → v0.6 guard `not lab.startswith("total")` |
| total inside/below component range (mean rows, `Total (n = …)` declarations) | 10 | TOOL_ARTIFACT → range guard |
| decimal final column (statistics, not integer counts) | 3 | TOOL_ARTIFACT → integrality guard |
| GRIM on continuous-scale means (integer precondition unverifiable) | 4 | HOLD (judgment debt), not escalated |
| rowsum survivors | 11 → **3** after guard replay | PENDING full-table-context review |
| **escalated to any integrity process** | **0** | — |

Cumulative across both batches: 43 raw flags, 0 confirmed inconsistencies,
0 escalated; 8 regression fixtures (selftest 17/17).

## B.3 Rates and what they mean

- Raw flag rate, full-text layer: 40/195 decidable checks = 20.5%
  (abstract layer batch 1: 3/32 = 9.4%).
- Post-review confirmed rate: 0/40. Post-guard residual: 3 (queued).
- With zero confirmed positives, the pipeline's **true-positive yield is
  unmeasured**: what the two cycles demonstrate is the review loop's closure
  (attribute → guard → fixture), not detection power. Stated as a limitation.

## B.4 OpenAlex large-scale stage status

Provider-side abuse controls (`403` then `429`) persisted through a ~10-hour
window across 6 probe rounds; per-query checkpointing retained the EPMC stage.
A persistent resumable driver continues attempting the 12-query OpenAlex pass
(non-biomedical-heavy, to stress the cross-discipline claim); its numbers are
appended to `big_summary.json` automatically when the channel recovers, and
would slot into paper.md §Results without editorial changes.

## B.5 Evidence manifest (shipped with the submission)

| Artifact | Content |
|---|---|
| `batch2_all_rows.json` | all 40 raw ledger rows (sha256 receipts, DOIs/PMCID hashes, verbatim snippets) |
| `batch2_flags_reviewed.json` | same rows + review-2 classification field |
| `big_summary.json` | authoritative aggregate (rebuilt & cross-checked from B.1) |
| `intake-triage-protocol.md` | the review procedure these rows went through (repo docs) |
