# Remaining-Work Rolling-Frontier Orchestration Design

**Date:** 2026-09-27  
**Status:** PROPOSED WRITTEN DESIGN — OWNER REVIEW REQUIRED  
**Design class:** Architectural orchestration / portfolio planning  
**Implementation authority:** NONE

## Intent

Reduce owner micromanagement and wall-clock time while preserving evidence discipline, Git isolation, and project authority boundaries.

The system should execute milestone-sized Goals autonomously, use broad flat subagent swarms where useful, continue past ordinary recoverable failures, durably record deferred Problems, and exploit parallel worktrees even when later convergence may be required.

The scheduler must not confuse "technically possible work" with "currently READY work."

## Chosen architecture

Use a **hybrid rolling-frontier portfolio**.

- Current readiness is derived from exact repository state and active authority.
- Long-range successor Goals are maintained as a catalog with explicit entry predicates.
- Active capacity is filled from genuinely READY Goals only.
- Goal count is adaptive.
- Overlapping branches are permitted when isolated and economically worthwhile.
- Convergence is explicit and never automatic.
- Nested delegation is not required; flat root->subagent orchestration is the default.

## Immediate portfolio

The proposed first execution epoch contains exactly three current-frontier Goals:

### O — Root-O RECERT-001 Completion
Continue existing live remediation lineage.
Do not create a sibling Root-O implementation.

### G0-R — Gate-0 V7 Recovery Continuation
Continue the existing Gate-0 recovery branch.
First reconcile Task-3 implementation/state drift; then continue the next authorized READY task.

### C — Current Candidate Convergence Analysis
Read-only.
Compare noncanonical branches, contract deltas, Problems, and stale/superseded work.
Prepare the next rolling frontier.
No merge or implementation.

O and G0-R are intended to execute concurrently where resource-safe.
C may execute concurrently with both.

## Goal runtime behavior

A Goal is not a micro-prompt.

A Goal should remain active across ordinary:
- test failures;
- review findings;
- local regressions;
- bounded environment diagnosis;
- in-scope refactors/fixes;
- re-review;
- verification reruns.

When failure occurs:
1. preserve evidence;
2. use systematic debugging;
3. form a concrete hypothesis;
4. attempt bounded repair;
5. verify;
6. resolve or defer;
7. continue unaffected READY work.

Only genuine authority, stale-input, safety, irreducible verification, or Goal-blocking conditions terminate early.

## Subagents

Default execution shape:

ROOT ORCHESTRATOR
-> flat pool of specialized subagents

The root:
- owns state and scheduling;
- assigns unique scopes;
- keeps contexts small;
- verifies child outputs;
- adjudicates conflicts;
- closes/recycles terminal agents.

Use as many subagents as there are genuinely useful independent lanes.
Do not create duplicate work merely to use capacity.

## Worktrees and overlap

Every top-level writer Goal owns an isolated branch/worktree.

Same-file modification across different root branches is allowed when:
- the capability outcomes are independently valuable;
- contracts do not create a hidden hard dependency;
- branches never write into each other's worktrees;
- overlap is recorded for later convergence.

Same-file overlap increases convergence cost but does not automatically forbid parallelism.

Within one Goal, overlapping concurrent writers are prohibited unless explicitly serialized under one owner.

## Problem model

Durable Problem records prevent repeated rediscovery.

After bounded remediation attempts, a non-goal-blocking problem may be deferred with:
- evidence;
- scope;
- impact;
- dependency consequences;
- reconsideration trigger.

Goal completion with deferred problems is valid only when the declared capability remains truthful and no critical/load-bearing blocker is hidden.

## Convergence

Parallel candidates are reconciled through an adaptive pipeline:

E — Convergence Analysis  
F — Resolution Design  
G — Challenge/Adjudication when warranted  
H — Remediation Execution  
I — Integration

Fresh contexts are favored for material semantic overlap.

Integration happens on an isolated integration branch, not canonical main.

## Successor catalog

Maintain, but do not launch until predicates are true:

- VIP-FVS / persistent-index operational integrity;
- generated real-source editorial/QC E2E;
- Gate-0 diagnostic outcome;
- Gate-1 representation/capability outcome;
- Gate-2 representative reliability/scale outcome;
- separately authorized Gate-3 protected/production activity.

## Resource rules

Keep heavy local/model/FFmpeg execution serialized at current max-one policy.
Logical roots and light analysis/test/review work may run more broadly.

Serialize:
- worktree/ref administration where required;
- shared environment mutation;
- canonical-main integration.

## Evidence/authority invariants

Never silently widen authority.

Preserve:
- exact five evidence classes;
- NOT_OBSERVED as state marker;
- source-native PTS/timebase for exact temporal work;
- no VFR frame inference from seconds x nominal FPS;
- semantic timestamps as candidate evidence only;
- source immutability;
- explicit owner authority for provider/model/protected-media/production/Gate promotion/main integration.

## Rollout design

### Epoch 1
Launch O + G0-R + C after formal execution-plan approval.

### Epoch 2
On first milestone completion, recompute frontier from current refs and C's convergence map.

### Epoch 3
Launch the next 3-6 genuinely READY capability Goals, if evidence supports that many.

### Epoch 4
Converge completed candidates using E/F/G/H/I adaptively.

### Epoch 5
Execute empirical Gate programs only after software, authority, and protocol prerequisites are frozen.

## Rejected designs

1. Immediate fixed four-root hardening wave — rejects live-state/parked-state nuance.
2. One giant finish-project Goal — too much context and ownership coupling.
3. One Problem per Goal — too much ceremony.
4. Purely serial Root-O->everything-else — leaves safe parallel capacity unused.
5. Automatic merge of green roots — ignores semantic conflict.

## Six-Cycle refinement result

1. Freshness: live refs re-fetched.
2. Coverage: all Gates, VIP-FVS, persistence, editorial/QC, convergence, empirical programs included.
3. Dependency: current frontier reduced to actual live/ready work.
4. Safety/contracts: shared invariants and authority boundaries explicit.
5. Throughput: parallel live Goals + read-only convergence outperforms both full serialization and speculative four-root launch.
6. Adversarial review: design prevents duplicate roots, hidden hard dependencies, premature Gate-3 reopening, and owner-return on ordinary failures.

## Approval gate

This document is the written architectural design.

Owner approval of this document is required before producing the formal execution plan and final Goal launchers.
