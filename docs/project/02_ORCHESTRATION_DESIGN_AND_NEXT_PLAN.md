# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document; current explicit user authorization controls  
**Published Stage-B architecture plan:** `planning/macos-stage-b-app-sandbox-feasibility-20260913@549314cae82f4559e37ba64d8a7299b7907444e6`  
**Signed Stage-B continuation closeout:** `implementation/macos-stage-b-signed-continuation-20260913@5920844bcb1a32c774c8d12ae9cc439821c1e80a`  
**Current evidence-closure plan:** `planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`

---

## 1. Current Preferred Orchestration

The preferred orchestration remains **Hierarchical Continuous Parallelism** with rolling-frontier scheduling, exclusive writer ownership, immutable candidate/milestone SHAs, durable Git-backed ledgers/receipts, controller-only integration, stale-base detection, adaptive concurrency, and bounded remediation/certification.

Superpowers routing remains trigger-based: approved design → `writing-plans`; isolated implementation → `using-git-worktrees`; independent work → `dispatching-parallel-agents`; behavior change → `test-driven-development`; unexpected failure → `systematic-debugging`; received review findings → `receiving-code-review`; completion claims → `verification-before-completion`.

The Stage-B architecture itself is not being reopened. The signed continuation already established real App Sandbox/runtime/filesystem subclaims; current work is bounded evidence closure.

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
        |      Stage B; signed runtime/filesystem measured;
        |      NEEDS_WORK on network/lifecycle/repeatability/receipt closure
        |
        +-- linux_bwrap_v1
               frozen dormant portability backend
```

Scientific invariants remain unchanged. Linux/bwrap remains frozen dormant.

---

## 3. Stage-A Certified PASS

Certified candidate:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Certification closeout:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Stage-A evidence is unchanged. Gate-0 maturity remains `M3_SYNTHETIC_READY`.

---

## 4. Stage-B Current Result

Signed continuation branch:

`implementation/macos-stage-b-signed-continuation-20260913@5920844bcb1a32c774c8d12ae9cc439821c1e80a`

Substantive SHA reviewed by all three certifiers:

`b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`

Terminal disposition:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

No `CERTIFIED_CANDIDATE_SHA` exists yet.

Measured positive subclaims include usable Apple Development signing, strict signed-bundle verification, actual App Sandbox execution, inherited CPython/SigLIP/FFmpeg execution, preserved source-native PTS/time-base, immutable model/tool/runtime identities, and filesystem ALLOW/DENY evidence.

All three certifiers correctly returned `NEEDS_WORK` because mandatory network, lifecycle, same-signed-app repeatability, complete receipt, and final-verifier evidence was absent.

Detailed reconciliation:

`docs/audits/2026-09-13-post-stage-b-signed-needs-work-reconciliation.md`

---

## 5. Verified Cause of NEEDS_WORK

The current implementation contains the necessary lower-level pieces but does not connect them into final evidence:

- `macos_stage_b_network.py` contains all five fixed probes, but the sandboxed worker does not invoke/materialize them;
- `Lifecycle.swift` contains bounded child lifecycle control, but the real `main.swift` launch path bypasses it;
- the worker writes `stage-b-worker.v1`, while the fail-closed verifier requires the top-level `stage-b-app-sandbox.v1` contract;
- only one signed app execution was retained.

This is bounded evidence-wiring and orchestration work. It is not a signing blocker, a scientific-core problem, or evidence that App Sandbox is infeasible.

---

## 6. Exact Next Plan

Current plan:

`planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`

Plan path/blob:

`docs/superpowers/plans/2026-09-13-macos-stage-b-evidence-closure.md` / `1acd19ea7596f2ea78f46fbbf4dd279bd376133f`

Execution sequence:

```text
signed-continuation closeout 5920844...
→ preflight + new run ledger
→ parallel network / lifecycle / receipt-verifier lanes
→ controller integration
→ same signed app: repeat 1 + repeat 2
→ complete receipts + fail-closed verifier
→ full regression and review
→ exact substantive candidate
→ three certifiers on exactly that SHA
→ Stage-B terminal closeout
→ independent reconciliation
```

Initial parallel lanes are genuinely independent and have exclusive file ownership. Real network probes, repeat runs, verifier closure, and certification are serialized shared-state phases.

---

## 7. Stage-B PASS Boundary

Do not infer missing evidence.

PASS still requires, among all existing measured subclaims:

- remote TCP OS-boundary denial;
- loopback TCP OS-boundary denial;
- DNS/UDP OS-boundary denial;
- proxy-shaped OS-boundary denial;
- provider-shaped OS-boundary denial;
- zero successful application payload bytes for denied probes;
- explicit lifecycle/no-orphan evidence;
- same-signed-app two-run repeatability;
- schema-complete receipt validation;
- final verifier PASS;
- three certifier PASS results on one exact substantive SHA.

If a forbidden route succeeds, a child survives bounded cleanup, repeatability differs, or verifier fails, return NEEDS_WORK rather than widening the security contract.

---

## 8. Preservation / Prohibited Scope

Preservation refs remain:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`;
- historical blocked Stage-A `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`;
- historical first Stage-B blocked closeout `implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`.

Still prohibited without separate explicit authority: protected/archive media; held-out/scored Gate-0; Issue #17; Gate promotion; MPS/CUDA; provider/cloud inference; model download/change; Linux preservation mutation; Network Extension/system filtering; Stage-C work; broad entitlement widening merely to force PASS; destructive cleanup; force push; hard reset; `git clean`; reflog destruction; private-key export or Apple-account/certificate mutation.

For exact current SHAs and state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
