# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document; current explicit user authorization controls  
**Published Stage-B plan:** `planning/macos-stage-b-app-sandbox-feasibility-20260913@549314cae82f4559e37ba64d8a7299b7907444e6`  
**Stage-B implementation closeout:** `implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`

---

## 1. Current Preferred Orchestration

The preferred orchestration remains **Hierarchical Continuous Parallelism** with rolling-frontier scheduling, exclusive writer ownership, immutable candidate/milestone SHAs, durable Git-backed ledgers/receipts, controller-only integration, stale-base detection, adaptive concurrency, and bounded remediation/certification.

Superpowers routing remains trigger-based: approved design → `writing-plans`; isolated implementation → `using-git-worktrees`; independent work → `dispatching-parallel-agents`; behavior change → `test-driven-development`; unexpected failure → `systematic-debugging`; review feedback → review skills; completion claims → `verification-before-completion`.

Do not spend parallel-agent capacity on a prerequisite that is external to the repository. Current Stage-B work is blocked before execution by signing identity availability, so the rolling frontier is paused at that dependency.

---

## 2. Current Platform Architecture

The approved execution direction remains native Apple-Silicon macOS.

Governing design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

```text
Gate-0 scientific core
        |
        +-- macos_native_dev_cpu_v1
        |      Stage A; CERTIFIED PASS
        |
        +-- macos_app_sandbox_v1
        |      Stage B; BLOCKED on stable signing identity
        |
        +-- linux_bwrap_v1
               frozen dormant portability backend
```

Scientific invariants remain unchanged. Linux/bwrap remains frozen dormant.

---

## 3. Stage-A Certified PASS

Stage-A certified candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Certification closeout:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Disposition:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`

Stage-A evidence is unchanged by the Stage-B blocker. Gate-0 maturity remains `M3_SYNTHETIC_READY`.

---

## 4. Stage-B First Execution Result

Implementation branch:

`implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`

Implementation base:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Shared contract:

`033ef0370e1367d8736007712ff2a3814f09c9a8`

Latest substantive implementation candidate before documentation closeout:

`f571a0c5b69ee99eab214b902d7c38fed3ff6311`

Terminal disposition:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`

Exact blocker:

`BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY`

The host reported zero valid code-signing identities. The build/sign wrapper failed closed before a real signed `.app` or App-Sandboxed execution. No final Stage-B certification candidate was created and the three-certifier wave was correctly not dispatched.

The implementation itself is preserved and remotely durable. Static/local checks include SwiftPM `8 passed`, full Gate-0 suite `227 passed`, Python compilation, shell syntax, `pip check`, and `git diff --check` passing. These are not a substitute for actual sandbox-boundary evidence.

Detailed independent reconciliation:

`docs/audits/2026-09-13-post-stage-b-signing-blocker-reconciliation.md`

---

## 5. Current Stage-B Evidence Boundary

The following remain `NOT_OBSERVED` because no stable signing identity existed:

- signed app identity;
- App Sandbox enforcement;
- designated requirement;
- inherited sandbox behavior for Python / FFmpeg / ffprobe;
- filesystem allow/deny behavior;
- remote TCP denial;
- loopback TCP denial;
- DNS/UDP denial;
- proxy/provider-shaped denial;
- FFmpeg inside sandbox;
- same-signed-app repeatability;
- final Stage-B verifier;
- three-certifier closure.

Do not weaken or reinterpret the Stage-B PASS criteria to bypass this prerequisite.

---

## 6. Exact Next Dependency

Do not write another Stage-B implementation generation.

The next dependency is external to repository code:

`VALID_LOCAL_APPLE_DEVELOPMENT_SIGNING_IDENTITY`

A user-authorized Apple/Xcode account action must establish a valid local `Apple Development` identity. Repository authority alone does not authorize Apple-account sign-in, certificate creation/revocation, team membership changes, credential handling, or acquisition of signing assets.

Once the identity exists, verify:

```text
security find-identity -p codesigning -v
```

reports a valid `Apple Development` identity.

Then resume the existing Stage-B implementation rather than regenerate it.

---

## 7. Stage-B Continuation Sequence After Unblock

After stable signing identity availability is independently observed:

`signing prerequisite available`
→ `create continuation from Stage-B closeout a8e012a...`
→ `revalidate Stage-A/model/tool/preservation identities`
→ `build and sign deterministic Stage-B .app`
→ `inspect code signature, entitlements, designated requirement`
→ `run real App Sandbox filesystem/network/child/lifecycle synthetic probes`
→ `run same-signed-app repeatability`
→ `run Stage-B verifier and regressions`
→ `freeze one substantive certification candidate`
→ `three independent certifiers on that exact SHA`
→ `Stage-B terminal closeout`
→ `independent reconciliation`
→ `later protected/scored Gate-0 decision only if separately authorized`

No protected/scored work follows automatically from a future Stage-B PASS.

---

## 8. Preservation / Prohibited Scope

Preservation refs remain:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`;
- historical blocked Stage-A `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`.

Still prohibited without separate explicit authority: protected/archive media; held-out/scored Gate-0; Issue #17; Gate promotion; MPS/CUDA; provider/cloud inference; model download/change; Linux preservation mutation; Network Extension/system filtering; destructive cleanup; force push; hard reset; `git clean`; reflog destruction; Apple-account credential or certificate mutation performed solely from repository authority.

For exact SHAs and current state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
