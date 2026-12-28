# Consolidated Operational Authorization Packet (`VIP-ANTIGRAVITY-OPERATIONAL-COMPLETION-04`)

- **Campaign:** `VIP-ANTIGRAVITY-OPERATIONAL-COMPLETION-04`
- **Milestone:** `M4` (`Early Consolidated Operational Authorization Packet` per Owner Follow-up §4)
- **Status:** `REQUEST_PACKET_ONLY — NO_PROTECTED_OPERATIONS_EXECUTED`
- **Packet Published At (Pre-Convergence Candidate Baseline):** `af6df128ed9728382174e9128cd94364cf35ea86` (Campaign 03 terminal `HEAD`, tree `d793401844c01ddf2182b1c939438c663cb6986f`) — **Convergence Placeholder:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` / `<PENDING_OP04_CONVERGENCE_TREE_SHA>` on `antigravity/vip-operational-completion-04` (to be bound at M5 convergence once Workstream A `F12`, Workstream B `pooled_video_labels`, Workstream C `main@6fd926cbe` integration, Gate-1, and commit-bound Gate-2 successor certification pass).
- **Standing Exclusions:**
  - **CodeScene:** `OUT_OF_SCOPE — OWNER_EXCLUDED`
  - **Gate 3 (Automated cutting, montage, rough-cut/Reels, edit-plan/timeline, NLE, render, media export, output QC):** `OUT_OF_SCOPE_PARKED`

> **Purpose & Non-Blocking Principle (Owner Follow-up §4 & §9):**
> This packet consolidates every missing Owner authority needed to advance from the authorized synthetic/engineering boundary into bounded real-model, real-media, human-evaluation, workload, and production-delivery qualification. Publishing this packet early does **not** authorize executing any protected operation and does **not** pause or terminate ongoing authorized Workstreams A/B/C/M5. Owners may approve items **individually (piecemeal)** or **in dependency-ordered batches** using the checklists in §11 and §3.

---

## 1. Execution Dependency DAG & Smallest Useful Operational Frontier

```text
Authorized Engineering Baseline (M1 F12 + M2 Pooled Labels + M3 Main Compat -> M5 Convergence SHA)
   |
   +--> [1] B12: Bounded Real EG2 MPS Forward Pass (no real media; 1 text + 1 image + 1 synthetic video window)
   |
   +--> [2] C11: Offline Custodian Corpus Admission (5-10 rights-cleared local videos; <5 => INCONCLUSIVE)
           |
           v  (requires [1] B12 + [2] C11)
        [3] A22: Real-Video Sealed Generation Import & Cold-Restart Verification (same 5-10 videos; reuse if compatible)
           |
           +--> [4] B23: Real Semantic Retrieval Live Replay (pinned query session on admitted A22 generation)
           |       |
           |       +--> (with M1 F12 App Sandbox) --> [5] D24 & E21: Sandboxed Native App + Ordinary Stdio MCP Operational Qualification
           |       |
           |       +--> (with M2 pooled_video_labels fix + [2] C11 + [3] A22) --> [6] C12 + C22-C24: Joint Freeze + Blinded Human Study (2 Judges) + Utility Decision
           |
           +--> (with [1] B12 + [4] B23) --> [7] F22: Stepped Representative Workload & Performance Qualification (pilot 5-10 videos first; no unmeasured extrapolation)
                                                   |
                                                   v  (with positive [6] C24 + [5] D24/E21 + [7] F22 + M1 F12 + M3 main-clean CI)
                                                [8] F24: Remaining Delivery, Operational Trust, Developer ID Signing/Notarization, /Applications Install & Canonical-main Merge
```

**Guiding Principles Across All Operations:**
- **Smallest Useful Workload:** Default to `5–10` rights-cleared local videos (`C11` minimum `5` to avoid `INCONCLUSIVE`), single-partition lineage discipline, and one-shot bounded model qualification (`1` model load, `<= 16` encoded inputs on `B12`).
- **Reuse Before Rebuild:** Reuse existing verified local `google/embeddinggemma-2` artifacts (`model_inventory_sha256=2769fd6bf...`), lockfile `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock`, and compatible sealed `A22` generations wherever digest-pinned and unchanged.
- **Zero Disclosure & Zero Source Mutation:** All operations remain strictly local (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `network_egress=false`), read-only on immutable source media (`O_NOFOLLOW`), and retain zero private paths/titles in versioned Git artifacts.

---

## 2. Per-Operation Authorization Specifications (All 11 Mandatory Fields)

### 2.1 `B12` — Bounded Real `EmbeddingGemma-2` MPS Forward Pass

| # | Field | Exact Specification |
|---|---|---|
| **1** | **Exact Candidate / Runtime Identity** | **Candidate:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` on `antigravity/vip-operational-completion-04` (pre-convergence baseline `af6df128e`; `eg2_model_loader.py` & `eg2_runtime.py` frozen read-only).<br>**Model:** `google/embeddinggemma-2` (`model_revision=f9972ac22e696a105c482202646979e33e4b5a1e`, `weights_sha256=197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`, `processor_digest=168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c`, `model_inventory_sha256=2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50` over all 12 `EG2_REQUIRED_ARTIFACTS`), `representation_version="direct-modality-v2"`, `dimension=768`, `dtype="<f4"`, `weight_dtype="bfloat16"`, `device="mps"`, `video_soft_tokens=140`, `image_max_soft_tokens=280`.<br>**Runtime & Lock:** `runtime_identity="eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b"`, `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` (`sha256=f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`, `package_set_sha256=84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b`, Python `3.13.18`, `darwin-arm64`) + `requirements/vip04-mcp.in` (`sha256=b2a3a41c...`), requiring a lock-matched interpreter rather than `.venv`. |
| **2** | **Source Scope** | **Zero real/private media.** Bounded synthetic workload `workload_id="b12-synthetic-1text-2rgb"`: `1` text query + `1` generated RGB image + `1` generated 4-frame video window; `real_media=false`, `persistent_index=false`. Uses pre-existing locally cached model artifacts read-only (zero weight downloads). |
| **3** | **Existing Authorization** | `PREPARED_ONLY`: Model-free `R09-B` prep closed (`72 passed`); `m6-prep/B12_PREFLIGHT_READINESS_TEMPLATE.{md,json}` binds all 22 `B12SyntheticQualificationPrecallBinding` fields (`vip07.b12-synthetic-qualification-binding.v1`) and `EG2ResourceLimits`. |
| **4** | **Missing Authority** | **Owner `B12` Execution Grant:** Written authorization for one-shot bounded `SentenceTransformer(..., device="mps", local_files_only=True, trust_remote_code=False)` load and MPS forward pass against existing verified local model weights, plus provision/authorization of lock-matched Python `3.13.18` runtime matching `vip-eg2-mps-py313-darwin-arm64-v2.lock`. |
| **5** | **Resource Limits** | `EG2ResourceLimits` defaults: `max_model_loads=1`, `max_encoded_inputs=16`, `max_wall_clock_seconds=60.0` (`ITIMER_REAL` `SIGALRM` + `run_with_process_watchdog`), `max_rss_bytes=6,442,450,944` (`6 GiB`), `max_mps_driver_bytes=8,589,934,592` (`8 GiB` via `torch.mps.synchronize()`), `max_temp_bytes=67,108,864` (`64 MiB`), `WorkerGuardian` reap grace `2.0s`. |
| **6** | **Network Restrictions** | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`, `DO_NOT_TRACK=1`, `TOKENIZERS_PARALLELISM=false`, `network_egress=false` (`EG2_OFFLINE_ENV_REQUIRED`), zero Hub lookups, zero cloud disclosure. |
| **7** | **Retention Policy** | One-shot `O_CREAT | O_EXCL | O_NOFOLLOW` claim marker at `attempt_marker_path` retained per attempt; `persistent_index=false` (no vector index retained); model weights remain strictly read-only; stdout/stderr and qualification/failure receipts retained locally with zero secrets/weights committed to Git. |
| **8** | **Abort Conditions** | Missing/mismatched artifact SHA-256 (`model_inventory_sha256`, `weights_sha256`, `processor_digest`), lockfile/interpreter mismatch, `network_egress != false` or missing offline env (`EG2_OFFLINE_ENV_REQUIRED`), MPS unavailable (`EG2_MPS_UNAVAILABLE`), RSS `> 6 GiB`, MPS driver `> 8 GiB`, temp `> 64 MiB`, wall-clock `> 60.0s` (`proc.kill()`), non-unit-norm/non-finite embeddings, processor retention or video-entry correspondence mismatch, or any failed v2 negative probe. Tokenizer `49406`/`49407` warnings follow `OBSERVE_AND_RECORD_WITHOUT_RETUNING`. |
| **9** | **Expected Evidence** | Signed/sealed `vip07.real-eg2-direct-modality-qualification-receipt.v2` (or failure receipt `.v2`) showing `model_loads == 1`, `is_qualified_real_eg2 == true`, `is_test_double == false`, `video_entry_correspondence_valid == true`, `6/6` negative probes `REFUSED`, verbatim stderr tokenizer log, and clean child reap (`returncode == 0`). |
| **10** | **Dependency Releases** | **Prerequisites:** Owner `B12` grant + lock-matched Python `3.13.18` environment + read-only verification of all 12 local model artifacts.<br>**Unlocks:** `A22` (real-video indexing), `F22` (real MPS workload measurement), and Operational `B12` `VERIFIED` state. |
| **11** | **Suggested Sign-Off Checklist** | - [ ] Authorize bounded 1-load `B12` MPS run on existing local `google/embeddinggemma-2` (`f9972ac2...`)<br>- [ ] Authorize/confirm lock-matched Python `3.13.18` environment (`vip-eg2-mps-py313-darwin-arm64-v2.lock`)<br>- [ ] Confirm existing local model cache location (outside Git, read-only) |

---

### 2.2 `C11` — Offline Rights-Cleared Corpus Admission (`5–10` Videos)

| # | Field | Exact Specification |
|---|---|---|
| **1** | **Exact Candidate / Runtime Identity** | **Candidate:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` (`m6-prep/C11_CUSTODIAN_ADMISSION_TEMPLATE.{md,yaml}`, schema `vip.c11.custodian_admission_sheet.v1`; offline governance artifact — zero runtime model execution). |
| **2** | **Source Scope** | **Smallest useful corpus:** `5–10` rights-cleared local videos (`C11-V01`–`C11-V05` required; `C11-V06`–`C11-V10` optional). **Hard `< 5` Guard:** if `< 5` eligible videos exist, abort `C22` freeze and mark study `INCONCLUSIVE`. `max_source_bytes_per_video = 2 GiB`, `max_total_source_bytes = 10 GiB`. Zero unauthorized/private media outside the admitted `5–10` slots. |
| **3** | **Existing Authorization** | `PREPARED_ONLY`: Offline YAML schema & checklist (`C11_CUSTODIAN_ADMISSION_TEMPLATE.{md,yaml}`) delivered in `M6` with zero file reads and zero real paths committed. |
| **4** | **Missing Authority** | **Custodian & Owner Offline Admission Sign-Off:** Completed restricted-vault `C11` sheet recording rights basis (`OWNER_OWNED` / `EXPLICIT_WRITTEN_CONSENT` / `LICENSED_NON_REDISTRIBUTABLE`), `third_party_consent_verified=true`, single-partition `lineage_group_id` assignments (`EVALUATION` vs `DEV_OR_SMOKE`), frozen `title`/`description`/`tags` metadata (zero semantic captions/scores), `expires_at_utc`, and sanitized `decision_id` + `corpus_manifest_digest`. |
| **5** | **Resource Limits** | Governance step consumes zero MPS/GPU; downstream envelope bounded by `C11` `resource_ceiling`: `max_members=10`, `max_occurrences=10`, `max_source_bytes_per_video=2,147,483,648`, `max_total_source_bytes=10,737,418,240`, `max_store_bytes=4,294,967,296`, `max_total_artifact_bytes=2,147,483,648`, `max_window_rows=100,000`. |
| **6** | **Network Restrictions** | `local_only_processing_required=true`, `external_ai_disclosure_permitted=false`, `network_egress_permitted=false`. |
| **7** | **Retention Policy** | Immutable source media remains strictly read-only (`preserve_immutable_original_media=true`); `max_retention_days=30` (aligned with `PersonalLocalStartupConfig.retention_policy.expires_after_days`); `delete_derived_indexes_on_expiry_or_revocation=true`; `delete_preview_caches_on_expiry_or_revocation=true`; `allow_edited_media_export=false`; `allow_embedding_export_outside_vault=false`; **restricted media paths and private titles MUST never enter Git**. |
| **8** | **Abort Conditions** | `declared_eligible_count < 5` or `> 10` (`INCONCLUSIVE` / `STOP_INCOMPLETE_PROVENANCE`), missing rights/consent attestation, cross-partition split of any `lineage_group_id`, expired or revoked slot (`revoked == true`), semantic/AI-generated metadata inside `frozen_metadata`, or any attempt to commit real media paths/titles to Git. |
| **9** | **Expected Evidence** | Restricted-vault signed `C11` YAML sheet + sanitized Git-safe attestation `(decision_id, corpus_manifest_digest, eligible_count, partition_summary)` confirming single-partition lineage and `5 <= eligible <= 10`. |
| **10** | **Dependency Releases** | **Prerequisites:** None on `B12` (offline governance only), though slots require owner-held local media selection.<br>**Unlocks:** `A22` (real-video indexing) and joint freeze at `C12`/`C22`. |
| **11** | **Suggested Sign-Off Checklist** | - [ ] Select `5–10` rights-cleared local videos and assign single-partition `lineage_group_id`s<br>- [ ] Record offline `C11` attestation, expiry window (`<= 30` days), and sanitized `decision_id` / `corpus_manifest_digest`<br>- [ ] Confirm zero private paths/titles leave the restricted vault |

---

### 2.3 `A22` — Real-Video Sealed Generation Import / Compatible Generation Reuse

| # | Field | Exact Specification |
|---|---|---|
| **1** | **Exact Candidate / Runtime Identity** | **Candidate:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` (`src/vip_fvs/cli.py`, `experiments/persistent_local_index/indexer.py` with `#402`/`#422`/`#538` + stream checks, `src/vip_fvs/multi_source_recovery.py`, `src/vip_fvs/ordinary_v2_build_authority.py`, `src/vip_fvs/pilot_trust_config.py`).<br>**Model / Runtime:** Pinned `B12`-qualified `google/embeddinggemma-2` (`f9972ac2...`, `direct-modality-v2`, `vip07-real-eg2-video-direct-modality-v2`) under lock `vip-eg2-mps-py313-darwin-arm64-v2.lock`. |
| **2** | **Source Scope** | Strictly the `5–10` `C11`-admitted local videos (or **digest-verified reuse** of an existing sealed `v2` generation whose `source_sha256`, `source_revision_id`, `selected_stream_index`, `model_inventory_sha256`, and `representation_version` already match `C11` + `B12`). Zero unauthorized host folders (`~/VIP-Workspace` scanned only if explicitly designated and admitted). |
| **3** | **Existing Authorization** | `HELD_OWNER_AUTHORITY`: Synthetic `A11`/`A12`/`A21`/`F21` satisfied (`SATISFIED_SYNTHETIC`); zero real media indexed or touched. |
| **4** | **Missing Authority** | **Owner `A22` Real-Media Indexing / Generation-Admission Grant** + operational `vip_fvs.operational_trust_config.v3` (`BUILD`, `OUTPUT_ATTESTATION`) / `OrdinaryV2BuildPrecallBinding` authority covering the `C11` `decision_id` corpus, plus explicit permission for either fresh sealed index build or digest-verified existing generation admission. |
| **5** | **Resource Limits** | `C11` `resource_ceiling` & `EG2ResourceLimits`: `max_members=10`, `max_occurrences=10`, `max_wall_clock_seconds=600` (stepped per-source watchdog), `max_rss_bytes=6 GiB`, `max_mps_driver_bytes=8 GiB`, `max_temp_bytes=64 MiB`, `max_store_bytes=4 GiB`, `max_total_artifact_bytes=2 GiB`, `max_window_rows=100,000`. |
| **6** | **Network Restrictions** | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `network_egress=false`, `/usr/bin/sandbox-exec` / App Sandbox offline confinement, zero cloud AI or telemetry. |
| **7** | **Retention Policy** | Immutable read-only source access (`O_NOFOLLOW`, `st_mtime_ns`/byte invariance verified before & after); sealed index generation retained inside designated operational workspace/vault subject to `C11` `max_retention_days` (`<= 30` days) and revoked/deleted upon expiry or revocation. |
| **8** | **Abort Conditions** | Missing `B12` pass or `C11` admission, unverified operational trust config/helper digest, `source_sha256` or `selected_stream_index` drift, non-reduced rational timebase (`gcd != 1`), symlink/traversal on source or reservation root (`1777` `/private/tmp` refused), RSS/MPS/disk/wall-time ceiling exceeded, or any `FAILED` source without explicit reconciliation disposition. |
| **9** | **Expected Evidence** | Sanitized `A22` admission & cold-restart receipt recording `generation_id`, `manifest_digest`, `source_revision_id`s (opaque IDs only), `expected_stream_index`, `model_inventory_sha256`, `reused` vs `indexed` counts, zero source file modification (`sha256` + `st_mtime_ns`), and cold-reopen parity with zero hidden rebuilds (`video_encoder_calls == 0` on reopen). |
| **10** | **Dependency Releases** | **Prerequisites:** `B12` (`VERIFIED`) + `C11` (admitted `5–10` videos) + Workstream C `indexer.py`/`generation_provenance.py` convergence.<br>**Unlocks:** `B23` (live replay), `F22` (stepped workload), and `C22` (study input freeze). |
| **11** | **Suggested Sign-Off Checklist** | - [ ] Authorize `A22` sealed generation build (or compatible generation reuse) strictly on `C11` `V01–V10`<br>- [ ] Authorize operational build/attestation trust binding (`vip_fvs.operational_trust_config.v3` or scoped stage-2 authority)<br>- [ ] Confirm target local index directory & `<= 30`-day retention policy |

---

### 2.4 `B23` — Real Semantic Retrieval Live Replay (Non-Scored Smoke & Pinned Session)

| # | Field | Exact Specification |
|---|---|---|
| **1** | **Exact Candidate / Runtime Identity** | **Candidate:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` (`src/vip_fvs/personal_local_library_search.py`, `src/vip_fvs/hybrid_product_serving.py`, `src/vip_fvs/mcp_tools.py`).<br>**Model / Runtime:** Same `B12`-qualified `google/embeddinggemma-2` (`f9972ac2...`, `vip07-real-eg2-point-direct-modality-v2` / `video-direct-modality-v2`, `Retrieval-query` prompt) + pinned `A22` `generation_id`. |
| **2** | **Source Scope** | Read-only queries against the single admitted `A22` generation (`5–10` videos) using **non-study** smoke & negative-control intents (`0` overlap with frozen `C12` study intents!). |
| **3** | **Existing Authorization** | `HELD_OWNER_AUTHORITY`: Unit/integration contracts (`test_personal_local_retrieval_capability.py`, `test_personal_local_model_worker.py`, `test_personal_local_search_transport.py`, `test_d24_actual_pilot_collections_and_previews.py`) preserved; zero live generation accessed. |
| **4** | **Missing Authority** | **Owner `B23` Read-Only Retrieval Release (`RETRIEVAL` role / `AuthorizedLibraryQuery`):** Written authorization to open the sealed `A22` generation and run pinned smoke + negative-control queries via `PersonalLocalLibrarySearchExecutor` and `vip_fvs.mcp_server` / `bridge`. |
| **5** | **Resource Limits** | `PersonalLocalLibraryReadBounds` & `EG2ResourceLimits`: `max_model_loads=1`, bounded query budget (`<= 10` smoke/control queries), `max_result_candidates=100,000`, `max_rss_bytes=6 GiB`, `max_mps_driver_bytes=8 GiB`, `max_wall_clock_seconds <= 60s/query`, `max_temp_bytes=64 MiB`. |
| **6** | **Network Restrictions** | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `network_egress=false`, local-only query expansion fallback (`socket_calls=0`, zero cloud LLM disclosure unless separately authorized). |
| **7** | **Retention Policy** | Ephemeral smoke session logs sanitized (`candidate_ref`, `generation_id`, opaque `occurrence_id`, integer PTS/timebase, latency); zero raw media frames or private paths committed to Git. |
| **8** | **Abort Conditions** | Hidden index mutation or encoder invocation during query (`LIBRARY_SNAPSHOT_MEMBERSHIP_CHANGED`), non-reduced timebase (`gcd != 1`), occurrence/revision/stream mismatch, `B12` profile mismatch (`LIBRARY_RUNTIME_PROFILE_COMMITMENT_MISMATCH`), `network_egress != false`, or query leakage into `C12` held-out intent set. |
| **9** | **Expected Evidence** | Pinned replay receipt containing `session_ref`, `generation_id`, `snapshot_sha256`, CLI vs. `mcp_server` vs. `bridge` deterministic result parity, `source_native` PTS/timebase verification, negative-control refusal/no-match checks, and zero hidden index writes. |
| **10** | **Dependency Releases** | **Prerequisites:** `B12` (`VERIFIED`) + `A22` (admitted live generation).<br>**Unlocks:** `D24`/`E21` (operational GUI & MCP parity) and `C22` (paired study freeze). |
| **11** | **Suggested Sign-Off Checklist** | - [ ] Authorize read-only `B23` live query replay on admitted `A22` generation<br>- [ ] Confirm smoke/negative query set is strictly disjoint from `C12` study intents<br>- [ ] Confirm local-only query expansion (zero cloud AI disclosure) |

---

### 2.5 `D24` & `E21` — Operational Native App (`F12` App Sandbox) & Ordinary Stdio MCP Qualification

| # | Field | Exact Specification |
|---|---|---|
| **1** | **Exact Candidate / Runtime Identity** | **Candidate:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` (`VIPDesktop.app` signed with `apps/macos/VIPDesktop/Resources/VIPDesktop.entitlements` `com.apple.security.app-sandbox = true` + Security-Scoped Bookmarks from Workstream A, plus `scripts/vip_runtime/launch.py` & `src/vip_fvs/mcp_server.py` / `personal_delivery.py`).<br>**Runtime:** Activated immutable release under operational workspace `<OP_WORKSPACE>/runtime/current` referencing `B12` lock-matched Python `3.13.18` and `A22` generation. |
| **2** | **Source Scope** | Admitted `5–10` `C11` local videos inside the `A22`/`B23` generation, selected explicitly by the user/operator via macOS `NSOpenPanel` Security-Scoped Bookmark grant (no broad host filesystem entitlements). |
| **3** | **Existing Authorization** | **`D24`:** `HELD_OWNER_AUTHORITY` (synthetic `POINT` / Index Manager / offline-reattach verified under Seatbelt `F11`; full `D24` held behind `A22`/`B23`/`F12`).<br>**`E21`:** `SATISFIED_SYNTHETIC` (stdio `vip-runtime.sh mcp` & assisted-unavailable fallback verified synthetically; live operational `Personal Local` & `B23` replay held). |
| **4** | **Missing Authority** | **Owner `D24` + `E21` Operational Qualification Grant:** Authorization to launch App-Sandboxed `VIPDesktop.app` (`D24`) and ordinary stdio `vip-runtime.sh mcp` (`E21`) against the operational `A22`/`B23` workspace/Personal-Local release (with local signing identity if testing `withSecurityScope` bookmark persistence across rebuilds, without Developer ID notarization yet). |
| **5** | **Resource Limits** | Same bounded operational workspace (`<= 10` videos), `EG2ResourceLimits` (`6 GiB` RSS / `8 GiB` MPS driver / `64 MiB` temp), `60s` request timeout per search/preview, bounded SQLite collection store (`collections.sqlite3`), clean pre/post `~/Library/Containers/org.centaurioun.vip.local-discovery/` state hygiene. |
| **6** | **Network Restrictions** | `VIPDesktop.entitlements` omits `com.apple.security.network.client` and `com.apple.security.network.server`; `launch.py` verifies `sandbox_check == 1` (or enforces `sandbox-exec` offline fallback); `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `network_egress=false`, zero cloud disclosure. |
| **7** | **Retention Policy** | Operational `collections.sqlite3`, preview cache, and bookmarks restricted to the authorized test workspace/container and cleaned or retained solely per `C11` retention window (`<= 30` days); zero private media titles/paths committed to Git. |
| **8** | **Abort Conditions** | `sandbox_check != 1` on `VIPDesktop` or child `vip_fvs.bridge`, unauthorized access outside Security-Scoped Bookmarks (`~/VIP-Workspace` or unchosen host files must return `EPERM`), silent `evidence_class` fallback or non-reduced timebase (`gcd != 1`), hidden index build during `mcp` with GUI closed, stale `candidate_ref` acceptance, or AVKit seek failure. |
| **9** | **Expected Evidence** | Live App-Sandboxed `D24` trace (VFR/edit-list PTS seek across `AVAssetTrack.segments`, `POINT`/`WINDOW` save, cold restart bookmark restoration & seek, offline/reattach recovery, Bridge respawn) + `E21` ordinary stdio `vip-runtime.sh mcp` trace matching `B23` CLI/GUI parity on the live `A22` generation with `socket_calls=0` fallback. |
| **10** | **Dependency Releases** | **Prerequisites:** Workstream A (`F12` synthetic `PASS`) + Workstream C (`main` reconciled) + `A22` + `B23`.<br>**Unlocks:** Operational `D24` and `E21` sign-off prerequisites for `F24` production release. |
| **11** | **Suggested Sign-Off Checklist** | - [ ] Authorize operational `D24` test of App-Sandboxed `VIPDesktop.app` on `C11`/`A22` workspace<br>- [ ] Authorize operational `E21` stdio `vip-runtime.sh mcp` live replay with GUI closed<br>- [ ] Confirm container/bookmark cleanup policy post-qualification |

---

### 2.6 `C12` + `C22–C24` — Joint Study Freeze, Paired Run, Blinded Human Judges (`2`), & Utility Decision

| # | Field | Exact Specification |
|---|---|---|
| **1** | **Exact Candidate / Runtime Identity** | **Candidate:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` including **Workstream B's verified `(query_id, video_id, source_revision_id)` fix** in `src/vip_fvs/retrieval_study_adapter.py` + `src/vip_fvs/retrieval_study_run.py` + `scripts/vip_prep/c12_dry_run_prep.py` + `docs/superpowers/specs/2026-12-26-vip-c12-study-protocol-readiness.md`.<br>**Model / Runtime:** Exact `B12`/`B23`-pinned `google/embeddinggemma-2` profile (`StudyRunSpec.model_tool_identity` & 3 arm `retrieval_config_digests`: `semantic`, `metadata` `MATCHES_ONLY`, `metadata_forced_top_k_sensitivity` `FORCED_TOP_K`). |
| **2** | **Source Scope** | Exactly the `5–10` `C11`-admitted videos (`|G| in [5, 10]`, `< 5` -> `INCONCLUSIVE`) paired with `24–30` (nominal `28`) frozen English intents across 5 categories (`CTX`, `MOV`, `PAR`, `AMB`, `NEG`) and exhaustive `query_answerability`, `0` overlap with `B23` smoke queries. |
| **3** | **Existing Authorization** | `C12`: `PREPARED_ONLY` (`c12_dry_run_prep.py` verified 28 intents / 230 zero-leakage blind bundles). `C21`: `SATISFIED_SYNTHETIC` (pending Workstream B fix convergence). `C22–C24`: `HELD_OWNER_AUTHORITY` (`GOLD_ACCEPTED=false`, `human_gold_accepted=false`). |
| **4** | **Missing Authority** | **Owner + Study Lead + Custodian `RUL-130B` Joint Freeze & Study Execution Grant:** (a) joint SHA-256 freeze of `C11` + `B12`/`B23` + `C12` query/answerability manifest (`READY_FROZEN`), (b) authorization to execute `C22` paired ranking generation and seal `private_rankings`, (c) staffing/authorization of **two independent blinded human judges (`Judge A`, `Judge B`) + adjudicator** (`C23`), and (d) authority to set `GOLD_ACCEPTED=true` / `human_gold_accepted=true` and record `C24` utility decision. |
| **5** | **Resource Limits** | Bounded `24–30` queries × `3` arms (`72–90` pairs total) on `<= 10` videos, `rank in [1, 10]`, bounded by `C11` `resource_ceiling` (`max_wall_clock_seconds=600`, `6 GiB` RSS, `8 GiB` MPS driver, `64 MiB` temp). |
| **6** | **Network Restrictions** | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `network_egress=false`. **Strict Scientific & Blinding Rule:** Zero AI/LLM/agent consensus substitution for human relevance labels (`PROSPECTIVE_5PLUS5` remains diagnostic-only); 32-byte CSPRNG `run_seed` isolated from `StudyRunResult`; `public_judgments` restricted strictly to `{"judge_id", "query_id", "query", "kind", "video_label", "moment_label"}` with zero `arm_id`, `rank`, `score`, `video_id`, filename, or co-judge leakage. |
| **7** | **Retention Policy** | `private_resolvers` and raw judge clips remain in restricted local vault for `C11` `max_retention_days` (`<= 30` days); anonymized aggregate `StudyRunResult` + `artifact_digest` + kappa + `C24` decision report safe for Git if zero private paths/titles/query-identifying leaks appear. |
| **8** | **Abort Conditions** | Workstream B `(query_id, video_id, source_revision_id)` fix not converged/verified, `< 5` eligible `C11` videos (`INCONCLUSIVE`), incomplete `query_answerability` (`INCOMPLETE_QUERY_ANSWERABILITY`), query overlap with `B23` or metadata gaming, incomplete `|Q|×|A|` pair ledger (`INCOMPLETE_EXECUTION_UNIVERSE`), blinding/score/filename leak to judges, or single-judge substitution (`< 2` independent judges). |
| **9** | **Expected Evidence** | Immutable `C22` joint-freeze digest, sealed `StudyRunResult` (`artifact_digest`), `C23` independent `(Judge A, Judge B)` video & moment contingency matrices + `LINEAR`/`QUADRATIC` weighted kappas + adjudication log, and `C24` `recompute_metrics` parity across `top_k=5` (immutable primary), `top_k=10` (secondary), and small-gallery `Top-1`/`Top-3` diagnostics yielding an explicit utility disposition (`UTILITY_ESTABLISHED` / `INCONCLUSIVE` / `NOT_ESTABLISHED`). |
| **10** | **Dependency Releases** | **Prerequisites:** Workstream B (`CONFLICTING_POOLED_VIDEO_LABELS` fixed & verified) + `C11` + `A22` + `B23` + `C12` query freeze.<br>**Unlocks:** `F24` production-readiness utility gate (`C24`). |
| **11** | **Suggested Sign-Off Checklist** | - [ ] Approve `C12` frozen query & `query_answerability` manifest (`24–30` intents, `0` `B23` overlap)<br>- [ ] Authorize `C22` joint freeze & paired ranking seal (`RUL-130B`)<br>- [ ] Designate `Judge A`, `Judge B`, and `Adjudicator` for `C23` blinded evaluation and authorize `C24` utility decision |

---

### 2.7 `F22` — Stepped Representative Local Workload & Performance Qualification

| # | Field | Exact Specification |
|---|---|---|
| **1** | **Exact Candidate / Runtime Identity** | **Candidate:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` (`experiments/persistent_local_index/*`, `src/vip_fvs/semantic_index.py`, `src/vip_fvs/multi_source_recovery.py`, `src/vip_fvs/personal_model_resources.py`, extending `scripts/vip_prep/f22_bounded_generated_prep.py` methodology to real admitted workloads).<br>**Model / Runtime:** `B12`-qualified `google/embeddinggemma-2` (`f9972ac2...`, `mps`, `bfloat16`) under `vip-eg2-mps-py313-darwin-arm64-v2.lock`. |
| **2** | **Source Scope** | **Stepped local progression starting at the smallest useful pilot:** Step 1 = `5–10` `C11`/`A22`-admitted real videos (measuring real decode + EG2 MPS indexing, cold `open_generation_for_query` vs retrieval split, and interrupted recovery). Larger steps (e.g., expanded admitted corpus) require explicit step sign-off and **must not extrapolate** beyond measured hours. |
| **3** | **Existing Authorization** | `PREPARED_ONLY`: `scripts/vip_prep/f22_bounded_generated_prep.py` verified instrumentation on 3 tiny generated clips (`fake_embedder_used=true`), closing `R09-C` `NOT_OBSERVED` instrumentation structure only. |
| **4** | **Missing Authority** | **Owner `F22` Stepped Workload Grant:** Written authorization to execute timed real-media/real-MPS indexing, cold-open vs retrieval splitting, and interrupted-build recovery benchmarks on Step 1 (`5–10` admitted videos), plus explicit ceiling threshold before any larger step. |
| **5** | **Resource Limits** | Per-step hard ceilings: `max_rss_bytes=6 GiB` (`6,442,450,944`), `max_mps_driver_bytes=8 GiB` (`8,589,934,592`), `max_temp_bytes=64 MiB` (`67,108,864`), `max_wall_clock_seconds=600` (Step 1 build/recovery ceiling; `60s` per-query retrieval ceiling), `max_store_bytes=4 GiB`, `max_total_artifact_bytes=2 GiB`. |
| **6** | **Network Restrictions** | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `network_egress=false`, zero external telemetry/upload. |
| **7** | **Retention Policy** | Benchmark JSON/Markdown receipts retain sanitized aggregate timings, RSS/MPS peaks, row counts, and recovery counters only; temporary benchmark indexes cleaned on completion or held within `C11` `<= 30`-day vault retention; zero private paths/titles in Git. |
| **8** | **Abort Conditions** | Exceeding `6 GiB` RSS, `8 GiB` MPS driver, `64 MiB` temp, or step wall-clock ceiling; SQLite/memmap corruption across simulated interrupt/resume; source file mutation (`sha256`/`mtime` drift); thermal/OS kill; or any attempt to claim `~400h` archive capacity without direct measurement. |
| **9** | **Expected Evidence** | Sanitized `F22` stepped workload report recording exact admitted video count & total media duration, `build_wall_ms`, peak RSS & MPS driver bytes, `p50/p95/max` cold `open_generation_for_query` vs real-EG2 retrieval latency, and real-media `MultiSourceRunJournal` interrupt/resume counters (`reused`, `reindexed`, `skipped/failed`). |
| **10** | **Dependency Releases** | **Prerequisites:** `B12` (`VERIFIED`) + `C11` + `A22` + `B23` + Workstream C (`#543` WAL compaction + `#422`/`#538` indexer convergence).<br>**Unlocks:** `F24` supported-workload performance sign-off. |
| **11** | **Suggested Sign-Off Checklist** | - [ ] Authorize `F22` Step 1 measurement on the `5–10` `C11`/`A22` admitted videos with real `EG2` MPS<br>- [ ] Confirm whether a Step 2 larger admitted corpus measurement is requested after Step 1 review (or defer Step 2) |

---

### 2.8 `F24` — Remaining Production Delivery, Trust, Signing, Install & Canonical-`main` Merge Prerequisites

| # | Field | Exact Specification |
|---|---|---|
| **1** | **Exact Candidate / Runtime Identity** | **Candidate:** `<PENDING_OP04_CONVERGENCE_HEAD_SHA>` on `antigravity/vip-operational-completion-04` (conflict-free Draft PR against `main@6fd926cbe` or latest reconciled `main`, hosted CI green excluding CodeScene, commit-bound Gate 2 certification `>= 8.0 / 10`).<br>**Artifacts:** `VIPDesktop.app` (App-Sandboxed `F12`), `scripts/vip_runtime/{build_release,runtime_release,launch,vip-runtime.sh}`, lock-matched Python `3.13.18` (`vip-eg2-mps-py313-darwin-arm64-v2.lock` + `vip04-mcp.in`), `/Library/Application Support/Centaurioun/VIP/` trust root (`operational-trust.json`, `operational-trust.sha256`, `SourceAuthorityHelper`). |
| **2** | **Source Scope** | Production host deployment & integration surface: `/Applications/VIPDesktop.app`, `/Library/Application Support/Centaurioun/VIP/`, user operational workspace (`~/VIP-Workspace` or designated workspace), MCP client registration, and canonical `main` branch. |
| **3** | **Existing Authorization** | `F24`: `SATISFIED_SYNTHETIC` (isolated install/upgrade/rollback, `runtime.json.bak`, user SQLite/MCP preservation, `launch.py -P -B`/`chdir` verified). Production signing, trust provisioning, `/Applications` install, operational DB migration, and canonical-`main` merge remain **`HELD_OWNER_AUTHORITY`**. |
| **4** | **Missing Authority** | **Explicit Owner Production & Merge Authorizations (5 distinct sub-decisions):**<br>(a) Provision lock-matched Python `3.13.18` (`vip-eg2-mps-py313-darwin-arm64-v2.lock` + `vip04-mcp.in`) as production runtime (keeping `.venv` isolated for dev/tests);<br>(b) Provision root-owned `/Library/Application Support/Centaurioun/VIP/{operational-trust.json,operational-trust.sha256,SourceAuthorityHelper}` (`vip_fvs.operational_trust_config.v3`, `ECDSA_P256_SHA256`, `CS_REQUIRE_LV` + `CS_RUNTIME`);<br>(c) Authorize Apple Developer ID Application signing + Hardened Runtime + Apple notarization of App-Sandboxed `VIPDesktop.app` (`F12`);<br>(d) Authorize `/Applications/VIPDesktop.app` install + operational workspace activation/upgrade (preserving existing `collections.sqlite3`/MCP config);<br>(e) Authorize canonical `main` merge (PR acceptance) and Gate promotion. |
| **5** | **Resource Limits** | Production operational bounds enforce `EG2ResourceLimits` (`6 GiB` RSS / `8 GiB` MPS driver / `64 MiB` temp / `60s` query watchdog), atomic `runtime/current` swaps with `ACTIVE_OWNER_OR_LOCK_BUSY` refusal while live workers/MPS locks are active, and `runtime.json.bak` rollback preservation. |
| **6** | **Network Restrictions** | Production runtime preserves strict `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, zero network entitlements in `VIPDesktop.entitlements`, and zero cloud AI egress. *(Only Apple notarization `notarytool` submission of the compiled binary — zero media/user data — and optional local package wheel fetch for lock-matched Python env touch Apple/PyPI endpoints if authorized.)* |
| **7** | **Retention Policy** | Prior `runtime/releases/<id>` retained for instant `rollback_release`; `config/runtime.json.bak` preserved; user `indexes/`, `libraries/`, `config/mcp-client.json`, and `collections.sqlite3` strictly preserved across upgrades/rollbacks; zero credentials/private keys/certs committed to Git. |
| **8** | **Abort Conditions** | Unresolved `F12` or `CONFLICTING_POOLED_VIDEO_LABELS` defect, negative/inconclusive `C24` without explicit Owner waiver, failed `D24`/`E21` operational parity, lockfile/interpreter mismatch (`runtime_release.py` MUST NOT be weakened), unverified `/Library/Application Support/Centaurioun/VIP/` digest, `ACTIVE_OWNER_OR_LOCK_BUSY` during activation, Gate-1/hosted CI failure, or unapproved canonical-`main` divergence. |
| **9** | **Expected Evidence** | Notarization/stapling & `spctl --assess` / `codesign --verify --deep --strict` receipts, `/Library/Application Support/Centaurioun/VIP/` digest verification receipt, clean install + upgrade + rollback + user-data-preservation receipt on the operational workspace, conflict-free hosted CI green PR (excluding CodeScene), and commit-bound Gate 2 Conclusion B `>= 8.0 / 10` certification. |
| **10** | **Dependency Releases** | **Prerequisites:** Convergence of M1 (`F12`) + M2 + M3 (`main`-clean PR) + M5 (`>= 8.0` Conclusion A) **AND** operational chain `B12` + `C11` + `A22` + `B23` + `D24`/`E21` + `C12`/`C22–C24` + `F22`.<br>**Unlocks:** Full `VIP-FIN-26` product completion (`Conclusion B`) and Gate promotion. |
| **11** | **Suggested Sign-Off Checklist** | - [ ] **(F24-a)** Authorize lock-matched production Python env (`vip-eg2-mps-py313-darwin-arm64-v2.lock`)<br>- [ ] **(F24-b)** Authorize `/Library/Application Support/Centaurioun/VIP/` trust & `SourceAuthorityHelper` provisioning<br>- [ ] **(F24-c)** Authorize Developer ID signing & notarization of App-Sandboxed `VIPDesktop.app`<br>- [ ] **(F24-d)** Authorize `/Applications` deployment & operational workspace activation<br>- [ ] **(F24-e)** Authorize canonical-`main` merge & Gate promotion *(hold until all above receipts pass)* |

---

## 3. Master Owner Decision Sheet (Batched or Piecemeal Approval)

The Owner may approve **Batch 1** immediately alongside Campaign 04 convergence (`<PENDING_OP04_CONVERGENCE_HEAD_SHA>`) without unlocking real-media/study/production gates prematurely:

| Batch | Operations | Gate Preconditions Before Execution | Approval Option (`APPROVE` / `HOLD` / `PIECEMEAL`) |
|---|---|---|---|
| **Batch 1 (Immediate Model & Corpus Prep)** | **`B12` + `C11`** | Lock-matched Python `3.13.18` env + read-only 12-file `EG2` artifact check (`B12`); Owner offline selection of `5–10` rights-cleared local videos (`C11`) | `[ ] APPROVE B12` · `[ ] APPROVE C11` · `[ ] HOLD` |
| **Batch 2 (Live Generation & Retrieval)** | **`A22` + `B23`** | `B12` PASS + `C11` `5–10` videos admitted + M3 `indexer.py` convergence | `[ ] APPROVE A22` · `[ ] APPROVE B23` · `[ ] HOLD` |
| **Batch 3 (Operational App, MCP, Study & Stepped Workload)** | **`D24` + `E21` + `C12/C22–C24` + `F22`** | M1 `F12` + M2 pooled-labels fix + M5 convergence + `A22` + `B23` + `2` human judges (`C23`) | `[ ] APPROVE D24/E21` · `[ ] APPROVE C12/C22-C24` · `[ ] APPROVE F22 (Step 1)` · `[ ] HOLD` |
| **Batch 4 (Production Release & Canonical `main` Merge)** | **`F24 (a–e)`** | All Batch 1–3 receipts PASS + positive `C24` utility + hosted CI green on Campaign 04 PR | `[ ] HOLD UNTIL BATCH 1-3 RECEIPTS` *(recommended)* |
