# Native Apple-Silicon macOS Gate-0 Execution Design

**Date:** 2026-09-13  
**Status:** DESIGN SPEC FOR USER REVIEW  
**Design branch:** `design/native-macos-gate0-execution-20260913`  
**Frozen pre-pivot canonical base:** `805e1e555185c3bde97e7a2cfe2b8efd31718465`  
**Frozen planning/acquisition evidence:** `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`  
**User-approved architectural direction:** native Apple Silicon macOS is the current primary platform; the scientific Gate-0 core is preserved; platform-specific execution is separated; unsandboxed synthetic CPU feasibility comes first; scored/protected use requires later validation of a minimal App Sandbox boundary; Linux/bwrap remains frozen dormant portability work.

## 1. Purpose

This design defines how Gate-0 should transition from a Linux-specific execution implementation to a native Apple-Silicon macOS architecture without rewriting the scientific retrieval experiment or discarding the preserved Linux work.

The transition is deliberately staged. First, prove that the real local model/runtime/video stack works natively on macOS with synthetic/non-protected inputs. Only after that succeeds should the project validate a minimal macOS App Sandbox execution boundary for scored/protected Gate-0 processing.

This document is architectural design only. It does not authorize implementation, package installation, model execution, protected-media access, Issue #17 activation, or a scored Gate-0 run.

## 2. Authority and preserved state

The current scientific authority remains the frozen Gate-0 experiment and implementation specifications at the pre-pivot anchors. The Linux/bwrap line and the pre-pivot macOS recovery baseline have already been preserved separately and must remain untouched unless explicitly authorized.

Preservation sets:

- Linux dormant line: `archive/linux-bwrap-pre-macos-pivot-20260913`
- macOS pre-pivot baseline: `archive/macos-native-pivot-base-20260913`

Independent transition research exists on:

- `research/macos-native-transition-codex-20260913`
- `research/macos-native-transition-chatgpt-20260913`

The research converged on native macOS feasibility in principle, CPU-first validation, preservation of the scientific core, and retention of the Linux/bwrap implementation as historical/portability evidence. The main design difference was when to require App Sandbox; this design resolves that by separating runtime feasibility from scored/protected execution-boundary feasibility.

## 3. Non-negotiable scientific invariants

The macOS transition must preserve the scientific and evidence semantics of Gate-0:

- one local/offline semantic visual-retrieval arm and the declared metadata baseline;
- immutable source media and explicit policy authorization;
- source occurrence/revision/content provenance and artifact digests;
- source-native PTS/timebase evidence and no VFR frame identity from `seconds × nominal FPS`;
- frozen model/weights/processor/preprocessing/runtime/config identity before held-out scoring;
- deterministic ranking/tie behavior and repeatability checks;
- the frozen query/label/blinding rules and declared diagnostic thresholds;
- explicit failure, coverage, retry, invalidation, retention, and `NOT_OBSERVED` semantics;
- no cloud/provider fallback;
- unauthorized processing/egress invalidates the run;
- historical Linux evidence is never silently relabeled as macOS evidence.

Linux-specific mechanisms are not themselves scientific invariants.

## 4. Target architecture

The target architecture is one scientific Gate-0 core with platform-specific execution profiles/backends.

```text
                     Gate-0 Scientific Core
                              |
                    Execution Boundary API
                    /          |          \
                   /           |           \
     macos_native_dev   macos_app_sandbox_v1   linux_bwrap_v1
       STAGE-A ONLY       SCORED CANDIDATE       FROZEN DORMANT
   synthetic/non-protected   after Stage B       portability
```

`macos_native_dev` is a temporary feasibility profile, not a scored/protected Gate-0 authority. The intended current-product backend after successful Stage-B validation is `macos_app_sandbox_v1`. `linux_bwrap_v1` remains frozen dormant portability work.

The exact implementation shape of the execution-boundary API is deferred to the implementation plan, but the design must separate:

1. platform-neutral execution requirements;
2. backend identity and backend-specific attestation;
3. scientific pipeline behavior;
4. historical artifact compatibility.

The macOS path must not populate fake bwrap fields, pretend to have Linux namespace evidence, or overwrite historical Linux schemas in place.

## 5. Two-stage macOS feasibility sequence

### Stage A — Native synthetic CPU runtime feasibility

Purpose: answer only whether the real Gate-0 runtime stack can operate directly on the Apple-Silicon Mac without Linux, VM, container, or protected media.

This stage may use an ordinary native CLI/process boundary because it is not yet a scored/protected Gate-0 run.

The bounded feasibility work should establish, with synthetic/non-protected inputs:

- a clean native ARM64 Python dependency closure;
- exact runtime/package/tool identities and hashes where required;
- local-only loading of the frozen SigLIP bundle;
- CPU-only SigLIP model load and processor/tokenizer execution;
- finite non-zero image/text embeddings with the expected shared representation dimension;
- deterministic preprocessing and clean-process repeatability;
- native FFmpeg/ffprobe availability, identity, and PTS/VFR fixture parity;
- source/model non-mutation checks;
- actual peak memory, memory pressure/compression/swap, throughput, and timing observations;
- no cloud/provider fallback and no implicit model download.

Stage A is feasibility evidence only. It cannot be promoted into a scored/protected Gate-0 execution authority.

### Stage B — Minimal macOS App Sandbox boundary feasibility

Stage B begins only if Stage A succeeds and the user separately authorizes the security-boundary feasibility work.

Purpose: determine whether the current strong deny-by-default process/child network semantics can be preserved natively on macOS without a VM or system-level filtering stack.

The intended boundary is a minimal signed App-Sandboxed runner/helper, not a full GUI application. It should launch the existing Python/FFmpeg worker stack as inherited child processes.

The spike must demonstrate, using synthetic/non-protected assets first:

- Python/PyTorch/Transformers/native-library loading under the inherited sandbox;
- FFmpeg/ffprobe child execution;
- read-only source/model access and writable declared output access;
- deterministic/sanitized child environment construction;
- no outgoing/incoming network entitlements;
- active denial behavior for remote TCP, loopback/same-machine TCP, DNS/UDP, proxy/provider-shaped attempts, with observed OS-boundary evidence;
- code-signing/entitlement identity and reproducible attestation;
- child lifecycle/parent-death behavior sufficient for the Gate contract;
- no successful or silent network fallback;
- compatibility with controlled model/cache paths and security-scoped access where needed.

If App Sandbox cannot satisfy these properties without disproportionate complexity, the project must stop and return to architecture review. It must not silently weaken the security contract.

## 6. Native execution profiles

### 6.1 CPU-first reference profile

The first native profile is CPU-only.

Reasons:

- it minimizes simultaneous migration variables;
- it avoids MPS operator/fallback uncertainty during the first native validation;
- it provides the cleanest reference for deterministic comparison;
- it preserves direct access to the Mac without a guest OS.

CPU-first is a certification/reference decision, not a permanent performance commitment.

### 6.2 MPS-second profile

MPS is a separate, later-frozen configuration after CPU feasibility succeeds.

MPS must have:

- explicit device identity;
- no silent CPU fallback;
- device-transfer/fallback accounting;
- repeatability and ranking-parity evidence;
- peak unified-memory and thermal observations;
- its own runtime/config digest.

MPS must never be treated as a drop-in equivalent merely because the same model loads.

## 7. Runtime identity and Python

The literal Linux path `/usr/bin/python3.11` is retired from generic requirements.

The platform-neutral requirement is an attributable, frozen interpreter/runtime identity with version and digest/provenance sufficient for repeatability and audit.

For the first native feasibility work, retaining Python 3.11.9 is preferred if it can be resolved cleanly on Apple Silicon. This reduces the number of simultaneous variables during the OS transition. Python 3.11.9 is not a scientific requirement; if it causes unnecessary native dependency friction, changing Python version becomes a separate explicit design decision rather than an ad hoc fix.

## 8. SigLIP and model asset policy

The frozen candidate remains:

`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

Primary weights:

`model.safetensors`

SHA-256:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

The model remains a replaceable Gate-0 semantic-arm candidate, not a permanent product dependency.

Native loading must use the frozen local asset path/bundle and controlled cache behavior. `HF_HUB_OFFLINE=1`, `local_files_only=True`, no remote code, and credential/proxy stripping are defense-in-depth controls; they are not substitutes for the Stage-B OS-level execution boundary.

## 9. Memory and concurrency policy

The target Mac has 24 GB unified memory shared by macOS, Python, PyTorch, CPU tensors, MPS allocations, FFmpeg decode buffers, frame/image conversions, caches, embeddings, compression/swap, and other applications.

No fixed safe concurrency is assumed.

The first native implementation must begin with one bounded decoder/model worker path and small queues/batches. Concurrency may increase only after measured memory pressure, peak RSS/device allocation, swap/compression, throughput, and thermal behavior justify it.

No Linux VM is part of the current deployment design because it would consume the same finite memory pool while reducing direct access to native Apple-Silicon acceleration.

## 10. Execution-boundary data model

The current Linux-shaped sandbox/attestation schema must not be reinterpreted as a generic schema.

A future versioned design should separate:

- `backend_id` / platform profile identity;
- common execution invariants;
- runtime/tool/config digests;
- filesystem access policy/evidence;
- environment policy/evidence;
- network policy/evidence;
- active sentinel outcomes;
- backend-specific attestation details;
- equivalence/non-equivalence state.

Historical Linux v1 artifacts must remain validatable under their original schema and semantics.

macOS artifacts must not claim Linux fields such as `bwrap_*`, `net_unshared`, Linux mount digests, or Linux loader paths.

## 11. Migration scope

Low-change / preserve semantics:

- identity and canonical serialization;
- inventory, policy, retention, invalidation;
- temporal sampling and PTS logic;
- metadata baseline;
- ranking/evaluation;
- artifact ownership/topology;
- repeatability principle;
- SigLIP acquisition identity.

Medium-change:

- real SigLIP runtime/embedding adapter;
- FFmpeg/ffprobe tool resolution and provenance;
- device/cache/thread/runtime profile identity.

High-change:

- launcher/execution boundary;
- preflight and attestation;
- config and config schema;
- run-manifest execution-boundary schema;
- semantic validator closure;
- network/security verifier logic;
- platform-specific fixtures/tests;
- later versioned authority documentation.

## 12. Linux preservation policy

The preserved Linux/bwrap implementation remains dormant future portability work and a useful parity oracle.

Preserve:

- `scripts/gate0-run.sh` Linux launcher behavior;
- Linux bwrap argv/mount policy and digests;
- Linux launcher-attestation logic;
- child-network sentinel behavior;
- Linux-specific tests/fixtures;
- Issue 12–14 certification history;
- implementation receipt and historical remediation records;
- Linux-specific runtime/config evidence;
- frozen preservation branches/tags/manifests.

Do not delete, rewrite, rebase, force-move, merge new macOS development into, or repurpose the preservation sets without explicit user authorization.

## 13. Security posture

For the current project, proportional security means:

- no Linux VM or separate Linux host in the current path;
- no Network Extension/system-wide packet-filter architecture unless App Sandbox fails and the user explicitly chooses a stronger mechanism;
- no full native GUI application for Gate-0;
- library offline flags and secret/provider scans remain defense in depth;
- scored/protected Gate-0 must retain an enforceable process-and-child boundary unless the user explicitly approves a future versioned relaxation of the security specification;
- security evidence must distinguish static/synthetic checks from measured OS-boundary behavior.

## 14. Rejected/deferred alternatives

Rejected for the current path:

- Linux VM as routine execution environment;
- x86 emulation;
- separate Linux hardware merely to preserve bwrap;
- MPS-first certification;
- deprecated `sandbox-exec` as the macOS foundation;
- full GUI application as a prerequisite for Gate-0;
- Network Extension/system filtering before App Sandbox feasibility is known;
- protected/scored Gate-0 directly through an ordinary unsandboxed CLI under the current strong security semantics.

Deferred:

- Linux deployment, unless explicitly reactivated by the user;
- MPS optimization until CPU feasibility is established;
- broader Gate-1 representation/model comparisons;
- production UI, archive scaling, editing/render/QC work.

## 15. Design acceptance gates before implementation planning

This written design is ready for implementation planning only after the user reviews and approves it.

After approval, `writing-plans` should produce an executable plan with at least two separately authorized work packets:

1. **Stage-A native synthetic CPU feasibility implementation** — no protected media, no scored Gate-0, no App Sandbox requirement yet.
2. **Stage-B minimal App Sandbox execution-boundary feasibility** — only after Stage A passes and only under separate user authorization.

A later scored/protected Gate-0 activation remains a separate gate after both feasibility stages produce acceptable evidence and the versioned native execution contract is independently reconciled.

## 16. Success criteria for the design

The design is successful if it achieves all of the following:

- native Apple-Silicon macOS is the current primary deployment target;
- no VM/container/separate Linux machine is required for the current path;
- the scientific Gate-0 core and temporal/evidence semantics remain unchanged;
- Linux/bwrap is preserved without contaminating the active macOS data model;
- CPU provides the first native reference configuration;
- MPS remains a separately measured second profile;
- unsandboxed native CLI is limited to synthetic/non-protected runtime feasibility;
- scored/protected execution does not silently weaken current no-egress semantics;
- the high-risk App Sandbox + Python/PyTorch/FFmpeg integration is tested before it is elevated to authority;
- historical Linux artifacts remain independently validatable;
- implementation cannot begin until this written design is explicitly reviewed and approved.
