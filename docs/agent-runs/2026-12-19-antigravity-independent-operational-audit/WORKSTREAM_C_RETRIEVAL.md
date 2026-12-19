# Workstream C — Retrieval, Media and Performance Correctness

- **Audit ID:** `VIP-INDEPENDENT-OPERATIONAL-AUDIT-01`
- **Audited Candidate Commit:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Audited Tree:** `7ed9a9a3f78b934727be5525735d56d38fac2ebb`
- **Workstream Owner:** `ret-audit`
- **Scope:** Local multimodal model integration, model/processor identity, embeddings & scoring, English/Turkish compatibility, PTS/timebase & VFR correctness, FFmpeg/FFprobe usage, 4-frame windowing, AVKit playback mapping, duplicate occurrences, artifact reuse & invalidation, incremental indexing, coverage/exclusions, Desktop/MCP parity, ~400-hour scaling bottlenecks.
- **Evidence Boundary:** Static code inspection only (`NOT_OBSERVED` for live media, model inference, semantic retrieval quality, and wall-clock benchmarks). Zero real media, model weights, or network commands were executed.

## Executive Summary

| Severity | Count | Finding IDs |
| :--- | :---: | :--- |
| P0 | 0 | — |
| P1 | 6 | `VIP-AUD-C001`, `VIP-AUD-C002`, `VIP-AUD-C003`, `VIP-AUD-C004`, `VIP-AUD-C005`, `VIP-AUD-C006` |
| P2 | 4 | `VIP-AUD-C007`, `VIP-AUD-C008`, `VIP-AUD-C009`, `VIP-AUD-C010` |
| P3 | 0 | — |

### Key Positive Controls Observed
- **Exact rational PTS/timebase math:** `personal_production.py:125-135` (`stream_timing`), `eg2_runtime.py:173-214`, `personal_delivery.py:184`, and `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:145-157` represent timestamps as exact integers + rational `timebase_num/timebase_den` (never `seconds * nominal_fps`).
- **Native frame timing verification:** `personal_production.py:178-208` uses `-copyts -fps_mode passthrough` and verifies `showinfo` timebase and strictly increasing `pts < end`.
- **Desktop/MCP search parity:** Both Desktop (`DeliveryService.desktop`) and MCP (`run_surface("mcp")`) dispatch `library_search` through the exact same `LibraryManagement._dispatch` -> `personal_library_publication.search()` path and shared `owner.sock` model worker.
- **Duplicate-content vector reuse:** `personal_production.py:390-415` groups identical `sha256` files so each unique video is decoded/encoded once while preserving distinct `occurrence_bindings` per occurrence, and `personal_library_publication.py:229-236` allows vector reuse across occurrence-binding changes.
- **Model/processor pinning:** `personal_production.py:259-261,348-359` pins `model_inventory_sha256`, `processor_digest`, `d01_fingerprint`, `768`-dim `<f4` L2 embeddings, `offline` env flags, and `mps` device.

---

## Findings

### VIP-AUD-C001 — Multiplicative `O(W × S)` full-file SHA-256 re-hashing during indexing
- **Finding ID:** `VIP-AUD-C001`
- **Concise title:** Multiplicative `O(W × S)` full-file SHA-256 re-hashing during indexing
- **Workstream:** `C`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:116-123`; `src/vip_fvs/personal_production.py:155,223,397`; `src/vip_fvs/personal_library_indexing.py:180,204,222,249,269,306,312`; `src/vip_fvs/personal_library_publication.py:184`
- **Affected component:** Personal-local indexing pipeline (`DeliveryService.process` -> `prepare_library` -> `execute_video_index_job` -> `finish_video_index_job` -> `publish`)
- **Violated invariant/expected behavior:** Source integrity verification during indexing should scale linearly `O(S)` (or a small constant multiple of total archive bytes `S`), not multiplicatively with the number of temporal windows `W`.
- **Actual implementation behavior:** Observed via static inspection: `verify_source_revision()` unconditionally re-reads and SHA-256 hashes the entire source file from byte 0 (`personal_library_inventory.py:256`). It is called inside per-window and per-unit loops:
  - `personal_delivery.py:116`: `scan_inventory(source)` (1× full library)
  - `personal_production.py:155,223`: 2× per unique video inside `decode_windows()`
  - `personal_production.py:397`: 1× per duplicate member in `prepare_library()`
  - `personal_delivery.py:121`: `scan_inventory(source)` (1× full library)
  - `personal_library_indexing.py:180`: once per `(unit, occurrence_binding)` (`W × D`)
  - `personal_library_indexing.py:204`: once per `ordered_fingerprints` (`W`)
  - `personal_library_indexing.py:222`: once per unit in batch (`W`)
  - `personal_library_indexing.py:249`: once per unit before commit (`W`)
  - `personal_library_indexing.py:269`: once per unit before finalization (`W`)
  - `personal_library_indexing.py:306,312`: 2× per declared inventory member in `finish_video_index_job()`
  - `personal_library_publication.py:184`: `scan_inventory(root, previous=inventory)` (1× full library)
  - For one unique 10-minute video (75 windows, ~1 GB), this is `1 + 2 + 75×5 + 2 + 1 + 1 = 382` full file reads (~382 GB I/O for a 1 GB file). For a 17-minute video (128 windows), `647` full reads.
- **Failure prerequisites:** Any indexing run on non-trivial video files; worsens linearly with video duration `W` and duplicate count `D`.
- **Reachability analysis:** Directly reachable on every `DeliveryService.process()` production indexing job.
- **Relevant safeguards:** `verify_source_revision()` uses `O_NOFOLLOW`, `dir_fd`, and `samestat()` to detect path swaps/mutations.
- **Relevant tests:** `NOT_OBSERVED` (no scaling/I/O-count assertion found in priority files).
- **Minimal reproduction (if safe/available):** Static call-count analysis (no real media needed). A generated fixture test counting `_stable_file_digest` invocations on a 10-window synthetic video would confirm `O(W)` calls.
- **Expected user/system impact:** Extreme disk I/O amplification, slow indexing even on small real libraries, severe battery/SSD wear, and infeasibility at ~400-hour archive scale (180,000 windows).
- **Smallest proposed remediation:** Deduplicate `verify_source_revision()` per unique `(occurrence_id, source_revision_id)` per phase (once at decode start/end, once before indexing commit batch, once at finalization/publish) instead of inside every per-window loop, while keeping fd-pinned `samestat()` metadata checks inside inner loops.
- **Proposed regression test:** Unit test with a 12-window synthetic video asserting `_stable_file_digest` call count per file is bounded by a small constant `<= 6`, independent of `W`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Actual wall-clock impact on Apple Silicon NVMe / external HDD (`NOT_OBSERVED`).

---

### VIP-AUD-C002 — Hard 512-frame (~17 min) per-video cap and 1 GiB global staging budget
- **Finding ID:** `VIP-AUD-C002`
- **Concise title:** Hard 512-frame (~17-minute) per-video cap and 1 GiB global staging directory block long videos and large libraries
- **Workstream:** `C`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_production.py:111-122,170-172,205-208,394-415`; `src/vip_fvs/personal_delivery.py:113,120`
- **Affected component:** Frame decoding & staging (`decode_windows`, `sample_budget`, `prepare_library`)
- **Violated invariant/expected behavior:** Indexing should stream/bound per-video or per-window temporary storage and support videos longer than ~17 minutes on a personal video archive (eventual ~400 hours).
- **Actual implementation behavior:** Observed via static inspection:
  - `sample_budget()` (`personal_production.py:113-114`) computes `remaining = (1 << 30) - sum(item.stat().st_size for item in stage.iterdir())` and `limit = min(512, remaining // FRAME_LIMIT - 2)`.
  - At 1 frame per 2 seconds (`personal_production.py:175`), 512 frames caps every individual video at **~1024 seconds (~17 min 4 sec)**. Longer videos fail with `SAMPLE_LIMIT_EXCEEDED` (line 122).
  - `prepare_library()` (`personal_production.py:398`) decodes **all** unique videos into the single 1 GiB `stage` directory **before** `execute_video_index_job()` encodes a single window. No staged frame is deleted until the entire `TemporaryDirectory` exits (`personal_delivery.py:113`).
  - Worst-case (`FRAME_LIMIT = 1 MiB`), `STAGING_EXHAUSTED` triggers at ~1,022 frames (~34 minutes of total library video). For 400 hours (720,000 frames), even at 200 KB/PNG, total staging would be ~144 GB.
- **Failure prerequisites:** Any single video > ~17 minutes, or any library whose decoded RGB8 PNG frames exceed the 1 GiB global budget.
- **Reachability analysis:** Directly reachable on normal personal video libraries (e.g., lectures, events, trips, recordings > 17 min or cumulative > 1 GiB staged PNGs).
- **Relevant safeguards:** `sample_budget()` fails closed with `SAMPLE_LIMIT_EXCEEDED` or `STAGING_EXHAUSTED` (both exposed in `personal_delivery.py:153`).
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Static inspection; synthetic test with a 1030-second video stream or cumulative staged files > 1 GiB.
- **Expected user/system impact:** Normal long videos and multi-hour libraries cannot be indexed at all.
- **Smallest proposed remediation:** Decode, encode, persist, and unlink staged frames **per video (or per bounded chunk of windows)** in a streaming pipeline so `stage` holds only one window/batch at a time, and remove/raise the 512-frame per-video cap with bounded chunking.
- **Proposed regression test:** Unit test verifying a 600-frame synthetic stream and a 3-video library exceeding aggregate staging limit both succeed with peak stage bytes bounded to one chunk.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact average PNG byte size on real personal video frames (`NOT_OBSERVED`).

---

### VIP-AUD-C003 — Every `library_search` hashes all 5 artifacts 2× and `vectors` 3×; `library_status` hashes all 5 artifacts 2× per poll
- **Finding ID:** `VIP-AUD-C003`
- **Concise title:** Redundant full-artifact SHA-256 verification on every search query and status poll
- **Workstream:** `C`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_publication.py:90-122,150-159,203-210,246,254`; `src/vip_fvs/personal_library_generation.py:244-293`; `src/vip_fvs/personal_library_management.py:84-101`
- **Affected component:** Search query & status read path (`completed_generation`, `_generation`, `_matrix`, `search`, `library_status`)
- **Violated invariant/expected behavior:** Query serving against an already-sealed immutable generation should read only the vector matrix (or reuse an authenticated in-memory/mmap handle pinned by generation digest), avoiding full-file cryptographic re-reads of unrelated multi-hundred-MB artifacts on every query and status poll.
- **Actual implementation behavior:** Observed via static inspection:
  - `_generation()` (`personal_library_publication.py:93-98`) reads the entire contents of `manifest`, `database`, `vectors`, `finalization_intent`, and `seal_receipt` into memory (`_read(..., 1_000_000_000)`) and SHA-256 hashes them.
  - Line 121 then calls `verify_generation_artifacts()`, which (`personal_library_generation.py:254-287`) opens, reads, and SHA-256 hashes all 5 artifacts a **second time**.
  - `search()` (`personal_library_publication.py:246,254`) calls `completed_generation()` and then calls `_matrix()`, which reads and SHA-256 hashes `vectors` a **third time**.
  - `library_status` (`personal_library_management.py:91`) calls `completed_generation()` on every poll, hashing all 5 artifacts twice just to return `coverage`, `included`, and `excluded`.
- **Failure prerequisites:** Any search or status poll on a published library; latency/RAM scales linearly with `2×(database + vectors) + vectors`.
- **Reachability analysis:** Directly reachable on every Desktop and MCP `library_search` and `library_status` call.
- **Relevant safeguards:** Full digest verification detects on-disk tampering at the cost of severe read amplification.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Static call trace.
- **Expected user/system impact:** High query latency and CPU/I/O saturation; for a ~400-hour archive (~553 MB `vectors.f32` + ~500 MB SQLite DB), every single query reads and hashes **~2.6 GB** from disk before model inference. Status polling also churns gigabytes.
- **Smallest proposed remediation:** Eliminate the duplicate `verify_generation_artifacts()` pass inside `_generation()`, verify sealed artifacts once at generation open/change (keyed by generation digest + `st_dev`/`st_ino`/`st_mtime_ns`/`st_size`), and cache the read-only manifest metadata & memory-mapped `vectors.f32` matrix per pinned generation digest.
- **Proposed regression test:** Unit test asserting a second consecutive `library_search` and `library_status` on an unchanged generation does not re-hash `database` or `vectors`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact query latency with macOS unified buffer cache warm vs cold (`NOT_OBSERVED`).

---

### VIP-AUD-C004 — Query UTF-8 byte-length mismatch (4096 vs 1024) crashes the shared model worker
- **Finding ID:** `VIP-AUD-C004`
- **Concise title:** Query UTF-8 byte-length mismatch (4096 vs 1024 bytes) terminates the shared production model worker
- **Workstream:** `C`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_publication.py:243`; `src/vip_fvs/personal_production.py:289,337-339`
- **Affected component:** Query validation & shared model worker (`search`, `infer`, `production_worker`)
- **Violated invariant/expected behavior:** Public/API query validation bounds must match the worker's internal limit, and an invalid input must return a recoverable validation error without terminating the resident model worker process.
- **Actual implementation behavior:** Observed via static inspection:
  - `personal_library_publication.search()` (line 243) accepts queries with `len(query.encode()) <= 4096`.
  - `personal_production.infer()` (line 289) rejects any text with `len(t.encode()) > 1024` by raising `ValueError("INVALID_TEXT")`.
  - `personal_production.production_worker()` (lines 337-339) catches `Exception`, sends `{"kind": "error", "code": "PRODUCTION_INFERENCE_FAILED"}`, and executes `return`, **exiting the worker process**.
  - Turkish queries using 2-byte UTF-8 characters (`ş`, `ğ`, `ı`, `İ`, `ö`, `ü`, `ç`) reach 1024 bytes with fewer characters than ASCII English queries (as few as 513 characters).
- **Failure prerequisites:** Any search query between 1025 and 4096 UTF-8 bytes submitted via Desktop or MCP `library_search`.
- **Reachability analysis:** Directly reachable from both Desktop and MCP `library_search`.
- **Relevant safeguards:** None between `search()` and `infer()` for the 1025–4096 byte range.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Submit a 1025-byte UTF-8 query (e.g., `"ş" * 513`) to `search()` against a running `production_worker` (do not run against live model in this audit).
- **Expected user/system impact:** Valid long queries fail with opaque `PRODUCTION_INFERENCE_FAILED`, kill the resident model worker, disrupt concurrent indexing/search, and force a full cold model reload.
- **Smallest proposed remediation:** Align `personal_library_publication.search()` to reject `len(query.encode()) > 1024` (matching `infer()`), AND handle deterministic input-validation errors (`ValueError`) inside `production_worker()` without exiting the worker loop.
- **Proposed regression test:** Unit test verifying a 1025-byte UTF-8 Turkish query is rejected cleanly at `search()` with `LIBRARY_QUERY_INVALID` and does not kill a fake worker.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact model tokenizer behavior on Turkish vs English text (`NOT_OBSERVED` — requires real-model benchmark).

---

### VIP-AUD-C005 — `resolve_playback()` performs full-library `scan_inventory()` on every playback click
- **Finding ID:** `VIP-AUD-C005`
- **Concise title:** `resolve_playback()` hashes the entire video library on every playback click
- **Workstream:** `C`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:165-185`
- **Affected component:** Desktop original-source playback (`library_playback` -> `resolve_playback`)
- **Violated invariant/expected behavior:** Resolving playback for one `(occurrence_id, source_revision_id)` should look up only that single file's recorded relative path and verify that file directly (`O(file_size)` or metadata check), never scanning and SHA-256 hashing every unrelated video in the library.
- **Actual implementation behavior:** Observed via static inspection: `resolve_playback()` line 169 runs `scan_inventory(root)`, which recursively walks the entire library root and computes full SHA-256 digests of **every** video file, just to find one matching `(occurrence_id, source_revision_id)`. It then runs `ffprobe` (line 174) and calls `verify_source_revision(root, entry)` (line 183), hashing the target file a **second** time.
- **Failure prerequisites:** Any `library_playback` request from the Desktop UI.
- **Reachability analysis:** Directly reachable on every "Play" click in `PersonalLibraryManagement.swift:142`.
- **Relevant safeguards:** `STALE_PLAYBACK_SOURCE` and `PLAYBACK_TIMING_MISMATCH` checks correctly refuse modified/mismatched sources.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Static inspection.
- **Expected user/system impact:** Unacceptable playback latency on any multi-GB library; completely unusable on a ~400-hour archive where clicking "Play" triggers full-archive I/O.
- **Smallest proposed remediation:** Look up the target entry's `relative_path` directly from the sealed generation's persisted inventory record (already loaded/verified in `DeliveryService.desktop` lines 77-89), then call `verify_source_revision(root, entry)` once on that single file only.
- **Proposed regression test:** Unit test with 5 synthetic videos asserting `library_playback` reads/hashes only the requested video file, not the other 4.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Actual playback-start latency on real external storage (`NOT_OBSERVED`).

---

### VIP-AUD-C006 — Hidden/sidecar files force `coverage_state="PARTIAL"`; single unreadable entry blocks entire publish
- **Finding ID:** `VIP-AUD-C006`
- **Concise title:** macOS hidden/sidecar files force `PARTIAL` coverage; any single unreadable entry blocks publishing the entire library
- **Workstream:** `C`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_inventory.py:154-180`; `src/vip_fvs/personal_library_publication.py:110-118`; `src/vip_fvs/personal_library_generation.py:161-163,186-205`
- **Affected component:** Inventory classification & generation coverage validation
- **Violated invariant/expected behavior:** Non-video hidden metadata files (e.g., `.DS_Store`, `._*`) and sidecars (`.srt`, `.jpg`, `.txt`) should be reported separately from excluded videos so a fully indexed video folder accurately reports `COMPLETE` coverage; a single unreadable stray subfolder/file should optionally be surfaced as `PARTIAL` rather than blocking all readable videos.
- **Actual implementation behavior:** Observed via static inspection:
  - `personal_library_inventory.py:157-159,178-180` appends `HIDDEN_SKIPPED` and `UNSUPPORTED_FORMAT` to `snapshot.issues`.
  - `personal_library_publication.py:110-117` converts **every** `InventoryIssue` unconditionally into `excluded_occurrences` and sets `coverage_state = "PARTIAL" if exclusions else "COMPLETE"`.
  - `personal_library_generation.py:161-163` rejects the entire generation manifest (`LIBRARY_GENERATION_INVENTORY_NOT_VERIFIED`) if **any** issue has code in `{"DIRECTORY_UNAVAILABLE", "SOURCE_UNAVAILABLE", "SOURCE_REVISION_CHANGED"}`.
- **Failure prerequisites:** Any real macOS folder containing `.DS_Store`, AppleDouble `._*` files, thumbnails, subtitles, or one unreadable file/subfolder.
- **Reachability analysis:** Virtually guaranteed on real personal macOS video directories.
- **Relevant safeguards:** Refusing `SOURCE_REVISION_CHANGED` prevents publishing a torn snapshot of a changing file.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Create a temp directory with one valid `.mp4` and one `.DS_Store` file; `scan_inventory()` emits `HIDDEN_SKIPPED`, causing `_generation()` to emit `coverage_state="PARTIAL"`.
- **Expected user/system impact:** Misleading `PARTIAL` coverage badge on 100%-indexed libraries (masking genuine exclusions), and hard publish failure when a single stray directory lacks read permission.
- **Smallest proposed remediation:** Distinguish benign ignored filesystem items (`HIDDEN_SKIPPED`, `UNSUPPORTED_FORMAT` non-video files) from `excluded_occurrences` in coverage computation while still reporting them transparently as ignored counts. Keep `SOURCE_REVISION_CHANGED` as hard-fail.
- **Proposed regression test:** Unit test with `.mp4` + `.DS_Store` + `.txt` asserting `coverage_state == "COMPLETE"` and ignored count == 2; separate test with `SYMLINK_SKIPPED` or unreadable video asserting explicit `PARTIAL` / refusal policy.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None on code behavior; UX wording preference for ignored files is an Owner decision.

---

### VIP-AUD-C007 — `reuse_current()` fails on `relocation_candidate_for` mismatch and `scan_inventory()` never caches digests
- **Finding ID:** `VIP-AUD-C007`
- **Concise title:** `reuse_current()` inconsistency with `relocation_candidate_for` and missing incremental digest cache in `scan_inventory()`
- **Workstream:** `C`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_publication.py:184-188,289`; `src/vip_fvs/personal_library_inventory.py:113,182-199`
- **Affected component:** Incremental indexing / unchanged no-op (`scan_inventory`, `reuse_current`)
- **Violated invariant/expected behavior:** Re-indexing an unchanged library should be a fast no-op consistent with `publish()`'s handling of `relocation_candidate_for`, and unchanged files should not require redundant full-byte hashing in repeated scans.
- **Actual implementation behavior:** Observed via static inspection:
  - `publish()` (lines 185-187) strips `relocation_candidate_for=None` before comparing `observed.entries` to `inventory.entries`. `reuse_current()` (line 289) compares `scan_inventory(root) != inventory` **without** stripping `relocation_candidate_for`, which causes a spurious `SOURCE_REVISION_CHANGED` if `inventory` carried a relocation hint.
  - `scan_inventory()` (line 182) always calls `_stable_file_digest()` even when `previous` has an entry with identical `(size_bytes, modified_ns)` (and `personal_delivery.py:116,121` never passes `previous`).
- **Failure prerequisites:** `reuse_current` called with an `InventorySnapshot` containing `relocation_candidate_for != None`; incremental re-scan of a large unchanged archive.
- **Reachability analysis:** `reuse_current()` bug is latent in `personal_delivery.py` (since line 116 calls `scan_inventory(source)` without `previous`) but reachable by direct callers; missing incremental cache affects every re-index.
- **Relevant safeguards:** Full hashing guarantees detection of silent same-mtime/same-size corruption.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Static inspection.
- **Expected user/system impact:** On a ~400-hour archive, every unchanged re-index still reads 100% of archive bytes (twice via `personal_delivery.py:116` + `reuse_current:289`).
- **Smallest proposed remediation:** Normalize `relocation_candidate_for=None` in `reuse_current()` to match `publish()`; consider optional fast-path metadata comparison with periodic/explicit full-hash audit for incremental scans.
- **Proposed regression test:** Unit test verifying `reuse_current()` matches `publish()` semantics for relocation hints and does not spuriously raise `SOURCE_REVISION_CHANGED`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Owner tolerance for metadata-keyed incremental hashing vs mandatory full SHA-256 on every re-index.

---

### VIP-AUD-C008 — Non-canonical tie-breaking, duplicate flooding, and looser norm tolerance in `personal_library_publication.search()`
- **Finding ID:** `VIP-AUD-C008`
- **Concise title:** Non-canonical tie-breaking, duplicate-occurrence `top_k` flooding, and `1e-4` vs `1e-6` norm tolerance mismatch
- **Workstream:** `C`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_publication.py:256-274`; `src/vip_fvs/personal_local_library_search.py:126-140`; `src/vip_fvs/personal_production.py:354`
- **Affected component:** Vector scoring and ranking (`search()`)
- **Violated invariant/expected behavior:** Tie-breaking should be deterministic across rebuilds regardless of inventory dict iteration order, duplicate occurrences should not silently crowd out distinct moments unless requested, and runtime normalization checks should match the declared `1e-6` profile tolerance.
- **Actual implementation behavior:** Observed via static inspection:
  - Line 257 checks `np.isclose(np.linalg.norm(text), 1, atol=1e-4)` — 100× looser than `production_profile()`'s declared `normalization_tolerance=1e-6` (`personal_production.py:354`).
  - Line 264 uses `np.argsort(-scores, kind="stable")`, which breaks ties by `expected_coverage` row order (insertion order of `groups` in `prepare_library()`), unlike `personal_local_library_search.py:_tie_key()` which breaks ties canonically by `(occurrence_id, source_revision_id, source_sha256, stream_index, rational_start, rational_end, window_fingerprint)`.
  - Lines 268-270 emit every `occurrence_binding` of a duplicate-content window consecutively before moving to the next distinct window, so 5 copies of the same video fill `top_k=5`.
- **Failure prerequisites:** Exact score ties, duplicate content files in a library, or slightly mis-normalized vectors (`1e-6 < |‖v‖-1| <= 1e-4`).
- **Reachability analysis:** Directly reachable on every `library_search` call.
- **Relevant safeguards:** `np.clip(..., -1.0, 1.0)` and `np.isfinite()` prevent NaN/Inf score propagation; `float64` dot-product promotion prevents float32 cancellation.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Static inspection.
- **Expected user/system impact:** Non-canonical tie ordering across rebuilds and reduced result diversity when libraries contain duplicate files.
- **Smallest proposed remediation:** Tighten `atol=1e-6` (matching `production_profile()`), apply deterministic canonical tie-breaking matching `_tie_key()`, and optionally group/label duplicate occurrences per window.
- **Proposed regression test:** Unit test asserting identical score ties sort identically regardless of input inventory order and duplicate files do not mask distinct windows unexpectedly.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Preferred UX for duplicate grouping (collapse-with-count vs expand-all) is a product decision.

---

### VIP-AUD-C009 — Media container/codec timing, double-Lanczos decode overhead, masked `DECODE_TIMEOUT`, and AVKit single-segment restriction
- **Finding ID:** `VIP-AUD-C009`
- **Concise title:** Media decode compatibility gaps, redundant image resampling/decoding, masked `DECODE_TIMEOUT`, and AVKit single-segment edit-list rejection
- **Workstream:** `C`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_production.py:125-135,175-214`; `src/vip_fvs/personal_delivery.py:153-156`; `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:153-157`
- **Affected component:** FFprobe/FFmpeg decode pipeline and Desktop AVKit player
- **Violated invariant/expected behavior:** Common personal containers (MKV/WebM, iPhone QuickTime MOV with edit lists) should decode and play reliably, timeout errors should surface distinctly, and frames should not be redundantly decoded/resampled three times per frame.
- **Actual implementation behavior:** Observed via static inspection:
  - `stream_timing()` (`personal_production.py:129-130`) requires stream-level `duration_ts` and `start_pts` integers; MKV/WebM streams frequently omit stream-level `duration_ts`, causing `UNSUPPORTED_STREAM_TIMING`.
  - `decode_windows()` (`personal_production.py:176-177`) scales via FFmpeg Lanczos to `<=512` RGB24 PNG, then `prepare_png()` (line 212) decodes, runs Pillow `thumbnail((512, 512), LANCZOS)` again, re-encodes PNG, and line 214 calls `parse_png(data).close()` (full zlib inflate + 3rd PNG decode) per frame.
  - `decode_windows()` line 184 imposes a hard 120-second decode timeout (`DECODE_TIMEOUT`), which is **omitted** from the user-visible allowlist in `personal_delivery.py:153-155` and masked as generic `PREPARATION_FAILED`.
  - `PersonalLibraryManagement.swift:154` rejects any video track with `segments.count != 1` (common in trimmed/edit-list MOV/MP4 files).
- **Failure prerequisites:** MKV/WebM files without stream `duration_ts`, slow-decoding long/4K HEVC/AV1 videos (>120s), or multi-segment edit-list MP4/MOV files.
- **Reachability analysis:** Directly reachable on real personal video collections.
- **Relevant safeguards:** All failures fail closed without fabricating timestamps or corrupting media.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Static inspection.
- **Expected user/system impact:** Valid personal videos fail to index or play back; slower-than-necessary frame extraction; opaque error message on decode timeout.
- **Smallest proposed remediation:** Add `DECODE_TIMEOUT` to `personal_delivery.py:153` allowlist; avoid double Lanczos / redundant decode where safe while keeping metadata-stripping validation; document/test MKV/WebM duration fallback and multi-segment AVKit mapping explicitly.
- **Proposed regression test:** Generated-fixture tests for `DECODE_TIMEOUT` error propagation and a stream missing `duration_ts`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Real-media codec/container failure rate on the target personal archive (`NOT_OBSERVED`).

---

### VIP-AUD-C010 — Hard-coded 8 MB generation record, 4 MB manifest, and 1 GB artifact caps block ~400-hour archive scaling
- **Finding ID:** `VIP-AUD-C010`
- **Concise title:** Hard-coded size caps (8 MB generation record, 4 MB manifest, 1 GB artifact) constrain ~400-hour archive scaling
- **Workstream:** `C`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `PENDING`
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_publication.py:95,179,207`; `src/vip_fvs/personal_library_generation.py:131,245`
- **Affected component:** Generation publication & artifact storage
- **Violated invariant/expected behavior:** Archive storage limits should accommodate the eventual ~400-hour target archive (and tens of thousands of clips) with predictable growth and graceful limits.
- **Actual implementation behavior:** Observed via static inspection (theoretical scaling math):
  - At 2s sampling & 4 frames/window, 400 hours = `720,000` frames = `180,000` windows.
  - `vectors.f32`: `180,000 × 768 × 4 bytes = 552.96 MB` (fits in 1 GB cap, but 1s sampling would be `1.10 GB` > 1 GB cap!).
  - `database` (SQLite with per-window JSON metadata, receipts, occurrence bindings): easily approaches or exceeds the 1 GB cap (`personal_library_publication.py:95`, `personal_library_generation.py:245`) at 180k–360k windows.
  - Generation record (`personal_library_publication.py:179`): capped at `8_000_000` bytes; embeds full `inventory` JSON + `manifest` JSON (~400 bytes/file → fails around ~20,000 files).
  - Manifest JSON (`personal_library_generation.py:131`): capped at `4_000_000` bytes; embeds every `included_occurrence_id` and `excluded_occurrences`.
- **Failure prerequisites:** Scaling toward ~20k+ files or >1 GB vectors/SQLite database.
- **Reachability analysis:** Not hit on tiny pilot libraries; hard ceiling for the ~400-hour target archive.
- **Relevant safeguards:** Fail-closed size checks prevent unbounded memory exhaustion during `_read()`.
- **Relevant tests:** `NOT_OBSERVED`.
- **Minimal reproduction (if safe/available):** Theoretical size calculation above (`NOT_OBSERVED` empirically).
- **Expected user/system impact:** Cannot publish generations beyond ~20k files or >1 GB SQLite/vector files without redesigning storage/streaming verification.
- **Smallest proposed remediation:** Stream digest verification instead of reading entire artifacts into RAM, store inventory/coverage rows in SQLite/chunked files rather than inline JSON inside the generation pointer record, and shard `vectors.f32` or raise bounds explicitly with mmap.
- **Proposed regression test:** Theoretical/synthetic manifest scaling test at 25k occurrence IDs.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact bytes/window in SQLite on real personal libraries (`NOT_OBSERVED`).

---

## Evidence Separation & Smallest Future Benchmarks

| Question / Uncertainty | Evidence Class Today | Smallest Future Benchmark to Resolve |
| :--- | :--- | :--- |
| English & Turkish natural-language retrieval quality (recall@k, MRR) | `NOT_OBSERVED` (do not infer from execution or parity) | Small owner-curated bilingual eval set (e.g., 20 English + 20 Turkish queries over 10–20 diverse consented clips with labeled relevant moments), measuring R@1/R@5/MRR. |
| Exact `O(W × S)` indexing slowdown on real media | Theoretical + static inspection | Timed index run on 1× 10-min MP4 comparing current vs deduplicated `verify_source_revision()`, recording bytes read & wall time. |
| Query latency on warm/cold cache at 50k–180k windows | Theoretical + static inspection | Synthetic random float32 matrix benchmark (180k × 768) measuring cold SHA-256 read vs mmap dot product latency (CPU-only, no model needed). |
| MKV/WebM & multi-segment edit-list MOV compatibility | Static inspection | Small matrix of 4 synthetic FFmpeg-generated containers (MP4, MOV edit-list, MKV, WebM VFR) testing `decode_windows()` + `resolve_playback()`. |
| Model worker RSS/MPS & cold-start timing on 4-frame windows | `NOT_OBSERVED` | Separate authorized real-model benchmark (outside this audit). |
