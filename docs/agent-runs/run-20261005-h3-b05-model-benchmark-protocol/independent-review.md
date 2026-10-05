# Independent Review — H3-B05 Model-Selection Benchmark Protocol

**Task:** `H3-B05-T1-MODEL-SELECTION-OPTION-B-BENCHMARK-PROTOCOL`
**Review mode:** read-only independent feature review
**Base:** `4b00d687042961729fe8f8360a0fb52c35875dd0`
**Final reviewed candidate:** `1a110f8f6a628c7ab3a54f31eea02472be5ca53f`
**Requested reviewer model:** `gpt-6-luna`, reasoning `medium`

## Final disposition

`APPROVED_NO_MATERIAL_FINDINGS` for the exact final candidate SHA above. The reviewer confirmed the model-selection protocol's selection rule, baseline repeatability disposition, metric/bootstrap definitions, candidate admission gates, and authority boundaries are internally consistent. The reviewer found no material issue requiring another revision.

## Review history and remediation

| Reviewed head | Result | Finding | Resolution |
|---|---|---|---|
| `3f1ef28df62e9537d2d29939a14c301d00daf542` | `NEEDS_REVISION` | BM25 repeat count conflicted across spec/plan/matrix; terminal status distinctions conflicted; hard-negative intrusion formula and near-duplicate denominator were underspecified. | Froze three baseline cold runs with identical rankings; separated candidate outcomes from run terminal dispositions; added exact metric formulas and denominators. |
| `5d3a3078679e177c1d4fdb2d2eb6349a12040d80` | `NEEDS_REVISION` | Near-duplicate bootstrap did not define sampled pair multiplicity; plan said at least 24 pairs while spec fixed 24. | Added an independent pair-stratified bootstrap (three of 24 pair IDs per each of eight strata per resample); aligned plan to exactly 24 pairs. |
| `d165dee4e1221fc94da9ee795bbda27aaec4755c` | `NEEDS_REVISION` | The exactly-one-quality-passing-candidate case had no second passing candidate for its margin comparison. | Defined comparator as the highest-scoring other valid, admitted, repeatable candidate, including quality-gate failures; applied the same 0.02 margin and positive paired interval. |
| `5610e5946ad4cd770780195f07cc4ce231f054fb` | `NEEDS_REVISION` | Baseline repeatability failure had no terminal disposition. | Baseline mismatch now terminates `INVALID_PROTOCOL`, preserves repeats, and forbids in-place repair across spec, plan, matrix, and selection rule. |
| `1a110f8f6a628c7ab3a54f31eea02472be5ca53f` | `APPROVED_NO_MATERIAL_FINDINGS` | None. | Final reviewed candidate. |

## Review coverage and limits

The final review checked exact-SHA diff alignment with the owner task, consistency of spec/plan/JSON, query and judgment arithmetic, threshold denominators, bootstrap semantics, the single-passer rule, baseline repeatability, license/use and acquisition gates, and the no-download/no-execution/provider/archive/deployment boundaries.

The reviewer did not assess real-world model quality or synthetic-corpus representativeness, and did not provide legal advice or determine the sufficiency of any future candidate's license evidence. No model, download, provider, or benchmark operation was performed during review. Repository tests were not run.
