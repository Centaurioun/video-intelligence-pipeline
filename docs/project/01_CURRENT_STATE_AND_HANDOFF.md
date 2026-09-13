# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@098df7c5def6bece3f7a2dca9fb2af1176d99d2a`  
**Approved native-macOS design:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Stage-A certification branch:** `certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`  
**Stage-B implementation plan:** `planning/macos-stage-b-app-sandbox-feasibility-20260913@549314cae82f4559e37ba64d8a7299b7907444e6`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-stage-a-certification-pass-reconciliation.md`  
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

Stage-A independent disposition:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`

Certified substantive candidate:

`CERTIFIED_CANDIDATE_SHA = 8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Certification closeout:

`CLOSEOUT_HEAD_SHA = 95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

`REMOTE_DURABILITY = PASS`

Stage B:

`NOT_STARTED`

Prepared real Gate-0 Goal / Issue #17:

`INACTIVE`

No Gate promotion has occurred. Stage-A PASS is an execution-platform feasibility milestone, not a Gate-0 retrieval-quality outcome.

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

Historical first Stage-A blocked attempt:

`implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`

Its historical disposition remains:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED / BLOCKED_NATIVE_PYTHON_3119`

The later certified continuation does not rewrite that event.

---

## 3. Stage-A Certified Runtime / Scientific Evidence

Exact certified candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Certification branch / closeout:

`certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Certification disposition:

`STAGE_A_POST_REMEDIATION_CERTIFICATION_PASS`

Verified certification artifact blobs:

- closure audit: `71312110a3753817113811c631a33ba3fbfbbc62`;
- certification receipt: `dedb89b9c4437331174b4f54f418a90255884bd0`;
- authority/safety certifier: `dcd979658302ede9e3725ce4d59cd8c9d2abc259` — `PASS`;
- interfaces/science/TDD certifier: `e6884a3ba40855561ad79033a5bdcade04407062` — `PASS`;
- runtime/evidence certifier: `4b1f6f05e2f412238e9a4146b053e90892faf8a5` — `PASS`.

All three certifiers reviewed exactly `8bbb1288...`. GitHub comparison from `8bbb1288...` through the certification closeout shows only certification/audit/receipt/ledger documentation after the substantive candidate; no production code follows it in the accepted certification lineage.

Certified Stage-A evidence includes:

- CPython `3.14.7`, native `arm64`, Homebrew `python@3.14` lineage;
- interpreter SHA-256 `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`;
- complete 41-distribution binary-only hash-pinned lock digest `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`;
- clean `pip check`;
- frozen local SigLIP `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`;
- local/offline CPU-only Transformers `5.17.0` execution using `.pooler_output`;
- finite non-zero 768-dimensional image/text representations and clean-process repeatability;
- native FFmpeg/ffprobe `9.0.1` arm64 identity;
- source-native time base `1/1000`, PTS `[0, 200, 400, 600]`, with no nominal-FPS frame inference;
- exact-candidate continuation tests `188 passed`;
- preserved historical Gate-0 regression `202 passed`;
- both required platform-neutral verifier commands exited `0`;
- resource evidence including `hw.memsize`, `vm_stat`, `vm.swapusage`, process/child `ru_maxrss`; simultaneous combined peak remains `NOT_OBSERVED`.

No protected/archive media, held-out/scored Gate-0, provider/cloud inference, MPS/CUDA, model mutation/download, Issue #17 activation, Gate promotion, or preservation mutation occurred.

---

## 4. Stage-B Governing Boundary and Published Plan

Governing design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Design file:

`docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md`

Published implementation plan:

`planning/macos-stage-b-app-sandbox-feasibility-20260913@549314cae82f4559e37ba64d8a7299b7907444e6`

Plan path:

`docs/superpowers/plans/2026-09-13-native-macos-gate0-stage-b-app-sandbox-feasibility.md`

Plan blob:

`97189b7322edd4de03ea5a61adad50e330460691`

Stage-B profile:

`macos_app_sandbox_v1`

Stage B is feasibility only. Its objective is a minimal signed App-Sandboxed macOS runner/helper that launches the existing frozen Stage-A Python/PyTorch/Transformers/SigLIP/FFmpeg child stack under inherited sandbox constraints, with synthetic/non-protected inputs only.

The chosen plan uses a Foundation-only SwiftPM executable staged in a deterministic minimal `.app` bundle, real App Sandbox entitlements and local signing, `Foundation.Process` for inherited children, a versioned macOS-specific receipt, narrow feasibility-only external-path entitlements, active filesystem/network denial sentinels, explicit child lifecycle control, repeatability, review, and three-lane certification.

Stage-B implementation must not silently reinterpret Linux/bwrap attestations as macOS evidence or populate fake Linux fields.

Stage-B implementation lineage must not assume canonical `main` contains Stage-A native production code. The implementation base is:

`certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

with scientific/runtime dependency anchored at certified candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`.

---

## 5. Immediate Next Action

Execute the published Stage-B plan on a new implementation branch created from the certification closeout lineage, using the explicit current user authorization and the plan's rolling-frontier/TDD/review/certification protocol.

The packet must remain synthetic/non-protected and prove or disprove, without silently weakening the contract:

- actual App Sandbox identity and signing/entitlement identity;
- inherited sandbox behavior for Python and FFmpeg/ffprobe children;
- frozen Stage-A runtime/model/tool identity preservation;
- local CPU-only SigLIP smoke inside the boundary;
- deterministic sanitized child environment;
- declared read-only source/model/runtime access and writable output access;
- denial of unauthorized filesystem access;
- active denial evidence for remote TCP, loopback TCP, DNS/UDP, proxy-shaped and provider-shaped attempts using harmless sentinel traffic only;
- zero successful application payload transmission for denied probes;
- deterministic bounded child lifecycle;
- repeatability, receipts, verifier evidence, review and certification.

If native App Sandbox cannot preserve these properties without disproportionate or unapproved mechanisms, Stage B must return `NEEDS_WORK` or `BLOCKED`. Do not fall back to `sandbox-exec`, VM/container, Network Extension, system-wide packet filtering, provider/cloud calls, or protected media.

---

## 6. Current Authorization Boundary

The user has explicitly authorized bounded Stage-B **synthetic feasibility implementation/execution** under the published plan, including local build/signing, App Sandbox entitlements, frozen Stage-A runtime/model/tool invocation, harmless active network-denial sentinels, filesystem allow/deny probes, receipts/audits, and normal non-force pushes.

Still prohibited:

- protected/archive media;
- held-out/scored Gate-0;
- Issue #17 activation;
- Gate promotion;
- MPS/CUDA;
- provider/cloud inference;
- model download/change;
- Stage-C/production work;
- Linux preservation mutation;
- Network Extension/system filtering;
- destructive cleanup;
- force push, hard reset, `git clean`, reflog destruction.

---

## 7. Important `NOT_OBSERVED` Facts

Still `NOT_OBSERVED` / not established:

- Stage-B App Sandbox feasibility result;
- OS-enforced macOS denial behavior for the real Python/PyTorch/FFmpeg child stack;
- stable Stage-B signing identity on the execution host until discovered;
- whether exact frozen external runtime/model/tool paths are usable under the minimal declared App Sandbox filesystem policy;
- true simultaneous combined Stage-A memory peak;
- protected/archive-media behavior;
- scored Gate-0 retrieval outcome;
- Issue #17 execution;
- archive-scale/production behavior.

---

## 8. Fresh-Session Rule

Read, in order:

1. `AGENTS.md`;
2. `docs/INDEX.md`;
3. `docs/project/00_PROJECT_CHARTER.md`;
4. this file;
5. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
6. `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
7. approved native-macOS design;
8. `docs/audits/2026-09-13-post-stage-a-certification-pass-reconciliation.md`;
9. Stage-A certification closure at `certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`;
10. Stage-B implementation plan at `planning/macos-stage-b-app-sandbox-feasibility-20260913@549314cae82f4559e37ba64d8a7299b7907444e6`;
11. preservation/acquisition evidence when relevant.

Verify mutable/current claims against GitHub before acting.
