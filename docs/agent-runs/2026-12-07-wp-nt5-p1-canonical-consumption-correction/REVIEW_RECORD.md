# Task 084 Review & Final Acceptance Gate — `NT5-P1` Canonical Consumption Correction

**Task:** `VIP07-WP-NT5-P1-CANONICAL-CONSUMPTION-CORRECTION-084`  
**Parent:** `f583ae4ce74de37338454ce0f2dd6332e0125fc2`  
**Candidate Status:** `READY_FOR_ADJUDICATION`

## 1. Final Acceptance Gate (6/6 Established)
1. **Runtime:** Only explicitly authorized model-free runtime seams (`is_test_double is True` and `not is_controlled_real_runtime(runtime)`) can reach an encoder.
2. **Target:** Both representations support canonical `GenerationSpec` (`POINT`) and `VideoBuildSpec` (`VIDEO_WINDOW`) recomputed identities before admission.
3. **Payload:** Both encoders consume verified decoded RGB payloads derived exclusively from admitted immutable content.
4. **Provenance:** `PreparedReferenceEmbeddingResult` distinguishes `reference_media_sha256` (`admitted_vid.media_sha256`), `source_sha256`, `ordered_frame_pts`, native video coordinates, target identity, and `ProcessorReceipt`.
5. **Evidence:** Invalid outputs, unnormalized vectors, and non-preflight receipts are refused.
6. **Verification:** `132 passed in 0.32s` (12 P1/runtime modules, including all 42 `test_eg2_runtime.py` nodes) and `194 passed in 0.15s` (8 P6 compat modules).

## 2. Six-Cycle Iterative Refinement
- **C1 (Evidence Inventory):** Captured baseline manifests (`130` P1/runtime, `194` P6 compat) and inspected `GenerationSpec` / `VideoBuildSpec`.
- **C2 (Behavioral RED):** Reproduced `F84-01` (`is_test_double=False` not refused) and `F84-04` (`reference_media_sha256 == source_sha256`) on unchanged Task 083 source (`2 failed, 5 passed`).
- **C3 (Runtime & Target Fixes):** Implemented `is_controlled_real_runtime(runtime)` + `is_test_double is True` and `GenerationSpec`/`VideoBuildSpec` verification.
- **C4 (Payload & Provenance Fixes):** Decoded video frames to RGB pixels for `OrderedVideoFrame.payload`, fixed `reference_media_sha256 = admitted_vid.media_sha256`, and retained `source_sha256` + `ordered_frame_pts`.
- **C5 (Evidence Fixes):** Enforced `receipt.evidence_scope == "preflight"` and unit normalization.
- **C6 (Verification):** Verified `7/7` integration, `43/43` focused unit, `132/132` P1/runtime regression, and `194/194` P6 compatibility regression.
