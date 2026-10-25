# Gate-0 D8 Closure — Independent Adversarial Review

- **Date:** 2026-10-25
- **Reviewer lane:** `d8-reviewer` (fresh independent reviewer; did not author D8)
- **PR:** #173 · branch `implementation/g0-schema-media-closure-20261025`
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g0-schema-media-closure-20261025`
- **Candidate:** frozen HEAD `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2` + uncommitted worktree
- **Tracked diff sha256:** `577f5b98060d16beffb8e413e6a3f2c1ed4712e2d624921e36fcfa75098ef507` — independently reproduced, equals the fingerprint; **no candidate drift**
- **Frozen status sha256:** `d77eeaefb46e41da94b593b59c5108788b3577011f08dfea7228c66d2071071e` — live raw status differs only because the parallel verifier lane added `D8-verification.md` + `evidence/d8-verification/`; filtering exactly those two paths reproduces the frozen hash
- **Verdict:** **ACCEPT_WITH_FINDINGS** — 0 blocking findings; 1 MAJOR (non-blocking for this candidate, conditional), 3 MINOR, 2 NIT

## Scope and method

- Read `D8-representation-identity-decision.md` (adopted D8-1…D8-8, authority trace, rejected alternatives A–F), `D8-field-inventory.md` (§2 dispositions D8-01…D8-23, §4 E1–E19, §5 registry, §7 non-claims), `D8-closure.md`, the `task7-review-disposition.md` addendum, and the candidate diff for the spec, three schemas, producer, validator, four test files and the semantic-closure fixtures.
- Inspected all 13 schemas programmatically (required/properties/`$defs`/`$ref` resolution, `additionalProperties`), the produced-registry JSON, the config/ledger schemas, the fixture set, and the verifier script wiring.
- Exercised `validate_artifact_set` with 21 adversarial in-memory mutations of the fixture/produced-run shape (no repo mutation); targeted pytest `test_ranking.py test_schema_ranked_candidates.py test_schema_run_manifest.py` = **34 passed in 0.30s**.
- Reasoned RED from code only (candidate is frozen; pre-fix tree not executed → historical RED is `NOT_OBSERVED`).
- Read the verifier lane’s `D8-verification.md`/evidence only after forming my own conclusions; verification-of-record remains theirs.

## Surface verdict summary

| Surface | Verdict | Basis |
|---|---|---|
| A Decision/authority | ACCEPT | Alternative A exactly implemented; deviation justified; frozen constants untouched |
| B Schema closedness | ACCEPT | 18-key required surface, optional closed `arms`, payload 7, prohibited fields gone |
| C Validator semantics | ACCEPT_WITH_FINDINGS | Tautology replaced; real checks; residual F2/F3 joins |
| D Producer | ACCEPT | Identity separation, no fabricated metadata representation, deterministic, config refusal |
| E Registry | ACCEPT | 13 entries schema-derived; two disclosed exceptions (gate_decision prose, typed_interval union) |
| F Tests | ACCEPT | Specific assertions, targeted green; F1 path untested |
| G Docs | ACCEPT_WITH_NITS | Honest open deltas; F5 underclaims, F6 line ranges |
| H Adversarial | ACCEPT_WITH_GAPS | 16/16 mutations rejected; F2/F3/F4 pass-throughs identified |
| I Evidence boundary | ACCEPT | NOT_RUN/rc20 preserved; secret false positive is pre-existing/non-candidate |

## Findings

| ID | Severity | Finding (file:line) | Authority pointer | Required action | Blocks PR integration |
|---|---|---|---|---|---|
| F1 | MAJOR | Producer emits spec-mandated failed-vector **status rows** (`score/rank=null`, `score_status`=`ZERO_VECTOR`/`NON_FINITE`/`FAILED`, `coverage_status`=`FAILED`) carrying a real `representation_id` whose representation status is non-`SUCCEEDED` (`src/gate0/ranking.py:88-90,112`; `src/gate0/execution.py:893-894,517-524`; `src/gate0/arms/semantic.py:131-141`), but the new validator rejects every such row (`src/gate0/contracts/validator.py:373-375`: `ranked candidate representation is not SUCCEEDED`). Spec requires status rows (`docs/implementation-spec-v1.1.md:188`) and §9.2’s vocabulary omits `FAILED` (`:393-394`) though schema enum and producer use it. A legal non-finite/zero vector would make the pipeline fail its own validator. | spec §5 :188,:191; §9.2 :393-396; decision D8-2/D8-5/D8-7 | Pick one contract: (a) validator requires `SUCCEEDED` only for primary ranked rows (rank/score non-null) and permits non-`SUCCEEDED` status rows, or (b) failed status rows omit `representation_id` (adjust schema/ranking/evaluation). Align spec vocabulary with the schema enum. Add a producer-path test. | No for this frozen candidate (retained synthetic run: 256/256 representations `SUCCEEDED`), but must be resolved before any authorized run that can emit a non-finite/zero vector; otherwise the failure path is unusable. |
| F2 | MINOR | No cross-artifact join from ranked-candidate/window-judgment `window_id` to `window_sample_manifest.jsonl` (or `run_manifest.windows`). Only embedding rows are window-checked, and only against `rep.window_id` (`src/gate0/contracts/validator.py:362-377`). Probe: metadata row with `window_id: window_nonexistent` + fresh candidate id passes `validate_artifact_set`. With D8-3 removing duplicate coordinates, `window_id` is the sole coordinate join. | spec §3 :98-112; §9.2 ranked row; decision D8-3 | Validate referenced `window_id`s against `window_sample_manifest.jsonl` (canonical, D2) or the `run_manifest.windows` projection until D2. | No (pre-existing; D2 candidate) |
| F3 | MINOR | Registry closedness is enforced as a kind multiset only (`src/gate0/contracts/validator.py:320-340`); a run may declare both arms yet publish ranked rows for only one arm and still pass (probe: both declared, metadata-only rows → PASS). | decision D8-1; ADR D03; spec §9.2 :356 | Require ≥1 ranked row per declared arm kind (or arm id) when rows exist; add a negative test. | No (not required by integration-blocker item 3; D2 candidate) |
| F4 | MINOR | Verifier green paths bypass the new semantic checks: `--schema-payloads` validates per-artifact payloads only and never calls `validate_artifact_set` (`scripts/verify-gate0.py:76-119`); `--manifest-closure` alone is absent from the semantic-branch guard (`:219`) and returns rc0 with no output/validation (reproduced by static run; verifier lane saw the same dispatch no-op). File is not in the candidate diff. | D8-5; evidence boundary | Cite `--foreign-keys` (or combined) as the only D8 semantic gate; a bare 13/13 line is not provenance evidence. Future fix: add `manifest_closure` to the guard and give it an independent algorithm. | No (pre-existing script defect; evidence-scope issue) |
| F5 | MINOR | Conservative doc underclaims: closure E10 says egress fields are “schema marks them optional” (`D8-closure.md:38`) while `schemas/gate0/runtime_and_failure_ledger.json` `$defs/event` `allOf` requires all nine for `event_type=EGRESS_BLOCKED` (`transmitted_bytes` const 0, `payload` null); E16 (`:44`) repeats “full conditional not enforced”; closure §3.7 (`:119`) says `SEMANTIC_ARM_ID_MISMATCH` has no unit test but `tests/gate0/unit/test_ranking.py:165` exists and passes. | D8-7/D8-8; spec §9.2 :390-393 | Correct closure E10/E16 and §3.7; resolve the `FAILED` vocabulary mismatch with F1. | No |
| F6 | NIT | E-table line ranges: E8 claims `:388-396` (actual vocabulary note `:393-398`); E13 claims `§9.1 :319-327`, overlapping the `arms` paragraph owned by E19 (`:325-331`). ≥12/19 ranges exact on spot check (E1–E7, E9–E12, E14–E19). | `D8-closure.md:36,41` | Tighten the two ranges. | No |

## A. Decision / authority

- **A1** Alternative A is implemented exactly as adopted: explicit `arm_id` plus closed `representation_kind` registry (`schemas/gate0/run_manifest.json` `properties.arms`, `$defs.arm`, enum `metadata_floor|embedding`, `additionalProperties:false`, `minItems:1`, `uniqueItems:true`), with `representation_id` optional in JSON Schema and conditionally enforced cross-file (D8-1/D8-2).
- **A2** The one recorded deviation from Q1-A’s text (“required `revision_id`”) is justified: spec §9.2 (:304-326) prohibits unlisted fields and §3 (:89-99) forbids a second logical owner, so the duplicate coordinates/`revision_id` had to leave the ranked record (decision §D8-3). This is narrower than the option text, not a widening.
- **A3** Metadata arm is free of invented identity: payload exactly nine fields with no `representation_id`, `model_identity`, dimension, dtype, embedding, or representation record (`src/gate0/execution.py:436-455`; verifier structural d4; `test_ranking.py` key-set assertions). Representations are built only from the real embedding path (`execution.py:369-401`, `arms/semantic.py:75`).
- **A4** Frozen surface unchanged: no diff in `src/gate0/evaluation.py` or `config/gate0/default.json`; thresholds 20/24, 5/24, 3/6, 24+8 queries, 2 FPS ticks, 4 s half-open windows, T08 formulas, review isolation, NOT_RUN boundary untouched (spec diff is field/enum/ownership text; verifier e1 saw the same thresholds and 13 frozen metric ids).
- **A5** The spec amendment stays within D8 scope (no frozen constants, no new config key — Q3=A config-closed holds).

## B. Schema closedness

- **B1** `run_manifest.json` required root is exactly the frozen 18 keys; `arms` is an optional closed root property, not required, and needs no version bump.
- **B2** `additionalProperties:false` intact at root and `$defs/arm`; ranked root/payload closed; all 13 schemas closed (`test_schemas.py:40`).
- **B3** Validator requires the registry whenever ranked/judgment rows exist (`validator.py:320-330`); a run without rows may omit it.
- **B4** `ranked_candidates.json` payload required = 7; `representation_id` is the only conditional field (documented as validator-enforced, no arm id hardcoded); optional `score/rank/tie_key` remain.
- **B5** Removed fields (`revision_id, interval_ref, start, end, mapping_ref, origin, time_base, input_artifact_refs`) are absent from ranked schema, producer payloads, fixtures and payload assertions; grep residuals are prohibition assertions (`test_schema_ranked_candidates.py:47-48`) and unrelated `src/vip_fvs`/`src/gate3` modules.
- **B6** Artifact-envelope `input_artifact_refs` remains where §9.2 places provenance (envelope), not on the ranked record — no prohibited residual surface.

## C. Validator semantics

- **C1** The former tautology is gone; resolution is unconditional (`validator.py:320-382`).
- **C2** New checks verified by code and probe: registry required with rows; array/entry shape; known kinds; duplicate ids; exactly one metadata_floor + one embedding kind; unknown/undeclared arm on ranked rows and judgments; embedding representation present/id-valid/resolves-once/window-matches/`SUCCEEDED`; metadata rows must not carry `representation_id` (including explicit null, since `in row` is tested first); global candidate-id uniqueness; representation-id uniqueness; pooling `MEAN_TARGET_SLOTS`; accumulation `target_tick_ascending_serial`; sampling-manifest digest match; tombstone consumption via ranked envelope refs.
- **C3** Probe results: metadata+real representation → REJECT; `arms:null`/string → REJECT; duplicate candidate/representation id → REJECT; referenced `FAILED` representation → REJECT; window mismatch → REJECT; unknown arm → REJECT; pooling/digest tamper → REJECT; tombstone dependency → REJECT; positive baseline, extra legitimate metadata row, both-arm registry → PASS.
- **C4** No vacuous comprehension/always-true condition found; the tombstone check is non-vacuous for producer runs because the ranked envelope consumes `window_sample_manifest` + `queries` (`execution.py:1101-1150`), unlike the hand-made fixture envelope.
- **C5** Checks are applied to every ranked row and window judgment, not only when a producer “happens” to emit them (validator iterates the artifact payloads).
- **C6** Real residual gaps found by probe rather than tests: fabricated metadata `window_id` (F2) and missing per-arm row cardinality (F3).

## D. Producer

- **D1** Metadata payload has no `representation_id`/duplicate coordinates (`execution.py:436-455`).
- **D2** Semantic `candidate_id = opaque_id("candidate", {query_id, arm, window_id})` is distinct from the real `representation_id` FK, fixing the old per-query reuse (`:500-524`).
- **D3** Both arms are ranked and written deterministically through `_sorted_records` (`:893-894`); ties/order unchanged apart from identity separation.
- **D4** `arms` emitted at prepare from `config.model.semantic_arm_id` with `SEMANTIC_ARM_ID_MISMATCH:<id>` refusal (`:593-605,671`); replay recomputes through the same functions and does not rewrite arms.
- **D5** `_stage_evaluate` re-joins `revision_id/start/end/mapping_ref/origin/time_base` from `manifest["windows"]` into in-memory candidate dicts only (`:904-967`); the ranked artifact and `ranking_digest`/`baseline_digest` are written before that stage, so published artifacts/digests are unaffected by code read. Byte-level digest stability under a full end-to-end rerun is **NOT_OBSERVED** by me; the projection dependency is the accepted open delta D2/closure §3.6, not a new violation.

## E. Registry

- **E1** 13 `required_payload_fields` entries match payload schemas: `run_manifest` = 18, `ranked_candidates` = 7 with `representation_id` absent (`test_schemas.py:135,161`).
- **E2** The equality test derives expectations from schema `$defs` (`_schema_payload_required`), not from `registry.json` — not self-referential — except prose-only `gate_decision.md`, which uses a hardcoded 9-field test constant (disclosed closure §3.5).
- **E3** `window_sample_manifest` remains the 7-field `sample_target` set and cannot express the declared `typed_interval` union member (closure §3.4, open, disclosed).

## F. Tests

- **F1** Targeted run: 34 passed in 0.30s (schema ranked/run-manifest + producer ranking).
- **F2** RED reasoning: pre-fix producer metadata payloads carried removed coordinates/`representation_id` (key-set assertions fail); the pre-fix tautology would skip metadata rows with a resolvable `representation_id` (validator test `test_metadata_candidate_carrying_representation_id_fails` would pass → RED); missing/unresolved/mismatched representations, duplicate ids, sampling-digest mismatch and absent `arms` were unchecked pre-fix. Historical chronological RED is **NOT_OBSERVED** (frozen candidate, pre-fix tree not run).
- **F3** Assertions are specific (exact error/message strings and key sets), not generic exception catches.
- **F4** No weakened assertion, broad `try/except`, or fixture mutation that hides producer behavior found; fixtures match the new producer shape (arms present, one embedding row with real `representation_id`).
- **F5** Coverage gaps: no test for producer-emitted failed-vector status rows (F1’s path), no `arms:null`/non-array negative (JSON Schema/probes cover), no missing-`representation_status` negative (schema covers), `gate_decision` registry expectation is a local constant.
- **F6** Schema-only ranked tests correctly cannot prove the cross-file conditional; validator tests elsewhere cover it.

## G. Docs truthfulness

- **G1** Spec now describes the adopted ownership/conditional contract, including the optional closed `arms` and “projection is not a canonical owner”.
- **G2** Declared closed unions (`gold_events`, `window_sample_manifest`, `source_manifest`) and the gold_event/typed_interval split are not yet materialized in schema/producer; that is disclosed as open D3/D2 (closure §3.1–3.3; E4/E12 say “not yet”/“partially”), matching the decision, not claiming materialization.
- **G3** `D8-closure.md` lists all seven open deltas honestly (relation, typed_interval, merged gold_event, registry union member, prose-only gate_decision, windows projection, config-mismatch misstatement) and makes no verification claim (integrator placeholder, §4).
- **G4** No overclaim of 13/13 PASS, Gate-0 PASS, or Gate promotion in D8 docs; grep shows only non-claim/historical wording.
- **G5** `task7-review-disposition.md` addendum is append-only (+46 lines) and accurate about “reported by impl lane, pending integrator verification”.
- **G6** E1–E19 spot check: ≥12/19 exact; E8/E13 over-broad (F6).
- **G7** Remaining inconsistency: spec representation vocabulary (:393-394) omits `FAILED`, used by schema/producer (F1/F5).

## H. Adversarial / false-green

| # | Malformed-but-schema-plausible mutation | Result | Verdict |
|---|---|---|---|
| 1 | metadata row + real manifest `representation_id` | REJECT (`metadata-floor candidate must not declare representation_id`) | closed by D8 |
| 2 | `arms` null/string/non-array; duplicate or unknown arms/kinds | REJECT | closed |
| 3 | embedding row → wrong window / unknown id / non-`SUCCEEDED` | REJECT | closed (over-rejection F1) |
| 4 | duplicate candidate id / representation id; sampling-digest tamper; tombstoned dependency | REJECT | closed |
| 5 | metadata row with fabricated `window_id` + unique candidate id | PASS | real gap **F2** |
| 6 | both arms declared, metadata-only ranked rows | PASS | real gap **F3** |
| 7 | consistent D03-deviant arm ids with correct kinds | PASS | acceptable: D8-1 does not hardcode ids; producer refuses via config; tamper-detection limit only |
| 8 | `--schema-payloads`-only verifier run on mutated set | PASS 13/13 with D8 checks bypassed | evidence-scope gap **F4** (pre-existing) |
| 9 | legal failed-vector producer status row | REJECT | inverse false-red **F1** |

Conclusion: the tautology is genuinely replaced (16/16 independent mutations rejected across my probes and the verifier matrix); remaining pass-throughs are F2 (pre-existing join), F3 (declared-registry vs rows), F4 (verifier path), plus the producer/validator contradiction F1.

## I. Evidence boundary

- **I1** No real/protected/archive media, authentic models, provider calls, Gate-0 PASS, or auto-merge are claimed by the D8 docs; none are implied here. Media corpora force `validity = "NOT_RUN"` (`execution.py:1029,1046`), and the retained synthetic run is rc 20 with `benchmark_status`/`gate_decision`/`stop_reason` = `NOT_RUN` and `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS` (verifier evidence; I did not rerun the pipeline).
- **I2** Actual provider/model/network execution and host sandbox observation are **NOT_OBSERVED**; only static non-claim evidence and blocked-egress sentinels exist.
- **I3** The verifier’s `--secrets` rc30 is a pre-existing false positive, independently reproduced here: exactly 4 regex hits in two tracked files outside the candidate diff (`docs/audits/2026-10-08-branch-preservation-recovery-certification.json`, `tests/scripts/test_verify_workspace_source_authorization.py`, literal `sk-packet-…` fixture ids).
- **I4** Verification-of-record (full suite 776 passed, 13/13 schema payloads, 16/16 mutation matrix, retained run) belongs to the verifier lane; I read it only as corroboration after independent conclusions.
- **I5** `ACCEPT_WITH_FINDINGS` is scoped to the frozen fingerprint; any candidate change invalidates it.

## Non-claims

This review is not a Gate-0 PASS, not merge approval, not certification, and not evidence of real media, authentic model weights, provider calls, or host sandbox observation. It does not assert historical RED/GREEN chronology (frozen candidate; **NOT_OBSERVED**), does not restate or certify the verifier lane’s results, and fixes nothing.

## Round-2 delta review — F1/F5/F6 on diff `3fb6d423`

**Reviewer lane:** d8-reviewer (round-2 delta). **Date:** 2026-10-25. **Candidate:** HEAD `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2`, tracked diff sha256 `3fb6d423e3d8db2c19e773fd0c13d1151cc33cae3a19937cdcaee7d44148a5e6` (round-1 review filed at `577f5b98…`). **Delta scope check:** only `docs/implementation-spec-v1.1.md` (+5 insertions), `src/gate0/contracts/validator.py` (+4/−4), `tests/gate0/unit/test_schemas.py` (+18), `tests/gate0/unit/test_ranking.py` (+11) changed in diff shape; `schemas/*`, `src/gate0/execution.py`, and `tests/gate0/fixtures/semantic-closure/*` diff counts are unchanged from round 1. Status drift is confined to the verifier lane's untracked `evidence/d8-verification/` plus the D8 docs; no candidate path outside the described deltas moved.

**Verdict: ACCEPT_WITH_FINDINGS (0 blocking).** F1 is resolved on its merits (not vacuous, no other rule weakened); F5/F6 corrections are factually accurate; F2/F3/F4 remain honestly OPEN and non-blocking; one residual layering risk is recorded (R1) and does not require a candidate change.

### F1 — resolved

- `src/gate0/contracts/validator.py:362-382`: `representation_id` is still `_id`-required (`invalid ranked candidate representation_id`) and window-matched (`representation window mismatch`) for **every** embedding-arm row, including status rows; only the encoding check moved behind `if (row.get("score_status") == "FINITE" and rep.get("representation_status") != "SUCCEEDED"): _fail("ranked candidate representation is not SUCCEEDED")`. Message text is unchanged; metadata-floor prohibition is unchanged.
- Non-vacuity: the fixture has exactly one ranked row (`candidate_1` → `representation_1` → `window_1`, `FINITE`) and `run_manifest.representations[0]` is that same `representation_1`. So `test_schemas.py:300` mutating `representations[0]` to `FAILED` and the row to a failed status genuinely pairs the mutated representation with the embedding row; `:310` keeps the row `FINITE` against the same mutated rep and expects the original message. Only the status-row test is fix-sensitive (it fails on the pre-fix unconditional gate); the FINITE test guards against over-relaxation; `test_ranking.py:49` exercises the producer `rank_candidates` status-row shape (coverage, not fix-regression).
- Independent probes (`validate_artifact_set`, parsed fixture): P0 baseline PASS; P1–P3 status rows with `FAILED`/`ZERO_VECTOR`/`NON_FINITE` rep PASS; P4–P6 `FINITE` rows against the same three reps REJECT the unchanged message; P7 status row with unknown rep id REJECT `unknown representation id`; P8 status row window mismatch REJECT; P9 status row without rep id REJECT `invalid ranked candidate representation_id`; P10 metadata row carrying a rep REJECT; P11 status row + `SUCCEEDED` rep PASS (allowed); P14 `FINITE` with null score/rank + `FAILED` rep REJECT (gate keys on `score_status`, not nullable score).
- `docs/implementation-spec-v1.1.md` footnote (`:387-394`) and vocabulary (`:398-401`) now state exactly this: required window-matched FK on every embedding row, `SUCCEEDED` only when `score_status` is `FINITE`, `FAILED` in the frozen vocabulary. Matches schema (`run_manifest.json` `representation_status` enum) and producer (`arms/semantic.py`).
- No other D8 rule weakened: required-id, window, unknown-id, metadata, candidate-id uniqueness, duplicate representation, sampling-digest, and tombstone checks are untouched; schema/producer/fixture content is byte-identical to the round-1 candidate by diff counts and direct invariant re-checks (ranked payload 7 required / 11 props, run_manifest 18 required / 56 props / `arms` not required, registry ranked = 7-field set, run_manifest registry = 18).

### F5/F6 — corrections verified

- F5: closure E10 (`:357 + :394-397`) and E16 (`:254-258`) correctly say the nine `EGRESS_BLOCKED` fields are schema-enforced by `schemas/gate0/runtime_and_failure_ledger.json` `$defs/event` `allOf` (`transmitted_bytes` `const: 0`, `payload` `type: null`); §3.7's corrected claim matches `tests/gate0/unit/test_ranking.py:176 test_semantic_arm_id_mismatch_is_refused` with `pytest.raises(ValueError, match="^SEMANTIC_ARM_ID_MISMATCH:")`.
- F6: E8 range `:355 + :398-401` matches the vocabulary lines; E13 `§9.1 :319-323` matches the record-collection paragraph and no longer overlaps the `arms` paragraph `:325-331`.

### F2/F3/F4 — still OPEN, still non-blocking

`D8-closure.md` §7 table (lines 167-169) and decision §D8-9 (`:216-220`) mark F2 (no ranked/judgment `window_id` → `window_sample_manifest.jsonl` join), F3 (registry enforced as a kind multiset, not "at least one row per declared kind"), and F4 (`--schema-payloads` / bare `--manifest-closure` verifier dispatch gaps, pre-existing, file outside the candidate diff) as OPEN. No document claims any of them fixed.

### Residual risks (no candidate change required)

- **R1 (new, layering):** with `validate_artifact_set`/`--foreign-keys` alone, a row whose `score_status` is absent or lower-cased escapes the FINITE gate and may reference a failed representation (probes P12/P13 PASS). The JSON Schema layer rejects both (required 7-field payload, uppercase enum), so the combined evidence gate is sound — but the F1 rule is no longer self-contained in the semantic validator, and evidence that omits schema-payload validation is insufficient (already F4).
- R2–R4 = F2/F3/F4; R5 = open D2/D3 deltas (typed_interval producer, relation record, gold_events split, `run_manifest.windows` projection) unchanged.

### Commitability under Owner authority

Subject to the integrator re-running generated-media 13/13, `--foreign-keys` (or the combined verifier invocation), full suite, and negative-provenance checks on **this exact fingerprint** (`3fb6d423…`) and recording them, the round-2 candidate is **committable and pushable to the implementation branch** under the Owner's synthetic/local authority. This statement authorizes **no merge, no canonical-main integration, and no Gate-0 promotion**; the verification-of-record remains the verifier/integrator lane's, and this review fixes nothing.

Targeted tests re-run by me: `pytest tests/gate0/unit/{test_schemas,test_ranking,test_schema_ranked_candidates,test_schema_run_manifest}.py -q` → 76 passed (0.37 s); the full suite was not re-run (verifier lane owns it). Non-claims of the round-1 report remain in force.
