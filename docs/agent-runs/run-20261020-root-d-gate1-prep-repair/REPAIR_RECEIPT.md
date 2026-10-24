# Gate-1 Benchmark Documentation-Repair Receipt (candidate)

**Run:** `run-20261020-root-d-gate1-prep-repair`
**Owner authorization:** preparation of the Gate-1 benchmark documentation-repair candidate (not benchmark execution,
not empirical threshold adoption, not a final benchmark freeze).
**Base (authorized r2 candidate):** `0b312e8e325fa66614a80f64aa7c0a4cf5aa0824` / tree
`e215b0615fd467bac2f2ac01956584dd5f07f694`.
**Execution branch:** `root-d/gate1-repair-candidate-20261020` (fresh isolated successor worktree).
**Documentation candidate commit (r7, current):** `b3321a3220831c671041442197e97353f117880a` / tree `06653f3785b7f8935590c24f88d5790bbc20be99`; benchmark-pack tree `641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79`.
**R5 docs-stream repair candidate (r8, current):** `f9a9ed278ff19f38a065e40ce8df86a84397f1dc` / tree `1ad277e63e5b40b746612c33bcb912e788ade680`; benchmark-pack tree
`4989e01755a76e742ea5635bfa2088d2aec9903d`, on branch `implementation/deepseek-pr-closure-20261024-gate1-docs` (`origin/main` base
`17edacbe64983ae284f09a8386377200bf538ec3`). Content source: PR #123 head
`9fabe2d58c7fbd8c083d50d42d51d9eebcf4b159` — **not** an ancestor of this branch (merge-base
`bae340ae325fa66614a80f64aa7c0a4cf5aa0824`; the pack content was applied to rebased commits). Rebased
parent `944e1aba982c128bcbef720ffff5825262864cdf`; first R5 repair commit
`ce5febd94d4699dc79da0a3017fc3bd5e3b5db3a` with ledger commit
`253b90f1be499fe1f9117773029f84f70dc0a91b`; this r8 commit applies the adversarial-review
remediation (D-1..D-7). The ledger commit that follows records this receipt. Mapping:
`docs/agent-runs/2026-10-24-deepseek-gate1-implementation-delivery/README.md`.
**Reviewed predecessor candidate (r6):** `91a19397aadc1735add59c8624a703731c024540` / tree `9e1663e81d472f3456ac769cdefb508cd45541e3`; benchmark-pack tree `48dd00a0407601fb4aa9345c68d73988fb8e96d8`.
**Earlier candidates preserved:** r5 `2ec314d5e20fd37800da2c51822f47ce293ec29a` (tree `852fbdb5bd5a18b98a0ec8bef67ef00ffaf54830`, pack `8501ddc2ea821e58d0d3b88d70e461a0c11c89c8`), r4 `c5f25f2b…` (tree `43823a47…`), r3 `bec21c64e…` (tree `49c6c17c4…`).
Evidence-only commits after this one do not change any file under `docs/benchmarks/siglip-three-way/`.

## 1. Changed-path manifest

**Modified (16, all authorized):** `B00`, `B01`, `B02`, `B03`, `B05`, `B06`, `B07`, `B08`, `B09`, `B10`, `B11`, `B12`,
`B13`, `B14`, `B15`, `B16`.
**Added (3, all authorized):** `B17a_frame-extraction-manifest-template.csv`, `B18_DIGEST_CANONICALIZATION.md`,
`B11_run-manifest.schema.json`.
**Unchanged:** `B04_query-set-template.csv`, `B17_sample-plan-template.csv` (verified byte-identical to base).
**Evidence/ledger:** this run directory only (`docs/agent-runs/run-20261020-root-d-gate1-prep-repair/`).
**Nothing outside `docs/benchmarks/siglip-three-way/` and this run directory changed.**

**r8 delta (R5 docs-stream repair, supersedes the r6/r7 scope):** twelve benchmark documents were repaired —
`B00`, `B01`, `B02`, `B03`, `B05`, `B07`, `B12`, `B13`, `B14`, `B15`, `B16`, `B18` — plus
`attachments/validation/check_candidate_docs.py` (assertions extended, never weakened) and the run-ledger
files named in §8. `B10` remains byte-identical to predecessor `338973ff3…`; `B04`/`B17` remain
byte-identical to the r2 base; `B06`, `B08`, `B09`, `B11` are unchanged relative to r7. `B07` and `B16`
are no longer preserved blobs: they are legitimately within the R5 repair scope and the script's
preserved-blob assertion now covers `B10` only.

**r8 remediation delta (adversarial review, D-1..D-7):** seven findings against the first R5 repair
commit were corrected in `B05`, `B07`, `B12`, `B13`, `B14`, `B15` and `B16` (no `src/` or `scripts/`
edit): the one-query band-width freeze predicate is scoped to the Success@5/Success@1 bands (D-1); the
`B12` sensitivity trigger scope now matches `B13` Step 11 (D-2); annotation-quality failure and
guardrail inapplicability have one consequence each (D-3); the `B16` receipt uses the band and reviewer
field names the rules actually define (D-4); the duplicated `B12` summary block is merged and the
`NOT_APPLICABLE_UNATTESTED` item moved to the winner-rule list (D-5); the receipt states the true
content/ancestry relation for `9fabe2d` (D-6); and stale `r2`/`r4` revision labels were updated to r8
(D-7). Finding-to-line mapping: delivery README §6.

## 2. What the candidate implements

| Area | Implementation |
| --- | --- |
| BQ-01 adequacy | `B01` A1–A10 adequacy rules + INVALID trigger; `B16` §J J01–J12; `B03` balance minima; `B12` actuals |
| BQ-02 identity/join | canonical `sample_id`; `hit_id = query_id + ":" + sample_id`; 9-field identity tuple + `sample_identity_table_digest` (domain `identity:sample-table`); full judgment-join procedure; `B17a` frame manifest |
| BQ-03 disjointness | `B01`/`B02` prior-use registry, held-out pool, duplicate-group non-straddle; `B16` J08/J09 |
| BQ-04 envelope | `B13` outcome `{outcome, operating_envelope}`; `B12` §15.1; `B16` F11 |
| BQ-05 estimand | `B07` ITT_FROZEN_DENOM primary + COMPLETE_CASE secondary; `B13` Step 0; `B16` J10/J11 |
| BQ-06 judgment digest | `judgment_set_digest` in `B09`/`B11`/`B15`/`B16`; delayed freeze §K |
| BQ-07 canonicalization | `B18` `vip-c14n-v1` contract (PROVISIONAL/DG1) with domain table and fail-closed rules |
| BQ-08 envelope gate | `B08` Equal-Envelope Gate `ENVELOPE_EQUAL`; `B16` F10; cost comparison voided on mismatch |
| BQ-09 frame identity | `B09` frame-extraction contract; `B10` hit `frame_pixel_digest`; `B17a`; `B16` H08/G12 |
| BQ-10 include-in-all-arms | `B02` `TRUE_ONLY_OR_LEDGERED_EXCLUSION`; `B16` B08; `B15` C11 |
| BQ-11 primary metric | mode-honest nDCG design; estimator choice `OWNER_DECISION_PENDING` (M1) |
| BQ-12 denominators/bands | `B13` Step 0; per-pair bands in `B16` F02; quantified guardrails (PROVISIONAL/B1) |
| BQ-13 identity bindings | complete digest/version chain in `B09`/`B11`/`B15`/`B16`; no digest cycle |
| BQ-14 reporting | `B10` quality/operational additions; `B12` §6/§10/§11/§11.1 |
| BQ-15 B16 1:1 | §J, §K, 38 new predicates; mapping table in this receipt (§5) |
| BQ-16 minor drift | digest names, D07 schema, determinism item, final-grade flag, recall hierarchy, duplicate block |

## 3. Design-decision application (32 rows)

- **17 GROUNDED** decisions applied directly as consistency repairs: A1, A7, J, D1, D2, D3, D5, O1, E1, G1, V1, F1, I1,
  BID1, R1, T1, X1.
- **15 PROVISIONAL_DESIGN** decisions applied but **not adopted**: A4, A5, A6, A9, N1, N2, N3, H1, E2, DG1, V2, NF1,
  M1, B1, B2. Each is labelled inline with `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` and its exact future
  validation event (**`B16` pre-execution freeze after real corpus/model evidence**). No provisional number is
  presented as measured evidence.
- Fail-closed rule: any `PROVISIONAL_DESIGN`/`OWNER_DECISION_PENDING` field present forces
  `B16 decision = BLOCKED_DO_NOT_RUN`.

## 4. Validation actually executed

Interpreter: project `.venv` Python 3.14.7, `jsonschema` 4.26.0. No network, no model/media, no benchmark execution.

| Check | Command | Result |
| --- | --- | --- |
| B10 v3 delta audit (no undocumented drift, meta-valid) | `python …/validation/build_b10_v3.py` | **PASS** |
| Positive v3 instance + negative controls | `python …/validation/instance_test.py` | **PASS** (`schema_version=2` rejected, missing `digest_algorithm` rejected, dimension/identity negatives rejected, null+`unmeasured_fields` accepted) |
| Canonical digest self-tests | `python …/validation/c14n_check.py` | **PASS** |
| Identity/judgment join fixture | `python …/validation/join_check.py` | **PASS** (0 alias/unresolved/conflict/unjudged) |
| Candidate structural verification | `python …/validation/check_candidate_docs.py` | **PASS** |
| `B10` / `B11 schema` draft 2020-12 | `jsonschema` meta-validation | **PASS** |
| `B11` template vs schema | ruby YAML → JSON → `jsonschema` | **PASS** |
| `B02`/`B11` YAML parse | ruby YAML | **PASS** |
| CSV header widths (`B04`, `B06`, `B17`, `B17a`) | uniform-width check | **PASS** (12 / 25 / 13 / 11) |
| `git diff --check` | — | **PASS** |
| Scoped secret scan of changed files | high-confidence pattern scan | **PASS** (no matches) |
| Unchanged-path proof (`B04`, `B17`) | byte compare to base commit | **PASS** |
| `B16` decision state | text check | `BLOCKED_DO_NOT_RUN`, ready box unchecked |

**r8 (R5 docs-stream repair) re-run** — same interpreter, same five scripts, all exit 0; the
`check_candidate_docs.py` assertions were extended to positively require the repaired content
(`Repair overlay:` + `REPAIRED_PROPOSED` in `B07`/`B16`, the M-09 precedence section, the estimand
cross-reference, the MDE/precision target, the consolidated 15-row provisional-decision table, the new
receipt fields, the `B18` implementation reconciliation, and `WITHDRAWN_BY_R5` in `B00`), while the
preserved-blob check now covers `B10` only and the repairable set covers the twelve repaired documents.
The r8 remediation re-run (same interpreter, same five scripts, executed at commit `f9a9ed278…` after the
final repair edit) also returned exit 0 for all five.

## 5. B16 ↔ B01–B13 coverage map

`B01`→J01–J05,J08,J09,J12,B08 · `B02`→B08,B09,H09,H11,B10 · `B03`→C07,C08,J06,J07 · `B04`→C07,C08 ·
`B05`→D01–D06,D08,K03 · `B06`→D08,K01,K02 · `B07`→E01–E06,E08,E09,J10 · `B08`→G01–G12,F10 ·
`B09`→H01–H08,H10–H13,K01,D09 · `B10`→H02,H12,D08,D09,F11 · `B11`→H03,H12,H13 ·
`B12`→report-only (no predicate required) · `B13`→F01–F11,J11 · `B14`→bias entries. No unmapped source document;
every mapped predicate is defined in the register allocation table.

## 6. BQ closure

All **16/16** `BQ` dispositions were implemented in the candidate and are recorded as `IMPLEMENTED_IN_CANDIDATE`.
The two former BLOCKING defects (BQ-01 adequacy, BQ-02 identity/join) are resolved structurally. The durable
independent review of r5 found BQ-05 not closed end-to-end: the `B11_run-manifest.schema.json` `estimand_plan` enum
and matching template placeholder omitted the documented default `THREE_ARM_FULL` (`R5-M1`), so a frozen manifest
using the documented default failed validation. Candidate r6 closes `R5-M1` at the contract level (see §7.2) and
also closes the four r5 MINOR findings. Two independent read-only reviews of r6 both returned `ACCEPT_WITH_ISSUES`:
no BLOCKING/MATERIAL contract finding; two in-scope `B13:91` MINORs were repaired in r7, and the ledger findings were
corrected in the following ledger commit. BQ-05 remains `IMPLEMENTED_IN_CANDIDATE` (contract-level closure confirmed by the r7 delta review; formal closure still
requires Owner adoption) and `G1-DOCS-ADOPT` remains not ready.
The r5 verdict evidence remains preserved in `R5_REVIEW_EVIDENCE.md`; the r6 review evidence is
`R6_REVIEW_EVIDENCE.md`.

## 7. Remaining provisional Owner decisions (15)

`A4` 8 samples/source · `A5` 25% max source share · `A6` 80 floor / 240–480 target · `A9` stratum/balance minima ·
`N1` frame-digest bytes/canonical resolution · `N2` `selected_stream` value domain · `N3` real source hash at freeze ·
`H1` held-out 20%/≥2 sources · `E2` 95% coverage floor · `DG1` sha256 + `vip-c14n-v1` · `V2` envelope strictness ·
`NF1` frame digest/resolution cap · `M1` primary nDCG estimator · `B1` quantified guardrails · `B2` 2-hour fallback
trigger.
Each must be accepted or amended by the Owner before `B16` can ever be completed; until then the package stays
`BLOCKED_DO_NOT_RUN` and cannot claim `FROZEN_AND_READY_FOR_AUTHORIZED_EXECUTION`.

## 7.1 Review corrections applied (r4)

Review history and dispositions (full detail in `REVIEW_RECORD.md` and `R5_REVIEW_EVIDENCE.md`):

- r3 candidate review: controlling `ACCEPT_WITH_ISSUES` (4 material, 4 minor) — all eight corrected in r4.
- r4 candidate review: `ACCEPT_WITH_ISSUES` (1 material, 6 minor); all eight r3 findings verified resolved — all
  seven follow-ups corrected in r5.
- r5 candidate review (`RETURNED_IN_SESSION`): `ACCEPT_WITH_ISSUES`; 6/7 prior items resolved; its three ledger
  defects were fixed in ledger commits `0897b2c7` and this ledger-close commit.
- r5 candidate review (`DURABLE_INDEPENDENT`, this ledger close): `ACCEPT_WITH_ISSUES` — **one MATERIAL finding
  remains in the frozen pack** (`R5-M1`, B11 `estimand_plan` versus `THREE_ARM_FULL`) plus four MINOR
  (`R5-m1`…`R5-m4`). `ACCEPT_WITH_LIMITS` is not supportable as-is.

Ledger-only fixes applied during this close: register review statuses replaced with verified facts, README §10
references restored, review history made explicit, and the incorrect "both B16 boxes unchecked" ledger note removed
(B16 records `[x] BLOCKED_DO_NOT_RUN`). No benchmark document was modified.

## 7.2 G1-DOCS-CONTRACT-CLOSE repair (r6) and r7 review corrections

Owner authorization: bounded Gate-1 documentation/contract repair, Option A (`G1-DOCS-CONTRACT-CLOSE`), current
session. Frozen candidate r6: `91a19397aadc1735add59c8624a703731c024540` / tree
`9e1663e81d472f3456ac769cdefb508cd45541e3` / pack tree `48dd00a0407601fb4aa9345c68d73988fb8e96d8`; immediate
predecessor ledger-close commit `338973ff3…` (pack audit base r5 `2ec314d5…`, pack `8501ddc2…`). Changes are confined to six benchmark documents and
two run-dir validation scripts; `B04`, `B07`, `B10`, `B16`, `B17` are byte-identical to their predecessors.

r7 (review-correction) candidate: `b3321a3220831c671041442197e97353f117880a` / tree `06653f3785b7f8935590c24f88d5790bbc20be99` / pack tree
`641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79`; parent `c6539ffad2fff16962cab0a896fd8d7312110068` (the r6 ledger commit). r7 changes exactly one benchmark line pair —
`B13_WINNER_DECISION_RULES.md:91` (1 insertion, 1 deletion; benchmark delta vs r6 is B13 only) — resolving the two
in-scope MINOR findings of the
independent contract review of r6 (§8 below). `B11`, `B12`, `B14`, `B15` are byte-identical to r6; `B04`, `B07`,
`B10`, `B16`, `B17` remain byte-identical to `338973ff3fd711c1d137c6003d748fb8a1468dc1…`.

RED/GREEN and chronology. RED was observed in this session on the unmodified predecessor worktree **before** the
schema edit: the added fixture built the B13 §Step 0 documented default `estimand_plan=THREE_ARM_FULL` manifest and
validated it against the predecessor schema blob, which rejected it (`True`), reproducing `R5-M1`. That is the
chronological observation; the committed fixture re-proves the same structural RED against the predecessor blob via
`git show 338973ff3fd711c1d137c6003d748fb8a1468dc1:docs/benchmarks/siglip-three-way/B11_run-manifest.schema.json`, so RED is reproducible from the
candidate even though the original ordering is not visible in the committed tree. GREEN after the fix: the same
fixture validates against r6/r7 (`True []`), the template placeholder `<THREE_ARM_FULL_OR_REDUCED_TWO_ARM>` agrees
with the enum, an undocumented scope value is still rejected, and the `TEMPLATE`-state manifest is accepted.

Contract semantics preserved: `estimand_plan` is the comparison scope, exactly `THREE_ARM_FULL` (default) |
`REDUCED_TWO_ARM` (only when pre-declared at the `B16` freeze per B16 J11). The primary estimand identity
`ITT_FROZEN_DENOM` remains defined exclusively by `B07` §Primary estimand with its denominators in `B01`/`B13`; no
new field, estimator, numeric threshold, design default or schema version was introduced.

| Finding | Repair |
| --- | --- |
| `R5-M1` | B11 schema `estimand_plan` enum (both manifest and allOf occurrences) → `["THREE_ARM_FULL","REDUCED_TWO_ARM"]`; template placeholder → `<THREE_ARM_FULL_OR_REDUCED_TWO_ARM>`; `B07` ITT identity untouched (r6) |
| `R5-m1` | B12/B13 use canonical `frame_extraction_manifest_digest` (r6) |
| `R5-m2` | B14 J06 / B15 E09 assert defined `B10` `judgment_status` (`JUDGED`/`NOT_JUDGABLE`) and `judgment_join_status != JOIN_FAILED`; no undefined `MISSING` (r6) |
| `R5-m3` | B13 secondary/diagnostic list names `Recall@5/10` and `Irrelevant@5/10`; winner hierarchy and primary rules unchanged (r6). r7 corrects the same line's B07 section citation and the `Irrelevant@5` eligible-count wording |
| `R5-m4` | B15 audit receipt mirrors `sampling_policy_digest`, `selected_stream_policy_digest`, `run_manifest_template_version` (r6) |

**Review-count reconciliation (corrected after the independent ledger review).** The r5 durable review reported
"five MINOR", but the preserved evidence (`R5_REVIEW_EVIDENCE.md`) enumerates only four document identities
(`R5-m1`…`R5-m4`); the fifth item's identity is `NOT_ENUMERATED_IN_PRESERVED_EVIDENCE` and cannot be independently
adjudicated. A ledger-integrity note (an incorrect "both B16 boxes unchecked" claim in `REVIEW_RECORD.md`) was
present at the durable-review HEAD `0897b2c7` and is a plausible fifth item, but this receipt does not assert that
as established fact. That note was replaced in ledger commit `d1a0a3930` (commit `338973ff` only changed a bold
marker); an earlier attribution to `0897b2c7`/`338973ff` was wrong and is corrected here. No document finding is
dropped, duplicated or invented.

Validation: all five validation scripts PASS (§4 command list). `check_candidate_docs.py` asserts scope-only enums
(2/2 locations), placeholder/enum agreement, `B07`-only ITT vocabulary, canonical digest name,
`judgment_join_status` presence, B13 secondary vocabulary, B15 mirror fields, and byte-identity of `B07`/`B10`/`B16`
to `338973ff3fd711c1d137c6003d748fb8a1468dc1…` and `B04`/`B17` to the r2 base; on a dirty tree it also rejects any uncommitted benchmark path outside
the six-file repair set. It does **not** diff the candidate commit to assert the exact changed set — that set is
verified separately by git (`git diff --name-status 338973ff3fd711c1d137c6003d748fb8a1468dc1 91a19397aadc1735add59c8624a703731c024540` and `91a19397aadc1735add59c8624a703731c024540 b3321a3220831c671041442197e97353f117880a`) and recorded in
`R6_REVIEW_EVIDENCE.md` §2. Earlier wording claiming the script asserts that set is corrected here.

## 7.3 R5 docs-stream repair (r8)

The independent R5 review (`40e8c1cfc6da8f0fa83d9dfc44caebb3025863be`) dispositioned PR #123's pack
`ADOPT_AS_NON_AUTHORITATIVE_DESIGN_REFERENCE_WITH_REPAIRS` and issued a DECISION_MATRIX of exact
documentation-stream repairs. r8 applies them: M-01 annotation acceptance threshold; M-02 minimum
independent reviewer count plus adjudicated-share floor; M-03 annotator qualification, language-competence
and independence attestation; M-04 TR/EN intra-pair consistency diagnostic; M-05 computed, mandatory
near-duplicate media control recorded in the receipt; M-09 B07/B13 incomplete-arm precedence; S-01
source-disjoint held-out pool; S-02 translation-equivalence attestation before any cross-language
guardrail; S-03 single deterministic `ENVELOPE_MISMATCH` rule; S-04 operationalized leave-one-query
sensitivity trigger and its freeze field; S-05 MDE/precision target with bands strictly wider than one
query and an explicit "practical threshold is not statistical significance" statement; and the B18
reconciliation with the authoritative `src/gate1/canonical_json.py`, which records the
`IMPLEMENTATION_GAP` (domain separation, float-free payloads, depth cap and duplicate-key rejection are
contract requirements the current product implementation does not enforce). `src/` was not edited.

The false-positive estimand "unification" repair is replaced by a one-line cross-reference in `B07`
(`ITT_FROZEN_DENOM` and `estimand_plan` are distinct and neither subsumes the other). The two withdrawn
findings are marked `WITHDRAWN_BY_R5` with one-line reasons in `B00` and the register: `M-08`
(false positive) and `M-13` (unsupported candidate-dependent nDCG pool claim). `M-06` is recorded as an
Owner decision with its placeholder still open in `B02`; `M-07` stays `PROVISIONAL_DESIGN`.

The fifteen provisional Owner decisions are consolidated in one table in `B16`
(§Provisional Owner Decisions) with current provisional value, owning document(s) and
"requires Owner decision before B16 freeze"; no value was chosen. Repair-introduced provisional
parameters (`iaa_acceptance_floor` proposed 0.67, `adjudicated_share_floor` proposed 0.10,
`pair_consistency_floor` proposed 0.80, the MDE method/alpha/power, and the duplicate-control
thresholds) are labelled `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`.

Every repaired document keeps `NOT_AUTHORIZED_FOR_EXECUTION`; `B16` remains `BLOCKED_DO_NOT_RUN`; the
pack remains `REPAIRED_PROPOSED` / `INFERRED_DESIGN`, a proposed protocol and not the implemented
system. No benchmark-ready, frozen, execution-authorized, model-evidence or Gate-1-promotion claim is
made anywhere in r8.

## 7.4 Adversarial-review remediation (r8, D-1..D-7)

An independent read-only review of the first R5 repair commit (`ce5febd94`) found **no BLOCKING** issues and
rated the R5 closure matrix as M-01, M-02, M-03, M-04, M-05, M-09, S-01, S-02, S-03, B18 and the
15-decision table CLOSED; M-06/M-07/M-08/M-13 `OUT_OF_SCOPE_BY_AUTHORITY`; S-04 and S-05 `PARTIAL`. It
raised three MATERIAL self-contradictions and four MINOR defects, remediated in
`f9a9ed278ff19f38a065e40ce8df86a84397f1dc` without adding any Owner decision:

- `D-1` — the one-query band-width freeze predicate was unsatisfiable because it claimed every band is
  wider than one query while the nDCG@10 band is 0.03 (not a query-count band) and the Turkish guardrail
  band is exactly one query at the A7 minimum. The predicate is now scoped to the Success@5 and Success@1
  bands, and the nDCG/Turkish bands are stated to keep exactly the floors `B13` defines (`B16` F13,
  `B14` E12).
- `D-2` — `B12` §12.1 claimed every category/language-slice/pooled split can flip the outcome, contradicting
  the `B13` Step 11 operational trigger. Only single-query and single-source removals now fire
  `SENSITIVITY_TRIGGER_FIRED`; the other checks are reported diagnostics.
- `D-3` — one condition had three incompatible consequences. It is split into (a) measured TR/EN agreement
  below `pair_consistency_floor` ⇒ annotation-quality failure `ANNOTATION_QUALITY_BLOCKED` (B16
  `BLOCKED_DO_NOT_RUN`, no winner metric; `PAIR_CONSISTENCY_WARNING` is the recorded failure status only)
  and (b) missing/incomplete attestation or evidence ⇒ `NOT_APPLICABLE_UNATTESTED` (guardrail unavailable,
  one consequence). `B05`, `B07`, `B13` Step 9, `B14`, `B15` and `B16` agree.
- `D-4` — receipt field aliases (`success5_equivalence_band`, `annotation_min_independent_reviewers`) were
  undefined in the rules; the receipt now uses the canonical names `success5_band`, `success1_band`,
  `ndcg10_band`, `editorial_usefulness_band`, `irrelevant10_band` and `min_independent_reviewers`.
- `D-5` — the duplicated `B12` report summary block is merged and the `NOT_APPLICABLE_UNATTESTED` item moved
  to the winner-rule application list.
- `D-6` — the r8 ancestry wording is corrected: `9fabe2d` is the content source (not an ancestor), and the
  rebased parent and first repair commit are stated exactly.
- `D-7` — stale `r2`/`r4` revision labels in `B12`/`B16` were updated to r8.

Status boundaries are unchanged by the remediation, and the review state remains
`REPAIRED_PROPOSED_REVIEW_OPEN`: the pack is still not accepted.

## 8. Package state

- Classification: r6 reviewed `ACCEPT_WITH_ISSUES` (two independent read-only reviews); r7 is a review-correction
  candidate whose delta review returned `ACCEPT_WITH_ISSUES` (B13 delta contract-clean; 1 MATERIAL evidence-text
  defect + 3 MINOR ledger inconsistencies, all repaired in the following ledger commit). This receipt does not
  self-certify; r7 is not accepted and remains `REPAIRED_PROPOSED_REVIEW_OPEN`.
- r6 contract/pack review: `ACCEPT_WITH_ISSUES`, no BLOCKING/MATERIAL. MINOR 1 — `B13:91` cited a nonexistent
  `B07` §Recall/Irrelevant; MINOR 2 — `B13:91` attached an eligible-subset/count notion to `Irrelevant@5` though
  `B07:174` defines a fixed denominator. Both are repaired in r7. MINOR 3 — `attachments/validation/README_VALIDATION.md`
  expected-output list is stale; it lies outside the Owner's literal write set ("the two validation scripts"), so it
  is recorded as an acknowledged residual limitation, not repaired.
- r6 ledger-integrity review: `ACCEPT_WITH_ISSUES`; 2 MATERIAL (missing `R6_REVIEW_EVIDENCE.md`; stale
  `docs_candidate` identity) + 4 MINOR (false line count; fifth-MINOR provenance; `check_candidate_docs.py`
  coverage overstatement; chronological-RED wording). All are corrected in the ledger commit following r7, and this
  file, `README.md`, `REVIEW_RECORD.md`, `NEXT_AUTHORIZATION_PACKET.md` and `BQ_DISPOSITION_REGISTER.json` are the
  corrected record. `R6_REVIEW_EVIDENCE.md` is now the evidence artifact of record.
- `B16` decision: `BLOCKED_DO_NOT_RUN`.
- `G1-DOCS-ADOPT`: **not ready**; the r7 delta review verdict is recorded, so the package is ready for Owner
  consideration of the smallest adoption packet — adoption itself is reserved to the Owner.
- Remaining provisional Owner decisions: **15, unchanged** (`A4`, `A5`, `A6`, `A9`, `N1`, `N2`, `N3`, `H1`, `E2`,
  `DG1`, `V2`, `NF1`, `M1`, `B1`, `B2`).
- Next dependent step: independent read-only review of the r7 delta; then an explicit Owner decision on
  `G1-DOCS-ADOPT`.
- No benchmark execution, no winner, no maturity/Gate promotion, no model/provider/media access, no canonical-main
  merge, no PR.
- r8 (R5 docs-stream repair) candidate: `REPAIRED_PROPOSED` / `REPAIRED_PROPOSED_REVIEW_OPEN`; the R5
  documentation-stream repairs are applied; an independent review of the first repair commit returned no
  BLOCKING issue with 3 MATERIAL + 4 MINOR defects (D-1..D-7), all remediated in `f9a9ed278` (§7.4); `G1-DOCS-ADOPT` remains **not ready** and reserved to the Owner;
  the fifteen provisional Owner decisions are consolidated in `B16` and remain unresolved; the delivery
  summary is `docs/agent-runs/2026-10-24-deepseek-gate1-implementation-delivery/README.md`.
- Hard stop before authentic V2 SigLIP2 Base validation remains in force.

The exact candidate commit/tree is recorded above; independent review history and verdicts are in `REVIEW_RECORD.md`,
`R5_REVIEW_EVIDENCE.md` (preserved) and `R6_REVIEW_EVIDENCE.md`.
