# Software Architecture Completion — Torrent-Orchestrated Autonomous Root Program

**Status:** PROPOSED DESIGN — OWNER REVIEW REQUIRED BEFORE EXECUTION-PLAN / GOAL-PROMPT GENERATION  
**Date:** 2026-09-25  
**Canonical design anchor:** `main@72c71b7474968fa2dc88ecf9145489226a4cc986`  
**Planning branch:** `planning/software-architecture-torrent-completion-v1`  
**Program scope:** remaining software / architecture completion only  
**Executor target:** DeepSeek Harness roots with aggressive dependency-safe subagent delegation  
**Canonical-main integration authority:** NOT CREATED by this document  
**Gate promotion authority:** NONE  
**Protected/archive-media authority:** NONE  
**Provider/model-call authority:** NONE  
**Production render/export authority:** NONE  

---

## 0. Design purpose

This document defines the final major **software-construction chapter** of the Video Intelligence Pipeline before the project changes emphasis from building the program to evaluating, benchmarking, scaling, and refining it.

The program deliberately separates two questions:

1. **Software completeness:** are the local/synthetic/runtime contracts, adapters, orchestration paths, reliability mechanisms, editorial/QC pipeline, verifiers, schemas, tests, and cross-component interfaces implemented and integrated coherently for the current charter?
2. **Empirical/scientific completeness:** which representation/model/provider is superior, how retrieval performs on the real archive, how the system scales under real workload, and whether production/protected-media execution is justified.

This program addresses **only the first question**.

A successful terminal state therefore does **not** mean:

- Gate 0 diagnostic superiority has been proven;
- a Gate 1 representation/model winner has been selected;
- archive-scale Gate 2 reliability/scale evidence exists;
- protected-media Gate 3 validation has occurred;
- production export/render is authorized;
- any Gate is promoted.

A successful terminal state means:

> The current-charter software architecture is implemented, internally integrated, fail-closed at its authority/evidence boundaries, tested under its authorized local/synthetic/generated-media envelope, and has no known load-bearing software gap that must be closed before the project moves into empirical benchmark/scale/refinement work.

---

## 1. Governing repository authority

All roots created from this design remain subordinate to the normal repository authority order:

```
explicit current owner authorization
> current governing repository process/contracts
> this approved design
> future approved implementation plan
> exact Goal/task packet
> root/controller ruling
> child implementation choice
```

The program must read and obey, at minimum:

- `AGENTS.md`;
- `docs/INDEX.md`;
- `docs/project/00_PROJECT_CHARTER.md`;
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`;
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`;
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`;
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`;
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`;
- `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`;
- current canonical contracts/evidence/temporal rules referenced by `AGENTS.md`.

This design **uses** the repository's existing torrent/rolling-frontier architecture. It does not replace it.

Where older project handoff text describes pre-Execution-Portfolio topology or stale Gate frontiers, current verified Git state and newer governing overlays win.

---

## 2. Verified starting point

At design time, canonical main is:

```
72c71b7474968fa2dc88ecf9145489226a4cc986
```

This main includes the owner-authorized integration of:

### Root G — real-source editorial contract closure

Final source branch head:

```
3bd32ee2d4b61417ef5a401f1ba88e4004416c63
```

Status at integration:

```
ROOT_G_CODE_EVIDENCE_BOUNDARY_STATUS=INTEGRATION_READY
```

Root G closes the measured temporal/evidence-digest/revision-binding boundary for the real-source preparation path at the code/evidence level.

### Root H — workspace source-authority verifier

Final source branch head:

```
3af399056cf8015da70f69d850ac0688c2a85bb2
```

Status at integration:

```
ROOT_H_WORKSPACE_AUTHORITY_VERIFIER_STATUS=INTEGRATION_READY
```

Root H replaces the stale fixed Gate-0-only source allowlist with local-Git-derived owner/admin authority resolution.

The G+H integration was staged through an isolated integration branch and merged to canonical main as:

```
72c71b7474968fa2dc88ecf9145489226a4cc986
```

The combined mainline delta was verified as the exact expected 13 paths with the final G/H blobs preserved.

### Historical execution roots retained as read-only salvage/evidence sources

Current historical execution roots include:

- A: `execution/execution-portfolio-20260924-v1/g0-rev18`
- B: `execution/execution-portfolio-20260924-v1/semantic-core`
- C: `execution/execution-portfolio-20260924-v1/multisource-operational-path`
- D: `execution/execution-portfolio-20260924-v1/editorial-pipeline`
- E: `execution/execution-portfolio-20260924-v1/gate1-framework`
- F: `execution/execution-portfolio-20260924-v1/gate2-reliability`

These are **not** automatically continuation bases for the new roots.

The new program starts from current canonical main and treats A–F as:

```
READ_ONLY_SALVAGE_AND_EVIDENCE_SOURCES
```

A new root must determine, from actual current code:

- what already exists on main;
- what an old root adds uniquely;
- what is obsolete under current contracts;
- what can be reused byte-for-byte;
- what requires adaptation;
- what must be rejected.

Blind branch continuation, wholesale cherry-pick, or historical-context inheritance is prohibited.

---

## 3. Program topology — five builders, one integrator, one cold closer

The remaining software chapter is decomposed into seven milestone Goals:

```
BUILDERS:
  I  Gate-0 Runtime Software Closure
  J  Gate-1 Framework Mainline Closure
  K  Semantic + Multi-Source Operational Closure
  L  Gate-2 Reliability Software Completion
  M  Editorial / Render / QC Software Closure

CONVERGENCE:
  N  Software Torrent Integrator

COLD CLOSURE:
  O  Cold Final Software Closure
```

The design is intentionally **not** seven simultaneous roots.

Initial rolling frontier:

```
I ───────────────┐
J ───────────────┤
K ──────┐        │
M ──────┼────────┼──> N ──> O
        │        │
        └─> L ───┘
```

Interpretation:

- I, J, K, and M may begin concurrently after bootstrap/authority packets are frozen.
- L is **not launched** in the initial wave. It begins only after K has produced an immutable terminal milestone SHA and compact handoff.
- N begins only after I/J/K/L/M have immutable terminal candidate identities and handoffs.
- O begins only after N produces one immutable integrated software candidate.

The dependency graph, not alphabetic naming or completion time, controls integration order.

---

## 3A. Program identity and user-visible launch sequence

Proposed program identity:

```
software-architecture-completion-20260925-v1
```

Final branch/Goal names are frozen only in the later implementation/orchestration plan, but the intended naming family is:

```
I  root-i-gate0-runtime-software-closure
J  root-j-gate1-framework-mainline-closure
K  root-k-semantic-multisource-operational-closure
L  root-l-gate2-reliability-software-completion
M  root-m-editorial-render-qc-software-closure
N  root-n-software-torrent-integrator
O  root-o-cold-final-software-closure
```

The owner-facing execution sequence is deliberately simple:

```
INITIAL WAVE:  launch I + J + K + M
K TERMINAL:    launch L
I/J/K/L/M terminal: launch N
N terminal:    launch O
O terminal:    owner decides canonical-main integration
```

Portfolio/worktree bootstrap, exact task-packet creation, and any serialized worktree administration are **setup operations**, not extra user-facing product Goals. They must not create an eighth pseudo-Goal or require the owner to supervise micro-steps.

---

## 4. Why these five builder boundaries are natural

The five builders are capability/dependency partitions, not equal-size token partitions.

### I owns Gate-0 software/runtime closure

I concentrates code required to make the Gate-0 software/runtime path complete under current approved authority without crossing into the later empirical outcome chapter.

It must not become a hidden real benchmark or provider activity root.

### J owns Gate-1 benchmark-framework software closure

J completes/integrates the machinery required to express, run synthetically, seal, compare, verify, and account for future representation/capability benchmarks.

It does **not** select a real winner.

### K owns the operational semantic/multi-source path

B and C are intentionally combined because their mainline value forms one operational chain:

```
persistent local semantic lifecycle
-> retrieval adapter
-> source adapter
-> resumable multi-source coordination
-> CLI / operational behavior
```

Separating B and C into concurrent new writers would create unnecessary overlap in `src/vip_fvs/**` and tests.

### L owns reliability/recovery software

L continues the reliability software chapter after K has produced the current operational substrate.

The historical F root already accepted Tasks 1–5 and recorded Tasks 6–11 as not started. L is therefore a natural completion root rather than a new unrelated design.

### M owns editorial/render/QC software

M reconciles the historical generalized editorial path with current main, especially the Root-G temporal/evidence contracts.

It must not reimplement Root G or weaken its measured-time/evidence-digest boundary.

---

## 5. Root I — Gate-0 Runtime Software Closure

### 5.1 Mission

Complete the remaining **software/runtime** capability needed for the current Gate-0 architecture while preserving the strict distinction between:

- local/synthetic/runtime preparation;
- future diagnostic outcome measurement;
- separately authorized live/provider-shaped or signed runtime probes.

### 5.2 Required first action: gap-first salvage

I must compare current main against relevant A / Gate-0 Revision-18 history and classify candidate assets:

```
ALREADY_MAINLINE
REUSABLE_AS_IS
REUSABLE_WITH_ADAPTATION
OBSOLETE
CONFLICTS_WITH_CURRENT_AUTHORITY
NEWLY_REQUIRED
```

No implementation begins until this map is durable.

### 5.3 Software outcomes

Subject to the final approved plan, I should close the code-side/runtime-side surfaces necessary for:

- deterministic Gate-0 runtime/preflight behavior;
- current C²/runtime-policy representation that is already architecturally authorized;
- fail-closed egress/runtime evidence handling under the currently permitted local/synthetic envelope;
- source/runtime identity binding;
- deterministic verifier/reporting behavior;
- generated/synthetic fixtures and test harnesses required to prove software behavior;
- restart/repeatability behavior that belongs to Gate-0 software rather than later Gate-2 scale evidence;
- machine-readable named refusal/error behavior where currently specified;
- removal or explicit retirement of stale alternate code paths that would let software bypass current authority.

### 5.4 Hard exclusions

I may not infer authority for:

- protected/archive media;
- scored/held-out real diagnostic evaluation;
- live signed provider probe where a separate authorization is required;
- provider/cloud model calls;
- model/checkpoint downloads;
- Gate-0 promotion;
- changing the canonical evidence taxonomy;
- weakening source-native PTS/timebase rules.

### 5.5 Expected ownership family

Final exact paths are frozen later in the implementation plan/task packet.

Conceptually I owns only Gate-0-local product surfaces, such as:

- `src/gate0/**`;
- `schemas/gate0/**`;
- `tests/gate0/**`;
- Gate-0-specific verifier/config surfaces explicitly assigned to I.

Root H's general workspace verifier is read-only to I unless a later produced-contract delta is explicitly reconciled by N/O.

### 5.6 Terminal condition

I is terminal when:

- all plan-authorized Gate-0 software tasks are complete or explicitly deferred as non-blocking;
- no load-bearing software defect remains in I's declared capability;
- tests/static checks appropriate to the software envelope pass;
- any future live/empirical step is clearly represented as **not executed / not authorized** rather than simulated;
- final whole-root verification is durable;
- a compact milestone handoff binds exact SHA, changed paths, interfaces, tests, open problems, and produced contract deltas.

---

## 6. Root J — Gate-1 Framework Mainline Closure

### 6.1 Mission

Integrate/complete the **software framework** required for future representation/capability benchmarking, without conducting the real benchmark or selecting a winner.

### 6.2 Historical E state

Historical Root E records:

```
GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS
```

and reports full Gate-1 synthetic framework verification.

Therefore J is explicitly **not** authorized to rewrite Gate 1 from scratch.

Its first job is to compare E against current main and current contracts.

### 6.3 Software outcomes

J should reconcile into a current-main-native framework the still-valid components for:

- typed capability descriptors;
- material/identity/treatment-axis classification;
- benchmark stage envelopes;
- frozen source/split contracts;
- label/evaluation leakage firewall;
- ranking/recomputation contracts;
- frozen population/accounting;
- artifact registry/manifest semantics;
- independent synthetic verification;
- fail-closed mode guards;
- deterministic machine-readable errors/refusals;
- synthetic round-trip fixtures and test oracles.

### 6.4 Historical E deltas

The gap-first analysis must explicitly re-evaluate historical E deltas, including:

- E-DELTA-1 — typed/frozen error-code vocabulary;
- E-DELTA-2 — stale workspace-verifier allowlist;
- E-DELTA-3 — descriptor field classification / treatment-axis semantics.

Current-main implications:

- E-DELTA-2 may already be superseded by Root H and must not be blindly reimplemented.
- E-DELTA-1 and E-DELTA-3 must be checked against current E head and current main; only real remaining gaps enter implementation.
- historical decisions remain provenance; J may not erase or rewrite them.

### 6.5 Hard exclusions

J may not:

- call real providers/models;
- download models;
- declare a capability/model winner;
- claim real scientific validity;
- promote Gate 1;
- silently alter Gate-0 or Gate-2 contracts.

### 6.6 Expected ownership family

Conceptually:

- `src/gate1/**`;
- `schemas/gate1/**`;
- `tests/gate1/**`;
- Gate-1-specific configuration only if justified by the approved plan.

Shared vip_fvs/Gate-0/Gate-2 surfaces are read-only unless a produced contract delta is recorded for N/O.

### 6.7 Terminal condition

J is terminal when the future benchmark software framework is coherent on current main, its synthetic/generated test envelope is verified, and all real-outcome/winner claims remain explicitly outside scope.

---

## 7. Root K — Semantic + Multi-Source Operational Closure

### 7.1 Mission

Produce one coherent current-main operational subsystem for local semantic retrieval and resumable multi-source processing.

### 7.2 Historical sources

K consumes B and C as read-only salvage/evidence sources:

- B: semantic core / persistent local semantic lifecycle;
- C: multi-source operational path / resumable operations / source-policy recheck.

K must not assume either historical branch can be integrated wholesale.

### 7.3 Software outcomes

The final plan should converge, where still required, the code for:

- persistent local semantic index lifecycle;
- source revision / identity preservation in indexed locations;
- deterministic local semantic query behavior;
- retrieval adapter contracts;
- source adapter contracts;
- resumable multi-source coordination;
- per-source accounting and failure isolation;
- source policy recheck at the correct lifecycle points;
- CLI/operational entrypoints;
- deterministic restart/resume semantics that are part of the operational API rather than Gate-2 scale claims;
- compatibility with Root G real-source preparation contracts;
- compatibility with Root H workspace authority.

### 7.4 Heavy-resource restraint

K is a software closure root, not an archive benchmark.

Prefer:

- synthetic/generated fixtures;
- tiny local fixtures already authorized;
- mocked/stubbed model boundaries where the contract allows;
- deterministic persistence tests.

Do not infer authorization for:

- model download;
- provider call;
- protected archive indexing;
- large archive indexing;
- concurrent heavy MPS/GPU/FFmpeg workloads beyond current resource authority.

### 7.5 Expected ownership family

Final exact ownership is plan-defined, but conceptually includes the operational semantic/multi-source surfaces such as:

- `src/vip_fvs/local_semantic.py`;
- `src/vip_fvs/retrieval_adapter.py`;
- `src/vip_fvs/source_adapter.py`;
- `src/vip_fvs/coordinator.py`;
- relevant `src/vip_fvs/cli.py` sections or an explicitly isolated entrypoint;
- `experiments/persistent_local_index/**` only where still part of current product evidence/implementation and explicitly retained;
- tightly scoped associated tests/fixtures.

### 7.6 Dependency exported to L

K's terminal handoff must expose an immutable operational milestone identity that L can consume.

At minimum:

```
K_TERMINAL_SHA
K_PUBLIC_INTERFACE_DIGEST_OR_EQUIVALENT
K_CHANGED_PATHS
K_RELIABILITY_RELEVANT_ENTRYPOINTS
K_TEST_ENTRYPOINTS
K_OPEN_PROBLEMS
K_PRODUCED_CONTRACT_DELTAS
```

L's behavior-changing writer phase must not start from a guessed or moving K interface.

### 7.7 Terminal condition

K is terminal when the local semantic + multi-source operational chain is coherent, resumable at the software-contract level, source/provenance safe, and exposes a frozen interface suitable for Gate-2 reliability completion.

---

## 8. Root L — Gate-2 Reliability Software Completion

### 8.1 Mission

Complete the remaining **reliability/recovery software machinery** needed before later real scale/reliability measurement.

### 8.2 Dependency

L is a hard consumer of K's terminal milestone.

L is deliberately **not launched** before K finishes. Its Goal starts only after K has produced an immutable terminal handoff:

```
L_GOAL_START_REQUIRES=K_TERMINAL_SHA
```

If K produces a contract delta affecting L, L binds that final accepted delta rather than an earlier assumption.

### 8.3 Historical F state

Historical Root F accepted Tasks 1–5 and explicitly recorded Tasks 6–11 as not started.

The accepted F frontier includes software for:

- reliability domain contracts;
- preregistration;
- measurement accounting;
- deterministic workload definitions;
- Root-C/operational observation boundary.

L must salvage these only after checking compatibility with current K/main.

### 8.4 Remaining software chapter

Subject to the approved plan, L completes the remaining reliability software areas corresponding to the historical F frontier, including:

- deterministic fault/recovery injection contracts;
- second-writer / writer-lock behavior;
- partial append / commit / manifest recovery cases;
- restart/reopen/idempotency behavior;
- reasoned `NOT_OBSERVED` availability without swallowing genuine mismatch;
- decision/reducer logic that maps measured evidence to disposition without inventing evidence;
- reliability bundle/manifest production;
- independent bundle verification/recomputation;
- mechanism-eligibility representation without prematurely adopting infrastructure;
- repeatable synthetic/local recovery verification;
- final Gate-2 software verifier path.

### 8.5 Root-G accepted reliability residual

L must explicitly ingest the Root-G residual:

```
REVIEW_BUNDLE_CONFLICT_PARTIAL_ARTIFACT
```

Current disposition:

```
ACCEPTED_RELIABILITY_RESIDUAL
ROUTE=GATE_2_RESTART_RECOVERY_IDEMPOTENCY_STUDY
```

L must determine whether current software-completion scope can close it using authorized synthetic/local recovery semantics.

If closing it would require real workload evidence or architecture outside L's scope, it remains explicitly deferred to the empirical Gate-2 chapter.

### 8.6 No infrastructure preselection

L may not adopt or justify, merely by coding:

- Redis;
- Kafka;
- external ANN/vector service;
- distributed scheduler;
- persistent model daemon;
- multi-writer production service;
- other scale infrastructure.

Infrastructure adoption remains evidence-gated by later measured workload/reliability outcomes.

### 8.7 Expected ownership family

Conceptually:

- `src/gate2/**`;
- `schemas/gate2/**`;
- `tests/gate2/**`;
- Gate-2-local config only if justified.

K operational surfaces are read-only after K terminal unless an explicit produced-contract delta is routed through N/O.

### 8.8 Terminal condition

L is terminal when all software-side reliability/recovery mechanisms required by the current plan are implemented and synthetically/local deterministically verified, while archive-scale reliability/scale outcome remains explicitly `NOT_OBSERVED`.

---

## 9. Root M — Editorial / Render / QC Software Closure

### 9.1 Mission

Complete the generalized editorial decision -> plan -> safe render/QC **software** path and reconcile historical D work with current Root-G contracts.

### 9.2 Historical D source

D is read-only salvage/evidence.

M first identifies:

- unique D behavior absent from current main;
- D behavior superseded by later FVS/G work;
- interfaces that need adaptation to current measured temporal authority;
- tests still useful as regressions.

### 9.3 Software outcomes

Subject to the final plan, M should close:

- explicit human-decision binding;
- revision/versioned edit-plan semantics;
- source/refinement attribution;
- safe render-plan construction;
- non-production render/QC contracts;
- receipt/QC/provenance binding;
- deterministic generated-media or synthetic render verification;
- resumable editorial workflow where part of the existing architecture;
- compatibility with Root G's measured PTS/timebase/evidence-digest rules.

### 9.4 Root-G protected surfaces

M must treat Root G's final measured temporal/evidence contract as authoritative.

M must not silently weaken or duplicate:

- `real_source_service` measured-time selection;
- persisted refinement evidence-digest binding;
- revision binding;
- exact timebase/PTS authority.

If M discovers a genuine need to change a Root-G protected surface, it records:

```
PRODUCED_CONTRACT_DELTA
```

and leaves global reconciliation to N/O unless the future exact M task packet explicitly grants that surface.

### 9.5 Hard exclusions

M may not:

- process protected/archive media;
- conduct real production rendering;
- authorize export;
- claim visual/audio editorial quality without observation;
- promote Gate 3.

### 9.6 Expected ownership family

Conceptually:

- `src/gate3/**` where current architecture still uses it;
- `src/vip_fvs/editorial_plan.py`;
- `src/vip_fvs/human_decision.py`;
- `src/vip_fvs/refinement_adapter.py`;
- safe local/non-production preview/QC/receipt surfaces not exclusively owned by G;
- associated schemas/tests.

Exact overlaps with current G code must be resolved in the future plan before concurrent writers are launched.

### 9.7 Terminal condition

M is terminal when the editorial/render/QC software chain is coherent against current G contracts under synthetic/generated/non-production tests, with protected/production execution still outside scope.

---

## 10. Root N — Software Torrent Integrator

### 10.1 Mission

N does not build a sixth independent feature area.

N assembles the five completed chunks into one coherent software candidate.

Inputs are immutable:

```
I_TERMINAL_SHA
J_TERMINAL_SHA
K_TERMINAL_SHA
L_TERMINAL_SHA
M_TERMINAL_SHA
```

N must refuse a moving/unfrozen input.

### 10.2 Convergence-first behavior

Before any integration mutation, N dispatches dependency-safe read-only convergence analysis over:

- changed paths;
- same-file overlaps;
- exported symbols/signatures;
- schema versions;
- CLI/config semantics;
- consumed vs produced contract deltas;
- evidence/temporal/provenance types;
- test/fixture assumptions;
- open Problem interactions;
- import/dependency cycles;
- stale-base relationships.

A clean textual Git merge is never treated as semantic compatibility proof.

### 10.3 Integration order

The future plan derives the exact order from observed deltas.

The conceptual dependency constraint is:

```
K before L
```

Other builders may integrate in whichever order minimizes contract conflict and stale-base risk.

### 10.4 What N may fix

N may make only **cross-root integration repairs** justified by the five builder outputs, for example:

- interface mismatch;
- schema consumer mismatch;
- import/export mismatch;
- combined CLI conflict;
- combined test-fixture assumption conflict;
- duplicated implementation introduced by salvage;
- compatibility shims explicitly required by frozen contracts.

N does not invent unrelated new features.

### 10.5 Output

N produces:

```
SOFTWARE_INTEGRATION_CANDIDATE_SHA=<immutable>
```

plus a compact integration handoff with:

- exact builder inputs;
- integration commits/order;
- changed paths beyond builder union;
- contract resolutions/rulings;
- whole-suite verification entrypoints/results;
- remaining Problems;
- canonical-main observation;
- no-main-mutation assertion.

N does not merge canonical main automatically.

---

## 11. Root O — Cold Final Software Closure

### 11.1 Mission

O is a fresh-context adversarial closer.

It must behave as though it did **not** author I–N.

O receives only the minimum authoritative package needed to judge the integrated software:

- current repository authority;
- this approved design;
- future approved implementation/convergence plan;
- N's immutable candidate SHA and compact handoff;
- exact canonical-main observation.

It does not inherit long I–N chat histories.

### 11.2 Independent review lanes

O should use multiple focused, independent lanes where genuinely useful, including coverage of:

- authority / fail-closed security boundaries;
- evidence taxonomy / provenance;
- temporal PTS/timebase authority;
- Gate-0 runtime software;
- Gate-1 framework contracts;
- semantic/multi-source operational behavior;
- Gate-2 restart/recovery/idempotency;
- editorial/render/QC contracts;
- CLI/config/schema/interface compatibility;
- test efficacy / mutation or adversarial oracle quality;
- dead/duplicate/obsolete paths;
- whole-pipeline synthetic/generated-media E2E.

Exact lane count is adaptive. Do not create duplicate work to reach a quota.

### 11.3 Repair authority

O may direct bounded fixes only inside the future explicitly authorized software-completion union or exact additional reconciliation paths granted by the owner.

Ordinary bugs are not owner-return boundaries.

Findings enter systematic-debugging and bounded remediation.

### 11.4 Terminal expression

The target O disposition is:

```
SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER
```

This requires:

- no known load-bearing software defect inside the current software-completion scope;
- no unresolved Critical/Goal-blocking authority/evidence/data-integrity defect;
- all deferred items explicitly classified as empirical/benchmark/scale/production work or genuinely non-blocking software debt;
- final deterministic verification;
- remote durability of the exact candidate;
- no silent Gate promotion.

If O cannot honestly support that disposition, it returns the exact narrower terminal/blocker state.

---

## 12. Main-agent operating model — control plane, not workbench

Every I/J/K/L/M/N/O root agent is primarily:

```
AUTHORITY INTERPRETER
-> GOAL DECOMPOSER
-> DEPENDENCY-DAG OWNER
-> SCHEDULER
-> OWNERSHIP ALLOCATOR
-> INTEGRATOR
-> PROBLEM ADJUDICATOR
-> CHECKPOINT OWNER
-> VERIFIER
```

The root's live context should remain deliberately clean.

The root should not perform substantial delegable coding merely because it can. Inline root implementation is the exception for genuinely nondelegable glue, not the default execution mode.

Substantial implementation, test creation, fixture work, focused code investigation, debugging, adversarial analysis, and bounded repair should be delegated whenever a clean ownership boundary exists.

---

## 13. Aggressive but useful subagent saturation

### 13.1 No fixed quota

The program does not require "exactly 8 children."

It requires:

> Use the highest useful dependency-safe concurrency that the harness, ownership graph, machine/resource leases, and current READY frontier safely support.

For broad roots, repository policy already encourages decomposition into many candidate shards and sustained child utilization.

### 13.2 Expected practical shape

For I/J/K/L/M, the root should first decompose broad work into a sufficiently granular candidate DAG. Consistent with current repository policy, a broad milestone may naturally expose roughly 20–40 candidate shards over its lifetime when the work genuinely supports that decomposition.

The runtime concurrency target is not a quota. If the DeepSeek harness exposes roughly 8–9 useful simultaneous child seats and the dependency/ownership graph has enough independent READY work, the root should normally keep most of those seats productively occupied — for example 6–8 active children — rather than performing delegable work inline. If fewer safe lanes exist, use fewer. If the harness safely supports more and the repository resource policy permits it, follow the governing protocol rather than this example count.

The controller must continuously recycle completed capacity. "One child at a time because it is simpler" is not an acceptable default for a broad root when independent READY work exists.

Typical concurrent lane types may include:

- salvage/gap analysis;
- contract/API audit;
- schema/fixture analysis;
- independent code-path ownership areas;
- test-oracle creation;
- failure/recovery investigation;
- compatibility analysis;
- adversarial verification.

### 13.3 Preferred hierarchy

When positively supported by the DeepSeek runtime:

```
Root Orchestrator
  -> Area Lead
      -> Worker
```

Workers do not spawn another generation by default.

If compliant nested delegation is unavailable or not positively observable:

```
Root Orchestrator
  -> Workers
```

The Goal does not block merely because nesting is unavailable.

### 13.4 Writer collision rule

Concurrent writer children may not own the same path.

If tasks share one implementation surface or one tightly coupled interface:

- serialize the writers; or
- isolate them in child worktrees and integrate only after explicit conflict/contract analysis.

No duplicate implementation is manufactured merely to occupy a slot.

---

## 14. Context-window conservation

The DeepSeek root context is treated as scarce control-plane memory even when the nominal context window is large.

### 14.1 Child prompts are self-contained

A child receives only:

- root/Goal/lane identity;
- exact base SHA;
- concise task brief;
- relevant binding contracts/interfaces;
- read scope;
- write scope;
- prohibited scope;
- required tests;
- report path;
- Problem references if applicable.

The child's prompt does not contain the root's full history.

### 14.2 File-backed reports

Long child analysis, diffs, logs, review packages, and test details remain file-backed.

The child returns a compact pointer, for example:

```
STATUS=DONE
LANE=K-SOURCE-ADAPTER
BASE_SHA=<sha>
HEAD_SHA=<sha>
CHANGED_PATHS=<compact>
TESTS=<compact>
REPORT_PATH=<path>
OPEN_PROBLEMS=NONE
```

The parent reads full detail only when needed for disposition.

### 14.3 Git + ledger are memory

A root survives context compaction from:

- exact Git commits;
- plan-owned progress ledger;
- compact machine-readable lane handoffs;
- Problem records;
- terminal milestone handoffs.

Old chat transcript is not project memory.

### 14.4 Close terminal children

After acceptance/disposition:

- terminate/close the child where supported;
- otherwise mark it `TERMINAL_INACTIVE`;
- never reuse a terminal child for unrelated new work;
- immediately recycle capacity to newly READY work.

---

## 15. Sequential Six-Cycle Iterative Refinement inside each root

Every builder root I/J/K/L/M follows the same high-level six-cycle refinement model.

These cycles are sequential at the **root-governance level**, while each cycle may contain parallel subagent lanes.

### Cycle 1 — SURVEY

Goal:

- reconstruct exact current state from Git/repository authority;
- inspect historical salvage roots only for bounded questions;
- build a gap map.

Required output:

```
CURRENT_MAIN_CAPABILITY
HISTORICAL_UNIQUE_ASSETS
OBSOLETE_ASSETS
CONTRACT_CONFLICTS
MISSING_SOFTWARE
RISK/DEPENDENCY_MAP
```

No behavior-changing implementation before the root knows what is actually missing.

### Cycle 2 — PARTITION

Goal:

- decompose the missing software into a dependency DAG;
- identify shared contracts;
- assign exclusive path ownership;
- mechanically detect obvious collisions before spending writer capacity.

Required output:

- task/shard graph;
- writer ownership matrix;
- read-only shared surfaces;
- produced-contract-delta handling;
- test entrypoints;
- resource lease needs.

### Cycle 3 — BUILD

Goal:

- implement the READY frontier using TDD for behavior changes;
- keep parent context as scheduler/integrator;
- continuously refill child capacity.

Rules:

- environment/import/tooling failures are ENABLE work, not fake behavioral RED;
- no overlapping concurrent writers;
- accepted child work is integrated only after stale-base/ownership checks;
- execution branch is checkpointed non-force when coherent.

### Cycle 4 — FALSIFY

Goal:

- try to break the built capability rather than merely re-read it.

Use focused fresh lanes for:

- adversarial contract cases;
- unsupported/malformed input;
- fail-closed boundaries;
- test-oracle efficacy;
- provenance/evidence/temporal invariants;
- restart/repeat behavior where relevant;
- API/schema consumer mismatches.

Formal certification ceremony is not required; this is engineering falsification.

### Cycle 5 — REPAIR

Goal:

- systematically debug real findings;
- make the smallest justified repairs;
- rerun covering tests;
- keep repair context in children rather than parent.

Default bounded remediation follows current repository protocol:

- preserve symptom/reproduction/evidence;
- evidence-supported root-cause hypothesis;
- RED regression where applicable;
- repair;
- GREEN verification;
- durable Problem update.

Three confirmed failed repair generations in one load-bearing root-cause family trigger architecture reconsideration rather than a guessed fourth fix.

### Cycle 6 — PROVE

Goal:

- verify the exact terminal state before claiming milestone completion.

Includes, as applicable:

- focused suites;
- wider regressions;
- syntax/static/schema checks;
- workspace verifier;
- secret/path ownership audit;
- changed-path audit;
- source/evidence/temporal invariants;
- fresh fetch;
- remote durability verification;
- exact local/remote execution-head equality;
- canonical-main observation;
- compact terminal milestone handoff.

Verification is not Gate certification or promotion.

---

## 16. Continuous rolling-frontier scheduler

Within each root, execution is event-driven rather than wave-barrier driven.

Loop:

```
discover READY nodes
-> allocate safe ownership
-> dispatch all useful dependency-safe work
-> receive terminal child
-> verify scheduler/integration facts
-> disposition
-> integrate/checkpoint if accepted
-> close child
-> unlock descendants
-> refill slot immediately
```

Do not wait for every child in an arbitrary wave before launching an unrelated newly READY node.

When all useful slots are full:

- queue newly READY work;
- keep productive children running;
- prioritize critical-path unblocks when a slot opens.

When no child work is READY because a dependency is genuinely hard:

- the root performs only non-delegable integration/adjudication;
- it does not invent duplicate work.

---

## 17. Ordinary failures do not return to the owner

The explicit purpose of the autonomous roots is to eliminate micro-prompt ping-pong.

A root does **not** return to the owner merely because:

- one test failed;
- a fixture is wrong;
- a child found a bug;
- a reviewer/adversarial lane found several defects;
- a routine dependency/tool is missing;
- a child implementation needs bounded repair;
- a stale but reconcilable child base is observed;
- a non-critical Problem blocks only one descendant while other READY work exists.

The root diagnoses, repairs, re-verifies, records, and continues.

### Owner-return boundaries

Return only for a genuine hard boundary such as:

- required write outside the root's authorized domain that cannot be deferred to N/O;
- breaking shared-contract architecture decision with multiple plausible choices and no higher authority resolving it;
- destructive/irreversible Git or filesystem operation;
- credential or external user-interaction prerequisite;
- system-wide/Homebrew/sudo mutation outside current authority;
- provider/model call or model/checkpoint acquisition outside current authority;
- protected/archive-media access;
- production render/export;
- Gate promotion;
- a plan/architecture defect so fundamental that every forward path is guesswork;
- bounded remediation exhaustion on a load-bearing GOAL_BLOCKER with no other useful READY frontier.

---

## 18. Superpowers trigger routing

The future I–O Goal prompts should **not paste entire skill bodies**.

They should require each DeepSeek root to:

1. read `AGENTS.md`;
2. obey repository current process authority;
3. invoke Superpowers workflows by trigger.

Relevant routing includes:

- new architecture/interface redesign -> `brainstorming`;
- approved design requiring executable tasks -> `writing-plans`;
- isolated implementation -> `using-git-worktrees`;
- genuinely independent READY work -> `dispatching-parallel-agents`;
- suitable plan execution -> subagent-oriented execution consistent with current throughput policy;
- feature/bugfix/refactor/behavior change -> `test-driven-development`;
- unexpected failure/test/integration problem -> `systematic-debugging`;
- completion claim -> `verification-before-completion`.

Current repository execution-first policy remains authoritative where it intentionally differs from older mandatory review/certification loops.

Do not invoke skills as ceremony. Trigger them when their condition exists.

---

## 19. Evidence, temporal, and source invariants across all roots

No builder/integrator/closer may weaken these invariants.

### Evidence taxonomy

Canonical assertion-level classes remain exactly:

- `MEASURED`
- `MATCHED`
- `VISUALLY_OBSERVED`
- `AUDIO_OBSERVED`
- `EDITORIAL_INFERENCE`

`NOT_OBSERVED` remains an availability/state marker, not an evidence class.

No silent evidence upgrade.

### Temporal authority

For exact temporal/edit work:

- source-native PTS/timebase evidence is authoritative;
- VFR positions are never inferred by seconds × nominal FPS;
- semantic/model/provider timestamps remain candidate evidence until deterministic source-native refinement;
- model/semantic timestamps do not become edit boundaries by convenience.

### Source preservation

Source media is immutable unless a separately approved policy says otherwise.

No duplicate/match result authorizes deletion, rewriting, canonicalization, exclusion, or scheduler skipping of source media.

### Provider neutrality

No software-completion root settles a provider/model choice merely because an adapter exists.

---

## 20. Resource and environment policy

The software-completion program inherits current resource policy.

Important distinctions:

- logical child concurrency may be high;
- heavy local execution remains separately constrained;
- multiple active roots do not imply multiple simultaneous model/GPU/FFmpeg jobs;
- environment recovery for routine development prerequisites follows current v4 authority;
- narrower task/Gate restrictions override general prerequisite authority.

No root may interpret this program as permission for:

- Homebrew/system-wide package mutation;
- model/checkpoint downloads;
- provider/model API calls;
- protected media retrieval;
- private credentials/registries;
- destructive Git;
- production export.

---

## 21. Branch / worktree topology

Each root gets:

- unique root identity;
- exact base;
- unique execution branch;
- isolated worktree;
- exact expected write domain;
- immutable consumed-contract references;
- compact Goal state/handoff.

Roots never:

- write directly to canonical main;
- merge sibling roots;
- repair sibling worktrees;
- force push;
- rewrite sibling history.

N integrates builders in its own isolated integration branch.

O works from N's immutable candidate on its own closure branch.

Canonical-main integration after O remains a separate owner decision.

---

## 22. Terminal milestone handoff contract

Every I/J/K/L/M root must emit a compact durable handoff sufficient for a fresh N session.

At minimum:

```
STATUS
PROGRAM_ID
ROOT_ID
GOAL_ID
BASE_SHA
TERMINAL_SHA
REMOTE_DURABILITY
CHANGED_PATHS
PUBLIC_INTERFACES_CHANGED
CONSUMED_CONTRACT_REFS
PRODUCED_CONTRACT_DELTAS
UNPLANNED_SHARED_SURFACES
TEST_ENTRYPOINTS
VERIFICATION_RESULTS
OPEN_PROBLEM_IDS
DEFERRED_EMPIRICAL_WORK
BLOCKER
STATE_PATH
```

Long logs/diffs stay file-backed.

N and O produce analogous integration/closure handoffs with their exact inputs.

---

## 23. Completion semantics

### Builder completion

A builder may return:

```
GOAL_COMPLETE
GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS
GOAL_BLOCKED_AUTHORIZATION
GOAL_BLOCKED_EXTERNAL_PREREQUISITE
GOAL_BLOCKED_TECHNICAL_EXHAUSTION
GOAL_BLOCKED_DESTRUCTIVE_OR_IRREVERSIBLE_ACTION
GOAL_BLOCKED_ARCHITECTURE_DECISION
```

`GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS` is acceptable only if no deferred Problem is a load-bearing blocker for the declared software capability.

### Program software completion

Only O may propose:

```
SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER
```

That phrase is narrower than "project complete."

---

## 24. Explicitly deferred next chapter

The following remain outside this software-completion program and form the subsequent empirical/refinement chapter:

### Gate 0 outcome work

- real diagnostic retrieval outcome;
- metadata baseline vs semantic retrieval comparison;
- scored/held-out evaluation where separately authorized.

### Gate 1 outcome work

- real representation/model/provider benchmarking;
- winner/superiority decision;
- capability promotion.

### Gate 2 outcome work

- archive-scale workload measurement;
- real restart/recovery rates;
- scale bottleneck measurement;
- infrastructure mechanism justification/adoption.

### Gate 3 outcome work

- protected/real-media editorial validation;
- visual/audio editorial observation;
- production render/export;
- production QC.

### Portfolio-level empirical refinement

- quality/performance tuning based on measured outcomes;
- cost/latency/throughput optimization;
- archive-wide indexing strategy;
- production deployment decisions.

Software roots may prepare interfaces/harnesses for these activities but may not fabricate their evidence.

---

## 25. Planning/execution artifacts that come next — not created by this design

After owner approval of this written design, the next planning stage may create:

1. one detailed master implementation/orchestration plan;
2. exact bootstrap/authority instructions for the software-completion portfolio;
3. exact I/J/K/M autonomous Goal prompts for the initial parallel frontier;
4. exact L Goal prompt bound to K's terminal identity contract;
5. exact N integrator prompt template consuming I–M terminal handoffs;
6. exact O cold-closure prompt template consuming N's immutable candidate.

Those prompts are intentionally **not** part of this design turn.

They must bind the then-current verified repository state rather than copying stale SHAs from this document if main has advanced.

---

## 26. Reconsideration triggers

This design must be revisited before execution if any of the following becomes true:

- canonical main materially changes before Goal-packet freeze and invalidates the dependency partition;
- I/J/K/M expected write domains overlap in a way that cannot be cleanly partitioned;
- K no longer provides the actual operational dependency required by L;
- current E/F historical branches are found not to contain the capabilities their durable state records claim;
- DeepSeek Harness cannot provide isolated child contexts or durable Goal continuation at a level sufficient for the design;
- nested delegation is required for correctness rather than throughput but is unavailable;
- resource-policy changes materially alter concurrency or environment authority;
- owner expands the chapter to include real benchmark/protected-media/production work.

Ordinary bugs and ordinary remediation do not trigger architecture redesign.

---

## 26A. Design refinement record

This document itself was refined sequentially before owner review.

### Pass 1 — authority and scope

Checked that the program:

- creates no implementation authority by itself;
- creates no provider/model/protected-media/production authority;
- preserves separate canonical-main integration authority;
- explicitly defers empirical benchmark/scale/outcome work.

### Pass 2 — dependency and ownership

Checked that:

- I/J/K/M are initial independent builder Goals;
- L is a hard downstream Goal of K and is not launched early;
- K combines B+C to avoid overlapping operational writers;
- N is convergence/integration rather than another feature root;
- O is cold closure rather than a continuation of N.

### Pass 3 — controller/context economy

Checked that:

- root agents are control planes;
- broad roots sustain useful child concurrency;
- child context is isolated and self-contained;
- long reports/diffs/logs are file-backed;
- Git + ledger, not transcript replay, provide recovery memory;
- terminal child capacity is immediately recycled.

### Pass 4 — failure/refinement behavior

Checked that:

- ordinary engineering failures stay inside the autonomous Goal;
- systematic debugging and bounded remediation are required;
- owner returns are restricted to genuine authority/architecture/destructive/external boundaries;
- the six-cycle SURVEY -> PARTITION -> BUILD -> FALSIFY -> REPAIR -> PROVE loop is explicit.

### Pass 5 — completion semantics

Checked that:

- builder completion is narrower than project completion;
- O alone may propose `SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER`;
- real benchmark, scale, production, protected-media, and Gate-promotion claims remain outside the software chapter.

### Pass 6 — user workflow

Checked that the owner-facing workflow is exactly:

```
I/J/K/M now
-> L after K
-> N after all five builders
-> O after N
-> separate owner main-integration decision
```

No I/J/K/L/M/N/O execution prompt is created by this design artifact.

---

## 27. Design acceptance checklist

Before this design is approved for implementation planning, verify:

- current main anchor is correctly recorded;
- G and H are represented as already integrated, not future work;
- I/J/K/L/M are capability partitions, not token quotas;
- initial concurrency is I/J/K/M;
- L writer depends on K terminal;
- N is convergence/integration, not a feature builder;
- O is a cold closer with fresh context;
- all roots use aggressive useful subagent delegation;
- main-agent context remains control-plane focused;
- child handoffs are file-backed and compact;
- ordinary engineering failures do not cause owner ping-pong;
- six-cycle sequential refinement is explicit;
- Superpowers routing is trigger-based;
- current evidence/temporal/source invariants are preserved;
- protected/provider/production/Gate-promotion authority remains absent;
- canonical main integration remains a separate owner decision;
- empirical benchmark/scale/refinement work is explicitly deferred.

---

## 28. Proposed final program summary

```
CURRENT MAIN
72c71b7474968fa2dc88ecf9145489226a4cc986
        |
        +---- I  Gate-0 Runtime Software Closure -----------+
        |                                                   |
        +---- J  Gate-1 Framework Mainline Closure ---------+
        |                                                   |
        +---- K  Semantic + Multi-Source Closure ----+       |
        |                                            |       |
        +---- M  Editorial / Render / QC Closure ----+-------+----> N
                                                     |              Software
                                                     +---- L ------- Torrent
                                                          Gate-2    Integrator
                                                          Reliability   |
                                                          Completion    v
                                                                       O
                                                                       Cold Final
                                                                       Software Closure
```

Target terminal software state:

```
SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER
```

After that point the project transitions from primarily **building the software architecture** to primarily **measuring, benchmarking, scaling, validating, and refining the working system**.
