# WP-NT-3 — Grounded Visual RAG Implementation Plan

- **Task**: `VIP07-WP-NT3-GROUNDED-VISUAL-RAG-IMPLEMENTATION-PLAN-060`
- **Date**: `2026-12-06`
- **Parent Checkpoint**: `793dc31b82d6f485f159027eefbc5105ee96a5df`
- **Governing Design**: [WP-NT-3 Grounded Visual RAG Design](../specs/2026-12-06-vip-wp-nt3-grounded-visual-rag-design.md) (Architecture B + Amendments `A60-01..A60-05`)
- **Execution Mode**: Single Antigravity agent, single model; strict TDD (`RED -> GREEN -> REFACTOR`); model-free synthetic verification only (0 new model loads, 0 raw media decoding, 0 external provider calls).
- **Status**: `ADMITTED_WITH_C61_CLARIFICATIONS` (`NT3-P1` & `NT3-P2` implemented under `VIP07-WP-NT3-GROUNDED-VISUAL-RAG-CORE-061`; `NT3-P3..NT3-P5` pending core acceptance)

## 0. Binding Execution Clarifications (`C61-01` through `C61-05`)
- **`C61-01`**: `PointCandidateIdentity` and `VideoWindowCandidateIdentity` require explicit `RationalTimebase(num, den)` and `coordinate_domain`; `verify_temporal_attribution` forbids cross-timebase bare integer comparison and `+1` POINT interval manufacturing.
- **`C61-02`**: `NativePtsFrameBindingManifest` requires an independently supplied `expected_manifest_sha256` commitment and `O_NOFOLLOW` verification; `binding_eligible` remains `False`.
- **`C61-03`**: Trusted session retrieval history (`AVAILABLE`) vs stateless candidate lookup (`retrieval_history_status="NOT_OBSERVED"`, `rank=None`, `rrf_score=None`); client-supplied ranks/scores are ignored.
- **`C61-04`**: `ServerDisclosureContext` is server-side only; `METADATA_ONLY` / `PROTECTED_ARCHIVE` / `EXTERNAL_CLOUD_AI` deny image byte reads before `fstat`/read.
- **`C61-05`**: Hard ceilings `4` candidates, `4` frames/candidate (6-tile `CONTACT_SHEET`/`FILMSTRIP` refused), `16` total frames, `2 MiB` raw, `3 MiB` base64 (per-artifact sum), `128 KiB` metadata, `4 MiB` serialized response; bounded `os.read(fd, max_bytes + 1)` after `fstat`.

---

## 1. Binding Amendment Contracts (`A60-01` through `A60-05`)

1. **`A60-01` — Source-Context Previews vs Candidate-Bound Native-PTS Visual Evidence**:
   - Existing `src/vip_fvs/preview_catalog.py` (`CONTACT_SHEET`, `FILMSTRIP`) produces 6-sample `320px` JPEG artifacts (`MAX_CACHED_PREVIEW_BYTES = 40 KiB`) with `sampling_policy_id="uniform-requested-offset-v1"` (`timing_basis="REQUESTED_OFFSETS_NOT_NATIVE_PTS"`).
   - Therefore, artifacts resolved via `preview_catalog.resolve_cached_preview(...)` MUST be labeled `evidence_scope="SOURCE_CONTEXT_ONLY"`, `timing_basis="REQUESTED_OFFSETS_NOT_NATIVE_PTS"`, `frame_count=6` (never counted as 1 frame!).
   - Candidate-bound visual evidence MUST use a minimal, read-only **Synthetic Native-PTS Artifact Binding** (`NativePtsFrameBinding`, `evidence_scope="CANDIDATE_BOUND_NATIVE_PTS"`, `timing_basis="SOURCE_NATIVE_PTS"`, `frame_count=1` per bound frame) verified against `source_revision_id`, `stream_index`, `source_sha256`, `artifact_sha256`, and native `sample_pts` / `[start_pts, end_pts_exclusive)` containment.
   - When native binding is absent, candidate-specific visual observation MUST report `observation_status="NOT_OBSERVED"`, `evidence_class=None`, `abstention_reasons=["CANDIDATE_NATIVE_FRAME_UNBOUND"]`.
2. **`A60-02` — Candidate Identity Across Stateful & Stateless Interfaces**:
   - **Never** trust client-supplied `rank` or `score` as authenticated retrieval evidence.
   - **MCP / Bridge (session-scoped)**: Accept either `candidate_ref` (via `discovery_service.resolve_candidate_reference`) OR an explicit trusted **Candidate Lookup Key**:
     - `POINT`: `(generation_id, semantic_space_id, point_key, source_revision_id, occurrence_id, source_sample_pts, selected_stream_index)` verified directly against the admitted `point_index` SQLite + `point_metadata_snapshot` + `manifest`.
     - `VIDEO_WINDOW`: `(generation_id, revision_id, video_space_id, profile_fingerprint, window_fingerprint, source_sha256, selected_stream_index, start_pts, end_pts_exclusive, occurrence_id)` verified directly against the admitted `video_index` generation + admission receipt.
   - **CLI (stateless)**: Uses the explicit Candidate Lookup Key (`--point-key` / `--window-fingerprint` + `--generation-id` + `--revision-id` etc.) resolved against the on-disk admitted index, without requiring a persistent reference-management database.
3. **`A60-03` — Canonical Evidence Taxonomy**:
   - `NOT_OBSERVED` is strictly an `observation_status` / availability marker, **never** `evidence_class`.
   - Unavailable artifacts: `{"availability": "UNAVAILABLE", "evidence_class": null, "observation_status": "NOT_OBSERVED", "abstention_reasons": [...]}`.
   - Server emits only `MATCHED` (verified index/lexical provenance) and `MEASURED` (verified file/digest/byte/PTS properties), never `VISUALLY_OBSERVED`.
4. **`A60-04` — Default-Deny Disclosure Boundary**:
   - Introduce `DisclosurePolicy` / `DisclosureDecision` separating retrieval permission from byte transmission:
     - `SYNTHETIC_LOCAL_TEST_CLIENT`: allows metadata + cached artifact bytes (`image_bytes_allowed=True`).
     - `METADATA_ONLY`: allows candidate metadata + `MEASURED` digests (`image_bytes_allowed=False`, `observation_status="NOT_OBSERVED"`, `abstention_reasons=["DISCLOSURE_NOT_AUTHORIZED"]`).
     - `PROTECTED_ARCHIVE` / `EXTERNAL_CLOUD_AI`: **default-deny** (`DISCLOSURE_NOT_AUTHORIZED`).
5. **`A60-05` — Deterministic, Verifiable Resource Limits**:
   - Hard ceilings per request: `max_candidates=4`, `max_frames_per_candidate=4`, `max_total_raw_bytes=2_097_152` (2 MiB), `0` model loads, `0` media decoding, `0` provider calls.
   - **Deterministic Budget-Exhaustion Policy**:
     - Exceeding `max_candidates` (> 4) or requesting `max_frames_per_candidate` > 4 (including requesting a 6-tile `CONTACT_SHEET` under `max_frames_per_candidate=4` without `allow_source_context_6_tile=False`? No: a 6-tile `CONTACT_SHEET` has `frame_count=6 > 4`, so it is **refused** with `VISUAL_RAG_BUDGET_EXCEEDED` unless `max_frames_per_candidate` is within `<= 4`—actually since `max_frames_per_candidate` hard ceiling is `4`, a 6-tile sheet is refused by default unless explicitly split/not exceeding 4 frames, or we enforce `frame_count <= 4` strictly!).
     - Pre-read byte check: inspect file size via `fstat` on the safely opened `O_NOFOLLOW` fd **before** reading bytes or base64-encoding; if `cumulative_raw_bytes + file_size > max_total_raw_bytes`, fail closed with `VISUAL_RAG_BUDGET_EXCEEDED`.
     - Separately report `raw_bytes`, `base64_bytes` (`((raw_bytes + 2) // 3) * 4`), `metadata_bytes`, and `observed_frame_count`.

---

## 2. Work Packages (`NT3-P1` through `NT3-P5`)

### `NT3-P1` — Candidate and Artifact Identity, Disclosure & Budget Contracts
- **Owner**: Single Antigravity agent | **Dependencies**: Stage C qualified substrate (`be7bcc28`)
- **Target File**: `src/vip_fvs/visual_rag_contracts.py` (new module, pure dataclasses & validators)
- **Reuse**:
  - `src/vip_fvs/preview_cache.py`: `PreviewCacheIdentity`, `preview_configuration_digest`, `_SHA256`
  - `src/vip_fvs/eg2_runtime.py`: `OrderedVideoWindow`, `OrderedVideoFrame`
- **Deliverables**:
  - `PointCandidateIdentity`, `VideoWindowCandidateIdentity` (verified lookup keys, no client-supplied rank/score trusted).
  - `NativePtsFrameBinding` (`source_revision_id`, `source_sha256`, `stream_index`, `sample_pts`, `timebase_num`, `timebase_den`, `artifact_sha256`, `relative_path`, `width`, `height`, `mime_type`) + manifest loader with `O_NOFOLLOW` containment.
  - `DisclosureScope` (`METADATA_ONLY`, `SYNTHETIC_LOCAL_TEST_CLIENT`, `PROTECTED_ARCHIVE`, `EXTERNAL_CLOUD_AI`) and `DisclosurePolicy.authorize(...)` (default-deny).
  - `VisualRagBudget` (`max_candidates=4`, `max_frames_per_candidate=4`, `max_total_raw_bytes=2_097_152`) + deterministic `BudgetAccountant`.
- **Planned Test File**: `tests/vip_fvs/unit/test_visual_rag_contracts.py`
- **RED -> GREEN Command**:
  `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_visual_rag_contracts.py -v`

### `NT3-P2` — Shared Evidence Resolver (`src/vip_fvs/visual_rag_evidence.py`)
- **Owner**: Single Antigravity agent | **Dependencies**: `NT3-P1`
- **Target File**: `src/vip_fvs/visual_rag_evidence.py` (new shared core module)
- **Reuse**:
  - `src/vip_fvs/discovery_service.py`: `resolve_candidate_reference`, `DiscoveryExecutionContext`
  - `src/vip_fvs/preview_catalog.py`: `resolve_cached_preview` (explicitly tagged `SOURCE_CONTEXT_ONLY`, `frame_count=6`)
  - `src/vip_fvs/source_adapter.py`: `_open_parent_dir_nofollow`, `_read_regular_file_bytes`
  - `src/vip_fvs/hybrid_product_serving.py` / `src/vip_fvs/video_serving.py` / `persistent_local_index`: authoritative index lookup for `POINT` and `VIDEO_WINDOW`
- **Deliverables**:
  - `inspect_visual_evidence(context, request, *, disclosure_policy) -> VisualEvidenceBundle`
  - Verifies candidate existence & trust in admitted index (ignoring any client-supplied score/rank), verifies `source_sha256`, `stream_index`, and PTS/interval containment (`start_pts <= sample_pts < end_pts_exclusive` for `VIDEO_WINDOW`; exact `source_sample_pts` for `POINT`).
  - Separates `CANDIDATE_BOUND_NATIVE_PTS` vs `SOURCE_CONTEXT_ONLY` vs `UNAVAILABLE` (`evidence_class=None`, `observation_status="NOT_OBSERVED"`).
  - Enforces `O_NOFOLLOW` + `fstat` byte check before reading or base64 encoding.
- **Planned Test File**: `tests/vip_fvs/unit/test_visual_rag_evidence.py`
- **RED -> GREEN Command**:
  `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_visual_rag_evidence.py -v`

### `NT3-P3` — Three-Interface Integration (MCP, Desktop Bridge, CLI)
- **Owner**: Single Antigravity agent | **Dependencies**: `NT3-P2`
- **Target Files**:
  - `src/vip_fvs/mcp_tools.py`: add `build_inspect_visual_evidence_tool(...)` and safe error codes (`VISUAL_RAG_BUDGET_EXCEEDED`, `DISCLOSURE_NOT_AUTHORIZED`, `CANDIDATE_IDENTITY_UNVERIFIED`, `VISUAL_EVIDENCE_OUT_OF_WINDOW`, `VISUAL_EVIDENCE_STREAM_MISMATCH`, `VISUAL_EVIDENCE_DIGEST_MISMATCH`).
  - `src/vip_fvs/mcp_server.py`: register `inspect_visual_evidence` tool; return `[TextContent, *ImageContent]` when `include_images=True` and `disclosure_policy` permits.
  - `src/vip_fvs/bridge.py`: add `inspect_visual_evidence` operation in `_ALLOWED_OPERATIONS` / `handle_line` returning the identical bundle + bounded `preview_bytes_base64`.
  - `src/vip_fvs/cli.py`: add `inspect-visual-evidence` subcommand accepting stateless candidate identity flags and outputting canonical JSON.
- **Planned Test File**: `tests/vip_fvs/integration/test_visual_rag_interfaces.py`
- **RED -> GREEN Command**:
  `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/integration/test_visual_rag_interfaces.py -v`

### `NT3-P4` — Grounding, Taxonomy & Abstention Verification
- **Owner**: Single Antigravity agent | **Dependencies**: `NT3-P2`, `NT3-P3`
- **Target File**: `tests/vip_fvs/unit/test_visual_rag_grounding.py`
- **Deliverables**:
  - Verifies `NOT_OBSERVED` is never placed in `evidence_class`.
  - Verifies unavailable/metadata-only/source-context responses emit `observation_status="NOT_OBSERVED"` for candidate-specific visual content and `can_claim_interval_continuity=False`, `can_claim_exact_edit_boundary=False`, `can_claim_visual_content_without_inspection=False`.
  - Verifies server never emits `VISUALLY_OBSERVED`.

### `NT3-P5` — Integrated Model-Free Acceptance & Decisive Negative Challenges
- **Owner**: Single Antigravity agent | **Dependencies**: `NT3-P1`..`NT3-P4`
- **Target File**: `tests/vip_fvs/integration/test_visual_rag_acceptance.py`
- **Deliverables**:
  - Full 3-interface parity test (CLI == MCP == Bridge on synthetic `POINT` + `VIDEO_WINDOW` fixtures, verifying raw/base64/metadata byte accounting and SHA-256 reconciliation).
  - Preservation of existing Stage-C search contracts (`search_hybrid`, `search_video` unchanged).
  - All 8 decisive negative challenges:
    1. **Mismatched source digest**: `source_sha256` mismatch -> fails closed (`VISUAL_EVIDENCE_DIGEST_MISMATCH`).
    2. **Incorrect stream**: `stream_index` mismatch -> fails closed (`VISUAL_EVIDENCE_STREAM_MISMATCH`).
    3. **Out-of-window frame**: `sample_pts` outside `[start_pts, end_pts_exclusive)` -> fails closed (`VISUAL_EVIDENCE_OUT_OF_WINDOW`).
    4. **Stale generation**: non-active or mismatched `generation_id` / `revision_id` -> fails closed (`CANDIDATE_IDENTITY_UNVERIFIED`).
    5. **Untrusted retrieval provenance**: client-supplied `rank`/`score` ignored or rejected; only index-verified provenance emitted.
    6. **Missing disclosure authorization**: `METADATA_ONLY` / `PROTECTED_ARCHIVE` / `EXTERNAL_CLOUD_AI` -> refuses byte transmission (`DISCLOSURE_NOT_AUTHORIZED`).
    7. **Composite-preview frame counting**: 6-tile `CONTACT_SHEET` counted as `frame_count=6 > 4` -> refused under 4-frame budget (`VISUAL_RAG_BUDGET_EXCEEDED`), never counted as 1 frame.
    8. **Transport-budget overflow**: `> 4` candidates or `> 2 MiB` raw bytes -> refused before reading/encoding (`VISUAL_RAG_BUDGET_EXCEEDED`).
- **Combined Verification Command**:
  `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest tests/vip_fvs/unit/test_visual_rag_contracts.py tests/vip_fvs/unit/test_visual_rag_evidence.py tests/vip_fvs/unit/test_visual_rag_grounding.py tests/vip_fvs/integration/test_visual_rag_interfaces.py tests/vip_fvs/integration/test_visual_rag_acceptance.py tests/vip_fvs/unit/test_lexical_sidecar.py tests/vip_fvs/unit/test_local_semantic.py -v`

---

## 3. Bounded Remediation & Escalation Rules

- Strict TDD: every work package (`NT3-P1..P5`) writes failing tests first (`RED`), implements the minimal code (`GREEN`), and runs focused verification before advancing.
- Maximum **3** repair attempts per load-bearing root-cause family; on exhaustion, preserve failure evidence and report to the Principal Architect.
- No production-source edits until this plan is admitted by Architect ruling.
- No real-archive media access, no new model loads/downloads, no external provider calls, and no canonical `main` modifications.
