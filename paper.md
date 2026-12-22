---
title: "intake_frontier: a zero-dependency triage pipeline for numeric-consistency screening of frontier literature"
authors:
  - name: Qiao Han
    orcid: 0000-0000-0000-0000   # author has no ORCID iD; internal draft, not submitted
    affiliation: 1
    corresponding: true
date: 2026-12-22
tags:
  - metascience
  - reproducibility
  - literature-mining
  - audit
  - python
affiliations:
  - name: Independent researcher
    index: 1
---

## Summary

`intake_frontier.py` is a stdlib-only command-line pipeline that ingests
recent scholarly records from OpenAlex (CC0 metadata) and Europe PMC
(open-access full text) and routes each record into one of three tiers:
**Layer A** — machine-decidable numeric claims are checked deterministically
(GRIM integer divisibility, percentage arithmetic, ratio-CI double-midpoint
consistency, point-in-CI, table row sums); **Layer B** — reported but
undecidable statistical claims become hash-stamped judgment-debt rows for
human review; **Layer C** — everything else is registered by metadata only.
Every Layer A row carries a content-hash receipt, is capped at
`machine_checked` confidence, and embeds a verbatim disclaimer: a flag is a
triage request, not a verdict of misconduct. We report two complete
calibration cycles: 1,600 OpenAlex abstracts (3 flags, all reviewed as tool
artifacts → v0.3) and 624 Europe PMC full-text papers / 2,724 tables (40
flags, all reviewed to table-structure artifacts or unmet preconditions →
v0.6). Every reviewed failure became a regression fixture (selftest 17/17).

## Statement of Need

Existing tools (GRIM, statcheck) audit strong but narrow check classes on
corpora users must assemble themselves, and emit flat error lists. Three
gaps remain for a working oversight pipeline. First, *live ingestion with
tiered disposition*: in our batches ~99% of abstracts contain nothing
machine-decidable; a tool that does not tier its own output converts that 99%
into reviewer noise. Second, *receipt discipline*: flags without content
hashes and confidence ceilings are routinely misread as misconduct
allegations; each of our rows carries `record_sha256`, a locator, and the
fixed disclaimer. Third, *falsifiability of the tool itself*: our failure
history is the test suite — reviewed false positives are retained verbatim as
selftest fixtures.

## Implementation

Checks: GRIM (`M·n·10ᵏ` integer at reported precision); percentage arithmetic
(`round(100a/b)=p`); point estimate inside its CI; ratio-CI consistency
(arithmetic midpoint within 2% exempts difference metrics; else geometric
midpoint `sqrt(lo·hi)` within 25%); Europe PMC table row sums
(`sum(parts)=total±1`), gated by `adjudicate_rowsum()` structure guards.
OpenAlex retrieval uses page pagination with DOI deduplication after cursor
pagination proved unreliable under sustained pulls; full-text mode parses
`<table-wrap>` rows from JATS XML. A 403 from either provider aborts the
stage (resumable checkpoints) rather than burning backoff — provider
throttling, not parsing, is the binding throughput constraint.

## Results

| Batch | Corpus | Decidable checks | Raw flags | After full review | Code response |
|---|---|---|---|---|---|
| 1 | 1,600 OpenAlex abstracts | 32 | 3 | 0 confirmed; 2 artifact classes | v0.3 arithmetic-symmetry exemption, tolerance 6→25% |
| 2 | 624 EPMC papers, 2,724 tables | 195 | 40 | 0 confirmed; 25 label/range artifacts, 4 GRIM-on-continuous held, 3 pending table context | v0.6 `adjudicate_rowsum()` guards |

Batch 1 example: `15.3 (95% CI 4.7–26.0)` — arithmetic midpoint 15.35 shows a
risk *difference* misread as a ratio; `HR 0.04 (0.01–0.24)` — exact-method
CIs are legitimately log-asymmetric. Batch 2 example: "Total Cholesterol"
matched the sum-row keyword; the final column was a p-value. Cumulative: 43
raw flags, 0 escalated, 8 fixtures. Abstract decidable surface measured ~1%
of works; full text carries the numeric substance (85% of papers had
parseable tables).

## Reproducibility

```bash
git clone -b main https://github.com/YIMENGLAOSHI/evidence-schema.git
cd evidence-schema && python tools/intake_frontier.py selftest   # 17/17
python tools/intake_frontier.py run --queries q.txt --max 650 --out intake/
python tools/intake_frontier.py epmc --query "sepsis early warning model ICU" \
  --max 120 --out intake_epmc/
```

No API keys are required. Data, review records, and this paper are archived
at **doi:10.5281/zenodo.25511663**.

## Limitations

With zero confirmed inconsistencies so far, the pipeline's *true-positive
yield is unmeasured*: what the two cycles demonstrate is that the
flag→review→attribute→guard→fixture loop closes and that no paper was
wrongly accused. Layer A coverage is regex-bounded; GRIM's integer-scale
precondition is unverifiable from text alone. All levels cap at
`machine_checked`; promotion requires human sign-off outside the tool.
External validation (second users, independent raters) is the necessary next
step.

## References

Brown NJL, Heuer K. GRIM, a simple method for detecting questionable research
practices (QRP). *PeerJ PrePrints*. 2015;3:e1695.

Nuijten MB, Hawk ST, Williams SL, Ioannidis JPA. A systematic evaluation of a
method for automated detection of reporting inconsistencies in quantitative
papers. *PLoS ONE*. 2016;11(2):e0147192.

Nights LK, Nuijten MB. statcheck.io: a web tool for detecting reporting
errors in scientific literature. *Adv Methods Pract Psychol Sci*. 2021;4(2).

Priem J, Piwowar H, Orr R. OpenAlex: a global catalog of all scholarly
entities and their relationships. arXiv:2205.18145. 2022.

France A, et al. Europe PMC: a gold open access repository for the research
lifecycle. *Nucleic Acids Res*. 2023;51(D1):D614–D621.
