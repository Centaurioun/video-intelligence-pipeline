# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical main before this reconciliation:** `35992559047f019da63e31a4e85a13e5c7b0358d`  
**Latest independent reconciliation:** `docs/audits/2026-09-13-post-stage-a-pass-reconciliation.md`  
**Technical authority:** explicit current user authorization and verified governing repository evidence override this summary.

---

## 1. Current State

Gate-0 synthetic implementation:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

Gate-0 maturity:

`M3_SYNTHETIC_READY`

Current primary platform direction:

`NATIVE_APPLE_SILICON_MACOS`

Approved staged execution architecture:

`STAGE_A_NATIVE_UNSANDBOXED_SYNTHETIC_CPU -> STAGE_B_MINIMAL_APP_SANDBOX_FEASIBILITY -> LATER_SCORED_PROTECTED_ACTIVATION`

Linux/bwrap status:

`FROZEN_DORMANT_BACKEND`

Latest Stage-A terminal disposition:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`

Stage-A canonical integration:

`PENDING_CONTROLLED_INTEGRATION`

Stage B:

`NOT_STARTED`

Prepared real Gate-0 Goal / Issue #17:

`INACTIVE`

No Gate promotion occurred. Stage-A PASS establishes native synthetic/non-protected CPU runtime feasibility only; it is not retrieval-quality evidence and does not change Gate-0 maturity beyond `M3_SYNTHETIC_READY`.

---

## 2. Preserved Authority

Frozen canonical pre-pivot anchor:

`805e1e555185c3bde97e7a2cfe2b8efd31718465`

Frozen planning/acquisition anchor:

`fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`

Linux/bwrap dormant preservation:

`archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`

Native-macOS pre-pivot recovery baseline:

`archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`

These preservation lines remain governance-frozen and must not be rewritten, rebased, force-moved, repurposed, or merged into without explicit authorization.

---

## 3. Approved Native-macOS Design

Approved design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Design blob:

`928bbe0895d78e7f9b64f7bad8c1e764be71c279`

Current Stage-A planning authority:

`planning/native-macos-gate0-execution-20260913@046b835b1ec538047433fc6cd6d93fe0c4105f95`

Key approved direction:

- native Apple-Silicon macOS is the primary platform;
- the scientific Gate-0 core remains unchanged;
- platform-specific execution is separated;
- Stage A is unsandboxed synthetic/non-protected CPU feasibility only;
- Stage B later tests a minimal App Sandbox boundary for scored/protected use;
- Linux/bwrap remains frozen dormant portability evidence;
- MPS remains separate/deferred;
- historical Linux evidence must never be relabeled as macOS evidence.

The original Python 3.11.9 preference was explicitly non-scientific. Stage-A continuation authority revised the reference runtime to an exact frozen native CPython 3.14.7 stack after direct compatibility evidence.

---

## 4. Frozen SigLIP Acquisition

Frozen candidate:

`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

Primary weights:

`model.safetensors`

Measured SHA-256:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

Acquisition receipt blob:

`61723f17a96227a886fe6b5bfe42f1be0c9bf279`

Artifact-manifest blob:

`f801383f406fae7aa6a9b4916ad16df4bc245f8c`

Acquisition license disposition:

`LICENSE_AUDIT_CONDITIONAL`

Remote-code metadata disposition:

`REMOTE_CODE_NOT_REQUIRED`

Stage-A continuation reverified the frozen local bundle and loaded the exact local candidate CPU-only; no model download, repair, or replacement occurred.

---

## 5. Stage-A Evidence

Historical first Stage-A attempt remains preserved:

`implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`

Historical disposition:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED / BLOCKED_NATIVE_PYTHON_3119`

Python 3.14 diagnostic:

`diagnostic/python314-compat-spike-20260913@fe01c783bd21e66153e224724b57ef046e7cdfd5`

Successful continuation branch:

`implementation/macos-stage-a-py314-continuation-20260913@62ef071584dc65d08b6b54fe12a249689acae77d`

Run ID:

`run-20260913-macos-stage-a-py314-continuation`

Certified substantive candidate:

`CERTIFIED_CANDIDATE_SHA = ddc60fd146a6a7230f408d5d79ba209dcd21076f`

Closeout/bookkeeping head:

`CLOSEOUT_HEAD_SHA = 62ef071584dc65d08b6b54fe12a249689acae77d`

Remote durability:

`VERIFIED`

### 5.1 Runtime

Reference runtime recorded by the continuation:

- requested entrypoint `/opt/homebrew/bin/python3`;
- resolved CPython `3.14.7`, native `arm64`, `macosx-26.0-arm64`;
- resolved executable SHA-256 `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`;
- Homebrew formula `python@3.14 3.14.7`;
- complete 41-distribution binary dependency lock digest `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`;
- `protobuf==7.36.1` explicitly frozen;
- runtime receipt reports `pip check` clean and no source build.

### 5.2 SigLIP

Frozen local SigLIP loaded CPU-only with `transformers==5.17.0`.

The adapter uses `.pooler_output` for the resolved Transformers feature API.

Observed dimensions:

- image: `768`;
- text: `768`.

Authoritative vector digests:

- image: `ebc1b4bcd02b11a163de4d27febfd5f3d031eea39cbb6f9f40ccac694e1dd6ae`;
- text: `d7f2f70b6c6b4121c70eb2fe1e5b9cf9a13eacaeec92549f18e648114a10717e`.

Two clean-process receipts were recorded as equal.

### 5.3 FFmpeg / temporal evidence

Native FFmpeg/ffprobe 9.0.1 were measured as arm64 with exact executable digests.

Final synthetic PTS oracle:

- stream index `0`;
- time base `1/1000`;
- PTS `[0, 200, 400, 600]`.

Source-native PTS/timebase semantics remain authoritative; no `seconds × nominal FPS` frame inference was introduced.

### 5.4 Resource evidence

Recorded methods include:

- wall duration via `time.perf_counter()`;
- Python/child `ru_maxrss`;
- `sysctl hw.memsize`;
- `vm_stat` before/after;
- `vm.swapusage` before/after.

Simultaneous combined peak remains:

`NOT_OBSERVED`.

### 5.5 Verification/certification evidence

Committed Stage-A verification audit records:

- continuation focused suite: `188 passed`;
- historical Gate-0 baseline suite: `202 passed`;
- both required platform-neutral verifier commands exited `0`;
- `git diff --check`: PASS;
- tracked-secret scan: PASS;
- authority/safety certifier: PASS;
- interfaces/science certifier: PASS with non-blocking coverage comments;
- runtime/evidence certifier: PASS after bounded remediation.

The independent reconciliation verified the remote branch, receipts, audit, ledger, candidate/closeout identities, and internal consistency. It did not rerun those local commands; command outputs remain controller-measured evidence persisted in repository artifacts.

---

## 6. Current Blockers / `NOT_OBSERVED`

Stage-A runtime feasibility has no remaining terminal blocker.

Still `NOT_OBSERVED` or not established:

- canonical integration of Stage-A implementation into current `main`;
- macOS App Sandbox execution-boundary feasibility;
- OS-enforced native macOS no-egress evidence;
- protected/archive media behavior;
- MPS equivalence/performance;
- held-out/scored Gate-0 retrieval outcome;
- Issue #17 activation;
- Gate promotion;
- archive-scale/production behavior;
- simultaneous combined whole-pipeline peak memory.

---

## 7. Canonical Integration State

Current remote canonical main before this reconciliation:

`35992559047f019da63e31a4e85a13e5c7b0358d`

The successful Stage-A continuation line diverges from current main at the older common ancestor `805e1e555185c3bde97e7a2cfe2b8efd31718465` because canonical main independently received the earlier blocked-run reconciliation.

Therefore do **not** force-move main or simply replace one lineage with the other.

The next implementation-side task must create a controlled integration branch/worktree from current canonical main, integrate only the accepted Stage-A design/planning/runtime/code/test/evidence changes, preserve current canonical reconciliation history, rerun required regressions on the integrated candidate, and advance main only through the repository's normal non-force integration path after review/certification.

The user-reported local `main@805e1e5...` requires local verification before synchronization. GitHub remote history shows `805e1e5...` is an ancestor of `3599255...`; no reset/force action is authorized by this handoff.

---

## 8. Immediate Next Action

**Do not start Stage B execution yet.**

Immediate next task:

`STAGE_A_CANONICAL_INTEGRATION_AND_POST_INTEGRATION_VERIFICATION`

After Stage-A is integrated and independently reconciled on current canonical main:

1. write/audit the detailed Stage-B minimal App Sandbox feasibility plan from the actual integrated Python/FFmpeg/SigLIP runtime identities;
2. obtain explicit current authorization for Stage-B execution;
3. execute Stage B on synthetic/non-protected assets only;
4. only after Stage-B evidence is acceptable may scored/protected Gate-0 activation be reconsidered.

Issue #17 remains inactive.

---

## 9. Current Authorization Boundary

Stage-A execution has terminated in PASS state.

The repository state does not by itself authorize:

- Stage-B App Sandbox implementation/execution;
- protected/archive media access;
- held-out/scored Gate-0 execution;
- Issue #17 activation;
- Gate promotion;
- MPS execution;
- provider/cloud inference;
- model/revision replacement;
- Linux preservation mutation;
- destructive cleanup or force operations.

A controlled Stage-A canonical integration/reconciliation is the next repository-maintenance action. Stage-B execution requires explicit current authorization after its detailed feasibility plan is available.

---

## 10. Fresh-Session Rule

A fresh repo-capable agent should read, in order:

1. `AGENTS.md`;
2. `docs/INDEX.md`;
3. `docs/project/00_PROJECT_CHARTER.md`;
4. this file;
5. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
6. `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
7. approved native-macOS design on `design/native-macos-gate0-execution-20260913`;
8. current Stage-A planning authority on `planning/native-macos-gate0-execution-20260913`;
9. `docs/audits/2026-09-13-post-stage-a-pass-reconciliation.md`;
10. Stage-A continuation receipt/audit/ledger on `implementation/macos-stage-a-py314-continuation-20260913`;
11. frozen acquisition and preservation manifests when relevant.

Verify mutable/current claims against GitHub before acting.

ChatGPT Project-uploaded files remain bootstrap/orientation copies only.