# Gate-1 doc pack — R5 repair delivery (documentation only)

**Delivery identity:** `2026-10-24-deepseek-gate1-implementation-delivery`
**Branch:** `implementation/deepseek-pr-closure-20261024-gate1-docs`
**Base:** `origin/main` `17edacbe64983ae284f09a8386377200bf538ec3`
**Pack under repair:** `docs/benchmarks/siglip-three-way/` (`B00`–`B18`)
**Source commits:** PR #123 head `9fabe2d58c7fbd8c083d50d42d51d9eebcf4b159`; independent R5 review
`40e8c1cfc6da8f0fa83d9dfc44caebb3025863be` (`docs/agent-runs/2026-10-24-deepseek-pr-convergence/R5/`).
**Repair commit (r8):** `ce5febd94d4699dc79da0a3017fc3bd5e3b5db3a` / tree `93dc6ea62dc2ab21aea9928ca2a0c50cb9533d98`; benchmark-pack tree `044500db42264e6d6b4b217789a37217f39973aa`. The run-ledger files are updated by
the ledger commit that follows.

> **Documentation only. No execution authority.** This delivery changes Markdown and ledger artifacts
> under `docs/` only. It authorizes no benchmark execution, model/media/provider access, threshold
> adoption, winner selection, or Gate-1 promotion. The pack remains
> `REPAIRED_PROPOSED` / `INFERRED_DESIGN`; every repaired document keeps
> `NOT_AUTHORIZED_FOR_EXECUTION`, and `B16_PRE_EXECUTION_FREEZE_CHECKLIST.md` remains
> `BLOCKED_DO_NOT_RUN`.

## 1. What was repaired

R5 dispositioned PR #123's pack
`ADOPT_AS_NON_AUTHORITATIVE_DESIGN_REFERENCE_WITH_REPAIRS` and produced a DECISION_MATRIX with exact
documentation-stream repairs. This delivery applies those repairs: annotation acceptance thresholds and
staffing, cross-language consistency and attestation, mandatory computed duplicate controls and
source-disjoint held-out pools, the B07↔B13 precedence contradiction, the single `ENVELOPE_MISMATCH`
rule, an operationalized leave-one-query sensitivity trigger, a precision/MDE target with bands wider
than one query, the B18 reconciliation with the actual `src/gate1/canonical_json.py` behavior, and the
consolidated 15-item provisional Owner-decision table.

The pack is a **proposed protocol**. No repair number is presented as measured evidence; every
Owner-unapproved value stays `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`.

## 2. Finding → file/line → repair

Line numbers are in the repaired documents at this delivery. `B16` section references are stable
predicate IDs.

| R5 finding | File / line | Repair |
| --- | --- | --- |
| M-01 IAA acceptance threshold | `B05_RELEVANCE_AND_ANNOTATION_GUIDE.md:206-250`; `B07_METRICS_AND_STATISTICAL_PROTOCOL.md:283-296`; `B14:65` (D10); `B15:83` (E12) | Krippendorff's alpha (ordinal, pre-adjudication 0–3 grades) with `iaa_acceptance_floor` (proposed 0.67, `PROVISIONAL_DESIGN`), computed overall and per language; failure ⇒ `ANNOTATION_QUALITY_BLOCKED`, no winner metric computable, `B16` blocked. |
| M-02 reviewer count / adjudicated share | `B05:157-190,221-226`; `B14:66` (D11); `B16` §D D10 58 / D11 59 | `min_independent_reviewers = 2` is a hard requirement (no "where practical" fallback); `adjudicated_dispute_share = 1.00` and `adjudicated_pooled_item_share >= adjudicated_share_floor` (proposed 0.10, provisional). Below minimum ⇒ `ANNOTATION_QUALITY_BLOCKED`. |
| M-03 annotator qualification/independence | `B05:177-190`; `B14:67` (D12); `B15:84` (E13); `B16` §D D10 58 | Annotation-staffing receipt records qualification/calibration, TR+EN language competence, dance-domain familiarity, independence attestation, and conflict-of-interest declaration per annotator; receipt digest frozen at `B16`. |
| M-04 TR/EN intra-pair consistency | `B05:227-236`; `B07:264`; `B13` Step 9; `B14:68` (D13); `B15:85` (E14) | Diagnostic over matched concept pairs: `pair_item_count`, `pair_binary_agreement`, `pair_graded_mean_absolute_difference` against `pair_consistency_floor` (proposed 0.80, provisional); below floor ⇒ `PAIR_CONSISTENCY_WARNING`, at minimum `QUALITY_CONFLICTED` for cross-language use. |
| M-05 near-duplicate media control | `B01:162-209`; `B02:70-84`; `B14:135` (J08); `B15:51` (C14); `B16` §J J14 144 | Control is **computed**, not self-declared or advisory: pHash Hamming + frame SSIM + duration/timebase compatibility with predeclared thresholds; a computed `duplicate_group_id` lands in `B02`; receipt records algorithm, thresholds, group count, duplicate media fraction, and `near_duplicate_control_status ∈ {COMPUTED_PASS, COMPUTED_FAIL}`. Self-declared status is invalid. |
| M-09 B07 vs B13 incomplete-arm contradiction | `B07:41-48`; `B13:22-37`; `B16` §J J10/J11 | Explicit precedence: **B07 governs metric computation** (incomplete coverage is scored on the full frozen denominator under `ITT_FROZEN_DENOM`, flagged `ARM_COVERAGE_INCOMPLETE`) and **B13 governs the outcome enum** (`INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` only when an arm is ineligible/absent or cannot produce a valid frozen-denominator result set at all). |
| S-01 source-disjoint held-out pool | `B01:210-236`; `B02:65-69`; `B16` §J J13 143; `B14:134` (J07); `B15:50` (C13) | `heldout_source_ids ∩ visible_source_ids = ∅`, `heldout_visible_source_intersection_count = 0`, no duplicate group straddles the split, receipt `held_out_source_disjointness ∈ {COMPUTED_DISJOINT, COMPUTED_OVERLAP}`; overlap makes the corpus not-adequate/`INVALID` and forbids "unseen"/"held-out-source" language. |
| S-02 translation equivalence before guardrails | `B03:60-74`; `B05:237-257`; `B13:260-278`; `B16` §D D12 60; `B14:69` (D14); `B15:86` (E15) | Cross-language guardrail (B13 Step 9) requires `translation_equivalence_attestation` plus paired TR/EN agreement evidence; unattested ⇒ `guardrail_state = NOT_APPLICABLE_UNATTESTED`, which may neither block nor promote, and is `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` when load-bearing. |
| S-03 `ENVELOPE_MISMATCH` contradiction | `B13:289-292` (single rule); `B13:244` (Step 7 pointer); `B16` §F F12; `B14:136` (J09); `B15:130` (I09) | One deterministic rule stated once: `ENVELOPE_MISMATCH` voids only the operational-cost comparison and cost tier for the affected pair; it is not by itself inconclusive; the quality comparison may proceed; selection requires a recorded non-cost justification; if the outcome depends on the voided cost comparison ⇒ `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`. The earlier contradictory passage now points to this single rule. |
| S-04 leave-one-query sensitivity trigger | `B13:295-316` (trigger 308-316); `B16` §K K04 153; `B12:272-286`; `B14:124` (I06); `B15:131` (I10) | Trigger is operational: every single-query and single-source removal is recomputed through the full B13 Step 0–9 path with the same frozen bands (reduced denominators never written to the receipt); any change in final outcome is a flip ⇒ `SENSITIVITY_TRIGGER_FIRED` ⇒ `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`, with `sensitivity_units`, `sensitivity_flip_count`, `sensitivity_flip_units` recorded at `B16`. Zero tolerated flips is provisional (`B1`). |
| S-05 MDE/precision + band floor | `B07:297-306`; `B13:73-93`; `B01:60-66`; `B16` §E E10 73 / §F F13 89; `B12:126` | Adds `mde_success5` against the frozen counts (method/alpha/power provisional, `B1`) and requires `mde_success5 <= success5_band`; raises the Success@5 band floor to `max(0.05, 2/N)` so it is strictly wider than one query (A7 minimum 20 ⇒ 0.10); bands are governance thresholds, explicitly not statistical significance. |
| B18 vs implementation | `B18_DIGEST_CANONICALIZATION.md:31-49,64,150-161` | Reconciled with the authoritative `src/gate1/canonical_json.py`: documents what it actually enforces (sorted compact UTF-8 JSON, non-finite-float and non-string-key rejection, `sha256_digest`, `canonical_jsonl`) and records `IMPLEMENTATION_GAP` for what it does not (domain separation, float-free payloads, fixed 6-decimal strings, depth 64, duplicate-key rejection). The domain-tagged contract is implemented by the benchmark digest helper, which is not implemented; bare-digest use is invalid absent Owner decision `BQ-07/DG1`. No `src/` file was edited. |
| Estimand cross-reference | `B07:49-56`; `B00:8-31` | The false-positive "unification" repair is replaced by a one-line cross-reference: `ITT_FROZEN_DENOM` (metric-denominator estimand) and `estimand_plan` (comparison scope: `THREE_ARM_FULL` \| `REDUCED_TWO_ARM`) are **distinct and neither subsumes the other**. |
| M-08 (withdrawn) | `B00:20-24`; `BQ_DISPOSITION_REGISTER.json` (`withdrawn_findings`) | `WITHDRAWN_BY_R5` — R5's own proposed repair is a false positive: `ITT_FROZEN_DENOM` and `estimand_plan` were already distinct, so no "unification" exists to remove. No document asserts unification. |
| M-13 (withdrawn) | `B00:20-24`; `BQ_DISPOSITION_REGISTER.json` (`withdrawn_findings`) | `WITHDRAWN_BY_R5` — the candidate-dependent nDCG pool claim is unsupported: the pooled frozen union keeps the judgment universe arm-independent. |
| M-06 status | `B02:101` (source identity comment) | Recorded as an **Owner decision**, not resolved: the byte-bound source-media content identity placeholder stays open (`OWNER_DECISION_PENDING`); no value is invented. |
| M-07 status | `B16` §E; `BQ_DISPOSITION_REGISTER.json` (`freeze_status`) | Recorded, not resolved: the loading constants stay `PROVISIONAL_DESIGN` and become frozen only at the `B16` freeze. |
| 15 provisional Owner decisions | `B16:278-306` | Consolidated table with every decision ID (`A4`, `A5`, `A6`, `A9`, `N1`, `N2`, `N3`, `H1`, `E2`, `DG1`, `V2`, `NF1`, `M1`, `B1`, `B2`), its current provisional value, its owning document(s), and "requires Owner decision before B16 freeze". No value was chosen here. |

## 3. Remaining provisional Owner decisions

Fifteen decisions remain pending and are consolidated in `B16` §Provisional Owner Decisions and in
`REPAIR_RECEIPT.md` §7. The documentation-stream repairs additionally introduce provisional parameters
that the Owner must decide or accept before freeze: `iaa_acceptance_floor` (proposed 0.67),
`adjudicated_share_floor` (proposed 0.10), `pair_consistency_floor` (proposed 0.80), the MDE method /
alpha / power, and the duplicate-control thresholds `duplicate_phash_max_hamming` /
`duplicate_ssim_min`. All are marked `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` and none is
presented as adopted.

## 4. Verification (document consistency only)

Run from the delivery worktree root with the project `.venv` Python:

```
python docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/build_b10_v3.py
python docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/instance_test.py
python docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/c14n_check.py
python docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/join_check.py
python docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/check_candidate_docs.py
```

All five exit 0. Artifact digests at the repair commit: `check_candidate_docs.py`
`837dba368d4698e15c708410fcd815f4905086b66de8e3308395dba5d8ab63d4`; this README
`561b0ee6e9e077ccfa7ac9c470cdd47b5dc1c747fe239393e9551cd850b3db33`. These are structural/document-consistency checks; they are **not** benchmark evidence
and do not authorize execution. `check_candidate_docs.py` was extended so the repaired scope is
positively asserted (repair overlay, precedence sections, MDE target, consolidated decision table,
receipt fields, B18 implementation reconciliation, withdrawn findings) and so the preserved-blob set now
covers `B10` only (`B07`/`B16` are legitimately repaired, `B04`/`B17` remain byte-identical to base).

## 5. Explicit non-claims

This delivery does **not** claim: benchmark readiness; frozen protocol (only the defined freeze
language is used); execution authorization; model, provider, or media evidence; `VERIFIED` status for
any unexecuted step; or any Gate-1 promotion. The pack is a proposed, repaired design reference that
still requires the Owner's fifteen decisions and the `B16` freeze before any authorized run.
