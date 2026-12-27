# M2 Bridge, Desktop Workspace & Hybrid/Personal Serving Completion Evidence (`VIP-ANTIGRAVITY-PRODUCT-COMPLETION-03`)

**Milestone:** `M2` (`m2-bridge`) — Desktop Workspace, Bridge Serving, Preview Cache, Collections & Personal/Workspace Differential (`D11`, `D12`, `D13`, `D21`, plus `R11-B` fixes)  
**Worktree:** `/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/antigravity_vip_completion_03`  
**Branch:** `antigravity/vip-teamwork-completion-03` (base `61c4593377614018dbfa9a78562aff350d402460`)  
**Python Runtime:** `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (`Python 3.13.18`)  
**Scope:** Synthetic/generated fixtures only (`--fake-embedder`), zero real media, zero model downloads, zero external cloud egress, zero Personal Local authority issuance.

---

## 1. `R11-B` Fixes Implemented

### 1.1 `DesktopWorkspace` v1 Manifest Occurrence Resolution & `collection_seek_request` Hardening (`src/vip_fvs/desktop_workspace.py`)
- **Fixes:**
  - Updated `_occurrence_id`, `_resolved_manifest_occurrences`, `library`, `media_source_metadata`, `_catalog_context`, and `_media_metadata_lookup` to consistently resolve verified `occurrence_id` values across both v1 (`source_manifest.json` / `InventoryPayload`) and v1.1 manifests, marking duplicate occurrences as `AMBIGUOUS` in `library` and refusing ambiguous `media_source_metadata`.
  - Hardened `collection_seek_request` to fail closed with `SOURCE_SEEK_UNAVAILABLE` if `revision_id` matches != 1 manifest entry (including conflicting `selected_stream_index` under the same `revision_id`), if `occurrence_matches` != 1, or if `math.gcd(timebase_num, timebase_den) != 1` (e.g. non-reduced `2/60` on either `POINT` or `WINDOW` selections), while preserving valid negative signed `Int64` PTS values (`-4..<10`, `1/30`).
- **Verification:** `test_desktop_workspace_resolves_v1_manifest_occurrence_ids_consistently` (`tests/vip_fvs/unit/test_media_catalog_projection.py`), `test_desktop_bridge_generated_discovery_preview_and_selection_lifecycle` and `test_d12_d13_d21_bridge_refusals_window_matrix_hybrid_and_differential` (`tests/vip_fvs/integration/test_personal_local_bridge.py`).

### 1.2 `search_admitted_points_hybrid` `candidate_ref` Binding & Serialization (`src/vip_fvs/hybrid_product_serving.py`)
- **Fix:** Registered transient `candidate_ref` bindings in `effective_context.reference_store` for both dense+lexical (`HYBRID`) and lexical-only (`SPARSE_ONLY`) verified point hits (preserving `binding_eligible=False`, `candidate_type="POINT"`, `source_availability`, `preview_availability`, and opaque `generation_ref` / `semantic_space_ref` / `source_revision_ref` / `source_occurrence_ref`), enabling downstream `candidate_detail`, `source_playback`, `cached_preview`, `similarity`, and `collection_add_candidate` flows.
- **Verification:** `test_search_admitted_points_hybrid_binds_candidate_ref_for_hybrid_and_lexical_only_points` (`tests/vip_fvs/unit/test_hybrid_product_serving.py`) and `test_d12_d13_d21_bridge_refusals_window_matrix_hybrid_and_differential` (`tests/vip_fvs/integration/test_personal_local_bridge.py`).

### 1.3 `PersonalCollectionWorkspace` Provenance, Evidence-Class & Reduced-Timebase Validation (`src/vip_fvs/personal_delivery.py`)
- **Fixes:**
  - Replaced synthesized `personal-library:...` query fallback, silent `rank=1` clamping, and hardcoded `"VISUALLY_OBSERVED"` override in `PersonalCollectionWorkspace.add_window_reference` with strict validation (`COLLECTION_WINDOW_REFERENCE_INVALID`) requiring non-empty bounded `query` without NUL, bounded positive integer `rank`, an approved `evidence_class` in `_EVIDENCE_CLASSES`, positive reduced timebase (`timebase_num > 0`, `timebase_den > 0`, `math.gcd(timebase_num, timebase_den) == 1`), and `end_pts_exclusive > start_pts` (preserving negative `start_pts`).
  - Hardened sibling `PersonalCollectionWorkspace.collection_seek_request` to enforce the same reduced-timebase and `end_pts_exclusive > start_pts` invariants (`SOURCE_SEEK_UNAVAILABLE`).
- **Verification:** `test_personal_collection_workspace_requires_provenance_and_approved_evidence_class` (`tests/vip_fvs/unit/test_media_window_collections.py`), plus aligned `collection_add_window` caller provenance (`query`, `rank`, `evidence_class="MATCHED"`) in `tests/vip_fvs/integration/test_personal_library_generated.py` and `tests/vip_fvs/integration/test_rc02_end_to_end_generated.py`.

---

## 2. Milestone Criteria Closed (`D11`, `D12`, `D13`, `D21`)

### 2.1 `D11` — Library Browsing, >50-Row Paging & State Distinction
- Verified `media_catalog` and `library` >50-row pagination (105 declared entries over 50/50/5 pages via `BridgeServer`, and 65 entries over 50/15 pages via `library_catalog`), distinguishing zero-source manifests (`declared_count=0`, `source_count=0`) from populated unindexed manifests (`index_counts={"UNVERIFIED": 105}`, `index_evidence_state="NOT_VERIFIED"`) and `UNPUBLISHED` personal libraries (`items=[]`).
- **Evidence:** `test_d11_bridge_over_50_row_paging_and_missing_index_vs_zero_state` (`tests/vip_fvs/integration/test_media_daily_use_bridge.py`), `test_d11_personal_surface_unindexed_vs_offline_and_library_catalog_paging` (`tests/vip_fvs/unit/test_personal_catalog_surface.py`).

### 2.2 `D12` — Cached Preview Refusals & Offline Source Cached Viewing
- Verified `resolve_cached_preview`, `cached_preview`, and `cached_preview_identity`:
  - Missing preview kind (`FILMSTRIP`) returns `CACHED_PREVIEW_UNAVAILABLE` (`PreviewDisposition.MISSING`).
  - Corrupt preview artifact bytes (`sha256` mismatch) and corrupt `catalog.json` digest are refused (`CACHED_PREVIEW_UNAVAILABLE` / `PreviewDisposition.STALE`) and `library` reports `preview_availability == "UNAVAILABLE"`.
  - When original source bytes are offline/renamed, `source_playback` and `source_identity_playback` fail closed with `SOURCE_PLAYBACK_UNAVAILABLE` while `cached_preview` and `cached_preview_identity` continue serving verified cached bytes.
- **Evidence:** `test_d12_corrupt_and_missing_preview_catalog_are_refused` (`tests/vip_fvs/unit/test_preview_cache.py`), `test_d12_d13_d21_bridge_refusals_window_matrix_hybrid_and_differential` (`tests/vip_fvs/integration/test_personal_local_bridge.py`).

### 2.3 `D13` — `WINDOW` Reference Lifecycle & Negative Validity Matrix
- Verified end-to-end `search_personal_local_library` -> `media_accept_snapshot` (unacknowledged `collection_add_window` refused with `COLLECTION_WINDOW_HIT_UNACKNOWLEDGED`) -> `collection_add_window` -> cold reopen -> `collection_seek_request` (`OK`) -> negative validity matrix (`SOURCE_SEEK_UNAVAILABLE` on swapped `revision_id`, ambiguous `occurrence_id`, conflicting `selected_stream_index` under the same `revision_id`, and tampered original source bytes) -> `collection_remove_window` -> empty `collection_list_references` -> refused post-removal `collection_seek_request`.
- **Evidence:** `test_d12_d13_d21_bridge_refusals_window_matrix_hybrid_and_differential` (`tests/vip_fvs/integration/test_personal_local_bridge.py`).

### 2.4 `D21` — Workspace vs. Personal Local Differential & Ordinary Startup Composition
- Verified Workspace-only vs. Personal-fixture `BridgeServer` differential, forged/stale `candidate_ref` refusal (`DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED`), `STALE` / `INCOMPATIBLE` index binding states, and missing playback-policy refusal (`UNAVAILABLE`).
- Verified ordinary `python -m vip_fvs.bridge` subprocess startup composition (`test_d21_ordinary_bridge_cli_startup_composition_and_reopen_only_personal_local`):
  - Minimal Workspace startup (`--fake-embedder` without Personal Local flags, hybrid config, or playback policy) serves `index_manager`, `library`, and `search`, while failing closed cleanly on `search_hybrid` (`HYBRID_SEARCH_UNCONFIGURED`), `search_personal_local` (`PERSONAL_LOCAL_SESSION_UNAVAILABLE`), `search_personal_local_library` (`PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE`), and `source_identity_playback` (`SOURCE_PLAYBACK_UNAVAILABLE`).
  - Hybrid-configured Workspace startup enables `search_hybrid` while keeping Personal Local unavailable.
  - Incomplete/missing Personal Local startup records exit `2` (`BRIDGE_STARTUP_FAILED:PERSONAL_LOCAL_LIBRARY_AUTHORIZATION_FILE_UNAVAILABLE`) with strictly reopen-only semantics and zero auth/session file issuance.
- **Evidence:** `test_d12_d13_d21_bridge_refusals_window_matrix_hybrid_and_differential` and `test_d21_ordinary_bridge_cli_startup_composition_and_reopen_only_personal_local` (`tests/vip_fvs/integration/test_personal_local_bridge.py`).

---

## 3. Verification Commands & Counts

| Check | Command | Outcome |
|---|---|---|
| Full M2 Python unit & integration suite | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -B -m pytest -q tests/vip_fvs/unit/test_media_catalog_projection.py tests/vip_fvs/unit/test_preview_cache.py tests/vip_fvs/unit/test_media_window_collections.py tests/vip_fvs/unit/test_source_playback_policy.py tests/vip_fvs/unit/test_multi_source_attribution.py tests/vip_fvs/unit/test_hybrid_product_serving.py tests/vip_fvs/unit/test_personal_catalog_surface.py tests/vip_fvs/integration/test_media_daily_use_bridge.py tests/vip_fvs/integration/test_personal_local_bridge.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py` | `163 passed` (`16.92s`) |
| Personal delivery recovery regression (read-only check) | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -B -m pytest -q tests/vip_fvs/unit/test_personal_delivery_recovery.py` | `20 passed` (`2.73s`) |
| Generated Personal Library & RC02 E2E integration suites | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -B -m pytest -p no:cacheprovider -q tests/vip_fvs/integration/test_personal_library_generated.py tests/vip_fvs/integration/test_rc02_end_to_end_generated.py` | `16 passed` (`8.49s`) |
| Diff hygiene | `git diff --check` | Exit `0` (clean) |
