# Gate-0 D8 Closure — Independent Verification

- **Date:** 2026-10-25
- **Verifier lane:** independent adversarial verifier (`d8-verifier`), PR #173, repository `video-intelligence-pipeline`
- **Objective:** independently confirm or refute the D8 closure claims (generated-media closure evidence, full suite, verifier 13/13, report rc 20 / NOT_RUN) and adversarially test the negative-provenance guarantees of the frozen candidate.
- **Verdict:** **VERIFIED_WITH_FINDINGS** (candidate D8 closure verified; findings are non-candidate: one refuted expectation in the verifier brief, two pre-existing verifier/scan gaps — see §8).

## Commands and environment

| Item | Value |
|---|---|
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g0-schema-media-closure-20261025` |
| Branch | `implementation/g0-schema-media-closure-20261025` |
| Python | `PYTHONPATH=src ../../.venv-gate0/bin/python` (run from worktree) |
| ffprobe/ffmpeg | `/opt/homebrew/bin` on PATH, ffprobe/ffmpeg 9.0.2 |
| Evidence dir | `docs/agent-runs/2026-10-25-g0-schema-closure/evidence/d8-verification/` |
| Mutation/scratch | `/tmp/d8_mutations.py`, `/tmp/d8_structural_checks.py`, `/tmp/d8-verify-scratch/` (no repo mutation) |

## STEP A — Candidate fingerprint

Computed with the same commands recorded in `/tmp/g0-d8-candidate-fingerprint.txt`.

| Field | Expected (frozen file) | Observed | Verdict |
|---|---|---|---|
| HEAD | `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2` | `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2` | PASS |
| Branch | `implementation/g0-schema-media-closure-20261025` | same | PASS |
| `git diff` sha256 | `577f5b98060d16beffb8e413e6a3f2c1ed4712e2d624921e36fcfa75098ef507` | same | PASS |
| `git status` sha256 | `d77eeaefb46e41da94b593b59c5108788b3577011f08dfea7228c66d2071071e` | unmodified while only pre-existing paths are included; **excluding this verifier's own two authorized new paths (`D8-verification.md`, `evidence/d8-verification/`) reproduces `d77eeaef…` exactly**, both before and after the memo was written | PASS |
| Untracked `D8-closure.md` | `f26e757a…` | same | PASS |
| Untracked `D8-field-inventory.md` | `5aa702ed…` | same | PASS |
| Untracked `D8-representation-identity-decision.md` | `cd50f60b…` | same | PASS |

The only status-hash delta is the verifier's authorized new `evidence/d8-verification/` directory; filtering it reproduces the frozen status hash exactly. **No CANDIDATE_DRIFT.**

## STEP B — Actual generated-media closure

Command (from worktree):

```
docs/agent-runs/2026-10-25-g0-schema-closure/task7_verify_generated_media.py \
  --evidence-dir docs/agent-runs/2026-10-25-g0-schema-closure/evidence/d8-verification --keep
```

- Exit code: **0**; stderr empty (`task7-stderr.log` sha256 is the empty-file digest).
- Retained synthetic run dir (`--keep`): `/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/g0-task7-verify-iwrhz93i/outputs/run_media_task7_closure` (inputs: `.../g0-task7-verify-iwrhz93i/inputs`).
- Corpus: locally generated synthetic MP4 corpus (`tests/gate0/fixtures/generated-media/build_media_corpus.py`; 1 DEVELOPMENT revision + 3 EVALUATION revisions), **not** real/protected archive media.

### Stage chain (10 stages, all `SUCCEEDED`, exit_code 0)

`prepare → inventory → split → label → preflight → extract → embed → rank → evaluate → report`

### Verifier entrypoint on the retained run (`scripts/verify-gate0.py`, inspected first)

| Flag | rc | Observed marker |
|---|---|---|
| `--schemas` | 0 | `schemas=PASS` |
| `--schema-payloads` | 0 | 13/13 file lines `=PASS` + `schema_payloads=PASS` |
| `--foreign-keys` | 0 | `foreign_keys=PASS` |
| `--manifest-closure` (alone) | 0 | **no output** (see finding F2) |
| `--manifest-closure --foreign-keys` | 0 | `foreign_keys=PASS` + `manifest_closure=PASS` |
| `--artifact-count 13` | 0 | `artifact_count=13` |

All 13 artifact payloads reported PASS: source_manifest.json, discovery_authorizations.jsonl, policy_decisions.jsonl, split_manifest.json, queries.jsonl, gold_events.jsonl, window_judgments.jsonl, window_sample_manifest.jsonl, run_manifest.json, ranked_candidates.jsonl, runtime_and_failure_ledger.json, metrics.json, gate_decision.md.

### Boundary / decision fields (produced run)

| Field | Observed |
|---|---|
| `report_returncode` | **20** |
| `artifact_count` | **13** |
| run_manifest `status` | `REPORTED` |
| `corpus_kind` | `generated_synthetic_media_not_experiment_evidence` |
| `evidence_class` | `MEASURED` |
| `media_measurement_origin` | `LOCAL_GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS` |
| `evidence_class_boundary` | embedding `SYNTHETIC_FIXTURE`, experiment_result `NOT_OBSERVED`, ground_truth `SYNTHETIC_FIXTURE`, media_sampling `MEASURED` |
| `run_decision` | benchmark_status `NOT_RUN`, gate_decision `NOT_RUN`, stop_reason `NOT_RUN`, detail `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS` |
| gate_decision.md | `benchmark_status: NOT_RUN`, `gate_decision: NOT_RUN`, `stop_reason: NOT_RUN`; contains **no** `PASS` claim |
| thresholds | 20/24, 5/24, 3/6 exactly |
| arms | 2: `metadata-floor`/`metadata_floor`, `offline-development-arm`/`embedding` |
| media tools | ffmpeg/ffprobe 9.0.2 (`/opt/homebrew/Cellar/ffmpeg/9.0.2/...`) |
| host sandbox observation | `NOT_OBSERVED` (`host_sandbox_observation`), bwrap sandbox attestation present in manifest |

Network / provider boundary: `--no-provider`, `--deny-network`, `--synthetic-only`, `--prohibited-artifacts` all PASS rc0. The run ledger contains exactly 4 `EGRESS_BLOCKED` sentinel events (DNS, HTTP_PROXY, PROVIDER, LOOPBACK) from the same preflight attempt. **Actual external provider/model/network calls: NOT_OBSERVED** (no runtime telemetry can prove absence beyond the static surface scan + in-run sentinel evidence).

### Evidence files (all under `docs/agent-runs/2026-10-25-g0-schema-closure/evidence/d8-verification/`)

| File | sha256 |
|---|---|
| `task7-generated-media-closure.json` | `38944bd1679cae482d3ec1a6aca44a2f1f525a4784606ca1125b71bfa244cffc` |
| `task7-stdout.log` | `e5dc54523c6cf8b9b37a67515158c945112b3a53f5e1395cd23a942696998ac4` |
| `task7-stderr.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (empty) |
| `independent-verifier.log` | `0e4349ccb24c3dd9b20e45bacf4711c0811c2832a041be69904c569b9b10c40f` |
| `independent-verifier-manifest-closure.log` | `57449a8f4eb27faed7b9b76ba259ab7c84cfac975e089b0d77b50f525ffb27a4` |
| `full-suite.log` | `76e6d56b7d5012641e7101a0beb1294ebd0e376373c28f59e0d158d24c8661f6` |
| `mutation-matrix.log` | `f7335d0ac64459ce888f5b71090beaef037db145308d4065e2a0c61f09bb4416` |
| `structural-checks.log` | `7bbf2d03e00908ae9e884b95d4fa3f6e344ced8c8166584defef1d3bdbbe8188` |
| `static-checks.log` | `ae9224c180070661c9fa9e4714f46f6d5428133461381c7ce4f2e52b14df3185` |
| `specific-tests.log` | `0e96d7ca7406320840ee2e704cbada03e2fe4b6d6aea1d667b4f685b07e7e24d` |

Retained run artifacts (for later mutation work): `run_manifest.json` `ac688920a49a451ed9fc3698979eb455abbea43b90bd2e070583e83abecbd4fd`, `metrics.json` `ae883b32738ac725d36f13a097303f31758b2565e7892d60760ff1cdba986d08`, `gate_decision.md` `8687101c108751f6bcd2016930ebeb09790c67e5888730676b95486ead62448e`, `ranked_candidates.jsonl` `dd536f3102f15e830d670dfd74eae3604a8c14079ddf081290b4f7385b3d122e`.

## STEP C — Full suite

```
PYTHONPATH=src ../../.venv-gate0/bin/python -m pytest tests/gate0 -q
```

Result: **776 passed, 0 failed, 0 skipped in 186.90s (0:03:06)**, rc 0 (`full-suite.log`). Confirms the prior reported count.

## STEP D — Negative-provenance mutation matrix (real produced run, copies under `/tmp`)

Baseline on unmutated copied run: JSON-Schema rc 0 **and** semantic `validate_artifact_set` PASS.

| # | Mutation | Layer that rejected | Observed message | Verdict |
|---|---|---|---|---|
| 01 | metadata_floor row gains a real manifest `representation_id` | semantic validator only (schema allows optional field) | `metadata-floor candidate must not declare representation_id` | PASS |
| 02 | delete embedding row `representation_id` | semantic validator | `invalid ranked candidate representation_id` | PASS |
| 03 | embedding row → opaque id resolving to no representation | semantic validator | `unknown representation id` | PASS |
| 04 | embedding row → representation with different `window_id` | semantic validator | `representation window mismatch` | PASS |
| 05 | pointed representation `representation_status=ZERO_VECTOR` | semantic validator | `ranked candidate representation is not SUCCEEDED` | PASS |
| 06 | remove one run_manifest arm | semantic validator | `arm registry must declare exactly the frozen two-arm set` | PASS |
| 07 | both arms `representation_kind=embedding` | semantic validator | `arm registry must declare exactly the frozen two-arm set` | PASS |
| 08 | arm kind unregistered (`model`) | schema **and** validator | schema `run_manifest.json=FAIL`; `unknown arm representation kind` | PASS |
| 09 | ranked row unregistered `arm_id` | semantic validator | `unknown arm id` | PASS |
| 10 | duplicated ranked candidate row (same `candidate_id`) | semantic validator | `duplicate ranked candidate id` | PASS |
| 11 | duplicated representation row (same `representation_id`) | semantic validator | `duplicate representation id` | PASS |
| 12 | representation `sampling_manifest_digest` ≠ manifest payload digest | semantic validator | `representation sampling manifest digest mismatch` | PASS |
| 13 | window_judgment → undeclared arm | semantic validator | `window judgment arm is not declared` | PASS |
| 14 | ranked envelope refs a tombstoned artifact (TOMBSTONED + INVALIDATION/Tombstone ledger events, membership digest) | schema **and** validator | schema `runtime_and_failure_ledger.json=FAIL`; `ranked candidate consumes tombstoned artifact` | PASS |
| 15 | remove `arms` from run_manifest entirely | semantic validator | `arm registry is required when ranked candidates or window judgments exist` | PASS |
| 16 | metadata_floor row `representation_id: null` | schema **and** validator | schema `ranked_candidates.jsonl=FAIL`; `metadata-floor candidate must not declare representation_id` | PASS |
| P1 | unmodified metadata_floor row (no `representation_id`) | — | schema rc0 + semantic PASS | PASS |
| P2 | unmodified embedding row | — | schema rc0 + semantic PASS | PASS |

Summary: **16/16 mutations rejected, 0 bypasses**; layer distribution: JSON-Schema 3/16, semantic validator 16/16 (13 validator-only, 3 both, 0 schema-only). Mutation #01 is the direct regression test for the D8 defect: because the schema now allows `representation_id` **optionally**, only the semantic validator stops a metadata row from fabricating one — the old tautology would have bypassed this. Script `/tmp/d8_mutations.py`, raw log `mutation-matrix.log`, machine JSON `/tmp/d8-mutation-matrix.json`.

## STEP E — Static / structural checks

| Check | Result | Verdict |
|---|---|---|
| (a) old tautology `if rep.get("representation_id") in ranked_ids or reps:` | **absent** from `src/gate0/contracts/validator.py` (grep, witness line) | PASS |
| (b) metadata producer no longer synthesizes representation id | `opaque_id("representation", ...)` occurrences in `src/gate0/execution.py` = **0** (whole `src/` = 0); the only representation-id generator is `src/gate0/arms/semantic.py:75` `"representation_" + sha256(payload)[:32]` in the real embedding representation path (file untouched by candidate). Stronger than the brief's "only real embedding path". | PASS |
| (c) ranked_candidates schema closed | root and payload `additionalProperties: false`; payload required exactly 7: `candidate_id, query_id, arm_id, window_id, score_status, coverage_status, gold_accessed`; forbidden `revision_id, interval_ref, start, end, mapping_ref, origin, time_base, input_artifact_refs` all absent; `representation_id` present but optional | PASS |
| (d) produced run topology | 256 ranked rows (**128 metadata-floor + 128 embedding**) — see finding F1 vs brief's "512"; all `candidate_id` unique; metadata payload keys exactly 9; embedding = 9 + `representation_id`; every embedding `representation_id` resolves to exactly one manifest representation, SUCCEEDED, matching `window_id`; registry exactly 2 arms kinds {metadata_floor, embedding} | PASS (row-count expectation F1 refuted) |
| (e) frozen boundary | thresholds exactly 20/24, 5/24, 3/6; 13 metric ids, all dotted, set exactly equal to frozen set; `src/gate0/evaluation.py` and `config/gate0/default.json` absent from candidate diff (formulas/thresholds unchanged); `gate_decision.md` NOT_RUN and no `PASS`; report rc 20; corpus_kind/media_measurement_origin synthetic-only | PASS |
| (f) registry inventory test not self-referential | `tests/gate0/unit/test_schemas.py::test_registry_required_payload_fields_match_the_closed_schemas` uses `registry.json` only as a pointer to each artifact's schema file, then derives required sets independently from the schema `$defs` payload/record/event/metric (`_schema_payload_required`), special-cases window_sample_manifest (`$defs.sample_target_payload.required`) and hardcodes the gate_decision required set; asserts stored == schema-derived | PASS |
| (g) five targeted new tests re-run | `test_registry_must_declare_exactly_the_frozen_two_arm_set`, `test_ranked_embedding_candidate_representation_must_be_succeeded`, `tests/gate0/unit/test_ranking.py::test_semantic_arm_id_mismatch_is_refused`, `test_complete_semantic_closure_fixture_passes_cross_artifact_validation`, `test_tombstoned_artifact_consumption_via_envelope_refs_fails` → **5 passed in 0.03s** | PASS |

## Frozen-boundary and evidence-boundary statement

- The produced run used a **generated synthetic MP4 corpus only** (`LOCAL_GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`); no real/protected/archive media was read, copied, transcoded or measured.
- No authentic model, weights, processor, vector store or provider was invoked: model identity is `NOT_OBSERVED`/synthetic fixture; static provider/network surface scan PASS; run ledger shows only blocked egress sentinels. External provider/model/network execution is **NOT_OBSERVED**.
- Gate thresholds 20/24, 5/24, 3/6 and the 13 dotted metric ids are unchanged; metric formulas untouched by the candidate diff.
- The report stage exits **20**; `benchmark_status`/`gate_decision`/`stop_reason` are **NOT_RUN**; `gate_decision.md` makes **no Gate-0 PASS claim**.
- The 13/13 schema-payload result and 13-artifact closure are **schema/topology evidence**, not Gate-0 quality evidence and not a Gate-0 PASS. No gate promotion is claimed or implied.

## Deviations, findings and residual risks

| ID | Finding | Classification / impact |
|---|---|---|
| F1 | Verifier brief STEP E(d) expected "512 ranked rows (256 metadata + 256 embedding)"; produced run deterministically yields **256 (128+128)** = 32 EVALUATION queries × 8 ranked candidates/query (4+4 arms). The earlier retained prior evidence at head `11132ffee` (`evidence/task7-generated-media-closure.json`) also reports 256 with identical row counts. | **Brief expectation refuted**; not a candidate defect. The stated 512 check therefore records FAIL-against-brief and PASS-for-determinism/consistency. |
| F2 | `scripts/verify-gate0.py` omits `args.manifest_closure` from the semantic-branch guard (`if args.schemas or args.foreign_keys or args.artifact_count is not None or args.schema_payloads:`), so `--manifest-closure` **alone** silently no-ops rc0 with no check/output; and when combined, `--manifest-closure` executes the same `validate_artifact_set(candidate)` as `--foreign-keys`, i.e. not an independent closure algorithm. | Pre-existing verifier wiring defect (file not in candidate diff). No effect on the candidate's semantic rejection power (all mutations still rejected via `validate_artifact_set`). |
| F3 | `--secrets`/`--redaction` returns rc30 false positive on pre-existing tracked files (`docs/audits/2026-10-08-branch-preservation-recovery-certification.json`, `tests/scripts/test_verify_workspace_source_authorization.py`) matching literal `sk-packet-…` ids. | Pre-existing scan false positive; neither file in candidate diff. Does not affect D8 closure. |
| F4 | `host_sandbox_observation` is `NOT_OBSERVED`; network non-use beyond the in-run sentinels cannot be proven from the artifact set alone. | Residual risk; reported as NOT_OBSERVED, no stronger claim made. |
| F5 | Retained synthetic run lives under the OS temp dir (`/var/folders/...`) and is not repository-durable; the compact evidence copy/logs are durable. | Residual reproducibility risk; noted, not a candidate defect. |

No bypass of the semantic validator was found in 16/16 mutations. No candidate file was modified, no commit/push/stash/checkout/clean was performed; only the authorized verification memo and evidence directory were written, plus `/tmp` scratch.

## Final verdict

**VERIFIED_WITH_FINDINGS** — the frozen candidate's D8 closure claims are independently reproduced: fingerprint exact, generated-media closure with a 10-stage synthetic chain, report rc 20 / NOT_RUN, 13/13 schema payloads, foreign-key and manifest closure valid, full suite 776 passed, five targeted tests pass, and all 16 negative-provenance mutations are correctly rejected with no bypass. The findings F1–F5 are either a refuted verifier-brief expectation (F1) or pre-existing verifier/scan limitations (F2, F3) or unobservable/residual boundaries (F4, F5); none are candidate D8 defects. Strongest supporting evidence: `mutation-matrix.log` (16/16, 0 bypasses), `task7-generated-media-closure.json` (rc 20, 13/13, NOT_RUN), `full-suite.log` (776 passed), and the fingerprint comparison in §STEP A.

## Round-2 re-verification (F1 fix)

- Date: 2026-10-25 (round 2), verifier lane: independent adversarial verifier (`d8-verifier`), shared task `task-8` (round-1 `task-4` evidence under `evidence/d8-verification/` remains immutable and was not altered).
- Candidate fingerprint (round 2, `/tmp/g0-d8-candidate-fingerprint-r2.txt`): HEAD `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2`; branch `implementation/g0-schema-media-closure-20261025`; tracked `git diff` sha256 `3fb6d423e3d8db2c19e773fd0c13d1151cc33cae3a19937cdcaee7d44148a5e6`; full `git status --porcelain` sha256 `33155cab1ea88de3eed602649c012a48dea59772d3afeb5453d2f796de5411cd`. Untracked-file sha256 (as recorded in the fingerprint file): `D8-closure.md` `561a62d3…9e8f3`, `D8-field-inventory.md` `5aa702ed…fe42`, `D8-representation-identity-decision.md` `81db610f…9906`, `D8-verification.md` `ea3eb800…be74`, `D8-independent-review.md` `38efe42a…d849`, `docs/implementation-spec-v1.1.md` `b0ab5458…9077`.
- Fingerprint check: HEAD, branch, diff sha256 and full status sha256 **all matched exactly** at round-2 start; untracked hashes matched. Same 14-file tracked diff as round 1, no unrelated tracked changes (`evaluation.py` and `config/gate0/default.json` remain out of the candidate diff). Post-write filtered state: after removing the authorized round-2 report/evidence paths, the tracked-diff sha256 remained `3fb6d423…` and the filtered status sha256 is `d77eeaefb46e41da94b593b59c5108788b3577011f08dfea7228c66d2071071e` — byte-identical to the round-1 pre-verification candidate status hash (17 entries: 14 modified + 3 untracked candidate docs), so neither verifier round mutated candidate files.
- Environment: worktree above, `PATH=/opt/homebrew/bin:$PATH` (ffprobe 9.0.2), `PYTHONPATH=src ../../.venv-gate0/bin/python` (Python 3.11.9).
- Round-2 candidate delta independently confirmed: (i) `src/gate0/contracts/validator.py:377-379` now requires a `SUCCEEDED` representation only when `row.get("score_status") == "FINITE"` (comment: failed/non-finite/zero vectors remain status rows); (ii) exactly three new tests (`test_schemas.py::test_ranked_status_row_may_join_a_failed_representation`, `::test_finite_ranked_row_still_requires_a_succeeded_representation`, `test_ranking.py::test_failed_vector_status_row_keeps_null_score_rank_and_failed_coverage`); (iii) spec §9.2 footnote and frozen representation vocabulary (`SUCCEEDED|FAILED|ZERO_VECTOR|NON_FINITE`) now match the validator's conditional.

| CHECK | COMMAND / INPUT | EXPECTED | OBSERVED | VERDICT |
|---|---|---|---|---|
| R1 fingerprint | recompute HEAD/branch/`git diff`/`git status` sha256 | equal to r2 fingerprint | exact match, no drift | PASS |
| R2 full suite | `pytest tests/gate0 -q` | impl claims 779 passed | `779 passed in 190.10s (0:03:10)`, RC=0 | PASS |
| R3 generated media | `task7_verify_generated_media.py --evidence-dir …round2 --keep` | rc0, 10 stages, report rc20, 13 artifacts, 13/13 payloads, FK PASS, NOT_RUN | rc0; 10/10 stages SUCCEEDED except report rc20; `artifact_count=13`; `schema_payloads=13/13`; `foreign_keys=PASS`; `manifest_closure=PASS` (combined); NOT_RUN | PASS |
| R4 boundary fields | run_manifest of produced run | synthetic-only, NOT_RUN, no PASS claim | `corpus_kind=generated_synthetic_media_not_experiment_evidence`; `media_measurement_origin=LOCAL_GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`; `run_decision.gate_decision=NOT_RUN`; `gate_decision.md` has no `PASS`; `gate_decision_claims_pass=false` | PASS |
| R5 F1-fix positive control | embedding status row (score/rank null, `score_status=FAILED`, `coverage=FAILED`) joining `representation_status=FAILED` | must be ACCEPTED (schema + semantic) | schema rc0, semantic ACCEPTED — after demoting **all 32** candidate rows citing that shared representation (see N1) | PASS |
| R6 F1-fix negative control | FINITE row joining `representation_status=FAILED` | rejected with unchanged message | `ranked candidate representation is not SUCCEEDED` | PASS |
| R7 mutation matrix | 16 mutations on the real run, both layers | all rejected, no bypass | 16/16 rejected (13 validator-only, 3 schema+validator, 0 schema-only) | PASS |
| R8 focused tests | 5 round-1 tests + 3 new tests | all pass | `8 passed in 0.04s`, RC=0 | PASS |
| R9 static/structural | `/tmp/d8_structural_r2.py` | all pass | 28/28 PASS, RC=0 | PASS |

Generated-media closure (round 2): stages `prepare → inventory → split → label → preflight → extract → embed → rank → evaluate → report`; report rc **20**; `artifact_count=13`; payload schemas **13/13** (`schema_payloads=PASS`); independent CLI `--schemas` `schemas=PASS` rc0, `--schema-payloads` 13/13 rc0, `--foreign-keys` `foreign_keys=PASS` rc0, `--artifact-count 13` `artifact_count=13` rc0, `--manifest-closure --foreign-keys` prints `manifest_closure=PASS` rc0. Retained synthetic run: `/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/g0-task7-verify-4jijg2pp/outputs/run_media_task7_closure` (10 synthetic MP4s under sibling `.../4jijg2pp/inputs/media/`). Row counts are identical to round 1: ranked_candidates 256 (128 metadata-floor + 128 embedding), window_judgments 384, queries 40, gold_events 48, window_sample_manifest 32, policy_decisions 2, discovery_authorizations 4. Evidence files and sha256: `task7-generated-media-closure.json` `38944bd1…cffc`; `task7-stdout.log` `3029233d…8cdf`; `task7-stderr.log` `e3b0c442…b855` (empty); `independent-verifier.log` `0f878b14…1a0f`; `full-suite-round2.log` `ccf5c20b…e532`; `mutation-matrix-round2.log` `91963040…9ee7`; `structural-checks-round2.log` `34e71a2e…0753`; `specific-tests-round2.log` `842e7b5e…28a9`; `secrets-probe-round2.log` `685e915d…67a8`; `SHA256SUMS` lists all files in the directory.

Full suite (round 2): **779 passed, 0 failed, 0 skipped, 190.10s**, RC 0 — independently confirms the `+3` tests over round 1's 776.

### Round-2 negative-provenance matrix

Baseline (unmutated copy of the real run) passes both layers. Mutation layer distribution is unchanged from round 1: JSON-Schema catches 3/16, semantic validator 16/16, 13 validator-only, 3 both, 0 schema-only. Message texts behave identically to round 1.

| # | Mutation | Layer that rejected | Observed message | Verdict |
|---|---|---|---|---|
| M01 | metadata_floor row + real representation_id | semantic validator | `metadata-floor candidate must not declare representation_id` | PASS |
| M02 | delete embedding row representation_id | semantic validator | `invalid ranked candidate representation_id` | PASS |
| M03 | embedding representation_id = unresolvable opaque id | semantic validator | `unknown representation id` | PASS |
| M04 | embedding row points at different-window representation | semantic validator | `representation window mismatch` | PASS |
| M05 | pointed representation status = ZERO_VECTOR | semantic validator | `ranked candidate representation is not SUCCEEDED` | PASS |
| M06 | remove one arm | semantic validator | `arm registry must declare exactly the frozen two-arm set` | PASS |
| M07 | both arms = embedding | semantic validator | `arm registry must declare exactly the frozen two-arm set` | PASS |
| M08 | arm kind = unregistered `model` | schema + validator | schema `run_manifest.json=FAIL`; `unknown arm representation kind` | PASS |
| M09 | ranked arm_id = unregistered | semantic validator | `unknown arm id` | PASS |
| M10 | duplicate ranked candidate_id | semantic validator | `duplicate ranked candidate id` | PASS |
| M11 | duplicate representation_id | semantic validator | `duplicate representation id` | PASS |
| M12 | representation sampling digest mismatch | semantic validator | `representation sampling manifest digest mismatch` | PASS |
| M13 | window_judgment arm undeclared | semantic validator | `window judgment arm is not declared` | PASS |
| M14 | ranked envelope consumes tombstoned artifact | schema + validator | schema `runtime_and_failure_ledger.json=FAIL`; `ranked candidate consumes tombstoned artifact` | PASS |
| M15 | remove `arms` entirely | semantic validator | `arm registry is required when ranked candidates or window judgments exist` | PASS |
| M16 | metadata_floor `representation_id: null` | schema + validator | schema `ranked_candidates.jsonl=FAIL`; `metadata-floor candidate must not declare representation_id` | PASS |
| P1 | unmodified metadata_floor row | — | schema rc0 + semantic PASS | PASS |
| P2 | unmodified embedding row | — | schema rc0 + semantic PASS | PASS |
| P3 | status row (score/rank null, FAILED/FAILED) + FAILED representation | — | schema rc0 + semantic **ACCEPTED** | PASS |
| P4 | FINITE row + FAILED representation | semantic validator | `ranked candidate representation is not SUCCEEDED` (unchanged text) | PASS |

**N1 (new observation, not a defect):** in the real produced run each representation is cited by **32** candidate rows, so a representation can only be `FAILED` consistently when every citing row is demoted to a status row. A naive single-row P3 mutation (one row FAILED, representation FAILED, siblings still FINITE) is correctly rejected with `ranked candidate representation is not SUCCEEDED` — the conditional is per candidate, exactly as spec §9.2 states. The corrected P3 (all 32 citing rows demoted) is ACCEPTED; the minimal single-row scenario is already covered by `test_ranked_status_row_may_join_a_failed_representation` on a one-row fixture.

### Round-2 static / structural checks (28/28 PASS)

Spec/validator consistency: spec §9.2 includes `representation_status` vocabulary `SUCCEEDED, FAILED, ZERO_VECTOR, NON_FINITE` and states "representation_status MUST be SUCCEEDED when the candidate's score_status is FINITE, while non-FINITE status rows may reference a non-SUCCEEDED representation", plus "representation_id is required if and only if the candidate's arm has representation_kind `embedding`, and is prohibited for `metadata_floor`". Validator implements exactly that per-candidate conditional and the embedding/metadata split. The old tautology `if rep.get("representation_id") in ranked_ids or reps:` remains absent; `opaque_id("representation"` remains absent from all of `src/` (only `src/gate0/arms/semantic.py:75` builds real representation ids); metadata rows carry no representation/coordinate props; ranked payload remains closed with exactly the frozen 7 required fields and no rejected properties; thresholds remain 20/24, 5/24, 3/6; the 13 dotted metric ids match the frozen set; every representation ties to the `window_sample_manifest.jsonl` envelope payload digest; registry test remains schema-derived (not self-referential); `evaluation.py`/`config/gate0/default.json` untouched. Raw log: `structural-checks-round2.log`.

### Round-1 findings F1–F5 status

| ID | Round-1 finding | Round-2 status |
|---|---|---|
| F1 | brief's "512 ranked rows" expectation refuted; real deterministic output 256 (128+128) | **unchanged** — round-2 run also yields 256 with identical row counts |
| F2 | `--manifest-closure` alone silently no-ops rc0; combined path reuses `validate_artifact_set` | **unchanged** — `--manifest-closure` alone rc0 with no output; combined prints `manifest_closure=PASS` |
| F3 | `--secrets` rc30 false positive on pre-existing tracked `sk-packet-…` ids | **unchanged / reproduced** — `VERIFY_INVALID: tracked secret pattern found`, RC 30 (`secrets-probe-round2.log`); files not in candidate diff |
| F4 | network non-use beyond in-run sentinels NOT_OBSERVED | **unchanged** — still NOT_OBSERVED; no stronger claim made |
| F5 | retained synthetic run only in OS temp | **unchanged** — new retained run also under `/var/folders/...`; evidence copies durable under `evidence/d8-verification-round2/` |

### Round-2 verdict

**VERIFIED_WITH_FINDINGS** — the round-2 candidate's F1 fix (FINITE-only `SUCCEEDED` gate) is independently confirmed by P3/P4 and by the validator/spec/test consistency checks; the full suite is 779 passed; the generated-media closure again shows rc 20 / NOT_RUN / 13 artifacts / 13/13 payloads / FK+manifest closure on a synthetic-only corpus; all 16 negative-provenance mutations are still rejected with no bypass. The remaining findings are the round-1 pre-existing/observational items F1–F5 above (refuted brief expectation, verifier/scan wiring limits) plus the N1 shared-representation nuance; none are defects in the round-2 candidate. No commit/push/stash/checkout/clean was performed; only `D8-verification.md` and `evidence/d8-verification-round2/` were written, with all scratch under `/tmp`.
