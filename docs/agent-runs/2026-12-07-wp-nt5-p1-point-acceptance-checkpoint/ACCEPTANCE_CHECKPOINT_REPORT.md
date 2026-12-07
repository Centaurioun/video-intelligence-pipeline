# Task 087A — POINT Acceptance Checkpoint Report

**Task:** `VIP07-WP-NT5-P1-POINT-ACCEPTANCE-CHECKPOINT-087A`  
**Ruling:** Principal Architect Ruling 087 (`TEST_ONLY_ACCEPTANCE_CHECKPOINT`)  
**Baseline Anchor:** `5a481e4837a82ab775f8407fe7e2c760fa5d3e68`  
**Python Environment:** `/Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python` (`PYTHONPATH=src:experiments`)  

## 1. Literal Commands & Exit Codes

1. Collection manifest:
   ```bash
   PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/integration/test_reference_consumption_integration.py --collect-only -q > docs/agent-runs/2026-12-07-wp-nt5-p1-point-acceptance-checkpoint/new_acceptance_collection_manifest.txt
   ```
   Exit code: `0` (28 collected items: 11 baseline + 17 new Task 087A nodes).

2. Acceptance test execution:
   ```bash
   PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/integration/test_reference_consumption_integration.py -v --tb=short > docs/agent-runs/2026-12-07-wp-nt5-p1-point-acceptance-checkpoint/acceptance_execution_output.txt 2>&1
   ```
   Exit code: `1` (26 passed, 2 failed — both intended `BEHAVIOR_RED` reproductions).

3. Production diff verification:
   ```bash
   git diff --stat -- src/ experiments/ > docs/agent-runs/2026-12-07-wp-nt5-p1-point-acceptance-checkpoint/production_diff_check.txt
   ```
   Exit code: `0` (`0` bytes; zero production source changes).

## 2. Requirement-to-Test Acceptance Matrix & Per-Node Classification

| Requirement | Test Node | Classification | Observed Outcome / Failure Reason | Media Reads | Encoder Calls |
|---|---|---|---|---|---|
| AC87-01 (Unsupported policy) | `test_ac87_01_unsupported_self_consistent_generation_policy_refused_before_io` | `BEHAVIOR_RED` | `Failed: DID NOT RAISE <class 'ValueError'>` — `prepare_and_consume_reference_query` does not validate supported `sampling_policy_id` | `0` (expected) | `0` (expected) |
| AC87-01 (Schema-v2 non-default) | `test_ac87_01_valid_schema_v2_non_default_sampling_accepted` | `BASELINE_GREEN` | Passed; schema v2 (`provenance_contract_version=1`, `sampling_interval_seconds=2.0`) accepted | `1` | `1` |
| AC87-02 (1. Non-callable encoder) | `test_ac87_02_independent_runtime_and_target_refusals[non_callable_image_encoder-...]` | `BEHAVIOR_RED` | `TypeError: 'str' object is not callable` raised *after* `admit_reference_image` instead of pre-admission refusal | `1` (actual) / `0` (expected) | `0` |
| AC87-02 (2. Wrong runtime ID) | `test_ac87_02_independent_runtime_and_target_refusals[wrong_runtime_implementation_id-...]` | `BASELINE_GREEN` | Refused with `REFERENCE_RUNTIME_IDENTITY_MISMATCH` before I/O | `0` | `0` |
| AC87-02 (3. Wrong profile FP) | `test_ac87_02_independent_runtime_and_target_refusals[wrong_profile_fingerprint-...]` | `BASELINE_GREEN` | Refused with `REFERENCE_PROFILE_FINGERPRINT_MISMATCH` before I/O | `0` | `0` |
| AC87-02 (4. Invalid GenerationSpec) | `test_ac87_02_independent_runtime_and_target_refusals[invalid_generation_spec_type-...]` | `BASELINE_GREEN` | Refused with `POINT_GENERATION_SPEC_REQUIRED` before I/O | `0` | `0` |
| AC87-02 (5. Mutated space ID) | `test_ac87_02_independent_runtime_and_target_refusals[mutated_stored_space_id-...]` | `BASELINE_GREEN` | Refused with `REFERENCE_GENERATION_SPACE_MISMATCH` before I/O | `0` | `0` |
| AC87-02 (6. Mutated gen ID) | `test_ac87_02_independent_runtime_and_target_refusals[mutated_stored_generation_id-...]` | `BASELINE_GREEN` | Refused with `REFERENCE_GENERATION_ID_MISMATCH` before I/O | `0` | `0` |
| AC87-02 (7. Wrong expected gen) | `test_ac87_02_independent_runtime_and_target_refusals[wrong_expected_generation-...]` | `BASELINE_GREEN` | Refused with `REFERENCE_GENERATION_ID_MISMATCH` before I/O | `0` | `0` |
| AC87-02 (8. Stale registry) | `test_ac87_02_independent_runtime_and_target_refusals[stale_registry_commitment_after_mutation-...]` | `BASELINE_GREEN` | Refused with `REFERENCE_REGISTRY_DIGEST_MISMATCH` | `1` | `0` |
| AC87-03 (Exact RGB pixels) | `test_ac87_03_encoder_receives_exact_rgb_fixture_pixels` | `BASELINE_GREEN` | `encoder_invocations=1`, `batch=1`, `RGB`, `8x8`, exact pixel bytes matched | `1` | `1` |
| AC87-03 (Post-admission mutation) | `test_ac87_03_post_admission_file_mutation_preserves_admitted_rgb_pixels` | `BASELINE_GREEN` | `encoder_invocations=1`, `RGB`, originally admitted pixels preserved | `1` | `1` |
| AC87-04 (5 malformed outputs) | `test_ac87_04_malformed_encoder_output_rejected[...]` (5 nodes) | `BASELINE_GREEN` | All 5 (`wrong_row_count`, `wrong_dim`, `wrong_dtype`, `nonfinite`, `unnormalized`) rejected with `encoder_invocations=1` | `1` | `1` |

## 3. Six-Cycle Iterative Refinement Record

1. **Evidence & Baseline Reconstruction:** Verified worktree `vip07_shared_product_retrieval_recovery_20261206` at `5a481e4837a82ab775f8407fe7e2c760fa5d3e68`, tree `6f5ce65fb285246ab454f0f09edcec20d64f8a2c`, Python 3.14.9, and 11/11 baseline integration tests passing.
2. **Root-Cause & Assumption Analysis:** Inspected `prepare_and_consume_reference_query` (`src/vip_fvs/reference_admission.py`) and `model_space.py`; confirmed `sampling_policy_id` is not validated against `SAMPLING_POLICY_ID` and `runtime.image_encoder` only checks `is None` rather than `callable(...)`.
3. **Contract & Dependency Reconciliation:** Reconciled `RegisteredReferenceEntry` fields and `REFERENCE_REGISTRY_DIGEST_MISMATCH` error code against `reference_admission.py`.
4. **Acceptance-Test Design:** Built `_make_point_acceptance_fixture` with independent `media_reads` and `encoder_invocations` counters, RGB pixel byte capture, and 17 test nodes covering `AC87-01` through `AC87-04`.
5. **Adversarial Review of Fixtures & Oracles:** Caught and fixed 3 fixture-level issues (`allowed_root_id`, `media_sha256`, `REFERENCE_REGISTRY_SNAPSHOT_MISMATCH`) so no `PREREQUISITE_RED` remained.
6. **Final Scope & Evidence Verification:** Verified `git diff --stat -- src/ experiments/` is empty (0 production changes), `VIDEO_WINDOW` and `P6` are untouched, and 26 `BASELINE_GREEN` + 2 `BEHAVIOR_RED` nodes are accurately classified.

## 4. Remaining Limitations

- `AC87-01` unsupported policy refusal and `AC87-02` non-callable image encoder refusal remain `BEHAVIOR_RED` pending Task 087B authorization.
- `VIDEO_WINDOW` qualification, `P6` integration qualification, `P2`–`P5`, `P7` (BLOCKED), and `W06` (OPEN) remain outside Task 087A scope.
