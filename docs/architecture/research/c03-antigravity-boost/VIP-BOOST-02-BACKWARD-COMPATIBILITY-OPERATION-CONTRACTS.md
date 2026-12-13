# VIP-ANTIGRAVITY-BOOST-02: Independent Backward Compatibility and Operation Contract Research

**Document ID:** `VIP-BOOST-02-BACKWARD-COMPATIBILITY-OPERATION-CONTRACTS`  
**Research Baseline Commit:** `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (Tree: `40926d236c09ec751d6f327bc38078c7ce319cb1`)  
**Target Branch:** `codex/vip-uni-c03-impl-033-20261213`  
**Research Branch:** `research/vip-antigravity-boost-02`  
**Mode & Safety Boundary:** Strictly read-only static source-code investigation and external literature review with documentation-only publication. No product source files, tests, dependencies, or governance records were modified. No builds, child processes, operational tests, protected-media workflows, or model inference were executed.

---

## 1. Executive Summary

An independent, end-to-end static audit of all **24** Python bridge operations in `src/vip_fvs/bridge.py` (`BridgeServer._dispatch`) and every Swift caller, validator, decoder, and presentation model in `apps/macos/VIPDesktop/Sources/` at rejected candidate `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` **confirms the known P0 backward-compatibility defect (CI-01)** and uncovers **10 additional confirmed incompatibilities (CI-02 through CI-11)** plus **5 suspected/latent incompatibilities (SI-01 through SI-05)**.

### Key Conclusions

1. **P0 Backward-Compatibility Defect Confirmed (`CI-01`):** The operation identifier `source_identity_playback` is overloaded across two distinct contracts:
   - **Legacy Library Playback** (`DiscoveryModel.playLibrarySource`, `VIPDesktopApp.swift:2195-2235`, and `PythonBridge.sourceIdentityPlayback(occurrenceID:)`, `VIPDesktopApp.swift:898-900`), which sends only `{"occurrence_id": ...}`.
   - **Aggregate Personal Local Playback** (`PythonBridgePersonalLocalDiscoveryClient.playOriginalSource`, `VIPDesktopApp.swift:561-574`, and `PythonBridge.sourceIdentityPlayback(occurrenceID:sourceRevisionID:settings:)`, `VIPDesktopApp.swift:902-906`), which sends both `occurrence_id` and `source_revision_id`.
   
   The unchanged Python backend (`src/vip_fvs/bridge.py:484-492, 755-778`) intentionally supports both forms. However, commit `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` added an unconditional check in `PythonBridge.exchangeOnController` (`VIPDesktopApp.swift:1026-1033`) requiring `arguments["source_revision_id"] as? String` for *every* `source_identity_playback` exchange. Consequently, every legacy Library playback request executes on Python (including full-file SHA-256 rehash and policy verification), succeeds with `status: "OK"`, and is then rejected in Swift with `BridgeError.invalidPayload`. Because `isBridgeCorruption(.invalidPayload)` is `true` (`VIPDesktopApp.swift:1085`), `withConfigurationBoundExchange` invokes `quarantineIfCorrupt` (`VIPDesktopApp.swift:984-999, 1061-1081`), **killing the healthy Python child process**, destroying all live transient `candidate_ref` handles in `DiscoveryExecutionContext`, and misreporting `"Source unavailable or playback policy refused."` to the user.

2. **Additional High-Severity Contract Defects (`CI-02`, `CI-03`):**
   - **CI-02 (P1 / High):** Valid outer `NO_MATCH` responses across `search`, `search_video`, `search_video_v2`, and `similarity`, as well as hybrid `ABSTAIN` (normalized to outer `NO_MATCH` at `bridge.py:218-219`), are routed into failure handlers in `DiscoveryModel` (`VIPDesktopApp.swift:1637-1643, 1686-1691, 1759-1772`), marking the search failed, clearing `resultOrigin`, and erasing `hybridTerminology` and `hybridLexicalState`.
   - **CI-03 (P1 / High):** `decodePersonalLocalPlaybackResponse` (`VIPDesktopApp.swift:489`) throws non-corrupt `BridgeError.transportFailure("OK")` when `envelope.status == "OK"` and `result` is missing (with `error_code == nil`), allowing a malformed `OK` envelope to bypass transport-corruption quarantine.

3. **Medium-Severity Contract & Protocol Hardening Defects (`CI-04` through `CI-11`):**
   - Uncaught `LocalV2SessionError` (`ValueError` subclass) in `search_video_v2` rewritten to `BRIDGE_REQUEST_INVALID` (`CI-04`).
   - Capability/fingerprint drift across `BridgeServer.operations`, `index_manager.capabilities`, and `_startup_config_fingerprint` (`CI-05`).
   - Redundant double decoding and triple digest validation in `PersonalLocalDiscoveryModel` + production-unreachable `UNAVAILABLE`/`ERROR` model branches (`CI-06`).
   - Explicit `"source_revision_id": null` silently bypassing revision pinning in Python `source_identity_playback`, plus missing type check on `occurrence_id` (`CI-07`).
   - Contradictory envelopes (`status == "OK"` with non-nil `error_code`) bypassing quarantine (`CI-08`).
   - `BRIDGE_HANDLER_RESPONSE_INVALID` omitted from `handle_line`'s allowlist and silently rewritten to `BRIDGE_REQUEST_INVALID` (`CI-09`).
   - Post-wire client-argument validation in `exchangeOnController` executing backend work before throwing `.invalidPayload` and falsely quarantining a healthy child (`CI-10`).
   - Weak response validation in legacy `playLibrarySource` omitting `envelope.status == "OK"`, `occurrence_id`, `occurrence_identity_state`, `custody_state`, and absolute-path checks (`CI-11`).

4. **Recommended Architecture (Smallest Reliable Solution):** Adopt **Option A (Explicit Typed Request Variants via a sealed Swift `BridgeOperationRequest` enum)** paired with **Option C (Centralized Single-Pass Operation-Specific Response Validation/Decoding at the Typed Boundary)** and **lightweight Option E (Shared Cross-Language Golden JSONL Contract Fixtures)**, plus four minimal, wire-compatible Python hardening fixes (`CI-04`, `CI-05`, `CI-07`, `CI-09`). This separates legacy occurrence-only playback from aggregate exact-pair playback at compile time without weakening aggregate identity invariants, without changing `protocol_version: 1`, and without introducing external schema-codegen frameworks.

---

## 2. Verified Repository Identity

All repository metadata, commit SHAs, tree SHAs, ancestry relationships, and diff statistics were verified directly via `git` against `https://github.com/Centaurioun/video-intelligence-pipeline.git`:

| Reference Role | Commit SHA | Tree SHA | Verified Subject / Notes |
|---|---|---|---|
| **Exact Rejected Candidate** | `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` | `40926d236c09ec751d6f327bc38078c7ce319cb1` | `fix: bind desktop bridge operations to session custody` (matches `origin/codex/vip-uni-c03-impl-033-20261213`) |
| **Immediate Predecessor** | `46c43274a01526a862cd77721b0e4daae13135e2` | `c0d0c640ac5d4852234ca62a6857830fdab74b3d` | `fix: bind desktop bridge lifecycle and capability` |
| **Intermediate Commit** | `4e3a21543f158d992fc753a06d672075444eaab7` | *(verified ancestor)* | `fix(vipdesktop): bind discovery capability to accepted searches` |
| **Original C03 Checkpoint** | `0b05a9447904116b407142be100eb3bec0abfb23` | `2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5` | `feat(vip): bind personal local library search bridge` |
| **Accepted Unified Portfolio Baseline** | `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` | `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca` | `feat: adopt accepted native presentation checkpoint` |
| **Accepted Governance Checkpoint** | `00e3bd739760930a7342639f94c6fa014de3cb61` | `742d5bb71961919bb1a727ad131db6e78fd7145` | `docs: finalize operative status under EX-043` |

### Ancestry & Diff Verification
- **Linear engineering ancestry:** `a25fca9b → 0b05a944 → 4e3a2154 → 46c43274 → 5efbfefa`.
- **Governance branch relationship:** `00e3bd73` is on a separate governance history whose merge-base with `a25fca9b` is `de6a106b973b222d9911b9036b748c42c5fd8a98`.
- **Exact delta `46c43274..5efbfefa` (`git diff --numstat`):**
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`: `+149 / -52`
  - `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`: `+237 / -22`
  - Total: `+386 / -74` across 2 files.
  - `src/vip_fvs/bridge.py` is **completely unchanged** across `a25fca9b..5efbfefa`.

---

## 3. Complete Operation-Contract Matrix

All **24** operations exposed by `BridgeServer` (`src/vip_fvs/bridge.py:27-37` static `_OPERATIONS` + dynamically added `search_by_video` at `bridge.py:188`) were traced end-to-end across Python and Swift.

### 3.1 Search & Retrieval Operations (Operations 1–9)

| # | Operation ID | Production Swift Callers | Request Variant & Legacy vs Aggregate | Required Args (Type) | Optional Args (Type / Default) | Startup Config Required | Authorization / Policy | Outer / Nested Success | NO_MATCH / Hybrid Abstention | Valid Denial / Unavailable | Response DTO & Swift Validation/Decoding | Identity, Revision, PTS & Timebase Evidence | Existing Tests & Missing Regressions | Defects & Disposition |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `search` | `DiscoveryModel.search()` (`.dense`) `VIPDesktopApp.swift:1848`; unused wrapper `PythonBridge.search` `:814` | Generic string-keyed dict; **Legacy (`POINT`)** | `query` (`str`) | `top_k` (`int`, default `5`; Swift sends `20`), `metadata_filter` (`dict \| None`) | `--manifest`, `--index-root`, `--collections-db`, embedder flags | Trusted `DiscoveryExecutionContext` | `OK`, `NO_MATCH` / `OK`, `NO_MATCH` | Outer `NO_MATCH` with empty `candidates`; **Swift routes to failure handler** | `ERROR` (`DISCOVERY_*`, `INVALID_METADATA_FILTER`), `UNAVAILABLE` | Generic envelope check (`:1015-1021`) + `BridgeEnvelope` / `BridgeCandidate` | Transient `candidate_ref`, integer `source_sample_pts`, rational timebase (`num`/`den`), `occurrence_identity_state` | `BridgeEnvelopeTests:217`; **missing** `NO_MATCH` UI/model regression | **CI-02 (P1)**: Treat outer `NO_MATCH` as valid zero-hit result in `DiscoveryModel`. |
| 2 | `search_hybrid` | `DiscoveryModel.search()` (`.hybrid`) `:1850`; unused `PythonBridge.searchHybrid` `:818` | Generic dict; **Legacy Hybrid (`POINT` + FTS5)** | `query` (`str`) | `top_k` (`int`, `10`; Swift `20`), `per_query_top_k` (`int`, `10`) | `--hybrid-config-json` | Startup-bound point snapshot SHA-256 | `OK`, `NO_MATCH` / `HYBRID`, `DENSE_ONLY`, `SPARSE_ONLY`, `ABSTAIN` | Inner `ABSTAIN` → outer `NO_MATCH` (`bridge.py:218-219`); **Swift fails search & wipes `hybridTerminology` / `hybridLexicalState`** | `UNAVAILABLE` (`HYBRID_SEARCH_UNCONFIGURED`, `HYBRID_*`), `ERROR` | Generic envelope + `BridgeEnvelope` (`terminology`, `lexical_state`, `candidates`) | `point_key`, `source_revision_id`, `occurrence_id`, `binding_eligible`; no `candidate_ref` | `BridgeEnvelopeTests:305`; **missing** `ABSTAIN`→`NO_MATCH` preservation test | **CI-02 (P1)**: Preserve `hybridTerminology` & `hybridLexicalState` on `NO_MATCH`/`ABSTAIN`. |
| 3 | `search_video` | `DiscoveryModel.search()` (`.video`, `!localV2Selected`) `:1857`; unused `PythonBridge.searchVideo` `:824` | Generic dict; **Legacy (`VIDEO_WINDOW`)** | `query` (`str`) | `top_k` (`int`, `10`; Swift `20`) | `--video-config-json` | Startup-bound video admission receipt SHA-256 | `OK`, `NO_MATCH` / `OK`, `NO_MATCH` | Outer `NO_MATCH`; **Swift fails search** | `UNAVAILABLE` (`VIDEO_SEARCH_UNCONFIGURED`), `ERROR` | Generic envelope + `BridgeEnvelope.result?.hits` (`BridgeVideoHit`) | `generation_id`, `revision_id`, `window_fingerprint`, `source_sha256`, integer `start_pts`/`end_pts_exclusive`, rational timebase, `binding_eligible` | `BridgeEnvelopeTests:305`; **missing** `NO_MATCH` test | **CI-02 (P1)**: Handle `NO_MATCH` cleanly. |
| 4 | `search_video_v2` | `DiscoveryModel.search()` (`.video`, `localV2Selected`) `:1855`; unused `PythonBridge.searchVideoV2` `:828` | Generic dict; **Legacy/V2 Supervised (`VIDEO_WINDOW`)** | `query` (`str`) | `top_k` (`int`, `10`; Swift `20`) | `--local-v2-selected`, `--local-v2-config`, `--expected-local-v2-config-sha256` | Per-query grant & trust refresh (`local_v2_session.py:270, 428`) | `OK`, `NO_MATCH` / `OK`, `NO_MATCH` | Outer `NO_MATCH`; **Swift fails search** | `UNAVAILABLE` (`LOCAL_V2_SEARCH_UNCONFIGURED`), `BRIDGE_OPERATION_UNSUPPORTED` when unconfigured | Generic envelope + `BridgeVideoHit` (Swift drops `occurrence_bindings`, `policy`, `processor_receipt`) | Same `BridgeVideoHit` + exact integer PTS & rational timebase | `BridgeEnvelopeTests:279`; **missing** `LocalV2SessionError` mapping & `NO_MATCH` tests | **CI-02 (P1)**, **CI-04 (P2)**: Catch `LocalV2SessionError` in `bridge.py:386` and preserve typed refusal code. |
| 5 | `search_personal_local` | None in Swift | Python-only; **Single-source Personal Local (`VIDEO_WINDOW`)** | `query` (`str`) | `top_k` (`int`, `1..100`, default `10`) | `add_personal_local_search_startup_arguments` | S1 `PersonalLocalSearchSession` durable debit | `OK`, `NO_MATCH` / `OK`, `NO_MATCH` | Outer `NO_MATCH` with `hits: []` | `UNAVAILABLE` (`PERSONAL_LOCAL_SESSION_UNAVAILABLE`), `ERROR` (preserves refusal code) | None in Swift | `vector_row_id`, `occurrences: [{occurrence_id, source_revision_id}]`, `evidence` | Python tests only | Keep distinct from `search_personal_local_library`. |
| 6 | `search_personal_local_library` | `PersonalLocalDiscoveryModel.search` → `PythonBridgePersonalLocalDiscoveryClient.searchPersonalLocalLibrary` (`:541-562`) → `PythonBridge.searchPersonalLocalLibrary` (`:892-896`). *(Note: `PersonalLocalDiscoveryView` is not yet mounted in `DiscoveryView`.)* | Typed client wrapping generic dict; **Aggregate Multi-Source Personal Local (`VIDEO_WINDOW`)** | `query` (`str`) | `top_k` (`int`, `1..100`, default `10`) | 6 `--personal-local-library-*` flags (`bridge.py:1099-1104`, `VIPDesktopApp.swift:131-148`) | `PersonalLocalLibrarySearchSessionAuthorization` reopened by digest; durable debit, no replay/refund | `OK`, `NO_MATCH` / `OK`, `NO_MATCH` (`operation: "personal-local-library-search"`) | `NO_MATCH` accepted (`hits.isEmpty` enforced); `OK` requires `!hits.isEmpty` | `UNAVAILABLE` (`PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE`), `ERROR` (`PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED`, `DISCOVERY_FAILED`) | **Double-decoded** (`exchangeOnController:1024` + client `:548`) & **triple digest-checked** (`:470`, `:552`, `PersonalLocalDiscoveryModel.swift:140`). Duplicate-key scan, `query_sha256`, `snapshot_sha256`, `compatibility_sha256`, `query_id`. | Exact `occurrence_id` + `source_revision_id`, `row_id`, `source_sha256`, integer `start_pts`/`end_pts_exclusive`, rational timebase, `processor_receipt`, `policy`, `evidence_class`, `binding_eligible` | `BridgeEnvelopeTests:372-960`; **missing** `OK + error_code` and pre-wire invalid-arg tests | **CI-05, CI-06, CI-08, CI-10 (P2)**: Single-pass typed decode; reject `OK + error_code` as corrupt; validate args pre-wire; fix `BridgeServer.operations` no-op union. |
| 7 | `search_by_image` | None in Swift | Python-only; **Legacy/Experimental** | `reference_id` (`str`) | `top_k` (`int`, `1..100`, default `10`) | `--image-reference-config-json` | Image reference serving context | `OK`, `NO_MATCH` | `NO_MATCH` | `UNAVAILABLE` (`IMAGE_REFERENCE_DISABLED`), `ERROR` | None in Swift | Session history projection | Python tests only | Keep untouched. |
| 8 | `search_by_video` | None in Swift | Python-only; **Legacy/Experimental** | `reference_id` (`str`, non-empty) | `top_k` (`int`, `1..100`, default `10`) | Injected `video_reference_context` (no CLI flag) | Commits/discards history on wire serialization (`bridge.py:247-266`) | `OK`, `NO_MATCH` | `NO_MATCH` | `BRIDGE_OPERATION_UNSUPPORTED` when disabled | None in Swift | `VideoReferenceSessionHistory` | Python tests only | Keep untouched. |
| 9 | `inspect_visual_evidence` | None in Swift | Python-only; **Visual RAG** | `candidates` (`list[dict]`, `1..4`) | `include_images` (`bool`, `False`), `request_source_context_preview` (`str \| None`) | `--visual-rag-config-json` | Server visual RAG budget (up to 4 MiB, `bridge.py:241-245`) | `OK` | N/A | `UNAVAILABLE` (`VISUAL_RAG_UNCONFIGURED`), `VISUAL_RAG_BUDGET_EXCEEDED` | None in Swift *(Swift 64 KiB cap incompatible)* | Session history lookup | Python tests only | **SI-04 (Latent)**: Requires per-operation line budget if ever wired in Swift. |

### 3.2 Candidate Inspection, Playback & Preview Operations (Operations 10–16)

| # | Operation ID | Production Swift Callers | Request Variant & Legacy vs Aggregate | Required Args (Type) | Optional Args (Type / Default) | Startup Config Required | Authorization / Policy | Outer / Nested Success | NO_MATCH / Abstention | Valid Denial / Unavailable | Response DTO & Swift Validation/Decoding | Identity, Revision, PTS & Timebase Evidence | Existing Tests & Missing Regressions | Defects & Disposition |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | `candidate_detail` | `DiscoveryModel.select(_:)` (`:1887`); unused `PythonBridge.detail` `:832` | Generic dict; **Legacy** | `candidate_ref` (`str`) | None | Base manifest + index | Live transient ref in `DiscoveryExecutionContext` | `OK` | N/A | `ERROR` (`DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED`, `DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION`) | Generic envelope + `BridgeEnvelope.result?.candidate` | `source_sample_pts`, rational timebase, `interval_*`, `occurrence_identity_state` | Python tests; **missing** Swift round-trip test | Collateral victim of CI-01 quarantine wiping live `candidate_ref` handles. |
| 11 | `source_playback` | `DiscoveryModel.playPreview()` (`:1911`); unused `PythonBridge.sourcePlayback` `:836` | Generic dict; **Legacy (candidate-ref playback)** | `candidate_ref` (`str`) | None | Base + `--source-playback-policy` | Per-request policy re-read + full-file SHA-256 rehash | `OK` / `OK` (`availability: "AVAILABLE"`) | N/A | `UNAVAILABLE` (`SOURCE_PLAYBACK_UNAVAILABLE`), `ERROR` (`DISCOVERY_*`) | Generic envelope + checks `source_verification_state == "VERIFIED_AT_ADMISSION"`, `playback_identity_continuity == "NOT_ESTABLISHED"` | Inspection-only, no exact PTS seek asserted | `BridgeEnvelopeTests:226` | Collateral victim of CI-01 quarantine. |
| 12 | `cached_preview` | `DiscoveryModel.loadCachedPreview(kind:)` (`:1951`); unused `PythonBridge.cachedPreview` `:840` | Generic dict; **Legacy** | `candidate_ref` (`str`), `preview_kind` (`str`) | None | Base + `--preview-cache-root` | Revision-bound preview catalog admission | `OK` / `OK` (`availability: "AVAILABLE"`) | N/A | `UNAVAILABLE` (`CACHED_PREVIEW_UNAVAILABLE`) | Generic envelope + `CachedPreviewByteAdmission` (40 KiB cap) + `timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS"` | Requested offsets, explicitly not native PTS | `BridgeEnvelopeTests:233` | Healthy. |
| 13 | `similarity` | `DiscoveryModel.similar(mode:)` (`:1986`); unused `PythonBridge.similarity` `:846` | Generic dict; **Legacy** | `candidate_ref` (`str`), `mode` (`"moment" \| "video"`) | `top_k` (`int`, `5`; Swift `20`) | Base manifest + index | Live transient ref in context | `OK`, `NO_MATCH` | Outer `NO_MATCH`; **Swift clears `resultOrigin` & shows `"NO_MATCH"`** | `ERROR` (`SIMILARITY_MODE_INVALID`, `DISCOVERY_*`), `UNAVAILABLE` | Generic envelope + `BridgeEnvelope.result?.candidates` | Same `BridgeCandidate` contract | `WorkspacePresentationTests:494`; **missing** `NO_MATCH` regression | **CI-02 (P1)**: Handle `NO_MATCH` cleanly in `applySimilarityResponse:1759-1772`. |
| 14 | `library` | `DiscoveryModel.loadLibrary(direction:)` (`:2021`); unused `PythonBridge.library` `:852` | Generic dict; **Legacy** | None | `limit` (`int`, `1..100`, default `50`), `offset` (`int`, `>=0`, default `0`) | Base + `--collections-db` | Read-only manifest browse | `OK` | Empty `sources: []` with `OK` | `UNAVAILABLE` (`DESKTOP_WORKSPACE_UNAVAILABLE`), `ERROR` (`COLLECTION_PAGE_INVALID`) | Generic envelope + `LibraryPagePresentation.applyResponse` | `occurrence_id`, `occurrence_identity_state`, `revision_id`, `source_sha256`, `stream_index` | `BridgeEnvelopeTests:243`, `LibraryPageStateTests` | Healthy. |
| 15 | **`source_identity_playback`** | **Legacy:** `DiscoveryModel.playLibrarySource` (`:2211`, sends `occurrence_id` only) & `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`:898`). **Aggregate:** `PersonalLocalDiscoveryModel.playOriginalSource` → client (`:561`) → `PythonBridge.sourceIdentityPlayback(occurrenceID:sourceRevisionID:settings:)` (`:902`, sends both). | **OVERLOADED: Legacy (occurrence-only) AND Aggregate (exact occurrence+revision pair)** | `occurrence_id` (`str`) | `source_revision_id` (`str`, non-empty; **optional in Python, REQUIRED in Swift `exchangeOnController:1027-1028`**) | Base + `--source-playback-policy` | Per-request playback policy + full-file SHA-256 rehash + unique `VERIFIED`/`PRESERVED` manifest entry + optional exact `revision_id` match (`bridge.py:769-771`) | `OK` / `OK` (`availability: "AVAILABLE"`) | N/A | `UNAVAILABLE` (`SOURCE_PLAYBACK_UNAVAILABLE`) | **`exchangeOnController:1026-1033` unconditionally requires `source_revision_id` & runs `decodePersonalLocalPlaybackResponse`** → throws `.invalidPayload` on legacy calls → **quarantines child**. Also `decodePersonalLocalPlaybackResponse:489` treats missing `result` on `OK` as non-corrupt. Legacy caller (`:2215-2226`) omits status/identity/custody/path checks. | `occurrence_id`, `occurrence_identity_state: "VERIFIED"`, `custody_state: "PRESERVED"`, `source_revision_id`, `playback_identity_continuity: "NOT_ESTABLISHED"`; inspection-only, no PTS seek | `BridgeEnvelopeTests:946` tests aggregate ONLY; **zero Swift tests for legacy occurrence-only playback** | **CI-01 (P0)**, **CI-03 (P1)**, **CI-07, CI-08, CI-10, CI-11 (P2)**: Split into distinct typed Swift request variants with operation-specific validators; fix Python `null` downgrade & Swift `OK` missing-result classification. |
| 16 | `cached_preview_identity` | `DiscoveryModel.loadLibraryPreview(_:kind:)` (`:2282`); unused `PythonBridge.cachedPreviewIdentity` `:908` | Generic dict; **Legacy** | `occurrence_id` (`str`), `preview_kind` (`str`) | None | Base + `--preview-cache-root` | Unique `VERIFIED` occurrence + preview catalog admission | `OK` / `OK` (`availability: "AVAILABLE"`) | N/A | `UNAVAILABLE` (`CACHED_PREVIEW_UNAVAILABLE`) | Generic envelope + `LibraryPreviewMetadata.accepted` + `CachedPreviewByteAdmission` | `stream_index`, `layout`, `frame_count`, `requested_sample_offsets_seconds`, `timing_basis` | `WorkspacePresentationTests:18-177` | Healthy. |

### 3.3 Collections & Index Management Operations (Operations 17–24)

| # | Operation ID | Production Swift Callers | Request Variant & Legacy vs Aggregate | Required Args (Type) | Optional Args (Type / Default) | Startup Config Required | Authorization / Policy | Outer / Nested Success | NO_MATCH / Abstention | Valid Denial / Unavailable | Response DTO & Swift Validation/Decoding | Identity, Revision, PTS & Timebase Evidence | Existing Tests & Missing Regressions | Defects & Disposition |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | `collection_list` | `DiscoveryModel.loadCollections()` (`:2057`); unused `:856` | Generic dict; **Legacy** | None | `limit` (`int`, `50`; Swift `100`), `offset` (`int`, `0`) | `--collections-db` | `DesktopWorkspace` | `OK` | Empty `collections: []` | `UNAVAILABLE`, `ERROR` | Generic envelope + `result?.collections` | `collection_id`, `title`, timestamps | `BridgeEnvelopeTests:243` | **SI-03**: Swallows non-OK status as `[]`. |
| 18 | `collection_detail` | `DiscoveryModel.openCollection(_:)` (`:2075`); unused `:864` | Generic dict; **Legacy** | `collection_id` (`str`) | None | `--collections-db` | `DesktopWorkspace` | `OK` | Empty `selections: []` | `UNAVAILABLE`, `ERROR` | Generic envelope + `result?.selections` | Saved `occurrence_id`, `revision_id`, `source_sha256`, `stream_index`, integer `pts`, rational timebase + `current_identity_state` | `BridgeEnvelopeTests:243` | **SI-03**: Swallows non-OK status as `[]`. |
| 19 | `collection_create` | `DiscoveryModel.createCollection()` (`:2092`); unused `:860` | Generic dict; **Legacy** | `title` (`str`) | None | `--collections-db` | `DesktopWorkspace` | `OK` | N/A | `UNAVAILABLE`, `ERROR` | Generic envelope + `result?.collection` | `BridgeCollection` | Python tests | Healthy. |
| 20 | `collection_rename` | `DiscoveryModel.renameCollection()` (`:2111`); unused `:868` | Generic dict; **Legacy** | `collection_id` (`str`), `title` (`str`) | None | `--collections-db` | `DesktopWorkspace` | `OK` | N/A | `UNAVAILABLE`, `ERROR` | Generic envelope + `result?.collection` | `BridgeCollection` | Python tests | Healthy. |
| 21 | `collection_add_candidate` | `DiscoveryModel.saveCurrentCandidate()` (`:2130`); unused `:872` | Generic dict; **Legacy** | `collection_id` (`str`), `candidate_ref` (`str`) | None | `--collections-db` | Live ref + `VERIFIED` occurrence & stream attribution | `OK` | N/A | `UNAVAILABLE`, `ERROR` (`COLLECTION_SELECTION_IDENTITY_INVALID`, `DISCOVERY_*`) | Generic envelope + `status == "OK"` | Persists integer `pts`, `timebase_num`/`den`, `occurrence_id`, `revision_id`, `source_sha256` | Python tests | Collateral victim of CI-01 quarantine. |
| 22 | `collection_remove_selection` | `DiscoveryModel.removeSelection(_:)` (`:2148`); unused `:878` | Generic dict; **Legacy** | `collection_id` (`str`), `selection_id` (`str`) | None | `--collections-db` | `DesktopWorkspace` | `OK` | N/A | `UNAVAILABLE`, `ERROR` | Discards response `Data` (`let _ = try ...` `:2147`) | None | Python tests | **SI-03**: Ignores `ERROR`/`UNAVAILABLE` envelope status. |
| 23 | `index_manager` | `DiscoveryModel.loadIndexManager()` (`:2165`); unused `:884` | Generic dict; **Legacy** | None | None | `--collections-db` | Read-only status + optional recovery config | `OK` | N/A | `UNAVAILABLE` | Generic envelope + `BridgeEnvelope.result` (drops `process_identity`, `capabilities`) | `index_evidence_state`, `generation_id`, `semantic_space_id`, `source_count`, `mutation_capability` | Python tests | **CI-05 (P2)**: `capabilities` omits `video_v2`/`personal_local_library`; Swift drops `process_identity`/`capabilities`. |
| 24 | `index_manager_reconcile` | `DiscoveryModel.reconcileIndex()` (`:2184`); unused `:888` | Generic dict; **Legacy** | None | None | `--synthetic-recovery-config` (not in Swift `BridgeStartupSettings`) | `AUTHORIZED_SYNTHETIC_RECOVERY` | `OK` | N/A | `UNAVAILABLE` (`SYNTHETIC_RECOVERY_UNAVAILABLE`), `ERROR` | Generic envelope + `response.status == "OK"` | `operation_count`, `complete_count`, `deferred_count` (dropped by `BridgeResult`) | Python tests | Healthy (always `UNAVAILABLE` from Swift UI). |

---

## 4. Production Call-Chain Evidence

### 4.1 Broken Legacy Library Playback Chain (`source_identity_playback`, Occurrence-Only)

1. **UI Trigger:** `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift:108` invokes `onPlay: { model.playLibrarySource(source) }`.
2. **Application Model:** `DiscoveryModel.playLibrarySource(_ source: BridgeSource)` (`VIPDesktopApp.swift:2195-2235`) validates `source.occurrence_id` and `source.occurrence_identity_state == "VERIFIED"` (`:2200`), then submits occurrence-only arguments:
   - `VIPDesktopApp.swift:2211-2213`: `try bridge.run(settings: settings, operation: "source_identity_playback", arguments: ["occurrence_id": occurrenceID])`
   - Identical legacy overload exists at `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`VIPDesktopApp.swift:898-900`).
3. **Configuration Binding & Serialization:** `PythonBridge.run` (`:810-812`) → `withConfigurationBoundExchange` (`:955-1002`) → `exchangeOnController` (`:1004-1035`) → `encodeBridgeRequest` (`:1154-1162`) serializes `{"arguments":{"occurrence_id":"..."},"operation":"source_identity_playback","protocol_version":1,"request_id":"vip-N"}\n`.
4. **Python Dispatcher & Backend Handler (Succeeds):**
   - `BridgeServer.handle_line` (`src/vip_fvs/bridge.py:192-227`) validates framing, `protocol_version == 1`, and operation allowlist.
   - `BridgeServer._dispatch` (`bridge.py:484-492`) explicitly permits `set(arguments) in ({"occurrence_id"}, {"occurrence_id", "source_revision_id"})` and passes `expected_source_revision_id=None`.
   - `_identity_playback_response` (`bridge.py:755-778`) performs per-request playback policy verification and full-file SHA-256 rehash (`discovery_service.py:463-491`), verifies a unique `VERIFIED`/`PRESERVED` manifest entry, and returns `status: "OK"` with `source_locator`, `occurrence_id`, `source_revision_id`, `occurrence_identity_state: "VERIFIED"`, `custody_state: "PRESERVED"`, and `playback_identity_continuity: "NOT_ESTABLISHED"`.
5. **Swift Post-Wire Validator Failure:** Immediately after reading the valid `OK` response, `exchangeOnController` (`VIPDesktopApp.swift:1026-1033`) executes:
   ```swift
   if operation == "source_identity_playback" {
       guard let occurrenceID = arguments["occurrence_id"] as? String,
             let sourceRevisionID = arguments["source_revision_id"] as? String else { throw BridgeError.invalidPayload }
       _ = try decodePersonalLocalPlaybackResponse(
           from: response, expectedRequestID: requestID, occurrenceID: occurrenceID,
           sourceRevisionID: sourceRevisionID
       )
   }
   ```
   Because `arguments["source_revision_id"]` is `nil`, Swift throws `BridgeError.invalidPayload`.
6. **False Transport Quarantine & Collateral Damage:** In `withConfigurationBoundExchange` (`VIPDesktopApp.swift:984-999`), `isBridgeCorruption(.invalidPayload)` returns `true` (`:1085`), marking the operation token terminal and calling `quarantineIfCorrupt` (`:1061-1081`). `controller.interruptAndWait(...)` **terminates the healthy Python child process**. If exit completes within `childExitTimeout`, `reconcileChildExit()` + `finishTransition` (`:1288-1295`) returns the bridge to `.stopped` (otherwise wedging it in `.childExitTimedOut`), but killing the child deterministically destroys all live `candidate_ref` handles in `DiscoveryExecutionContext` and `_session_history`. `playLibrarySource` catches the error (`:2228-2232`) and presents `"Source unavailable or playback policy refused."`

### 4.2 Aggregate Personal Local Library Search & Playback Chain

- **Search:** `PersonalLocalDiscoveryModel.search` (`PersonalLocalDiscoveryModel.swift:117-158`) → `PythonBridgePersonalLocalDiscoveryClient.searchPersonalLocalLibrary` (`VIPDesktopApp.swift:541-562`) → `PythonBridge.searchPersonalLocalLibrary` (`:892-896`) → `withConfigurationBoundExchange` → `exchangeOnController` (validates & decodes via `decodePersonalLocalSearchResponse` at `:1024`, then discards the decoded struct) → client decodes raw `Data` a **second time** (`:548-550`) and re-checks `query_sha256` (`:552`) → `PersonalLocalDiscoveryModel` re-checks `query_id`, `snapshot_sha256`, `compatibility_sha256`, and `query_sha256` a **third time** (`PersonalLocalDiscoveryModel.swift:134-145`).
- **Playback:** `PersonalLocalDiscoveryModel.playOriginalSource` (`:160-184`) → client (`VIPDesktopApp.swift:561-574`) → `PythonBridge.sourceIdentityPlayback(occurrenceID:sourceRevisionID:settings:)` (`:902-906`) → `exchangeOnController` (decodes & discards via `decodePersonalLocalPlaybackResponse` at `:1029-1032`) → client decodes a **second time** (`:570-573`) → `validatedPlaybackURL` (`PersonalLocalDiscoveryModel.swift:103-114`).

### 4.3 Legacy Search `NO_MATCH` and Hybrid `ABSTAIN` Chain

- `BridgeServer.handle_line` (`src/vip_fvs/bridge.py:215-221`) maps inner hybrid status `"ABSTAIN"` to outer envelope status `"NO_MATCH"`, and passes through `"NO_MATCH"` for `search`, `search_video`, `search_video_v2`, and `similarity`.
- `DiscoveryModel.applySearchResponse` (`VIPDesktopApp.swift:1637-1643, 1686-1691`) only treats `envelope.status == "OK"` as success; `"NO_MATCH"` falls into `applySearchFailure`, failing `discoveryQueryPresentation`, clearing `resultOrigin`, and erasing `hybridTerminology` and `hybridLexicalState`.
- `DiscoveryModel.applySimilarityResponse` (`VIPDesktopApp.swift:1759-1772`) similarly treats `"NO_MATCH"` as a failure, clearing `resultOrigin` and surfacing `"NO_MATCH"` as an error string.

---

## 5. Confirmed Incompatibilities

| ID | Severity | Defect Summary | Exact Code Evidence | Root Cause & Failure Mechanism |
|---|---|---|---|---|
| **CI-01** | **Critical (P0)** | Overloaded `source_identity_playback` validator rejects valid legacy occurrence-only playback and falsely quarantines/kills the healthy Python child. | `VIPDesktopApp.swift:898-900, 1026-1033, 1061-1092, 2211-2232`; `src/vip_fvs/bridge.py:286, 312, 484-492, 755-778` | Stringly-typed `exchangeOnController` applies aggregate exact-pair validation to all `source_identity_playback` calls. Throws `.invalidPayload` → `isBridgeCorruption` → `quarantineIfCorrupt` kills healthy child, wipes `candidate_ref` handles, and misreports policy refusal. |
| **CI-02** | **High (P1)** | Valid `NO_MATCH` (dense, video, video_v2, similarity) and hybrid `ABSTAIN` (outer `NO_MATCH`) are treated as search failures in `DiscoveryModel`. | `src/vip_fvs/bridge.py:215-221`; `VIPDesktopApp.swift:1551-1552, 1637-1643, 1686-1691, 1759-1772` | `DiscoveryModel` checks only `status == "OK"`, routing `NO_MATCH` into failure paths that fail `discoveryQueryPresentation`, clear `resultOrigin`, and erase `hybridTerminology` and `hybridLexicalState`. |
| **CI-03** | **High (P1)** | `decodePersonalLocalPlaybackResponse` misclassifies `status == "OK"` with missing `result` (and `error_code == nil`) as non-corrupt `.transportFailure("OK")`. | `VIPDesktopApp.swift:489, 1083-1102` (contrast with `decodePersonalLocalSearchResponse:452`) | Line 489 executes `guard let resultSpan else { throw BridgeError.transportFailure(envelope.status) }`. Since `isBridgeCorruption(.transportFailure)` is `false`, a structurally corrupt `OK` playback envelope bypasses transport quarantine. |
| **CI-04** | **Medium (P2)** | Uncaught `LocalV2SessionError` in `search_video_v2` is rewritten to `BRIDGE_REQUEST_INVALID`. | `src/vip_fvs/bridge.py:230-238, 386`; `local_v2_session.py:38, 666-695` | `LocalV2SessionError` inherits from `ValueError`. `_dispatch` does not catch it for `search_video_v2`, so `handle_line`'s `except ValueError` allowlist masks session expiry/denial/termination as client syntax error `BRIDGE_REQUEST_INVALID`. |
| **CI-05** | **Medium (P2)** | Capability & startup-fingerprint drift between Python and Swift. | `src/vip_fvs/bridge.py:36, 184-190, 511-515, 564-652`; `VIPDesktopApp.swift:606-643` | `"search_personal_local_library"` is in static `_OPERATIONS` (`bridge.py:36`), making the conditional union at `:189` a no-op. `index_manager` `capabilities` omits `video_v2` and `personal_local_library`. `_startup_config_fingerprint` omits newer startup bindings. Swift `BridgeResult` drops `process_identity` and `capabilities`. |
| **CI-06** | **Medium (P2)** | Duplicate decoding, triple digest verification, and production-unreachable model error arms in `PersonalLocalDiscoveryModel`. | `VIPDesktopApp.swift:443-451, 494-496, 548-553, 570-573, 1022-1033`; `PersonalLocalDiscoveryModel.swift:134-156, 174` | `exchangeOnController` decodes and discards the response; the client decodes it again; the model re-checks digests a third time. Because the client throws `BridgeError.operationFailure` on `ERROR`/`UNAVAILABLE`, model `case "UNAVAILABLE"` / `case "ERROR"` arms are unreachable in production (reachable only via test mocks). |
| **CI-07** | **Medium (P2)** | Explicit `"source_revision_id": null` silently bypasses revision pinning in Python `source_identity_playback`; `occurrence_id` is not type-checked in `_dispatch`. | `src/vip_fvs/bridge.py:484-492, 769-771` | `source_revision_id = arguments.get("source_revision_id")` treats explicit JSON `null` identically to key omission, silently downgrading to `expected_source_revision_id=None`. `arguments["occurrence_id"]` is passed without `type(...) is str` validation. |
| **CI-08** | **Medium (P2)** | Contradictory envelopes (`status == "OK"` with non-nil `error_code`) bypass transport quarantine. | `VIPDesktopApp.swift:442, 488, 1018-1021, 1083-1102` | Both aggregate decoders check `if let errorCode = envelope.error_code { throw BridgeError.transportFailure(errorCode) }` *before* checking whether `status == "OK"`, classifying a corrupt contradictory envelope as non-corrupt. `exchangeOnController:1018-1021` performs no `OK + error_code` check at all. |
| **CI-09** | **Medium (P2)** | `BRIDGE_HANDLER_RESPONSE_INVALID` is omitted from `handle_line`'s allowlist and silently rewritten to `BRIDGE_REQUEST_INVALID`. | `src/vip_fvs/bridge.py:213-214, 230-238` | `handle_line` raises `ValueError("BRIDGE_HANDLER_RESPONSE_INVALID")` when a handler returns an invalid status, then immediately catches it and rewrites it to `"BRIDGE_REQUEST_INVALID"` because it is not in the allowlist at `:232-237`. |
| **CI-10** | **Medium (P2)** | Post-wire client-argument validation in `exchangeOnController` executes backend side effects before rejecting invalid Swift arguments and falsely quarantining a healthy child. | `VIPDesktopApp.swift:1011-1033` | `exchangeOnController` serializes, writes to Python, and reads the full response (triggering backend search debit or full-file SHA-256 rehash) *before* checking `arguments["query"] as? String` or `arguments["occurrence_id"] as? String`, then throws corrupt `.invalidPayload`. |
| **CI-11** | **Low/Medium (P2)** | Legacy `playLibrarySource` performs incomplete response validation. | `VIPDesktopApp.swift:2215-2226` | Checks only `result?.source_locator` and `result?.availability == "AVAILABLE"`, omitting `envelope.status == "OK"`, `occurrence_id` equality, `occurrence_identity_state == "VERIFIED"`, `custody_state == "PRESERVED"`, and `locator.hasPrefix("/")`. |

---

## 6. Suspected / Latent Incompatibilities (Separately Classified)

These defects are statically evident as latent structural or lifecycle risks rather than confirmed active wire breaks on the current UI path:

1. **SI-01 — Lifecycle / Presentation Generation Churn:** `withConfigurationBoundExchange` (`VIPDesktopApp.swift:955-1002`) invokes `beginTransition()` (`:1251-1264`) on every `bridge.run`, unconditionally incrementing `presentationGeneration &+= 1` even when `activeConfiguration == configuration`. Any concurrent in-flight `exchangeWithRequestID` fails `token.presentationGeneration == presentationGeneration` (`:1353`) with `.staleOperation`.
2. **SI-02 — CLI Flag Parsing Asymmetry (`--flag=value`):** `PersonalLocalLibrarySearchStartupConfiguration.parse` (`VIPDesktopApp.swift:147-184`) only accepts two-token `--flag value` pairs and rejects `--flag=value`, whereas Python `argparse` (`src/vip_fvs/bridge.py:1099-1104`) accepts both forms.
3. **SI-03 — Unwired Settings & Silent Collection Error Swallowing:** `BridgeStartupSettings.realEG2*` (`VIPDesktopApp.swift:119-121`) are never populated by `DiscoveryModel.startupSettings`. `collection_list` (`:2059`), `collection_detail` (`:2077`), and `collection_remove_selection` (`:2147`) do not inspect `envelope.status`, silently overwriting collection state with `[]` or ignoring failures on `ERROR`/`UNAVAILABLE`.
4. **SI-04 — 64 KiB Line Limit Incompatibility for `inspect_visual_evidence`:** Python allows up to 4 MiB for `inspect_visual_evidence` (`src/vip_fvs/bridge.py:97, 241-245`), while Swift hardcodes `maximumBridgeLineBytes = 65_536` (`VIPDesktopApp.swift:7, 1014, 1143`). Any future Swift wiring of `inspect_visual_evidence` will fail with `.responseTooLarge` and trigger quarantine.
5. **SI-05 — Non-Corrupt I/O Errors Bypass Quarantine in `withConfigurationBoundExchange`:** If `writeRequest` fails on a wedged pipe or `readResponse` throws `.processExited`, both `isBridgeCorruption` and `isNonCorruptOperationError` evaluate to `false` (`VIPDesktopApp.swift:985-999, 1083-1102`), skipping `quarantineIfCorrupt` and potentially leaving `shutdownState = .unresolved` while `controller.isRunning == true`.

---

## 7. Impact and Severity Assessment

| Priority | Defects | Operational & Invariant Impact |
|---|---|---|
| **P0 — Critical (Release Blocker)** | **CI-01** | 100% deterministic failure of production Library playback in `VIPDesktop`; destroys healthy Python child process on every Library play click; wipes all transient `candidate_ref` handles, breaking subsequent `candidate_detail`, `source_playback`, `similarity`, and `collection_add_candidate` actions; misreports a policy refusal. **Directly blocks C03 acceptance.** |
| **P1 — High** | **CI-02, CI-03** | Violates mandatory project invariants: (1) valid `NO_MATCH` and hybrid `ABSTAIN` are misclassified as failures and lose lexical/terminology telemetry; (2) structurally corrupt `OK` playback responses without `result` evade transport-corruption quarantine. |
| **P2 — Medium** | **CI-04 – CI-11** | Masks backend/session denials as client syntax errors (`CI-04`, `CI-09`); weakens revision pinning on explicit JSON `null` (`CI-07`); allows contradictory `OK + error_code` envelopes without quarantine (`CI-08`); causes redundant decoding and post-wire argument failures (`CI-06`, `CI-10`); drifts capability reporting (`CI-05`); under-validates legacy playback responses (`CI-11`). |
| **P3 — Latent / Watchlist** | **SI-01 – SI-05** | Concurrent request cancellation under same-config churn (`SI-01`); CLI flag parsing divergence (`SI-02`); silent collection UI state loss on backend errors (`SI-03`); future 4 MiB visual-RAG line-cap collision (`SI-04`); wedged-pipe lifecycle recovery gap (`SI-05`). |

---

## 8. Recommended Operation-Contract Architecture

The smallest reliable architecture that resolves CI-01 through CI-11 while preserving all mandatory project invariants (Section 8 of the research charter) combines **Option A (Explicit Typed Request Variants)** + **Option C (Centralized Single-Pass Operation-Specific Response Validation/Decoding)** + **lightweight Option E (Shared Cross-Language Golden Contract Fixtures)**, paired with four minimal, wire-compatible Python hardening fixes.

### 8.1 Core Design Principles

1. **Compile-Time Separation of Overloaded Contracts (Option A):**
   - Replace the stringly-typed `PythonBridge.run(settings:operation:arguments:)` public surface with a sealed Swift discriminated union `BridgeOperationRequest` (or associated-type `BridgeRequest` protocol) whose cases encode both the wire `"operation"` name and the exact compile-time argument contract.
   - Explicitly model legacy and aggregate playback as **two distinct Swift request variants** that both emit wire `"operation": "source_identity_playback"` (100% backward-compatible with unchanged Python):
     - `.legacySourceIdentityPlayback(occurrenceID: String)` → encodes `{"occurrence_id": occurrenceID}` and binds to `decodeLegacySourceIdentityPlaybackResponse`.
     - `.aggregateSourceIdentityPlayback(occurrenceID: String, sourceRevisionID: String)` → encodes `{"occurrence_id": occurrenceID, "source_revision_id": sourceRevisionID}` and binds to `decodePersonalLocalPlaybackResponse`.
   - Because aggregate callers must construct `.aggregateSourceIdentityPlayback(occurrenceID:sourceRevisionID:)`, it is **impossible at compile time** for an aggregate caller to accidentally omit `source_revision_id` and silently downgrade to legacy validation.

2. **Pre-Wire Request Validation (Closes CI-10):**
   - Every `BridgeOperationRequest` validates its local invariants (non-empty `occurrenceID`, non-empty `sourceRevisionID` for aggregate playback, `topK` bounds `1...100`, non-empty `query` where required) **before** `encodeBridgeRequest` writes a single byte to the child pipe.
   - Client-side argument errors throw a dedicated non-corrupt `.invalidRequestArguments` error and **never** trigger backend execution (avoiding unauthorized debit or redundant SHA-256 hashing) and **never** quarantine a healthy child process.

3. **Centralized Single-Pass Envelope & Operation-Specific Decoding (Option C — Closes CI-03, CI-06, CI-08, CI-11):**
   - `PythonBridge.execute<Response>(settings:request:)` performs **one** envelope check and **one** operation-specific decode, returning the typed `Response` directly to callers.
   - **Shared Envelope Invariant Gate (executed once before operation decoding):**
     - `protocol_version == 1` and `request_id == expectedRequestID`.
     - `status == "OK"` or `status == "NO_MATCH"` **must** have `error_code == nil` and non-nil `result`; otherwise throw corrupt `.invalidEnvelope` / `.invalidPayload` and trigger quarantine (closes `CI-03`, `CI-08`).
     - `status == "NO_MATCH"` is permitted **only** for operations whose contract declares `supportsNoMatch == true` (`search`, `search_hybrid`, `search_video`, `search_video_v2`, `search_personal_local_library`, `similarity`). Any other operation returning `NO_MATCH` is corrupt.
     - `status == "ERROR"` or `status == "UNAVAILABLE"` with a valid typed error code throws non-corrupt `.operationFailure(code)` or `.transportFailure(code)` without quarantining the child.
   - **Operation-Specific Response Validators:**
     - `decodeLegacySourceIdentityPlaybackResponse`: enforces `status == "OK"`, `availability == "AVAILABLE"`, `error_code == nil`, `occurrence_id == expectedOccurrenceID`, `occurrence_identity_state == "VERIFIED"`, `custody_state == "PRESERVED"`, non-empty `source_revision_id`, and `source_locator.hasPrefix("/")` (closes `CI-11` without requiring caller-pinned revision).
     - `decodePersonalLocalPlaybackResponse`: enforces all of the above **plus** exact `source_revision_id == expectedSourceRevisionID` equality.
     - `decodePersonalLocalSearchResponse`: decoded once in `execute` and returned directly to `PythonBridgePersonalLocalDiscoveryClient`, eliminating double decoding and redundant digest checks (closes `CI-06`).

4. **Minimal Non-Breaking Python Hardening (Closes CI-04, CI-05, CI-07, CI-09):**
   - `bridge.py:484-492`: Validate `type(arguments["occurrence_id"]) is str and bool(arguments["occurrence_id"])`, and if `"source_revision_id" in arguments`, require `type(arguments["source_revision_id"]) is str and bool(arguments["source_revision_id"])` (rejecting explicit JSON `null` with `BRIDGE_ARGUMENTS_INVALID` rather than silently downgrading to occurrence-only lookup).
   - `bridge.py:386`: Catch `LocalV2SessionError` in `search_video_v2` and return `{"status": "ERROR", "error_code": code, "hits": []}` instead of falling through to `BRIDGE_REQUEST_INVALID`.
   - `bridge.py:232-237`: Map `BRIDGE_HANDLER_RESPONSE_INVALID` to `"BRIDGE_INTERNAL_ERROR"` (or allowlist it explicitly) instead of masking it as `"BRIDGE_REQUEST_INVALID"`.
   - `bridge.py:36, 189`: Remove `"search_personal_local_library"` from static `_OPERATIONS` so `BridgeServer.operations` reflects actual startup capability (matching `search_video_v2`).

5. **Lightweight Cross-Language Golden Contract Fixtures (Lightweight Option E):**
   - Maintain a compact repository-local directory of canonical JSONL request/response fixtures (covering legacy occurrence-only playback, aggregate exact-pair playback, `NO_MATCH`, hybrid `ABSTAIN`, typed denials, and malformed/corrupt envelopes) asserted by both `pytest` and `XCTest`, requiring zero new build dependencies or code generators.

### 8.2 Invariant Preservation Check

- **Backend authorization authority:** Preserved; Swift performs zero authorization decisions and introduces no second backend authorization mechanism.
- **Immutable source identity & exact pair binding:** Aggregate playback retains mandatory exact `(occurrence_id, source_revision_id)` verification; legacy playback adds missing `VERIFIED`/`PRESERVED`/absolute-path checks without breaking occurrence-only callers.
- **Source-native integer PTS & rational timebase:** Preserved unchanged in all search, detail, and collection DTOs; inspection-only playback continues to assert `playback_identity_continuity == "NOT_ESTABLISHED"`.
- **Valid `NO_MATCH` and hybrid `ABSTAIN`:** Restored as first-class non-error outcomes with preserved `hybridTerminology` and `hybridLexicalState`.
- **No unauthorized query replay or duplicated debit:** Pre-wire validation prevents wasted backend calls; single-pass decoding and accurate corruption classification prevent unnecessary child restarts.

---

## 9. Comparative Assessment of Alternatives

| Alternative | Correctness | Migration Risk | Maintainability | Backward Compatibility | Implementation Complexity | Verification Cost | Recommendation |
|---|---|---|---|---|---|---|---|
| **A. Explicit typed request variants within existing bridge** | **High** — separates legacy & aggregate at compile time | **Low** — Swift-internal refactor; wire format unchanged | **High** — compiler enforces exhaustive handling of every operation | **100%** wire-compatible with unchanged Python | **Low** | **Low** | **Adopt (Primary)** |
| **B. Versioned operation contracts** (e.g., `source_identity_playback_v2` or `protocol_version: 2`) | **High** — explicit wire separation | **Medium** — requires coordinated Python + Swift wire migration and dual-endpoint maintenance | **Medium** — operation proliferation | **High** if v1 retained; breaks older clients if removed | **Medium** | **Medium** | **Defer** — unnecessary while Python cleanly distinguishes exact-pair via `source_revision_id` |
| **C. Centralized operation-specific response validation** | **High** — single source of truth for envelope & corruption rules | **Low** — consolidates existing scattered checks | **High** — eliminates double decode & quarantine inconsistencies | **100%** wire-compatible | **Low** | **Low** | **Adopt (Paired with A)** |
| **D. Separate legacy and aggregate interfaces sharing one transport owner** | **High** for caller isolation, but duplicates bridge façade and lifecycle glue | **Medium** — two parallel bridge APIs to keep synchronized | **Medium-Low** — drift risk between legacy and aggregate façades | **High** | **Medium** | **Medium** | **Partial** — already achieved at client layer (`PythonBridgePersonalLocalDiscoveryClient`); keep one unified typed `PythonBridge` underneath |
| **E. Mechanically verified or generated contract matrix** (JSON Schema / OpenAPI / Protobuf codegen) | **Very High** at large scale | **High** — adds build toolchain, codegen pipeline, and Swift/Python plugin maintenance | **Medium** — build-system coupling | **High** | **High** | **High** | **Adopt lightweight variant only** (shared golden JSONL contract fixtures, no codegen) |
| **F. Runtime branching on `arguments["source_revision_id"] != nil` in `exchangeOnController`** | **Low** — remains stringly-typed; an aggregate caller that omits `source_revision_id` silently downgrades to legacy validation | **Very Low** | **Low** — perpetuates stringly-typed fragility | **High** | **Very Low** | **Low** | **Reject** — violates invariant that aggregate safety guarantees must not be weakened by legacy compatibility |

---

## 10. Migration and Backward-Compatibility Strategy

1. **Stage 1 — Unblock C03 (Zero Wire Changes):**
   - Introduce `BridgeOperationRequest` (Option A) and single-pass `PythonBridge.execute` with centralized envelope + operation-specific decoders (Option C) in `VIPDesktopApp.swift`.
   - Route `DiscoveryModel.playLibrarySource` through `.legacySourceIdentityPlayback(occurrenceID:)` and `PythonBridgePersonalLocalDiscoveryClient.playOriginalSource` through `.aggregateSourceIdentityPlayback(occurrenceID:sourceRevisionID:)`.
   - Enforce pre-wire argument validation (`CI-10`), strict `OK`/`NO_MATCH` envelope invariants (`CI-03`, `CI-08`), single-pass aggregate decoding (`CI-06`), and strengthened legacy playback response checks (`CI-11`).
2. **Stage 2 — Restore Search `NO_MATCH` and Hybrid `ABSTAIN` Semantics (`CI-02`):**
   - Update `DiscoveryModel.applySearchResponse` and `applySimilarityResponse` so outer `NO_MATCH` (including hybrid `ABSTAIN`) is presented as a valid empty-result state while preserving `hybridTerminology` and `hybridLexicalState`.
3. **Stage 3 — Wire-Compatible Python Hardening & Golden Fixtures:**
   - Apply the four narrow Python fixes (`CI-04`, `CI-05`, `CI-07`, `CI-09`) with zero breaking changes to `protocol_version: 1` or existing operation identifiers.
   - Add shared golden JSONL contract fixtures (lightweight Option E) exercised by both `pytest` and `XCTest`.
4. **Compatibility Guarantee:** Every existing valid Python and Swift client call continues to work under `protocol_version: 1`; no operation identifiers are renamed or removed; no aggregate safety guarantees are relaxed.

---

## 11. Positive and Negative Regression Scenarios

### Positive Scenarios
- **P1 (Legacy Library Playback Continuity):** `DiscoveryModel.playLibrarySource` executes `.legacySourceIdentityPlayback(occurrenceID:)` through `PythonBridge` (`withConfigurationBoundExchange`), succeeds with `status: "OK"`, does **not** quarantine or restart the Python child process, and preserves existing live `candidate_ref` handles.
- **P2 (Aggregate Exact-Pair Playback):** `PersonalLocalDiscoveryModel.playOriginalSource` executes `.aggregateSourceIdentityPlayback(occurrenceID:sourceRevisionID:)` and succeeds when both `occurrence_id` and `source_revision_id` match exactly with `VERIFIED`/`PRESERVED` custody.
- **P3 (Interleaved Shared-Child Session):** A single child process handles `search` → `legacySourceIdentityPlayback` → `candidate_detail` (using the pre-playback `candidate_ref`) → `personalLocalLibrarySearch` → `aggregateSourceIdentityPlayback` without restart when startup settings match.
- **P4 (`NO_MATCH` & Hybrid `ABSTAIN` Preservation):** `search`, `search_video`, `search_video_v2`, and `similarity` returning outer `NO_MATCH`, and `search_hybrid` returning inner `ABSTAIN` (outer `NO_MATCH`), complete cleanly in `DiscoveryModel` without failing `discoveryQueryPresentation` or clearing `hybridTerminology`/`hybridLexicalState`.
- **P5 (Typed Non-Corrupt Denials):** `SOURCE_PLAYBACK_UNAVAILABLE`, `PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED`, and `LOCAL_V2_SESSION_EXPIRED` surface their exact typed error codes to the caller without triggering child quarantine.
- **P6 (Single-Pass Decode & No Duplicate Debit):** `search_personal_local_library` executes once on Python and is decoded once in Swift, preserving exact `query_id`, `query_sha256`, `snapshot_sha256`, and `compatibility_sha256`.

### Negative Scenarios
- **N1 (Aggregate Revision Mismatch):** Aggregate playback response whose `source_revision_id` differs from the requested `sourceRevisionID` (or is missing) throws `.invalidPayload` and quarantines the child generation.
- **N2 (Missing `result` on `OK` Playback — Closes CI-03):** Playback envelope with `status: "OK"`, `error_code: nil`, and absent `result` throws corrupt `.invalidPayload` (not `.transportFailure("OK")`) and triggers quarantine.
- **N3 (Contradictory `OK + error_code` Envelope — Closes CI-08):** Any search or playback envelope with `status: "OK"` and non-nil `error_code` throws corrupt `.invalidEnvelope` and triggers quarantine.
- **N4 (Explicit JSON `null` Revision — Closes CI-07):** Python `source_identity_playback` receiving `{"occurrence_id": "occ-1", "source_revision_id": null}` rejects the request with `BRIDGE_ARGUMENTS_INVALID` rather than silently downgrading to occurrence-only lookup.
- **N5 (Pre-Wire Client Argument Failure — Closes CI-10):** Submitting an empty `occurrence_id` or out-of-range `top_k` fails in Swift **before** writing to the pipe and does **not** quarantine a healthy child or execute backend work.
- **N6 (`LocalV2SessionError` Preservation — Closes CI-04):** `search_video_v2` raising `LocalV2SessionError("LOCAL_V2_SESSION_EXPIRED")` returns `status: "ERROR", error_code: "LOCAL_V2_SESSION_EXPIRED"` rather than `BRIDGE_REQUEST_INVALID`.
- **N7 (Handler Response Violation — Closes CI-09):** A Python handler returning an unrecognized `status` produces `BRIDGE_INTERNAL_ERROR` / `BRIDGE_HANDLER_RESPONSE_INVALID` rather than client `BRIDGE_REQUEST_INVALID`.
- **N8 (Legacy Playback Missing Custody/Path — Closes CI-11):** Legacy playback response with `custody_state != "PRESERVED"`, `occurrence_identity_state != "VERIFIED"`, mismatched `occurrence_id`, or relative `source_locator` is rejected as corrupt `.invalidPayload`.

---

## 12. Rejected Alternatives and Reconsideration Triggers

1. **Rejected — Option F (Runtime `arguments["source_revision_id"] != nil` Branching in `exchangeOnController`):**
   - *Why rejected:* Keeps the bridge stringly-typed; an aggregate caller that accidentally omits `source_revision_id` silently downgrades to legacy occurrence-only validation without a compile-time error.
   - *Reconsideration trigger:* None — violates exact-pair aggregate safety invariants.
2. **Rejected — Making `DiscoveryModel.playLibrarySource` Send `source_revision_id` as the Sole Fix:**
   - *Why rejected:* Leaves `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`VIPDesktopApp.swift:898-900`) broken, leaves `exchangeOnController` stringly-typed, and does not address `CI-03`, `CI-06`, `CI-08`, `CI-10`, or `CI-11`.
   - *Reconsideration trigger:* A future UX/product decision may optionally migrate `playLibrarySource` to exact-pair playback once `BridgeSource` revision binding is explicitly required for Library browsing, but only on top of typed request variants.
3. **Rejected — Option B (Operation / Protocol Versioning `v2`) and Full Option E (Schema Codegen / Protobuf / OpenAPI):**
   - *Why rejected:* Introduces unnecessary protocol proliferation or build-toolchain complexity for 24 local stdio JSONL operations maintained in a single monorepo.
   - *Reconsideration trigger:* Reconsider if external/third-party bridge clients are introduced, if Swift and Python move to separate repositories with independent release cadences, or if the bridge exceeds ~50 operations with frequent wire-breaking changes.

---

## 13. Evidence Limitations

1. **Static Verification Only:** Per Section 10 safety boundaries, no `swift test`, `pytest`, builds, child processes, or live VIP executions were run. All findings are grounded in direct static inspection of the exact immutable commit `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (tree `40926d236c09ec751d6f327bc38078c7ce319cb1`).
2. **PR #354 Review Thread Metadata:** Live GitHub PR #354 discussion comments were not fetched prior to freezing independent conclusions, ensuring complete analytical independence.
3. **Unmounted UI Path:** `PersonalLocalDiscoveryView` is implemented in `apps/macos/VIPDesktop/Sources/` but not yet mounted in `DiscoveryView` at commit `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`; its production call chain was traced through `PersonalLocalDiscoveryModel` and `PythonBridgePersonalLocalDiscoveryClient`.

---

## 14. External References

1. **IAB RFC 9413 — *Maintaining Robust Protocols* (June 2023):** Explains why silent tolerance of ambiguous or non-compliant inputs ("Postel's Law") degrades interoperability and security, advocating strict rejection of protocol violations alongside explicit extension points. Directly supports rejecting explicit `"source_revision_id": null` (`CI-07`) and contradictory `OK + error_code` envelopes (`CI-08`).  
   URL: https://www.rfc-editor.org/rfc/rfc9413.html
2. **Google API Improvement Proposals — AIP-180 (*Backwards Compatibility*) & AIP-185 (*API Versioning*):** Defines source, wire, and semantic compatibility boundaries; clarifies that turning an optional parameter (`source_revision_id`) into a required one on an existing operation is a breaking semantic/wire change (`CI-01`).  
   URL: https://google.aip.dev/180 and https://google.aip.dev/185
3. **Swift Evolution Proposal SE-0295 (*`Codable` Synthesis for Enums with Associated Values*):** Authoritative reference for modeling discriminated unions and associated-type request/response contracts in Swift without external frameworks (directly supports Option A + Option C).  
   URL: https://github.com/swiftlang/swift-evolution/blob/main/proposals/0295-codable-synthesis-for-enums-with-associated-values.md
4. **JSON-RPC 2.0 Specification:** Establishes clean separation between request envelopes, mutually exclusive `result` vs `error` response envelopes (supporting `CI-03` and `CI-08`), and transport vs application-level error codes (supporting `CI-04` and `CI-09`).  
   URL: https://www.jsonrpc.org/specification
5. **Pact Consumer-Driven Contract Testing & JSON Schema (Draft 2020-12):** Principles for verifying cross-language producer/consumer expectations via shared contract fixtures without coupling runtime codebases or requiring heavy RPC codegen (directly supports lightweight Option E).  
   URL: https://docs.pact.io/ and https://json-schema.org/
