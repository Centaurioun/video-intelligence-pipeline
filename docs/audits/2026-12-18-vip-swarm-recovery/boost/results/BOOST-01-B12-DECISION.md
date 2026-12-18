# BOOST-01 — B12 Runtime Recovery Decision Report

**Status:** OWNER-REQUESTED STATIC ANALYSIS ONLY; proposals are not operational releases.
**Date:** 2026-12-18
**Repository:** `Centaurioun/video-intelligence-pipeline`
**Mission:** `docs/audits/2026-12-18-vip-swarm-recovery/boost/BOOST-01-B12-RUNTIME-RECOVERY.md`

## Immutable Reference Points & Sanitization Compliance

- **Brief commit:** `a1842f78408c8858454b9d707caf5174b7f62c07` (`BOOST-CAMPAIGN.md`, `BOOST-01-B12-RUNTIME-RECOVERY.md`)
- **Canonical `main`:** `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`
- **Swarm PR #383 head:** `2c724b8ff031b154d626f8ad6e7c3015c1661a06` (`ROOT_CAUSE_REGISTER.md`, `CRITICAL_PATH.md`, `RECOVERY_AND_COMPLETION_PLAN.md`)
- **F23 accepted composition:** `78246b60a6dfa66eeadee02918872b866e5f2568` (underlying product composition `50589cf5bd56f240ad3303724a958ee94f9c6858`; diff confirmed docs-only: 4 files under `docs/agent-runs/2026-12-17-vip-fin-26/F23/`)
- **Historical qualification anchor:** `0061c8c6b23f9a16175d309344f4d0d24f4a9b0b`

**Authority & Sanitization Compliance:** Static repository analysis only. Zero product edits, builds, tests, protected imports/MPS calls, mounts, real media access, or private path disclosures. All private host paths are redacted to `<private-workspace-path>`. Private RUL260/RUL268/RUL271/RUL273/RUL275 artifacts remain `NOT_OBSERVED` / `REPORTED_ONLY`.

---

## 1. Executive Decision, Readiness Verdict & Alternatives

**Readiness Verdict:** **NOT READY FOR RUNTIME RELEASE — BLOCKED ON EVIDENCE (minimum sanitized private RUL268/RUL273 source & audit-blocker excerpt) AND BLOCKED ON ENGINEERING (trusted-parent non-blocking pipe telemetry + non-overlapping finalization teardown repair + generated-only mechanism tests).**

### Shortest Evidence-Backed Decision Tree to Real `VB12` Qualification

Recommended path: **Option A + Conditional Model-Free Phase-0 Gate from Option B**

1. **P1 (Evidence Reconciliation — Owner Disclosure):** Obtain the 4-item minimum sanitized private excerpt of the RUL268/RUL273 supervisor/worker and RUL273 final-audit blocker (Section 9).
2. **P2 (Minimal Mechanism Repair — Engineering Proof Only):** Apply a bounded delta to the RUL268/RUL273 supervisor/worker:
   - Replace post-run scratch filesystem capture in finalization with **trusted-parent non-blocking pipe streaming** of structured JSONL stage events (dedicated inherited FD `event_w`) + bounded `stdout`/`stderr` pipes during active execution.
   - Partition the existing 30s finalization reserve into strict non-overlapping `time.monotonic()` deadlines (`5s SIGTERM -> 5s SIGKILL/reap -> 15s normal hdiutil detach [no -force] -> 5s parent-owned durable receipt write`).
   - Guarantee no sampler calls `torch.mps.*` prior to `MPS_INIT_COMPLETE`, and ensure the 2-image workload invokes `embed_images([img])` as **two singleton calls** (respecting `78246b60:src/vip_fvs/eg2_model_loader.py:610`).
   - Prove all mechanism properties with **independent generated-only unit/subprocess tests** (0 model loads, 0 MPS calls, 0 real media).
3. **P3 (Conditional Model-Free Phase-0 Preflight — Separate Model-Free Authority):**
   - *Branch 1:* If P1 static inspection conclusively proves a single deterministic static bug caused RUL271's `exit 1` (e.g., `-S` omitting `site-packages` before `importlib.metadata` or a stale R223 `eg2_model_loader.py` SHA-256 pin) and no live Seatbelt/host ambiguity remains -> proceed directly from P2 green to P4.
   - *Branch 2 (Default if any Seatbelt/host ambiguity remains):* Execute **one model-free Phase-0 preflight** (0 model loads, 0 MPS allocator calls; exact `-S -B`, `sandbox-exec`, 256 MiB APFS scratch, repaired telemetry) to verify all `PREFLIGHT_*` stages complete cleanly before consuming the real-model release.
4. **P4 (Single Bounded `VB12` Qualification Attempt — Separate Prospective Release `M`, Runtime Proof):** Execute **one** bounded real-EG2 attempt under the existing envelope (`120s` total = `90s` active + `30s` finalization, `256 MiB` logical APFS scratch, `4 GiB` sampled RSS, `6 GiB` sampled MPS driver, `1` model load, `1` synthetic text + `2` singleton generated RGB images, no real media, no retry). Prospective release issuance is strictly separate from attempt consumption.

### Alternatives Evaluated & Rejection / Reconsideration Triggers

- **Pure Option A (Skip Phase-0):** Viable *only* under Branch 1 above.
  - *Reconsideration trigger:* Any uncertainty in `sandbox-exec` rules, `git` access, or `-S` `sys.path` setup -> require P3 first to avoid wasting another single-use model-load attempt.
- **Option B (Split Staged Qualification) Alone:** Model-free Phase-0 preflight **cannot satisfy `VB12`**; it only isolates preflight/containment failures. Phase-1 (bounded real EG2 MPS/BF16 forward pass) remains mandatory for `VB12`.
- **Option C (Change Product Runtime / Backend / Model, e.g., CPU or different Torch/model):** **REJECTED.** Zero evidence implicates the EG2 weights, V2 lock (`f2cc0cf5...`), or MPS/BF16 backend: R213 (`3.43s`), R223 Attempt 007 (`5.61s`), R255 (`10.68s`), R277 Attempt 002 (`6.00s`, exact F23 `eg2_model_loader.py`), and R278 A15 (`6.56s`) all succeeded on this exact V2 lock + MPS/BF16 stack. RUL260 (`exit -11`) was a pre-init sampler call; RUL271 (`exit 1`) was a Python/CLI preflight failure before model construction. Changing backend/model invalidates `DirectModalityEG2Identity` and requires explicit Owner re-approval.
  - *Reconsideration trigger:* Only if a repaired P4 run with clean preflight and post-init MPS sampling reproduces a native `SIGSEGV` inside `SentenceTransformer(..., device="mps")` or forward execution.

---

## 2. Claim / Evidence Table (Including Corrections to Swarm)

| Claim / Topic | Exact Source Reference (`ref:path:line/symbol`) | Evidence Scope | Confidence | Category | Disposition / Correction to Swarm |
|---|---|---|---|---|---|
| F23 `78246b60` vs `50589cf5` product code is byte-identical | `git diff --stat 50589cf5 78246b60` (4 docs files under `F23/`) | `VERIFIED_SOURCE` | High | Verification | Confirmed. |
| **Swarm F-03 Correction (Loader Reusability):** F23 operational Personal Local route does NOT use `EG2CandidatePrecallBinding` or `_PINNED_MODEL` | `78246b60:src/vip_fvs/eg2_model_loader.py:320-352` (`load_controlled_local_eg2_runtime`); `eg2_candidate_identity.py:760,942` (`_PINNED_MODEL`) | `VERIFIED_SOURCE` | High | Swarm Correction | **CORRECTS Swarm F-03:** `0061c8c6:.../R233_LIVE_IDENTITY_PREFLIGHT.json:87` (`FROZEN_LOADER_NOT_REUSABLE_FOR_CURRENT_OPERATIONAL_RELEASE`) predated R234/R251/Personal Local and is **stale** for F23. Personal Local gates explicitly refuse `precall_binding`. |
| **Swarm F-03 Correction (Teardown Reserve):** Historical `eg2_qualification.py` 60s/60s timer is not the RUL268/RUL273 supervisor | `78246b60:src/vip_fvs/eg2_qualification.py:1184,1201`; `a1842f78:.../BOOST-01-B12-RUNTIME-RECOVERY.md` | `VERIFIED_SOURCE` (historical) / `REPORTED_ONLY` (RUL268) | High | Swarm Correction | **CORRECTS Swarm F-03:** RUL268 reportedly already uses `120s = 90s active + 30s finalization`; RUL273's blocker is synchronous FS I/O in finalization, not a 0s reserve. |
| Three F23 operational routes call `torch.mps.driver_allocated_memory()` **before** controlled MPS init | `78246b60:src/vip_fvs/eg2_model_loader.py:102-118`; `personal_local_library_search.py:282-284,314`; `ordinary_v2_build.py:1487,1515`; `local_v2_session.py:240,471` | `VERIFIED_SOURCE` | High | Defect | **New finding (product defect):** Matches reported RUL260 (`exit -11`) pre-init MPS sampler mechanism. Requires P5 guard across all 3 sites. |
| F23 `embed_images()` fails on 2-image batch call (`<\|image\|>` token mismatch) | `78246b60:src/vip_fvs/eg2_model_loader.py:608-623`; `0061c8c6:.../2026-12-06-stage-c-first-run-failure/stage_c_failure_receipt.json` | `VERIFIED_SOURCE` + `VERIFIED_RECEIPT_SCOPE` | High | Defect / Constraint | **New finding (product constraint):** B12's 2-image workload must make two singleton `embed_images([img])` calls unless `:610` is fixed in P5. |
| Zero explicit `torch.mps.synchronize()` / `empty_cache()` in F23 `src/` | `git grep torch\.mps 78246b60 -- src/` | `VERIFIED_SOURCE` | High | Verification | Teardown relies on clean Python process exit. |
| F23 `eg2_model_loader.py` SHA-256 drifted from R223, changing derived profile fingerprints | `78246b60:src/vip_fvs/eg2_model_loader.py` (`b2eb5b8a...`) vs `R233_LIVE_IDENTITY_PREFLIGHT.json:77` (`2f6f7be6...`); `local_semantic.py:439,492`; `R277_PERSONAL_LOCAL_ATTEMPT_002_EXECUTION_RECEIPT.md` | `VERIFIED_SOURCE` + `VERIFIED_RECEIPT_SCOPE` | High | Verification | F23 derives `POINT: 6095bea6...`, `VIDEO_WINDOW: 969b90cc...` (not R223's `92e14dca...`/`b2f9f5ba...`). Stale R223 loader digest pin would fail preflight. |
| V2 runtime lock SHA-256 unchanged at F23 | `78246b60:requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` & `config/runtime/eg2-mps-py313-darwin-arm64-v2.json` (`f2cc0cf5...`) | `VERIFIED_SOURCE` | High | Verification | Matches R213/R223/R255/R277/R278. |
| Historical V2 MPS/BF16 runs use ~3.4–10.7s, ~1.24–1.41 GiB RSS, ~2.67–2.69 GiB MPS driver | `0061c8c6:.../R213`, `R223_ATTEMPT_007`, `R255`, `R277_ATTEMPT_002`, `R278_A15` | `VERIFIED_RECEIPT_SCOPE` | High | Verification | Proves RUL268 envelope (`90s`/`4 GiB`/`6 GiB`/`256 MiB`) has ample headroom; does **not** transfer as `VB12`. |
| Exact RUL271 `exit 1` substage & RUL273 final-audit blocker | Private artifacts outside repo | `NOT_OBSERVED` / `REPORTED_ONLY` | N/A | Missing Evidence | Requires P1 minimum sanitized excerpt; do not fabricate root cause. |

---

## 3. Q1 — F23 Product Loader, Direct-Modality Identity & Lifecycle Stages

### Six Authority Paths in `load_controlled_local_eg2_runtime()` (`78246b60:src/vip_fvs/eg2_model_loader.py:290-724`)

1. `personal_local_library_search_gate` (`:320-330,462-489`) — operational multi-member library search; **refuses `precall_binding`**.
2. `personal_local_search_gate` (`:331-332,351,439-461`) — operational single-video search; **refuses `precall_binding`**.
3. `personal_local_gate` (`:333-334,349,416-438`) — operational personal-local indexing; **refuses `precall_binding`**.
4. `LocalV2ServingPrecallBinding` via `load_controlled_local_eg2_v2_runtime()` (`:510-521,726-880`).
5. `OrdinaryV2BuildPrecallBinding` (`:335-346,529-563`).
6. `EG2CandidatePrecallBinding` (`:522-528`), accepting **3 schemas** (`eg2_candidate_identity.py:675-715`) covering 4 identities: `vip07.eg2-candidate-precall-binding.v3` (`SYNTHETIC_ONLY`, R221 & R223), `vip07.eg2-operational-pilot-binding.v1` (`REAL_EG2_PILOT`, R234), and `vip07.eg2-local-exploratory-binding.v1` (`LOCAL_EXPLORATORY`, R251).

### Operational vs Historical-Only Requirements

- **Required in F23 Operational Route:** `DirectModalityEG2Identity` (`local_semantic.py:422-499`), pinned model `google/embeddinggemma-2` rev `f9972ac22e696a105c482202646979e33e4b5a1e`, 12-file inventory `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`, weights `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`, processor `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c`, V2 lock `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`, Python `3.13.18`, `darwin-arm64`, `mps`/`bfloat16`, 49-package set `84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b`, live `sentence_bert_config.json` (minus `"message"`), `prompts["Retrieval-query"] == "task: search result | query: "`, tokenizer inventory SHA-256, and derived `RealEG2Profile` fingerprints (`POINT: 6095bea6086cdb7bacaef451f8061470a20fffc91e33fb05460e25a2baafdb11`, `VIDEO_WINDOW: 969b90cc19123ff2f6cf57e12c3a7ff87c8ca3c99bd3f9da3fbdf1829edfe72b` for F23's `eg2_model_loader.py` `b2eb5b8aeabbe1c66a2dfd498a6f03add714f6ff4e0024cf89d9a8035ce517bb`).
- **Historical-Only:** R221/R223 campaign IDs and hardcoded private output paths (`eg2_candidate_identity.py:681-696`), `eg2_qualification.py`'s `60s`/`60s` timeout and `vip07-r223-eg2-shared-retrieval-007` check (`:1184-1203`), and `_PINNED_MODEL`'s hardcoded private host paths (`eg2_candidate_identity.py:240-243`, used only by `EG2CandidatePrecallBinding` and `LocalV2ServingPrecallBinding`, never Personal Local).

### Eight Lifecycle Stages

1. Read-only 12-file SHA-256 availability (`verify_eg2_artifact_inventory`, `:76-99`).
2. Offline env check + `torch`/`SentenceTransformer` import (`:353-364`).
3. MPS availability check (`:366`) — **Hazard #1:** 3 operational routes call `torch.mps.driver_allocated_memory()` before step 4 (`personal_local_library_search.py:314`, `ordinary_v2_build.py:1487,1515`, `local_v2_session.py:240,471`).
4. Single `SentenceTransformer(..., device="mps", local_files_only=True, model_kwargs={"torch_dtype": torch.bfloat16})` + deep-copy `modality_config` without `"message"` (`:572-592`).
5. Text (`encode_query`, `:601-606`) & Image (`embed_images`, `:608-623`) — **Hazard #2:** `:610` fails on 2-image batches unless called as singletons.
6. Video window encoding (`encode_video_windows`, `:625-660`).
7. `DirectModalityEG2Identity` / `RealEG2Profile` compatibility (`:883-941`).
8. Native teardown (0 `torch.mps.synchronize()`/`empty_cache()` calls in `src/`; relies on clean process exit).

---

## 4. Q2 — Historical Qualification Comparability Table & Transferability

| Run / Ref | Evidence Scope | Host / Backend | Python / Lock | Model & Loader | Rep Version | Sandbox / Flags | Workload | Observed Outcome & Maxima | Transfers to F23 VB12? |
|---|---|---|---|---|---|---|---|---|---|
| **P1.3** (`0061c8c6`, `b452acbc`) | `VERIFIED_RECEIPT_SCOPE` | macOS arm64, MPS/bf16 | Pre-V2 (`NOT_OBSERVED`) | 12-file `2769fd6b...` | `p13-v1` | Unsandboxed; `eg2_qualification.py` 60s/60s | 6 inputs (text, img, 4f vid) | `QUALIFIED_REAL_EG2`, `~7.4s`, `1.32 GiB` RSS, `2.67–2.69 GiB` MPS | **NO** (`p13-v1`, pre-V2, unsandboxed). |
| **Stage C Fail #1/#2 & Pass** (`0061c8c6`, `be7bcc28`) | `VERIFIED_RECEIPT_SCOPE` | macOS arm64, MPS/bf16 | Py 3.14 spike venv | Same 12-file | `p13-v1` | Unsandboxed | 2 imgs, 2 vids, 12 texts | Fail #1: 2-img `<\|image\|>` `ValueError`; Fail #2: `/tmp` vs `/private/tmp`; Pass: `4.26–5.18s`/proc, `1.35–1.38 GiB` RSS, `2.69 GiB` MPS | **NO** (Py 3.14, `p13-v1`, unsandboxed). **Defects transfer:** singleton-image & `/tmp` canonicalization constraints. |
| **R213** (`0061c8c6`, `4c15282a`) | `VERIFIED_RECEIPT_SCOPE` | macOS arm64, MPS/bf16 | Py 3.13.18, V2 lock `f2cc0cf5...` | Same 12-file | `direct-modality-v2` | Unsandboxed | 4 inputs | `3.43s`, `1.41 GiB` RSS, `2.69 GiB` MPS, `0 B` temp | **NO** (older commit, unsandboxed). Baseline V2 proof only. |
| **R223 Att 007** (`0061c8c6`, `6fcc75ec`) | `VERIFIED_RECEIPT_SCOPE` | macOS arm64, MPS/bf16 | Py 3.13.18, V2 lock `f2cc0cf5...`, 49 pkgs | Same 12-file; loader `2f6f7be6...` | `direct-modality-v2` | Unsandboxed; `eg2_qualification.py` 60s/60s | 5 synthetic inputs | `QUALIFIED_REAL_EG2` (26/26), `5.610s`, `1.25 GiB` RSS, `2.69 GiB` MPS, `190 KiB` temp | **NO** (older loader `2f6f7be6...`, unsandboxed, no `-S -B`/APFS). |
| **R255 (`R254`)** (`0061c8c6`, `4563d096`) | `VERIFIED_RECEIPT_SCOPE` | macOS arm64, MPS/bf16 | Py 3.13.18, V2 lock `f2cc0cf5...` | Same 12-file | `direct-modality-v2` (`LOCAL_EXPLORATORY`) | Unsandboxed | 1 query + 3 video windows (24f) | `SUCCEEDED`, `10.68s`, `1.24 GiB` RSS, `2.69 GiB` MPS, `0 B` temp | **NO** (exploratory binding, older commit, unsandboxed). |
| **R277 Att 001** (`0061c8c6`, `3a1b43c4`) | `VERIFIED_RECEIPT_SCOPE` | macOS arm64 | Py 3.13.18, V2 lock | Same 12-file | `direct-modality-v2` (Personal Local) | Unsandboxed; direct script launch | 0 loads | `FAILED` pre-construction: `src/vip_fvs/collections.py` shadowed stdlib `collections` (`ImportError`) | **Hazard transfers:** confirms `-m` / clean `sys.path` requirement. |
| **R277 Att 002** (`0061c8c6`, `a1818695`) | `VERIFIED_RECEIPT_SCOPE` | macOS arm64, MPS/bf16 | Py 3.13.18, V2 lock `f2cc0cf5...` | Same 12-file; **exact F23 loader `b2eb5b8a...`** | `direct-modality-v2` (Personal Local) | Unsandboxed; `-m vip_fvs.cli` | 2 synthetic windows + 1 query | `SUCCEEDED`, `6.001s`, `1.26 GiB` RSS, `2.67 GiB` MPS, `108 KiB` temp; fingerprints `6095bea6...`/`969b90cc...` | **Closest F23 loader baseline, NOT VB12** (unsandboxed, no `-S -B`/APFS, not F23 commit, live host `NOT_OBSERVED`). |
| **R278 A15 Att 004** (`0061c8c6`, `63f83e0a`) | `VERIFIED_RECEIPT_SCOPE` | macOS arm64, MPS/bf16 | Py 3.13.18, V2 lock `f2cc0cf5...` | Same 12-file | `direct-modality-v2` (Personal Local) | Unsandboxed | 3 video windows (24f) + 1 query | `SUCCEEDED`, `6.562s`, `1.30 GiB` RSS, `2.69 GiB` MPS, `120 KiB` temp | **NO** (unsandboxed, real-source run). |
| **RUL260 (`b12-rul254-01`)** | `REPORTED_ONLY` | macOS arm64, MPS/bf16 | Private B12 env | Pinned EG2 | `direct-modality-v2` | Private harness | Bounded B12 | Consumed, `exit -11` (`SIGSEGV`) in `torch.mps.driver_allocated_memory()` before controlled MPS startup | Proves sampler must never call `torch.mps.*` pre-init. |
| **RUL271 (`b12-rul268-01`)** | `REPORTED_ONLY` | macOS arm64, MPS/bf16 | Private RUL268 env | Pinned EG2 | `direct-modality-v2` | `-S -B`, `sandbox-exec`, 120s (90+30), 256 MiB APFS, 4/6 GiB | 1 text + 2 imgs (unreached) | Consumed, `exit 1` at `runtime_preflight=STARTED`; stderr lost on scratch detach | Distinct from `SIGSEGV`; proves durable telemetry cannot rely on post-detach scratch files. |

**Budget Headroom Verdict:** Across all 5 V2 runs (`3.43–10.68s`, `1.24–1.41 GiB` RSS, `2.67–2.69 GiB` MPS driver, `<=190 KiB` temp), usage stays well below the RUL268 envelope (`90s` active, `4 GiB` RSS, `6 GiB` MPS driver, `256 MiB` scratch). **Retain the existing envelope; no budget expansion is justified.**

---

## 5. Q3 — Exception / Failure Tree for RUL271 `exit 1` at `runtime_preflight=STARTED`

**Native Signal vs Python Failure:** Exit `1` is a normal Python/CLI non-zero exit (handled exception or `SystemExit(1)`), **not** a native signal (`-11`/`-9`/`-6`) and **not** a proven recurrence of RUL260's `SIGSEGV`.

| Preflight Substage | Candidate Exceptions | Diagnosable from Git? | Specific Triggers under `-S -B` + `sandbox-exec` |
|---|---|---|---|
| **1. Path resolution** | `FileNotFoundError`, `PermissionError`, `ValueError` | Partial (`eg2_qualification.py:848-854,905`; Stage C #2) | macOS `/tmp` -> `/private/tmp` or `/var` -> `/private/var` canonicalization; `sandbox-exec` denying `stat`/`realpath` on parent dirs or external registry JSON (`eg2_qualification.py:905`). |
| **2. Package metadata / spec / `sys.path`** | `ModuleNotFoundError`, `ImportError`, `ValueError("EG2_V2_PACKAGE_COUNT_MISMATCH")` | **YES — High-signal static mechanisms** (`eg2_qualification.py:918-924`; `R277 Att 001`) | (a) **`python -S` skips `import site`:** CPython `getpath.c` sets `sys.prefix` from `pyvenv.cfg`, but does **not** add `site-packages` or process `.pth` files; unless explicitly restored, `importlib.metadata.distributions()` returns **0 packages** (not 49) and third-party imports fail. (b) Direct script launch inside `src/vip_fvs/` causes `src/vip_fvs/collections.py` to shadow stdlib `collections` (`R277 Att 001`). |
| **3. Version / origin comparison** | `ValueError` (runtime/interpreter/prefix mismatch), `PermissionError` | Partial (`eg2_qualification.py:927-930`; `ordinary_v2_build.py:622-631`) | `sys.executable` symlink vs resolved binary, `sys.prefix` mismatch, or `sandbox-exec` blocking `Path(sys.executable).read_bytes()` for interpreter SHA-256. |
| **4. `torch` import / MPS availability** | `ModuleNotFoundError`, `ImportError`, `RuntimeError("EG2_MPS_UNAVAILABLE")` | Partial (`eg2_model_loader.py:357-367`) | Missing `site-packages` under `-S`; or `sandbox-exec` blocking dylib load / Metal Mach service causing `is_available() == False`. |
| **5. Checked `git` commands** | `CalledProcessError`, `FileNotFoundError`, `PermissionError` | Partial (`eg2_qualification.py:881-891`) | `sandbox-exec` blocking `git` binary, `.git` worktree common-dir reads, or `git verify-commit` (GPG/SSH agent socket). |
| **6. Loader / runtime-lock digest** | `ValueError("EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH")` | **YES — Verified drift** | F23 `eg2_model_loader.py` (`b2eb5b8a...`) differs from R223 (`2f6f7be6...`); derived profile fingerprints also differ (`6095bea6...`/`969b90cc...` vs `92e14dca...`/`b2f9f5ba...`). |
| **7. Receipt / release validation** | `ValueError` (schema, digest, immutability, `O_NOFOLLOW`) | Partial (`eg2_qualification.py:855-877`) | Exact RUL268 worker schema is `NOT_OBSERVED`; any mismatch exits `1` before model load. |

**Conclusion:** The actual failing substage in `b12-rul268-01` is **`NOT_OBSERVED`**. Do not attribute it to `sandbox-exec` or Torch without observed failure telemetry.

---

## 6. Q4 — Minimal Evidence-Capture & Teardown Delta Design (Solving RUL273 Audit Blocker)

### 6.1 Alternative Comparison

| Option | Mechanism | Scratch I/O in Finalization? | Verdict & Key Trade-Offs |
|---|---|---|---|
| **Option 4.1 (RECOMMENDED): Trusted-parent non-blocking pipe streaming (dedicated `event_w` FD + bounded `stdout`/`stderr`)** | Child writes scratch-only artifacts to APFS scratch and streams compact JSONL stage/error events to inherited `event_w` pipe FD during active execution. Parent drains all pipes continuously via `selectors` with hard byte caps into RAM and writes the durable receipt solely to parent-owned durable storage. | **ZERO** | **SELECT.** Eliminates RUL273's synchronous scratch-I/O blocker by construction and avoids C++/tqdm interleaving corrupting JSONL. *Precondition:* Seatbelt profile permits writes to inherited anonymous pipe FDs (same as stdout/stderr) and wrapper preserves `pass_fds=(event_w,)`. |
| **Option 4.2 (FALLBACK ONLY): Framed JSONL sentinel lines on `stderr`** | Same parent non-blocking drain as 4.1, but child emits prefixed JSONL records on `stderr` instead of a dedicated FD. | **ZERO** | **VIABLE FALLBACK** if `sandbox-exec`/wrapper cannot pass FD `>= 3`; slightly weaker because native library writes to `stderr` can interleave mid-line. |
| **Option 4.3 (REJECTED AS PRIMARY): Independently time-bounded capture helper subprocess in finalization** | Separate helper subprocess copies capped scratch files under a 5s sub-deadline during finalization. | **YES (bounded, still hazardous)** | **REJECT.** If APFS scratch is full or wedged and the helper blocks in uninterruptible kernel I/O (`D` state), killing the helper may fail to close its open FD on the mountpoint, causing **normal `hdiutil detach` (no `-force`) to fail with `Resource busy`**. Also cuts into detach budget. |
| **Option 4.4 (REJECTED): Synchronous parent FS copy / `rglob` / `fsync` on scratch in finalization** | Parent traverses/copies scratch after child exit. | **YES (uncapped)** | **REJECT.** Reproduces RUL273 final-audit blocker. |

### 6.2 Non-Overlapping Deadline & State Machine (`120s = 90s Active + 30s Finalization`)

All deadlines use `time.monotonic()` in the trusted parent:

- **Phase 0 (`MOUNTED_READY`, pre-T0 bounded):** Attach 256 MiB APFS scratch (`hdiutil attach`, timeout 15s); reserve attempt ID once (`O_CREAT|O_EXCL|O_NOFOLLOW`); open non-blocking pipes (`event_r`/`event_w`, `stdout`, `stderr`). On failure -> no child spawn; write `PREFLIGHT_ABORTED`.
- **Phase 1 (`RUNNING_ACTIVE`, `[0s, 90s]`):** Spawn child with `start_new_session=True`, `close_fds=True`, `stdin=DEVNULL`, `pass_fds=(event_w,)`, `PYTHONUNBUFFERED=1` (preserving `-S -B` and `sandbox-exec`). Parent `selectors` loop drains `event_r` (cap 64 KiB, max 256 lines, 1 KiB/line), `stdout` (32 KiB cap), `stderr` (32 KiB cap); excess bytes are **drained and discarded** (`truncated=true`, `dropped_bytes` incremented) to prevent pipe deadlock. Parent polls child RSS (`<= 4 GiB`); child reports `mps_driver_bytes` (`<= 6 GiB`) over `event_w` only *after* `MPS_INIT_COMPLETE`. Enforced cutoff on `t >= 90s`, RSS > 4 GiB, MPS > 6 GiB, or child exit.
- **Phase 2a (`FINALIZING_SIGTERM`, `[T_end, T_end + 5s]`):** If child alive, `os.killpg(pgid, SIGTERM)`; keep draining pipes non-blockingly until EOF or `+5s`.
- **Phase 2b (`FINALIZING_SIGKILL`, `[T_end + 5s, T_end + 10s]`):** If still alive, `os.killpg(pgid, SIGKILL)`; poll `waitpid(..., WNOHANG)` up to `+10s`. Close parent pipe FDs regardless. Record `enforced_cutoffs` separately from observed `reaped: bool` and `returncode` (never claim OS reap succeeded if process remains in `D` state).
- **Phase 2c (`FINALIZING_DETACH`, `[T_end + 10s, T_end + 25s]`):** Run normal `hdiutil detach <dev>` (**no `-force`**) in a bounded subprocess (`timeout=15s`). Zero parent `rglob`/`fsync` on scratch. Record observed `scratch_detach_status`: `DETACHED_CLEAN | DETACH_FAILED | DETACH_TIMED_OUT_NOT_FORCE_DETACHED`.
- **Phase 2d (`FINALIZED_*`, `[T_end + 25s, T_end + 30s]`):** Parent alone writes sanitized durable receipt (`<= 64 KiB`, `O_CREAT|O_EXCL|O_NOFOLLOW`, `0o600`) to parent-owned durable directory.

### 6.3 Fail-Closed Edge-Case Matrix & Bounded Schemas

- **Process identity:** `start_new_session=True` sets `PGID == child PID`; all signals target `-pgid`, preventing orphaned grandchildren from holding APFS scratch busy.
- **Parent signal handling:** Parent traps `SIGTERM`/`SIGINT` -> sets stop flag -> transitions immediately to Phase `2a` -> `2b` -> `2c` -> `2d`.
- **Backpressure & hung I/O:** Non-blocking pipe FDs + discard-after-cap draining prevent `write()` stalls/`SIGPIPE`; external `hdiutil` calls use explicit subprocess timeouts; zero synchronous scratch I/O in finalization.
- **Parent/sampler death:** No sampler imports/calls `torch.mps.*` before `MPS_INIT_COMPLETE`; child treats `BrokenPipeError` on `event_w` or parent PID change as fatal and exits cleanly.
- **Oversized/malformed records & sanitization:** Lines > 1 KiB, invalid UTF-8 (`errors="replace"`), invalid JSON, or unknown fields set `event_stream_status="MALFORMED_OR_OVERSIZED"` and fail closed (`FAILED_MALFORMED_TELEMETRY`). Redact private home prefixes/secrets before writing durable receipt (`<= 64 KiB`).
- **Partial capture / missing evidence:** Receipt records `evidence_completeness` (`COMPLETE | PARTIAL_TRUNCATED | MISSING_INCOMPLETE`). Promotion to `VB12_SATISFIED` fails closed unless `COMPLETE`, `reaped=true`, `returncode=0`, `scratch_detach_status="DETACHED_CLEAN"`, and all workload predicates pass.
- **Child JSONL Event Schema:** `{"seq": int, "ts_mono": float, "stage": enum, "status": "STARTED|COMPLETED|FAILED", "error_type": str|null, "error_code": str|null, "detail": str(<=256B), "mps_driver_bytes": int|null}`
- **Stage Chronology Enum:** `WORKER_BOOT` -> `PREFLIGHT_PATHS` -> `PREFLIGHT_SITE_AND_PACKAGES` -> `PREFLIGHT_RUNTIME_IDENTITY` -> `PREFLIGHT_TORCH_MPS_AVAIL` -> `PREFLIGHT_GIT_AND_DIGESTS` -> `PREFLIGHT_RELEASE_VALIDATION` -> `MODEL_LOAD` -> `MPS_INIT_COMPLETE` -> `ENCODE_TEXT` -> `ENCODE_IMAGE_1` -> `ENCODE_IMAGE_2` -> `OUTPUT_VERIFICATION` -> `WORKER_TEARDOWN`.
- **Parent Durable Receipt (`vip07.b12-attempt-receipt.v1`):** `attempt_id`, `candidate_commit`, `candidate_tree`, `declared_controls`, `observed_controls`, `stage_timeline[]`, `last_started_stage`, `last_completed_stage`, `failure_stage`, `failure_exception_type`, `failure_code`, `returncode`, `signal`, `reaped`, `enforced_cutoffs[]`, `scratch_detach_status`, `evidence_completeness`, `stdout_excerpt` (capped/sanitized), `stderr_excerpt` (capped/sanitized), `stdout_truncated`, `stderr_truncated`, `workload_metrics`, `resource_maxima`, `disposition`.

---

## 7. Minimal Engineering Work Packets, Critical Path & Parallelism

| Packet | Dependency | Exclusive Ownership | Changed Contract | Targeted Acceptance & Negative Tests (Generated-Only) | Rollback / Stop | Effort | Separate Auth |
|---|---|---|---|---|---|---|---|
| **P1: Sanitized RUL268/RUL273 Reconciliation** | Owner 4-item excerpt | Docs/decision record only | Bind private supervisor/worker SHA, entrypoint, `-S -B` setup, RUL273 blocker | Static reconciliation | Stop if private candidate unidentifiable | Small | Owner disclosure |
| **P2: Telemetry & Teardown Delta** | P1 | Private RUL268/RUL273 supervisor & worker modules + new generated-only test module | Non-blocking `event_w` pipe, discard-after-cap drain, `5s/5s/15s/5s` finalization, post-MPS-init sampling, singleton-image calls | (1) Early `exit 1` at each preflight stage durably captured; (2) 10 MiB stderr flood doesn't deadlock or exceed 64 KiB receipt; (3) hung child killed via PGID within 10s; (4) simulated slow detach times out at 15s without `-force` and fails closed; (5) malformed JSONL fails closed; (6) sampler never touches `torch.mps` pre-init | Revert delta branch; 0 operational state touched | Small–Med | Engineering auth |
| **P3: Conditional Model-Free Phase-0 Preflight** | P2 green | Operational invocation only (0 code edits) | Exact `-S -B`, `sandbox-exec`, APFS scratch, repaired telemetry; `0` model loads, `0` MPS calls | All `PREFLIGHT_*` `COMPLETED`, `returncode=0`, `DETACHED_CLEAN`, `COMPLETE` | 1 attempt max; stop on failure and inspect `failure_stage` | Small | Separate model-free release |
| **P4: Single Bounded `VB12` Attempt** | P2 (+ P3 if needed) | Operational invocation only (0 code edits) | Future Operation Packet (Section 8) | Finite `(1, 768)` `<f4` L2 text + 2 singleton image vectors on MPS/bf16, `returncode=0`, ceilings met, `DETACHED_CLEAN`, `COMPLETE` | **1 attempt max, no retry.** Native `SIGSEGV` inside load/forward -> halt & reconsider Option C | Small | Separate Release `M` |
| **P5 (Parallel, Non-Blocking for VB12): F23 Product Loader Hygiene** | Separate product auth (`R1`/`R4` lane) | `src/vip_fvs/{eg2_model_loader,personal_local_library_search,ordinary_v2_build,local_v2_session}.py` | Guard all 3 pre-constructor MPS sampler calls (`personal_local_library_search.py:314`, `ordinary_v2_build.py:1487,1515`, `local_v2_session.py:240,471`); fix multi-image `embed_images` (`eg2_model_loader.py:610`) | Unit tests: pre-constructor checks never invoke `torch.mps.driver_allocated_memory()`; 2-image `embed_images` succeeds without `<\|image\|>` `ValueError` | Standard Git revert; note `eg2_model_loader.py` SHA-256 & derived profile fingerprints update | Small | Engineering auth |

- **B12 Critical Path:** `P1 (Owner Excerpt)` -> `P2 (Telemetry/Teardown Delta + Generated Tests)` -> `[P3 (Optional Model-Free Phase-0)]` -> `P4 (Single Bounded VB12 Attempt)` -> `VB12_SATISFIED` -> unlocks `A22` -> `B23` -> `E21 || D24` (First Usable Slice).
- **Parallelizable Without VB12:** `R1` (`E11` `mcp_server.py` restore + `RUL-202` env — **not** a prerequisite for B12), `P5` (F23 product loader hygiene), `R3` (Desktop Defects A–E), `R4` (Media/Stack B hardening), `BOOST-02` (Canonical Search Journey).
- **Hard-Blocked on VB12:** `A22`, `B23`, `E21`, `D24`, `F12` (reportedly closed pending VB12), `C22–C24`, `F22`, `F24`.

---

## 8. Future Operation Packet Specification (Prospective — Not Authorized Here)

- **Entrypoint & Preconditions:** Accepted RUL268/RUL273 supervisor entrypoint (pinned in P1) with P2 delta merged and all generated-only tests green; clean isolated worktree at exact accepted F23 product candidate (or P2+F23 commit); `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONDONTWRITEBYTECODE=1`; 0 network/downloads; 0 real media.
- **Live Identity Observations (Once Authorized):** Python `3.13.18`, `darwin-arm64`, V2 lock `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`, 49-package set `84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b`, model `google/embeddinggemma-2` rev `f9972ac22e696a105c482202646979e33e4b5a1e`, 12-file inventory `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`, weights `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`, processor `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c`, exact `eg2_model_loader.py` SHA-256 of the executed commit (`b2eb5b8a...` at unmodified F23), and **derived** `RealEG2Profile` fingerprints (`POINT: 6095bea6086cdb7bacaef451f8061470a20fffc91e33fb05460e25a2baafdb11`, `VIDEO_WINDOW: 969b90cc19123ff2f6cf57e12c3a7ff87c8ca3c99bd3f9da3fbdf1829edfe72b` at unmodified F23; recomputed if P5 lands first).
- **Declared Controls vs Observed Controls:** Separate declared limits (`120s = 90s active + 30s finalization [5s/5s/15s/5s]`, `256 MiB` logical APFS scratch, `4 GiB` sampled RSS, `6 GiB` sampled MPS driver, `-S -B`, `sandbox-exec`) from observed measurements (`elapsed_s`, `peak_rss_bytes`, `peak_mps_driver_bytes`, `scratch_bytes`, `enforced_cutoffs`, `reaped`, `scratch_detach_status`). Explicitly record that RSS/MPS checks are sampled, not continuous OS memory interrupts.
- **Single-Attempt Workload:** `1` physical `SentenceTransformer(..., device="mps", local_files_only=True, model_kwargs={"torch_dtype": torch.bfloat16})` construction; `1` synthetic text query (`Retrieval-query` prompt); `2` in-memory generated RGB images encoded as **two singleton calls** (`[img1]`, `[img2]`); verify `(1, 768)` `<f4`, all finite, L2 norm within `1e-6` of `1.0`; `0` retries.
- **Promotion Rule:** `VB12_SATISFIED` requires `returncode == 0`, `reaped == True`, `scratch_detach_status == "DETACHED_CLEAN"`, `evidence_completeness == "COMPLETE"`, all resource maxima within ceilings, all identity checks matched, and all text + image vector predicates true. Release issuance is separate from attempt consumption; any failure consumes the attempt and halts without retry.

---

## 9. Owner Decisions Requested & Minimum Missing Private Evidence

**Owner Decisions Requested:**
1. Approve the **P1 -> P2 -> [P3] -> P4** recovery sequence (and confirm scheduling **P5** in parallel on the `R1`/`R4` lane across all 3 pre-constructor MPS sampler sites + `embed_images`).
2. Confirm **Option C** (changing model/backend/Torch) remains rejected unless a repaired P4 run reproduces a native `SIGSEGV` inside EG2 load/forward.

**Minimum Sanitized Private Excerpt Needed for P1 (no secrets, private paths, media names, or raw logs):**
1. Exact candidate commit/tree SHA and module/entrypoint symbol of the RUL268/RUL273 supervisor and worker.
2. Sanitized preflight substage order and `-S -B` / `sandbox-exec` invocation flags (specifically whether `site-packages` is restored under `-S`, whether FD `>= 3` inheritance is permitted by the Seatbelt profile, and which `git`/file paths preflight accesses).
3. Exact RUL273 final-audit blocker summary (which synchronous filesystem operations in finalization could block beyond deadline or consume teardown reserve).
4. Exact `eg2_model_loader.py` SHA-256 and `DirectModalityEG2Identity` / profile fingerprints pinned by the RUL268/RUL273 candidate (to confirm whether F23's `b2eb5b8a...` + `6095bea6...`/`969b90cc...` vs R223's `2f6f7be6...` + `92e14dca...`/`b2f9f5ba...` is expected).

---

## 10. Six-Cycle Refinement Summary, Independent Challenge Disposition & Limits

1. **Product Scope:** Narrowed from historical `eg2_qualification.py` to the private RUL268/RUL273 mechanism + F23 operational loader contract; kept `VB12` bounded without designing a universal supervisor.
2. **Repository Evidence:** Disproved Swarm F-03's stale R233 loader claim; verified R277 Attempt 002 proves exact F23 `eg2_model_loader.py` (`b2eb5b8a...`) succeeds in `6.001s`; caught the profile-fingerprint drift (`6095bea6...`/`969b90cc...` vs R223's `92e14dca...`/`b2f9f5ba...`); uncovered **three** pre-constructor `torch.mps.driver_allocated_memory()` sites in F23 plus the 2-image `<|image|>` bug.
3. **Dependencies:** Proved B12 has zero dependency on `R1` (`E11`/`mcp_server.py`) or `F12`.
4. **Parallelism:** Separated B12 critical path (`P1–P4`) from non-overlapping parallel lanes (`R1`, `P5`, `R3`, `R4`, `BOOST-02`).
5. **Failure & Safety:** Rejected finalization capture helpers (uninterruptible `D`-state mountpoint FD hazard blocking normal `hdiutil detach`); selected trusted-parent non-blocking pipe streaming during active execution + strict `5s/5s/15s/5s` non-overlapping finalization deadlines + no `-force` detach.
6. **Execution Simulation:** Inserted conditional model-free Phase-0 preflight (`P3`) when P1 leaves any Seatbelt/host ambiguity, preventing another wasted single-use model-load attempt.

**Independent Challenge Disposition:** Skeptical review against F23 source and `0061c8c6` receipts caught and corrected 6 defects/gaps from the first pass (wrong F23 profile fingerprints, 2 missed pre-constructor MPS sampler sites in `ordinary_v2_build.py` and `local_v2_session.py`, 4 missed post-R223 receipts including R277 Attempt 002, missing Claim/Evidence table, incomplete Q4 helper-FD hazard analysis, and 3-vs-4 schema count). No unresolved contradiction remains on repository-visible facts.

**Limits & Surviving Gaps:**
1. Private RUL268/RUL273 source & final-audit blocker (`NOT_OBSERVED` — requires P1 4-item sanitized excerpt).
2. Exact RUL271 `exit 1` failing substage (`NOT_OBSERVED` — resolved by P1 static inspection and/or P3 model-free preflight).
3. Live host environment state (`NOT_OBSERVED` — cannot be probed under static-only authority).
