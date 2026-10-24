# Gate-1 doc pack — R5 repair delivery (documentation only)

**Delivery identity:** `2026-10-24-deepseek-gate1-implementation-delivery`
**Branch:** `implementation/deepseek-pr-closure-20261024-gate1-docs`
**Base:** `origin/main` `17edacbe64983ae284f09a8386377200bf538ec3`
**Pack under repair:** `docs/benchmarks/siglip-three-way/` (`B00`–`B18`)
**Source commits:** PR #123 head `9fabe2d58c7fbd8c083d50d42d51d9eebcf4b159`; independent R5 review
`40e8c1cfc6da8f0fa83d9dfc44caebb3025863be` (`docs/agent-runs/2026-10-24-deepseek-pr-convergence/R5/`).
**Repair commit (r8, current):** `f9a9ed278ff19f38a065e40ce8df86a84397f1dc` / tree `1ad277e63e5b40b746612c33bcb912e788ade680`; benchmark-pack tree `4989e01755a76e742ea5635bfa2088d2aec9903d`. This commit
carries the R5 repair set plus the adversarial-review remediation D-1..D-7; the first R5 repair commit is
`ce5febd94d4699dc79da0a3017fc3bd5e3b5db3a` (tree `93dc6ea62…`, pack `044500db4…`), followed by ledger commit
`253b90f1b…`. The run-ledger files are updated by the ledger commit that follows this delivery.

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
rule, an operationalized leave-one-query sensitivity trigger, a precision/MDE target with Success@5 and
Success@1 bands wider than one query, the B18 reconciliation with the actual `src/gate1/canonical_json.py` behavior, and the
consolidated 15-item provisional Owner-decision table.

The pack is a **proposed protocol**. No repair number is presented as measured evidence; every
Owner-unapproved value stays `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`.

## 2. Finding → file/line → repair

Line numbers are in the repaired documents at this delivery. `B16` section references are stable
predicate IDs.

| R5 finding | File / line | Repair |
| --- | --- | --- |
| M-01 IAA acceptance threshold | `B05_RELEVANCE_AND_ANNOTATION_GUIDE.md:206-245`; `B07_METRICS_AND_STATISTICAL_PROTOCOL.md:283-296`; `B14:65` (D10); `B15:83` (E12) | Krippendorff's alpha (ordinal, pre-adjudication 0–3 grades) with `iaa_acceptance_floor` (proposed 0.67, `PROVISIONAL_DESIGN`), computed overall and per language; failure ⇒ `ANNOTATION_QUALITY_BLOCKED`, no winner metric computable, `B16` blocked. |
| M-02 reviewer count / adjudicated share | `B05:157-190,221-226`; `B14:66` (D11); `B16` §D D10 58 / D11 59 | `min_independent_reviewers = 2` is a hard requirement (no "where practical" fallback); `adjudicated_dispute_share = 1.00` and `adjudicated_pooled_item_share >= adjudicated_share_floor` (proposed 0.10, provisional). Below minimum ⇒ `ANNOTATION_QUALITY_BLOCKED`. |
| M-03 annotator qualification/independence | `B05:177-190`; `B14:67` (D12); `B15:84` (E13); `B16` §D D10 58 | Annotation-staffing receipt records qualification/calibration, TR+EN language competence, dance-domain familiarity, independence attestation, and conflict-of-interest declaration per annotator; receipt digest frozen at `B16`. |
| M-04 TR/EN intra-pair consistency | `B05:227-245`; `B07:264`; `B13:258-277` (Step 9); `B14:68` (D13); `B15:85` (E14); `B16` §D D11 59 / D12 60 | Diagnostic over matched concept pairs: `pair_item_count`, `pair_binary_agreement`, `pair_graded_mean_absolute_difference` against `pair_consistency_floor` (proposed 0.80, provisional). A measured agreement below the floor is an annotation-quality failure (`ANNOTATION_QUALITY_BLOCKED`, B16 `BLOCKED_DO_NOT_RUN`, no winner metric), recorded as `pair_consistency_status = PAIR_CONSISTENCY_WARNING`; missing or incomplete attestation/evidence is the separate guardrail condition `NOT_APPLICABLE_UNATTESTED`. One consequence each. |
| M-05 near-duplicate media control | `B01:162-209`; `B02:70-84`; `B14:135` (J08); `B15:51` (C14); `B16` §J J14 144 | Control is **computed**, not self-declared or advisory: pHash Hamming + frame SSIM + duration/timebase compatibility with predeclared thresholds; a computed `duplicate_group_id` lands in `B02`; receipt records algorithm, thresholds, group count, duplicate media fraction, and `near_duplicate_control_status ∈ {COMPUTED_PASS, COMPUTED_FAIL}`. Self-declared status is invalid. |
| M-09 B07 vs B13 incomplete-arm contradiction | `B07:41-48`; `B13:22-37`; `B16` §J J10/J11 | Explicit precedence: **B07 governs metric computation** (incomplete coverage is scored on the full frozen denominator under `ITT_FROZEN_DENOM`, flagged `ARM_COVERAGE_INCOMPLETE`) and **B13 governs the outcome enum** (`INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` only when an arm is ineligible/absent or cannot produce a valid frozen-denominator result set at all). |
| S-01 source-disjoint held-out pool | `B01:210-236`; `B02:65-69`; `B16` §J J13 143; `B14:134` (J07); `B15:50` (C13) | `heldout_source_ids ∩ visible_source_ids = ∅`, `heldout_visible_source_intersection_count = 0`, no duplicate group straddles the split, receipt `held_out_source_disjointness ∈ {COMPUTED_DISJOINT, COMPUTED_OVERLAP}`; overlap makes the corpus not-adequate/`INVALID` and forbids "unseen"/"held-out-source" language. |
| S-02 translation equivalence before guardrails | `B03:60-74`; `B05:237-257`; `B13:260-278`; `B16` §D D12 60; `B14:69` (D14); `B15:86` (E15) | Cross-language guardrail (B13 Step 9) requires `translation_equivalence_attestation` plus paired TR/EN agreement evidence; unattested ⇒ `guardrail_state = NOT_APPLICABLE_UNATTESTED`, which may neither block nor promote, and is `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` when load-bearing. |
| S-03 `ENVELOPE_MISMATCH` contradiction | `B13:289-292` (single rule); `B13:244` (Step 7 pointer); `B16` §F F12; `B14:136` (J09); `B15:130` (I09) | One deterministic rule stated once: `ENVELOPE_MISMATCH` voids only the operational-cost comparison and cost tier for the affected pair; it is not by itself inconclusive; the quality comparison may proceed; selection requires a recorded non-cost justification; if the outcome depends on the voided cost comparison ⇒ `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`. The earlier contradictory passage now points to this single rule. |
| S-04 leave-one-query sensitivity trigger | `B13:297-317` (trigger 309-317); `B16` §K K04 153; `B12:263-282`; `B14:124` (I06); `B15:131` (I10) | Trigger is operational: every single-query and single-source removal is recomputed through the full B13 Step 0–9 path with the same frozen bands (reduced denominators never written to the receipt); any change in final outcome is a flip ⇒ `SENSITIVITY_TRIGGER_FIRED` ⇒ `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`, with `sensitivity_units`, `sensitivity_flip_count`, `sensitivity_flip_units` recorded at `B16`. Trigger scope is exactly single-query and single-source units: category, language-slice and pooled-vs-exhaustive checks are reported diagnostics and do not by themselves flip the outcome. Zero tolerated flips is provisional (`B1`). |
| S-05 MDE/precision + band floor | `B07:297-306`; `B13:73-93`; `B01:60-66`; `B16` §E E10 73 / §F F13 89; `B12:126` | Adds `mde_success5` against the frozen counts (method/alpha/power provisional, `B1`) and requires `mde_success5 <= success5_band`; raises the Success@5 and Success@1 band floors to `max(0.05, 2/N)` so they are strictly wider than one query (A7 minimum 20 ⇒ 0.10); the freeze predicate is scoped to those two bands, while the nDCG@10 band (`ndcg10_band` = 0.03) and the Turkish guardrail band (`turkish_success5_guardrail_band` = max(0.05, 1/N)) keep exactly the floors B13 defines; bands are governance thresholds, explicitly not statistical significance. |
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

All five exit 0 at this delivery's repair commit. Binding sha256 digests of the seven repaired documents and
of `check_candidate_docs.py` are recorded in `docs/agent-runs/run-20261020-root-d-gate1-prep-repair/README.md`
§12; this README is deliberately not self-digested. These are structural/document-consistency checks; they are **not** benchmark evidence
and do not authorize execution. `check_candidate_docs.py` was extended so the repaired scope is
positively asserted (repair overlay, precedence sections, MDE target, consolidated decision table,
receipt fields, B18 implementation reconciliation, withdrawn findings) and so the preserved-blob set now
covers `B10` only (`B07`/`B16` are legitimately repaired, `B04`/`B17` remain byte-identical to base).

## 5. Explicit non-claims

This delivery does **not** claim: benchmark readiness; frozen protocol (only the defined freeze
language is used); execution authorization; model, provider, or media evidence; `VERIFIED` status for
any unexecuted step; or any Gate-1 promotion. The pack is a proposed, repaired design reference that
still requires the Owner's fifteen decisions and the `B16` freeze before any authorized run.

## 6. Adversarial-review remediation (D-1..D-7)

An independent read-only review of the first R5 repair commit found no BLOCKING issues and rated the R5
closure matrix as: `M-01`, `M-02`, `M-03`, `M-04`, `M-05`, `M-09`, `S-01`, `S-02`, `S-03`, `B18` and the
15-decision table CLOSED; `M-06`/`M-07`/`M-08`/`M-13` `OUT_OF_SCOPE_BY_AUTHORITY`; `S-04` and `S-05`
`PARTIAL`. It also reported three MATERIAL self-contradictions and four MINOR defects, all remediated in
commit `f9a9ed278ff19f38a065e40ce8df86a84397f1dc`:

| Finding | File:line that now resolves it | Resolution |
| --- | --- | --- |
| D-1 (MATERIAL) band-width predicate unsatisfiable | `B16_PRE_EXECUTION_FREEZE_CHECKLIST.md:89` (F13); `B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md:84` (E12) | Freeze predicate scoped to the Success@5 and Success@1 bands only; the nDCG@10 band (`ndcg10_band` = 0.03) and the Turkish guardrail band (`turkish_success5_guardrail_band` = max(0.05, 1/N)) are stated to keep exactly the floors B13 defines and are not query-resolution bands. No universal "every band" claim remains. |
| D-2 (MATERIAL) sensitivity trigger scope contradicted B13 | `B12_BENCHMARK_REPORT_TEMPLATE.md:263-282` (§12.1) | Trigger scope aligned with B13 Step 11: only single-`query_id` / single-`pseudonymous_source_id` removals fire `SENSITIVITY_TRIGGER_FIRED` ⇒ `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`; category, language-slice and pooled-vs-exhaustive sensitivity are reported diagnostics that do not by themselves change the outcome. |
| D-3 (MATERIAL) one condition, three consequences | `B05_RELEVANCE_AND_ANNOTATION_GUIDE.md:227-245`; `B07_METRICS_AND_STATISTICAL_PROTOCOL.md:264`; `B13_WINNER_DECISION_RULES.md:258-277` (Step 9); `B14:69` (D14); `B15:86` (E15); `B16:59-60` (D11/D12) | Two distinct conditions with one consequence each: (a) measured TR/EN agreement below `pair_consistency_floor` ⇒ annotation-quality failure `ANNOTATION_QUALITY_BLOCKED` (B16 `BLOCKED_DO_NOT_RUN`, no winner metric), with `pair_consistency_status = PAIR_CONSISTENCY_WARNING` recorded as the failure status only; (b) missing/incomplete attestation or evidence ⇒ `NOT_APPLICABLE_UNATTESTED` (may neither block nor promote; `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` when load-bearing). The false "B13 Step 9" pointer in `B05` is corrected. |
| D-4 (MINOR) receipt aliases undefined | `B16:180,231,237-240`; `B07:302`; `B13:96-97` | Canonical rule names used everywhere: `success5_band`, `success1_band`, `ndcg10_band`, `editorial_usefulness_band`, `irrelevant10_band`, `min_independent_reviewers`; the secondary-band names are defined in B13 Step 3. |
| D-5 (MINOR) duplicated B12 summary block | `B12:201-207` (single block); `B12:295` (§14 item 9) | Duplicate `Summarize:` block merged; the `NOT_APPLICABLE_UNATTESTED` item moved to the winner-rule application list (§14). |
| D-6 (MINOR) false ancestry wording | `docs/agent-runs/run-20261020-root-d-gate1-prep-repair/REPAIR_RECEIPT.md:10-20` | States content source PR #123 head `9fabe2d58c7fbd8c083d50d42d51d9eebcf4b159` (not an ancestor; merge-base `bae340ae`), rebased parent `944e1aba9…`, first repair commit `ce5febd94…`. |
| D-7 (MINOR) stale revision labels | `B16:4`, `B16:312`, `B12:6` | Updated to r8 (R5 docs-stream repair round). |

The remediation changes documentation only: no Owner decision was taken, no `src/` or `scripts/` file was
edited, and every status label (`NOT_AUTHORIZED_FOR_EXECUTION`, `REPAIRED_PROPOSED`, `INFERRED_DESIGN`,
`BLOCKED_DO_NOT_RUN`, `PROVISIONAL_DESIGN`) is unchanged. Review state remains
`REPAIRED_PROPOSED_REVIEW_OPEN`; the pack is not accepted.
