# Gate-1 Metric Contract — Preparation Surface

**Status:** dependency-safe preparation only. No real primary metric, threshold, or uncertainty method is frozen here.

## Core rule

The metric follows the **research question and estimand**. The candidate does not choose the metric, and the metric is not chosen after outputs are observed.

The certified synthetic harness's macro `Hit@K` behavior and fixture `Hit@1` values are test machinery. They are **not** a default real Gate-1 metric, threshold, or winner rule.

## Required declaration for each real comparison

A real preregistration must bind:
- `metric_id`;
- exact estimand and direction;
- experimental unit;
- K/cutoff if applicable;
- denominator and missing/failed-item treatment;
- aggregation rule;
- arm-contrast definition and sign convention;
- superiority/non-inferiority/equivalence or other decision rule as applicable;
- tie rule;
- uncertainty method, if used;
- multiplicity rule if more than one inferential comparison is allowed;
- minimum coverage rule;
- resource/operability rule;
- exact secondary metrics and gating status;
- retry and stop rules.

All concrete real values remain `NOT_OBSERVED` until a specific comparison is preregistered.

## Metric families by task

Eligible families below are examples, not preferences.

| Task / operation | Possible metric family | Validity requirement |
| --- | --- | --- |
| Ranked retrieval | Hit/Recall@K, MRR, nDCG, or another declared relevance metric | frozen relevance judgments and denominator |
| Reranking | same retrieval estimand on a frozen candidate pool | candidate pool cannot change between arms |
| Observation/assertion | task-specific precision/recall/error/coverage | assertion-level truth/evidence semantics |
| Transcription | ASR/text metrics and/or separately defined downstream estimand | WER/CER is not retrieval utility |
| ANN vs exact | retrieval fidelity/quality plus separately reported resource evidence | representation and scoring metric pinned |
| Provider capability | operation-appropriate metric | exact requested/resolved backend and policy provenance |

Cross-operation comparisons require a separately justified common estimand. There is no universal normalized capability score.

## Primary versus secondary evidence

Ordinarily one primary decision surface determines the comparison conclusion. Secondary diagnostics may include alternate cutoffs, per-query/per-stratum results, coverage, omissions, latency, wall time, CPU/GPU/memory/storage, authorized provider cost/egress, failure counts, and sensitivity analyses.

Secondary metrics are non-gating unless the preregistration explicitly makes them part of a conjunctive rule. No hidden weighted composite is permitted.

## Coverage and failure accounting

- Full preregistered denominators must be reported.
- Failed/omitted units are never silently removed.
- `require_complete_coverage`, if used, is frozen before execution.
- Authorization denial yields no quality score for the denied action.
- Invalid protocol yields no supported outcome.
- Technical failure remains an attempt event.
- Valid resource/operability failure may become negative evidence only under its frozen rule.
- A retry cannot change model, arm, threshold, query set, sampling, metric, or budget.

## Fairness and provider neutrality

Quality, latency, cost, and resource use remain separate dimensions unless the estimand explicitly combines them.

Provider-only attributes are not rewarded merely because a local arm cannot emit them, and local-only attributes are not rewarded merely because a provider arm cannot emit them. Local failure grants no provider fallback; provider failure grants no unregistered local substitute. Every arm receives the same allowable task information.

## Uncertainty

The uncertainty method is a preregistration field, not a post-hoc choice. No bootstrap, permutation, analytic, Bayesian, or other method is frozen here because no first real estimand, experimental unit, or dependence structure is approved.

`UNCERTAINTY_METHOD_REAL=NOT_OBSERVED`

Any later method must respect the real dependence/source-grouping unit; correlated clips/windows must not be treated as independent merely to narrow uncertainty.

## Decision-state precedence

1. authority/policy eligibility;
2. protocol validity;
3. execution/failure accounting;
4. coverage sufficiency;
5. primary estimand and frozen decision rule;
6. conclusion text.

No `PASS` or "merits broader study" conclusion can override invalid authority/protocol state.

## Required report surface

A real report must expose exact comparison/run/attempt identity; exact accepted Gate-0 dependency receipt/result SHA; exact arms/configurations; validity; primary metric definition and raw arm values; arm contrast/effect; full denominators and coverage; uncertainty output if preregistered; failure/omission ledger linkage; resource observations separately; policy references; conclusion and limitations.

Conclusion semantics remain separate from `benchmark_status`. `WINNER`, `SELECTED`, and `PROMOTED` are not benchmark status values.

## Current real metric state

```text
REAL_COMPARISON_QUESTION=NOT_OBSERVED
REAL_PRIMARY_METRIC=NOT_OBSERVED
REAL_DECISION_THRESHOLD=NOT_OBSERVED
REAL_UNCERTAINTY_METHOD=NOT_OBSERVED
REAL_ARM_VALUES=NOT_OBSERVED
REAL_EFFECT=NOT_OBSERVED
REAL_WINNER=NOT_OBSERVED
```
