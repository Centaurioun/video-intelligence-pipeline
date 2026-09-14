# Gate-3 Selected-Candidate Execution Authorization

**Date:** 2026-09-14  
**Status:** OWNER-AUTHORIZED  
**Gate:** Gate 3 — Editing / QC  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Final reconciliation:** `79b8b5262d0aeee26944e651832eac31c7457765`  
**Selected implementation base:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Selected branch:** `experiment/gate3-selected-candidate-v1`  
**Starting maturity:** `M1_CONTRACTED`

## 1. Owner decision

The owner authorizes implementation of the final reconciliation's `COMBINE_COMPATIBLE` construction.

Authorized construction:

1. create `experiment/gate3-selected-candidate-v1` from Candidate A implementation SHA `b8af3378da7c9b84a07573f5c71ca03ae86f1087`;
2. retain Candidate A as the full-system substrate;
3. implement canonical repairs FR-01 through FR-15;
4. use Candidate B only according to the final adopt/adapt/test-only/reject map;
5. use a fresh DeepSeek Harness root as the Gate-3 implementation controller;
6. aggressively delegate genuinely independent bounded work to separate-context subagents;
7. use isolated temporary worktrees/branches or exclusive file ownership for writer children;
8. preserve all durable run/lane evidence in Git-backed artifacts;
9. perform independent frozen-SHA static certification after integration;
10. after successful static certification, start a fresh runtime-certification root and execute `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-runtime-certification.md` (RT-01 through RT-04) on synthetic/local inputs.

## 2. Explicitly authorized writes

Within the selected candidate and its temporary child lanes, authorization covers only the code/tests/schemas/scripts/fixtures/documentation required to close FR-01–FR-15 and produce the selected-candidate evidence/receipts.

Authorized repository areas may include:

- `src/gate3/**`
- `tests/gate3/**`
- `schemas/gate3/**`
- Gate-3-specific `scripts/**`
- Gate-3 synthetic fixture recipes/metadata
- `docs/gates/gate3/**`
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/**`
- the selected-candidate design/plan/provenance artifacts explicitly named by the execution contract.

Shared/canonical contracts are read-only unless a later explicit owner authorization says otherwise.

## 3. Candidate-B boundaries

Binding categories from final reconciliation:

- DIRECT: 2 contributions;
- ADAPT: 4 contributions;
- TEST_ONLY: 3 contributions;
- REJECT: 3 contributions.

No lane may convert TEST_ONLY or REJECT material into canonical authority code without a recorded controller ruling and explicit owner escalation if higher authority would be widened.

## 4. Runtime authorization

RT-01–RT-04 are conditionally authorized **only after**:

- FR-01–FR-15 are integrated;
- the exact selected SHA is frozen;
- full static suites/checks are green;
- independent static certification is acceptable.

Runtime scope is synthetic/local only. No protected/archive media is authorized.

The runtime validator is not authorized to patch failures. It records evidence and stops.

## 5. Non-authorizations

This authorization does not permit:

- protected/archive media execution;
- real-media editing or export;
- production promotion;
- provider/cloud inference;
- model downloads or model changes;
- external network egress for model/provider work;
- Gate promotion;
- weakening T1–T11;
- changing canonical evidence classes;
- modifying source media;
- direct writes to canonical `main` by the Gate-3 execution controller;
- destructive Git operations.

## 6. Executor and concurrency

Preferred writer controller: `DEEPSEEK_HARNESS`.

Exactly one active same-Gate writer controller is permitted at a time.

Subagents are encouraged aggressively for genuinely independent work. Writer children require exclusive writable paths or isolated temporary child worktrees. The root alone integrates accepted work into the selected candidate.

Heavy local FFmpeg/runtime concurrency remains one lease at a time under current resource authority.

## 7. Stop conditions

The implementation root stops and records a blocker when:

- current authority is contradictory or unavailable;
- the selected base/ref cannot be verified;
- required Harness delegation capability is unavailable and the task cannot be safely completed under the authorized design;
- a task would require widening Gate-3 architecture/T1–T11;
- a task would require protected media/provider/model authority;
- all authorized READY work is exhausted.

Normal technical failures inside an authorized repair use systematic debugging and bounded remediation; they are not automatic owner questions.
