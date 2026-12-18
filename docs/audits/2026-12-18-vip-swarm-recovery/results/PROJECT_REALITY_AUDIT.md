# VIP — Project Reality Audit

**Mission:** `VIP-SWARM-RECOVERY-2026-12-18`  
**Audit Date:** 2026-12-18  
**Scope & Authority:** Static, source/document-only independent audit. Preserves `VIP-RUL-275` Codex pause and all operational holds. **Not accepted or executable.**

---

## 1. Executive Decision

**Recommendation: Adopt Option B — Simplified Product-First Qualification.**

Do **not** resume the stalled `VIP-FIN-26` critical path as-is (Option A), and do **not** attempt a broad rewrite (Option D). Instead:
1. **Unblock headless MCP (`E21`) immediately** by restoring `src/vip_fvs/mcp_server.py` (omitted from `F23`) into one pushed convergence branch with a single pinned Python environment (`RUL-202` + `mcp` SDK).
2. **Isolate and resolve `B12`** with a single-attempt, two-phase diagnostic probe (Phase 0 model-free env/MPS check → Phase 1 bounded synthetic forward with `faulthandler` and a 15s teardown reserve) instead of opaque 60s/60s `SIGKILL` loops.
3. **Fix 5 concrete Desktop/Bridge wiring defects (Defects A–E)** and designate **one canonical First Usable Slice path** (fixing Stack B's missing terminology/no-match/save-to-collection or Stack A's real-embedder refusal) before running `D24`.
4. **Supersede generalized Stage-2 sandbox qualification (`F11 → F12`)** for the single-owner local First Usable Slice with a proportionate local startup/clean-exit/refusal check (`2026-12-17-vip-discovery-packets.md:101`), while retaining full `D3`/egress/privacy controls for external/pilot work.

---

## 2. One-Page Plain-Language Summary

VIP has substantial, high-integrity engineering—especially around source-native integer PTS/rational timebase preservation (`gate0/media/`), sealed snapshot persistence (`experiments/persistent_local_index/video_persistence.py`), and read-only MCP tool handlers (`src/vip_fvs/mcp_tools.py`). Yet **zero end-to-end user journeys work today** because of three compounding failures:

1. **Integration & Packaging Gap (`F23`):** The accepted `F23` composition (`50589cf5`) manually projected 155 paths onto `main` (`4dda87bd`) and **silently dropped `src/vip_fvs/mcp_server.py`** (and 6 MCP test files) from `E11` (`33cd0c27`). Meanwhile, `test_desktop_shared_retrieval.py` silently skips when `mcp` is absent, masking the missing server.
2. **Unwired & Broken Desktop UI (`VIPDesktop`):** The SwiftUI app (`apps/macos/VIPDesktop/`) has **zero `AVPlayer.seek`/`CMTime` calls**, **no `collection_add_window` wiring**, **dead `SOURCE` media views**, **ephemeral settings** that reset on every cold reopen, **no clean-exit hook**, and **hardcodes `--fake-embedder`** (`realEG2*` is unreachable from UI). Worse, passing `--media-presentation-config` crashes `vip_fvs.bridge` on startup (`bridge.py:1425` passes `media_presentation_authority=None`).
3. **Opaque Runtime & Process Bottlenecks (`B12` / `F12`):** `B12` is blocked behind a retired-attempt loader (`R221`/`R223` pins, marked non-reusable by `R233`) and an equal 60s/60s `ITIMER_REAL`/watchdog timeout with 0s teardown reserve. `F12` (generalized Stage-2 sandbox harness) has blocked `D23`/`D24` even though `E21` (headless MCP) needs neither UI nor `F12`, and `VIP-FIN-26` accumulated 518 worktrees / 425 local branches with only 3 pushed to `origin`.

---

## 3. Reviewed Exact Refs

| Anchor | Commit SHA / Ref | Role in Audit |
|---|---|---|
| Canonical `origin/main` | `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` | Official plan (`VIP-FIN-26`); lacks `apps/` and `mcp_server.py` |
| Brief branch | `eec80c7bb032f94b933894040cb32b973d8a20b1` | `audit/vip-swarm-recovery-20261218-brief` |
| F23 accepted successor | `78246b60a6dfa66eeadee02918872b866e5f2568` | `codex/vip-fin-26-f23-rul233-doc-remediation` (docs-only over `50589cf5`) |
| F23 product candidate | `50589cf5bd56f240ad3303724a958ee94f9c6858` | Primary audited code tree |
| E11 MCP lineage | `33cd0c270` (`codex/vipfin26-e11-20261217`) | Contains omitted `src/vip_fvs/mcp_server.py` + MCP tests |
| Earlier engineering anchor | `f0f2238a063a93f9da214907b0abcf28aef00896` | Pre-F23 integrated lineage |
| Historic qualification anchor | `0061c8c6b23f9a16175d309344f4d0d24f4a9b0b` | Contains historic P1.3, Stage C, R213, R223 receipts |

---

## 4. As-Built Architecture & First Unmet User Step

- **Intended Flow:** Local Media (`ffprobe` + `source_adapter`) → Versioned Index (`Stack A` SQLite or `Stack B` Sealed Snapshot) → Query (`multi_query` + `eg2_model_loader`) → Consumers (`VIPDesktop` via `vip_fvs.bridge` JSONL, or headless `vip_fvs.mcp_server` stdio) → Playback/Seek (`AVPlayer` at source-native PTS) → Saved Selection (`collections.py`).
- **First Unmet User Step:**
  - **Headless MCP:** Fails at **Step 0 (Startup)** because `src/vip_fvs/mcp_server.py` is absent from `50589cf5`.
  - **Desktop UI:** Fails at **Step 1 (Startup/Media)** if `--media-presentation-config` is passed (`MEDIA_AUTHORITY_UNVERIFIED` exit 2), or at **Step 2 (Real Search)** because `VIPDesktopApp` always passes `--fake-embedder`, or at **Step 3 (Seek/Save)** because `AVPlayer.seek` and `collection_add_window` do not exist in Swift.

---

## 5. Strongest Reusable Positive Evidence

1. **Source-Native PTS & Timebase (`VERIFIED_SOURCE`):** `gate0/media/{proc,tool_identity,source_guard,probe,decode}.py` and `src/vip_fvs/{source_snapshot,video_retrieval,collections}.py` preserve exact integer PTS and rational `Fraction` timebases end-to-end.
2. **Sealed Snapshot Persistence (`VERIFIED_SOURCE`):** `experiments/persistent_local_index/video_persistence.py` and `personal_local_library_snapshot.py` implement atomic, digest-verified, resumable library snapshots.
3. **MCP Handler Parity & Error Hygiene (`VERIFIED_SOURCE` / `VERIFIED_RECEIPT_SCOPE`):** `src/vip_fvs/mcp_tools.py` + `E12-C2` (`0d7f19c0`, 30 synthetic tests) cleanly separate UI from headless retrieval and enforce safe error allowlists.
4. **C21 Blinding & Scoring Harness (`VERIFIED_SOURCE`):** `src/vip_fvs/retrieval_study_{adapter,run}.py` and `experiments/retrieval_quality/metrics.py` provide HMAC-blinded evaluation ready for `C22–C24`.

---

## 6. Ranked Top Material Findings (Summary)

| ID | Priority | Domain | Summary |
|---|---|---|---|
| **F-01** | **P0** | Integration / MCP | `F23` (`50589cf5`) omitted `src/vip_fvs/mcp_server.py` + 6 MCP tests; `test_desktop_shared_retrieval.py` silently skips. |
| **F-02** | **P0** | Desktop / Bridge | 5 live-blocking wiring defects (A: `media_presentation_authority=None` crash; B: dead `SOURCE` UI; C: zero `AVPlayer.seek`/no `WINDOW` save; D: `--fake-embedder` hardcoded; E: ephemeral settings & no termination hook). |
| **F-03** | **P0** | Runtime / B12 | `eg2_candidate_identity.py` pins legacy campaign schemas (`R233` non-reusable); `eg2_qualification.py` uses 60s/60s equal timeout (0s teardown reserve); zero B12/RUL273 commits in Git. |
| **F-04** | **P0** | Architecture / Retrieval | 6 overlapping search stacks & Stack A/B split: neither stack alone satisfies First Usable Slice (Stack A refuses real embedders; Stack B lacks terminology, no-match threshold, and UI save, and re-reads disk 3×/query). |
| **F-05** | **P1** | Media | `real_source_probe.py` reads full file into RAM 3×; `discovery_service.py` hashes entire file on every seek/playback; `preview_cache.py` calls `resolve()` before `O_NOFOLLOW`; `personal_local_video.py` rejects negative PTS. |
| **F-06** | **P1** | Evidence / CI | Zero CI for `VIP-FIN-26` (0 macOS Swift jobs, 0 `tests/vip_fvs/` runs); 7/8 Swift physical tests default-skip; wire fixture test never runs `vip_fvs.bridge`. |
| **F-07** | **P1** | Delivery / Process | 518 worktrees / 425 local branches; only 3/43 `VIP-FIN-26` branches pushed; manual 155-path projection caused 4 review rounds yet missed `mcp_server.py`. |

---

## 7. Next Owner Decision

Authorize **Option B** in a single decision:
1. Approve restoring `E11` (`mcp_server.py` + tests) into one pushed convergence branch with a single pinned Python env (`RUL-202`).
2. Authorize the single-attempt **B12 Phase 0/1 diagnostic probe** (synthetic-only, 0 real media).
3. Authorize **Desktop/Media/Retrieval bounded fixes** (Defects A–E + canonical First Usable Slice stack) and **supersede `F11 → F12`** for local single-owner `D24` with a proportionate local startup/clean-exit/refusal check.
