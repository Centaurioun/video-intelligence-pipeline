# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@805e1e555185c3bde97e7a2cfe2b8efd31718465`  
**Approved native-macOS design:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Final Stage-A planning head:** `planning/native-macos-gate0-execution-20260913@78c6b5ab8533b7f7ede2194f1a6077c2984e064a`  
**Latest Stage-A implementation evidence:** `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-stage-a-blocked-reconciliation.md`  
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

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED`

Primary blocker:

`BLOCKED_NATIVE_PYTHON_3119`

Prepared real Gate-0 Goal / Issue #17:

`INACTIVE`

Stage B:

`NOT_STARTED`

No Gate promotion occurred. Stage-A BLOCKED is an environmental/runtime-plan result, not negative retrieval evidence.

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

`docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md`

Design branch/head:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Design blob:

`928bbe0895d78e7f9b64f7bad8c1e764be71c279`

Approval receipt:

`docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design-approval.md`

Approval receipt blob:

`ebc00b3fea6c5b44fef6d9de92fa575fccb8b1a8`

Key approved direction:

- native Apple-Silicon macOS is the primary platform;
- the scientific Gate-0 core remains unchanged;
- platform-specific execution is separated;
- Stage A is unsandboxed synthetic/non-protected CPU feasibility only;
- Stage B later tests a minimal App Sandbox boundary for scored/protected use;
- Linux/bwrap remains frozen dormant portability evidence;
- MPS is deferred until CPU feasibility succeeds;
- historical Linux evidence must never be relabeled as macOS evidence.

The design explicitly says Python 3.11.9 is preferred, not a scientific requirement; changing that interpreter decision requires a separate explicit design decision rather than ad hoc substitution.

---

## 4. Frozen SigLIP Acquisition

Frozen candidate:

`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

Primary weights:

`model.safetensors`

Measured SHA-256:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

Acquisition receipt:

`docs/model-acquisition/gate0/siglip-base-patch16-224/acquisition-receipt.md`

Receipt blob:

`61723f17a96227a886fe6b5bfe42f1be0c9bf279`

Artifact manifest:

`docs/model-acquisition/gate0/siglip-base-patch16-224/artifact-manifest.json`

Manifest blob:

`f801383f406fae7aa6a9b4916ad16df4bc245f8c`

Acquisition license disposition:

`LICENSE_AUDIT_CONDITIONAL`

Remote-code metadata disposition:

`REMOTE_CODE_NOT_REQUIRED`

Stage A rechecked all eight acquired repository assets against the frozen manifest and recorded matches. The model was not loaded, executed, repaired, or replaced.

---

## 5. Stage-A Execution Evidence

Implementation branch:

`implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`

Implementation branch is remotely durable at that exact SHA.

Run ID:

`run-20260913-macos-stage-a`

Terminal feasibility receipt:

`docs/gate0/macos-stage-a-feasibility-receipt.md`

Receipt blob:

`bd90306f92eda54d706847116cb6ec067e0bd69b`

Runtime receipt:

`docs/gate0/macos-stage-a-runtime-receipt.md`

Runtime receipt blob:

`149ed45e1e251dc4710855a33e525a5e2db8658c`

Verification audit:

`docs/audits/2026-09-13-macos-stage-a-verification.md`

Audit blob:

`38f700dc6c9d869be7846051d469ca433d76bff5`

Run ledger:

`docs/agent-runs/run-20260913-macos-stage-a/ledger.md`

Final ledger blob:

`880ca1c075bca7e61d2d05264fd0a3484c891ef4`

### Host/runtime observations

Measured host:

- macOS 26.6.2 / Darwin 25.6.0;
- native `arm64`.

Observed installed interpreter candidates:

- `/opt/homebrew/bin/python3` → Python 3.14.7 / arm64;
- `/usr/bin/python3` → Python 3.9.6 / arm64;
- already-present uv-managed `/Users/yusuf/.local/share/uv/python/cpython-3.11.15-macos-aarch64-none/bin/python3.11` was observed but rejected because the Stage-A plan required exactly Python 3.11.9.

Official CPython 3.11.9 universal2 installer:

- package SHA-256: `b6cfdee2571ca56ee895043ca1e7110fb78a878cee3eb0c21accb2de34d24b55`;
- signature/notarization: recorded as valid;
- user-home install: non-executable because it retained an absolute load reference to `/Library/Frameworks/Python.framework/Versions/3.11/Python`;
- system install: required unavailable root authorization.

Therefore:

`BLOCKED_NATIVE_PYTHON_3119`

No Stage-A venv, deterministic dependency lock, binary-wheel closure, `pip check`, real SigLIP load, harness smoke, clean-process repeatability, or final certification candidate was produced.

### FFmpeg/ffprobe

Native tools were established:

- FFmpeg 9.0.1: `/opt/homebrew/bin/ffmpeg`, arm64, SHA-256 `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`;
- FFprobe 9.0.1: `/opt/homebrew/bin/ffprobe`, arm64, SHA-256 `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`.

The integrated pure FFmpeg adapter recorded 8 focused tests passing under the historical synthetic environment. Independent review remains `PARKED / NEEDS_WORK` because executable architecture evidence and the native fixture's exact persisted/asserted PTS/time-base oracle/generation argv still need closure in a continuation.

### Historical regression

The Stage-A artifacts consistently record the existing Gate-0 synthetic suite as:

`187 passed`

This is synthetic regression evidence only.

### Verifier evidence conflict

The final run ledger states the two required platform-neutral `verify-gate0.py` commands exited 0, but the committed Stage-A verification audit says those commands were not run because the controller historical environment was unavailable.

Independent reconciliation therefore classifies that verifier-pass assertion as:

`CONTROLLER_RECORDED_WITH_DOCUMENTATION_CONFLICT`

Do not upgrade it to independently verified evidence until a future continuation reruns the commands and persists unambiguous fresh results.

---

## 6. Current Blockers and `NOT_OBSERVED`

Primary active blocker:

`BLOCKED_NATIVE_PYTHON_3119`

Still `NOT_OBSERVED` / not established:

- accepted native Stage-A Python runtime identity;
- exact dependency lock and wheel hashes/licenses;
- real SigLIP model/processor execution;
- observed processor/preprocessing digests from runtime;
- observed embedding dimension and finite-vector behavior;
- clean-process repeatability;
- Stage-A harness receipt pair;
- actual Stage-A resource measurements;
- native FFmpeg synthetic fixture's final exact PTS/time-base oracle execution evidence;
- OS-enforced macOS no-egress/App-Sandbox evidence;
- real/protected media behavior;
- scored Gate-0 retrieval outcome;
- Stage-B feasibility;
- archive-scale/production behavior.

`CERTIFIED_CANDIDATE_SHA = NOT_CREATED`.

---

## 7. Immediate Next Action

Do **not** resume Stage A yet.

Do **not** use sudo merely to satisfy the old Python 3.11.9 path.

Do **not** silently substitute Python 3.11.15, 3.14.7, or another interpreter.

Do **not** start Stage B.

The next task is a **narrow interpreter-resolution design/research spike only**.

It should determine the smallest defensible Stage-A interpreter decision by comparing:

1. preserving exact Python 3.11.9 through a non-root, attributable user-space managed CPython distribution;
2. revising Stage A to the already-present native uv-managed CPython 3.11.15 while preserving the Python 3.11 minor series;
3. another native version only if primary compatibility evidence shows the first two are unsuitable.

The decision must evaluate provenance, licensing, native arm64 identity, compatibility of the bounded Stage-A dependency set, binary-wheel closure expectations, reproducibility/locking, and whether any option changes scientific/evidence semantics.

This next spike is research/design only. No installation, package mutation, model load, Stage-A continuation, Stage B, protected-media access, Issue #17 activation, or Gate promotion should occur until the user explicitly approves the resulting interpreter decision.

---

## 8. Current Authorization Boundary

The completed Stage-A execution authorization has terminated in `BLOCKED` state.

Current repository state does not itself authorize a new interpreter acquisition path, a Python-version relaxation, package/runtime installation, model execution, protected-media access, Stage-B execution, scored Gate-0 execution, Issue #17 activation, Gate promotion, MPS, provider/cloud inference, destructive cleanup, or preservation mutation.

A subsequent user-approved interpreter decision may authorize a narrowly scoped Stage-A continuation.

---

## 9. Fresh-Session Rule

A fresh repo-capable agent should read, in order:

1. `AGENTS.md`;
2. `docs/INDEX.md`;
3. `docs/project/00_PROJECT_CHARTER.md`;
4. this file;
5. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
6. `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
7. `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` from the approved design branch;
8. the Stage-A approval, original plan, and audit amendment from `planning/native-macos-gate0-execution-20260913`;
9. `docs/audits/2026-09-13-post-stage-a-blocked-reconciliation.md`;
10. the Stage-A receipts/audit/ledger on `implementation/macos-stage-a-20260913`;
11. frozen acquisition receipt/manifest and preservation manifests when relevant.

Verify mutable/current claims against GitHub before acting.

ChatGPT Project-uploaded files remain bootstrap/orientation copies only.
