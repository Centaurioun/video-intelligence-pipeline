# VIP-07 Stage C & WP-NT-3 Execution Ledger (Decisions 054–059)

| Decision / Task | Commit | Disposition | Key Evidence / Notes |
|---|---|---|---|
| `054` / `VIP07-STAGE-C-ACTUAL-EG2-PRODUCT-VERIFICATION-052` | `f2ecabf74d0bc24e45d77b6351a608ed4b6678e3` | `CLOSED_FAILED` | Real EG2 loaded (`1,376/1,376` weights, `5.79s`), failed in `fixture_prep` image processor preflight (`[1, 1]` vs `[2]`). Preserved in `docs/agent-runs/2026-12-06-stage-c-first-run-failure/`. |
| `054–055` / `VIP07-STAGE-C-IMAGE-PROCESSOR-CONTRACT-REMEDIATION-054` | `082ada54e20d48a8e8602af5ee01361105e935fa` | `CLOSED_ACCEPTED` | Replaced flat 2-image batch with tracked singleton `embed_images((img,))` calls; `18 passed in 6.65s`. |
| `056` / `VIP07-STAGE-C-ACTUAL-EG2-REQUALIFICATION-055` | `082ada54e20d48a8e8602af5ee01361105e935fa` | `CLOSED_FAILED` | Real EG2 loaded and completed 2 singleton images + 2 singleton video windows (`5.66s`, `2.50 GiB` MPS driver); failed in `LexicalSidecar` due to `/tmp` vs `/private/tmp` symlink. Preserved in `docs/agent-runs/2026-12-06-stage-c-second-run-failure/`. |
| `057` / `VIP07-STAGE-C-CAMPAIGN-PATH-CANONICALIZATION-057` | `be7bcc28be31b91a7dd0c37613da0ebfdcb1432b` | `CLOSED_ACCEPTED` | Canonicalized campaign parent while refusing existing roots/leaf symlinks; `34 passed in 7.55s` (incl. 15 `test_lexical_sidecar.py` tests). |
| `058–059` / `VIP07-STAGE-C-ACTUAL-EG2-REQUALIFICATION-058` | `be7bcc28be31b91a7dd0c37613da0ebfdcb1432b` (evidence `414fe3db41833912e6d9d7b19a5737486b8417e3`) | `QUALIFIED_STAGE_C_PRODUCT` | 5/5 stages (`22.98s`), 3/3 interface parity, 5 loads, 2 img, 2 vid, 12 text, `1.28 GiB` RSS, `2.50 GiB` MPS driver, `0.25 MiB` disk, MCP PID `99883` terminated. Raw retrieval payloads `NOT_RETAINED`. |
| `059` / `VIP07-WP-NT3-GROUNDED-VISUAL-RAG-DESIGN-059` | `793dc31b82d6f485f159027eefbc5105ee96a5df` | `APPROVED_WITH_AMENDMENTS` | Architecture B approved with binding amendments `A60-01..A60-05`; Stage C closure accepted. |
| `060` / `VIP07-WP-NT3-GROUNDED-VISUAL-RAG-IMPLEMENTATION-PLAN-060` | `09a1a4bec283c46c60cd49d45aa03a2a4095a9c4` | `CLOSED_ACCEPTED` | Plan admitted with `C61-01..C61-05` clarifications; `NT3-P1` and `NT3-P2` activated. |
| `061` / `VIP07-WP-NT3-GROUNDED-VISUAL-RAG-CORE-061` | `ae02267ccffe444c68fb8adb1eedd6fc82063b25` | `PARTIALLY_ACCEPTED` | Core scaffolding accepted; `F62-01..F62-06` trust-boundary remediation required. |
| `062` / `VIP07-WP-NT3-CORE-TRUST-BOUNDARY-REMEDIATION-062` | `ab84d451c5958311f19c54d3c3179901997b745b` | `PARTIALLY_ACCEPTED` | Trust-boundary remediation partial; `F63-01..F63-05` canonical closure activated. |
| `063` / `VIP07-WP-NT3-CORE-CANONICAL-ADMISSION-CLOSURE-063` | `635220458b78f4fef42adb56c25ca91bfa18f9b8` | `TASK_063_ACCEPTED_WITH_INTEGRATION_CONDITIONS` | Reused `verify_point_metadata_snapshot` + `verify_canonical_point_evidence`, added `snapshot.runtime_identity` check, server coordinate domain, pre-read base64 enforcement, positive `VIDEO_WINDOW` + mixed delivery, and multiframe refusal; `30 passed in 0.22s`. |
| `064` / `VIP07-WP-NT3-VISUAL-RAG-INTERFACE-AND-INTEGRATED-QUALIFICATION-064` | `befcf6a759d8c55e10aedd79949cfb9c7ac3d4f3` | `TASK_064_SUBSTANTIALLY_ACCEPTED` | Three-interface positive paths accepted; `F65-01..F65-05` closure activated. |
| `065` / `VIP07-WP-NT3-INTEGRATED-QUALIFICATION-CLOSURE-065` | `e7312eda39066ab6d0680b108f5e75463b2a5c43` | `TASK_065_SUBSTANTIALLY_ACCEPTED` | Three-interface artifact parity & production provenance normalization accepted; final E2E certification activated. |
| `066` / `VIP07-WP-NT3-FINAL-END-TO-END-CERTIFICATION-066` | `eef5edefa4891629210fef239496e6426c3ddc26` | `TASK_066_CLOSED_ACCEPTED / WP_NT3_QUALIFIED_SYNTHETIC_SCOPE` | Zero production-source changes; 47/47 passed (`8.66s`); MCP (`5,692` bytes) and Bridge (`5,497` bytes) real synthetic `search_hybrid` + `search_video` -> `inspect_visual_evidence` `MATCHED`; CLI stateless `NOT_OBSERVED`; transport overflow verified. |
| `067` / `VIP07-WP-NT5-REAL-REFERENCE-RETRIEVAL-PREPARATION-067` | `8f4bb86d5f3a0893efd8b5fb6603a49ce01b196b` | `TASK_067_CLOSED_ACCEPTED_WITH_AMENDMENTS` | Alternative B selected; pure dense baseline required; amendments `A68-01..A68-08` issued. |
| `068` / `VIP07-WP-NT5-REFERENCE-RETRIEVAL-IMPLEMENTATION-PLAN-068` | `e6020fb2d8bfc66aeef2b70ee2ec8d9b6cd07410` | `ACCEPTED_WITH_BINDING_AMENDMENTS` | `F69-01..F69-08` issued; `NT5-P1_ONLY` activated. |
| `069` / `VIP07-WP-NT5-REFERENCE-IDENTITY-AND-ADMISSION-069` | `0142fbe0c079ce0fad9b8ce42b53e08e17b6dbda` | `TASK_069_PARTIALLY_ACCEPTED` | `F70-01..F70-06` remediation required before `NT5-P2`/`P3`. |
| `070` / `VIP07-WP-NT5-P1-REFERENCE-TRUST-BOUNDARY-CLOSURE-070` | `29333f8889877ceed071a3f0031e824200b8d513` | `TASK_070_SUBSTANTIALLY_ACCEPTED` | `F71-01..F71-05` final contract closure activated. |
| `071` / `VIP07-WP-NT5-P1-FINAL-CONTRACT-CLOSURE-071` | `8fd25ea9d3b8abf1d2a8171d9761b863f1f2599d` | `TASK_071_SUBSTANTIALLY_ACCEPTED` | `F72-01..F72-04` mandatory trust integration activated. |
| `072` / `VIP07-WP-NT5-P1-MANDATORY-TRUST-INTEGRATION-072` | Active | `READY_FOR_ADJUDICATION` | Closed `F72-01..F72-04`: mandatory `expected_registry_snapshot_sha256` pre-I/O on both admission entry points, `validate_reference_consumption` bound to `admitted_reference` + actual `runtime_identity`/`profile_fingerprint`, whitespace-only refusal aligned with `OrderedVideoWindow`, closed `_ALLOWED_PUBLIC_ERROR_CODES` allowlist + digest validation in `project_public_reference_result`; `60 passed in 0.24s`, manifests & outputs in `docs/agent-runs/2026-12-07-wp-nt5-p1-mandatory-trust-integration/`. |


## Decision 073 — `VIP07-WP-NT5-P6-EVALUATION-ARCHITECTURE-AND-EXECUTABLE-PLAN-073`
- **Disposition of Task 072:** `TASK_072_SUBSTANTIALLY_ACCEPTED` (`NT5-P1` held at `d8b0d238e23332f2c5526270bab858dc168d9c94`).
- **Activated Scope:** `NT5-P6_DESIGN_AND_IMPLEMENTATION_PLANNING_ONLY` (documentation only; `0` production/test source changes, `0` model loads, `0` real media access).
- **Deliverables:**
  - `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p6-evaluation-readiness-design.md`
  - `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p6-evaluation-readiness-plan.md`
  - `docs/agent-runs/2026-12-07-wp-nt5-p6-evaluation-planning/REVIEW_RECORD.md`


## Decision 074 — `VIP07-WP-NT5-P6-T1-CANONICAL-EVALUATION-CONTRACTS-074`
- **Disposition of Task 073:** `TASK_073_ACCEPTED_WITH_BINDING_AMENDMENTS` (`P6-T1_ONLY` activated; `NT5-P1` held unmodified).
- **Deliverables:**
  - `src/vip_fvs/eval_contracts.py`
  - `tests/vip_fvs/unit/test_eval_contracts.py` (`20 passed in 0.06s`; `71 passed in 0.14s` compatibility regression)
  - `docs/agent-runs/2026-12-07-wp-nt5-p6-t1-evaluation-contracts/REVIEW_RECORD.md`


## Decision 075 — `VIP07-WP-NT5-P6-T1-CONTRACT-INTEGRITY-CLOSURE-075`
- **Disposition of Task 074:** `TASK_074_SUBSTANTIALLY_ACCEPTED` (`P6-T1_BOUNDED_CONTRACT_CLOSURE_ONLY` activated; `NT5-P1` held unmodified).
- **Closure:** `F75-01` (fail-closed human-gold), `F75-02` (`MovementAnnotationManifest` + commitment verification), `F75-03` (`EvalAssetRecord`/`EvalJudgmentRecord`/`MetricValue` strict invariants), `F75-04` (governing-doc reconciliation).
- **Verification:** Behavior-specific RED `4 failed, 20 passed`; Focused GREEN `44 passed in 0.08s`; Compatibility regression `95 passed in 0.12s`.


## Decision 076 — `VIP07-WP-NT5-P6-T2-PARTITION-AND-LEAKAGE-GOVERNANCE-076`
- **Disposition of Task 075:** `TASK_075_ACCEPTED_WITH_SCOPED_RESERVATIONS` (`P6-T2_ONLY` activated; `F76-01`, `F76-02` deferred to T4; `NT5-P1` held unmodified).
- **Deliverables:**
  - `src/vip_fvs/eval_partitions.py`
  - `tests/vip_fvs/unit/test_eval_partitions.py` (`49 passed`; `144 passed in 0.13s` full compatibility regression)
  - `docs/agent-runs/2026-12-07-wp-nt5-p6-t2-partition-leakage/` (separate raw evidence files + 8-condition audit)


## Decision 077 — `VIP07-WP-NT5-P6-T2-GOVERNANCE-AND-COMMITMENT-CLOSURE-077`
- **Disposition of Task 076:** `TASK_076_SUBSTANTIALLY_ACCEPTED` (`P6-T2_BOUNDED_GOVERNANCE_CLOSURE_ONLY` activated).
- **Closure:** `F77-01..F77-05` closed; 10/10 acceptance audit `NO`; `TEMPORAL` challenge recorded in `unavailable_challenges` pending deferred `F76-01`/`F76-02`.
- **Verification:** Behavior-specific RED `5 failed, 49 passed in 0.13s`; Focused GREEN `63 passed`; Full regression `158 passed in 0.14s`.


## Decision 078 — `VIP07-WP-NT5-P6-T3-RETRIEVAL-METRICS-AND-PAIRED-EVALUATION-078`
- **Disposition of Task 077:** `TASK_077_ACCEPTED_WITH_SCOPED_RESERVATIONS` (`P6-T3_ONLY` activated; `F78-01..F78-04` deferred to pre-T4).
- **Deliverables:**
  - `src/vip_fvs/eval_metrics.py`
  - `tests/vip_fvs/unit/test_eval_metrics.py` (`18 passed`; `176 passed in 0.14s` full compatibility regression)
  - `docs/agent-runs/2026-12-07-wp-nt5-p6-t3-retrieval-metrics/` (8 separate evidence files + 12-condition audit)


## Decision 079 — `VIP07-WP-NT5-P6-T3-METRIC-VALIDITY-AND-COMPARABILITY-CLOSURE-079`
- **Disposition of Task 078:** `TASK_078_SUBSTANTIALLY_ACCEPTED` (`P6-T3_BOUNDED_VALIDITY_CLOSURE_ONLY` activated).
- **Closure:** `F79-01..F79-06` closed; 12/12 acceptance audit `NO`.
- **Verification:** Behavior-specific RED `6 failed, 18 passed in 0.11s`; Focused GREEN `27 passed`; Full regression `185 passed in 0.14s`.


## Decision 080 — `VIP07-WP-NT5-P6-CONSOLIDATED-PRE-T4-INTEGRATION-QUALIFICATION-080`
- **Disposition of Task 079:** `TASK_079_ACCEPTED_WITH_SCOPED_RESERVATIONS` (`P6_PRE_T4_INTEGRATION_QUALIFICATION_ONLY` activated).
- **Closure:** `F76-01`, `F76-02`, `F78-01..F78-03`, `F80-01..F80-05` closed; `test_eval_p6_contract_integration.py` added.
- **Verification:** `194 passed in 0.15s` (unit + integration + Gate 0 regression).


## Decision 081 — `VIP07-WP-NT5-P1-COHERENT-CONSUMPTION-ARCHITECTURE-REVIEW-081`
- **Disposition of Task 080:** `TASK_080_SUBSTANTIALLY_ACCEPTED_NOT_FULLY_QUALIFIED` (P6 integration qualification **HELD**, `F81-01..F81-06` frozen, P6-T4 not activated).
- **Activated Scope:** `NT5-P1_ARCHITECTURAL_REVIEW_ONLY` (documentation-only; `0` production/test source changes).
- **Recommendation:** Alternative A (single server-owned preparation-to-consumption operation) in `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p1-coherent-consumption-architecture-review.md`.


## Decision 082 — `VIP07-WP-NT5-P1-COHERENT-CONSUMPTION-EXECUTABLE-PLAN-082`
- **Disposition of Task 081:** `TASK_081_ACCEPTED_WITH_BINDING_ARCHITECTURE_AMENDMENTS` (`NT5-P1_EXECUTABLE_IMPLEMENTATION_PLANNING_ONLY`, documentation-only).
- **Deliverable:** `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p1-coherent-consumption-implementation-plan.md` + `A82-01..A82-05` + `AC-A..AC-F`.


## Decision 083 — `VIP07-WP-NT5-P1-COHERENT-CONSUMPTION-IMPLEMENTATION-083`
- **Disposition of Task 082:** `TASK_082_ACCEPTED_WITH_BINDING_IMPLEMENTATION_AMENDMENTS` (`NT5-P1_COMPOSED_CONSUMPTION_MODEL_FREE_IMPLEMENTATION_ONLY` activated).
- **Deliverables:** `TrustedServerStartupContext`, `PreparedReferenceEmbeddingResult`, `prepare_and_consume_reference_query` in `src/vip_fvs/reference_admission.py`; detached `validate_reference_consumption` retired in `src/vip_fvs/query_modality.py`; `tests/vip_fvs/integration/test_reference_consumption_integration.py`.
- **Verification:** `43 passed` (focused P1 unit), `5 passed` (composed integration), `130 passed in 0.32s` (full P1/runtime regression), `194 passed in 0.14s` (preserved P6 compatibility).


## Decision 084 — `VIP07-WP-NT5-P1-CANONICAL-CONSUMPTION-CORRECTION-084`
- **Disposition of Task 083:** `TASK_083_SUBSTANTIALLY_ACCEPTED` (`NT5-P1_TARGETED_CANONICAL_CONTRACT_CORRECTION_ONLY` activated).
- **Closure:** `F84-01..F84-06` closed; `is_controlled_real_runtime` + `is_test_double is True`, `GenerationSpec`/`VideoBuildSpec` compatibility, decoded RGB video frame payloads, `admitted_vid.media_sha256` provenance, and `preflight`-only receipt enforcement.
- **Verification:** `2 failed, 5 passed` (RED); `43 passed` (unit); `7 passed` (integration); `132 passed in 0.32s` (P1/runtime); `194 passed in 0.15s` (P6 compat).


## Decision 085 — `VIP07-WP-NT5-P1-POINT-CONSUMPTION-QUALIFICATION-085`
- **Disposition of Task 084:** `TASK_084_SUBSTANTIALLY_ACCEPTED` (`NT5-P1_POINT_ONLY_QUALIFICATION` activated; `VIDEO_WINDOW` held unmodified).
- **Closure:** POINT route uses `runtime.profile.runtime_identity` and mandatory `GenerationSpec` + `generation_id_for(...)`.
- **Verification:** `4 failed, 7 passed` (TEST-FIRST RED); `43 passed` (unit); `11 passed in 0.10s` (integration); `136 passed in 0.34s` (P1/runtime); `194 passed in 0.15s` (P6 compat).


## Ruling 086 / Ruling 087 / Task 087A — POINT Acceptance Checkpoint

- **Ruling 086:** `TASK_085_ACCEPTED_WITH_SCOPED_RESERVATIONS`; `F86-01`–`F86-05` retained.
- **Ruling 087:** Switched to vertical product slices and two-stage checkpoint methodology (`Checkpoint A` test-only -> Architect review -> `Checkpoint B` minimal production fix).
- **Task 087A (`READY_FOR_ACCEPTANCE_TEST_REVIEW`):** Added 17 POINT acceptance nodes (`AC87-01`–`AC87-04`) with 0 production changes. 26 `BASELINE_GREEN`, 2 `BEHAVIOR_RED` (`AC87-01` unsupported policy, `AC87-02` non-callable `image_encoder`). Evidence in `docs/agent-runs/2026-12-07-wp-nt5-p1-point-acceptance-checkpoint/`.


## Ruling 088 / Task 087B — POINT Minimal Implementation

- **Test-Only Checkpoint:** `ee5b9470e567b26b53d060522651c514a02d4b20` (`admission_calls` vs `media_read_attempts`).
- **Production Fixes (`F88-01`, `F88-02`):** Bounded to `src/vip_fvs/reference_admission.py` POINT route.
- **Verification:** 28/28 integration, 153/153 P1/runtime, 194/194 P6 compatibility. Evidence in `docs/agent-runs/2026-12-07-wp-nt5-p1-point-minimal-implementation/`.
