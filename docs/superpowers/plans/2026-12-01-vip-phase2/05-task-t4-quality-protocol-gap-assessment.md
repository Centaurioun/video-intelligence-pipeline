# T4 — Quality protocol gap assessment

## Scope and disposition

Compare the accepted Phase 2 need for a future representation-comparison protocol with the existing canonical B07 and B13 documents. This is a documentation-only gap assessment. No comparison, measurement, or experiment was run or authorized. Disposition: gap remains; do not freeze thresholds or run a future comparison until the missing decisions have evidence.

## Existing reusable contract

- B07, `Analytical Unit` and `Estimand and Common Evaluable Denominator`, defines paired query-level comparisons, a full frozen query set for its primary denominator, and missing-result handling.
- B13, `Step 2 — Primary Quality Metrics`, sets Success@5 and nDCG@10 as the primary hierarchy for its three-arm SigLIP benchmark.
- B13, `Steps 3, 7, and 10–11`, defines practical-equivalence, eligibility, conflict, and inconclusive rules. These are reusable patterns, subject to an explicit comparison-specific adaptation.

## Concrete gaps for the Phase 2 comparison

1. **Metric and denominator:** B07/B13 describe a three-arm SigLIP comparison and do not establish the primary metric or valid frozen denominator for the Phase 2 representation comparison. B07 also leaves its primary nDCG estimator to an Owner decision.
2. **Meaningful gain:** B13's bands include provisional, Owner-pending coefficients and explicitly are not universal or empirically established thresholds. No evidence-based minimum meaningful gain is established for this comparison.
3. **Resource ceilings:** B13 provides relative efficiency comparisons and cost tiers, plus qualitative stability vetoes. It does not set absolute resource ceilings for the Phase 2 comparison.
4. **Inconclusive outcomes:** Existing B13 rules cover conflicts, eligibility failures, weak coverage, unstable judgments, underpowered designs, and sensitivity-triggered decisions. Reuse/adapt these rather than invent a new inconclusive framework.

## Next prerequisite

Before freezing a future comparison, establish the comparison-specific primary metric and valid frozen denominator; justify its meaningful-gain rule and absolute resource ceilings with evidence; and record how B13's inconclusive rules apply. B07 and B13 are marked `NOT_AUTHORIZED_FOR_EXECUTION`; their provisional thresholds are not authority to run this comparison.
