# Gate-1 Benchmark Documentation-Repair Receipt (candidate)

**Run:** `run-20261020-root-d-gate1-prep-repair`
**Owner authorization:** preparation of the Gate-1 benchmark documentation-repair candidate (not benchmark execution,
not empirical threshold adoption, not a final benchmark freeze).
**Base (authorized r2 candidate):** `0b312e8e325fa66614a80f64aa7c0a4cf5aa0824` / tree
`e215b0615fd467bac2f2ac01956584dd5f07f694`.
**Execution branch:** `root-d/gate1-repair-candidate-20261020` (fresh isolated successor worktree).
**Documentation candidate commit (r4, current):** `c5f25f2b13d83e4552e10c9990309953e793107f` / tree `43823a47020f7f6e0fb026a7394d15f954172074`; benchmark-pack tree `93a7eedc1c288a552bbe20574c41c8e21edc0723`.
**Earlier candidate (r3):** `bec21c64ee31ee9b3a6c5f24f807768fcb8e2271` / tree `49c6c17c4df1686d81943ff1c3c3eeeb230140dc` (preserved).
Evidence-only commits after this one do not change any file under `docs/benchmarks/siglip-three-way/`.

## 1. Changed-path manifest

**Modified (16, all authorized):** `B00`, `B01`, `B02`, `B03`, `B05`, `B06`, `B07`, `B08`, `B09`, `B10`, `B11`, `B12`,
`B13`, `B14`, `B15`, `B16`.
**Added (3, all authorized):** `B17a_frame-extraction-manifest-template.csv`, `B18_DIGEST_CANONICALIZATION.md`,
`B11_run-manifest.schema.json`.
**Unchanged:** `B04_query-set-template.csv`, `B17_sample-plan-template.csv` (verified byte-identical to base).
**Evidence/ledger:** this run directory only (`docs/agent-runs/run-20261020-root-d-gate1-prep-repair/`).
**Nothing outside `docs/benchmarks/siglip-three-way/` and this run directory changed.**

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

## 5. B16 ↔ B01–B13 coverage map

`B01`→J01–J05,J08,J09,J12,B08 · `B02`→B08,B09,H09,H11,B10 · `B03`→C07,C08,J06,J07 · `B04`→C07,C08 ·
`B05`→D01–D06,D08,K03 · `B06`→D08,K01,K02 · `B07`→E01–E06,E08,E09,J10 · `B08`→G01–G12,F10 ·
`B09`→H01–H08,H10–H13,K01,D09 · `B10`→H02,H12,D08,D09,F11 · `B11`→H03,H12,H13 ·
`B12`→report-only (no predicate required) · `B13`→F01–F11,J11 · `B14`→bias entries. No unmapped source document;
every mapped predicate is defined in the register allocation table.

## 6. BQ closure

All **16/16** `BQ` dispositions are `IMPLEMENTED_IN_CANDIDATE` (implemented as above). The two former BLOCKING defects
(BQ-01 adequacy, BQ-02 identity/join) are resolved structurally. No defect is left as "design only".

## 7. Remaining provisional Owner decisions (15)

`A4` 8 samples/source · `A5` 25% max source share · `A6` 80 floor / 240–480 target · `A9` stratum/balance minima ·
`N1` frame-digest bytes/canonical resolution · `N2` `selected_stream` value domain · `N3` real source hash at freeze ·
`H1` held-out 20%/≥2 sources · `E2` 95% coverage floor · `DG1` sha256 + `vip-c14n-v1` · `V2` envelope strictness ·
`NF1` frame digest/resolution cap · `M1` primary nDCG estimator · `B1` quantified guardrails · `B2` 2-hour fallback
trigger.
Each must be accepted or amended by the Owner before `B16` can ever be completed; until then the package stays
`BLOCKED_DO_NOT_RUN` and cannot claim `FROZEN_AND_READY_FOR_AUTHORIZED_EXECUTION`.

## 7.1 Review corrections applied (r4)

The controlling independent review returned `ACCEPT_WITH_ISSUES` (0 blocking, 4 material, 4 minor). All eight were
corrected in r4: B06 exemplar alias; B18 per-artifact CSV sort keys (incl. B17a); B10 optional `judgment_id`;
B16 recorded `BLOCKED_DO_NOT_RUN` decision box; B11 schema `$id` version alignment; `c14n_check.py` domain table
completed; register dispositions/freeze states updated from "not written" to `IMPLEMENTED_IN_CANDIDATE` /
`REPAIRED_PROPOSED`; README §6/§7 phase-scoped so they no longer claim the benchmark docs are unchanged.

## 8. Package state

- Classification: `REPAIRED_PROPOSED` — limited to what the tests and independent review actually support.
- `B16` decision: `BLOCKED_DO_NOT_RUN`.
- No benchmark execution, no winner, no maturity/Gate promotion, no canonical-main merge, no PR.
- Hard stop before authentic V2 SigLIP2 Base validation remains in force.

The exact candidate commit/tree is recorded above; independent review history and verdicts are in `REVIEW_RECORD.md`.
