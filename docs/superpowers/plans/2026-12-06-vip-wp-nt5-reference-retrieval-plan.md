# VIP-07 WP-NT-5 — Reference Retrieval Implementation Plan (Task 068)

**Date:** 2026-12-06  
**Task:** `VIP07-WP-NT5-REFERENCE-RETRIEVAL-IMPLEMENTATION-PLAN-068`  
**Starting Parent:** `8f4bb86d5f3a0893efd8b5fb6603a49ce01b196b`  
**Selected Architecture:** Alternative B (Representation-Matched Pure Dense Reference Retrieval + Optional Post-Baseline RRF + WP-NT-3 Visual Evidence Inspection)  
**Scope:** Planning & contract reconciliation only (`0` production code or model execution in Task 068).

---

## R68-01 — Existing Modality Contract Crosswalk (`src/vip_fvs/query_modality.py`)

| Existing Symbol (`query_modality.py`) | Current State | Planned Extension (`NT5-P1`) |
|---|---|---|
| `QueryModality` | `TEXT`, `IMAGE_REFERENCE`, `VIDEO_REFERENCE` | Unchanged; reused directly. |
| `CapabilityLevel` | `DECLARED`, `EXECUTABLE` | Unchanged; `IMAGE_REFERENCE` / `VIDEO_REFERENCE` remain `DECLARED` unless activated by verified startup runtime capability. |
| `ModalityAvailability` | `AVAILABLE`, `NOT_AVAILABLE`, `NOT_OBSERVED` | Unchanged; fail closed to `NOT_AVAILABLE` when reference runtime/disclosure is unconfigured. |
| `CoarseReferenceInterval` | `start_seconds`, `end_seconds`, `timebase` | Kept strictly as candidate guidance (`NOT` native PTS); paired with `NativePtsFrameBinding` / `OrderedVideoFrame` when refined. |
| `ReferenceQuery` | `reference_id`, `provenance_ref`, `source_revision_ref`, `interval` | Unchanged opaque reference identity; paired with `ResolvedReferenceMedia` (SHA-256, regular-file no-follow root check, disclosure scope, decoded PIL/ordered frames). |
| `QueryEnvelope` | Rejects `EXECUTABLE` for `IMAGE_REFERENCE`/`VIDEO_REFERENCE` | Add explicit `from_activated_reference(...)` / capability-gate flag checked only against server startup trust, preserving `from_reference(...)` as `DECLARED`/`NOT_AVAILABLE`. |

---

## R68-02 — Existing Dataset Workbench Reuse & Integration Crosswalk (`dataset_workbench_research` @ `ddc591f7e2179c1b5b81607f2c4796833615b686`)

| Workbench Component | Verified Role on `dataset_workbench_research` | Reuse & Integration Plan (`NT5-P6`) |
|---|---|---|
| `schema.py` | SQLite `assets` (`original_sha256`, `source_id`, `group_id`, `performer_group_id`, `session_id`, `derived_from_asset_id`, `dup_cluster_id`, perceptual hashes) + `asset_rights` | Reuse `assets` & `asset_rights` schema for candidate eligibility, provenance, and rights enforcement. |
| `splitting.py` | 7-axis connected-component `SplitAssignment` + `gold_exclusion_bundle` + `validate_group_disjoint_splits` | Reuse for `Primary group-disjoint evaluation`; add explicit partition filter exceptions ONLY for diagnostic challenge sets (`A68-05`). |
| `dedup.py` | Perceptual hashing (`dhash_hex`, `phash_hex`, `ahash_hex`) & `hamming_distance_hex` | Reuse for `Duplicate sanity check` and near-duplicate exclusion from cross-source positive credit. |
| `consensus.py` & `review_ingest.py` | Annotation agreement & review ingestion | Reuse for Track E AI-assisted triage vs Track C human-adjudicated labels (`STRICT`, `BROAD_ONLY`, `IRRELEVANT`, `UNKNOWN`). |
| `curation.py`, `vault.py`, `export_eg2.py` | Asset curation, local vault preservation, EG2 export | Reuse `curation.py` eligibility checks; do **not** merge `dataset_workbench_research` wholesale. |

---

## R68-03 / R68-06 — Reference-Input Authorization, Identity, & Native PTS Validation (`NT5-P1`)

- **Boundary**: Regular-file no-follow reads (`read_regular_file_bounded_nofollow` in `src/vip_fvs/visual_rag_contracts.py`) under server-configured `allowed_reference_roots` (never caller-supplied arbitrary paths).
- **Image Reference (`IMAGE_REFERENCE`)**: Bounded file size, PIL verify + single-frame enforcement (`n_frames == 1`, `not is_animated`), RGB conversion, SHA-256 digest (`query_media_sha256`).
- **Video Reference (`VIDEO_REFERENCE`)**: Explicit ordered frame manifest (`OrderedVideoFrame` sequence + `RationalTimebase` + strictly increasing native `pts` inside `[start_pts, end_pts_exclusive)`), zero `fps * seconds` resampling, `ProcessorReceipt` frame-retention validation (`do_sample_frames=False`, `max_soft_tokens=140`).

---

## R68-04 — Exact-Search Vector-Query Pathways (`NT5-P2`, `NT5-P3`)

- **Inspection finding**: Neither `PersistentLocalSemanticIndexEngine.query_multi_locations` (`src/vip_fvs/semantic_index.py:77`) nor `rank_admitted_video_windows` (`src/vip_fvs/video_retrieval.py:57`) currently accepts a precomputed `np.ndarray` query vector directly (both accept `texts`/`query: str`).
- **Planned clean extension (preserving all existing text-search contracts)**:
  1. **POINT (`NT5-P2`)**: Add `query_by_vector(index_root, spec, query_vector: np.ndarray, *, top_k, expected_attestation_sha256=None, metadata_filter=None)` on `PersistentLocalSemanticIndexEngine` delegating to `persistent_local_index/search.py` using a single-vector L2-normalized float32 pass.
  2. **VIDEO_WINDOW (`NT5-P3`)**: Add `rank_admitted_video_windows_by_vector(paths, generation_id, revision_id, trust, query_vector: np.ndarray, *, expected_profile_fingerprint, expected_video_space_id, top_k=10)` in `src/vip_fvs/video_retrieval.py` sharing the exact `vectors.f32` + SQLite metadata ranking core.

---

## R68-05 — Reference-Query Session Provenance (`NT5-P4`)

- Extend `_record_session_retrieval_hits()` (`src/vip_fvs/mcp_tools.py`) and `_retrieval_evidence_block()` (`src/vip_fvs/visual_rag_evidence.py`) to record:
  - `query_modality`: `"IMAGE_REFERENCE"` or `"VIDEO_REFERENCE"`
  - `query_reference_id` and `query_media_sha256`
  - `original_query`: opaque reference summary (e.g. `f"image:{reference_id}"` or `f"video:{reference_id}"`)
  - `rank`, `dense_score`, `rrf_score=None` (for pure dense reference arms)
- Returned candidates from `search_by_image` (`POINT`) and `search_by_video` (`VIDEO_WINDOW`) feed directly into WP-NT-3 `inspect_visual_evidence` with `evidence_class="MATCHED"` and `can_claim_retrieval_match=True`.

---

## R68-07 / R68-08 / R68-09 — Two-Track Evaluation, Partitions, & Metrics (`NT5-P6`)

1. **Two-Track Evaluation**:
   - **Track E (Exploratory, active)**: AI-assisted exploratory annotations (`EXPLORATORY_AI_TRIAGE`), uncertainty tracking, hard-negative diagnostics. Does not claim human-gold accuracy.
   - **Track C (Confirmatory, pending human-gold labels)**: Frozen evaluation partition, qualified human labels, adjudication.
   - **Labels**: `STRICT` (`2`), `BROAD_ONLY` (`1`), `IRRELEVANT` (`0`), `UNKNOWN` (excluded from numeric grade projection; reported separately via `unknown_label_coverage`). `NOT_OBSERVED` remains an observation state.
2. **Five Distinct Evaluation Partitions** (preventing leakage vs diagnostic conflict):
   - `Primary group-disjoint evaluation`: Disjoint `source_id`, `performer_group_id`, `session_id`, `group_id`, `dup_cluster_id`.
   - `Performer-confound challenge`: Same `performer_group_id`, different movement label.
   - `Background-confound challenge`: Same `session_id`/`group_id`, different movement label.
   - `Temporal challenge`: Similar static pose, different movement sequence.
   - `Duplicate sanity check`: Same-source / derivative / `dup_cluster_id` pairs (memorization check only; excluded from cross-source credit).
3. **Metric Denominators & Fair Comparison Unit**:
   - **Recall@K**: Explicitly distinguish `pooled_recall@K` (denominator = known judged positives in pool) from `exhaustive_recall@K` (requires full-corpus judgment).
   - **Precision@K**: Report `strict_precision@K` (`STRICT` only) and `broad_precision@K` (`STRICT | BROAD_ONLY`) separately.
   - **MRR** & **nDCG@10**: Computed over non-`UNKNOWN` judged items; `UNKNOWN` rate reported alongside.
   - **Common Evaluation Unit (`POINT` vs `VIDEO_WINDOW`)**: Source-native movement instance `(source_revision_id, occurrence_id, movement_start_pts, movement_end_pts_exclusive)` so index granularity differences do not masquerade as model quality.

---

## R68-10 — Package Dependency Graph, Paths, Verification & Acceptance Criteria

| Package | Dependencies | Target Files | Verification Command (`vip07-mcp-qual-py314`) | Acceptance Criteria |
|---|---|---|---|---|
| **NT5-P1** (Ref Identity & Admission) | None | `src/vip_fvs/query_modality.py`, `src/vip_fvs/reference_admission.py` (new) | `pytest tests/vip_fvs/unit/test_reference_admission.py -v` | `QueryEnvelope` extension, no-follow bounded reads, PIL single-frame & ordered-frame native-PTS validation, `CoarseReferenceInterval` non-PTS guard. |
| **NT5-P2** (Image -> POINT) | `NT5-P1` | `src/vip_fvs/semantic_index.py`, `src/vip_fvs/reference_retrieval.py` (new) | `pytest tests/vip_fvs/unit/test_image_reference_retrieval.py -v` | Pure dense `embed_images` -> `query_by_vector` on `POINT` with deterministic runtime; zero change to text search. |
| **NT5-P3** (Video -> VIDEO_WINDOW) | `NT5-P1` | `src/vip_fvs/video_retrieval.py`, `src/vip_fvs/video_serving.py` | `pytest tests/vip_fvs/unit/test_video_reference_retrieval.py -v` | Pure dense `encode_video_windows` -> `rank_admitted_video_windows_by_vector` with `ProcessorReceipt` & profile match. |
| **NT5-P4** (CLI, MCP, Bridge) | `NT5-P2`, `NT5-P3` | `src/vip_fvs/cli.py`, `src/vip_fvs/mcp_tools.py`, `src/vip_fvs/mcp_server.py`, `src/vip_fvs/bridge.py` | `pytest tests/vip_fvs/integration/test_reference_interfaces.py -v` | `search-by-image` / `search-by-video` across CLI/MCP/Bridge + session provenance -> WP-NT-3 `inspect_visual_evidence`. |
| **NT5-P5** (Model-Free Qualification) | `NT5-P4` | `tests/vip_fvs/integration/test_reference_e2e_qualification.py` | `pytest tests/vip_fvs/integration/test_reference_e2e_qualification.py -v` | Persisted-index E2E, disclosure/symlink refusal, provenance reconciliation, retained traces. |
| **NT5-P6** (Workbench & Eval Readiness) | None (parallel w/ `P1..P3`) | `src/vip_fvs/reference_eval.py` (new), selective Workbench adapter | `pytest tests/vip_fvs/unit/test_reference_eval.py -v` | 5-partition split enforcement, `STRICT`/`BROAD_ONLY`/`IRRELEVANT`/`UNKNOWN` metrics, common movement-instance unit. |
| **NT5-P7** (Bounded Real-Ref Eval) | `NT5-P5`, `NT5-P6`, Owner data/exec grant | Separate EG2 spike `.venv` campaign | Pending explicit authorization | Track E diagnostic report + cost telemetry (`0` unauthorized archive/internet access). |

**Rejected Alternatives**: (1) Building a new vector store or merging `dataset_workbench_research` wholesale; (2) Enabling cross-representation `Image->VIDEO_WINDOW` or `Video->POINT` by default; (3) Implementing interleaved multimodal prompts / MediaPipe reranking before pure dense baselines are measured.  
**Reconsideration Triggers**: Escalate to bounded RRF (`Image+Text`), MediaPipe pose-geometry reranking (`O11`), or controlled fine-tuning (`O08`) **only** after `NT5-P7` diagnoses specific hard-negative failure modes on pure dense baselines.

---

## Binding Amendments Adopted Under Ruling 069 (`F69-01..F69-08`) & Executable `NT5-P1` Plan

### Summary of `F69-01..F69-08`
- **`F69-01` (Capability activation)**: Separate declared `ReferenceQuery`/`QueryEnvelope`, admitted reference media (`AdmittedReferenceImage` / `AdmittedReferenceVideoWindow`), and executable runtime capabilities (`ReferenceCapabilityGate`). Public deserialization (`QueryEnvelope.from_dict`) must refuse serialized `EXECUTABLE`/`AVAILABLE` capability injection.
- **`F69-02` (Reference admission)**: Server-owned reference registration (`ServerReferenceRegistry` / `RegisteredReferenceEntry`) with trusted expected digests, regular-file no-follow reads (`read_regular_file_bounded_nofollow`), pre-decode compressed/pixel/decoded-memory/frame-count/duration/aggregate limits, single-frame non-animated PIL validation, and strict native-PTS `OrderedVideoFrame` + positive `RationalTimebase` + half-open interval + sampling-policy binding. Preserve W06 filesystem-containment limitation (no general race-safe containment claim).
- **`F69-03` (Future `NT5-P2` POINT adapter)**: Pre-activation requirement — vector-query path must preserve canonical generation attestation, locking, active-row filtering, metadata snapshot verification, occurrence attribution, deterministic exact ranking, and singleton image encoding.
- **`F69-04` (Future `NT5-P3` VIDEO_WINDOW adapter)**: Pre-activation requirement — shared admitted ranking path preserving ordinary-vs-provisional separation, runtime trust, profile identity, finite normalized vectors, deterministic tie-breaking, and processor receipt semantics.
- **`F69-05` (Future `NT5-P4` provenance)**: Pre-activation requirement — include `visual_rag_evidence.py` and tests in path ownership; preserve `query_modality`, opaque `reference_id`, `query_media_sha256`, full candidate identity, `dense_score`, and `rrf_score=None`; no fabricated user text; stateless CLI abstains (`NOT_OBSERVED`).
- **`F69-06` (Future `NT5-P6` metrics)**: Preserve original retrieval ranks on `UNKNOWN` judgments; predeclare strict/broad relevance, MRR, nDCG, pooled vs exhaustive denominators, judgment coverage, cutoff/tie policies, and group-aware paired uncertainty.
- **`F69-07` (Future `NT5-P6` leakage/comparison)**: Selective reuse of `ddc591f7e2179c1b5b81607f2c4796833615b686` under `experiments/dataset_workbench/`; connected-component leakage protection + stream/timebase-bound common movement-instance unit.
- **`F69-08` (Executable plan quality)**: Only `NT5-P1` is elaborated and activated now.

### Executable `NT5-P1` Specification
- **Authorized Production Paths**: `src/vip_fvs/query_modality.py`, `src/vip_fvs/reference_admission.py` (new).
- **Read-Only Dependencies**: `src/vip_fvs/visual_rag_contracts.py` (`RationalTimebase`, `read_regular_file_bounded_nofollow`), `src/vip_fvs/eg2_runtime.py` (`OrderedVideoFrame`).
- **Authorized Test Paths**: `tests/vip_fvs/unit/test_query_modality.py`, `tests/vip_fvs/unit/test_reference_admission.py` (new).
- **Provisional Synthetic Engineering Limits (`ReferenceAdmissionLimits`)**:
  - `max_image_compressed_bytes = 2 * 1024 * 1024` (2 MiB, provisional synthetic limit)
  - `max_image_pixels = 4_194_304` (e.g. 2048x2048, provisional synthetic limit)
  - `max_image_decoded_bytes = 16 * 1024 * 1024` (16 MiB RGB, provisional synthetic limit)
  - `max_video_frames = 16` (provisional synthetic limit)
  - `max_video_duration_seconds = 10.0` (provisional synthetic limit)
  - `max_video_aggregate_compressed_bytes = 8 * 1024 * 1024` (8 MiB, provisional synthetic limit)
  - `max_video_aggregate_decoded_bytes = 64 * 1024 * 1024` (64 MiB, provisional synthetic limit)
- **Produced Contracts**:
  - `ReferenceCapabilityGate`, `ActivatedReferenceQuery`, `QueryEnvelope.activate_reference(...)` in `query_modality.py`.
  - `ReferenceAdmissionLimits`, `RegisteredReferenceEntry`, `ServerReferenceRegistry`, `AdmittedReferenceImage`, `AdmittedReferenceVideoWindow`, `admit_reference_image(...)`, `admit_reference_video_window(...)`, `project_public_reference_result(...)` (path-free public projection) in `reference_admission.py`.

---

## Binding Remediation Amendments Adopted Under Ruling 070 (`F70-01..F70-06`)

- **`F70-01` (Capability integrity)**: Reject non-Enum `str` modality in `QueryEnvelope.activate_reference`; validate `bool` permission fields and 64-hex `runtime_identity` in `ReferenceCapabilityGate`; validate `ActivatedReferenceQuery` invariants in `__post_init__`.
- **`F70-02` (Enforced registration authorization)**: Enforce `synthetic_only is True`, `authorization_scope == "SYNTHETIC_LOCAL_TEST_CLIENT"`, registry key/entry ID equality, and immutable `MappingProxyType` registry before any file I/O.
- **`F70-03` (Immutable admitted content)**: Replace mutable `PIL.Image.Image` in `AdmittedReferenceImage` and `AdmittedReferenceVideoWindow` with immutable `verified_image_bytes: bytes` and frozen `AdmittedReferenceFrame` records.
- **`F70-04` (Complete video identity)**: Bind `source_sha256`, `occurrence_id`, `stream_index >= 0`, `sampling_policy_version > 0`, unique non-empty `frame_id`s, `construction_id`, and canonical `manifest_sha256` against `entry.expected_sha256`; separate `compressed_sha256` from `decoded_input_sha256` (`rgb.tobytes()`).
- **`F70-05` (Resource budgets)**: Validate `ReferenceAdmissionLimits` types/positivity/finiteness in `__post_init__`; enforce remaining aggregate decoded budget **before** `img.convert("RGB")` pixel materialization.
- **`F70-06` (Public projection & evidence)**: Validate projected public identifiers against safe token regex (no `/`, `\`, `..`) and retain exact collected node IDs and RED/GREEN outputs in `docs/agent-runs/2026-12-07-wp-nt5-p1-trust-boundary-closure/`.

---

## Binding Integration Amendments Adopted Under Ruling 072 (`F72-01..F72-04`)

- **`F72-01` (Mandatory registry verification)**: `admit_reference_image` and `admit_reference_video_window` require `expected_registry_snapshot_sha256` (no permissive default) and call `verify_registry_snapshot` before any path resolution, file I/O, or decoding.
- **`F72-02` (Runtime & admitted-reference consumption binding)**: `TrustedReferenceConsumptionContext` enforces `bool` flags and 64-hex profile/runtime commitments; `validate_reference_consumption` requires `admitted_reference` and `actual_runtime_identity` / `actual_profile_fingerprint` matching `local_semantic.py` semantics (`POINT` -> `runtime_identity`, `VIDEO_WINDOW` -> `profile_fingerprint`).
- **`F72-03` (Canonical ordered-video compatibility)**: `construction_id`, `sampling_policy_id`, and `frame_id` reject whitespace-only strings matching `eg2_runtime._validate_window()`.
- **`F72-04` (Safe projection & evidence)**: `project_public_reference_error` uses a closed `_ALLOWED_PUBLIC_ERROR_CODES` allowlist; `project_public_reference_result` validates `media_sha256` and `manifest_sha256` before return.


---

## Ruling 073 Reconciliation — `NT5-P1` Hold & `NT5-P6` Planning Activation

- **NT5-P1 Status (`d8b0d238e23332f2c5526270bab858dc168d9c94`):** `TASK_072_SUBSTANTIALLY_ACCEPTED` and **held**; automatic P1 remediation is stopped. Deferred P1 architectural findings `F73-01..F73-03` are recorded in `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p6-evaluation-readiness-design.md` (Section 8).
- **NT5-P6 Status:** `NT5-P6_DESIGN_AND_IMPLEMENTATION_PLANNING_ONLY` activated under Task 073. See `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p6-evaluation-readiness-design.md` and `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p6-evaluation-readiness-plan.md`.


---

## Ruling 081 Reconciliation — `NT5-P1` Architectural Review Activated
- **Task:** `VIP07-WP-NT5-P1-COHERENT-CONSUMPTION-ARCHITECTURE-REVIEW-081` (`NT5-P1_ARCHITECTURAL_REVIEW_ONLY`, documentation-only).
- **Review Document:** `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p1-coherent-consumption-architecture-review.md`.


---

## Ruling 082 Reconciliation — `NT5-P1` Executable Plan
- **Plan Document:** `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p1-coherent-consumption-implementation-plan.md` (`NT5-P1_EXECUTABLE_IMPLEMENTATION_PLANNING_ONLY`).

## Ruling 091 Reconciliation — `NT5-P2` Image-to-POINT Retrieval
- **Task:** `VIP07-WP-NT5-P2-POINT-ACCEPTANCE-CHECKPOINT-091A` (`P2_PLAN_RECONCILIATION_AND_TEST_ONLY_CHECKPOINT`).
- **Binding P2 amendment:** The R68 `query_by_vector()` proposal is insufficient as the image-reference route because it permits encoding before target attestation and a separately reopened search snapshot. P2 now requires one protected transaction verifying schema-v2 generation attestation and independently committed metadata snapshot before invoking P1 consumption exactly once, then ranking the persisted vector snapshot and resolving candidate attribution under the same shared creation/generation locks.
- **Executable P2 plan:** `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p2-image-point-retrieval-plan.md` defines the exact product-facing method/result contract, lock ownership, expected commitments, attribution behavior, 091B implementation file ownership, and AC91-01..10 test mapping.
- **Task 091A boundary:** Test-only checkpoint plus append-only plan/ledger/evidence reconciliation. Zero production source changes. Task 091B production implementation remains unauthorized until separate Architect adjudication.

## Ruling 092 Reconciliation — `NT5-P2` Acceptance Amendment

- **Task:** `VIP07-WP-NT5-P2-ACCEPTANCE-AMENDMENT-092A` (`BOUNDED_TEST_ONLY_AMENDMENT`), based on published test-only checkpoint `a98c76ebe6a3b1d933c65102b3b080fab8f7eb32`.
- **Disposition:** 091A is durable; its immutable commit and original evidence remain unchanged. Production implementation is withheld pending review of this amendment.
- **Bounded findings:** Repair attested fixture ordering; exercise stale persisted artifact integrity; prove actual shared lock coverage and release on success/encoder/ranking failure; bind metadata scope to generation/POINT/semantic-space/canonical runtime identity; strengthen attribution, score, provenance and COMPLETE/PARTIAL coverage assertions. Correct the plan's corrupt-generation and single-revision wording and align documented node names with pytest collection.
- **Scope:** Acceptance test module, P2 plan, append-only execution ledger/reconciliation, and compact 092A evidence only. Production source diff remains empty. P1, canonical main, `.build/`, and unrelated tests remain untouched.
- **Implementation gate:** No P2 production implementation until the Principal Architect reviews the signed/published 092A test-only successor.
