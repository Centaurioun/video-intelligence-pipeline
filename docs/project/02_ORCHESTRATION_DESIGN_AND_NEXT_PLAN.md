# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document

---

## 1. Current Preferred Orchestration

The preferred orchestration remains **Hierarchical Continuous Parallelism** with rolling-frontier scheduling, exclusive writer ownership, immutable candidate/milestone SHAs, durable Git-backed ledgers/receipts, controller-only integration, stale-base detection, adaptive concurrency, and bounded remediation/certification.

Optimize accepted milestone throughput rather than visible agent count. A barrier exists only for a real dependency, shared-contract freeze, resource conflict, canonical-state requirement, or certification boundary.

Superpowers routing remains trigger-based: architecture/interface design → `brainstorming`; approved design → `writing-plans`; isolated implementation → `using-git-worktrees`; independent work → `dispatching-parallel-agents`; coupled execution → `subagent-driven-development` where appropriate; behavior change → `test-driven-development`; unexpected failure → `systematic-debugging`; completion/review → review and verification skills.

Current controller topology remains `KEEP_2_CONTROLLERS`; expansion is evidence-dependent, not a quota.

---

## 2. Current Platform Architecture

The approved execution direction is native Apple-Silicon macOS.

Governing design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Execution profiles:

```text
Gate-0 scientific core
        |
        +-- macos_native_dev_cpu_v1
        |      Stage A; synthetic/non-protected; unsandboxed native feasibility
        |
        +-- macos_app_sandbox_v1
        |      Stage B candidate; NOT_STARTED
        |
        +-- linux_bwrap_v1
               frozen dormant portability backend
```

Scientific invariants remain unchanged: source-native PTS/timebase, no VFR `seconds × nominal FPS` frame identity, frozen model/runtime/config identity before scoring, deterministic ranking/repeatability, provenance/evidence discipline, and no cloud/provider fallback.

Linux/bwrap preservation remains untouched.

---

## 3. Stage-A Python 3.14 Continuation

Planning authority:

`planning/native-macos-gate0-execution-20260913@046b835b1ec538047433fc6cd6d93fe0c4105f95`

Continuation closeout:

`implementation/macos-stage-a-py314-continuation-20260913@62ef071584dc65d08b6b54fe12a249689acae77d`

Controller disposition:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`

Independent reconciliation verifies the substantive technical feasibility evidence: CPython 3.14.7/native arm64 runtime identity, complete binary-only hash-pinned dependency closure, frozen local SigLIP CPU execution, Transformers 5.17.0 pooled-output integration, deterministic 768-dimensional image/text representations across clean processes, native FFmpeg/ffprobe PTS/time-base evidence, resource observations, historical regression, and fresh verifier checks.

Independent current state is nevertheless:

`STAGE_A_TECHNICAL_PASS_EVIDENCE_ESTABLISHED_CERTIFICATION_LINEAGE_CLOSURE_REQUIRED`

Reason: controller-reported `CERTIFIED_CANDIDATE_SHA = ddc60fd146a6a7230f408d5d79ba209dcd21076f`, but substantive remediation commit `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428` subsequently changed the Stage-A harness to capture the resource/preprocessing evidence requested by certification. Per the project state protocol, certification must bind the exact post-remediation substantive SHA.

Detailed reconciliation:

`docs/audits/2026-09-13-post-stage-a-py314-pass-reconciliation.md`

---

## 4. Immediate Sequencing

The current dependency chain is:

`Stage-A technical feasibility evidence established`
→ `exact post-remediation certification closure on 8bbb1288...`
→ `independent reconciliation of certification closure`
→ `Stage-B minimal App Sandbox feasibility planning`
→ `separate Stage-B user authorization/execution`
→ `independent Stage-B reconciliation`
→ `later scored/protected Gate-0 activation decision`

The next action is deliberately narrow. It is **not** another implementation generation and is **not** Stage B.

Freeze:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

as the candidate for one fresh post-remediation certification closure. Run/persist the three certification scopes and required verification against exactly that SHA. If all pass, create only documentation/memo closeout commits after it and bind the certified-candidate field to `8bbb1288...`.

If certification finds a substantive problem, return `NEEDS_WORK` and stop rather than widening the closure task.

---

## 5. Stage-B Boundary

Stage B remains `NOT_STARTED`.

After exact Stage-A certification closure is independently verified, the next project activity should be **planning only** for `macos_app_sandbox_v1`.

The approved Stage-B objective remains a minimal signed App-Sandboxed runner/helper, not a GUI product. Synthetic/non-protected feasibility must demonstrate the real Python/PyTorch/Transformers/FFmpeg child stack under inherited sandbox constraints, declared filesystem permissions, sanitized environment, no network client/server entitlement, active network-denial evidence, signing/entitlement identity, and deterministic lifecycle/attestation behavior.

If App Sandbox cannot preserve the required boundary without disproportionate complexity, return to architecture review. Do not silently weaken security semantics.

No Stage-B implementation/execution is authorized by this sequencing document.

---

## 6. Integration / Closeout Rules

Always distinguish:

- `CERTIFIED_CANDIDATE_SHA` — exact substantive SHA on which certification ran;
- `CLOSEOUT_HEAD_SHA` — later documentation/bookkeeping head;
- `REMOTE_DURABILITY` — externally observed remote state.

Production code changed after a candidate cannot inherit that candidate's certification label without recertification. A documentation commit after certification likewise must not be described as the substantive candidate.

Candidate-writing lanes require verification/disposition before integration. Review findings must be evaluated before application. Use bounded remediation and bounded recertification rather than endless loops.

---

## 7. Current Authorization Boundary

Issue #17 remains inactive.

Current state does not authorize Stage-B implementation/execution, App-Sandbox signing/build execution, protected/archive-media access, held-out/scored Gate-0, Gate promotion, MPS, provider/cloud inference, alternate model/revision acquisition, destructive cleanup, or preservation mutation.

The only immediate repository execution target is the narrow Stage-A certification-lineage closure described above.

For exact SHAs, evidence, blockers, and `NOT_OBSERVED` state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.

---

## 8. Preserved History

Detailed historical orchestration planning remains on `planning/superpowers-orchestration-v2`.

Native-macOS design/planning remains on:

- `design/native-macos-gate0-execution-20260913`;
- `planning/native-macos-gate0-execution-20260913`.

Preservation refs remain:

- `archive/linux-bwrap-pre-macos-pivot-20260913`;
- `archive/macos-native-pivot-base-20260913`.

Do not rewrite historical blocked Stage-A evidence, rejected alternatives, or dormant Linux evidence merely because later native-macOS evidence supersedes an earlier implementation decision.
