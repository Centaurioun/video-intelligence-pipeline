# VIP-07 WP-NT5-P1 — Coherent Consumption Executable Implementation Plan

**Task:** `VIP07-WP-NT5-P1-COHERENT-CONSUMPTION-EXECUTABLE-PLAN-082`  
**Governing Ruling:** Principal Architect Ruling 082 (`NT5-P1_EXECUTABLE_IMPLEMENTATION_PLANNING_ONLY`)  
**Architecture Review:** `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p1-coherent-consumption-architecture-review.md`  
**Branch:** `antigravity/vip07-shared-product-retrieval-recovery-20261206`  
**Base Commit:** `3383b22d1d2b36bb2f25fbd48010db7f8d1de6cb` (tree `268149d3f39903d1a13aa3bce6f382af9859ba95`)  
**Scope:** Documentation-only executable planning (`0` production/test source changes, `0` model loads, `0` test runs).

---

## 1. Approved Architecture & Binding A82 Amendments
- **Consumption Architecture (Approved Alternative A):** Single server-owned preparation-to-consumption operation composing `reference_admission.py` with checked-runtime consumption.
- **Retrieval Architecture (Preserved Alternative B):** `IMAGE_REFERENCE -> POINT`, `VIDEO_REFERENCE -> VIDEO_WINDOW`, pure dense retrieval first, optional compatible fusion later.
- **Binding Amendments:**
  - `A82-01`: Composed operation with representation-specific internal routes (`_prepare_and_encode_point`, `_prepare_and_encode_video_window`).
  - `A82-02`: Canonical identity reconciliation (ordinary versioned `runtime_implementation_id` such as `"vip07-real-eg2-runtime-v1"` without SHA-256 coercion; distinct `profile_fingerprint`, `semantic_space_id`, `video_space_id`, `generation_id`, `revision_id`, `registry_snapshot_sha256`).
  - `A82-03`: Exact admitted-content consumption (immutable compressed image bytes -> bounded decoded input + revalidated decoded digest; `OrderedVideoFrame` + `OrderedVideoWindow` + `ProcessorReceipt`; no reopening original media path after admission).
  - `A82-04`: Target compatibility & P2/P3 boundary (identity-compatible encoder preparation only; P2/P3 remain inactive).
  - `A82-05`: Detached validator reconciliation (deprecate/narrow `validate_reference_consumption` so it cannot act as an alternative execution authority).

---

## 2. Exact File Ownership & Dependency Graph
- **Production:**
  - `src/vip_fvs/reference_admission.py` (add `TrustedServerStartupContext`, `PreparedReferenceEmbeddingResult`, `prepare_and_consume_reference_query`, `_prepare_and_encode_point`, `_prepare_and_encode_video_window`)
  - `src/vip_fvs/query_modality.py` (narrow/deprecate `validate_reference_consumption` so it cannot authorize encoder consumption)
- **Tests:**
  - `tests/vip_fvs/unit/test_query_modality.py`
  - `tests/vip_fvs/unit/test_reference_admission.py`
  - `tests/vip_fvs/integration/test_reference_consumption_integration.py` (new)
- **Read-Only:** `local_semantic.py`, `eg2_runtime.py`, `eg2_model_loader.py`, `semantic_index.py`, `video_retrieval.py`, `video_serving.py`, `visual_rag_contracts.py`, `test_eg2_runtime.py`, `test_local_semantic.py`, `test_visual_rag_contracts.py`, `test_visual_rag_evidence.py`, and all P6 files.

---

## 3. Exact Final Input, Output & Startup-Context Interfaces
```python
@dataclass(frozen=True)
class TrustedServerStartupContext:
    operational_domain: Literal["SYNTHETIC_ONLY"]
    expected_registry_snapshot_sha256: str
    runtime_implementation_id: str
    profile_fingerprint: str
    semantic_space_id: str | None  # required for IMAGE_REFERENCE -> POINT
    video_space_id: str | None     # required for VIDEO_REFERENCE -> VIDEO_WINDOW
    target_generation_id: str | None
    target_revision_id: str | None

@dataclass(frozen=True)
class PreparedReferenceEmbeddingResult:
    reference_id: str
    modality: QueryModality
    target_representation: Literal["POINT", "VIDEO_WINDOW"]
    runtime_implementation_id: str
    profile_fingerprint: str
    space_id: str
    embedding: tuple[float, ...]
    embedding_dim: int
    processor_receipt: ProcessorReceipt | None
    is_synthetic_double: bool

def prepare_and_consume_reference_query(
    request: ActivatedReferenceQuery,
    *,
    registry: ServerReferenceRegistry,
    startup_context: TrustedServerStartupContext,
    runtime: CheckedSyntheticEG2Runtime | CheckedLocalSemanticRuntime,
) -> PreparedReferenceEmbeddingResult: ...
```

---

## 4. Canonical Identity Crosswalk
- `runtime_implementation_id`: `"vip07-real-eg2-runtime-v1"` or checked synthetic/double ID (never forced to SHA-256).
- `profile_fingerprint`: SHA-256 of `RealEG2Profile` / `SyntheticEG2Profile`.
- `semantic_space_id` (`POINT`) vs `video_space_id` (`VIDEO_WINDOW`): distinct SHA-256 space IDs.
- `generation_id` / `revision_id`: target index generation / admitted video revision.
- `expected_registry_snapshot_sha256`: server-owned registry commitment verified inside `reference_admission.py`.

---

## 5. Executable TDD Steps
1. **RED:** Write failing tests in `tests/vip_fvs/integration/test_reference_consumption_integration.py` covering `AC-A` through `AC-F` (including encoder call-count instrumentation).
2. **GREEN (Step 1):** Implement `TrustedServerStartupContext`, `PreparedReferenceEmbeddingResult`, `_prepare_and_encode_point`, `_prepare_and_encode_video_window`, and `prepare_and_consume_reference_query` in `src/vip_fvs/reference_admission.py`.
3. **GREEN (Step 2):** Narrow `validate_reference_consumption` in `src/vip_fvs/query_modality.py` to raise `RuntimeError("DETACHED_CONSUMPTION_DEPRECATED")` or delegate/refuse `SimpleNamespace`.
4. **VERIFY:** Run focused unit + integration + full runtime regression (`test_eg2_runtime.py`, `test_local_semantic.py`, `test_visual_rag_contracts.py`, `test_visual_rag_evidence.py`, and P6 compatibility check).

---

## 6. Requirement-Level Acceptance Inventory (`AC-A..AC-F`)
| Group | Req ID | Entry Point | Negative / Positive Fixture | Expected Outcome | Encoder Calls | Test Node |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AC-A` | `P1-AC-A1` | `prepare_and_consume_reference_query` | Registered image -> `POINT` | `PreparedReferenceEmbeddingResult` (`POINT`) | `1` (`POINT`), `0` (`VIDEO`) | `test_image_reference_reaches_point_encoder_once` |
| `AC-A` | `P1-AC-A2` | `prepare_and_consume_reference_query` | Registered video -> `VIDEO_WINDOW` | `PreparedReferenceEmbeddingResult` (`VIDEO_WINDOW`) | `1` (`VIDEO`), `0` (`POINT`) | `test_video_reference_reaches_video_encoder_once` |
| `AC-B` | `P1-AC-B1` | `prepare_and_consume_reference_query` | Wrong `expected_registry_snapshot_sha256` | `ValueError` | `0` | `test_wrong_registry_commitment_refused` |
| `AC-B` | `P1-AC-B2` | `prepare_and_consume_reference_query` | Disabled/wrong modality or `SimpleNamespace` | `ValueError` / `TypeError` | `0` | `test_disabled_modality_and_forged_object_refused` |
| `AC-C` | `P1-AC-C1` | `prepare_and_consume_reference_query` | Wrong runtime/profile/space/generation | `ValueError` | `0` | `test_incompatible_runtime_profile_space_refused` |
| `AC-D` | `P1-AC-D1` | `prepare_and_consume_reference_query` | File mutated before admission | `ValueError` | `0` | `test_file_mutated_before_admission_refused` |
| `AC-D` | `P1-AC-D2` | `prepare_and_consume_reference_query` | File mutated after admission | Uses admitted immutable payload | `1` | `test_file_mutated_after_admission_uses_admitted_payload` |
| `AC-E` | `P1-AC-E1` | `prepare_and_consume_reference_query` | Malformed embedding / receipt | `ValueError` | `1` | `test_malformed_encoder_output_or_receipt_rejected` |
| `AC-F` | `P1-AC-F1` | `test_query_modality.py` | Public request / text retrieval | Unchanged | `0` | `test_public_reference_and_text_retrieval_unchanged` |

---

## 7. Model-Free Fixture Authority & Input-Consumption Design
- Use controlled synthetic `ServerReferenceRegistry` with frozen `expected_registry_snapshot_sha256`.
- Image bytes decoded in-memory and revalidated against admitted decoded-image digest; original path never reopened after admission.
- Video frames use canonical `OrderedVideoFrame` and `OrderedVideoWindow` with `ProcessorReceipt` validation.

---

## 8. Exact Future Verification Commands
```bash
PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest \
  tests/vip_fvs/unit/test_query_modality.py \
  tests/vip_fvs/unit/test_reference_admission.py \
  tests/vip_fvs/integration/test_reference_consumption_integration.py \
  tests/vip_fvs/unit/test_visual_rag_contracts.py \
  tests/vip_fvs/unit/test_visual_rag_evidence.py \
  tests/vip_fvs/unit/test_eg2_runtime.py \
  tests/vip_fvs/unit/test_local_semantic.py \
  -v
```
*(Plus P6 compatibility check over `test_eval_contracts.py`, `test_eval_partitions.py`, `test_eval_metrics.py`, `test_eval_p6_contract_integration.py`, preserving the 194-test P6 baseline without claiming P6 is fully qualified.)*

---

## 9. Implementation Stop Conditions
- Any attempt to load real EG2 model weights, access real archive media, or import `P2`/`P3` ranking into `P1` -> **STOP**.
- Any attempt to keep `validate_reference_consumption` as an unverified `SimpleNamespace` bypass -> **STOP**.

---

## 10. P2/P3 Future Integration Handoff
- `P2` (`POINT`) and `P3` (`VIDEO_WINDOW`) will consume `PreparedReferenceEmbeddingResult` only after verifying `target_representation`, `space_id`, and `generation_id`/`revision_id` against their attested local index.

---

## 11. Rejected Alternatives & Reconsideration Triggers
- Rejected Alternative B (typed receipt) and Alternative C (stateful service); reconsider Alternative B only if cross-process async admission is introduced.

---

## 12. Remaining Uncertainties & Non-Claims
- `W06` remains `OPEN`; `F73-03` (42 historical `test_eg2_runtime.py` nodes) remains `NOT_OBSERVED` for Task 072; synthetic qualification does not claim real model-forward evidence.


---

## Binding Ruling 083 Amendments (`A83-01..A83-06`)
- **`A83-01`:** `runtime: CheckedRealEG2Runtime | CheckedSyntheticEG2Runtime`. `POINT` uses `CheckedRealEG2Runtime` (via `resolve_real_eg2_runtime()` with explicit non-qualifying test-double `embed_images()`); `VIDEO_WINDOW` uses `CheckedSyntheticEG2Runtime` (`encode_video_windows()`). Controlled-real runtime execution is refused.
- **`A83-02`:** `TrustedServerStartupContext` enforces `operational_domain="SYNTHETIC_ONLY"`, `allow_image_reference: bool = False`, `allow_video_reference: bool = False`, `expected_registry_snapshot_sha256`, `expected_runtime_implementation_id`, `expected_profile_fingerprint`, `expected_space_id`, `expected_generation_id`, and `expected_video_revision_id`.
- **`A83-03`:** `PreparedReferenceEmbeddingResult` retains `reference_id`, `modality`, `target_representation`, `expected_registry_snapshot_sha256`, `reference_media_sha256`, `source_revision_id`, `decoded_content_sha256` / `ordered_frame_digests`, `runtime_implementation_id`, `profile_fingerprint`, `space_id`, `generation_id`, `video_revision_id`, `video_manifest_sha256`, `embedding`, `embedding_dim`, `processor_receipt`, and `is_synthetic_double=True`.
- **`A83-04`:** Reconcile `POINT` via `semantic_space_for_real_eg2_profile()` / `semantic_space_id()` and `GenerationSpec` / `generation_id_for()`, and `VIDEO_WINDOW` via `VideoBuildSpec` / `build_video_identity()`.
- **`A83-05`:** Retire detached `validate_reference_consumption()` (fail-closed `RuntimeError("DETACHED_CONSUMPTION_AUTHORITY_RETIRED")`) and replace `SimpleNamespace` positive tests in `test_query_modality.py`.
- **`A83-06`:** Full P1/runtime regression (`134+` nodes) + preserved `194`-node P6 compatibility regression.


---

## Ruling 084 Targeted Canonical Contract Correction Checklist (`F84-01..F84-06`)
- **`F84-01`:** Use module-level `is_controlled_real_runtime(runtime)` and `runtime.is_test_double is True` for `POINT`.
- **`F84-02`:** Use `runtime.profile.profile_id` / `runtime.runtime_identity` consistently without conflating `profile_id` and `runtime_implementation_id`.
- **`F84-03`:** Require canonical `GenerationSpec` (`POINT`) and `VideoBuildSpec` (`VIDEO_WINDOW`) in `TrustedServerStartupContext`, recomputing `generation_id_for` and `build_video_identity` before I/O.
- **`F84-04`:** Decode video `f.verified_image_bytes` to RGB pixels for `OrderedVideoFrame.payload`, set `reference_media_sha256 = admitted_vid.media_sha256`, and retain full video provenance.
- **`F84-05`:** Enforce `receipt.evidence_scope == "preflight"` (refuse `"forward_bound"`) and unit normalization.
- **`F84-06`:** Reproduce behavioral RED on unchanged Task 083 source, then verify full `130`-node P1/runtime + `194`-node P6 compatibility regressions.


## Task 087A — POINT Acceptance Checkpoint (Ruling 087)

- **Status:** `READY_FOR_ACCEPTANCE_TEST_REVIEW` (`TEST_ONLY_ACCEPTANCE_CHECKPOINT`, 0 production changes).
- **Added:** 17 acceptance test nodes (`AC87-01`–`AC87-04`) in `tests/vip_fvs/integration/test_reference_consumption_integration.py`.
- **Result:** 26 `BASELINE_GREEN` (11 existing + 15 new), 2 `BEHAVIOR_RED` (`test_ac87_01_unsupported_self_consistent_generation_policy_refused_before_io`, `test_ac87_02_independent_runtime_and_target_refusals[non_callable_image_encoder-...]`).
- **Evidence:** `docs/agent-runs/2026-12-07-wp-nt5-p1-point-acceptance-checkpoint/ACCEPTANCE_CHECKPOINT_REPORT.md`.


## Task 087B — POINT Minimal Implementation (Ruling 088)

- **Status:** `READY_FOR_POINT_QUALIFICATION_ADJUDICATION`
- **Test-Only Checkpoint:** `ee5b9470e567b26b53d060522651c514a02d4b20` (separated `admission_calls` and `media_read_attempts`).
- **Production Fixes (`src/vip_fvs/reference_admission.py`, POINT route only):** `F88-01` (supported generation-policy validation) and `F88-02` (`callable(runtime.image_encoder)` check).
- **Verification:** 28/28 composed integration, 153/153 P1/runtime regression, 194/194 P6 compatibility regression.
