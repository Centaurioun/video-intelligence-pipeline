# Chapter 2 — Post-Draft Brainstorming + Improved Six-Cycle Review

**Date:** 2026-09-25  
**Review subject:** `docs/superpowers/specs/2026-09-25-chapter2-chatgpt-first-empirical-program-design.md`  
**Original reviewed blob:** `aaf605e1e6f7e79dfeb525290a862f7529a062f3`  
**Planning branch:** `planning/chapter2-chatgpt-first-empirical-program-v1`  
**Canonical main observed:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=DESIGN_REFINEMENT_REQUIRED_AND_APPLIED
METHOD=SUPERPOWERS_BRAINSTORMING_PLUS_IMPROVED_SIX_CYCLE
IMPLEMENTATION_AUTHORIZED=false
CHAPTER2_ROOT_EXECUTION_AUTHORIZED=false
MAIN_MUTATION_AUTHORIZED=false
```

## 1. Shared intent reconstructed

The owner wants to minimize paid/local DeepSeek reasoning by moving every scientifically useful and repository-native task that ChatGPT can do into two ChatGPT waves:

1. work safe before Chapter-1 final interfaces exist;
2. work safe after Chapter-1/O freezes the final software interfaces;

and reserve later local/real execution for capabilities that genuinely require the local machine, actual models/providers/media/resources, or human observation.

Success is not a high nominal ChatGPT percentage. Success is:

- less duplicated reasoning;
- lower stale-interface risk;
- durable artifacts;
- strong preregistration;
- exact authority boundaries;
- minimal local-executor ambiguity;
- no fabricated empirical evidence.

The design is architectural, not implementation authority.

---

# CYCLE 1 — Authority / Current-State Reconstruction

## BUILDER

Reconstructed current mutable state from GitHub rather than the prior chat.

Verified:

- canonical `main = 72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Chapter-2 planning branch originally at `44dc1e7079329087feae2449e232bafbbb8dfa7f`;
- current Chapter-1 builder branches exist for I/J/K/L/M;
- K has a terminal-complete handoff;
- I has a terminal handoff with recorded open problems;
- L has no terminal handoff yet;
- J's durable handoff still represents a pre-remediation terminal;
- M's durable handoff still represents a pre-remediation terminal;
- N/O have not produced the final integrated/cold-closed software candidate.

The Chapter-1 master design explicitly defers real diagnostic outcome work, real Gate-1 benchmark/winner work, real Gate-2 scale evidence, protected/real-media Gate-3 validation, and measured portfolio optimization into the next chapter.

## CRITIC / FALSIFIER

Attacked the original draft's assumptions:

- Could 2A bind to today's I/J/K/L/M interfaces? **No.** Several roots are not final and N/O have not converged them.
- Could canonical-main merge be a hidden 2B prerequisite? **No.** An immutable owner-accepted O candidate can be a sufficient binding base without merging main.
- Could current handoff claims be upgraded to verified future interface facts? **No.**
- Could design/synthetic work count as empirical evidence? **No.**

## REFINEMENT

Retained only these facts:

```
CHAPTER1_FINAL_INTERFACES=NOT_OBSERVED
CHAPTER1_O_CANDIDATE=NOT_OBSERVED
2A_INTERFACE_BINDING=PROHIBITED
2B_ENTRY_REQUIRES=IMMUTABLE_OWNER_ACCEPTED_O_CANDIDATE
CANONICAL_MAIN_MERGE_REQUIRED_FOR_2B=false
```

This validates the central two-wave ChatGPT idea.

---

# CYCLE 2 — Candidate / Option Generation

## BUILDER

Generated five materially different orchestration options:

### A — wait entirely for O
No Chapter-2 work before Chapter 1 closes.

### B — start interface/harness coding now
Maximum apparent parallelism.

### C — T/common-method root first, then P/Q/R/S
Maximum consistency but serializes the current safe frontier.

### D — P/Q/R/S/T all independently parallel with no common kernel
Maximum speed but high methodological divergence risk.

### E — master common kernel now + five parallel roots + mandatory convergence
The master design freezes non-negotiable evidence/authority/statistical principles; P/Q/R/S/T then work concurrently inside separate domains; convergence reconciles genuine conflicts.

## CRITIC / FALSIFIER

- A wastes safe ChatGPT parallelism.
- B creates stale-interface and writer-collision debt.
- C creates an avoidable T bottleneck and delays four otherwise independent Gate protocols.
- D risks five incompatible denominator/missingness/evidence conventions.
- E preserves concurrency while giving each root a common minimum contract.

## REFINEMENT

Selected **E**.

T is not a prerequisite for P/Q/R/S. T is a parallel cross-gate methods root and independent critic.

The master design itself supplies the shared kernel.

P/Q/R/S/T may therefore start together after future plan approval.

---

# CYCLE 3 — Dependency / Contract / Write-Domain Falsification

## BUILDER

Mapped the required future ownership graph.

2A natural ownership:

```
P -> docs/chapter2/2a/gate0/**
Q -> docs/chapter2/2a/gate1/**
R -> docs/chapter2/2a/gate2/**
S -> docs/chapter2/2a/gate3/**
T -> docs/chapter2/2a/common/**
```

Each also needs a unique compact handoff/state path.

2B natural graph:

```
accepted O candidate
       |
      T2
  common binding
       |
  +----+----+----+----+
  P2   Q2   R2   S2
       |
      U2
```

## CRITIC / FALSIFIER

Found one ambiguity in the original draft:

> "separate planning branches or disjoint path ownership under a common planning anchor"

This leaves two incompatible execution models open.

For five separate ChatGPT instances, concurrent writes to one shared branch create avoidable remote races even with disjoint paths.

Also tested whether T2 can run concurrently with P2/Q2/R2/S2. It owns common run/result/provenance binding, so concurrent mutation would create shared-contract risk.

## REFINEMENT

Freeze the safer topology:

### 2A
- one immutable 2A planning anchor;
- **five separate root branches**, one each for P/Q/R/S/T;
- exact disjoint document + handoff ownership;
- one coordinator-owned convergence branch;
- no root writes a sibling branch;
- no root writes Chapter-1 code.

### 2B
- T2 completes first and publishes an immutable common-binding SHA;
- P2/Q2/R2/S2 branch from/bind to that SHA and run concurrently;
- U2 alone integrates the 2B families;
- Gate-specific roots cannot mutate T2's common contract.

This is a hard design refinement, not an implementation detail.

---

# CYCLE 4 — Behavioral / Adversarial Falsification

## BUILDER

Attacked the preferred design with failure cases:

1. 2A defines a metric final software cannot expose.
2. ChatGPT authors 2B harness code but cannot execute its tests in the GitHub-only environment.
3. Gate 0 fails; Gate 1 broader execution is no longer justified.
4. Gate 1 has no eligible winner.
5. Gate 2 shows no scale mechanism is required.
6. 2C executor wants to change metric/sample/threshold after seeing runtime behavior.
7. real Gate-3 observation requires a human, not DeepSeek.
8. post-run analysis code is changed after seeing outcomes.

## CRITIC / FALSIFIER

### Finding 1 — 2A can over-freeze implementation-dependent detail

A protocol can be scientifically valid yet not representable by the final software.

If 2B silently weakens the protocol to match software, preregistration integrity fails.

### Finding 2 — ChatGPT authoring != executable verification

The original draft said 2B may write runners/harnesses and complete after synthetic rehearsal "where executable." That is insufficiently sharp.

If ChatGPT cannot run the relevant repository/local test environment, unexecuted harness code cannot be called execution-ready.

Sending that uncertainty directly into real 2C benchmarking mixes software verification with empirical measurement.

### Finding 3 — 2C is not actor-equivalent to DeepSeek

Real/local execution can include:

- machine execution by DeepSeek/local scripts;
- human visual/audio observation;
- separately authorized provider execution.

Calling 2C simply "DeepSeek" is inaccurate.

### Finding 4 — post-outcome analysis drift

If the metric/statistics implementation changes after outcome visibility without versioned re-preregistration, outcome-selected analysis can be disguised as planned analysis.

## REFINEMENT

Add four controls.

### A. 2A decision-state split

Each 2A protocol must classify decisions as:

```
FROZEN_SCIENTIFIC_CORE
DEFERRED_INTERFACE_BINDING
CONDITIONAL_ON_PRIOR_GATE_EVIDENCE
```

2A freezes only what is safe before final interfaces.

If 2B discovers an observability mismatch:

```
SOFTWARE_OBSERVABILITY_GAP
```

is opened.

The system must either:

- perform separately authorized product remediation; or
- version/amend the protocol before scored execution.

It must not silently weaken the metric.

### B. 2B-V local verification bridge

Keep A/B/C as the three task classes, but add a **verification subphase inside B**:

```
2B-V = LOCAL VERIFICATION BRIDGE
```

It is used only when GitHub/ChatGPT cannot truthfully execute the harness tests needed to certify 2B.

2B-V:

- is NOT a real benchmark;
- is NOT scored empirical execution;
- uses synthetic/generated/non-protected inputs only unless separately authorized;
- runs exact frozen test/verification commands;
- may return implementation defects for bounded repair;
- cannot change protocol/estimand/sample/threshold;
- ends before 2C scientific execution.

A 2B artifact that needs 2B-V is not `2B_COMPLETE` until the bridge passes.

### C. executor-agnostic 2C

2C is renamed conceptually:

```
REAL_LOCAL_EXECUTION_REQUIRED
```

Possible actors:

```
MACHINE_LOCAL_EXECUTOR
HUMAN_OBSERVER
AUTHORIZED_PROVIDER_EXECUTOR
```

DeepSeek remains the preferred machine/local automation engine where useful, but is not the definition of the phase.

### D. analysis freeze

Before the first scored 2C run for a protocol version, bind:

- metric/statistics code identity;
- protocol identity;
- run-manifest identity;
- expected result schema.

Any outcome-visible change requires a new version and explicit analysis label; it cannot be called the original preregistered analysis.

---

# CYCLE 5 — Authority / Safety / Convergence / Wall-Clock Value

## BUILDER

Estimated the owner-value of the surviving architecture:

- 2A can start now on five parallel ChatGPT branches.
- Chapter 1 continues independently.
- 2B delays interface-specific work until O.
- 2B-V consumes only narrow local verification where required.
- 2C receives packets rather than open-ended architecture prompts.
- ChatGPT returns after execution for audit/statistics.

## CRITIC / FALSIFIER

Asked whether the architecture still:

- shortens the critical path;
- introduces unnecessary serial work;
- creates convergence debt;
- creates hidden real-media/provider authority;
- creates hidden main-mutation authority;
- overuses DeepSeek;
- manufactures tasks to hit a percentage.

Findings:

- T-first in 2A would lengthen the critical path; reject.
- Shared-branch multi-writer 2A would create avoidable convergence/race debt; reject.
- T2-first in 2B is justified because it owns actual shared implementation contracts, unlike T in 2A.
- 2B-V is small but necessary for truthfulness; it should not be counted as scientific 2C.
- real human observation remains separately authorized and cannot be automated into existence.
- percentage targets remain descriptive only.

## REFINEMENT

Wall-clock model becomes:

```
NOW:
  P || Q || R || S || T
  (five branch-isolated ChatGPT roots)

IN PARALLEL:
  Chapter 1 completes I/J/K/L/M -> N -> O

AFTER O:
  T2
   |
  P2 || Q2 || R2 || S2
   |
  U2
   |
  2B-V only where runtime verification is otherwise unavailable
   |
  separately-authorized 2C execution packets
   |
  ChatGPT post-run audit/statistics
```

No real/local run is authorized by this design.

---

# CYCLE 6 — Final Composition

## BUILDER

Composed the surviving architecture as:

**Model 4R-V — Two-Wave ChatGPT First, Verification Bridge, Execution Last, Audit Return**

```
2A: P || Q || R || S || T
        |
     convergence
        |
Chapter 1 final O candidate
        |
       T2
        |
 P2 || Q2 || R2 || S2
        |
       U2
        |
  2B-V if required
        |
  packetized real/local 2C
        |
 ChatGPT audit/statistics/falsification
```

## CRITIC / FALSIFIER

Final attacks:

### Split P/Q/R/S/T further?
Rejected. That would turn coherent Gate-specific protocol design into micro-shards and increase reconciliation.

### Merge T into coordinator?
Rejected. Cross-gate methods deserve an independent context able to challenge Gate-specific outcome-friendly choices.

### Make T first?
Rejected for 2A; the master spec already freezes the minimum common kernel.

### Remove T2?
Rejected. Unlike 2A T, T2 owns shared executable contract surfaces and must serialize before parallel Gate-specific harness binding.

### Fold 2B-V into 2C?
Rejected. Harness/software verification and scientific empirical execution have different evidence semantics and should not share a run boundary.

### Let 2B repair Chapter-1 product code?
Rejected. A final-software observability gap is a new owner-visible software-gap decision, not an implicit Chapter-2 authority expansion.

### Require main merge before 2B?
Rejected. Immutable accepted O SHA is enough for binding; main integration remains separate.

## REFINEMENT — FINAL DESIGN DISPOSITION

```
SELECTED_ARCHITECTURE=MODEL_4R_V
2A_ROOT_COUNT=5
2A_ROOTS=P,Q,R,S,T
2A_CONCURRENCY=ALL_FIVE_MAY_START_TOGETHER
2A_BRANCH_ISOLATION=MANDATORY
2A_PRODUCT_CODE_WRITES=FORBIDDEN

2B_SHARED_BINDING=T2_FIRST
2B_PARALLEL_ROOTS=P2,Q2,R2,S2
2B_INTEGRATOR=U2
2B_LOCAL_VERIFICATION_BRIDGE=2B_V_WHEN_REQUIRED

2C_EXECUTOR_MODEL=EXECUTOR_AGNOSTIC_REAL_LOCAL
POST_2C_CHATGPT_AUDIT=MANDATORY_BEFORE_SYNTHESIS

CHAPTER1_INTERFERENCE=NONE
MAIN_MUTATION=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
GATE_PROMOTION=NONE
```

## Rejected alternatives preserved

- wait entirely for O;
- interface/harness coding during unstable Chapter 1;
- T-first 2A serialization;
- five unconstrained independent methods roots;
- shared-branch concurrent ChatGPT writers;
- immediate DeepSeek after O;
- monolithic 2C executor/design task;
- silent protocol adaptation to fit final software;
- unverified ChatGPT-authored harness entering scored runs;
- DeepSeek-as-definition-of-2C;
- outcome-visible analysis changes without versioning.

## Reconsideration triggers

Reopen the architecture if:

1. Chapter-1 O changes durable Gate definitions rather than interfaces;
2. ChatGPT gains reliable direct execution of the relevant local harness/runtime, making 2B-V unnecessary;
3. 2A roots cannot remain path/branch isolated;
4. final software cannot expose a load-bearing frozen 2A estimand;
5. T discovers a genuine cross-Gate statistical conflict that cannot be resolved without altering a Gate-specific primary estimand;
6. owner authorizes a different real-execution topology;
7. Gate-0 outcome removes the rationale for Gate-1 broader execution;
8. provider/model availability changes the valid treatment population before scored execution.

## Exact next action

Revise the master design to incorporate the surviving refinements.

Then stop at the Superpowers written-spec owner-review gate.

Do not invoke `writing-plans` until the owner approves the revised written design.

---

# OWNER REFINEMENT AFTER SIX-CYCLE — CONSOLIDATED PRE-2C DEEPSEEK CLOSURE

After the six-cycle review, the owner simplified the local-verification topology.

The earlier design used a per-artifact/conditional `2B-V` local verification bridge. The owner instead directed that ChatGPT should first exhaust all useful work in 2A and 2B, after which **one consolidated DeepSeek technical-closure pass** should close whatever local/runtime/verification work remains before scored 2C execution begins.

This refinement is accepted because it preserves all six-cycle safety properties while reducing handoff fragmentation.

Revised topology:

```
2A ChatGPT
  -> Chapter-1 final O candidate
  -> 2B ChatGPT
  -> 2B-CLOSURE DeepSeek technical closure
  -> 2C real/scored execution
  -> ChatGPT post-run audit/statistics/falsification
```

The closure pass may perform local verification, environment-specific checks, and bounded technical remediation under explicit authority. It may not change the frozen scientific protocol or run the scored Chapter-2 experiment.

```
SELECTED_ARCHITECTURE=MODEL_4R_C
PER_ARTIFACT_2B_V=SUPERSEDED
AGGREGATED_PRE_2C_DEEPSEEK_CLOSURE=REQUIRED
SCORED_2C_BEFORE_CLOSURE=PROHIBITED
```
