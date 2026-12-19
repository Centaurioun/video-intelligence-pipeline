# Consolidated Audit Findings — VIP-INDEPENDENT-OPERATIONAL-AUDIT-01

**Campaign Status:** `INDEPENDENT_AUDIT_COMPLETE_WITH_LIMITATIONS`  
**Audited Candidate:** `d63a8e726186c6ef757916504238bc42a481596e` (tree `7ed9a9a3f78b934727be5525735d56d38fac2ebb`)  
**Operational Branch:** `codex/vip-operational-delivery-20261219` (PR #389)  
**Engineering Branch:** `codex/vip-personal-product-completion-20261219` (PR #388, `ff7dd46a3f9b3ac080c76228833c0788ce188d94`)  
**Canonical Main:** `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` (ancestor; does not contain delivered product)

---

## A. Executive Disposition

- **Audited Candidate Identity:** Confirmed exact match on commit SHA, tree SHA, ancestry, and PR #388/#389 refs. Installed runtime manifest digest (`c0e51f7a36298391d7102b7e5d0aa8c70bfdb04c18787690a4304094611ea41e`) is **`NOT_OBSERVED`** from repository-only paths.
- **Independent Verification Status:** Complete for all 18 specialist-raised P1 findings (0 P0 findings existed across all four workstreams). Result: **14 `VERIFIED_DEFECT`** (13 P1, 1 downgraded P1 → P2: `VIP-AUD-D001`), **4 `VERIFIED_LIMITATION`** (`B003`, `B005`, `C002`, `C006`), **0 `FALSE_POSITIVE`**. All 26 specialist P2 and 8 P3 findings are static-inspection findings (`NOT_OBSERVED` empirically) and were not individually re-challenged by `verifier` to conserve quota.
- **Suitability for Current Accepted Personal-Local Usage (`PERSONAL_LOCAL_OPERATIONAL_ACCEPTED`):** **CONDITIONAL CONTINUE (No immediate stop-use required).** Zero P0 source-corruption, unsafe-mutation, or dual-model-ownership defects were found. Existing fail-closed invariants (immutable sources, exclusive MPS lock, sealed generation authentication, OP03-R01 lock-bound RSS constructor authorization, previous-generation preservation) hold under normal single-owner personal use.
- **Immediate Stop-Use Recommendation:** **None.** However, several **P1 operational/availability defects** (`B001`, `B004`, `B007`, `B009`, `C004`, `D002`, `D003`) can cause stuck startup, hung lanes, worker crashes on long Turkish queries, or broken rollback under edge conditions, and **must not** be promoted to general production or large-archive use prior to targeted remediation.
- **Major Limitations:**
  1. Installed runtime manifest digest not independently hashed (`NOT_OBSERVED`).
  2. Live MPS inference, real-media indexing, SIGKILL/orphan process reproduction, and AVKit GUI playback were not executed under read-only audit constraints (`NOT_OBSERVED` empirically).
  3. Only P1 findings (18/18) underwent independent second-pair verification; P2/P3 findings rest on specialist static inspection.
  4. Semantic retrieval accuracy and 400-hour archive scaling remain unmeasured (`NOT_OBSERVED`).
- **Overall Confidence:** **High** on static code/control-flow defects and the 16 historical test exceptions (directly verified offline); **Moderate** on runtime/GUI/MPS behavior where live execution is out of scope.

---

## B. Findings Summary

### Final Severity Counts (Post-Verification)

| Severity | Count | Verified Defects | Verified Limitations | Static Specialist (Unchallenged P2/P3) |
|---|---:|---:|---:|---:|
| **P0** | **0** | 0 | 0 | 0 |
| **P1** | **17** | 13 | 4 | 0 |
| **P2** | **27** | 1 (`D001`) | 0 | 26 |
| **P3** | **8** | 0 | 0 | 8 |
| **Total** | **52** | **14** | **4** | **34** |

### Verified P0 Findings
None (`0`).

### Verified P1 Findings (13 Defects + 4 Limitations)

#### Workstream A — Security & Data Integrity
| ID | Title | Verifier Disposition | Key Location |
|---|---|---|---|
| `VIP-AUD-A001` | Pathname TOCTOU between descriptor-relative verification and raw `str(path)` `ffprobe`/`ffmpeg` execution | `VERIFIED_DEFECT` | `personal_delivery.py:165-185`, `personal_production.py:158-181` |
| `VIP-AUD-A002` | Launcher invokes Python without sanitizing `PYTHONPATH`/`PYTHONHOME`/`PYTHONSTARTUP`/`PYTHONUSERBASE` or `-I/-E/-s` | `VERIFIED_DEFECT` | `scripts/vip_runtime/launchers/vip-runtime.sh:31-35` |

#### Workstream B — Concurrency, Ownership & Recovery
| ID | Title | Verifier Disposition | Tag | Key Location |
|---|---|---|---|---|
| `VIP-AUD-B001` | Stale `owner.sock` permanently prevents `ensure_owner()` respawn after abnormal owner exit | `VERIFIED_DEFECT` | CP04-R06 | `personal_delivery.py:215-220`, `personal_model_controller.py:236` |
| `VIP-AUD-B003` | No parent-death watchdog in `production_worker` during blocking `infer()` (idle EOF is clean) | `VERIFIED_LIMITATION` | CP04-R06 | `personal_model_guardian.py:69-116`, `personal_production.py:323-341` |
| `VIP-AUD-B004` | Cancelling/disconnecting active `EMBED_VIDEOS`/`EMBED_TEXTS` suppresses result but does not abort worker (lane blocked up to 120s) | `VERIFIED_DEFECT` | — | `personal_model_controller.py:95-140,208-222` |
| `VIP-AUD-B005` | `INTERRUPTED_UNCERTAIN` is terminal (`frozenset()`) with unused `reconcile_interrupted_job()` | `VERIFIED_LIMITATION` | CP05-R01 | `personal_library_jobs.py:21,149-154,274-276,333-349` |
| `VIP-AUD-B007` | `Operation.HEALTH` serialized behind `EMBED_VIDEOS`; `ensure_owner()` `timeout=5` fails during indexing | `VERIFIED_DEFECT` | — | `personal_model_controller.py:201-214`, `personal_delivery.py:284` |
| `VIP-AUD-B009` | Unread idle async `worker_exited` causes IPC framing desync across `request()` → `restart()` | `VERIFIED_DEFECT` | — | `personal_model_guardian.py:331-342,398-401,611-656` |

#### Workstream C — Retrieval, Media & Performance Correctness
| ID | Title | Verifier Disposition | Key Location |
|---|---|---|---|
| `VIP-AUD-C001` | Multiplicative `O(W × S)` full-file SHA-256 re-hashing during indexing | `VERIFIED_DEFECT` | `personal_delivery.py:116-123`, `personal_library_indexing.py:180-312` |
| `VIP-AUD-C002` | Hard 512-frame (~17 min) per-video cap and 1 GiB global staging budget | `VERIFIED_LIMITATION` | `personal_production.py:111-122,170-172,206,398` |
| `VIP-AUD-C003` | Every `library_search` hashes all 5 artifacts 2× (`vectors` 3×); `library_status` hashes 2× per poll | `VERIFIED_DEFECT` | `personal_library_publication.py:93-98,207-254`, `personal_library_generation.py:244-293` |
| `VIP-AUD-C004` | Query UTF-8 limit mismatch (4096 vs 1024 bytes; hits Turkish diacritics sooner) crashes shared model worker | `VERIFIED_DEFECT` | `personal_library_publication.py:243`, `personal_production.py:289,337-339` |
| `VIP-AUD-C005` | `resolve_playback()` calls full-library `scan_inventory()` on every playback click | `VERIFIED_DEFECT` | `personal_delivery.py:165-185` |
| `VIP-AUD-C006` | Hidden/`.DS_Store` and unsupported files force `coverage_state="PARTIAL"`; single unreadable entry blocks entire publish | `VERIFIED_LIMITATION` | `personal_library_publication.py:110-118`, `personal_library_inventory.py:157-180` |

#### Workstream D — Native Product, Testing & Delivery
| ID | Title | Verifier Disposition | Key Location |
|---|---|---|---|
| `VIP-AUD-D002` | `play(_:)` rejects `segments.count != 1` and seeks with `.zero` tolerance before `status == .readyToPlay` | `VERIFIED_DEFECT` | `PersonalLibraryManagement.swift:153-161` |
| `VIP-AUD-D003` | `activate_release`/`rollback_release` flip `runtime/current` without owner/lock check or `delivery_pins` backup/update | `VERIFIED_DEFECT` | `scripts/vip_runtime/runtime_release.py:430-479`, `launch.py:26-33` |
| `VIP-AUD-D004` | Installed `personal-desktop` renders minimal view only; discards bridge `error_code` and wipes `detail = nil` | `VERIFIED_DEFECT` | `VIPDesktopApp.swift:2665-2683,5220-5228`, `PersonalLibraryManagement.swift:100-108,214-216` |

### Verified P2 Downgrade & Specialist P2/P3 Findings

- **Downgraded P1 → P2 (`VERIFIED_DEFECT`):** `VIP-AUD-D001` — `play(_:)` lacks token check across `await`; UI disables library picker/search while `busy`, leaving only `onDisappear` lifecycle race. See [REJECTED_FINDINGS.md](REJECTED_FINDINGS.md).
- **Specialist P2 findings (26):**
  - Workstream A (8): `A003`–`A010` (root-binding write ordering/`fsync`, `st_ctime_ns`/hard-links, SQLite schema/mode checks, release ownership/nested manifest/`fsync`, `OFFLINE_PROFILE` non-IP egress & non-personal launch gaps, transitive `vip04-mcp.lock` enforcement, `mcp_server.py` nofollow config check, unfiltered exception prefixes).
  - Workstream B (7): `B002` (startup timeout stop token), `B006` (4-conn cap + 150s read timeout / pre-auth PNG parsing), `B008` (no mid-session owner reconnect), `B010` (unjoined client/indexing threads on close), `B011` (RSS vs MPS driver memory accounting), `B012` (`owner.sock.exists()` polled before `chmod`/`listen`), `B013` (OP03-R01 regression test coverage gaps).
  - Workstream C (4): `C007` (`reuse_current()` relocation mismatch & uncached inventory digests), `C008` (non-canonical tie-breaking & duplicate flooding), `C009` (container timing, double-Lanczos decode, masked `DECODE_TIMEOUT`, single-segment AVKit), `C010` (8 MB generation record, 4 MB manifest, 1 GB artifact caps blocking ~400-hour scaling).
  - Workstream D (7): `D005`–`D011` (full details in [WORKSTREAM_D_PRODUCT_TESTS.md](WORKSTREAM_D_PRODUCT_TESTS.md)).
- **Specialist P3 findings (8):**
  - Workstream A (5): `A011`–`A015` (see [WORKSTREAM_A_SECURITY.md](WORKSTREAM_A_SECURITY.md)).
  - Workstream D (3): `D012`–`D014` (see [WORKSTREAM_D_PRODUCT_TESTS.md](WORKSTREAM_D_PRODUCT_TESTS.md)).

### Rejected False Positives
- **Zero (`0`)** P0/P1 findings rejected as `FALSE_POSITIVE`, `ALREADY_MITIGATED`, or `HISTORICAL_ONLY`.
- **One (`1`)** severity downgrade (`VIP-AUD-D001`, P1 → P2).

---

## C. Architectural Assessment

| Domain | Assessment |
|---|---|
| **Security & Source Integrity** | Strong baseline (descriptor-relative scanning, sealed generations, immutable source policy). Weakened by pathname TOCTOU at `ffprobe`/`ffmpeg` boundary (`A001`) and unsanitized Python env vars in `vip-runtime.sh` (`A002`). |
| **Process Ownership** | Fail-closed exclusivity holds; **OP03-R01** lock-bound RSS constructor authorization is complete in `d63a8e726` (test gaps remain in `B013`). Real availability/protocol bugs in stale `owner.sock` (`B001`), idle `worker_exited` framing desync (`B009`), and `HEALTH` starvation (`B007`). |
| **Recovery (`CP04-R06`, `CP05-R01`)** | Safe-fail-closed, incomplete operational recovery. Idle Guardian death exits cleanly on pipe EOF; active native calls hold MPS lock (`B003`). `INTERRUPTED_UNCERTAIN` protects previous sealed generations but leaves libraries permanently blocked without an operational reconciliation path (`B005`). |
| **Persistence & Publication** | Sealed generation model prevents partial exposure. Read-time repeated artifact hashing (`C003`) and write-time `fsync` omissions (`A003`, `A006`) warrant tightening. |
| **Retrieval Correctness** | Production normalization/dimension checks exist; query byte-length mismatch crashes the shared worker (`C004`), disproportionately affecting Turkish text. Semantic retrieval accuracy remains `NOT_OBSERVED`. |
| **Temporal Correctness** | Retains integer PTS and rational timebases; avoids `seconds * nominal_fps` edit fabrication. `play(_:)` rejects multi-segment files and seeks before `.readyToPlay` (`D002`). |
| **Native Application Behavior** | Installed `personal-desktop` is functional for basic library search/play but omits diagnostics, saved results, frame previews, and error codes (`D004`). |
| **Runtime Delivery** | Versioned release manifests and offline launch binding exist, but `activate_release`/`rollback_release` do not guard owner exit/lock or update `delivery_pins` (`D003`), and `vip-runtime.sh` fails to isolate Python env (`A002`). |
| **Performance & Scaling (~400h)** | Acceptable for 8-video personal baseline; **not ready** for ~400-hour archive due to `O(W×S)` re-hashing (`C001`), 512-frame/1 GiB caps (`C002`), per-query full artifact hashing (`C003`), per-click full inventory scan (`C005`), and hard 8 MB/4 MB/1 GB caps (`C010`). |
| **Test Reliability** | Selected product regressions are meaningful but miss concurrent restart / `production_worker` startup paths (`B013`). All 16 CP07 historical exceptions are non-product archived Gate/CI issues. |

---

## D. Historical Test Exceptions (16 / 16 Classified)

Independently reproduced and classified offline in [HISTORICAL_TEST_EXCEPTIONS.md](HISTORICAL_TEST_EXCEPTIONS.md):
- **6** Missing historical prerequisite — hardcoded absent `.venv-gate0/bin/python` (`HTE-01`–`HTE-06`).
- **6** Missing historical prerequisite — absent `F01`/`F02` Git commits in local object store (`HTE-10`–`HTE-15`).
- **3** Missing historical prerequisite — sparse checkout omits tracked `H3-F03` files (`HTE-07`–`HTE-09`).
- **1** Stale expectation — PR #258 workflow smoke block hash intentionally changed after PR #258 (`HTE-16`).
- **0** Genuine current VIP Discovery product defects or regressions.

*(Note: `tests/gate2/unit/test_verify.py` fails at collection time for the same absent `F01` commit and is tracked separately from CP07's count of 16.)*

---

## F. Future Qualification (Not Activated)

1. **Independent Semantic Retrieval Evaluation:** Curated English & Turkish ballet query-relevance set with ground-truth windows; measure Recall@K / MRR independently of Desktop/MCP parity.
2. **Larger-Library Performance Qualification:** After fixing `C001`/`C003`/`C005`, benchmark 50–100+ video corpus (~10–40h) for hashing, staging disk, RSS/MPS peaks, and search latency before attempting ~400h.
3. **Recovery Qualification:** Live isolated SIGKILL/orphan tests for stale `owner.sock` (`B001`), `worker_exited` framing (`B009`), active cancel (`B004`), and `INTERRUPTED_UNCERTAIN` reconciliation (`B005`).
4. **Broader Operational Readiness & General Distribution:** Signed/notarized macOS bundle, multi-segment AVKit playback matrix (`D002`), clean rollback drill (`D003`), and full UI diagnostic surface (`D004`).
