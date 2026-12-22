# Red-Flag Review Record — Batch 1 (Appendix A of JOSS draft)

Review date: 2026-12-21. Reviewer: author (manual, full population — 3/3 flags
reviewed, no sampling). Tool: intake_frontier v0.2. Batch: 8 OpenAlex queries ×
200 works = 1,600 works (window: published ≥ 2026-06-01). Flags emitted: 3,
on 2 distinct works, all of check type `ratio-ci`.

## Flag 1

```json
{"work": "827dd8434374", "doi": "10.1001/jamanetworkopen.2026.43400",
 "check": "ratio-ci", "reported": "or death was 15.3 (95% CI, 4.7-26.0)",
 "status": "FLAG", "where": "abstract", "level": "machine_checked",
 "r4_disclaimer": "flag is a triage request, not a verdict of misconduct",
 "query": "circulating tumor DNA",
 "record_sha256": "dc188e3b55cd3876de822574300c99a64b9a6f693ac0dcb73b9b718fa498b32f"}
```

**Analysis.** (4.7 + 26.0)/2 = **15.35 ≈ 15.3** — the interval is symmetric on
the arithmetic scale. A true ratio metric (OR/HR/RR) is symmetric on the *log*
scale. Therefore the quantity is an absolute risk difference (percentage
points); the keyword regex matched the prose token "or" in a sentence ending
"… death was 15.3 …". The paper is not wrong; the classifier was.

**Verdict: tool artifact (label misclassification).**

## Flag 2 & 3 (same work)

```json
{"work": "f0806d03142f", "doi": "10.1200/po-26-00691",
 "check": "ratio-ci", "reported": "HR], 0.04 [95% CI, 0.01 to 0.24]", ...}
{"work": "f0806d03142f", "doi": "10.1200/po-26-00691",
 "check": "ratio-ci", "reported": "HR, 0.09 [95% CI, 0.02 to 0.32]", ...}
```

**Analysis.** Geometric midpoints: √(0.01×0.24) = 0.0490 vs point 0.04 (≈22%
deviation); √(0.02×0.32) = 0.0800 vs point 0.09 (≈11%, under the v0.2 6%
tolerance likewise flagged). For small event counts, exact/Firth-type intervals
are legitimately asymmetric on the log scale; both CIs sit in the same paper's
small-count HR table. A 6% geometric tolerance over-flags them by design.

**Verdict: tool artifact (over-tight tolerance), pending author-methods
confirmation; neither row escalated.**

## Actions taken (v0.2 → v0.3, commit `b51aa81`)

1. Arithmetic-symmetry exemption: if |(lo+hi)/2 − point| / point ≤ 2%, the row
   is a difference metric → exempt from ratio check.
2. Geometric tolerance relaxed 6% → 25% (covers exact-method asymmetry).
3. Both reviewed quantities kept as verbatim regression fixtures in `selftest`
   (10 → 12 cases; `12/12 PASS`).
4. Re-run of batch 1 under v0.3: flags 3 → 0. No paper was contacted; no
   misconduct claim was made at any point; ledger rows retain the R4
   disclaimer throughout.

## Rates

- Abstract extractability: 15/1,309 ≈ 1.1% (Layer A candidates)
- Flag rate over decidable checks: 3/32 ≈ 9.4%
- Post-review true-positive rate: **0/3** — first-cycle precision of the raw
  pipeline was zero; after calibration the batch is clean but n is small.
- Layer routing: A = 15, B-only = 46, C = 1,539.

---

# Batch 2 — Europe PMC full-text (v0.5 driver, run 2026-12-21 23:31 → 2026-12-22 06:17)

Review date: 2026-12-22, complete population (40/40), author-only review.
Corpus: 6 queries → 624 papers fetched, 353 with tables, 2,724 tables parsed;
155 checks passed; **40 raw flags: 36 `rowsum` + 4 `grim`** (flag rate over
decidable checks 40/195 = 20.5%). 16 distinct works; 36/40 concentrated in one
clinical query (sepsis/ICU) — a hint of tool artifact rather than field-wide
misconduct, confirmed below.

## Classification (mechanical re-verification against parsed rows)

| Class | n | Basis | Action |
|---|---|---|---|
| `total` inside a **variable name** ("Total Cholesterol", "Total Tran", "Failed extubation ra…total…") — row is per-group means, last col is a p-value/mean, never a sum | 12 | label not starting with `total` | TOOL_ARTIFACT → v0.6 guard |
| Totals inside/below component range `[min,max]` (mean rows; "Total (n = 15)" style sample declarations; overlapping-category columns) | 10 | numeric range test | TOOL_ARTIFACT → v0.6 guard |
| Decimal final column (stats col, not integer count) | 3 | integrality test | TOOL_ARTIFACT → v0.6 guard |
| GRIM on evidently **continuous** scales (`19.7 (97.6), n = 22`) | 4 | integer-scale precondition unverifiable from text | HOLD (INSUFFICIENT, judgment debt) — not escalated |
| Rowsum survivors needing full-table context | 11 → **3** after v0.6 guards replayed on the batch | totals exceeding component sums (possible omitted columns), one overlapping count | PENDING table-context review |

## v0.6 response (commit `3cf913e`, PR #63)

`adjudicate_rowsum()` encodes exactly the three artifact rules; replay over the
40 real flags: **33 SKIP / 3 FLAG / 0 escalated**. The 3 pending cases (e.g.
`Total: [142, 508] vs 2573`, `total: [23, 29] vs 49`) remain open as judgment
debt, queued per protocol §2 for full-table fetch + methods reading. Five
reviewed quantities became selftest fixtures: **12/12 → 17/17**.

## Rates

- Raw flag rate: 20.5% of decidable full-text checks (vs 9.4% abstract layer).
- Post-review confirmed-inconsistency: **0/40** (second cycle; cumulative 0/43).
- Post-v0.6 residual requiring table review: 3 (queued, none resolved).
- Note: with zero confirmed positives, true-positive rate of the pipeline is
  **still unmeasured** — this is stated as a limitation in the paper, not
  smoothed over. The honest claim so far is: the loop (flag → review →
  attribute → guard → fixture) demonstrably closes; yield is unproven.
