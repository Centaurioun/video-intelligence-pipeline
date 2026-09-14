# Gate-3 Selected-Candidate Orchestration Design

**Date:** 2026-09-14  
**Status:** OWNER-APPROVED DESIGN; execution package companion to the final cross-audit reconciliation  
**Scope:** Gate 3 — Editing / QC, selected-candidate implementation and certification orchestration only  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Final reconciliation:** `79b8b5262d0aeee26944e651832eac31c7457765`  
**Selected implementation base:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Selected branch name:** `experiment/gate3-selected-candidate-v1`  
**Authoritative maturity at design start:** `M1_CONTRACTED`

## 1. Purpose

This design converts the owner-approved Gate-3 cross-audit outcome into a restartable, highly parallel implementation-and-certification workflow.

It does not redesign Gate 3. It does not reopen T1–T11. It does not authorize protected/archive media, provider/cloud inference, model downloads, production editing/export, Gate promotion, or canonical-main writes.

The selected implementation is not a rewrite from zero. Candidate A provides the full-system substrate; the work is to apply the 15 canonical repairs from the final reconciliation, selectively port/adapt surviving Candidate-B contributions, independently certify the integrated selected SHA, and only then execute the bounded synthetic target-Mac runtime matrix.

## 2. Governing authority

Order of precedence:

1. explicit current owner authorization;
2. frozen Gate-3 architecture/design and owner resolutions;
3. this selected-candidate orchestration design plus the selected-candidate execution authorization/contract;
4. the approved Gate-3 implementation plan and final reconciliation;
5. canonical contracts and exact SHA-bound records;
6. direct repository/runtime evidence;
7. agent inference.

Load-bearing inputs:

- `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md`
- `docs/superpowers/specs/2026-09-13-gate3-editing-qc-owner-resolutions-addendum.md`
- `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`
- `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-implementation.md`
- `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-runtime-certification.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`, canonical blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- final reconciliation at `79b8b5262d0aeee26944e651832eac31c7457765`
- DeepSeek Harness executor amendment and controller profile
- repository root `AGENTS.md`

## 3. Executor architecture

### 3.1 One active writer controller

There is exactly one top-level active Gate-3 writer controller during selected-candidate implementation:

`DEEPSEEK_HARNESS`

The root Harness agent is primarily:

- authority verifier;
- scheduler;
- dependency-frontier manager;
- ownership allocator;
- integrator;
- independent checker of child handoffs;
- durable-ledger owner.

It should not absorb bounded implementation work merely because it can. A large context window is headroom, not a reason to centralize work.

Codex/ChatGPT may perform read-only or separately authorized verification/admin work, but must not write the same Gate-3 branch/worktree concurrently with an active Harness writer controller.

### 3.2 Two root epochs, not two concurrent writer roots

**Root Epoch 1 — Implementation Orchestrator**
- owns selected-candidate static implementation;
- may spawn many separate-context children;
- freezes the selected implementation SHA only after static certification.

**Root Epoch 2 — Runtime Certification Orchestrator**
- starts fresh from the frozen selected SHA;
- does not inherit builder conversation history;
- runs only the authorized runtime matrix and evidence packaging;
- does not repair code when a runtime test fails.

A third fresh Repair Root is created only if a runtime failure is later explicitly authorized for remediation.

## 4. Workspace topology

Permanent portfolio topology remains unchanged:

- admin/canonical worktree: `/Users/yusuf/Repos/video-intelligence-pipeline`
- Gate-3 permanent controller worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-gate3`
- controller branch: `controller/gate3/portfolio-v1`

The selected implementation branch is `experiment/gate3-selected-candidate-v1` and begins from `b8af3378da7c9b84a07573f5c71ca03ae86f1087`.

The selected branch is worked in an isolated **temporary selected integration worktree** managed by the Gate-3 root controller. Writer children use either:

1. exclusive file ownership in an isolated temporary child branch/worktree; or
2. another harness-native isolation mechanism that provides equivalent branch/path isolation.

Two active writer children must never own the same writable path.

Temporary child worktrees are not new permanent portfolio topology. They are removed only after candidate disposition and durable evidence are preserved.

## 5. Repository as durable memory

Conversation history is non-authoritative and disposable.

Every run has a durable run identity, for example:

`run-20260914-gate3-selected-implementation-v1`

The root owns:

`docs/agent-runs/<run_id>/ledger.md`

Each child owns a unique durable memo:

`docs/agent-runs/<run_id>/lanes/<lane_id>.md`

Child-to-root chat handoffs remain compact:

- status;
- run/lane ID;
- base/head SHA;
- branch/worktree;
- owned paths;
- memo path/commit;
- focused test result;
- verdict;
- blockers.

Detailed analysis, commands, failed approaches, and evidence live in Git-backed artifacts, not in the root conversation.

## 6. Local instruction surfaces

The selected implementation tree carries scoped instruction files:

- `src/gate3/AGENTS.md`
- `tests/gate3/AGENTS.md`
- `schemas/gate3/AGENTS.md`

These files are intentionally short local constitutions. They do not restate the full Gate-3 design or repair register. The detailed source of truth remains:

`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`

Because automatic discovery behavior can differ by executor, every Harness child prompt explicitly instructs the child to read:

1. repository root `AGENTS.md`;
2. the relevant scoped `AGENTS.md`;
3. the selected-candidate execution contract sections that govern its task;
4. its exact repair/task packet.

If the repository-local `.agents/skills/video-intel-orchestrator/SKILL.md` exists in the actual local environment, the root reads and uses it. If it is absent or unavailable, the root records that state and proceeds under the DeepSeek Harness amendment/profile plus this execution package. It must never pretend the skill was loaded.

## 7. Parallelization model

The optimization target is **maximum useful parallelism**, not maximum agent count.

The scheduler maintains a continuous rolling frontier with at least these states:

- `READY_RED` — an authority-derived failing test/adversarial fixture can be prepared;
- `READY_WRITE` — dependencies are satisfied and an observed RED exists;
- `READY_REVIEW` — a candidate commit is ready for independent review;
- `READY_INTEGRATE` — reviews are acceptable and integration prerequisites hold;
- `BLOCKED` — exact dependency, authority, path-ownership, or technical blocker recorded;
- `DONE` — accepted and integrated with fresh evidence.

A free child slot is refilled immediately from the highest-priority READY frontier. Fixed waves are used only where a real interface/dependency barrier exists.

### 7.1 Concurrency

- reasoning/review/test-design children: scale aggressively when questions are genuinely independent;
- candidate writer children: limited by exclusive file/path ownership and actual dependency edges;
- canonical selected-branch integration: one controller-owned integration lane;
- heavy local FFmpeg/runtime execution: one heavy lease at a time unless future measured authority changes the limit.

The root may use 8–16 or more read/review/test-design children if there are that many distinct questions. It must not create duplicate lanes merely to occupy slots.

## 8. TDD as a parallel pipeline

For every behavior change:

`RED → verify the expected failure → GREEN → REFACTOR → fresh verification`

Production behavior is not changed until a relevant failing test has been observed.

Parallelism is increased by preparing independent RED tests in parallel before production writers start. A typical flow is:

```text
parallel RED lanes
        ↓
root integrates RED tests
        ↓
root proves expected failures
        ↓
parallel non-conflicting GREEN writers
        ↓
parallel fresh reviews
        ↓
root integration
```

A test that already passes before the intended behavior change is not accepted as the required RED evidence unless it is deliberately testing an already-present retained invariant rather than the repair.

## 9. Superpowers routing

Superpowers workflows are trigger-based:

| Trigger | Required workflow |
| --- | --- |
| selected/child isolation | `using-git-worktrees` |
| 2+ genuinely independent READY domains | `dispatching-parallel-agents` |
| implementation plan executed through fresh children | `subagent-driven-development` |
| any behavior change/bugfix/refactor | `test-driven-development` |
| unexpected failure, integration break, flaky result | `systematic-debugging` before fixes |
| candidate task/wave ready for review | `requesting-code-review` |
| reviewer feedback arrives | `receiving-code-review` |
| any completion/freeze/pass claim | `verification-before-completion` |
| implementation branch disposition after complete verification | `finishing-a-development-branch` |

No skill is invoked merely to satisfy a checklist. Trigger conditions control use.

## 10. Repair dependency zones

The 15 final-reconciliation repairs remain canonical and are not renumbered.

### P1 — source authority and temporal truth
- FR-01 byte-bound ordinary C2 authority
- FR-02 presentation-order source-frame / selected stream / reorder safety
- FR-03 tail-state preservation
- FR-04 T10 mapping authority

P1 has high RED/test parallelism but tighter production-code coupling.

### P2 — ingress and normative record shapes
- FR-05 constrained ingress + observation-group idempotency
- FR-10 Appendix-A schema/conformance restoration

### P3 — verification, run identity, resources and receipt
- FR-06 verifier attestation/provenance/self-check
- FR-08 run-manifest identity/durability
- FR-09 resource evidence/timing/recovery
- FR-07 exact receipt claimability after its prerequisites stabilize

FR-06/08/09 are preferred concurrent writer lanes when path ownership is disjoint. FR-07 consumes their integrated outputs.

### P4 — editorial plan, relations and QC
- FR-11 immutable/versioned plan chain
- FR-12 typed Match comparability
- FR-13 no-overlap construction invariant
- FR-14 complete technical-QC verifier coverage

FR-11/12/14 can begin in parallel where ownership is disjoint. FR-13 waits for the plan interface it validates.

### P5 — render and full synthetic chain
- FR-15 rendered-output mapping/reverse round trip/full Task-36 chain

FR-15 is integration-heavy and normally has one writer, while multiple independent adversarial/review children can work concurrently.

## 11. Candidate-B adoption boundary

Final reconciliation categories are binding:

**DIRECT**
- atomic run-manifest persistence primitive;
- durable-artifact-path utility.

**ADAPT**
- fail-closed `ctts` behavior;
- fail-closed edit-list-origin behavior;
- ambiguous multi-timing-track fail-closed behavior;
- receipt digest/subject/observation/stream comparisons.

**TEST_ONLY**
- supplementary B2 adversarial matrix;
- naive-FPS-vs-enumerated-PTS fixture discriminator;
- M-8 mutation battery plus bool endpoints, extended with list/dict malformed enum cases.

**REJECT**
- B2 implementation as a parallel canonical authority path;
- current B M-8 validator unchanged;
- report-level verifier-independence authority channel.

No child may widen these adoption categories without a controller ruling grounded in higher authority; any proposed widening is parked for owner review.

## 12. Review topology

A writer's self-review is not acceptance.

For BLOCKER/MAJOR repair work, default to two distinct fresh review surfaces where useful:

1. authority/spec-compliance review;
2. code-quality/adversarial/integration review.

Mechanical low-risk changes may use one reviewer when the root records why a second review would be duplicative.

Reviews operate on exact candidate SHAs, not moving worktrees.

While one task is under review, unrelated READY writers continue running.

The root unions and deduplicates justified findings. It does not count votes.

## 13. Static certification

After FR-01–FR-15 are integrated and focused/full suites are green:

1. run deterministic/static checks;
2. freeze one exact selected candidate SHA;
3. dispatch at least three independent certifier lanes from the same frozen SHA:
   - authority/spec compliance;
   - adversarial false-GREEN/evidence-chain review;
   - integration/completeness/regression review;
4. union justified blockers once;
5. if blockers remain, perform a bounded repair generation and re-certify from a new frozen SHA;
6. default maximum: two remediation/certification generations unless the owner explicitly changes the budget.

Root Epoch 1 may close only after fresh verification supports the static selected-candidate freeze.

## 14. Runtime certification epoch

Root Epoch 2 starts fresh from the statically certified frozen SHA.

Authorized runtime groups remain:

- `RT-01` source timing and local-tool agreement;
- `RT-02` authority/adversarial certification attacks;
- `RT-03` full synthetic Task-35/36 chain;
- `RT-04` durability/resource/full-suite/restart evidence.

All use synthetic/local inputs only.

Heavy execution remains serialized under one heavy lease. Python-only independent work may overlap a heavy run only when it cannot contaminate timing/resource evidence and uses isolated artifact/worktree state. `RT-04` resource/timing/recovery measurement runs in isolation.

Root Epoch 2 is certification-only. It must not patch code after a failure. A failure is persisted and the root stops. Any repair requires a fresh explicitly authorized repair epoch and later a fresh validator.

## 15. Evidence and completion discipline

Canonical assertion-level evidence classes remain exactly:

- `MEASURED`
- `MATCHED`
- `VISUALLY_OBSERVED`
- `AUDIO_OBSERVED`
- `EDITORIAL_INFERENCE`

`NOT_OBSERVED` remains a state marker.

Agent completion is never evidence by itself. Before any PASS/freeze/completion claim the responsible root independently verifies:

- exact branch/head SHA;
- allowed changed paths;
- required RED/GREEN evidence;
- focused tests;
- integrated/full suite;
- required verifier/static checks;
- durable artifacts/receipts;
- no unauthorized scope expansion.

## 16. Safety and scope

Still forbidden without separate explicit authorization:

- protected/archive media execution;
- real-media editing/export;
- production promotion;
- provider/cloud inference or external model calls;
- model downloads/changes;
- network egress not already authorized by repository process;
- destructive cleanup;
- force push;
- hard reset;
- `git clean`;
- reflog expiration or object pruning;
- silent T1–T11 redesign;
- canonical-main writes by the Gate-3 execution root.

Source media remains immutable.

## 17. Six-Cycle iterative refinement of this orchestration design

### Cycle 1 — Authority / traceability
DeepSeek-specific authority is separated from Codex-only subagent policy. Exact candidate, reconciliation and contract references are bound.

### Cycle 2 — Implementation correctness
The scheduler uses dependency and write-collision rules, not agent-count quotas. TDD is mandatory and RED preparation can run in parallel.

### Cycle 3 — Verification / adversarial
Writer, reviewer and runtime-validator roles are separated. Candidate reports are independently checked before integration.

### Cycle 4 — Architecture / integration
One same-Gate writer controller remains the integration authority; child writers are isolated. No second concurrent root writer.

### Cycle 5 — Repository / operational readiness
Repository artifacts are durable memory; scoped instruction files and run/lane ledgers allow session replacement without reconstructing chat history.

### Cycle 6 — Strategic refinement / next frontier
The rolling frontier maximizes wall-clock throughput while preserving real dependency barriers. Static certification and runtime certification remain separate fresh-root epochs.

**Result:** design accepted for implementation planning; no broad Gate-3 redesign is required.

## 18. Success condition

This orchestration design succeeds when it produces:

1. one exact selected candidate built from `b8af3378da7c9b84a07573f5c71ca03ae86f1087`;
2. all FR-01–FR-15 statically closed or explicitly blocked with evidence;
3. independent frozen-SHA static certification;
4. one exact selected SHA eligible for the authorized runtime campaign;
5. RT-01–RT-04 attributable evidence from a fresh certification epoch;
6. no widening of Gate-3 maturity or real-media authority without later owner action.
