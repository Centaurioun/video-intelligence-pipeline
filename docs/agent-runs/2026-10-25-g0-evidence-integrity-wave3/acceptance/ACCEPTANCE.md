# Gate-0 wave-3 acceptance — F2/F3/F4 evidence integrity

- Goal: `VIP-20261025-G0-WAVE3-EVIDENCE-INTEGRITY` / `GATE0-F2-F3-F4-CLOSURE`
- Integration branch: `implementation/g0-evidence-integrity-wave3-20261025`
- Base: `5439bfcc0624d3cb0ceba81bd54e923f0fe95075` (origin/main at start, expected checkpoint)
- Candidate evaluated here: `02b1c705c` (F4 + F2/F3 cherry-picks, before this evidence commit)
- Python: 3.11.9 venv `.venv-gate0`; pytest 8.3.3; jsonschema 4.26.0; ffprobe 9.0.2
- Lead acceptance only. This is **not** a Gate-0 PASS claim; the generated-media
  experiment remains `benchmark_status=NOT_RUN`, `gate_decision=NOT_RUN`,
  experiment evidence `NOT_OBSERVED`.

## 1. Lane provenance

| lane | head | commits | disposition |
|---|---|---|---|
| lane-f4 (`lane/g0-f4-verifier-dispatch`) | `b9653dae3` | `f6a0ffc7c` RED, `7067205e2` fix, `bed49c1a1` docs | ACCEPTED, cherry-picked |
| lane-f2f3 (`lane/g0-f2f3-window-arm-integrity`) | `cee52d8f3` | `f2c852f3e` RED, `aac8143b0` F2, `1811e5c18` F3, `02b1c705c` docs | ACCEPTED, cherry-picked |
| independent review | (memo commit in branch) | — | see `../review/` |

Both lanes were verified by the Lead before cherry-pick: clean worktree, only
authorized paths, base `5439bfcc0`.

## 2. Test counts (all green, zero skips)

| suite | result | log |
|---|---|---|
| Baseline at `5439bfcc0` | 779 passed, 242.08s | (job bash-55db69f1b01b48ce) |
| lane-f4 full `tests/gate0` | 795 passed, 226.78s | `../lane-f4/full-suite.log` |
| lane-f2f3 full `tests/gate0` | 790 passed, 191.31s | `../lane-f2f3/full-suite.log` |
| **integrated full `tests/gate0`** | **806 passed, 0 failed, 0 skipped** (204.25s at `02b1c705c`; 186.09s at review-addressed HEAD) | `full-suite-integrated.log`, `full-suite-final.log` |
| focused F2/F3/F4 suites | 104 passed, 4.42s | `focused-suites.log` |

806 = 779 baseline + 16 F4 dispatch tests + 11 F2/F3 tests.

## 3. Generated-MP4 ten-stage pipeline (real local media, not experiment evidence)

Command:
`python docs/agent-runs/2026-10-25-g0-schema-closure/task7_verify_generated_media.py --evidence-dir <here>/generated-media --keep`

- `verification_ok: true`, `failures: []`, `worktree_status_clean: true`
- stages: prepare, inventory, split, label, preflight, extract, embed, rank,
  evaluate → rc 0; report → rc 20 (expected)
- report stdout: `"gate_decision": "NOT_RUN", "status": "NOT_RUN"`
- `artifact_count=13`; `schema_payloads` 13/13 PASS; `foreign_keys=PASS`
- run_decision: `benchmark_status=NOT_RUN`, `gate_decision=NOT_RUN`,
  `stop_reason_detail=GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`
- evidence boundary: experiment_result `NOT_OBSERVED`; embedding/ground_truth
  `SYNTHETIC_FIXTURE`; media_sampling `MEASURED`
- thresholds unchanged: `20/24`, `5/24`, `3/6`
- 13 frozen metric identities recorded in evidence JSON
- query protocol: 24 EVALUATION-POSITIVE / 8 EVALUATION-ABSENT,
  4 families × 10 queries each (24/8 frozen protocol intact)
- `gate_decision.md` does not claim PASS

### PTS / timebase evidence (kept run `run_media_task7_closure`)

Sample-target rows carry source-native rational time:
`raw_pts={"ticks":6656,"time_base_num":1,"time_base_den":12800}`,
`normalized_pts={"numerator":13,"denominator":25}`,
`target_offset={"numerator":1,"denominator":2}`, `pts_status=VALID`,
`mapping_ref`, `decoder_ordinal`, `presentation_order`, `source_frame_identity`
present. `run_manifest.windows[*].time_base={"numerator":1,"denominator":12800}`.
No float/denormalized timestamps introduced by this change.

## 4. Stand-alone verifier matrix (real generated candidate + synthetic fixture)

Real candidate root: `/var/folders/.../g0-task7-verify-1drpuil5/outputs/run_media_task7_closure`
(log `verifier-real-generated-media.log`):

| invocation | result |
|---|---|
| `--manifest-closure` | `manifest_closure=PASS`, rc 0 (previously silent rc 0 with no validation) |
| `--artifact-count 13` | `artifact_count=13`, rc 0 |
| `--foreign-keys` | `foreign_keys=PASS`, rc 0 |
| `--schema-payloads` | 13 × `PASS` + `schema_payloads=PASS`, rc 0 |
| `--manifest-closure` (no `--candidate-root`) | rc 30 `T01_INVALID: --candidate-root is required for manifest closure validation` |

Layer separation kept explicit: `--schema-payloads` is JSON-Schema-only (never
semantic FK); `--foreign-keys` is `validate_artifact_set` (semantic FK);
`--manifest-closure` is envelope/owner/reference closure only.

## 5. Lead negative mutations — 17/17 as expected (`run_negative_mutations.py`)

| case | expected | observed |
|---|---|---|
| positive control fixture | ACCEPT | ACCEPTED |
| F2 ranked `window_id` unknown | REJECT | `ranked candidate window_id does not resolve to window_sample_manifest` |
| F2 judgment `window_id` unknown | REJECT | `window judgment window_id does not resolve…` |
| F2 referenced window sampling evidence removed | REJECT | `ranked candidate window_id does not resolve…` |
| F2 valid FAILED/MISSING sampling state | ACCEPT | ACCEPTED |
| F2 valid OMITTED/NO_COVERAGE sampling state | ACCEPT | ACCEPTED |
| F3 declared embedding arm rows absent | REJECT | `ranked candidates must include every declared arm; missing: offline-development-arm` |
| F3 declared metadata arm rows absent | REJECT | `… missing: metadata-floor` |
| F3 pre-ranking (no ranked rows) exemption | ACCEPT | ACCEPTED |
| F3 ZERO_VECTOR status row counts, accepted | ACCEPT | ACCEPTED |
| F4 stand-alone closure on fixture | PASS | `manifest_closure=PASS`, rc0 |
| F4 closure without candidate root | nonzero | rc30 |
| F4 foreign-keys still semantic | PASS | `foreign_keys=PASS` |
| F4 closure unknown producer attempt | nonzero | rc30 `unresolved artifact producer attempt` |
| F4 closure duplicate artifact id | nonzero | rc30 `duplicate artifact envelope id` |
| F4 closure malformed payload digest | nonzero | rc30 `invalid envelope payload digest` |
| F4 closure unknown producer attempt (in-process) | REJECT | ContractError raised |

## 6. Corrections / limits

- lane-f2f3 determination claims the producer emits `coverage_status="SUCCEEDED"`
  which is absent from the frozen schema enum. That is a misread:
  `src/gate0/temporal.py:65` maps `{"SUCCEEDED": "SELECTED"}` and `:95` applies it
  in `to_dict()`, so the on-wire value is `SELECTED` (in enum). No producer/schema
  mismatch exists; no code change needed.
- Fixture `tests/gate0/fixtures/semantic-closure/` is semantically closed but its
  payloads are synthetic-minimal, so `--schema-payloads` legitimately FAILs on it
  (pre-existing). It is used only for semantic/FK/closure probes; 13/13 payload
  PASS evidence comes from the real generated candidate.
- three focused decision requests remain open (see
  `../lane-f2f3/determination.md` §5): DR-F2-c revision↔window rule,
  DR-F2-d FINITE⇒decoded-sample rule, DR-F3-judgments judgment per-kind minimum.
  These are not needed for the implemented F2/F3 claims and were not invented.

## 7. Independent adversarial review (shared task-3)

- Reviewer: `review-g0-wave3`, memo commit `f287f115b`, merged here as `5880a1748`.
- Verdict: **ACCEPT_WITH_FINDINGS, 0 blocking** (`../review/g0-wave3-independent-review.md`).
- Independently reproduced BASE (`5439bfcc0`) false greens: bare `--manifest-closure`
  rc 0 silent; fixture accepted with unknown ranked/judgment window, unknown revision,
  one-arm-only ranked rows. Confirms test efficacy of the new RED tests.
- Independently re-ran: focused 6 files = 88 passed; full `tests/gate0` = 806 passed
  (two runs, 185.40s / 209.80s); real deterministic synthetic run gives 13/13
  schema-payload PASS and `manifest_closure=PASS`.
- Findings and Lead dispositions:
  1. LOW doc error in `lane-f2f3/determination.md` (false producer/schema-mismatch
     claim) → retracted in place with an explicit erratum; code unaffected.
  2. LOW orphan representation `window_id` is not FK-checked (only ranked/judgment
     windows are; out of D8 F2 stated scope) → accepted as remaining residual, no
     contract rule invented.
  3. INFO pre-existing: neither closure layer rehashes artifact bytes against the
     declared `payload_digest`; BASE behaves identically → out of scope, recorded.
  4. INFO test gap: `test_verifier_semantic_closure.py` did not assert
     `manifest_closure=PASS` → assertion added (test-strengthening commit).
  5. INFO brief oracle error: the synthetic fixture is deliberately non-schema-valid,
     so 13/13 `--schema-payloads` evidence must come from the real generated run
     (as in §3/§4 here) — already documented in §6.

## 8. GitHub synthetic CI applicability (local pre-run)

`.github/workflows/python-synthetic-smoke.yml` runs on every PR to `main`
(Python 3.11 and 3.14). Its exact pytest selection was run locally at this HEAD:

`PYTHONPATH=src:experiments:scripts pytest -q tests/gate0/unit/test_canonical_json.py
tests/gate1/compat/test_three_arm_compat.py tests/gate2/unit/test_faults.py
tests/gate3/test_fvs_synthetic.py tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py
tests/scripts/test_preflight_remaining_work_launch.py` → **78 passed** (15.06s),
log `ci-synthetic-smoke-local.log`. Remote CI status is observed on the PR.
