# VIP07-REAL-EG2-PRODUCT-ACTIVATION-DESIGN-044

- **Base Commit:** `b452acbcad34a6caa43f2626414fc22891d16452`
- **Trusted Qualification Receipt (Canonical SHA-256):** `bac1bfbbe40fe9706d4db079414d1e5773fa2155a6ac08e94e0302d4df199d7b`
- **Trusted Artifact Inventory SHA-256:** `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`
- **Qualified Profiles:**
  - `POINT` (`vip07-real-eg2-point-v1`): `0d218da9d6400b603a12cf21a054a1524a45a2654dc63752e9fd66d368b4115d`
  - `VIDEO_WINDOW` (`vip07-real-eg2-video-v1`): `7839b623869d64ce1c73061b6ce92e99322494368129b298f7a6155d5922c66e`

---

## 1. Work Packages (A1–A7) & Receipt-Profile Resolution

| Package | Objective & Exact Design |
|---|---|
| **A1 — Representation Admission** | Fix `decide_real_eg2_representation_admission()` in `src/vip_fvs/representation_admission.py`: instead of comparing `receipt.get("profile_fingerprint") == evidence.expected_profile_fingerprint` (which fails for `VIDEO_WINDOW` because the receipt's top-level `profile_fingerprint` is `POINT`), select the expected key from `receipt["profiles"]` by `evidence.profile.representation_kind` (`"point_profile_fingerprint"` for `POINT`, `"video_profile_fingerprint"` for `VIDEO_WINDOW`), while preserving strict `canonical_json(receipt)` SHA-256 verification against `expected_receipt_sha256`. |
| **A2 — Runtime Lifecycle** | Reuse `load_controlled_local_eg2_runtime(...)` (`src/vip_fvs/eg2_model_loader.py`) so ONE physical `SentenceTransformer` (`mps`, `bfloat16`, `local_files_only=True`) binds both `CheckedRealEG2Runtime` instances (`POINT` + `VIDEO_WINDOW`). Add a lightweight `RealEG2SessionBundle` / startup cache in `trusted_discovery_context.py` so CLI, MCP, and Desktop Bridge share one loaded model per process when real-EG2 mode is explicitly enabled. |
| **A3 — Point Activation** | Expose an explicit real-EG2 `CheckedLocalSemanticRuntime`-compatible adapter (or extend `CheckedRealEG2Runtime` / `LocalSemanticRuntimeAdapter` in `src/vip_fvs/local_semantic.py`) whose `semantic_space` binds `RealEG2Profile` (`model_identity="google/embeddinggemma-2"`, `frozen_revision=f9972ac...`, `weights_sha256`, `processor_digest`, `image_preprocessing_digest=point_profile.profile_fingerprint`, `embedding_dim=768`), keeping EG2 semantic spaces strictly disjoint from `SYNTHETIC` and historical SigLIP2 spaces. |
| **A4 — Video Activation** | Extend `src/vip_fvs/video_serving.py` and `src/vip_fvs/video_retrieval.py` to accept `CheckedRealEG2Runtime` (`is_controlled_real_runtime(runtime)`) **only** when the persisted generation's `qualification_mode == "REAL_EG2"` and `admission["decision"] == "ADMITTED"` (via an explicit real-EG2 admission path in `video_persistence.py` gated on `decide_real_eg2_representation_admission(...) == VERIFIED_REUSE`), while `CheckedSyntheticEG2Runtime` continues to require `qualification_mode == "SYNTHETIC"`. |
| **A5 — Hybrid Activation** | Extend `src/vip_fvs/hybrid_product_serving.py` (`search_admitted_points_hybrid`) to accept `CheckedRealEG2Runtime` (`representation_kind == "POINT"` and `is_controlled_real_runtime`) alongside `(CheckedLocalSemanticRuntime, CheckedSyntheticEG2Runtime)`, requiring `PointMetadataSnapshot` and `LexicalSidecar` qualification mode to match `"REAL_EG2"` instead of `SYNTHETIC_QUALIFICATION_V1` when running on real-EG2 generations. |
| **A6 — Shared Interface Activation** | Wire explicit `--real-eg2-model-root` + `--real-eg2-receipt-json` + `--expected-real-eg2-receipt-sha256` startup flags (NO ambient env fallback, NO silent fallback to synthetic) through `src/vip_fvs/cli.py`, `src/vip_fvs/trusted_discovery_context.py`, `src/vip_fvs/mcp_server.py`, `src/vip_fvs/bridge.py`, and `BridgeStartupSettings` in `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`. |
| **A7 — Verification** | Keep all synthetic tests green unchanged; add model-free unit/integration tests for A1–A6 (including `VIDEO_WINDOW` admission, cross-mode refusal, hybrid `REAL_EG2` snapshot checks, and startup flag binding) plus one bounded Stage C 3-interface real-EG2 integration check. |

---

## 2. SigLIP2 Reuse vs. Separation Analysis

- **Reuse:** `cli.py` startup no-follow file validation (`_validate_cli_input_file_nofollow`), `SemanticSpace` / `GenerationSpec` schema-v2 provenance structure, `PersistentLocalSemanticIndexEngine`, `video_persistence.py` canonical storage & `WriterLock` / `AdmittedVideoRevisionSnapshot` verification, and `BridgeLaunchConfiguration` restricted-env subprocess isolation.
- **Keep Separate (Do Not Reuse):** `_validate_real_model_space` (`cli.py:1122-1155`) and `persistent_local_index/siglip2_native.py` are bound to `SIGLIP2_BASE_PROCESSOR_ASSETS` and `PINNED_SIGLIP2_BASE_WEIGHTS_SHA256`. Real EG2 startup validation MUST use `verify_eg2_artifact_inventory(...)` (`eg2_model_loader.py`) and `decide_real_eg2_representation_admission(...)` (`representation_admission.py`) rather than modifying SigLIP2 constants.

---

## 3. Exact Affected Paths & Dependency Order

1. **Step 1 (A1):** `src/vip_fvs/representation_admission.py`, `tests/vip_fvs/unit/test_representation_admission.py`
2. **Step 2 (A2, A3):** `src/vip_fvs/local_semantic.py`, `src/vip_fvs/eg2_model_loader.py`, `tests/vip_fvs/unit/test_local_semantic.py`
3. **Step 3 (A4, A5):** `experiments/persistent_local_index/video_persistence.py`, `src/vip_fvs/video_retrieval.py`, `src/vip_fvs/video_serving.py`, `src/vip_fvs/hybrid_product_serving.py`, `tests/vip_fvs/unit/test_video_serving.py`, `tests/vip_fvs/unit/test_hybrid_retrieval.py`
4. **Step 4 (A6, A7):** `src/vip_fvs/trusted_discovery_context.py`, `src/vip_fvs/cli.py`, `src/vip_fvs/mcp_server.py`, `src/vip_fvs/bridge.py`, `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`, `tests/vip_fvs/integration/test_real_eg2_product_activation.py`

---

## 4. Proposed Acceptance Matrix

| ID | Acceptance Criterion |
|---|---|
| **PA-01** | `decide_real_eg2_representation_admission` admits **both** `POINT` (`0d218da9...`) and `VIDEO_WINDOW` (`7839b623...`) against canonical receipt digest `bac1bfbb...` |
| **PA-02** | `CheckedRealEG2Runtime` + `REAL_EG2` generation cannot mix with `SYNTHETIC` or SigLIP2 generations (`INCOMPATIBLE` / `VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE`) |
| **PA-03** | One physical `SentenceTransformer` load serves both `POINT` and `VIDEO_WINDOW` queries in `trusted_discovery_context` |
| **PA-04** | `video_serving.search_admitted_video` and `hybrid_product_serving.search_admitted_points_hybrid` serve admitted `REAL_EG2` generations while preserving all `SYNTHETIC` guards |
| **PA-05** | CLI, MCP, and Desktop Bridge bind real-EG2 startup flags explicitly with no ambient env fallback and no silent synthetic fallback |
| **PA-06** | Existing synthetic regression suites remain green |

---

## 5. Rejected Alternatives & Reconsideration Triggers

- **Rejected:** Widening `CheckedSyntheticEG2Runtime` or loosening `SYNTHETIC` checks in `video_serving.py` / `hybrid_product_serving.py`. *Trigger to reconsider:* None; synthetic/real separation is a core safety invariant.
- **Rejected:** Introducing 3 separate model loaders for CLI, MCP, and Desktop Bridge. *Trigger to reconsider:* Only if future multi-model serving requires out-of-process model daemons.
- **Rejected:** Reusing SigLIP2 `_validate_real_model_space`. *Trigger to reconsider:* None; processor/tokenizer asset sets differ fundamentally.

---

## 6. Minimal Actual-Runtime Integration Test & Stage C Authorization

- **Model-Free Implementation (A1–A6):** Can be implemented and verified completely model-free using injected `SentenceTransformer`-compatible test doubles and existing synthetic suites.
- **Stage C Actual-Runtime Verification (Requires Separate Bounded Grant After A1–A6):**
  - 1 bounded 3-interface (`CLI` + `MCP` + `Desktop Bridge`) smoke run on the existing local `embeddinggemma-2` assets (`<= 1` load per subprocess or shared bridge, `<= 12` synthetic inputs, `<= 60 s` supervised watchdog, `6 GiB` RSS / `8 GiB` MPS driver thresholds, zero real archive media, zero downloads).
