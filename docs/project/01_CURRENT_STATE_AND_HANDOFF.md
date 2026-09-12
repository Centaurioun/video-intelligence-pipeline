# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent post-run reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Current reconciliation anchor:** canonical `main@57fc65311d2cdf96a1f4b78b9a97c52d31a0c752` remained unchanged during Pilot 1; Pilot evidence branch observed through `f545d24c7cd5271319383cb2c255caaf854e3bad` before reconciliation documentation refreshes  
**Detailed reconciliation:** `docs/audits/2026-09-13-post-pilot1-terminal-reconciliation.md`  
**Technical authority:** current verified repository evidence and explicit user authorization override this summary

---

## 1. Current Project State

Gate-0 T00–T11 local/synthetic implementation remains:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

Gate-0 implementation maturity remains:

`M3_SYNTHETIC_READY`

This is synthetic implementation readiness only. Real Gate-0 archive/corpus outcome evidence, model feasibility, provider behavior, archive-scale performance, and real process-boundary behavior are not established.

The first bounded two-controller orchestration experiment (Pilot 1 / Issue #15) has now terminated with:

`PILOT_1_NEEDS_WORK`

Measured topology disposition:

`KEEP_2_CONTROLLERS`

Do **not** expand to three controllers yet.

---

## 2. Pilot 1 Terminal Evidence

### Independently verified from GitHub

- canonical `main` stayed at `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752` during Pilot 1;
- remote Pilot branch exists at `pilot-1/issue15-20260913@f545d24c7cd5271319383cb2c255caaf854e3bad`;
- durable run evidence exists under `docs/portfolio-runs/run-20260913-issue15-pilot1/` on that branch;
- `PILOT_BASE_SHA = 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`;
- Controller A candidate: `f772fc41cdeb4ec19ff2a46a0f2362d31b7172e3`, receipt binding `228a21746e4b2bf0709c3f27fa916642f7def3ea`;
- Controller B candidate: `94114153d88660e7054cf750ee30090cc3b66397`, receipt binding `1efcf1b0a3f18d7093484c4ffc517e68abd8589b`;
- fresh recertification target: `da0eaa57e453a953bfdc2353288b1f032f875ba6`;
- fresh recertifier A: PASS;
- fresh recertifier B: NEEDS_WORK;
- fresh recertifier C: PASS within its assigned scope;
- `CERTIFIED_CANDIDATE_SHA`: not established;
- terminal disposition commit / `CLOSEOUT_HEAD_SHA`: `324d4464bf06263a3648c52962690caedabadfe6`;
- later Pilot bookkeeping/remote head: `f545d24c7cd5271319383cb2c255caaf854e3bad`.

Do not relabel the recertification target or later bookkeeping SHA as a certified candidate.

### MATCHED to committed Pilot evidence

Committed Pilot evidence records:

- single-controller comparator: 3 useful children;
- two-controller characterization: 6 useful children;
- corrected threaded rerun: approximately `0.025204 s` for 3 children and `0.025227 s` for 6 children, with overlap observed in the separate threaded experiment;
- ready frontier: 1 vs 2;
- integration backlog high-water: 0 vs 1;
- injected recovery latency: `0.012534 s`;
- zero remaining stale-base conflicts after remediation;
- zero semantic conflicts;
- zero rejected/parked candidates;
- one of one permitted Issue #15 remediation generations consumed.

These measurements were not re-executed by this GitHub-only reconciliation and therefore remain `MATCHED`, not newly `MEASURED` here.

---

## 3. Remaining Pilot-1 Blocker

### P1-B1 — committed concurrency fixture is not reproducible

Fresh recertifier B verified that the corrected identity, shared-contract bindings, Controller A/B path ownership, deterministic integration, stale-base handling, and static hygiene are acceptable.

The remaining blocker is narrower:

- `controllers/B/synthetic_characterization.py --mode two` remains sequential;
- the corrected overlap result was produced by a separate threaded/barrier experiment recorded in remediation evidence;
- therefore the claimed corrected concurrent measurement is not reproducible directly from the committed immutable artifact.

The accepted resolution space is bounded: either commit a deterministic synchronized fixture and rerun/record the required measurement, or withdraw the corrected concurrency/topology claim. Because Issue #15 exhausted its remediation budget, any further correction requires a **new bounded Goal**.

Do not reopen the full Pilot-1 architecture, Gate-0 implementation, or Controller A cone without direct evidence that broader replay is required.

---

## 4. Topology Disposition

Current evidence supports:

`KEEP_2_CONTROLLERS`

It does **not** support:

`EXPAND_TO_3_CONTROLLERS`

The two-controller result is promising but not yet certifiable as a reproducible orchestration measurement because of P1-B1. Four-controller expansion is not in scope.

`docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` remains current at the architectural level; no topology redesign is required by this terminal result.

---

## 5. Immediate Next Action

Do not start a three-controller experiment.

Do not perform an unrecorded second Issue #15 remediation generation.

The next process step is a compact `superpowers:writing-plans` continuation against fresh repository state for a **new bounded Pilot-1 reproducibility-closure task**.

That planning task should determine the minimum safe continuation needed to:

1. make the Controller B two-controller concurrency characterization reproducible from a committed executable fixture;
2. preserve deterministic task accounting and recovery evidence;
3. rerun only the measurement/evidence surfaces actually invalidated by the fixture correction;
4. run fresh certification sufficient to establish a terminal Pilot-1 COMPLETE or NEEDS_WORK disposition;
5. retain exactly two controllers unless later measured evidence separately justifies expansion.

The new plan should not assume that the entire Pilot must be replayed. If a broader replay is technically necessary, it must state why from dependency/evidence analysis.

A new execution continuation requires explicit current user authorization after the plan/Goal is prepared.

---

## 6. Current Authorization Boundary

Current state does not authorize:

- real/protected archive/media execution;
- model downloads;
- provider/cloud calls;
- external product/runtime network egress;
- Gate 1–3 execution;
- real-media editing/render/export;
- production promotion;
- destructive cleanup;
- three- or four-controller expansion;
- canonical-main integration of the Pilot branch.

The next bounded continuation is planning-only until separately activated.

---

## 7. Important Current Unknowns

Still `NOT_OBSERVED` or not experimentally established:

- actual required Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` child process-boundary execution;
- real Gate-0 archive/corpus outcome;
- real local semantic-model feasibility/inference;
- provider/cloud behavior;
- heavy local-process contention under representative workloads;
- archive-scale performance;
- production integration behavior;
- three-controller accepted-throughput benefit;
- four-controller accepted-throughput benefit.

Do not infer these from synthetic Pilot evidence.

---

## 8. Fresh-Session Rule

A fresh agent should:

1. read `AGENTS.md`;
2. read `docs/INDEX.md`;
3. read `docs/project/00_PROJECT_CHARTER.md`;
4. read this file;
5. read `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
6. read `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
7. inspect `docs/audits/2026-09-13-post-pilot1-terminal-reconciliation.md`;
8. inspect the Pilot-1 disposition and fresh recertifier-B memo on `pilot-1/issue15-20260913` when relevant;
9. then verify mutable/current claims against GitHub/repository state before acting.

ChatGPT Project-uploaded files remain bootstrap/orientation copies only.
