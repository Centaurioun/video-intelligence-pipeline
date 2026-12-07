# VIP-07 WP-NT5-P1 — Coherent Consumption Architecture Review

**Task:** `VIP07-WP-NT5-P1-COHERENT-CONSUMPTION-ARCHITECTURE-REVIEW-081`  
**Governing Ruling:** Principal Architect Ruling 081 (`NT5-P1_ARCHITECTURAL_REVIEW_ONLY`)  
**Engineering Branch:** `antigravity/vip07-shared-product-retrieval-recovery-20261206`  
**Base Commit:** `1b73df12f2589121061ee2c655b7b0fceff2f00f` (tree `bbf6fe4f2c8919e0be85e971c19679fe32bb30c8`)  
**Scope:** Documentation-only architectural review (`0` production source changes, `0` test source changes, `0` model loads, `0` P6 remediation).

---

## 1. Current Source-Grounded Problem Definition
Three deferred findings (`F73-01..F73-03`) prevent `NT5-P1` from safely feeding `P2` (image-reference -> `POINT`) and `P3` (video-reference -> `VIDEO_WINDOW`):
- **`F73-01` (Admission Authenticity & Consumption Integration):** `validate_reference_consumption()` in `src/vip_fvs/query_modality.py:369–430` accepts an arbitrary `admitted_reference: object` and inspects `reference_id` / `source_revision_id` via `getattr()`. Earlier positive tests passed `SimpleNamespace` rather than actual `AdmittedReferenceImage` / `AdmittedReferenceVideoWindow` objects produced by `reference_admission.py`.
- **`F73-02` (Canonical Runtime Identity Reconciliation):** `query_modality.py` requires SHA-256-shaped `runtime_id` for `POINT` consumption, whereas actual canonical runtime identities in `eg2_model_loader.py` / `local_semantic.py` include ordinary versioned implementation strings (e.g. `"vip07-real-eg2-runtime-v1"`) alongside distinct `profile_fingerprint`, `semantic_space_id` / `video_space_id`, and `generation_id` / `revision_id`.
- **`F73-03` (Missing Runtime Regression Evidence):** The 42 `tests/vip_fvs/unit/test_eg2_runtime.py` execution nodes omitted from Task 072 remain `NOT_OBSERVED` for that historical run (preserved as a historical limitation, not rewritten).

---

## 2. Accepted Existing Components
- `src/vip_fvs/reference_admission.py`: `ServerReferenceRegistry`, `compute_registry_snapshot_sha256`, `verify_registry_snapshot`, `AdmittedReferenceImage`, `AdmittedReferenceVideoWindow`, `_resolve_registered_entry`, `_read_from_bound_root`, `_decode_and_verify_single_image`.
- `src/vip_fvs/eg2_runtime.py`: `OrderedVideoFrame`, `OrderedVideoWindow`, `ProcessorReceipt`, `VideoEmbeddingBatch`, `encode_video_windows_checked`.
- `src/vip_fvs/local_semantic.py`: `CheckedLocalSemanticRuntime`, `CheckedSyntheticEG2Runtime`, `RealEG2Profile`.
- `src/vip_fvs/visual_rag_contracts.py`: `RationalTimebase`, `PointCandidateIdentity`, `VideoWindowCandidateIdentity`, `TrustedIndexContext`.

---

## 3. Exact Call-Flow & Identity Crosswalk (`1b73df12f2589121061ee2c655b7b0fceff2f00f`)
| Module | Key Symbols | Role in Consumption Flow |
| :--- | :--- | :--- |
| `src/vip_fvs/query_modality.py` | `QueryModality` (L18), `ReferenceQuery` (L132), `QueryEnvelope` (L151), `ReferenceCapabilityGate` (L324), `ActivatedReferenceQuery` (L339), `TrustedReferenceConsumptionContext` (L370) | Syntactic envelope & detached validator (currently uses `getattr` on `admitted_reference`). |
| `src/vip_fvs/reference_admission.py` | `ServerReferenceRegistry` (L116), `verify_registry_snapshot` (L160), `AdmittedReferenceImage` (L168), `AdmittedReferenceVideoWindow` (L194) | Authoritative registry snapshot verification & immutable byte/frame admission. |
| `src/vip_fvs/local_semantic.py` | `CheckedSyntheticEG2Runtime` (L124), `CheckedLocalSemanticRuntime` (L229), `RealEG2Profile` (L422) | Checked runtime & profile fingerprint boundary. |
| `src/vip_fvs/eg2_runtime.py` | `OrderedVideoWindow` (L31), `ProcessorReceipt` (L45), `encode_video_windows_checked` (L90) | Checked video-window encoder boundary. |
| `src/vip_fvs/eg2_model_loader.py` | `load_controlled_local_eg2_runtime` (L157), `RealEG2SessionBundle` (L357) | Runtime implementation identity (`"vip07-real-eg2-runtime-v1"`). |
| `src/vip_fvs/semantic_index.py` | `PersistentLocalSemanticIndexEngine` (L59) | Persistent `POINT` index & `semantic_space_id` / `generation_id`. |
| `src/vip_fvs/video_retrieval.py` & `video_serving.py` | `rank_admitted_video_windows` (L93), `search_admitted_video` (L21) | `VIDEO_WINDOW` index & `video_space_id` / `revision_id`. |

---

## 4. Three-Alternative Architecture Analysis
| Criterion | Alternative A: Single Server-Owned Preparation-to-Consumption Operation | Alternative B: Typed Immutable Admission Receipt | Alternative C: Combined Startup-Bound Reference Service |
| :--- | :--- | :--- | :--- |
| **Admission-to-consumption flow** | Single server-owned function composes registry verification, admission, runtime/space check, and encoder call; zero detached `getattr` boundary. | Separates admission receipt from runtime boundary; still requires caller to pass receipt without tampering. | Wraps A in a stateful service class. |
| **Eliminates `SimpleNamespace` bypass** | **Yes** — admission happens inside the same server-owned operation. | Partial — depends on receipt type/origin checks. | Yes, but adds lifecycle/service boilerplate. |
| **Minimum new code & surface** | **Smallest** — 1–2 composed functions in `reference_admission.py` / `query_modality.py`. | Medium — new receipt types + boundary validator. | Largest — new service class + factory. |
| **Model-free testability** | **High** — controlled synthetic registry + real admission + checked synthetic/double runtime. | High. | Medium (service mocking). |
| **P2 / P3 readiness** | **Direct** — `prepare_and_encode_image_reference` (`POINT`) and `prepare_and_encode_video_reference` (`VIDEO_WINDOW`). | Direct. | Direct. |
| **Recommendation** | **RECOMMENDED** | Rejected (unnecessary detached boundary) | Rejected (unnecessary service abstraction) |

---

## 5. Recommended Minimal Architecture (Alternative A)
Adopt a **single server-owned preparation-to-consumption operation** (`prepare_and_consume_reference_query`) that:
1. Accepts `ServerReferenceRegistry`, `expected_registry_snapshot_sha256` (server-owned), `ActivatedReferenceQuery`, `TrustedServerStartupContext` (checked runtime implementation ID, profile fingerprint, `semantic_space_id` / `video_space_id`, `generation_id` / `revision_id`), and the checked encoder seam.
2. Calls `verify_registry_snapshot(registry, expected_snapshot_sha256=...)` unconditionally.
3. Resolves and admits the actual immutable `AdmittedReferenceImage` (for `IMAGE -> POINT`) or `AdmittedReferenceVideoWindow` (for `VIDEO -> VIDEO_WINDOW`) via `reference_admission.py`.
4. Validates `runtime_implementation_id` (ordinary versioned string, e.g. `"vip07-real-eg2-runtime-v1"`, not forced to SHA-256), `profile_fingerprint`, and target space/generation compatibility.
5. Invokes the compatible `POINT` or `VIDEO_WINDOW` encoder with the exact admitted immutable bytes / `OrderedVideoWindow` and `ProcessorReceipt`.

---

## 6. Proposed Preparation-to-Consumption Interface & Authority Boundary
- **Authority Boundary:** `ActivatedReferenceQuery.executable`, caller-supplied metadata strings, `SimpleNamespace` objects, caller-supplied runtime IDs, or self-declared digests **never** authorize consumption.
- **Failure Behavior:** Any upstream failure (wrong registry snapshot, unregistered reference, wrong modality, wrong runtime/profile/space, modified source file) raises a stable, path-free error code before the encoder seam is ever invoked.

---

## 7. Model-Free Acceptance Matrix (10 Conditions)
1. Image reference reaches exactly one compatible `POINT` encoder call.
2. Video reference reaches exactly one compatible `VIDEO_WINDOW` encoder call.
3. Forged or unrelated admitted object is refused (cannot bypass server-owned admission).
4. Wrong `expected_registry_snapshot_sha256` is refused.
5. Wrong modality (`IMAGE` vs `VIDEO`) is refused.
6. Wrong checked `runtime_implementation_id`, `profile_fingerprint`, or `space_id` is refused.
7. Missing required provenance is refused.
8. Changed original file on disk is refused (digest mismatch against registered entry).
9. Valid `OrderedVideoWindow` and `ProcessorReceipt` compatibility is preserved.
10. Zero encoder invocations occur after any upstream refusal (verified by call-count instrumentation).

---

## 8. Proposed Implementation Ownership, Rejected Alternatives & Uncertainties
- **Ownership (when authorized):** `src/vip_fvs/reference_admission.py`, `src/vip_fvs/query_modality.py`, `tests/vip_fvs/unit/test_reference_consumption_integration.py`, plus `tests/vip_fvs/unit/test_eg2_runtime.py` regression.
- **Reconsideration Triggers:** If future P2/P3 requires asynchronous queued admission across process boundaries, reconsider Alternative B (typed immutable receipt).
- **Remaining Uncertainties:** `W06` remains `OPEN`; `F73-03` (42 historical `test_eg2_runtime.py` nodes) remains `NOT_OBSERVED` for Task 072.

---

## 9. Six-Cycle Iterative Refinement
- **C1 (Evidence Inventory):** Inspected `query_modality.py`, `reference_admission.py`, `local_semantic.py`, `eg2_runtime.py`, `eg2_model_loader.py`, `semantic_index.py`, `video_retrieval.py`, `video_serving.py` at `1b73df12f2589121061ee2c655b7b0fceff2f00f`.
- **C2 (Problem Grounding):** Confirmed `F73-01` (`getattr` / `SimpleNamespace` in `validate_reference_consumption`) and `F73-02` (SHA-256 runtime ID assumption vs `"vip07-real-eg2-runtime-v1"`).
- **C3 (Alternative Analysis):** Compared Alternatives A, B, and C across 9 criteria; selected Alternative A.
- **C4 (Interface Design):** Specified server-owned `prepare_and_consume_reference_query` with strict modality, runtime, profile, and space binding.
- **C5 (Adversarial Review):** Verified no `SimpleNamespace`, `ActivatedReferenceQuery.executable`, or self-declared digest can reach the encoder.
- **C6 (Model-Free Qualification):** Defined 10-condition model-free acceptance matrix with encoder call-count instrumentation.


---

## Binding Ruling 082 Amendments (`A82-01..A82-05`)
- **`A82-01`:** Composed server-owned operation with representation-specific internal routes (`POINT` vs `VIDEO_WINDOW`).
- **`A82-02`:** Reconcile `runtime_implementation_id` (`"vip07-real-eg2-runtime-v1"`), `profile_fingerprint`, `semantic_space_id`, `video_space_id`, `generation_id`, `revision_id`, and `registry_snapshot_sha256` without SHA-256 coercion.
- **`A82-03`:** Exact admitted-content consumption (immutable bytes -> bounded decoded input; `OrderedVideoFrame`/`OrderedVideoWindow`/`ProcessorReceipt`; no reopening original path).
- **`A82-04`:** P1 prepares identity-compatible embeddings only; P2/P3 index attestation and ranking remain inactive.
- **`A82-05`:** Narrow/deprecate detached `validate_reference_consumption` so it cannot authorize consumption.
