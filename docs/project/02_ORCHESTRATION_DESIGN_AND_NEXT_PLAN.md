# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document

---

## 1. Current Preferred Orchestration

The preferred model remains:

# Hierarchical Continuous Parallelism

Optimize wall-clock time to accepted/certified milestones through dependency-safe parallelism, not agent count.

Core rules:

- continuous rolling-frontier scheduling;
- exclusive writer ownership;
- immutable candidate/milestone SHAs;
- durable Git-backed ledgers/receipts/lane memos;
- isolated worktrees/branches;
- one controlled integration path;
- stale-base detection;
- adaptive concurrency;
- bounded remediation and certification;
- no duplicate work merely to occupy agents.

Validated controller topology remains:

`KEEP_2_CONTROLLERS`

Expand controller count only when measured accepted-milestone throughput justifies it.

---

## 2. Superpowers Routing

Use Superpowers by trigger:

- architecture/interface design → `brainstorming`;
- approved design → `writing-plans`;
- isolated implementation → `using-git-worktrees`;
- genuinely independent work → `dispatching-parallel-agents`;
- focused/coupled execution → `subagent-driven-development` where appropriate;
- behavior change → `test-driven-development`;
- unexpected failure → `systematic-debugging`;
- candidate completion → `requesting-code-review`;
- incoming review feedback → `receiving-code-review`;
- completion claim → `verification-before-completion`.

Do not invoke skills merely because they exist.

---

## 3. Integration and Closeout

The controller is sole integrator for its run.

Lane completion is not acceptance. Every lane must be dispositioned `INTEGRATED`, `REJECTED`, or `PARKED`.

Closeout must distinguish:

- `CERTIFIED_CANDIDATE_SHA`;
- `CLOSEOUT_HEAD_SHA`;
- `REMOTE_DURABILITY`.

Bookkeeping/documentation commits must never be described as if substantive certification ran on the later SHA.

When canonical main and a certified feature branch diverge from a common ancestor, do not force-move either line. Create a controlled integration branch from current canonical main, import the accepted feature lineage, rerun relevant verification, and only then advance main normally.

---

## 4. Current Platform Architecture

Approved execution direction:

`NATIVE_APPLE_SILICON_MACOS`

Governing design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Current execution profiles:

```text
Gate-0 scientific core
        |
        +-- macos_native_dev_cpu_v1
        |      Stage A synthetic/non-protected feasibility
        |
        +-- macos_app_sandbox_v1
        |      Stage B candidate; not yet implemented/executed
        |
        +-- linux_bwrap_v1
               frozen dormant portability backend
```

Linux/bwrap remains preserved dormant evidence; it is not the active product execution target.

Scientific invariants remain unchanged: source-native PTS/timebase, no VFR `seconds × nominal FPS` frame identity, frozen model/runtime/config identity before scoring, deterministic ranking, provenance, evidence-class discipline, no provider/cloud fallback, and separation of semantic candidates from exact edit boundaries.

---

## 5. Stage-A Result

Successful continuation branch:

`implementation/macos-stage-a-py314-continuation-20260913@62ef071584dc65d08b6b54fe12a249689acae77d`

Terminal disposition:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`

Certified substantive candidate:

`ddc60fd146a6a7230f408d5d79ba209dcd21076f`

Closeout head:

`62ef071584dc65d08b6b54fe12a249689acae77d`

Reference runtime:

- CPython `3.14.7`, native arm64;
- exact interpreter digest frozen;
- complete hash-pinned 41-distribution binary dependency closure;
- `protobuf==7.36.1` included;
- `pip check` recorded clean.

Frozen local SigLIP was loaded CPU-only with Transformers 5.17.0; image/text embeddings were finite/non-zero, dimension 768, and clean-process receipts compared equal.

Native FFmpeg/ffprobe 9.0.1 arm64 evidence and an exact PTS/time-base synthetic oracle were recorded.

Committed verification audit records continuation focused tests `188 passed`, historical baseline `202 passed`, both required platform-neutral verifiers exit 0, and three certification lanes PASS after bounded remediation.

Independent reconciliation verified remote artifacts and internal consistency but did not rerun those local commands.

Stage-A PASS is runtime/platform feasibility evidence only; Gate-0 maturity remains `M3_SYNTHETIC_READY`.

---

## 6. Canonical Integration State

Current remote canonical main before post-PASS reconciliation:

`35992559047f019da63e31a4e85a13e5c7b0358d`

The successful Stage-A line and canonical main diverge from common ancestor:

`805e1e555185c3bde97e7a2cfe2b8efd31718465`

Reason: canonical main independently received blocked-run reconciliation commits while Stage-A design/planning/continuation proceeded on the pre-pivot lineage.

Therefore Stage-A is **certified but not yet canonically integrated**.

Immediate repository task:

`STAGE_A_CANONICAL_INTEGRATION_AND_POST_INTEGRATION_VERIFICATION`

The integration controller should:

1. verify current local/remote main and preservation refs;
2. create an isolated integration branch/worktree from current `origin/main`;
3. identify the exact accepted Stage-A commits/files from the certified continuation lineage;
4. integrate only accepted design/planning/runtime/code/tests/receipts while preserving current canonical reconciliation history;
5. resolve conflicts explicitly rather than replacing current handoff state wholesale;
6. rerun focused Stage-A tests, historical Gate-0 regression, platform-neutral verifiers, diff/secret checks;
7. request independent review/certification on the integrated candidate;
8. advance canonical main only through normal non-force integration after the candidate is accepted;
9. update canonical handoff to the post-integration main SHA.

No Stage-B implementation should begin before this integration closes.

---

## 7. Stage-B Sequencing After Integration

After Stage-A canonical integration and independent post-integration reconciliation:

1. use `writing-plans` to produce the detailed **Stage-B minimal App Sandbox feasibility plan** based on the actual integrated Python 3.14.7 / PyTorch / Transformers / FFmpeg runtime identities;
2. obtain explicit current user authorization for Stage-B execution;
3. execute Stage B on synthetic/non-protected assets only;
4. prove inherited App Sandbox execution for Python/native libraries/FFmpeg;
5. prove declared read-only source/model vs writable output scopes;
6. prove measured denial behavior for remote TCP, loopback/same-machine TCP, DNS/UDP and provider/proxy-shaped attempts;
7. persist signing/entitlement/runtime attestation and child-lifecycle evidence;
8. stop and return to architecture review if App Sandbox cannot preserve the strong boundary without disproportionate complexity.

Stage B must not silently relax the current security semantics.

---

## 8. Current Authorization Boundary

Stage-A execution is complete in PASS state.

Still not authorized by repository state alone:

- Stage-B App Sandbox implementation/execution;
- protected/archive media access;
- scored/held-out Gate-0 execution;
- Issue #17 activation;
- Gate promotion;
- MPS execution;
- provider/cloud inference;
- model/revision replacement;
- Linux preservation mutation;
- destructive cleanup or force operations.

Stage-A canonical integration/reconciliation is repository maintenance required before Stage-B planning/execution handoff.

---

## 9. Preserved Historical Lines

Frozen preservation refs remain:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`.

Historical blocked Stage-A evidence remains:

`implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`

Do not rewrite or delete rejected alternatives, blocked attempts, or Linux evidence merely because a later path passed.

For exact current SHAs, blockers, `NOT_OBSERVED` state, and immediate next action, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.