# BOOST-03 — Source Custody, Temporal Correctness & Bounded I/O Decision

**Status:** OWNER-REQUESTED STATIC ANALYSIS ONLY; proposals are not operational releases.  
**Date:** 2026-12-18  
**Repository:** `Centaurioun/video-intelligence-pipeline`  
**Mode:** Static-only verification & adversarial challenge (no source edits, no test/runtime/media execution).

## Pinned Reference Points

- **Brief commit:** `a1842f78408c8858454b9d707caf5174b7f62c07` (`BOOST-CAMPAIGN.md`, `BOOST-03-SOURCE-CUSTODY-AND-IO.md`)
- **Canonical `main`:** `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`
- **Swarm PR #383 head:** `2c724b8ff031b154d626f8ad6e7c3015c1661a06` (`ROOT_CAUSE_REGISTER.md` F-05, `RECOVERY_AND_COMPLETION_PLAN.md` R4)
- **F23 accepted composition:** `78246b60a6dfa66eeadee02918872b866e5f2568` (docs-only delta over `50589cf5bd56f240ad3303724a958ee94f9c6858` for `src/`, `tests/`, `apps/`)
- **Boost 02 result branch:** `audit/vip-boost-02-20261218-results` at `63e4c8b7d87029569e590ffb0564965d60d2e6e2` (`BOOST-02-SEARCH-JOURNEY-DECISION.md` — selects Stack B `search_personal_local_library` + extended `personal_local_search_transport.py` + `source_identity_playback`, isolating/deferring Stack A and keeping `media_presentation` optional/off)

---

## 1. Executive Decision, Alternatives Evaluated & Rejection/Reconsideration Triggers

**Recommended Decision:**  
Do **not** execute Swarm `R4` as an undifferentiated media/performance bundle. Split Swarm `F-05`/`R4` into three strict tiers aligned to Boost 02's selected Stack B route:

1. **First-Slice Correctness & Custody Fixes (Authorize before `A22`/`D24`):**
   - **WP-B3-1 (Signed Source-Native PTS across Stack B Indexing, Persistence & Playback Projection):** Remove non-negative PTS / positive-only `end_pts_exclusive` restrictions in:
     - `src/vip_fvs/eg2_runtime.py:180,202` (`_validate_window`),
     - `experiments/persistent_local_index/video_persistence.py:394-395,465-466,578,582,835` (`temporal_binding_sha256`, `build_video_identity`, SQLite `video_expected_windows` & `video_window_frames` `CHECK` constraints, frame persistence validation — plus synthetic helper `:256`),
     - `src/vip_fvs/personal_local_video.py:1924` (`build_personal_local_playback_link`).
     Aligns all Stack B indexing/persistence/projection seams with `gate0/media/decode.py:587-627`, `video_retrieval.py:44-45,212-213`, `personal_local_library_search.py:349-355`, `collections.py:296-301`, `desktop_workspace.py:321-324`, `media_presentation_contracts.py:150-155`, and `VIPDesktopApp.swift:479`.
   - **WP-B3-2 (`preview_cache.py` Root `O_NOFOLLOW` Custody Hardening):** Replace `root.resolve(strict=True)` before `os.open(..., O_NOFOLLOW)` in `src/vip_fvs/preview_cache.py:148-162` with verified root-owned macOS alias normalization (`/var`, `/tmp`, `/etc` -> `/private/...`) + component-by-component `O_NOFOLLOW | O_DIRECTORY | O_CLOEXEC` traversal (matching `source_adapter.py:121-176`), plus `O_CLOEXEC` and `st_nlink == 1` on the leaf artifact (`:169,178`). Although Boost 02 defers `media_presentation`/cached previews out of First Usable Slice and `preview_catalog.py:150` already fails closed via `_read_regular_file_bytes`, fixing `resolve_preview_artifact` directly is a small, zero-overlap custody fix that restores the dead `PREVIEW_CACHE_ROOT_SYMLINK_REFUSED` guard.

2. **Retain As-Is; Measurement-Triggered Only (Do NOT change before measured `D24`/`F22` evidence):**
   - **Streaming SHA-256 on seek/playback (`discovery_service.py:528-533`):** **KEEP.** `_stream_source_sha256_nofollow` (`source_adapter.py:358-401`) uses bounded chunked `os.read` (not RAM-loading) and is the **only** current byte-integrity proof before handing `source_locator` to `AVPlayer`. **Explicitly reject** Swarm F-05's `(dev, ino, size, mtime_ns)` stat-only fast-path (stat equality is not cryptographic proof and cannot detect in-place byte overwrites with preserved timestamps). Note: the two-step Desktop flow (`collection_seek_request` -> `source_identity_playback`) currently hashes the file twice back-to-back; optimize only if measured `D24`/`F22` latency warrants it (`WP-B3-3`), and then only via a revocation-rechecked, fd-bound/single-roundtrip mechanism — never stat-only caching.
   - **Stack B 3× index artifact reads (`personal_local_library_search.py:301,375,382`):** **KEEP for First Slice.** Reads bounded persisted index artifacts (not raw video files) as deliberate TOCTOU revalidation before scoring and before publication. Defer digest-only deduplication (`WP-B3-4`) until measured query latency warrants it.

3. **Deferred / Non-First-Slice (Legacy Stack A & Scale):**
   - **`real_source_probe.py` 3× `read_bytes()` (+ 4th in `assert_source_unchanged`) & inverted `timeout_seconds` / unbounded `subprocess.run` (`real_source_probe.py:77,183,225,240,265,196-201`):** **Proven allocation/I/O defect**, but **0 callers on Boost 02's Stack B First Usable Slice** (called only by legacy Stack A `real_source_service.py:577,692,706` and `cli.py:224,263,401,526`; `source_adapter.py:33` imports it unused). Defer (`WP-B3-5`) unless Stack A is reactivated.
   - **Deferred `< 0` PTS sites in non-Stack-B modules + Rotation metadata guard (`probe.py`/`decode.py`):** Defer (`WP-B3-6`) unless rotated portrait videos enter `A22` decode-to-embed path or deferred modules are reactivated.

### Alternatives Evaluated & Rejection / Reconsideration Triggers

| Topic | Selected Design | Rejected Alternatives | Reconsideration Trigger |
|---|---|---|---|
| **Playback SHA-256** | Retain `_stream_source_sha256_nofollow` on every seek/playback for First Slice | (A) Swarm stat `(dev, ino, size, mtime_ns)` fast-path — **REJECTED** (violates cryptographic byte-integrity invariant). (B) Unbounded in-process cache without revocation/mutation proof — **REJECTED**. | Measured `D24`/`F22` seek-to-play latency on real C11 files exceeds UX threshold -> authorize `WP-B3-3` (single-roundtrip seek+playback or fd-pinned verification with mandatory policy/revocation recheck). |
| **`preview_cache.py` root** | Verified macOS system-alias normalization + component `O_NOFOLLOW \| O_DIRECTORY \| O_CLOEXEC` walk; fail closed with `PREVIEW_CACHE_ROOT_SYMLINK_REFUSED`; add leaf `O_CLOEXEC` & `st_nlink == 1` | (A) Keep `root.resolve(strict=True)` as "trusted root" — **REJECTED** (makes `preview_cache.py:160-161` dead code and contradicts `preview_catalog.py:61-62`). (B) Raw `O_NOFOLLOW` from `/` without `/var -> /private/var` allowance — **REJECTED** (breaks macOS `TemporaryDirectory`). | None; custody invariant is unconditional. |
| **`real_source_probe.py` RAM** | Defer (`WP-B3-5`, off Stack B path); when authorized, stream-hash via `source_adapter`/`gate0.media.source_guard` + `gate0.media.proc.run_bounded` | Fix as P0 First-Slice blocker — **REJECTED** (delays `A22`/`D24` for unused Stack A code). | If Owner re-enables Stack A (`real_source_service.py` / `cli.py`) on real multi-GB media -> promote `WP-B3-5` to P0. |
| **Signed PTS** | Allow signed 64-bit integer `pts`/`start_pts`/`end_pts_exclusive` (requiring `end_pts_exclusive > start_pts`) across `eg2_runtime.py`, `video_persistence.py`, and `personal_local_video.py` | (A) Keep `start_pts >= 0` — **REJECTED** (breaks valid MP4/MOV negative edit-list/preroll streams and contradicts `decode.py:587-627`). (B) Patch only `eg2_runtime.py` + `personal_local_video.py` without `video_persistence.py` — **REJECTED** (SQLite `CHECK` constraints at `:578,582` and `_require_i64` at `:395,466,835` would still fail `A22`). | If `AVPlayer.seek(to: CMTime)` on macOS clamps negative `CMTime` differently from container edit-list mapping -> record exact observed behavior in `D24` and keep player-timeline mapping distinct from source-native PTS. |
| **Rotation metadata** | Document `decode.py:683-728` silent pixel-shear risk as `NOT_OBSERVED` on C11; defer `WP-B3-6` unless rotated portrait sources enter `A22` | Speculatively rewrite `gate0/media/decode.py` now — **REJECTED** (no rotation defect observed on C11 under hold). | If any C11/`A22` video carries 90°/270° `displaymatrix` rotation and uses `gate0/media/decode.py` raw RGB24 decode -> promote rotation handling in `WP-B3-6` to P1. |

---

## 2. Code/Contract Proof & Claim/Evidence Table (Including Swarm F-05/R4 Corrections)

| # | Claim / Finding | Exact Evidence (`50589cf5` = `78246b60` for `src/`/`tests/`/`apps/`) | Evidence State | Classification | Severity / Confidence | Swarm F-05/R4 Correction |
|---|---|---|---|---|---|---|
| 1 | `real_source_probe.py` loads full video into RAM **3× simultaneously** (`before`, `after`, `published` live in scope) + 4th read in `assert_source_unchanged`; bypasses `run_bounded` with inverted `timeout_seconds is None` branch | `src/vip_fvs/real_source_probe.py:75-80,183,225,240,265`; `:196-201` (`elif timeout_seconds is None: _run_probe_process` vs `subprocess.run(capture_output=True)`); callers: `real_source_service.py:577,692,706`, `cli.py:224,263,401,526`; `source_adapter.py:33` (unused import) | `VERIFIED_SOURCE` (allocation); `NOT_OBSERVED` (OOM/latency) | Proven allocation defect (off First-Slice path) | P2 for First Slice (P1 if Stack A used) / High | Swarm marked F-05 P1 for `A22`/`D24`, but `probe_real_source` has **0 callers** on Boost 02's Stack B path. |
| 2 | `personal_local_library_search.py` reads all member index artifacts **3× per query** (`:301` retained; `:375` & `:382` discarded); `video_retrieval.py` is clean | `src/vip_fvs/personal_local_library_search.py:215-248,301,375,382`; `src/vip_fvs/video_retrieval.py:44-45,80-113,212-213,410-411` | `VERIFIED_SOURCE` (3× artifact reads); `NOT_OBSERVED` (latency) | Deliberate TOCTOU revalidation; unmeasured perf hypothesis | P3 (Measurement-triggered) / High | Reads bounded persisted index artifacts, **not** raw video files. Safe to retain for First Slice. |
| 3 | `discovery_service.py:528-533` streams full-file SHA-256 on every seek/playback; two-step Desktop seek hashes **2× back-to-back**; `bridge.py:1045-1056` hashes before checking `expected_source_revision_id` | `src/vip_fvs/discovery_service.py:507-535`; `src/vip_fvs/source_adapter.py:358-401` (`_stream_source_sha256_nofollow` — `lstat`, `O_NOFOLLOW`, `S_ISREG`, `st_nlink==1`, chunked `os.read`, pre/post `fstat`); `src/vip_fvs/desktop_workspace.py:337`; `src/vip_fvs/bridge.py:1040-1063` (`playback_identity_continuity="NOT_ESTABLISHED"`) | `VERIFIED_SOURCE` (behavior); `NOT_OBSERVED` (latency) | Intentional byte-integrity proof (only current byte check); unmeasured perf hypothesis | Not a defect (Custody invariant) / High | **Rejected** Swarm's `(dev, ino, size, mtime_ns)` stat fast-path: stat equality is not cryptographic proof. |
| 4 | `preview_cache.py:148` calls `root.resolve(strict=True)` before `os.open(..., O_NOFOLLOW)` (`:156`), rendering `PREVIEW_CACHE_ROOT_SYMLINK_REFUSED` (`:160-161`) dead code for direct callers; `preview_catalog.py:150` already fails closed via `_read_regular_file_bytes`; leaf `O_NOFOLLOW` still works | `src/vip_fvs/preview_cache.py:23,102,133-186`; `src/vip_fvs/preview_catalog.py:61-62,126,150-155,178-184`; `src/vip_fvs/source_adapter.py:121-176`; `tests/vip_fvs/unit/test_preview_cache.py` (0 root-symlink tests; 0 hardlink tests across all preview suites) | `VERIFIED_SOURCE` | Proven custody/security defect on `resolve_preview_artifact` root | P1 (for preview routes; non-blocking for headless `E21`) / High | Nuance over Swarm: leaf symlink refusal (`:167-176`) and `preview_catalog.py:150` still fail closed; only direct `resolve_preview_artifact` root symlink check is bypassed. |
| 5 | Negative signed PTS / non-positive `end_pts_exclusive` rejected on Stack B in **3 active modules (8 sites + 1 test helper)** + 6 deferred modules | **Stack B active:** `src/vip_fvs/eg2_runtime.py:180,202`, `experiments/persistent_local_index/video_persistence.py:394-395,465-466,578,582,835` (+ `:256`), `src/vip_fvs/personal_local_video.py:1924`. **Deferred:** `ordinary_v2_build.py:833`, `real_source_service.py:334`, `reference_admission.py:401`, `representation_admission.py:118`, `visual_rag_contracts.py:91,130,164`, `experiments/persistent_local_index/media.py:195,200,206`. **Compliant:** `gate0/media/decode.py:587-627`, `video_retrieval.py:44-45,212-213`, `personal_local_library_search.py:349-355`, `collections.py:296-301`, `desktop_workspace.py:321-324`, `media_presentation_contracts.py:150-155`, `VIPDesktopApp.swift:479` | `VERIFIED_SOURCE` | Proven temporal contract contradiction | **P1 (First-Slice blocker for negative-PTS media)** / High | Swarm only cited `personal_local_video.py:1924`; `eg2_runtime.py:180,202` and all 5 active sites in `experiments/persistent_local_index/video_persistence.py` (`:394-395,465-466,578,582,835`) also block signed PTS. Note `personal_local_video.py:55-63` commits to `eg2_runtime.py` and `video_persistence.py` for `A22`, whereas `personal_local_library_search.py:67-84` does not. |
| 6 | VFR & rational timebase preserved; `source_snapshot.py` refuses `origin != 0`; `gate0/media/decode.py` silently shears 90°/270° auto-rotated rawvideo | `src/gate0/media/probe.py:12,43-52`; `src/gate0/media/decode.py:557-558,683-728` (no `-noautorotate`, `W*H*3 == H*W*3` passes `:711`); `src/vip_fvs/source_snapshot.py:841-842,846,968-976` (`EDIT_LIST_ORIGIN_NOT_APPLIED`, signed `composition_offsets`, measured VFR) | `VERIFIED_SOURCE` (code mechanics); `NOT_OBSERVED` (C11 media properties) | VFR/rational: compliant; Rotation: missing metadata guard; Edit-list origin: explicit fail-closed | P2 (Deferred unless rotated portrait media enters `A22`) / High | Not covered by Swarm F-05. |
| 7 | POINT vs WINDOW endpoints, occurrence/revision mapping & missing-original parity | `collections.py:290-320` (POINT `pts`) vs `media_presentation_contracts.py:121-155` (WINDOW `[start_pts, end_pts_exclusive)`); `desktop_workspace.py:306-349`; `personal_local_library_search.py:215-248` (never opens original video); `mcp_tools.py:635-639` (`source_availability="UNKNOWN"`, `NOT_OBSERVED`) | `VERIFIED_SOURCE` | Verified compliant | Compliant (Keep invariants) / High | Missing-original parity holds on Stack B retrieval (`MATCHED`, `binding_eligible`) while seek/playback fail closed (`source_locator=None`). Candidate hits remain distinct from parked `gate3/` edit boundaries. |

---

## 3. Minimal Proposed Engineering Work Packets

### First-Slice Packets (Parallelizable with Boost 02's `B2-1`/`B2-2` & Boost 01's `B12`; Zero File Overlap)

#### WP-B3-1: Signed Source-Native PTS Alignment on Stack B Indexing, Persistence & Playback Projection
- **Priority / Effort Band:** First-Slice (P1, must precede `A22`) / Small
- **Dependencies:** None (independent of `B12` and `E11`; must land before `A22` because `personal_local_video.py:55-63` commits to `eg2_runtime.py` and `video_persistence.py`)
- **Exclusive Path / Symbol Ownership:**
  - `src/vip_fvs/eg2_runtime.py`: `_validate_window` (`:173-211`)
  - `experiments/persistent_local_index/video_persistence.py`: `temporal_binding_sha256` (`:394-395`), `build_video_identity` (`:465-466`), `_SCHEMA_SQL` `video_expected_windows` (`:578`) and `video_window_frames` (`:582`), frame persistence validation (`:835`), and synthetic helper (`:256`)
  - `src/vip_fvs/personal_local_video.py`: `build_personal_local_playback_link` (`:1903-1944`)
  - Tests: `tests/vip_fvs/unit/test_eg2_runtime_signed_pts.py`, `tests/vip_fvs/unit/test_personal_local_playback_link_signed_pts.py`, plus signed-PTS persistence test in `experiments/persistent_local_index/tests/`
- **Changed Contract:**
  - Allow signed 64-bit integer `start_pts`, `end_pts_exclusive`, and frame `pts` (`_I64_MIN <= v <= _I64_MAX`), strictly requiring `type(...) is int` (no `bool`/`float`), `end_pts_exclusive > start_pts`, `start_pts <= frame.pts < end_pts_exclusive`, strictly increasing frame PTS, `stream_index >= 0`, `timebase_num > 0`, `timebase_den > 0`.
  - Keep player-timeline `player_seek_start_seconds`/`player_seek_end_seconds` validation (`0 <= start < end`) distinct from source-native PTS.
- **Generated-Only Acceptance / Negative Test Specifications:**
  - *Positive:* Valid `OrderedVideoWindow` with `start_pts = -3003`, `end_pts_exclusive = 6006` (and an all-negative preroll window `[-6006, -1500)`), `timebase = 1/90000`, VFR frames `[-3003, 0, 1500, 4500]` passes `_validate_window`, persists through `video_persistence.py` SQLite schema & `read_admitted_video_revision`, and projects through `build_personal_local_playback_link` with exact integer preservation (no float conversion).
  - *Negative:* `end_pts_exclusive <= start_pts` (e.g., `-100 <= -100`, `-200 < -100`), `bool`/`float` PTS, `timebase_num <= 0` or `timebase_den <= 0`, non-monotonic frame PTS, out-of-interval frame PTS, or out-of-i64-range integer must fail closed.
- **Rollback / Stop:** Revert commit; stop if any existing `video_persistence` schema-string / digest test expects the old DDL and reconcile intentionally under test review.
- **Separate Authorization & Evidence:** Engineering code authorization; unit/persistence test output on generated/synthetic fixtures only (0 real media).

#### WP-B3-2: `preview_cache.py` Root `O_NOFOLLOW` Custody Hardening
- **Priority / Effort Band:** First-Slice Custody Hygiene (P1 for preview routes; non-blocking for headless `E21`) / Small
- **Dependencies:** None (parallel with `WP-B3-1`)
- **Exclusive Path / Symbol Ownership:**
  - `src/vip_fvs/preview_cache.py`: `resolve_preview_artifact` (`:133-186`)
  - `tests/vip_fvs/unit/test_preview_cache.py`
- **Changed Contract:**
  - Remove `root = root.resolve(strict=True)` (`:148`). Reject NUL bytes and `".."` path components.
  - Normalize only verified root-owned macOS `/var`, `/tmp`, `/etc` aliases (matching `source_adapter.py:121-137`), then walk directory components with `os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | O_CLOEXEC`.
  - Refuse any symlinked `cache_root` or non-OS-alias ancestor with `ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED")` (matching both `ELOOP` and `EMLINK`).
  - Add `O_CLOEXEC` to leaf artifact `os.open` (`:169`) and verify `st_nlink == 1` (`:178`; verified 0 hardlink conflicts in existing preview tests).
- **Generated-Only Acceptance / Negative Test Specifications:**
  - *Positive:* Regular dir under macOS `/var/folders/...` (`TemporaryDirectory`) and `/private/var/...` opens admitted regular artifact and returns open `BinaryIO`; subsequent symlink swap on disk does not redirect the open fd.
  - *Negative:* (1) Symlinked `cache_root` -> `PREVIEW_CACHE_ROOT_SYMLINK_REFUSED`; (2) Symlinked intermediate parent -> `PREVIEW_CACHE_ROOT_SYMLINK_REFUSED`; (3) Symlinked leaf artifact -> `PREVIEW_ARTIFACT_SYMLINK_REFUSED`; (4) Hardlinked leaf (`st_nlink > 1`) -> refused; (5) Non-regular leaf (FIFO/dir) -> `MISSING, None`; (6) Stale revision/config digest -> `STALE, None` without touching disk; (7) Poisoned `catalog.json` digest or oversized artifact (`> MAX_CACHED_PREVIEW_BYTES`) via `preview_catalog.py` -> `STALE, None, None`.
- **Rollback / Stop:** Revert commit; stop if macOS temp-dir tests fail on `/var` alias resolution.
- **Separate Authorization & Evidence:** Engineering code authorization; unit test output on generated temp directories only.

### Measurement-Triggered / Deferred Packets (Do NOT Execute Before Measurement or Stack A Reactivation)

- **WP-B3-3 (Measurement-Triggered — Seek/Playback SHA-256 Latency):** Ownership `bridge.py:1040-1063`, `desktop_workspace.py:279-351`, `discovery_service.py:507-535`. Optional zero-risk micro-hygiene: validate `len(matches) == 1` and `expected_source_revision_id` in `bridge.py:1045-1056` *before* calling `resolve_source_identity_playback`. Only if measured `D24`/`F22` latency exceeds UX threshold, combine Step 1 + Step 2 into one cryptographic pass while ALWAYS rechecking playback policy/revocation and never using stat-only bypass. *Generated-only test specs:* single-byte overwrite with preserved `mtime` (`os.utime`) must fail closed (`SOURCE_PLAYBACK_UNAVAILABLE`); revoked playback policy fails closed immediately; absent original fails closed (`source_locator=None`) while `search_personal_local_library` returns unchanged hits.
- **WP-B3-4 (Measurement-Triggered — Stack B Artifact Revalidation Deduplication):** Ownership `personal_local_library_search.py:301,375,382`. Replace the 2 discarded `_read_all(lease)` calls with bounded digest-only / fd-verified revalidation only if measured query latency requires it, preserving TOCTOU refusal.
- **WP-B3-5 (Deferred — Legacy Stack A Only):** Ownership `real_source_probe.py`, `real_source_service.py:174`. Replace 3× `read_bytes()` (`:77,183,225,240`) + `assert_source_unchanged` (`:265`) with streaming `O_NOFOLLOW` hashing (`source_adapter._stream_source_sha256_nofollow` / `gate0.media.source_guard`) and route `ffprobe` through `gate0.media.proc.run_bounded` (fixing the inverted `timeout_seconds is None` branch at `:196-201`). *Generated-only test specs:* `tracemalloc` peak << generated multi-MB fixture size; mid-probe byte mutation -> `SOURCE_DIGEST_MISMATCH`; oversized `ffprobe` stdout -> fail-closed refusal; symlink/hardlink source -> refusal.
- **WP-B3-6 (Deferred — Non-First-Slice Modules & Rotation):** Align remaining 6 deferred `< 0` PTS modules (`ordinary_v2_build.py`, `real_source_service.py`, `reference_admission.py`, `representation_admission.py`, `visual_rag_contracts.py`, `experiments/persistent_local_index/media.py`) if reactivated; add `displaymatrix` rotation inspection to `gate0/media/probe.py` and explicit orientation handling (`-noautorotate` or post-rotation dimension contract) to `gate0/media/decode.py` if rotated portrait videos enter `A22`.

---

## 4. Critical Path & Parallelizable Non-Overlapping Work

```text
Critical Path to First Usable Slice (Boost 02 + Boost 03):
  [WP-B3-1 (Signed PTS: eg2_runtime + video_persistence + personal_local_video)] ──┐
  [WP-B3-2 (preview_cache O_NOFOLLOW root fix)]                                  ──┼──► A22 (Index) ──► B23 ──► E21 (MCP) || D24 (Desktop)
  [Boost 02 B2-1/B2-2/B2-3 + Boost 01 B12 recovery]                              ──┘
                                                                                         │
                                                           (Measure real-video latency in D24/F22)
                                                                                         ▼
                                                                      Only if triggered: WP-B3-3 / WP-B3-4
```
- **Parallelizable with zero file overlap:** `WP-B3-1`, `WP-B3-2`, Boost 02's `mcp_server.py`/`bridge.py`/Swift packets, and Boost 01's `B12` probe touch completely disjoint files.

---

## 5. Valid Future Runtime & Performance Observations (Under Separate Releases)

- **Memory (`WP-B3-5`/`WP-B3-4`):** Measured peak RSS / `tracemalloc` delta on generated fixtures of known byte size (e.g., 10 MiB / 100 MiB) demonstrating `O(1)` vs `O(N)` scaling — never inferred statically.
- **Seek/Playback Latency (`WP-B3-3`):** Wall-clock timing of `collection_seek_request` + `source_identity_playback` during authorized `D24`/`F22` on C11, decomposed into policy check, SHA-256 pass #1, SHA-256 pass #2, and `AVPlayer.seek(to: CMTime)` settle time + observed `currentTime()` delta on VFR/negative-PTS media.

---

## 6. Remaining Decisions Requested from Owner & Minimal Missing Evidence

1. **Owner Authorization Requested:**
   - Authorize `WP-B3-1` (signed PTS across `eg2_runtime.py`, `experiments/persistent_local_index/video_persistence.py`, `personal_local_video.py`) and `WP-B3-2` (`preview_cache.py` root `O_NOFOLLOW`) as small parallel engineering packets before `A22`.
   - Confirm deferral of `WP-B3-3`, `WP-B3-4`, `WP-B3-5`, and `WP-B3-6` until measurement or Stack A reactivation.
2. **Minimal Missing Evidence (`NOT_OBSERVED`):**
   - Whether any of the 8 C11 videos have negative initial PTS (`start_pts < 0`), non-zero edit-list origin (`source_snapshot.py:841,971`), or 90°/270° `displaymatrix` rotation (`gate0/media/decode.py:683-728`) (cannot inspect real media under current hold).
   - Actual wall-clock SHA-256 latency and `AVPlayer.seek(to: CMTime)` VFR accuracy on C11 files (to be observed during authorized `D24`/`F22`).

---

## 7. Six-Cycle Refinement Summary, Independent Challenge Disposition & Limits

1. **Product Scope:** Aligned to Boost 02's Stack B route; removed legacy Stack A (`real_source_probe.py`) from First-Slice blockers.
2. **Repository Evidence:** Line-verified all 7 required target areas (`real_source_probe.py`, `discovery_service.py`, `preview_cache.py`, `source_snapshot.py`, `video_retrieval.py`, `collections.py`, `gate0/media/`) plus `experiments/persistent_local_index/video_persistence.py`; caught 5 active SQLite/identity/frame signed-PTS blockers missed by Swarm.
3. **Dependencies:** Verified `WP-B3-1` affects `personal_local_video.py:55-63` (`A22` build commitment) rather than `personal_local_library_search.py` commitments, confirming `WP-B3-1` must precede `A22`.
4. **Parallelism:** Confirmed zero file overlap across `WP-B3-1`, `WP-B3-2`, Boost 02, and Boost 01 packets.
5. **Failure / Safety:** Rejected Swarm's stat-only seek fast-path; preserved `O_NOFOLLOW`, hardlink refusal, revocation recheck, and honest `playback_identity_continuity="NOT_ESTABLISHED"`.
6. **Execution Simulation:** Simulated macOS `/var -> /private/var` temp-root traversal, symlinked `cache_root` vs `preview_catalog.py`, negative-PTS VFR persistence through SQLite `CHECK` constraints, preserved-`mtime` byte overwrite, and absent-original retrieval parity.

**Independent Challenge Disposition:** Challenged Swarm's framing ("all F-05 items are P1") and the assumption that only `personal_local_video.py:1924` (or `eg2_runtime.py`) blocks signed PTS on Stack B. Both were falsified by direct source evidence: Stack A `real_source_probe.py` is off the First-Slice path, `discovery_service.py` streaming SHA-256 is an intentional custody invariant, and `experiments/persistent_local_index/video_persistence.py` contains 5 active signed-PTS blockers that must be fixed in `WP-B3-1`.

**Limits:** Static-only analysis; no product code, tests, builds, or media were executed. Downstream frame-extraction driver behavior for rotated portrait media remains `NOT_OBSERVED` unless portrait media enters `A22`.
