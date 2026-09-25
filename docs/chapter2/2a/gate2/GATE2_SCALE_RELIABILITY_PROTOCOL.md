# Gate 2 Scale / Reliability Protocol

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-r` — Gate-2 Reliability / Scale Empirical Architecture  
**Chapter:** 2A — ChatGPT-now, interface-independent protocol design  
**Stage:** 01 — bootstrap, scope, and scale/reliability question  
**Authority class:** protocol/scientific design only; no empirical execution or infrastructure adoption  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`

## 1. Purpose and empirical question

Gate 2 asks:

> What reliability and scale mechanisms, if any, are justified by measured workload and failure evidence?

The protocol is deliberately mechanism-neutral. It does not ask which infrastructure should be adopted, and it does not assume that archive scale creates a reliability deficit. A small workload, a stable workload, or a workload with no material deficit is a valid empirical result.

This Stage 01 artifact establishes the scientific skeleton that later Root-R stages will refine. It does not freeze exact workload thresholds, metric formulas, interruption schedules, mechanism families, implementation bindings, or execution packets.

## 2. Authority and non-authority

This protocol freezes only interface-independent scientific constraints authorized for Chapter 2A.

It does **not** authorize:

- real/archive/protected-media execution;
- provider or model calls;
- model/checkpoint download;
- scored empirical execution;
- production render/export;
- Gate promotion;
- mutation of Chapter-1 product code or schemas;
- adoption of Redis, Kafka, a vector database/service, a distributed scheduler, or any other named infrastructure;
- exact API, CLI, schema, process, cache-control, telemetry, or filesystem bindings.

Current implementation symbols and infrastructure choices are not frozen science.

The current repository handoff is used only as conceptual background: Gate 2 is `M3_SYNTHETIC_READY`; real reliability/scale deficit remains `NOT_OBSERVED`; mechanism justified is `NONE`; real workload measurement and infrastructure adoption remain separately gated. Those current-state facts are not converted into future empirical outcomes by this protocol.

## 3. Evidence discipline

Measured workload and failure evidence must remain distinguishable from design assumptions and constructed test conditions.

- A synthetic or deliberately injected interruption is a **constructed condition**. It is not an observed production failure.
- A retry is an additional attempt, not evidence that the first attempt succeeded.
- A warm-state result must not be presented as cold-state performance.
- A successful survivor subset must not replace the full attempt denominator.
- Missing or unavailable resource measurements must not be silently imputed as zero.
- A mechanism may become eligible for further consideration only from evidence collected under a later authorized protocol; eligibility is not adoption.

No Stage 01 statement upgrades `NOT_OBSERVED` into an evidence class.

## 4. Workload dimensions

Later workload tiers must be defined as explicit vectors over measurable dimensions rather than as guesses about a future production architecture.

The frozen dimension families are:

1. **Corpus/source cardinality** — number of source items or equivalent stable units included in a workload.
2. **Derived/index cardinality and footprint** — number and size of derived/indexed records required by the workload.
3. **Operation volume and mix** — count and declared composition of the operations exercised in one run or attempt.
4. **Working-set size** — the subset of source/derived state expected to be touched by the declared workload.
5. **Concurrency / competing work** — declared concurrent operations or processes used when contention is intentionally studied.
6. **State condition** — cold, warm, restarted, interrupted, or recovered state as separately defined.
7. **Interruption/failure exposure** — whether an attempt is uninterrupted or subjected to a preregistered constructed interruption.
8. **Repeat/attempt structure** — number and identity of repeated attempts used to estimate variability, failure, and recovery behavior.

Exact values and tier boundaries are not frozen in Stage 01. Stage 02 will define them without binding to a named infrastructure.

## 5. Workload tiers

A workload tier is a preregistered combination of workload-dimension values. Tier labels must be operational definitions, not claims such as “production scale” unless later evidence separately establishes that equivalence.

The tier system must satisfy these constraints:

- each tier is reproducible from declared dimension values;
- tiers must permit a valid low/small workload outcome;
- increasing tier labels must not silently change unrelated dimensions;
- exact boundaries must be selected before scored execution;
- a tier must not be defined by whether a specific infrastructure mechanism is enabled;
- no tier may imply that a deficit is expected.

Stage 01 does not assign numeric cut points.

## 6. Cold and warm states

Cold and warm states are scientific conditions, not informal labels.

A **cold-state condition** must declare which reusable state is absent, reset, or not preconditioned before measurement. It must not claim an operating-system or hardware cache was cleared unless later execution can actually establish that condition.

A **warm-state condition** must declare the preconditioning operation that created reusable state and must preserve the resulting state long enough for the intended comparison.

The protocol must keep application-level cache/materialization state separate from operating-system or hardware cache behavior when those can differ. Exact reset/preconditioning commands are deferred to Chapter 2B interface binding.

## 7. Restart and interruption

Restart/recovery evaluation must distinguish at least:

- a clean stop followed by restart;
- a deliberately constructed abrupt interruption;
- restart from a previously completed durable state;
- restart from a partially completed state when the final software supports such a state.

The scientific record must identify whether an interruption was constructed by the experiment or naturally observed during execution. Constructed interruption evidence must never be relabeled as an observed production failure.

Exact process-control commands, signals, kill semantics, persistence boundaries, and restart entry points are deferred to Chapter 2B.

## 8. Contention

Contention is evaluated by comparing declared isolated and competing-work conditions while preserving the same workload definition as far as scientifically possible.

A contention condition must record:

- the intended competing workload;
- concurrency level;
- which resources are shared;
- start/stop overlap semantics;
- failed or incomplete competing attempts.

Background load that is not measured or controlled must be reported as uncertainty, not silently treated as equivalent across attempts.

Exact worker/process topology is not frozen in 2A Stage 01.

## 9. Idempotency

Idempotency concerns logical effects under repeated or resumed execution, not merely whether a command exits successfully.

Later stages must test whether equivalent declared inputs and attempt semantics can cause:

- duplicate logical records;
- duplicated durable work;
- corrupted or contradictory state;
- double-counted outputs;
- inconsistent recovery state;
- non-repeatable externally visible results when repeatability is expected.

The exact equality/canonicalization rules belong to the later Root-R recovery/idempotency stage and, where software field names are required, to Chapter 2B binding.

## 10. Resource metrics

The required metric families are:

- **latency** — elapsed time for declared operation/workload units;
- **throughput** — completed declared work per unit time with failures and exclusions accounted for;
- **RAM** — memory use summarized under a preregistered measurement convention;
- **disk footprint** — durable and temporary storage consumed by the declared workload;
- **disk I/O** — read/write activity under an available, declared measurement method.

A metric is valid only when its unit, denominator, observation window, missingness handling, and attempt membership are declared.

If a metric cannot be observed in an authorized runtime, the result is unavailable for that attempt. It is not zero.

Exact collectors and telemetry fields are Chapter 2B bindings.

## 11. Recovery metrics

Recovery measurement must cover more than restart success.

Later Root-R stages must define estimands for:

- time to regain an eligible operating state;
- work retained after restart/interruption;
- work lost and requiring recomputation;
- duplicated work caused by recovery;
- number of retry/recovery attempts;
- post-recovery integrity or consistency failures;
- completion status after the recovery path.

Recovery outcomes must remain attributable to a specific attempt lineage.

Exact formulas and implementation checks are not frozen in Stage 01.

## 12. Failure accounting

Failure accounting is all-attempt accounting.

Every eligible launched attempt must remain represented, including:

- normal completion;
- timeout;
- process error/abnormal exit;
- constructed interruption;
- recovery failure;
- validation/integrity failure;
- missing metric capture;
- retry or repeated attempt.

Primary throughput or latency summaries must not be computed only from surviving successful attempts without an explicit, preregistered estimand that preserves the full failure denominator.

Retries must be linked to the attempt that motivated them. A successful retry does not erase the original failure.

## 13. Mechanism eligibility

The protocol separates four concepts:

1. **measured deficit**;
2. **mechanism eligibility**;
3. **mechanism selection/adoption**;
4. **Gate promotion**.

Only the first two belong to later empirical analysis under a frozen Gate-2 protocol. Adoption and Gate promotion remain separate owner/governance decisions.

A mechanism class can become eligible for further study only if later measured evidence shows a preregistered deficit that the mechanism is intended to address, with sufficient evidence quality and uncertainty characterization.

Eligibility logic must require, at minimum:

- an explicitly measured deficit;
- a declared workload/scenario population;
- an estimand/metric tied to the deficit;
- a preregistered evidence criterion;
- uncertainty and failed-attempt accounting;
- a causal rationale linking the deficit to the mechanism class;
- no contradictory evidence that makes the proposed mechanism unnecessary or irrelevant.

No named product or infrastructure is preregistered as required.

## 14. Uncertainty

Scale/reliability conclusions must carry uncertainty rather than relying on a single best run.

The later protocol must preserve:

- repeated-attempt variability;
- missing/censored attempts;
- uncertainty for throughput/latency/resource summaries;
- uncertainty around recovery and failure proportions;
- sensitivity to contention or state condition where relevant.

Exact statistical estimators and multiplicity conventions must remain compatible with the cross-gate Root-T statistical contract once frozen. Root R will not invent a conflicting cross-gate statistical default.

## 15. Deferred bindings

The following are deliberately `DEFERRED_INTERFACE_BINDING` and must not be guessed during Chapter 2A:

- final Chapter-1 API and CLI names;
- exact workload/config schema fields;
- process launcher and restart entry points;
- exact cache/materialization reset and warm-up commands;
- telemetry/resource collector field names;
- persistence/checkpoint identifiers;
- exact fault-injection process controls;
- output/result-envelope field mappings;
- Chapter-2 runner, validator, reducer, and packet-generator implementation symbols.

Deferral preserves the frozen scientific core while allowing Chapter 2B to bind it to the accepted Chapter-1 software candidate.

## 16. Outcome states

The empirical program must permit outcomes that do not justify new infrastructure.

| Outcome state | Meaning | Permitted implication |
| --- | --- | --- |
| `NO_MECHANISM_JUSTIFIED` | Valid measured workloads do not show a material preregistered reliability/scale deficit requiring an additional mechanism. | Preserve the simpler system; do not adopt a mechanism merely because one was studied. |
| `INSUFFICIENT_EVIDENCE` | Evidence quantity, quality, missingness, instability, or validity is insufficient to justify a mechanism conclusion. | Collect only separately authorized evidence needed to resolve the insufficiency; do not treat absence of proof as proof of deficit or adequacy. |
| `DEFICIT_OBSERVED_MECHANISM_NOT_ELIGIBLE` | A measured deficit is present, but no evaluated mechanism class satisfies the preregistered eligibility rule. | Record the deficit without forcing infrastructure adoption. |
| `DEFICIT_OBSERVED_MECHANISM_ELIGIBLE` | A measured deficit is present and at least one mechanism class satisfies the preregistered eligibility rule. | The mechanism class may proceed to a separately authorized selection/adoption decision; eligibility is not adoption. |

These are future empirical outcomes. Stage 01 does not assign any of them to current software.

## 17. Decision-state table

Every material Stage 01 decision is classified with exactly one authorized decision state.

| Material decision | Decision state | Stage 01 disposition |
| --- | --- | --- |
| Gate-2 asks which reliability/scale mechanisms are justified by measured workload/failure evidence, not which infrastructure to adopt. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| No-deficit/small-workload results are valid empirical outcomes. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| `NO_MECHANISM_JUSTIFIED` is a legitimate future outcome. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| `INSUFFICIENT_EVIDENCE` is a legitimate future outcome. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Constructed interruptions must not be represented as observed production failures. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Workload tiers are vectors over measurable workload dimensions and must not encode a mechanism choice. | `FROZEN_SCIENTIFIC_CORE` | Frozen at the structural level; numeric tier values are refined in Stage 02. |
| Cold/warm/restart/interruption/contention/idempotency are separate declared scenario dimensions. | `FROZEN_SCIENTIFIC_CORE` | Frozen at the scenario-family level. |
| Failure accounting retains all eligible attempts and does not permit survivor-only masking. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Resource/recovery conclusions require declared denominators, missingness, and uncertainty. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Exact final API/CLI/schema/process/cache/telemetry bindings. | `DEFERRED_INTERFACE_BINDING` | Bind only after the final Chapter-1 software candidate is accepted. |
| Exact Chapter-2 runner/collector/validator implementation symbols. | `DEFERRED_INTERFACE_BINDING` | Chapter 2B only. |
| Real/scored Gate-2 workload execution. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Not authorized by this stage; requires later prerequisite evidence and explicit authority. |
| Mechanism adoption or broader infrastructure hardening. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Requires valid measured deficit/eligibility evidence plus separate authority. |
| Gate promotion. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Not authorized by this stage. |

## 18. Stage boundaries

Stage 01 freezes the question, evidence discipline, required protocol sections, structural scenario families, null-safe outcome space, and decision-state semantics.

Later Root-R stages remain bounded as follows:

- **Stage 02:** workload tiers and resource metrics;
- **Stage 03:** restart, recovery, contention, and idempotency;
- **Stage 04:** mechanism eligibility and decision rules;
- **Stage 05:** falsification and no-premature-infrastructure review;
- **Stage 06:** final reconciliation and handoff.

These boundaries describe future work; they do not authorize automatic execution of any later stage.

## 19. Stage 01 adversarial checks

This skeleton is invalid if any later edit causes one of the following:

- Redis/Kafka/vector DB/vector service/distributed scheduler or another named infrastructure to become an assumed prerequisite;
- a small or no-deficit workload to be treated as protocol failure;
- a synthetic or constructed fault to be described as an observed production failure;
- failed attempts to disappear from denominators;
- retry success to erase original failure evidence;
- warm-state performance to be represented as cold-state performance;
- unavailable metrics to be treated as zero;
- mechanism eligibility to be conflated with adoption;
- current Chapter-1 API/schema names to be frozen as science;
- provider/model/protected-media/scored-execution authority to be inferred from this document.

## 20. Stage 01 disposition

Stage 01 establishes an interface-independent Gate-2 empirical skeleton. It creates no empirical result and selects no infrastructure.

The scientifically valid future result space explicitly includes `NO_MECHANISM_JUSTIFIED` and `INSUFFICIENT_EVIDENCE`.
