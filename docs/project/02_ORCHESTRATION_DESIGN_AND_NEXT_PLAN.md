# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document; current explicit user authorization controls  
**Published Stage-B plan:** `planning/macos-stage-b-app-sandbox-feasibility-20260913@549314cae82f4559e37ba64d8a7299b7907444e6`  
**Stage-B implementation closeout:** `implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`  
**Signing diagnostic:** `diagnostic/stage-b-signing-identity-root-cause-20260913@68c0683ac127ec5bf87cf2c1e1bb73612f803855`

---

## 1. Current Preferred Orchestration

The preferred orchestration remains **Hierarchical Continuous Parallelism** with rolling-frontier scheduling, exclusive writer ownership, immutable candidate/milestone SHAs, durable Git-backed ledgers/receipts, controller-only integration, stale-base detection, adaptive concurrency, and bounded remediation/certification.

Superpowers routing remains trigger-based: approved design → `writing-plans`; isolated implementation → `using-git-worktrees`; independent work → `dispatching-parallel-agents`; behavior change → `test-driven-development`; unexpected failure → `systematic-debugging`; review feedback → review skills; completion claims → `verification-before-completion`.

The previous Stage-B rolling frontier stopped on an external signing prerequisite. That prerequisite is now independently reconciled as cleared, so the next useful dependency-safe action is a **new signed continuation** from the preserved Stage-B closeout. Do not regenerate the implementation.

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
        |      Stage B; first run BLOCKED; signing prerequisite now CLEARED;
        |      signed continuation READY FOR EXPLICIT USER DISPATCH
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

Stage-A evidence is unchanged by the Stage-B signing history. Gate-0 maturity remains `M3_SYNTHETIC_READY`.

---

## 4. Stage-B Preserved Implementation and Historical Result

Implementation branch:

`implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`

Implementation base:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Shared contract:

`033ef0370e1367d8736007712ff2a3814f09c9a8`

Latest substantive implementation candidate before documentation closeout:

`f571a0c5b69ee99eab214b902d7c38fed3ff6311`

Historical terminal disposition:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`

Historical blocker:

`BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY`

The implementation remains remotely durable and reusable. Static/local checks recorded by that run include SwiftPM `8 passed`, Gate-0 full suite `227 passed`, Python compilation, shell syntax, `pip check`, and `git diff --check` passing. None of these substitute for signed App Sandbox boundary evidence.

No Stage-B `CERTIFIED_CANDIDATE_SHA` exists yet.

---

## 5. Signing Prerequisite Cleared

A later diagnostic is durable at:

`diagnostic/stage-b-signing-identity-root-cause-20260913@68c0683ac127ec5bf87cf2c1e1bb73612f803855`

Report:

`docs/diagnostics/2026-09-13-stage-b-signing-identity-root-cause.md`

blob:

`bb894360fd4a944ae3c7502c634672c3d145aa63`

The diagnostic establishes:

`SIGNING_IDENTITY_USABLE`

Exact observed identity evidence includes:

- Apple Development identity SHA-1 `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`;
- certificate SHA-256 `94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`;
- team identifier `VF4LJB772J`;
- matching signing-capable private-key evidence in the login keychain;
- valid `codeSign` certificate verification;
- entitlement-free signing probe exit `0`;
- strict codesign verification exit `0` and valid designated requirement.

The earlier `errSecInternalComponent` condition disappeared after a user-controlled Xcode trust-state correction. No certificate/private-key export, ACL mutation, partition-list mutation, password capture, or Stage-B production-code change occurred in the diagnostic.

Current prerequisite state:

`STAGE_B_STABLE_SIGNING_PREREQUISITE = CLEARED`

This does not convert the historical Stage-B BLOCKED run into PASS and does not establish real App Sandbox behavior.

Detailed reconciliation:

`docs/audits/2026-09-13-stage-b-signing-prerequisite-cleared-reconciliation.md`

---

## 6. Current Stage-B Evidence Boundary

The following still remain `NOT_OBSERVED` until the new signed continuation executes:

- Stage-B `.app` signed with its actual App Sandbox entitlement set;
- effective App Sandbox enforcement;
- Stage-B designated requirement and entitlement attestation;
- inherited sandbox behavior for Python / FFmpeg / ffprobe;
- filesystem allow/deny behavior;
- remote TCP denial;
- loopback TCP denial;
- DNS/UDP denial;
- proxy/provider-shaped denial;
- FFmpeg execution inside the boundary;
- same-signed-app repeatability;
- Stage-B verifier result;
- final review and three-certifier closure.

Do not weaken PASS criteria or infer these properties from the successful entitlement-free signing diagnostic.

---

## 7. Exact Next Action

Do not write another Stage-B implementation generation.

The next task, after explicit user dispatch, is:

`create new Stage-B signed continuation from a8e012a...`
→ `fresh-verify signing identity`
→ `revalidate Stage-A/model/tool/preservation identities`
→ `build/sign the preserved deterministic Stage-B .app`
→ `inspect effective code signature, entitlements, designated requirement`
→ `run real synthetic filesystem/network/child/lifecycle App Sandbox probes`
→ `run same-signed-app repeatability`
→ `run Stage-B verifier and regressions`
→ `parallel review + bounded remediation if justified`
→ `freeze one substantive certification candidate`
→ `three independent certifiers on exactly that SHA`
→ `Stage-B terminal closeout`
→ `independent reconciliation`
→ `later protected/scored Gate-0 decision only if separately authorized`

A future Stage-B PASS still does not authorize protected/scored processing, Issue #17, MPS, or Gate promotion.

---

## 8. Preservation / Prohibited Scope

Preservation refs remain:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`;
- historical blocked Stage-A `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`.

The historical Stage-B blocked implementation branch also remains preserved at `a8e012a67cbe8484d955bdf4bfd921233453f2df`; a continuation must use a new branch.

Still prohibited without separate explicit authority: protected/archive media; held-out/scored Gate-0; Issue #17; Gate promotion; MPS/CUDA; provider/cloud inference; model download/change; Linux preservation mutation; Network Extension/system filtering; Stage-C work; destructive cleanup; force push; hard reset; `git clean`; reflog destruction; private-key export or Apple-account/certificate mutation merely from repository authority.

For exact SHAs and current state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
