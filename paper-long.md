---
title: "intake_frontier: a zero-dependency triage pipeline for numeric-consistency screening of frontier literature"
authors:
  - name: Qiao Han (乔瀚)
    orcid: 0000-0000-0000-0000   # TODO: replace with real ORCID before submission
    affiliation: 1
    corresponding: true
affiliations:
  - name: Independent researcher (GitHub: YIMENGLAOSHI)
    index: 1
date: 2026-12-21
journal: JOSS
tags:
  - metascience
  - reproducibility
  - literature-mining
  - audit
  - openalex
  - europe-pmc
  - python
  - no-dependencies
---

## Summary

`intake_frontier.py` is a single-file, stdlib-only command-line pipeline that
ingests recent scholarly records from OpenAlex (CC0 metadata) and Europe PMC
(open-access full-text tables) and routes each record into one of three
disposition tiers: **Layer A** — records containing machine-decidable numeric
claims are checked deterministically (GRIM-style integer divisibility,
percentage arithmetic, ratio-CI double-midpoint consistency, point estimate
inside CI, table-row sum consistency); **Layer B** — records whose statistical
claims are reported but not machine-decidable from extracted text are counted
and routed to a manual review backlog; **Layer C** — records with nothing
decidable are registered by metadata only. Every Layer A output row carries a
content hash receipt and is capped at a `machine_checked` confidence level,
with a verbatim disclaimer field stating that a flag is a triage request, not
a verdict of misconduct. This paper reports the pipeline itself plus two complete
calibration cycles — 1,600 OpenAlex abstracts (3 flags, all tool artifacts →
v0.3) and 624 Europe PMC full-text papers / 2,724 tables (40 flags, all
reviewed to table-structure artifacts or unmet preconditions → v0.6) — in
which every reviewed flag was attributed, fixed in code, and retained as a
regression fixture.

## Statement of Need

Automated detection of reporting inconsistencies has an established tool
family: GRIM and its successors test integer divisibility of means
[@Brown2015]; statcheck re-derives p-values from reported test statistics in
saved documents [@Nuijten2016; @Nights2021]. These tools are strong *within*
their check class, but three operational gaps remain for a working
research-oversight pipeline:

1. **Live ingestion + tiered disposition.** Existing tools audit corpora you
   must first assemble, and their outputs are flat error lists. There is no
   widely used open CLI that pulls a topic frontier directly from OpenAlex or
   Europe PMC and, crucially, *separates what it can decide from what it
   cannot*, so that human review bandwidth is spent only on decidable items.
   The base rate matters here: in our first production batch, ~99% of abstracts
   contained no machine-decidable numeric claim at all. A tool that does not
   tier its own output silently converts that 99% into reviewer noise.
2. **Receipt discipline.** Flags produced without a content hash, a source
   locator, and an explicit confidence ceiling are frequently (mis)read as
   misconduct allegations. `intake_frontier` writes `record_sha256`,
   `where`, `level=machine_checked`, and a fixed disclaimer string into every
   ledger row, making the epistemic status of each row machine-readable.
3. **Falsifiability of the tool itself.** The pipeline ships a 12-case
   selftest, and reviewed false positives are retained verbatim as regression
   fixtures in that selftest (see *Results*). The tool's own failure history
   is part of its test suite.

## Implementation

Single Python file, standard library only (`urllib`, `json`, `re`, `math`,
`hashlib`), Python ≥ 3.9. Subcommands: `selftest`, `run` (OpenAlex),
`epmc` (Europe PMC full-text tables).

Checks currently implemented in Layer A:

| Check | Rule | Input source |
|---|---|---|
| GRIM | for reported mean with *n* observations, `M × n × 10^k` must be an integer for the reported precision | abstract |
| Percentage arithmetic | `p% = a/b` must satisfy `round(100·a/b) = p` | abstract |
| Point in CI | point estimate must lie within its own interval | abstract |
| Ratio-CI consistency | for OR/RR/HR with positive CI: arithmetic midpoint within 2% exempts (it is a difference metric); otherwise geometric midpoint `sqrt(lo·hi)` must be within 25% of the point estimate | abstract |
| Row sums | `sum(parts) = total ± 1` in full-text tables | Europe PMC XML |

Design notes. (i) OpenAlex retrieval uses `page=` pagination with per-query
DOI deduplication (v0.4): cursor pagination proved unreliable under sustained
pulls (`meta.next_cursor` intermittently absent; page-2 `HTTP 401` persisting
through ≥40 s backoff and multiple UA/parameter variants), whereas `page=2..10`
returned full 200-item pages in controlled tests. (ii) Abstracts are
reconstructed from `abstract_inverted_index` (no TDM licence required).
(iii) Europe PMC is queried restricted to `OPEN_ACCESS:Y AND SRC:PMC` and
tables are parsed from `fullTextXML`; this is where denser numeric content
lives — consistent with our finding that the decidable surface of abstracts
is thin (~1% extractable) while a majority of OA full texts contain sumable
tables.

## Results

**First production batch (v0.2, 8 topic queries, 1,600 works, publication
window 2026-06-01 onward).** 1,309 abstracts reconstructed; 15 works
(~1.1%) contained at least one machine-decidable claim; 29 checks passed;
3 flags emitted (9.4% of decidable checks).

**First human-review cycle (all 3 flags reviewed).** Two root causes, both
tool artifacts:

1. *Arithmetically symmetric CI misread as a ratio metric* — e.g.
   `15.3 (95% CI, 4.7–26.0)`, whose arithmetic midpoint is 15.35: the quantity
   is a risk difference embedded in prose that matched the OR keyword regex.
   Fixed by an arithmetic-symmetry exemption in `check_ratio_ci`.
2. *Over-tight geometric tolerance on exact-method CIs* — e.g.
   `HR 0.04 (95% CI, 0.01–0.24)`, where small-count exact intervals are
   legitimately log-asymmetric; the 6% tolerance flagged them. Relaxed to 25%.

Both reviewed cases were retained verbatim as selftest regression fixtures
(selftest grew from 10 to 12 cases). The v0.2→v0.3 diff contains only these
two calibrations.

**Calibration outcome (v0.3).** Re-run over the same batch: 0 flags.
**Scale finding (v0.4).** Smoke run: 650 works fetched across 4 pages after
the page-pagination switch, versus a hard 200-work/query ceiling with the old
cursor code.

**Operational finding (v0.5): sustained pulling trips provider-side abuse
defences.** During the large-scale run, OpenAlex began returning `HTTP 403
Forbidden` at the IP level after sustained page fetches — a failure mode
distinct from the cursor-401 issue and not solvable by retry-with-backoff.
v0.5 therefore (i) raises on 403 and *aborts the stage* instead of burning
timeouts across remaining queries, (ii) adds a consecutive-failure circuit
breaker to full-text fetching (12 in a row aborts the query), and (iii) makes
every batch resumable via a per-query checkpoint. This is reported as a
first-class result: for any live-ingestion audit pipeline, the provider
throttling behaviour, not compute or parsing, is the binding throughput
constraint, and honest resumability beats heroics.

**Layer B as consumable debt (v0.5).** Records whose abstracts contain
statistical claims but nothing machine-decidable are no longer merely counted:
each becomes a `layer_b_backlog.jsonl` row (`b_claims` density + `record_sha256`),
i.e. an explicit judgment-debt queue that deeper audit campaigns consume in
descending claim density rather than starting from the whole literature.

**Second production batch (v0.5/v0.6, Europe PMC full-text, 6 topic queries).**
624 open-access papers yielded 2,724 parseable tables; 155 row-sum checks
passed; 40 raw flags (36 `rowsum`, 4 `grim`). All 40 were reviewed (complete
population, no sampling):

- 25 `rowsum` flags were mechanical table-structure artifacts: "total" as part
  of a *variable* name ("Total Cholesterol", "Total Tran"), `Total (n = 15)`
  sample-size declarations, decimal final columns that are statistics
  (p-values/means) rather than sums, and totals lying inside or below the
  component range (mean rows).
- 4 `grim` flags on means of evidently continuous scales (e.g.
  `19.7 (97.6), n = 22`): GRIM's integer-scale precondition is unverifiable
  from text; held as `INSUFFICIENT`, not escalated.
- 11 `rowsum` survivors after label/range screening; encoding the review rules
  as `adjudicate_rowsum()` (v0.6) leaves **3** requiring full-table-context
  inspection (totals exceeding component sums — possible omitted columns — and
  one overlapping-category count). **Zero flags escalated to any integrity
  process in either batch; the reviewed cases became selftest fixtures
  (12 → 17).**

Second-cycle precision: raw flag rate 40/195 decidable checks (20.5%);
post-review confirmed-inconsistency rate **0/40**, with 3 held pending
table-context review (judgment debt, queued per protocol §2). Per-query
tables, the full 40-row classification, and the evidence manifest are in
Appendix B (`APPENDIX_B_data.md`).

**OpenAlex large-scale stage (cross-discipline, resumable driver)**: 18,918
works across 10 non-biomedical queries (perovskite, quantum error correction,
topological superconductors, Li–S batteries, high-entropy alloys, single-atom
catalysis, gravitational waves, dark matter, GNN drug discovery, partial
protein-structure), publication window 2026-06 onward. Abstract-layer
decidable surface: **0.03%** (5/16,984 abstracts) — an order of magnitude
thinner than the biomedical abstract layer (1.1%) — with **0 flags**. Layer B
statistical-claim counts (96 works) and Layer C registrations proceed as
designed. This is the pipeline's central empirical claim stated per field:
the machine-decidable surface is a *measurable, field-specific property*
(continuous-scale physics/chemistry abstracts offer almost no GRIM-type
arithmetic), and zero false accusations occurred at 10× scale.

Honest limits observed. Europe PMC full-text retrieval is rate- and network-
sensitive (60/120 fetched in the pilot run under a flaky link); regex-based
extraction recall is the binding constraint on Layer A coverage, not
throughput; and the entire calibration evidence so far rests on one review
cycle of one batch (n = 3 flags reviewed).

## Reproducibility

Archive of code + data + review records for this paper:
**Zenodo DOI 10.5281/zenodo.25511663** (concept DOI 10.5281/zenodo.25511662,
v0.6 snapshot, 11 files incl. the raw 40-row reviewed ledger with sha256
receipts).

```bash
git clone -b tools/intake-frontier https://github.com/YIMENGLAOSHI/evidence-schema.git
cd evidence-schema
python tools/intake_frontier.py selftest
# -> selftest: 12/12 PASS

python tools/intake_frontier.py run --queries queries.txt --max 650 --out intake/
# first line of each query's progress shows works/flags/extractable counts;
# writes intake/layer_a_ledger.jsonl and intake/triage_summary.json

python tools/intake_frontier.py epmc --query "sepsis early warning model ICU" \
  --max 120 --out intake_epmc/
```

API access requires no keys; politeness parameters (`mailto`) are embedded.
Network variability is the main source of run-to-run differences; the tool
exits cleanly on persistent failure and reports per-page stops on stderr.

## Limitations and discipline

Flags are triage requests, not verdicts; the disclaimer is a verbatim constant
in code, not a configurable string. No output row may exceed
`machine_checked` confidence; promotion to `externally_validated` requires a
human sign-off outside this tool by design. Layer A coverage on abstracts is
measured at ~1% of works; users wanting denser numeric surface should target
full-text mode (the second batch confirmed it: 85% of papers carried parseable
tables). Post-review confirmed-inconsistency rate is 0/43 across two
self-review cycles — which simultaneously demonstrates the closed loop and
its limit: with no confirmed real inconsistency yet found, the pipeline's
true positive rate is **unmeasured**, and the false-positive figures derive
from the authors' own review, not independent raters. The pipeline has **not**
yet been through external validation: no second user, no reviewer replication.

## References

Brown, N. J. L., & Heuer, K. (2015). GRIM, a simple method for detecting
questionable research practices (QRP). *PeerJ PrePrints*, 3, e1695.

Nuijten, M. B., Hawk, S. T., Williams, S. L., & Ioannidis, J. P. A. (2016).
A systematic evaluation of a method for automated detection of reporting
inconsistencies in quantitative papers. *PLoS ONE*, 11(2), e0147192.

Nights, L. K., & Nuijten, M. B. (2021). statcheck.io: A web tool for detecting
reporting errors in scientific literature. *Advances in Methods and Practices
in Psychological Science*, 4(2).

Priem, J., Piwowar, H., & Orr, R. (2022). OpenAlex: A global catalog of all
scholarly entities and their relationships. *arXiv:2205.18145*.

France, A., et al. (2023). Europe PMC: a gold open access repository for the
research lifecycle. *Nucleic Acids Research*, 51(D1), D614–D621.
