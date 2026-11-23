# Independent design review — VIP archive retrieval quality

- Goal/lane: `VIP/ARCHIVE-RETRIEVAL-QUALITY/01`, `review-20261123`
- Reviewed commit: `fdfedbc01c583292b265d3bff8850b48a5a301e0`
- Review scope: read-only review of `docs/superpowers/specs/2026-11-23-vip-archive-retrieval-quality-design.md` and primary supporting repository sources.
- Overall disposition: **APPROVE WITH NON-BLOCKING CLARIFICATIONS**. No material defect found that undermines the four refinements or staged design. Exact metric mismatch is correctly captured and the review’s source checks support it.

## Findings

### Blockers

None found.

### Verified claims

1. **P@k contract mismatch is accurately stated.** The frozen RQ/01 protocol says fewer-than-k results use the number returned as denominator and require disclosure (`docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md:40-46`). `experiments/retrieval_quality/metrics.py:70-72` divides positive-query P@1/5/10 by fixed `k`; `tests/retrieval_quality/test_metrics.py:26-30` asserts fixed 2/5 and 2/10 with only two ranked items. The spec’s separate-version rule and edge cases (spec `:48`, `:116-129`) correctly avoid retroactively changing historical outputs.
2. **Human acceptance boundary matches the frozen protocol.** The protocol calls for two independent, blind reviewers, adjudication, and explicit Owner disposition (`QUERY_AND_LABEL_PROTOCOL.md:21-36`); the spec preserves this distinction and permits exploratory labels without elevating them (`:35`, `:112`, `:208-210`).
3. **Frame and event measures are properly separated.** The spec makes sampled-frame relevance, temporal event coverage/localization, and sampling misses separate outcomes and requires event intervals from independent review using native PTS/timebase (`:137-147`). This is consistent with source-native temporal contracts and avoids claiming event boundaries from sampled points.
4. **Pilot limitations are represented faithfully.** The cited PR #325 run artifacts support the reported run identity, counts, sampling cadence, warning, and post-run image distinction. The historical results summary marks its labels exploratory and `GOLD_ACCEPTED=false`; the spec does not recast those results as accepted accuracy (`:25-35`).
5. **Scope and authorization remain staged.** S0–S6 each have work, acceptance, and stop criteria (`:162-220`); real benchmark/comparative inference is gated on instrumentation readiness (`:79-93`, `:182-188`), and the spec explicitly withholds implementation/experiment authorization (`:21`, `:233-235`).
6. **Leakage and privacy controls are sufficiently explicit for a design.** Prospective freeze, source/session/duplicate grouping, query-paraphrase grouping, restricted split maps, blinding, and unjudged handling are stated (`:97-112`). The two-layer evidence archive and publication checks are bounded and explicit (`:222-231`).
7. **Six refinement cycles and all four refinements are present.** Each cycle includes initial proposal, counterargument, concrete refinement, and residual risk (`:149-160`). The six correspond to identity/evidence integrity, benchmark validity, temporal coverage, model/runtime diagnosis, measured scale/recovery, and independent validation/durability.

### Non-blocking suggestions

1. **Clarify “zero-result” denominator in the metric prose.** The new protocol defines P@k as not computable at zero results (`:119`), while the historical protocol’s general “number returned” rule reaches a zero denominator without naming the outcome (`QUERY_AND_LABEL_PROTOCOL.md:42`). The spec correctly supplies the needed behavior; it may help to explicitly call this a new-protocol resolution of the historical zero-result edge case, to prevent readers from treating it as an already-frozen historical rule.
2. **Make the evidence-readiness failure behavior directly testable in S2.** S2 acceptance requires an instrumentation dry-run validating schemas and hashes (`:186`) and stop criteria mention missing records (`:188`). Add an explicit negative dry-run case for a missing event/artifact/identity record and require readiness rejection. Section 3.3 already says the gate fails closed (`:91`), so this is an acceptance-evidence tightening rather than a design gap.
3. **Pin the intended baseline evidence references by artifact filename/symbol where practical.** Section 11 names exact relevant files and some symbols (`:252-267`), which is adequate for the spec, but the pilot claims could be easier to independently recheck if the run JSON, manifest, warning file, and review file are listed as specific references rather than only the run directory.

## Checks performed

- Read repository navigation (`docs/INDEX.md`) and followed the Trail context graph before targeted source inspection.
- Verified P@k protocol, implementation, and test assertions directly.
- Inspected the historical reviewer protocol/results and cited PR #325 run records.
- No tests run; this was a documentation-only review.

## Handoff

- Base SHA: `fdfedbc01c583292b265d3bff8850b48a5a301e0`
- Head SHA: `fdfedbc01c583292b265d3bff8850b48a5a301e0` (review-only commit; no commit created)
- Changed paths: `docs/agent-runs/vip-archive-retrieval-quality-review-20261123/independent-review.md` only
- Test/check status: no tests run; primary-source and documentation checks listed above
- Open issues: three non-blocking suggestions in the memo; no blocker
- Memo: `docs/agent-runs/vip-archive-retrieval-quality-review-20261123/independent-review.md`
