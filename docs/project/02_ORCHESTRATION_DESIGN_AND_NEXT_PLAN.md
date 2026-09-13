# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document; current explicit user authorization controls  
**Latest Stage-B closeout:** `implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`  
**Latest Gate-0 diagnostic:** `diagnostic/stage-b-provider-probe-observability-20260913@865c55c30147eb5320a80b70344f6201f98332f8`  
**Latest reconciliation:** `docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md`  
**Four-Gate bootstrap planning authority:** `planning/four-gate-portfolio-bootstrap-20260913@8b5f4990703dec8c939f4f18d4852887b8508af0`

---

## 1. Current Preferred Orchestration

The preferred orchestration is **Hierarchical Continuous Parallelism** with rolling-frontier scheduling, exclusive writer ownership, immutable candidate/milestone SHAs, durable Git-backed ledgers/receipts, controller-only integration, stale-base detection, adaptive concurrency, and bounded remediation/certification.

The approved four-Gate portfolio architecture adds four logical Gate coordinators/controllers on isolated linked worktrees under one repository/remote, with immutable first-epoch shared-contract bindings and temporary portfolio reconciliation rather than four independent writers to canonical `main`.

Approved four-Gate design authority:

`design/four-gate-portfolio-orchestration-20260913@e69832477313c65e5ddd78e611d2eed4f5d78746`

Executable bootstrap planning authority:

`planning/four-gate-portfolio-bootstrap-20260913@8b5f4990703dec8c939f4f18d4852887b8508af0`

The previous bootstrap prerequisite is now satisfied: the moving provider-probe diagnostic is terminal, independently reconciled, and has an exact accepted Gate-0 continuation base.

Superpowers routing remains trigger-based: approved design → `writing-plans`; isolated implementation → `using-git-worktrees`; independent work → `dispatching-parallel-agents`; behavior change → `test-driven-development`; unexpected failure → `systematic-debugging`; received review findings → `receiving-code-review`; completion claims → `verification-before-completion`.

---

## 2. Current Platform Architecture

The approved execution direction remains native Apple-Silicon macOS.

Governing native-macOS design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

```text
Gate-0 scientific core
        |
        +-- macos_native_dev_cpu_v1
        |      Stage A; CERTIFIED PASS
        |
        +-- macos_app_sandbox_v1
        |      Stage B; NEEDS_WORK on provider-probe evidence semantics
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

Latest signed evidence branch:

`implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`

Terminal Stage-B disposition:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

Current reconciled subtype:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`

No `CERTIFIED_CANDIDATE_SHA` exists yet.

Measured positive subclaims include App Sandbox/signing identity, inherited Python child boundary, runtime/model/tool identity, filesystem allow/deny evidence, lifecycle evidence, and direct zero-byte App Sandbox denials for remote TCP, loopback TCP, DNS/UDP and proxy-shaped probes.

The provider-shaped receipt row remains `NOT_OBSERVED` because the hostname path fails in name-resolution/support processing before a denial can be deterministically attributed to that specific probe.

---

## 5. Provider-Probe Diagnostic Conclusion

Terminal diagnostic:

`diagnostic/stage-b-provider-probe-observability-20260913@865c55c30147eb5320a80b70344f6201f98332f8`

Disposition:

`STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`

Independent reconciliation established:

- H1 is not established;
- H2 is best supported: name-resolution/support-path failure precedes an attributable provider transport result;
- H3 is not proven: composite no-egress evidence may be meaningful, but whether it can replace literal hostname-specific denial requires an explicit architecture/evidence-semantics decision;
- the existing fail-closed classifier/verifier is correct and must not relabel `errno=8` as App Sandbox denial;
- a DNS-independent numeric sentinel yields generic remote-TCP denial and is not, by itself, a distinct provider-specific observation.

The diagnostic branch adds evidence/docs only relative to the accepted Stage-B closeout. The accepted Gate-0 portfolio continuation base is therefore:

`GATE0_EXECUTION_BASE_SHA = 865c55c30147eb5320a80b70344f6201f98332f8`

This is a continuation base, not a Stage-B certified candidate.

The diagnostic also records a scope incident in which a host-side trace accidentally established one provider TCP connection without payload or credentials. Future work must preserve the prohibition on provider transport unless separately authorized.

---

## 6. Exact Next Gate-0 Action

Do not begin another broad Stage-B remediation.

Open a narrow architecture/evidence-semantics review to answer:

> What exact security property is the provider-shaped probe required to prove, and what evidence class is sufficient without silently weakening the approved no-egress boundary?

The review may compare the current literal hostname-specific denial requirement against the already measured direct DNS denial, direct generic remote-TCP denial, zero application bytes, absence of provider credentials/fallback, and attributable App Sandbox logs. It must distinguish direct observation from inference and require explicit user/design approval before changing the PASS contract.

Only after that review is approved should a bounded remediation/continuation be planned.

---

## 7. Four-Gate Portfolio Bootstrap — READY

The four-Gate bootstrap may now proceed through the admin-root Codex because its moving Gate-0 prerequisite is terminally reconciled.

Authoritative entrypoint:

`planning/four-gate-portfolio-bootstrap-20260913:docs/superpowers/plans/2026-09-13-four-gate-portfolio-bootstrap-entrypoint.md`

Entrypoint blob:

`27bf8d9fb255ce1ebc5c553ef0bf34687381dc69`

Detailed plan blob:

`faca30007052246f08a2fc159afb660377f492db`

The bootstrap must fresh-resolve `PORTFOLIO_AUTHORITY_SHA` at execution time and bind Gate 0 to the reconciled continuation base above unless newer canonical evidence legitimately supersedes it.

Bootstrap scope is control-plane only:

- preserve `/Users/yusuf/Repos/video-intelligence-pipeline` as admin/reconciliation worktree;
- create four sibling linked Gate worktrees/controller branches;
- initialize Gate-local coordinator state and shared portfolio authority artifacts;
- verify isolation/durability/certification;
- stop before Gate implementation.

The intended local topology remains:

```text
/Users/yusuf/Repos/video-intelligence-pipeline          # admin/reconciliation
/Users/yusuf/Repos/video-intelligence-pipeline-gate0    # Gate 0
/Users/yusuf/Repos/video-intelligence-pipeline-gate1    # Gate 1
/Users/yusuf/Repos/video-intelligence-pipeline-gate2    # Gate 2
/Users/yusuf/Repos/video-intelligence-pipeline-gate3    # Gate 3
```

---

## 8. Portfolio Parallelism / Resource Rule

Provision four logical controllers, but do not equate that with four unrestricted heavy local writers.

Initial portfolio-v1 policy remains:

- at most 2 simultaneous candidate-writer controllers;
- heavy model/FFmpeg/local-runtime execution serialized or explicitly leased, max 1 without new measurement;
- Git worktree administration serialized;
- shared-contract refs immutable during first epoch;
- Gate controllers never self-promote to canonical `main`;
- cross-Gate dependencies bind exact milestone/receipt SHAs.

Expand writer concurrency 2 → 3 → 4 only if measured accepted-milestone throughput improves without unacceptable contention or rework.

---

## 9. Preservation / Prohibited Scope

Preservation refs remain unchanged:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`.

Still prohibited without separate explicit authority: protected/archive media; held-out/scored Gate-0; Issue #17; Gate promotion; MPS/CUDA; provider/cloud inference or provider transport; model download/change; Linux preservation mutation; Network Extension/system filtering; entitlement widening merely to force PASS; destructive cleanup; force push; hard reset; `git clean`; reflog destruction; private-key export or Apple-account/certificate mutation.

For exact current SHAs and state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
