# Chapter 2 — ChatGPT-First Empirical / Benchmark / Scale / Validation Program

**Status:** PROPOSED DESIGN — OWNER REVIEW REQUIRED BEFORE IMPLEMENTATION/ORCHESTRATION PLAN  
**Date:** 2026-09-25  
**Canonical-main observation:** `main@72c71b7474968fa2dc88ecf9145489226a4cc986`  
**Planning branch:** `planning/chapter2-chatgpt-first-empirical-program-v1`  
**Program scope:** empirical/refinement chapter architecture only  
**Chapter-1 relationship:** consumes the final Chapter-1 software candidate; does not modify Chapter-1 roots  
**Canonical-main integration authority:** NONE  
**Real benchmark authority:** NONE  
**Provider/model-call authority:** NONE  
**Model/checkpoint-download authority:** NONE  
**Protected/archive-media authority:** NONE  
**Production render/export authority:** NONE  
**Gate-promotion authority:** NONE  

---

## 0. Purpose and selected architecture

This document designs the project chapter that begins after the current software-architecture completion program. Its objective is to maximize useful ChatGPT work before spending DeepSeek/local-execution capacity, without manufacturing work, binding prematurely to unstable interfaces, or converting protocol design into empirical evidence.

The selected architecture is a refinement of the owner-proposed three-phase model:

```
CHAPTER 2A — CHATGPT NOW
  software-independent empirical architecture and preregistration
        |
        | waits only for its own protocol convergence
        v
CHAPTER 1 — I/J/K/L/M -> N -> O
  final software candidate becomes immutable
        |
        v
CHAPTER 2B — CHATGPT AFTER CHAPTER 1
  bind 2A protocols to exact final interfaces; author harnesses/run packets
        |
        v
2B-CLOSURE — DEEPSEEK TECHNICAL CLOSURE PASS
  close all remaining local-verification/runtime/bounded implementation gaps from 2A+2B; no scored empirical outcome run
        |
        v
CHAPTER 2C — REAL/LOCAL EXECUTION (executor-agnostic)
  execute frozen packets under separate authority
        |
        v
CHATGPT POST-RUN AUDIT / STATISTICS / FALSIFICATION
        |
        +---- targeted 2C reruns only when justified
```

The refinement over the simple A/B/C split is important:

1. **2A is interface-independent by construction.**
2. **2B is delayed until an immutable Chapter-1 candidate exists.**
3. **2C is not a monolithic “DeepSeek phase.”** It is a set of separately authorized, gate-specific execution packets whose protocol is already frozen.
4. **ChatGPT returns after every 2C batch** for artifact audit, statistical analysis, anomaly analysis, and rerun adjudication.
5. Evidence-dependent Gate transitions remain hard gates; preparatory work may overlap, but measured outcomes are never assumed.

This is named **Model 4R-C — Two-Wave ChatGPT First, DeepSeek Closure Pass, Execution Last, Audit Return**.

A single **2B-CLOSURE DeepSeek technical-closure pass** sits after all 2A and 2B ChatGPT work and before scored/real 2C execution. It is not a fourth scientific phase. Its purpose is to collect and close the remaining work that ChatGPT could not truthfully finish or verify from GitHub alone: local harness verification, environment-specific runtime checks, bounded technical remediation, and other explicitly recorded 2A/2B implementation gaps. It is not a benchmark, creates no scored empirical outcome evidence, and cannot change the preregistered protocol.

---

## 1. Verified current repository state

At design time:

```
canonical main
72c71b7474968fa2dc88ecf9145489226a4cc986

Chapter-1 planning branch
planning/software-architecture-torrent-completion-v1
e44a3a97812e36902bbe48fcf3bbf6952a27b448

Root I
execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure
acd875a1b3a945885034d212fc88ff31fdd0332a

Root J
execution/software-architecture-completion-20260925-v1/root-j-gate1-framework-closure
44ac8ffe40f2ce75162c63425bd62d899a44637d

Root K
execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure
0c76c8fc7bc59985da4ab732fd64b9b3305cec9f

Root L
execution/software-architecture-completion-20260925-v1/root-l-gate2-reliability-completion
93a2379b2a3064d5b0a7233e67c83f3604c832a4

Root M
execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure
ab113cb9b70e97147a2689df786ecea3094c1522
```

Observed durable handoff state:

- Root I has a terminal handoff with recorded open problems;
- Root K has a terminal-complete handoff and has already exported its immutable substrate to L;
- Root L has no terminal handoff yet;
- Root J's durable handoff corresponds to its pre-remediation terminal state;
- Root M's durable handoff corresponds to its pre-remediation terminal state;
- N and O have not produced the final software convergence/cold-closure candidate.

Therefore Chapter-1 interfaces remain materially unstable for Chapter-2 harness binding even though substantial subsystems are already mature.

The Chapter-1 master design explicitly defers to the next chapter:

- Gate-0 real diagnostic outcome work;
- Gate-1 real model/representation/provider benchmarking;
- Gate-2 archive-scale reliability/scale measurement;
- Gate-3 protected/real-media editorial validation and production QC;
- portfolio-level measured quality/performance/cost/throughput optimization and production decisions.

This Chapter-2 design consumes that deferred boundary. It does not widen it.

---

## 2. Governing authority and invariants

Authority remains:

```
explicit current owner authorization
> current verified repository state and governing contracts
> approved architecture/design
> approved plan
> exact task/root packet
> controller ruling
> child choice
```

Core scientific invariants remain unchanged:

- source media is immutable by default;
- assertion-level evidence classes are exactly:
  - `MEASURED`
  - `MATCHED`
  - `VISUALLY_OBSERVED`
  - `AUDIO_OBSERVED`
  - `EDITORIAL_INFERENCE`;
- `NOT_OBSERVED` is a state/availability marker, not an evidence class;
- semantic/model/provider timestamps remain candidate evidence only;
- exact temporal work uses source-native PTS/timebase/frame evidence;
- VFR positions are never inferred as `seconds × nominal FPS`;
- synthetic/generated fixtures do not become real empirical evidence;
- a protocol artifact never creates provider/model/protected-media/Gate-promotion authority.

Chapter 2 is a scientific/empirical program layered on top of final software, not a license to bypass Gate authority.

---

## 3. Brainstormed alternatives and falsification

### Model 1 — wait for Chapter 1 before any Chapter-2 work

**Advantage:** minimal stale-interface risk.

**Rejected as default:** wastes the current ChatGPT planning window and forces later local execution agents (often DeepSeek for machine-local work) to spend reasoning on protocol design that can be frozen independently now.

**Reconsider if:** Chapter 1 changes the project mission or Gate definitions, not merely interfaces.

### Model 2 — begin Chapter-2 product/interface implementation now

**Advantage:** apparent maximum parallelism.

**Rejected:** creates direct stale-base/interface-churn risk while I/J/L/M/N/O can still alter code, schemas, CLI surfaces, and artifact envelopes. It would also increase writer collisions and could pressure Chapter 1 to adapt itself to premature empirical harness assumptions.

### Model 3 — do protocol design now, then move directly to DeepSeek after Chapter 1

**Advantage:** safe 2A parallelism.

**Rejected as incomplete:** after O freezes the final software candidate, a large additional body of GitHub-native work becomes possible for ChatGPT: interface binding, runner/harness code, manifests, validators, metric calculators, report generators, and synthetic rehearsals. Moving directly to DeepSeek would waste that opportunity.

### Model 4 — owner A/B/C proposal

```
2A ChatGPT now
2B ChatGPT after Chapter 1
2C DeepSeek/local residual
```

**Accepted in principle.**

### Model 4R-C — selected refinement

Model 4R-C keeps A/B/C and adds three controls:

1. 2A Gate-specific roots share a coordinator-frozen common empirical kernel but own disjoint artifacts on separate root branches.
2. After 2A and 2B are exhausted, one bounded DeepSeek technical-closure pass closes the remaining local/runtime/verification gaps before any scored 2C execution.
3. 2C returns each completed run batch to ChatGPT for independent audit/statistics before any targeted rerun or downstream evidence-dependent decision.

This reduces DeepSeek reasoning, prevents unverified or locally incomplete ChatGPT-authored work from entering scored empirical runs, avoids fragmenting local verification into many tiny handoffs, and preserves human/ChatGPT review between expensive local runs.

---

## 4. Task classification decision rule

Every Chapter-2 work item MUST be classified into exactly one phase.

### 4.1 `2A_NOW_CHATGPT`

A task belongs in 2A only if all are true:

1. it can be completed correctly without knowing final Chapter-1 product/API/interface names or shapes;
2. it does not require actual local/archive/provider/model execution;
3. its output is durable and reusable after Chapter-1 interface churn;
4. it does not create empirical evidence;
5. it can be reviewed from repository/publicly available design evidence alone.

Typical outputs:

- scientific protocol;
- preregistration structure;
- query/workload taxonomy;
- metric definitions;
- estimands;
- missingness/exclusion rules;
- human-review rubric;
- threat model;
- falsification matrix;
- result-envelope semantics;
- decision criteria;
- statistical analysis plan.

### 4.2 `2B_POST_CH1_CHATGPT`

A task belongs in 2B if:

1. its semantics are already frozen by 2A or governing repository authority;
2. exact implementation requires the immutable Chapter-1 interfaces;
3. it can be authored/reviewed on GitHub without real local/archive/model/provider execution.

Typical outputs:

- exact API/CLI bindings;
- benchmark/workload runner code;
- config/manifest generators;
- schema adapters;
- validators;
- metric calculation scripts;
- result parsers;
- statistical-analysis code;
- reproducibility package builders;
- synthetic rehearsals;
- execution packet generators;
- DeepSeek run manifests;
- report-generation code.

### 4.3 `2C_EXECUTION_REQUIRED`

A task belongs in 2C only if correctness materially depends on capabilities unavailable to GitHub-only ChatGPT work, such as:

- real archive/media access;
- actual model loading;
- GPU/MPS execution;
- actual FFmpeg media processing;
- wall-clock/RAM/disk/IO measurement;
- process interruption/restart on the real runtime;
- provider calls under separate authority;
- protected-media validation;
- real visual/audio human observation;
- real production-like render/QC.

Historical precedent is not a reason to classify something as 2C.

The controlling question is:

> Could ChatGPT correctly author, bind, validate, or rehearse this artifact against the final repository interfaces without performing the real experiment?

If yes, prefer 2A or 2B.

### 4.4 2B-CLOSURE — one DeepSeek technical-closure pass before 2C

2B-CLOSURE is **not** a fourth scientific task class. It is a single bounded technical pass after the ChatGPT 2A and 2B waves have been taken as far as they can truthfully go.

Its input is the union of explicitly recorded unresolved 2A/2B items such as:

- local harness/runtime verification that ChatGPT/GitHub could not execute;
- environment-specific integration failures;
- bounded implementation defects discovered during local verification;
- exact technical gaps that require the user's local machine or DeepSeek tooling but do not yet constitute the scored empirical experiment.

2B-CLOSURE may:

- run exact frozen synthetic/generated/non-protected verification commands;
- reproduce local/runtime defects;
- perform bounded technical remediation under explicit owner authority;
- use DeepSeek subagents aggressively for independent verification/debugging;
- return machine-readable closure evidence to the Chapter-2 coordinator.

2B-CLOSURE may not:

- run the scored/real Chapter-2 benchmark or validation;
- use protected/archive media unless separately authorized;
- call providers/models unless separately authorized for a non-scored prerequisite;
- change the estimand, metric, denominator, exclusion rule, treatment arm, threshold, population, or preregistered analysis;
- silently widen Chapter-1 product authority.

A 2A/2B technical item may remain provisionally incomplete until this pass. **2C cannot start until the closure pass has either closed it or explicitly classified it as non-blocking/deferred under the frozen protocol.**

---

## 5. Complete Chapter-2 work taxonomy

### 5.1 Gate 0 — diagnostic retrieval outcome

2A concerns:

- useful-moment operational definition;
- metadata baseline definition;
- semantic-arm conceptual definition;
- query taxonomy;
- evaluation unit;
- held-out/split rules;
- leakage controls;
- human relevance-label rubric;
- missing/no-result handling;
- primary/secondary estimands;
- diagnostic success/failure criteria;
- paired comparison and uncertainty plan;
- artifact/provenance requirements.

2B concerns:

- exact final retrieval API binding;
- metadata-baseline runner;
- semantic-arm runner;
- query/run manifests;
- output validators;
- metric calculator;
- label import/export adapters;
- synthetic rehearsal;
- exact DeepSeek execution packets.

2C concerns:

- actual authorized corpus/sample execution;
- real retrieval outcomes;
- real human labeling where required;
- real timing/resource measurements;
- scored/held-out comparison where separately authorized.

### 5.2 Gate 1 — representation/capability benchmark

2A concerns:

- treatment-axis taxonomy;
- model/provider-neutral capability descriptors;
- modality combinations;
- comparison populations;
- benchmark estimands;
- quality/cost/latency/resource dimensions;
- failure/missing-output accounting;
- leakage controls;
- capability-eligibility rules;
- nonclaim semantics;
- evidence-package requirements.

2B concerns:

- exact treatment-axis bindings to final Gate-1 framework;
- candidate-arm manifests;
- runner/config generators;
- result validators;
- deterministic comparison/recomputation scripts;
- resource/cost parsers;
- synthetic multi-arm rehearsals;
- exact execution packets.

2C concerns:

- actual model/provider/local-model execution;
- model loading or provider calls;
- real latency/cost/resource collection;
- real benchmark outcomes.

A winner is never preregistered as fact. Winner/superiority decisions occur only from valid measured results and separate owner decision where required.

### 5.3 Gate 2 — reliability / scale

2A concerns:

- workload tiers;
- source-count/index-size tiers;
- cold/warm/restart scenarios;
- interruption/failure taxonomy;
- idempotency/recovery estimands;
- latency/throughput/RAM/disk/IO metrics;
- contention protocol;
- cache effectiveness metrics;
- deficit-to-mechanism eligibility criteria;
- no-premature-adoption rules.

2B concerns:

- workload/config generators;
- restart/fault execution scripts;
- process monitors;
- metric collectors;
- artifact validators;
- exact run-order manifests;
- repeatability/recovery analyzers;
- deterministic deficit reducer;
- execution packets.

2C concerns:

- actual archive-scale or representative local workloads;
- real process interruption/restart;
- wall-clock/resource measurement;
- multi-process contention;
- measured infrastructure deficits.

Infrastructure adoption remains evidence-gated; 2A/2B may define eligibility but cannot preselect Redis/Kafka/vector services/schedulers.

### 5.4 Gate 3 — editorial / render / QC validation

2A concerns:

- editorial usefulness rubric;
- temporal-boundary QC protocol;
- source-attribution checks;
- human-decision review form;
- visual/audio observation rules;
- technical render/QC rubric;
- inter-rater design;
- unacceptable-artifact taxonomy;
- blind-review strategy;
- production-readiness evidence criteria.

2B concerns:

- binding rubric fields to final decision/plan/receipt/QC schemas;
- review-form schemas;
- QC validators;
- render/run manifests;
- PTS/timebase comparison helpers;
- result parsers;
- inter-rater/statistical scripts;
- synthetic/generated-media rehearsal;
- exact execution packets.

2C concerns:

- protected/real-media validation when authorized;
- real visual/audio observation;
- real source-vs-render inspection;
- production-like render/QC where explicitly authorized.

### 5.5 Cross-gate empirical governance

2A concerns:

- experiment/run/attempt identity model;
- preregistration versioning;
- artifact-lineage principles;
- evidence-class enforcement;
- missingness/exclusion conventions;
- confidence intervals;
- resampling/bootstrap conventions;
- multiplicity policy;
- denominator/frozen-population policy;
- cost accounting semantics;
- reproducibility package;
- decision ledger;
- measurement-versus-interpretation separation.

2B concerns:

- shared run-envelope implementation;
- common manifest schema;
- exact repository path conventions;
- common statistics library/scripts;
- result-table generators;
- provenance validator;
- reproducibility-pack builder;
- cross-gate report assembler.

2C concerns:

- only measured values supplied by real execution or authorized human observation.

---

## 6. Chapter 2A topology — five parallel ChatGPT roots

The natural 2A decomposition remains five roots, but with a shared kernel already frozen by this master design.

```
P — Gate-0 Diagnostic Evaluation Architecture
Q — Gate-1 Representation/Capability Benchmark Architecture
R — Gate-2 Reliability/Scale Empirical Architecture
S — Gate-3 Editorial/QC Validation Architecture
T — Cross-Gate Statistics, Evidence & Preregistration
```

All five may start concurrently after owner approval of the future 2A orchestration plan.

### 6.1 Why five roots

Fewer roots would overload one context with materially different scientific designs and reduce parallelism.

More roots would split tightly coupled Gate-specific estimand/protocol decisions into artificial fragments and increase reconciliation overhead.

T remains separate because cross-gate statistics/evidence rules need independence from any one Gate's desired outcome.

### 6.2 Shared 2A kernel

All roots consume these immutable master rules:

- evidence taxonomy;
- A/B/C phase classification;
- no empirical claims from design/synthetic work;
- no Chapter-1 product writes;
- no provider/model/protected-media authority;
- experiment IDs must be immutable and versioned;
- denominators/missingness/exclusions are preregistered before scored execution;
- Gate-specific outcomes cannot silently alter cross-gate statistical conventions after seeing results.

### 6.3 Root P

Mission: freeze the Gate-0 diagnostic evaluation protocol.

Write family after planning approval:

`docs/chapter2/2a/gate0/**`

No product code.

### 6.4 Root Q

Mission: freeze model/provider-neutral Gate-1 benchmark science.

Write family:

`docs/chapter2/2a/gate1/**`

No provider/model execution.

### 6.5 Root R

Mission: freeze Gate-2 workload/reliability empirical protocol and deficit-to-mechanism decision rules.

Write family:

`docs/chapter2/2a/gate2/**`

No real workload execution or infrastructure adoption.

### 6.6 Root S

Mission: freeze Gate-3 real-media editorial/QC validation science and reviewer methodology.

Write family:

`docs/chapter2/2a/gate3/**`

No protected-media execution.

### 6.7 Root T

Mission: freeze cross-gate preregistration/statistics/evidence conventions.

Write family:

`docs/chapter2/2a/common/**`

T must not overwrite Gate-specific scientific choices. It defines common conventions and identifies conflicts for coordinator reconciliation.

### 6.8 2A convergence

The Chapter-2 coordinator, not a sixth independent feature root, reconciles P/Q/R/S/T into:

`CHAPTER_2A_FROZEN_PROTOCOL_SET`

Conflicts are resolved before 2A is considered complete.

No Chapter-1 interface binding occurs.

### 6.9 Mandatory branch isolation

The five 2A ChatGPT instances MUST NOT concurrently write one shared branch.

The later orchestration plan must create:

- one immutable 2A planning anchor;
- one separate branch for each of P/Q/R/S/T;
- exact disjoint write paths per root;
- one coordinator-owned convergence branch.

Each root may write only its own protocol family and its own compact handoff/state path. A root may not update a sibling branch or the convergence branch.

### 6.10 2A decision-state vocabulary

Every material protocol decision is classified as one of:

```
FROZEN_SCIENTIFIC_CORE
DEFERRED_INTERFACE_BINDING
CONDITIONAL_ON_PRIOR_GATE_EVIDENCE
```

2A freezes only the scientific core that is safe before final software interfaces exist.

If final software cannot expose a load-bearing frozen estimand or observation required by the protocol, 2B must open:

```
SOFTWARE_OBSERVABILITY_GAP
```

It may not silently weaken the protocol to fit the software. Resolution requires either separately authorized product remediation or an explicit versioned protocol amendment before scored execution.

---

## 7. Chapter 2B topology — ChatGPT after immutable Chapter-1 closure

### 7.1 Entry condition

2B does not start merely because a calendar milestone is reached.

It requires:

1. Root O has produced an immutable software candidate;
2. the owner/coordinator accepts that candidate as the Chapter-1 software baseline for empirical binding;
3. exact final interface/schema/CLI/product identities are recorded;
4. 2A protocol set is frozen or explicitly versioned.

Canonical-main merge is a separate decision. 2B may bind to the immutable O candidate SHA if that is the accepted software baseline.

### 7.2 Two-step 2B topology

```
T2 — Shared Execution/Result Contract Binding
        |
        +---- P2 Gate-0 harness binding
        +---- Q2 Gate-1 harness binding
        +---- R2 Gate-2 harness binding
        +---- S2 Gate-3 harness binding
                         |
                         v
                  U2 — 2B Integrator
```

T2 is intentionally small and first because common run/manifest/result/provenance code is a shared dependency. Gate-specific roots then write disjoint harness families.

### 7.3 T2 outputs

Potential write family, exact paths frozen later:

- `experiments/chapter2/common/**`;
- common run/attempt manifest schemas;
- shared provenance/result-envelope code;
- statistics/reproducibility helpers.

T2 cannot change final Chapter-1 product behavior merely to simplify Chapter 2.

### 7.4 P2/Q2/R2/S2 outputs

Each binds its frozen 2A protocol to final software interfaces and may author:

- runners;
- config generators;
- manifest generators;
- validators;
- metric/statistics adapters;
- synthetic rehearsals;
- exact execution packets;
- expected artifact trees;
- refusal/stop conditions.

Suggested disjoint families:

- `experiments/chapter2/gate0/**`
- `experiments/chapter2/gate1/**`
- `experiments/chapter2/gate2/**`
- `experiments/chapter2/gate3/**`

### 7.5 U2 — ChatGPT integration

U2 integrates common + gate-specific harnesses, checks interface drift, runs repository-level synthetic rehearsals where possible, and produces immutable execution packet families for 2C.

U2 is not permitted to execute real empirical work.

### 7.6 2B-CLOSURE — aggregated DeepSeek technical closure

After U2, the coordinator creates a single closure ledger over all remaining 2A/2B technical gaps.

Every execution-relevant artifact is classified:

```
CHATGPT_VERIFIED
DEEPSEEK_LOCAL_CLOSURE_REQUIRED
NON_BLOCKING_DEFERRED
```

The second class is collected into one bounded DeepSeek closure Goal rather than dispatched piecemeal during 2B.

That Goal receives:

- exact frozen candidate/interface SHAs;
- exact unresolved-item IDs;
- exact verification commands;
- permitted write surfaces;
- expected artifacts;
- refusal/stop conditions;
- explicit prohibition on scored 2C execution.

It may repair bounded technical defects under explicit authority, then rerun the required verification. It does not choose or redesign the experiment.

No scored empirical packet may execute until every load-bearing closure item is closed.

---

## 8. Chapter 2C topology — irreducible real/local execution

2C is executor-agnostic. It is a packet-execution/observation layer, not an experiment designer.

Possible execution actors include:

```
MACHINE_LOCAL_EXECUTOR
HUMAN_OBSERVER
AUTHORIZED_PROVIDER_EXECUTOR
```

DeepSeek is the preferred machine/local automation engine where useful, but DeepSeek is not the definition of 2C.

Each executable packet MUST bind:

- protocol version;
- software candidate SHA;
- harness SHA;
- exact run/attempt ID;
- authorized input population/sample;
- model/tool/config identity;
- expected outputs;
- stop/refusal conditions;
- runtime metrics;
- artifact destinations;
- provenance fields;
- error vocabulary;
- rerun semantics;
- explicit nonauthority statements.

A machine/local executor MAY debug runtime defects within later explicit authority, but MUST NOT silently modify:

- estimand;
- metric;
- denominator;
- exclusion rule;
- treatment definition;
- sample/population;
- benchmark arm;
- success threshold;
- Gate decision rule.

A necessary protocol change invalidates the affected preregistered run and returns to ChatGPT/owner adjudication.

### 8.1 Evidence-dependent execution graph

The executable Gate graph is not assumed to be one serial chain.

Examples:

- Gate-0 real diagnostic outcome may gate whether broader Gate-1 study is justified.
- Gate-1 execution is separately authorized and cannot assume a winner.
- Gate-2 empirical scale work may proceed only on a sufficiently stable operational substrate and cannot preselect infrastructure.
- Gate-3 protected/real-media validation requires separate media/observation authority and may have dependencies on eligible candidates/edit plans.

Reversible preparation may overlap; evidence-dependent conclusions cannot.

### 8.2 Post-run ChatGPT return loop

After each meaningful 2C run batch:

```
real/local execution artifacts
  -> ChatGPT artifact integrity audit
  -> statistics/recomputation
  -> anomaly/failure clustering
  -> protocol-conformance check
  -> result interpretation
  -> targeted rerun recommendation, if justified
```

This prevents any local executor from being both executor and sole interpreter of its own expensive run.

---

## 9. Branch and write-ownership model

### 9.1 Current 2A planning

This master design lives only on:

`planning/chapter2-chatgpt-first-empirical-program-v1`

2A roots, when later authorized, receive **five separate planning branches from one immutable 2A anchor**, with exact disjoint path ownership. A shared concurrent writer branch is prohibited.

### 9.2 Chapter-1 isolation

While Chapter 1 is active, Chapter 2A MUST NOT write:

- `src/**`;
- `schemas/**` used by Chapter-1 product;
- `tests/**` for Chapter-1 product;
- I/J/K/L/M/N/O branches;
- Chapter-1 orchestration state.

2A does not require Chapter 1 to adapt to preliminary empirical plans.

### 9.3 2B isolation

2B begins from an immutable accepted O candidate, not a moving I/J/L/M branch.

Harness work is separated from product behavior wherever possible.

If 2B discovers that final Chapter-1 product code genuinely lacks a capability required by an approved empirical protocol, this becomes a new explicit software-gap decision. 2B must not silently widen itself into product repair.

---

## 10. Scientific and statistical integrity

Every Gate-specific preregistration must distinguish:

- population;
- sampling frame;
- evaluation unit;
- treatment/arm;
- estimand;
- primary and secondary metrics;
- denominator;
- missingness;
- exclusions;
- failure states;
- uncertainty;
- multiplicity;
- stop rules;
- decision threshold, if legitimately predefinable;
- descriptive versus inferential claims.

Rules:

1. no metric is selected after seeing scored outcomes and then presented as preregistered;
2. runtime failures do not silently shrink frozen denominators unless the protocol explicitly defines that estimand;
3. exclusions require recorded reason and timing;
4. human labels/observations preserve reviewer identity/version and provenance without leaking forbidden information into evaluation;
5. synthetic labels are never represented as real human observation;
6. a null/negative result is an admissible outcome;
7. “no eligible winner” and “no infrastructure mechanism justified” are valid terminal empirical results;
8. provider/model neutrality is preserved until evidence and owner decision justify otherwise;
9. before the first scored 2C run for a protocol version, metric/statistics code identity, protocol identity, run-manifest identity, and expected-result schema are frozen together;
10. any outcome-visible change to analysis code requires a new version and explicit label; it may not be represented as the original preregistered analysis.

---

## 11. Estimated work allocation

These are planning estimates, not quotas.

Central estimate:

```
2A ChatGPT-now:                 ~35%
2B additional ChatGPT:         ~30%
2C irreducible local execution:~35%
```

Plausible ranges:

```
2A: 30–40%
2B: 25–35%
2C: 25–40%
```

Thus a plausible **55–70%** of Chapter-2 engineering/analysis authoring can remain ChatGPT-side before real/scored execution. A small additional non-ChatGPT share may be consumed by 2B-V local verification where GitHub/ChatGPT cannot execute required harness checks. The majority of physical compute/media/model workload still naturally occurs in 2C.

These percentages MUST NOT drive task creation. If a task is not durable/useful, it is omitted even if that lowers the ChatGPT share.

---

## 12. DeepSeek minimization strategy

The desired DeepSeek prompt shape in 2C is:

> Execute packet X against authorized inputs Y using frozen protocol Z; return exact artifacts A/B/C; do not alter metrics, samples, arms, or decision rules.

The undesired prompt shape is:

> Figure out how to benchmark the system and tell us which approach is best.

ChatGPT therefore absorbs, where possible:

- experimental design;
- preregistration;
- interface binding;
- harness authoring;
- manifest creation;
- validators;
- statistics code;
- artifact audit;
- result synthesis;
- rerun adjudication.

2B-V/2C local execution actors retain the physical/local operations ChatGPT cannot truthfully perform; DeepSeek remains preferred for machine-local automation where useful.

---

## 13. Completion semantics

### 13.1 2A complete

Only when:

- P/Q/R/S/T outputs exist;
- conflicts are reconciled;
- every material task is classified A/B/C;
- protocols are interface-independent;
- no empirical evidence is claimed;
- all preregistration decisions that can safely be frozen now are frozen/versioned.

### 13.2 2B complete

Only when:

- immutable Chapter-1/O candidate is bound;
- common harness contract is implemented;
- gate-specific harnesses bind exact final interfaces;
- synthetic rehearsals/validators pass in the available ChatGPT/GitHub environment;
- the aggregated 2B-CLOSURE DeepSeek pass has closed every load-bearing local/runtime/verification gap left by 2A and 2B;
- no unresolved load-bearing technical gap is eligible for scored 2C execution;
- every 2C packet is deterministic and authority-bounded;
- no silent product-code widening occurred.

### 13.3 2C complete

No single global “Chapter 2 complete” is assumed.

Each gate/outcome closes only when its authorized empirical protocol has executed and its evidence package survives independent verification.

Portfolio-level completion requires explicit synthesis after the actual outcomes exist.

---

## 14. Rejected alternatives

- **Start all benchmark/product harness code during Chapter 1:** rejected for stale-interface/write-collision risk.
- **Wait entirely for O:** rejected because it wastes safe protocol-design parallelism.
- **Start DeepSeek immediately after O:** rejected because substantial ChatGPT interface-binding/harness work remains.
- **One giant ChatGPT Chapter-2 root:** rejected for context coupling and weak parallelism.
- **Many micro-roots per metric/artifact:** rejected for integration overhead and fake concurrency.
- **Let each Gate define its own statistics/evidence semantics:** rejected for cross-gate inconsistency.
- **Let T centrally dictate Gate-specific scientific estimands:** rejected because cross-gate governance should not overwrite domain-specific protocol design.
- **Treat 2C as one monolithic execution job:** rejected because Gate authority and evidence dependencies differ.
- **Allow executor to adapt protocol during runtime:** rejected because it destroys preregistration integrity.
- **Use percentages as workload quotas:** rejected because the goal is useful accepted work, not visible ChatGPT share.

---

## 15. Reconsideration triggers

Revisit this architecture if:

1. Chapter 1 changes the Gate definitions or durable project mission, not merely APIs;
2. O reveals that one or more empirical capabilities assumed by 2A are absent from the final software;
3. 2A roots discover that a supposedly interface-independent decision actually requires implementation knowledge;
4. cross-gate statistical conventions cannot be reconciled without changing a Gate-specific primary estimand;
5. 2B requires mutation of final product code rather than harness/adapters;
6. provider/model availability changes the scientifically valid treatment matrix;
7. no real benchmark/protected-media execution is authorized;
8. Gate 0 produces an outcome that removes the rationale for a broader Gate-1 path;
9. Gate 2 evidence shows no scale mechanism is justified;
10. Chapter-2 local-execution capabilities available to ChatGPT materially change.

---

## 16. Owner-visible execution sequence

### While Chapter 1 continues

```
OWNER APPROVES THIS DESIGN
        |
        v
write Chapter-2 orchestration plan
        |
        v
launch P + Q + R + S + T as ChatGPT planning roots
        |
        v
coordinator reconciles -> CHAPTER_2A_FROZEN_PROTOCOL_SET
```

No Chapter-1 product interference.

### After Chapter 1 closes

```
O immutable candidate accepted
        |
        v
T2 common binding
        |
        +--> P2
        +--> Q2
        +--> R2
        +--> S2
                 |
                 v
             U2 integration
                 |
                 v
       one 2B-CLOSURE DeepSeek technical pass
                 |
                 v
       frozen Chapter-2C run packets
```

### Actual empirical execution

```
separately authorized 2C packet
        |
        v
authorized real/local execution
(DeepSeek machine executor and/or human/provider actor as applicable)
        |
        v
ChatGPT audit/statistics/falsification
        |
        +--> accept evidence package
        |
        +--> targeted rerun packet
        |
        +--> protocol change -> invalidate/re-preregister affected run
```

---

## 17. Authority/non-authority statement

This design authorizes no execution by itself.

It creates no authority for:

- P/Q/R/S/T launch;
- 2B code writing;
- real/local 2C execution;
- provider/model calls;
- model downloads;
- protected/archive media;
- scored/held-out datasets;
- production render/export;
- Gate promotion;
- canonical-main merge.

Each later phase requires the appropriate owner-approved plan/prompt and exact current repository anchors.

---

## 18. Initial eight-pass iterative refinement record

**Historical initial-draft record.** Where this section differs from §18A, the post-draft brainstorming + Improved Six-Cycle refinement in §18A controls.

### Pass 1 — authority / scope

Verified:

- no Chapter-1 authority widened;
- no provider/model/protected-media authority created;
- no Gate-promotion authority created;
- no canonical-main mutation authorized;
- 2C remains separately authorized.

Repair made: 2B entry condition binds an immutable accepted O candidate rather than assuming canonical-main merge.

### Pass 2 — dependency / stale-base risk

Verified every 2A output can be authored without final API names/shapes.

Moved all exact runner/API/schema-adapter work to 2B.

Moved all physical/local/model/media/resource measurement to 2C.

### Pass 3 — parallelism / ownership

P/Q/R/S/T receive disjoint Gate/common document families.

T cannot overwrite Gate-specific protocols.

2B uses T2-first shared binding followed by disjoint P2/Q2/R2/S2 families to avoid concurrent common-harness writers.

Repair made: 2A convergence is coordinator-owned rather than introducing a sixth feature writer.

### Pass 4 — scientific / evidence quality

Added explicit estimand, denominator, missingness, exclusion, uncertainty, multiplicity, and preregistration timing requirements.

Added valid null outcomes:

- no Gate-1 winner;
- no Gate-2 infrastructure mechanism justified.

Confirmed synthetic/design artifacts do not create empirical evidence.

### Pass 5 — ChatGPT / DeepSeek economy

Re-tested every candidate 2C category.

Moved to 2B:

- runner authoring;
- config/manifests;
- validators;
- metrics/statistics code;
- parsers;
- report generators;
- synthetic rehearsal;
- execution packet generation.

2C now contains primarily irreducible local/real execution.

### Pass 6 — falsification

**If Chapter 1 changes interfaces completely:** 2A survives; 2B binds only after O.

**If a model/provider arm disappears:** Q protocol is versioned and treatment matrix can be revised before execution; no result is fabricated.

**If no real benchmark is authorized:** 2A/2B remain preparatory artifacts; 2C does not run.

**If Gate 0 fails:** broader Gate-1 execution is not assumed; outcome-dependent path can terminate.

**If Gate 1 has no eligible winner:** valid empirical outcome.

**If Gate 2 shows infrastructure unnecessary:** valid outcome; no mechanism is adopted.

**If 2A cannot map to final software:** 2B records a software-gap decision; it does not silently change the protocol or Chapter-1 product.

**If P/Q/R/S/T statistical assumptions conflict:** coordinator/T reconciliation blocks 2A freeze until explicit resolution.

### Pass 7 — repair

Repairs incorporated:

- initial draft selected Model 4R rather than raw Model 4; §18A later refined this to Model 4R-V;
- added post-2C ChatGPT audit loop;
- added T2-first 2B common binding to avoid writer collision;
- made Gate execution outcome-dependent rather than assuming all Gates run serially;
- separated accepted O candidate from canonical-main merge;
- made null/no-winner/no-mechanism outcomes first-class;
- prohibited executor-side protocol adaptation.

### Pass 8 — final consistency / verification

Checked:

- terminology: 2A/2B/2C consistent throughout;
- initial topology: P/Q/R/S/T -> 2A freeze -> O-bound T2/P2/Q2/R2/S2 -> U2 -> 2C; §18A later inserted 2B-V between U2 and scored 2C where local verification is required;
- root names: placeholders only, execution prompts not created;
- phase transitions: explicit and evidence-gated;
- ownership: disjoint planning/harness families;
- authority: no hidden execution/main/Gate authority;
- Chapter-1 relationship: consumer only;
- completion semantics: phase-specific, not vague percentage completion.

No placeholder requirement remains.

---

## 18A. Post-draft brainstorming + Improved Six-Cycle refinement

After the initial draft and eight-pass self-review, the design was subjected to a second, explicit Superpowers brainstorming pass plus the project Improved Six-Cycle protocol:

`docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/CHAPTER2_POST_DRAFT_BRAINSTORMING_AND_SIX_CYCLE_REVIEW.md`

The six cycles were:

1. authority/current-state reconstruction;
2. candidate/option generation;
3. dependency/contract/write-domain falsification;
4. behavioral/adversarial falsification;
5. authority/safety/convergence/wall-clock value;
6. final composition.

Material changes produced by that review:

- Model 4R -> **Model 4R-V**;
- separate branches became mandatory for P/Q/R/S/T;
- T remains parallel in 2A rather than becoming a serial prerequisite;
- 2A decisions gained `FROZEN_SCIENTIFIC_CORE / DEFERRED_INTERFACE_BINDING / CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`;
- `SOFTWARE_OBSERVABILITY_GAP` became the explicit response when final software cannot support a frozen estimand;
- the earlier per-artifact 2B-V bridge was later consolidated by owner refinement into one post-2B DeepSeek technical-closure pass, so unresolved ChatGPT/local gaps are closed together before scored empirical execution;
- 2C became executor-agnostic rather than synonymous with DeepSeek;
- preregistered analysis code identity must be frozen before scored outcomes are observed.

Rejected alternatives and reconsideration triggers are preserved in the six-cycle review rather than discarded.

---

## 18B. Owner refinement — consolidate local verification into one pre-2C DeepSeek closure pass

After reviewing Model 4R-V, the owner simplified the local-verification topology:

> Instead of sending scattered local-verification work to DeepSeek during 2B, first let ChatGPT exhaust 2A and 2B. Then run one DeepSeek pass that closes the remaining technical/local gaps, and only after that begin the real/scored 2C work.

This refinement is adopted.

The resulting architecture is **Model 4R-C**:

```
2A ChatGPT
  -> Chapter-1 O final candidate
  -> 2B ChatGPT
  -> 2B-CLOSURE DeepSeek technical closure
  -> 2C real/scored execution
  -> ChatGPT post-run audit/statistics/falsification
```

Why this is preferable:

- fewer fragmented ChatGPT↔DeepSeek handoffs;
- DeepSeek receives a consolidated closure ledger rather than isolated verification requests;
- 2A/2B can truthfully remain “as complete as ChatGPT can make them” without pretending every local property is already verified;
- the boundary between **software/harness closure** and **scientific empirical execution** becomes clearer;
- the 2C executor starts from a technically closed packet set rather than discovering preventable harness defects during scored runs.

The closure pass is allowed to repair bounded technical issues only under explicit write authority. It may not redesign the protocol or consume scored real outcomes.

---

## 19. Design acceptance checklist

Before writing the Chapter-2 orchestration plan, the owner should confirm:

- Model 4R-C is the desired architecture;
- 2A uses five concurrent ChatGPT roots P/Q/R/S/T;
- each 2A root uses a separate branch with disjoint ownership;
- 2A remains product-code-free;
- 2A protocol decisions distinguish frozen scientific core from deferred interface binding;
- 2B waits for an immutable accepted O candidate;
- T2 precedes gate-specific 2B harness roots;
- after 2A+2B, one DeepSeek 2B-CLOSURE Goal closes remaining local verification/runtime/bounded technical gaps;
- no unresolved load-bearing technical gap enters scored 2C execution;
- 2C is packetized, executor-agnostic, and separately authorized;
- post-run ChatGPT audit is mandatory before outcome synthesis;
- DeepSeek is reserved primarily for machine-local execution rather than experiment design;
- no P/Q/R/S/T execution prompt is generated before the later orchestration-plan approval.

---

## 20. Next planning gate

Per Superpowers architectural workflow, this written spec requires owner review before the writing-plans stage.

Therefore this design intentionally does **not** create the Chapter-2 implementation/orchestration plan yet.

After owner approval, the next artifact should be a detailed plan that freezes:

- one immutable 2A anchor and exact separate P/Q/R/S/T branch names;
- exact P/Q/R/S/T write + compact handoff paths;
- root prompt contracts;
- convergence procedure;
- Chapter-1 observation/binding rules;
- 2A decision-state vocabulary and software-observability-gap handling;
- 2B transition packet;
- T2/P2/Q2/R2/S2/U2 topology;
- the aggregated 2B-CLOSURE ledger, DeepSeek closure Goal, write authority, verification packet, and return semantics;
- 2C actor/authority packet semantics;
- remote durability/handoff formats;
- validation/verification commands appropriate to planning artifacts.

No Chapter-2 root is launched by this design document.
