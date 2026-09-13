# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document; current explicit user authorization controls

---

## 1. Current Preferred Orchestration

The preferred orchestration remains **Hierarchical Continuous Parallelism** with rolling-frontier scheduling, exclusive writer ownership, immutable candidate/milestone SHAs, durable Git-backed ledgers/receipts, controller-only integration, stale-base detection, adaptive concurrency, and bounded remediation/certification.

Optimize accepted milestone throughput rather than visible agent count. A barrier exists only for a real dependency, shared-contract freeze, resource conflict, canonical-state requirement, or certification boundary.

Superpowers routing remains trigger-based: approved design → `writing-plans`; isolated implementation → `using-git-worktrees`; independent work → `dispatching-parallel-agents`; coupled execution → `subagent-driven-development`; behavior change → `test-driven-development`; unexpected failure → `systematic-debugging`; candidate completion/review → review skills; completion claims → `verification-before-completion`.

Repository child-agent policy remains verified `gpt-5.6-luna` with reasoning effort `medium` unless explicitly overridden by the user. Current controller topology remains `KEEP_2_CONTROLLERS`; expansion is evidence-dependent, not a quota.

---

## 2. Current Platform Architecture

The approved execution direction remains native Apple-Silicon macOS.

Governing design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Execution profiles:

```text
Gate-0 scientific core
        |
        +-- macos_native_dev_cpu_v1
        |      Stage A; CERTIFIED PASS; synthetic/non-protected native CPU reference
        |
        +-- macos_app_sandbox_v1
        |      Stage B; NOT_STARTED; authorized bounded feasibility packet
        |
        +-- linux_bwrap_v1
               frozen dormant portability backend
```

Scientific invariants remain unchanged: source-native PTS/timebase, no VFR `seconds × nominal FPS` frame identity, frozen model/runtime/config identity before scoring, deterministic ranking/repeatability, provenance/evidence discipline, and no provider/cloud fallback.

Linux/bwrap preservation remains untouched.

---

## 3. Stage-A Certified PASS

Exact substantive certified candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Certification branch / closeout:

`certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Independent current state:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`

All three post-remediation certifiers reviewed exactly the substantive candidate and returned `PASS`. Candidate-to-certification-closeout changes are documentation/certification evidence only.

`REMOTE_DURABILITY = PASS`

Detailed reconciliation:

`docs/audits/2026-09-13-post-stage-a-certification-pass-reconciliation.md`

This does not change Gate-0 scientific maturity beyond `M3_SYNTHETIC_READY` and does not constitute retrieval-quality evidence, Issue #17 execution, Gate promotion, or protected/scored processing.

---

## 4. Stage-B Implementation Shape

The approved Stage-B objective is a minimal **signed App-Sandboxed macOS runner**, not a GUI product.

The preferred minimal implementation shape for the feasibility packet is:

1. a Foundation-only Swift executable built with SwiftPM;
2. staged into a deterministic minimal `.app` bundle for actual App Sandbox entitlement enforcement;
3. locally code-signed with an observed stable Apple Development identity when available;
4. launched as the sandbox parent;
5. uses Foundation `Process` to launch the frozen Stage-A CPython 3.14.7 worker and FFmpeg/ffprobe as child processes, relying on measured inherited App Sandbox behavior;
6. versioned macOS-specific attestation/receipt evidence, separate from preserved Linux/bwrap schemas;
7. synthetic-only filesystem and active no-egress sentinel tests.

No AppKit/SwiftUI interface is required. No XPC privilege separation is required for this feasibility packet because the design specifically tests inherited same-sandbox child execution rather than a helper with a different privilege profile.

A full Xcode project is not the default because the repository currently has no Xcode/SwiftPM product and Stage B needs only a tiny Foundation process wrapper. SwiftPM plus deterministic bundle staging minimizes new project metadata while still producing a real signed `.app` bundle whose entitlements can be inspected and enforced.

Signing preflight must discover actual code-signing identities. Prefer an existing Apple Development identity because it provides a stable designated requirement across local rebuilds. Ad-hoc signing may be used only as an explicitly recorded exploratory preflight; it cannot by itself satisfy the final stable-signing-identity PASS criterion.

---

## 5. Stage-B Filesystem Strategy

The frozen Stage-A interpreter, venv, model bundle, FFmpeg/ffprobe, repository source, synthetic fixture, and output roots currently live outside the future app container.

The feasibility packet must first test the exact certified external paths rather than silently vendor, copy, re-download, mutate, or substitute them.

For the bounded automated feasibility spike, the plan may generate narrowly scoped App Sandbox temporary absolute-path file exceptions for the exact measured read-only runtime/model/source/tool roots and exact run-scoped writable output root. This mechanism is feasibility evidence only and must be recorded in the entitlement attestation. It is not production authorization and must not be broadened to whole user/home or Homebrew roots when a narrower measured dependency closure is available.

Security-scoped bookmarks remain relevant to a later production-quality file-acquisition design, but they do not solve arbitrary external executable launching by themselves. If the real frozen Python/FFmpeg stack cannot run under the narrow declared policy, Stage B returns `NEEDS_WORK` or `BLOCKED`; it must not silently bundle a replacement runtime or weaken filesystem policy.

---

## 6. Stage-B Network and Lifecycle Evidence

The Stage-B app must carry `com.apple.security.app-sandbox = true` and omit both network client and network server entitlements.

The sandboxed Python child must actively attempt harmless synthetic probes for:

- remote TCP;
- loopback/same-machine TCP;
- DNS/UDP;
- proxy-shaped destinations;
- provider-shaped destinations.

The controller must distinguish an OS-boundary denial such as `EPERM` / `Operation not permitted` from ordinary refusal, DNS failure, timeout, or unreachable routing. Denied probes must record zero successful application payload transmission. Loopback validation should use an external host-side sentinel listener so zero received application bytes can be measured independently.

Child lifecycle is a runner-owned property on macOS: the Swift parent must explicitly bound/terminate owned child processes on cancellation or termination and tests must prove no Stage-B-owned child remains. Do not claim Linux `PDEATHSIG` semantics or equivalent kernel behavior when only explicit parent lifecycle management was measured.

---

## 7. Stage-B Sequencing

The dependency chain is now:

`Stage-A exact certification PASS`
→ `persist Stage-B implementation plan`
→ `Stage-B shared contract / build-signing preflight`
→ `freeze minimal macOS Stage-B contract`
→ `parallel independent implementation lanes`
→ `controller integration + deterministic/static checks`
→ `synthetic sandbox execution evidence`
→ `parallel three-lane certification from one frozen candidate`
→ `Stage-B terminal closeout`
→ `independent reconciliation`
→ `later protected/scored Gate-0 decision`

The Stage-B implementation branch must be created from:

`certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

not from canonical `main`, because `main` is the global state/handoff surface and is not assumed to contain the certified Stage-A production lineage.

The certified Stage-A scientific/runtime dependency remains anchored at:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`.

---

## 8. Stage-B PASS Boundary

Stage B cannot PASS unless measured evidence establishes all of the following on the real signed sandbox artifact and inherited children:

- actual App Sandbox identity;
- expected signing and entitlement identity;
- child inheritance for Python and FFmpeg/ffprobe;
- frozen Stage-A runtime/model/tool identities unchanged;
- CPU-only Python/PyTorch/Transformers/SigLIP smoke succeeds;
- FFmpeg/ffprobe smoke succeeds with source-native PTS/time-base evidence;
- declared source/model/runtime paths behave read-only;
- declared output path behaves writable;
- unauthorized filesystem access is denied;
- remote TCP is denied by the sandbox boundary;
- required loopback TCP is denied by the sandbox boundary;
- DNS/UDP is denied by the sandbox boundary;
- proxy/provider-shaped attempts are denied;
- denied probes show zero successful application payload transmission;
- no provider/model fallback occurs;
- child lifecycle is deterministic and bounded;
- repeatability/attestation evidence is produced;
- verifier and three independent certifiers pass;
- no protected/archive media was used.

Failure to establish a required property is `NEEDS_WORK` or `BLOCKED`, never silent contract relaxation.

---

## 9. Stage-B Terminal Dispositions

Exactly one terminal disposition is allowed:

- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_PASS`
- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`
- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`

On PASS distinguish:

- `CERTIFIED_CANDIDATE_SHA`;
- `CLOSEOUT_HEAD_SHA`;
- `REMOTE_DURABILITY`.

After Stage-B terminal closeout, stop. Do not begin protected/archive execution, held-out/scored Gate-0, Issue #17, MPS, or Gate promotion.

---

## 10. Current Authorization Boundary

The user explicitly authorized the bounded Stage-B synthetic feasibility implementation/execution necessary to implement the approved design after the implementation plan is persisted.

Authorized: isolated branches/worktrees, minimal native runner/helper, bundle/build metadata, local compilation/signing, App Sandbox entitlements, synthetic fixtures, frozen Stage-A CPU runtime/model/tool invocation, harmless network-denial sentinels, filesystem probes, receipts/audits, normal non-force pushes.

Prohibited: protected/archive media; held-out/scored Gate-0; Issue #17 activation; Gate promotion; MPS/CUDA; provider/cloud inference; model download/change; Stage-C/production; Linux preservation mutation; Network Extension/system filtering; destructive cleanup; force push; hard reset; `git clean`; reflog destruction.

For exact SHAs, evidence, and `NOT_OBSERVED` state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
