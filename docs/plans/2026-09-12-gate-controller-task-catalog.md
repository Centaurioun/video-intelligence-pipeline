# Gate Controller Task Catalog — Planning Draft

**Status:** planning-only task decomposition. No Gate 1–3 execution authorization is created by this document.  
**Use:** after Issue #12 terminal closeout, reconcile each packet against actual canonical state before turning any packet into a GitHub issue/Goal.  
**Topology:** `docs/plans/2026-09-12-multi-controller-execution-topology.md`

## 1. Task-packet rule

Each future top-level Codex controller receives one **controller Goal**: advance every currently authorized task packet in its gate to the highest legal maturity state, using rolling-frontier subagents, then stop at the first true authorization/outcome/evidence barrier.

A packet is not "10% of the project." It is an independently auditable node with explicit ownership, dependencies, stop conditions, and acceptance evidence.

Each packet must eventually carry:

```text
packet_id
gate
objective
maturity_target
dependencies
authorization_required
outcome_gate
shared_contracts
exclusive_write_paths
dependency_paths
RED command(s)
GREEN command(s)
review scopes
completion evidence
stop verdict
```

The detailed path/test commands must be filled only after the current implementation state is known. This catalog freezes the **logical decomposition**, not yet every future file path.

---

# Gate 0 Controller

## G0-00 — Terminal-state reconciliation

**Purpose:** reconcile Issue #12 output with planning assumptions.  
**Target:** current true maturity state.  
**Always first after Issue #12.**

Tasks:

- fetch final canonical SHA and Issue #12 ledger/receipt;
- determine COMPLETE vs NEEDS_WORK;
- enumerate unresolved synthetic/runtime facts;
- classify each blocker as implementation, authorization, corpus/reviewer, environment, or outcome evidence;
- update Gate-0 controller packet statuses without rewriting historical records.

## G0-10 — Residual synthetic closure

**Conditional:** only if Issue #12 ends NEEDS_WORK.  
**Target:** `M3_SYNTHETIC_READY`.

Rolling-frontier decomposition should separate residual implementation, fixtures/oracles, tests, policy/security checks, and certification whenever ownership permits.

Stop when synthetic implementation is complete or a true user/security/environment blocker remains.

## G0-20 — Real-run readiness package

**Target:** `M4_OUTCOME_GATED_READY`.  
**Does not authorize real archive/media processing.**

Prepare:

- corpus authorization checklist;
- reviewer ownership/two-reviewer readiness;
- frozen query/gold/judgment package requirements;
- retention/policy readiness;
- local model/license/smoke-feasibility checklist;
- target-machine measurement checklist;
- exact scored-run command/receipt template;
- go/no-go preflight matrix.

## G0-30 — Scored Gate-0 execution

**Target:** `M5_GATE_EVIDENCE_COMPLETE`.  
**BLOCKED until separately authorized** with real corpus/reviewer/policy scope.

Must not be scheduled merely because G0-20 is complete.

---

# Gate 1 Controller — Representation / Capability Benchmark

## G1-00 — Preregistration contract

**Target:** `M1_CONTRACTED` → `M4_OUTCOME_GATED_READY`.  
**Preparatory only until separately authorized.**

Prepare:

- exact benchmark question template;
- one-uncertainty-at-a-time rule;
- arm/capability identity schema;
- fresh source-disjoint corpus requirements;
- fixed label/evidence compatibility requirements;
- preregistration record and change-control rules.

## G1-10 — Benchmark harness skeleton

**Target:** `M2_SCAFFOLDED` / `M3_SYNTHETIC_READY` when authorized.

Prepare provider-neutral/local synthetic harnesses for:

- arm registration;
- representation-space identity;
- deterministic benchmark inputs/outputs;
- resource/failure accounting;
- synthetic evaluation and negative cases.

No real provider/model execution.

## G1-20 — Capability adapter/fake seams

Prepare interfaces and fake implementations for later named capability arms. Preserve requested vs resolved model/runtime identity. No cloud calls/model downloads.

## G1-30 — Policy/retention/egress benchmark matrix

Prepare eligibility and failure tests so later cloud/local arms cannot silently bypass policy. This packet may overlap G1-10/G1-20 if paths/interfaces are disjoint and frozen.

## G1-40 — Synthetic benchmark certification

Certify that the preparatory harness is deterministic, source-disjoint, policy-aware, and ready for preregistered execution.

**Target:** `M4_OUTCOME_GATED_READY`.

## G1-50 — Actual benchmark execution / promotion

**Target:** `M5_GATE_EVIDENCE_COMPLETE`.  
**BLOCKED until:**

- valid Gate-0 evidence exists;
- Gate-1 preregistration is frozen;
- user explicitly authorizes the named benchmark/corpus/provider/model/network scope.

No winner selection may occur before this packet.

---

# Gate 2 Controller — Reliability / Scale

## G2-00 — Capacity/fault question contract

**Target:** `M1_CONTRACTED`.

Define measurable capacity/recovery questions without presupposing a queue, vector DB, cache, scheduler, or Drive materializer.

## G2-10 — Synthetic fault-injection harness

**Target:** `M2_SCAFFOLDED` / `M3_SYNTHETIC_READY` when authorized.

Prepare deterministic fixtures for:

- interruption;
- restart/resume;
- stale input/change detection;
- retry/backoff semantics;
- partial failure;
- cache/projection invalidation;
- recovery evidence.

## G2-20 — Measurement harness

Prepare instrumentation for throughput, capacity, restart/recovery latency, memory/disk pressure, and failure accounting without adopting scale infrastructure.

## G2-30 — Mechanism decision matrix

Prepare evidence-to-action rules for optional future mechanisms such as queueing, durable event projection, vector persistence, cache, proxy lifecycle, lease/backoff, or Drive materialization.

The matrix must say **what measured deficit would justify each mechanism**.

## G2-40 — Synthetic reliability certification

Verify that the measurement/fault harness can identify a need without embedding the solution.

**Target:** `M4_OUTCOME_GATED_READY`.

## G2-50 — Measured reliability/scale experiment

**Target:** gate evidence sufficient to justify or reject specific scale mechanisms.  
**BLOCKED until:** prerequisite workflow/corpus and measurement authorization exist.

## G2-60 — Scale mechanism adoption

**Outcome-gated.** Implement only mechanisms actually justified by G2-50 evidence. It is invalid to schedule this packet simply because Gate 2 planning exists.

---

# Gate 3 Controller — Editing / QC

## G3-00 — Candidate-to-edit typed contract

**Target:** `M1_CONTRACTED`.

Freeze the boundary:

`semantic candidate → source-native refinement → measured source PTS/frame interval → human decision → edit plan → render → QC`.

Do not allow semantic/model timestamps to authorize cuts.

## G3-10 — Synthetic source-native timing/refinement fixtures

**Target:** `M2_SCAFFOLDED` / `M3_SYNTHETIC_READY` when authorized.

Prepare VFR/PTS/frame fixtures, boundary/round-trip cases, and deterministic mapping tests independent of protected media.

## G3-20 — Human editorial decision records

Prepare fake/reviewed decision records proving that technical refinement and editorial choice remain distinct evidence steps.

## G3-30 — Edit-plan/timeline interchange contract

Prepare reversible interfaces and synthetic round-trip tests. OTIO/Premiere/FFmpeg remain candidates, not frozen winners, unless later evidence promotes one.

## G3-40 — Render/QC acceptance harness

Prepare technical QC and editorial QC assertion shapes, source/output mapping requirements, negative cases, and deterministic synthetic verification.

## G3-50 — Synthetic editing round-trip certification

Certify candidate→refinement→decision→plan→synthetic render/QC semantics without protected media.

**Target:** `M3_SYNTHETIC_READY` or `M4_OUTCOME_GATED_READY`.

## G3-60 — Real-media editing/export execution

**BLOCKED until separately authorized** for protected/real source media and the chosen toolchain. No preparatory packet authorizes this work.

---

# Portfolio Integrator Packets

## P-00 — Freeze/backup

Create and verify post-Issue-12 SHA/tag/bundle freeze before multi-controller activation.

## P-10 — Authorization matrix

Record which packets are `AUTHORIZED`, `PLANNING_ONLY`, `OUTCOME_GATED`, or `FORBIDDEN`.

## P-20 — Shared-contract ownership freeze

Assign one owner per shared contract per epoch before concurrent controllers start.

## P-30 — Two-controller pilot

Start only two controller Goals with a global 16–24 useful-child budget; measure throughput/rework.

## P-40 — Pilot disposition

Classify pilot:

- `PROMOTE_TO_3_CONTROLLERS`
- `PROMOTE_TO_4_CONTROLLERS`
- `KEEP_2_CONTROLLERS`
- `ROLL_BACK_TO_SINGLE_CONTROLLER`

based on actual wall-clock improvement, rework, stale-base rate, integration backlog, and reliability.

## P-50 — Expanded portfolio execution

If promoted, allocate global 24–48 useful-child capacity across 3–4 controllers according to ready frontier and critical path. Per-controller limits are adaptive rather than equal quotas.

---

# Recommended execution order

Logical dependencies are not the same as wall-clock scheduling. After authorization, the portfolio may overlap independent packets:

```text
P-00 backup
   ↓
P-10 authorization + P-20 shared-contract freeze
   ↓
P-30 two-controller pilot
   ├── Gate-0 residual/readiness packets as applicable
   └── Gate-3 synthetic prep OR Gate-1 prep (whichever is authorized and most disjoint)
   ↓
P-40 pilot disposition
   ↓
optional expansion
   ├── Gate-1 preparatory packets to M4
   ├── Gate-2 preparatory packets to M4
   ├── Gate-3 preparatory packets to M3/M4
   └── Gate-0 readiness/evidence work under its own authorization
```

Outcome-gated packets (`G0-30`, `G1-50`, `G2-50/60`, `G3-60`) remain hard stops until their evidence/authorization conditions are satisfied.

# Final planning principle

The controller Goal is not "finish the gate at all costs." It is:

> **Advance every authorized, dependency-safe packet in this gate as far as the evidence permits, using continuous rolling-frontier parallelism; persist everything; stop cleanly at true authorization/outcome gates rather than inventing missing evidence.**

This makes it safe to run several top-level Codex instances concurrently while still moving the broad bulk of the project toward high maturity.