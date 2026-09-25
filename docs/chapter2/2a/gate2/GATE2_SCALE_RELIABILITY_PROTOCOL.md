# Gate 2 Scale / Reliability Protocol

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-r` — Gate-2 Reliability / Scale Empirical Architecture  
**Chapter:** 2A — ChatGPT-now, interface-independent protocol design  
**Stages completed:** 01–06 — bootstrap/scope; workload tiers/resource metrics; restart/recovery/contention/idempotency; mechanism eligibility/decision rules; adversarial falsification/no-premature-infrastructure; final reconciliation/terminal handoff  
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


---

## 21. Stage 02 extension — workload tiers and resource metrics

Stage 02 freezes the interface-independent workload model, tier-construction rules, resource/performance metric semantics, and attempt accounting required before later Gate-2 execution can be bound to final software.

This extension does not create empirical evidence. It does not assign any present system a performance, reliability, or scale result. It also does not invent archive-scale numbers where representative values require future authorized population evidence. Absolute workload values are bound prospectively before scored execution; representative labels require an evidence-backed target-population descriptor, while deliberately larger profiles remain stress-only.

The machine-readable companion is docs/chapter2/2a/gate2/GATE2_WORKLOAD_MATRIX.json. Its identifiers are scientific protocol labels, not required runtime field names.

## 22. Workload-dimension model

A workload profile is a complete vector over applicable dimensions. A dimension that is not applicable is recorded as not applicable; it is never silently encoded as zero.

| Dimension | Scientific meaning and boundary | Applicability | Decision state |
| --- | --- | --- | --- |
| source_count | Count of distinct source units admitted to the workload before the measured attempt begins. Duplicate references to the same declared source unit do not inflate the count. | Core for source-bearing workloads. | FROZEN_SCIENTIFIC_CORE |
| source_duration | Sum of declared source-native durations for admitted sources. Duration is unavailable when the source type has no valid duration rather than being guessed. | Core where duration exists. | FROZEN_SCIENTIFIC_CORE |
| source_bytes | Total immutable input bytes represented by the admitted source set when an authorized runtime can observe them. | Optional observable volume axis. | FROZEN_SCIENTIFIC_CORE |
| derived_record_count | Number of derived/index records in the state exercised by the workload. | Only when an accepted prior-gate capability actually creates such state. | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE |
| derived_index_bytes | Durable bytes attributable to the relevant derived/index state, excluding immutable source bytes. | Only when that derived/index state exists. | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE |
| working_set | Declared subset of source/derived state intended to be touched by the measured workload, expressed with the applicable count, duration, and/or byte measures. | Core concept; exact binding follows final software. | FROZEN_SCIENTIFIC_CORE |
| operation_volume | Number of declared eligible workload operations in the measured window. Operation semantics are frozen by scientific role, not by current API/CLI names. | Core. | FROZEN_SCIENTIFIC_CORE |
| operation_mix | Preregistered proportions or counts of scientifically distinct operation roles exercised together. | Only roles supported by the accepted software/capability may be instantiated. | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE |
| query_volume | Count of retrieval/query operations in the measured workload. | Only if Gate-0/Gate-1 outcomes leave a query/retrieval capability eligible for Gate-2 study. | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE |
| candidate_volume | Declared number of candidate items requested, returned, or further processed per query/workload, with the exact semantic boundary frozen before execution. | Only for an eligible candidate-producing capability. | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE |
| concurrency_level | Number of simultaneously eligible operations or competing workload actors in a condition intended to study concurrency/contension. | Only when concurrency is scientifically relevant; Stage 03 defines contention scenarios. | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE |
| state_condition | Declared cold or warm application-state condition under the rules in Section 24. | Core for any cold/warm comparison. | FROZEN_SCIENTIFIC_CORE |
| repeat_structure | Preregistered repetition ordinal and attempt lineage used to characterize variability and failures. | Core. | FROZEN_SCIENTIFIC_CORE |

Exact software field names, paths, commands, process topology, collectors, and reset/preconditioning procedures remain DEFERRED_INTERFACE_BINDING.

## 23. Tier construction and representativeness

Tier names are roles, not performance claims. A tier cannot be changed after outcome visibility to make results look more favorable.

The frozen tier roles are:

1. **CALIBRATION_SMALL** — the smallest scientifically meaningful profile used to verify that a workload definition is executable. It carries no claim of population representativeness.
2. **REPRESENTATIVE_LOWER** — a prospectively selected lower-envelope workload profile derived from an authorized target-population descriptor.
3. **REPRESENTATIVE_TYPICAL** — a prospectively selected central/typical profile derived from the same frozen target-population descriptor and selection rule.
4. **REPRESENTATIVE_UPPER** — a prospectively selected upper-envelope profile derived from the same frozen target-population descriptor and selection rule.
5. **STRESS_ONLY** — a deliberately demanding workload selected to probe limits. It is not representative evidence and may not be relabeled as representative after results are seen.

A representative tier is valid only when all of the following are frozen before scored execution:

- target population and inclusion/exclusion boundary;
- versioned population descriptor or authorized inventory evidence used for tier construction;
- applicable workload dimensions;
- the rule used to select lower/typical/upper values from that descriptor, such as a declared quantile rule or a declared stratified archetype rule;
- exact instantiated dimension values;
- state condition and operation mix;
- tier/profile identity and immutable version.

If those prerequisites are absent, a workload may still be CALIBRATION_SMALL or STRESS_ONLY but must not be called representative.

For scale curves, one dimension should be varied while other material dimensions are held fixed when scientifically feasible. A multivariate representative profile may vary several dimensions together only when the target-population construction rule requires that combination and the complete vector is preregistered.

Changing any tier value, selection rule, role, or target-population descriptor after outcome visibility creates a new prospective workload-matrix version. Prior results retain their original tier identity and are never retroactively relabeled.

Absolute representative values are CONDITIONAL_ON_PRIOR_GATE_EVIDENCE and authorized population information. Their absence in Chapter 2A is intentional and is not permission to guess them.

## 24. Cold and warm measurement conditions

Cold/warm labels are defined at the application-state level unless stronger cache control is separately observed.

**COLD_DECLARED_APPLICATION_STATE** means that the reusable application-level state named by the workload profile has not been preconditioned by a prior eligible measured attempt, or has been prospectively reset to the declared cold condition. Immutable source inputs and any explicitly frozen prerequisite state may still exist.

**WARM_DECLARED_APPLICATION_STATE** means that a preregistered preconditioning workload has been completed and the reusable application-level state it creates is intentionally retained for the measured attempt.

Rules:

- the same declared cold/warm semantic must be used across compared tiers and repetitions;
- the preconditioning workload is not part of the measured attempt latency/throughput window, but its identity and any persistent artifact/resource state are recorded;
- a run must not claim operating-system, filesystem, device, or hardware caches were cleared unless an authorized collector/procedure can establish that fact;
- uncontrolled lower-level cache state is recorded as uncontrolled/not observed, not silently treated as equivalent;
- the exact reset and preconditioning commands are Chapter 2B bindings.

## 25. Performance and resource metrics

Every metric records its scientific unit, subject, observation window, missingness status, and attempt/run membership. Exact collectors and product field names are deferred.

### 25.1 Wall-clock and latency

**attempt_wall_clock_seconds** measures from the prospectively defined attempt-launch boundary to the terminal attempt boundary. It includes initialization, waiting, and finalization inside the declared attempt, but excludes general environment preparation outside that attempt.

**run_wall_clock_seconds** measures from the first included attempt/operation launch to the last included terminal boundary for a declared concurrent or batched run.

**end_to_end_operation_latency_seconds** measures from the prospectively defined eligible-submit boundary to terminal success/failure for the operation. Queue/wait time is included when it is part of the workload path. If active-service time can be separately observed later, it is a secondary metric and must not replace end-to-end latency.

Timeouts, failures, and interruptions retain their observed elapsed time. Their latency is not erased merely because no successful output exists.

### 25.2 Throughput

**completed_work_units** is the count of preregistered workload units that reach the declared valid-completion condition.

**effective_throughput_units_per_second** is completed_work_units divided by the applicable run wall-clock window.

Failed, timed-out, interrupted, invalid, or partial attempts remain in attempt accounting and therefore cannot disappear from the interpretation of throughput. Success-conditioned throughput may be reported only as an explicitly secondary estimand next to all-attempt completion/failure accounting.

The unit of work must be frozen for each workload role before scored execution. Different units are not pooled as though they were interchangeable.

### 25.3 RAM

Required RAM summaries, when observable, are:

- peak resident memory attributable to the declared measurement subject/process set over the attempt/run window;
- optionally, time-weighted mean resident memory under a prospectively declared sampling rule.

The measurement subject must be declared. Host-wide memory or unrelated background processes must not be silently attributed to the workload. If the authorized runtime cannot provide the required measurement, RAM is unavailable for that attempt rather than zero.

### 25.4 Disk footprint and artifact growth

Measure, where observable:

- starting durable footprint attributable to the declared workload state;
- ending durable footprint;
- net durable growth;
- peak temporary/scratch footprint during the measured window;
- count and total bytes of newly produced durable artifacts.

Immutable source bytes are reported separately from derived/index/artifact growth so that source volume is not mistaken for workload-created storage.

### 25.5 Disk I/O

Measure read bytes and write bytes over the declared subject/window when an authorized collector can do so. Operation counts or rates may be secondary if consistently observable.

Unavailable I/O metrics remain unavailable. Collector-induced uncertainty or unsupported attribution is reported rather than imputed.

### 25.6 Other conditional resource metrics

CPU time/utilization and accelerator memory/utilization may be captured as secondary resource metrics when scientifically relevant and consistently observable. Accelerator metrics are CONDITIONAL_ON_PRIOR_GATE_EVIDENCE because no accelerator-dependent representation or model is assumed by this protocol.

Resource metrics are descriptive evidence. Their presence alone does not establish a deficit or justify infrastructure.

## 26. Attempt identity and all-attempt accounting

Every planned workload instance receives a prospective identity before launch. The scientific identity model contains, at minimum:

- immutable workload-matrix version;
- workload-profile/tier identity;
- scenario/state identity;
- repetition ordinal;
- unique attempt identity;
- optional parent/retry relationship;
- launch status;
- terminal execution outcome;
- completion/partial-output status;
- metric-availability map;
- exclusion status and preregistered reason, if any.

Exact cross-gate serialization and final software field names are deferred to the common Chapter-2 binding, but the lineage semantics above are FROZEN_SCIENTIFIC_CORE.

A planned attempt that fails before launch remains recorded as a prelaunch/prerequisite failure. A launched attempt is never deleted from summaries because it failed, timed out, was interrupted, produced only partial output, or lost some metric capture.

Retries and reruns receive new attempt identities. They link to the motivating attempt but never overwrite it. A successful retry cannot transform the prior failed attempt into success.

At minimum, execution accounting must distinguish:

- COMPLETED;
- FAILED;
- TIMEOUT;
- INTERRUPTED_CONSTRUCTED;
- INTERRUPTED_UNPLANNED;
- CANCELLED;
- NOT_LAUNCHED_PREREQUISITE_FAILURE.

Partial output and missing metric capture are recorded independently of the terminal execution outcome so that a nominally completed attempt cannot hide measurement loss.

Exclusions never delete records. Any excluded attempt remains in the frozen denominator ledger with its preregistered exclusion reason.

## 27. Conditional dimensions and prior-gate dependence

Gate 2 measures the workload that actually survives prior scientific selection; it does not assume every possible capability must run.

The following dimensions are explicitly conditional:

- derived_record_count and derived_index_bytes require a selected/eligible prior-gate capability that creates derived/index state;
- query_volume requires an eligible retrieval/query path after Gate-0/Gate-1 evidence;
- candidate_volume requires a candidate-producing path and a prospectively frozen candidate boundary;
- operation_mix may include only operation roles that exist in the accepted Chapter-1 candidate and remain relevant after prior-gate decisions;
- concurrency_level becomes a Gate-2 workload axis only when contention is scientifically relevant; Stage 03 freezes the actual contention design;
- accelerator resource metrics apply only if the eligible capability uses an accelerator and measurement is authorized/available.

A conditional dimension that is not activated is NOT_APPLICABLE, not zero. Omitting it does not count as evidence of low resource use.

## 28. Stage 02 decision-state table

| Material Stage 02 decision | Decision state | Disposition |
| --- | --- | --- |
| Workload profiles are complete vectors over measurable dimensions rather than labels tied to infrastructure. | FROZEN_SCIENTIFIC_CORE | Frozen. |
| Representative tier labels require a prospectively frozen target-population descriptor and construction rule. | FROZEN_SCIENTIFIC_CORE | Frozen. |
| CALIBRATION_SMALL and STRESS_ONLY carry no claim of representativeness. | FROZEN_SCIENTIFIC_CORE | Frozen. |
| Tier roles/values may not be retrospectively changed after outcome visibility; changes create a new prospective matrix version. | FROZEN_SCIENTIFIC_CORE | Frozen. |
| Cold/warm states are application-state declarations unless stronger cache control is actually observed. | FROZEN_SCIENTIFIC_CORE | Frozen. |
| Wall-clock, end-to-end latency, effective throughput, RAM, disk, I/O, and artifact-growth measurement boundaries follow Sections 25–26. | FROZEN_SCIENTIFIC_CORE | Frozen. |
| Failed, partial, timed-out, interrupted, retried, or metric-incomplete attempts remain visible in lineage/accounting. | FROZEN_SCIENTIFIC_CORE | Frozen. |
| Exact runtime field names, collectors, process sets, paths, commands, reset/warm-up procedures, and result-envelope mappings. | DEFERRED_INTERFACE_BINDING | Chapter 2B only. |
| Absolute representative tier values and activation of Gate-0/Gate-1-dependent dimensions. | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE | Bind prospectively from authorized evidence before scored Gate-2 execution. |
| Real/scored workload measurement and any infrastructure adoption. | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE | Still unauthorized here. |

## 29. Stage 02 adversarial checks

Stage 02 is invalid if any later binding permits:

- changing a tier role, tier value, target-population descriptor, or construction rule after seeing performance without creating a new prospective version;
- calling a stress-only workload representative;
- comparing warm and cold results when the application-state semantics differ between arms;
- claiming lower-level caches were cleared without observed evidence;
- dropping failed, partial, timed-out, interrupted, or retried attempts from the lineage ledger;
- reporting survivor-only throughput as the primary all-attempt result;
- treating unavailable RAM/disk/I/O measurements as zero;
- silently changing the work-unit denominator between tiers;
- activating a Gate-0/Gate-1-dependent dimension as though its prior-gate prerequisite were already known;
- binding a current API, CLI, path, provider, model, or named infrastructure choice into the scientific core.

## 30. Stage 02 disposition and stop boundary

Stage 02 freezes the Gate-2 workload-dimension model, tier-role semantics, representativeness rules, cold/warm measurement semantics, resource/performance metric boundaries, and all-attempt lineage requirements.

No empirical performance or reliability result was produced. No provider/model call, model download, protected-media activity, scored execution, production render/export, infrastructure adoption, Gate promotion, or main mutation is authorized or implied.

At Stage 02 close, Stage 03 remained separately launcher-gated. The separately authorized Stage 03 extension follows below; this historical Stage 02 stop statement did not itself authorize that continuation.

---

## 31. Stage 03 extension — restart, recovery, contention, and idempotency

Stage 03 freezes interface-independent reliability scenario families, condition provenance, recovery/idempotency concepts, recovery estimands, and contention questions. It does not prescribe a fault-injection mechanism, process launcher, persistence implementation, queue, scheduler, cache, database, vector service, or multi-writer architecture.

A Stage 03 scenario is a scientific condition. Its implementation is deferred until Chapter 2B can bind the condition to accepted final software without changing the frozen scientific meaning.

No empirical reliability result is created by defining these scenarios.

## 32. Scenario provenance and evidence-state distinction

Every interruption/recovery condition carries one scenario-origin marker in addition to the canonical assertion-level evidence class. These origin markers are provenance/state descriptors, **not** new evidence classes:

| Scenario-origin marker | Meaning | Permitted claim boundary |
| --- | --- | --- |
| `NONE_REFERENCE` | No interruption/failure is intentionally introduced for the reference condition. | Supports reference-condition measurements only. It does not prove failures cannot occur elsewhere. |
| `PROTOCOL_CONSTRUCTED` | The experiment deliberately creates the interruption/fault condition according to a preregistered scenario. | Outcomes may be `MEASURED` behavior under that constructed condition. The constructed event itself must not be described as naturally observed, production incidence, or archive-scale reliability evidence. |
| `OBSERVED_UNPLANNED_RUNTIME_EVENT` | An interruption/failure occurs without being deliberately created by the protocol during an otherwise authorized run. | The occurrence and attributable recovery behavior may be recorded as observed runtime evidence for that run. Generalized failure incidence still requires an appropriate authorized population and sampling design. |

`NOT_OBSERVED` remains an availability/state marker. If no naturally occurring failure has been observed, the protocol must say so rather than using a constructed crash to fill that evidentiary gap.

A constructed interruption can therefore produce measured recovery metrics while real-world failure frequency remains `NOT_OBSERVED`. Those statements are compatible and must not be collapsed.

## 33. Restart, reopen, resume, and interruption scenario families

The frozen Stage 03 scenario families are:

1. **UNINTERRUPTED_REFERENCE** — complete the declared workload without a protocol-constructed interruption. This is the reference for recovery and contention contrasts, not proof of production reliability.
2. **CLEAN_RESTART_FROM_COMPLETED_STATE** — complete a declared durable state, stop cleanly, start a fresh eligible execution context, and validate that the completed durable state remains usable and logically unchanged except for effects explicitly requested after restart.
3. **REOPEN_COMPLETED_DURABLE_STATE** — reopen an already completed durable state in a fresh eligible context without requiring recomputation merely to recover visibility of that state. Exact reopen entry points are deferred.
4. **RESUME_PARTIAL_STATE_AFTER_CONSTRUCTED_INTERRUPTION** — after a preregistered constructed interruption leaves a partial state that the accepted software is capable of representing, resume or continue toward the original declared completion target. If final software has no resumable partial-state semantics, this scenario is `NOT_APPLICABLE`; Chapter 2A does not require adding them.
5. **RESTART_AFTER_CONSTRUCTED_ABRUPT_INTERRUPTION** — restart after a deliberately constructed abrupt interruption and validate retained work, lost/recomputed work, duplicate effects, consistency, and final completeness. Stage 03 does not freeze the signal, kill primitive, crash tool, or exact interruption point implementation.
6. **RECOVERY_AFTER_OBSERVED_UNPLANNED_EVENT** — if an unplanned interruption/failure is actually observed during separately authorized execution, preserve it as its own attributable recovery episode. This family may not be populated synthetically and may remain `NOT_OBSERVED`.
7. **RETRY_AFTER_TERMINAL_FAILURE** — launch a new attempt after a terminal failure when retry is allowed by the frozen execution packet. The retry receives a new identity and never rewrites the failed attempt.

For any interruption family, the prospective scenario definition must identify the scientific interruption window relative to declared workload progress or durability semantics without hard-coding an implementation-specific signal, PID, path, API, or storage primitive.

Where the final software cannot expose a scientifically necessary progress/durability boundary, Chapter 2B must record an observability/binding gap rather than inventing a boundary from outcome data.

## 34. Recovery success and recovery completeness

Recovery success is not equivalent to process restart, command success, or exit status zero.

A recovery episode is **validated complete** only when all applicable preregistered conditions hold:

- the recovery/restart/resume attempt reaches its declared terminal execution condition;
- every logical effect that should have survived the frozen pre-interruption durability frontier is still present and valid;
- effects that were not durably committed before the interruption are either correctly recomputed/completed or explicitly remain pending according to the frozen workload semantics;
- no extra duplicate logical effects were created beyond the prospectively declared expected multiplicity;
- no required logical effect silently disappeared;
- all applicable manifest/index or equivalent authoritative-to-derived consistency checks pass;
- no integrity validator reports contradictory or corrupt durable state;
- attempt, retry, interruption, and recovery lineage is complete enough to attribute every counted effect and failure.

If execution exits successfully but any required integrity/completeness condition fails or is unavailable, the episode is not silently promoted to validated recovery success. Its execution outcome and recovery-validation outcome remain separate.

## 35. Idempotency and integrity concepts

Stage 03 freezes the following concepts without freezing storage implementation:

**Idempotency.** Repeating an operation under a preregistered equivalence relation and logical target must not create more logical effects than the expected multiplicity. Idempotency is judged on logical durable effects, not only on identical bytes, identical process output, or zero exit status.

**Duplicate prevention.** After repeated, retried, reopened, restarted, or resumed execution, the count of extra logically equivalent durable effects above the prospectively declared expected multiplicity is zero for an idempotency-success claim. The equivalence rule and expected multiplicity must be frozen before outcome visibility.

**Committed-row preservation.** A committed row is a protocol-neutral durable logical record that crossed the prospectively declared durability boundary before interruption. The exact database/table/storage representation is deferred. Recovery must preserve every applicable committed row and its required identity/content semantics unless the frozen workload explicitly defines a valid supersession operation.

**Manifest/index consistency.** When accepted final software has an authoritative manifest-to-derived/index relationship, post-recovery validation must detect missing required derived entries, dangling entries, contradictory identity/revision bindings, or multiplicity violations under the frozen scientific equivalence rules. If no such relationship exists in final software, this concept is `NOT_APPLICABLE`; Stage 03 does not require inventing one.

**Recovery completeness.** The validated post-recovery state contains every effect that should survive, contains no unauthorized duplicate effect, accounts for work that must be recomputed or remains pending, and passes all applicable integrity/consistency checks.

Exact canonicalization, record keys, schemas, commit markers, manifest fields, index identifiers, and validator commands remain `DEFERRED_INTERFACE_BINDING`.

## 36. Recovery and idempotency estimands

The frozen estimand families are:

| Estimand | Scientific definition | Important denominator / missingness rule |
| --- | --- | --- |
| `validated_recovery_success_proportion` | Recovery episodes satisfying every applicable completion/integrity requirement in Section 34 divided by all eligible launched recovery episodes. | Failed, timed-out, integrity-failed, and incomplete episodes stay in the denominator; preregistered exclusions remain ledgered. |
| `recovery_time_to_validated_eligible_state_seconds` | Elapsed time from the declared recovery/restart/resume launch boundary until the first point at which the preregistered eligible state is both operational and validated complete. | If validated completeness is never reached, do not substitute process-exit time as success; retain observed/censored/failure status under the later statistical contract. |
| `committed_unit_preservation_fraction` | Applicable pre-interruption committed logical units preserved validly after recovery divided by applicable committed logical units at the frozen durability frontier. | Zero eligible committed units makes the fraction `NOT_APPLICABLE`, not 1. |
| `committed_unit_loss_count` | Number of applicable pre-interruption committed logical units missing or invalid after recovery. | Count against the frozen durability frontier; never drop lost units because a retry later succeeds. |
| `recomputed_required_work_count` | Required logical work units repeated because they had not crossed the frozen durability frontier or because recovery validly required recomputation. | Report separately from duplicate logical effects; legitimate recomputation is not automatically an idempotency failure. |
| `duplicate_logical_effect_count` | Durable logical effects above the prospectively declared expected multiplicity under the frozen equivalence rule. | Count after each relevant recovery/retry episode and at final validation. |
| `missing_required_effect_count` | Required logical effects absent at the applicable validation boundary. | Zero only when the complete required-effect set is observable and checked. |
| `consistency_violation_count` | Applicable integrity/manifest/index/equivalence violations detected by the preregistered validation contract. | Unavailable validator evidence is unavailable, not zero. |
| `recovery_attempt_count_to_validated_success` | Number of launched recovery/retry attempts in the episode through first validated success, if success occurs. | All failed recovery attempts remain separately countable and attributable. |
| `recovery_failure_count` | Count of recovery attempts that fail execution, time out, remain incomplete, or fail required integrity/completeness validation. | Never reduced because a later recovery attempt succeeds. |

Uncertainty estimators, censoring details, and multiplicity conventions must remain compatible with the later frozen Root-T statistical contract; Root R does not create a conflicting cross-gate default.

## 37. Attempt, retry, interruption, and recovery lineage

Every reliability episode must preserve a lineage graph sufficient to count attempts without overwriting history. The scientific identity semantics include, at minimum:

- workload-matrix version and workload profile/tier;
- scenario family and scenario-origin marker;
- repetition ordinal;
- unique attempt identity;
- recovery-episode identity when recovery is applicable;
- motivating/parent attempt identity;
- retry or recovery ordinal within the episode;
- interruption-event identity and constructed-versus-observed provenance;
- declared pre-interruption durability frontier identity or `NOT_APPLICABLE`;
- execution outcome;
- recovery-validation outcome;
- metric availability and integrity/consistency validation availability;
- exclusion state and preregistered reason.

A repeated attempt is never the same record as the attempt it repeats. A recovery attempt cannot mutate the historical status of its parent. A successful retry or later repair cannot erase a prior failure, timeout, interruption, duplicate, loss, or integrity violation.

An episode with multiple failed recovery attempts followed by success therefore contributes one eventual validated-success episode **and** preserves each failed attempt in attempt-level failure accounting. Episode-level and attempt-level estimands must not be substituted for one another.

Exact cross-gate IDs and serialization fields remain deferred to the common Chapter-2 identity contract.

## 38. Contention and multi-process scenarios

Contention scenarios ask whether otherwise comparable work degrades or fails when eligible work overlaps. They do **not** authorize adding worker pools, concurrent writers, a durable scheduler, queues, services, or distributed infrastructure.

The frozen contention scenario classes are:

1. **ISOLATED_ACTOR_REFERENCE** — one eligible actor/workload path with no protocol-constructed competing actor.
2. **SAME_ROLE_OVERLAP** — two or more eligible actors perform the same scientific operation role with prospectively frozen overlap semantics.
3. **CROSS_ROLE_OVERLAP** — eligible actors perform different scientific operation roles while sharing a declared resource/state surface.
4. **MULTI_PROCESS_OVERLAP_IF_ALREADY_SUPPORTED** — the same scientific workload is exercised from multiple processes only if the accepted final software already supports such invocation semantics. Stage 03 does not require adding them.
5. **CONCURRENT_WRITER_OVERLAP_IF_ALREADY_SUPPORTED** — concurrent writer behavior is studied only if accepted final software already exposes and claims eligible concurrent-writer semantics. If it does not, the scenario is `NOT_APPLICABLE`; lack of multi-writer support is not, by itself, a measured Gate-2 reliability deficit and is not permission to adopt multi-writer infrastructure.

Each activated contention scenario prospectively declares scientific actor roles, concurrency level, intended overlap window, shared resource/state category, workload identity, and reference condition. Exact processes, thread models, worker counts beyond the scientific concurrency level, IPC, locks, queues, and launch commands are Chapter 2B bindings.

Contention estimands compare the activated contention condition with its prospectively paired isolated reference using the same workload profile wherever scientifically feasible. Candidate summaries include latency/throughput change, failure/recovery proportion change, resource change, duplicate/missing effect counts, and integrity/consistency violation counts. Root T governs common uncertainty conventions.

Uncontrolled background load remains a recorded uncertainty/state observation; it must not be silently treated as equivalent competing load across attempts.

## 39. Machine-readable workload-matrix projection

`GATE2_WORKLOAD_MATRIX.json` projects the Stage 03 scientific contract with:

- reliability scenario families;
- scenario-origin/evidence-state distinctions;
- recovery/idempotency concepts and estimands;
- recovery-episode lineage rules;
- contention scenario classes and activation conditions;
- additional deferred bindings and anti-gaming invariants.

Machine-readable identifiers are protocol labels, not required product/API/schema symbols.

## 40. Stage 03 decision-state table

| Material Stage 03 decision | Decision state | Disposition |
| --- | --- | --- |
| Restart/reopen/resume/interruption scenario families and their scientific meanings. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Constructed versus unplanned-observed scenario provenance must remain distinct and may not be represented as a new evidence class. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Validated recovery success requires applicable completeness and integrity checks; process exit zero alone is insufficient. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Idempotency, duplicate prevention, committed-row preservation, conditional manifest/index consistency, and recovery completeness concepts. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Recovery/idempotency estimand families and all-attempt/all-recovery accounting. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Retries/recovery attempts receive new identities and never overwrite motivating attempts. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Contention is an empirical comparison against an isolated reference, not an infrastructure-adoption instruction. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Exact interruption primitive, restart/resume/reopen entry point, durability marker, storage key, validator command, process topology, actor launcher, and serialization fields. | `DEFERRED_INTERFACE_BINDING` | Chapter 2B only. |
| Activation of partial-state resume, manifest/index consistency checks, multi-process overlap, and concurrent-writer overlap. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Activate only when accepted final software/prior-gate evidence makes the scenario scientifically applicable. |
| Naturally occurring failure incidence, representative reliability/scale measurement, and scored contention execution. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Remain unobserved/unauthorized here; require later authorized execution. |

## 41. Stage 03 adversarial checks

Stage 03 is invalid if a later binding permits any of the following:

- replacing or hiding an original failed attempt with a successful retry;
- describing a protocol-constructed interruption as a naturally observed or production failure;
- calling recovery successful solely because a process restarted or exited zero;
- treating unavailable integrity/consistency validation as a zero violation count;
- assigning a preservation fraction of 1 when there were no eligible committed units;
- counting legitimate recomputation of non-durable work as a duplicate without applying the frozen equivalence/durability rules;
- dropping failed recovery attempts after eventual success;
- silently changing the durability frontier, logical-equivalence rule, or expected multiplicity after outcome visibility;
- requiring a manifest/index relationship, resume capability, multi-process topology, or concurrent-writer semantics that accepted final software does not have;
- using a contention scenario as permission to add multi-writer, queue, scheduler, service, cache, persistence, or distributed infrastructure;
- binding a signal, PID scheme, API/CLI name, path, schema field, database key, lock primitive, or fault-injection tool into the frozen scientific core;
- inferring provider/model/protected-media/scored-execution authority from this protocol.

## 42. Stage 03 disposition and stop boundary

Stage 03 freezes the Gate-2 reliability scenario taxonomy, constructed-versus-observed provenance distinction, recovery/idempotency integrity concepts, recovery estimands, lineage/accounting rules, and contention questions.

No real failure frequency, recovery rate, contention deficit, or infrastructure need was measured. No provider/model call, model download, protected-media activity, scored execution, production render/export, infrastructure adoption, Gate promotion, or canonical-main mutation is authorized or implied.

At Stage 03 close, Stage 04 remained separately launcher-gated. The separately authorized Stage 04 extension follows below; this historical Stage 03 stop statement did not itself authorize that continuation.

---

## 43. Stage 04 extension — mechanism eligibility and evidence-gated decision rules

Stage 04 defines when a measured Gate-2 reliability/scale deficit is reproducible and attributable enough to justify **later evaluation of an abstract mechanism class**. It does not select a mechanism, product, service, topology, or implementation, and it does not authorize adoption.

The decision rule is deliberately fail-closed. A deficit signal, by itself, is insufficient. Evidence validity, reproducibility, population/scenario scope, uncertainty, and a supported deficit-to-mechanism-class rationale must all be separately satisfied before the protocol may emit `ELIGIBLE_FOR_LATER_EVALUATION`.

## 44. Fail-closed decision outcomes and precedence

The Gate-2 mechanism-eligibility reducer uses the following ordered outcomes. Narrative/free-text commentary cannot override them.

| Outcome | Meaning | Permitted implication |
| --- | --- | --- |
| `PRECONDITION_UNMET` | One or more prerequisites needed to evaluate the intended population/scenario are not yet satisfied or authorized. | Stop this evaluation. Do not interpret absent results as adequacy or deficit. |
| `INVALID_PROTOCOL` | A run/result cannot support the decision because a frozen protocol rule was violated, including outcome-driven workload/threshold changes, wrong artifact identity, denominator loss, or non-preregistered exclusion. | Preserve the invalid evidence for audit; do not use it to classify deficit or mechanism eligibility. |
| `INSUFFICIENT_EVIDENCE` | The protocol is otherwise valid, but required observations, replication, uncertainty characterization, or applicable validation are unavailable or inadequate. Missing required evidence is represented as `NOT_OBSERVED`, not as zero or success. | No deficit/no-deficit/mechanism conclusion. Additional evidence requires separate authority and must follow the already frozen or newly prospectively versioned protocol. |
| `VALID_NO_DEFICIT` | Valid, sufficiently informative evidence completes the preregistered decision scope and does not satisfy the frozen material-deficit criterion. | Equivalent to the Stage-01 `NO_MECHANISM_JUSTIFIED` outcome for this scope. Preserve the simpler system; do not keep escalating load merely to obtain a deficit. |
| `DEFICIT_OBSERVED_MECHANISM_NOT_ELIGIBLE` | A valid material deficit satisfies its frozen criterion, but causal/relevance mapping to a candidate mechanism class is absent, materially uncertain, contradicted, or otherwise insufficient. | Record the deficit; no mechanism class advances. |
| `ELIGIBLE_FOR_LATER_EVALUATION` | A valid reproducible deficit exists and at least one abstract mechanism class has sufficient evidence-linked relevance to merit a separately designed comparison. | Equivalent to Stage-01 `DEFICIT_OBSERVED_MECHANISM_ELIGIBLE`; permits only later evaluation design/authorization, never adoption. |

Decision precedence is:

`PRECONDITION_UNMET` → `INVALID_PROTOCOL` → `INSUFFICIENT_EVIDENCE` → `VALID_NO_DEFICIT` / `DEFICIT_OBSERVED_MECHANISM_NOT_ELIGIBLE` / `ELIGIBLE_FOR_LATER_EVALUATION`.

A lower-precedence positive state may be emitted only after every higher-precedence refusal predicate is false. `NOT_OBSERVED` remains an availability/state marker and is used to explain why required evidence is insufficient; it is not promoted into an evidence class or a substitute decision outcome.

## 45. Evidence prerequisites for a reproducible material deficit

Before any deficit can support mechanism-class eligibility, the following prerequisites must be satisfied and attributable to exact immutable run/protocol identities:

1. **Eligible scientific scope.** The target population/workload role, scenario family, applicable conditional dimensions, reference condition when comparative, and accepted software/substrate eligibility are prospectively defined. A scenario that is not supported by accepted software remains `NOT_APPLICABLE`; its absence is not a deficit.
2. **Frozen workload identity.** The exact workload-matrix version, target-population descriptor or explicit nonrepresentative role, profile values, state condition, scenario origin, and planned sequence are frozen before outcome visibility.
3. **Frozen deficit criterion.** The estimand, direction of undesirable change, materiality threshold or deterministic invariant, comparison/reference when needed, missingness/exclusion rules, uncertainty rule, and reproducibility requirement are prospectively defined. A threshold discovered by inspecting the outcome is invalid for confirmatory eligibility.
4. **Complete attempt lineage.** All eligible launched attempts, retries, interruptions, timeouts, failures, recoveries, and metric-unavailable attempts remain in the declared denominator/accounting graph. Survivor-only evidence cannot establish eligibility.
5. **Required observability.** Every load-bearing metric, integrity check, comparison condition, and lineage field needed by the frozen criterion is observed or explicitly marked unavailable. Required unavailable evidence is `NOT_OBSERVED` and routes to `INSUFFICIENT_EVIDENCE`, never zero.
6. **Reproducibility rule satisfied.** The prospectively frozen repeat/confirmation rule appropriate to the estimand has been met. One favorable or unfavorable best run cannot establish a reproducible performance deficit.
7. **Uncertainty characterized.** Required statistical uncertainty/censoring/multiplicity treatment follows the frozen cross-gate Root-T contract when that contract applies. Root R does not invent a conflicting numerical default.
8. **No outcome-driven protocol mutation.** Tier values, maximum workload envelope, exclusions, denominator, deficit threshold, repetition rule, and stop rules have not been changed after inspecting results in order to manufacture or erase a deficit.

Exact numeric thresholds, repetition counts, statistical estimators, and runtime field bindings may depend on prior-gate evidence and the frozen Root-T/Chapter-2B contracts. Their absence at execution time is not permission to improvise them.

## 46. Reproducibility and evidence sufficiency

Stage 04 freezes the **structure** of reproducibility without freezing a one-size-fits-all sample count.

- Performance/resource deficits require the prospectively declared repeated-attempt or confirmation-block rule plus its uncertainty criterion.
- Reliability/integrity deficits governed by deterministic invariants require a prospectively declared reproduction/confirmation rule appropriate to that invariant; the rule must be frozen before the first scored outcome is inspected.
- A single anomalous run, a single best/worst run, or an after-the-fact repeated run selected because it confirmed the desired narrative is insufficient for confirmatory eligibility unless the frozen criterion explicitly and scientifically defines a single-event invariant whose occurrence itself is the estimand.
- Reproducibility is evaluated within the frozen population/scenario scope. Repetition at a different, outcome-selected workload does not retroactively confirm the original deficit.
- If the required repeat structure cannot be completed because of authorization, resource, observability, or protocol limits, the state is `PRECONDITION_UNMET` or `INSUFFICIENT_EVIDENCE` as applicable, not a reason to weaken the criterion.

## 47. Deficit definition and scope

A **material deficit** is a prospectively defined undesirable departure in an eligible Gate-2 estimand or deterministic reliability/integrity invariant. The deficit record must bind:

- a stable `deficit_id`;
- workload-matrix version and exact population/profile/scenario scope;
- estimand or invariant identity;
- comparison/reference condition when applicable;
- frozen direction and materiality criterion;
- evidence/attempt references and denominator;
- uncertainty/reproducibility result;
- representativeness status (`REPRESENTATIVE_*`, `CALIBRATION_SMALL`, or `STRESS_ONLY` role as already defined);
- validity state and any missingness/censoring limitations.

A deficit observed only under `STRESS_ONLY` is a stress-envelope finding. It cannot be relabeled as a representative archive/workload deficit unless the stress profile was independently and prospectively established as representative under the Stage-02 rules.

## 48. Causal-attribution uncertainty and deficit-to-class mapping

Mechanism eligibility requires a second record distinct from the deficit record. This separation prevents a measured symptom from silently becoming a prescribed solution.

Each candidate mapping must contain:

- `deficit_id` and immutable evidence references;
- an abstract `mechanism_class_id` describing a functional intervention class, not a product/vendor/service;
- the `functional_effect_target` by which that class could address the deficit;
- the explicit `causal_or_relevance_hypothesis` linking the observed deficit to that effect target;
- the contrast, perturbation, diagnostic evidence, or other evidence basis supporting the link;
- `alternative_explanations` and known confounders;
- an attribution status exactly one of `SUFFICIENT_FOR_CLASS_EVALUATION`, `UNCERTAIN_ALTERNATIVES_REMAIN`, `CONTRADICTED_OR_IRRELEVANT`, or `NOT_OBSERVED`;
- a mapping status exactly one of `SUPPORTED_FOR_LATER_EVALUATION`, `HYPOTHESIS_ONLY`, or `NO_SUPPORTED_MAPPING`.

`SUFFICIENT_FOR_CLASS_EVALUATION` is intentionally weaker than causal proof and weaker than adoption evidence. It means only that the evidence-linked hypothesis is specific enough to justify a separately preregistered comparison of that functional class. If material alternative explanations remain unresolved such that the proposed class may not address the observed deficit, the mapping remains `HYPOTHESIS_ONLY` and cannot produce `ELIGIBLE_FOR_LATER_EVALUATION`.

A mechanism class may be proposed after a valid deficit is observed, because the purpose is to formulate the next test rather than to preregister a winner. However, the class identifier, functional effect target, evaluation contrast, success criterion, and analysis must be frozen before any later mechanism-comparison execution. Unknown/new classes require a new prospectively versioned mapping/evaluation design; free text cannot make them eligible.

## 49. Eligibility predicate for later mechanism evaluation

A candidate mechanism class is `ELIGIBLE_FOR_LATER_EVALUATION` only when **all** of the following are true:

1. the current decision did not stop at `PRECONDITION_UNMET`, `INVALID_PROTOCOL`, or `INSUFFICIENT_EVIDENCE`;
2. a valid material deficit satisfies the frozen deficit and reproducibility criteria within its declared scope;
3. the candidate mapping names the exact deficit and an abstract functional mechanism class;
4. the mapping status is `SUPPORTED_FOR_LATER_EVALUATION` and attribution status is `SUFFICIENT_FOR_CLASS_EVALUATION`;
5. evidence required for the mapping is available and attributable; required evidence is not `NOT_OBSERVED`;
6. no contradictory evidence makes the class irrelevant to the deficit or demonstrates that the supposed deficit arises from an invalid comparison/protocol artifact;
7. the proposed later evaluation can be framed without changing the original deficit definition or excluding inconvenient attempts;
8. the result is emitted as evaluation eligibility only, with `adoption_authorized=false` and `gate_promotion_authorized=false`.

A measured deficit with no supported mapping therefore remains `DEFICIT_OBSERVED_MECHANISM_NOT_ELIGIBLE`. The protocol never chooses the nearest familiar infrastructure merely because a deficit exists.

## 50. Workload-escalation and stopping rules

The workload program must not be converted into a search procedure that keeps increasing scale until some infrastructure looks necessary.

Before scored execution, each protocol version must freeze a bounded workload envelope: the representative profiles to be tested, any scientifically justified stress-only profiles, their sequencing policy, and any safety/resource ceilings.

The following stop rules are frozen:

- When the preregistered representative envelope is completed with sufficient valid evidence and no material deficit, emit `VALID_NO_DEFICIT`; do not add a larger tier solely because the result was null.
- When the preregistered maximum stress envelope is exhausted, stop. A null stress result is not permission to invent a larger stress tier.
- If a safety/resource ceiling, missing prerequisite, or required observability gap prevents the frozen evidence requirement from being completed, stop with `PRECONDITION_UNMET` or `INSUFFICIENT_EVIDENCE`; do not move the goalposts.
- If a valid material deficit already satisfies the eligibility evidence requirement, execute only already-preregistered characterization work still required by the packet. Do not ad hoc increase load to make the effect larger or to favor a preferred mechanism.
- A post-outcome need for a different workload must create a new prospectively versioned scientific question/matrix with an independent rationale such as a changed target population, newly accepted prior-gate capability, or identified measurement gap. The new version cannot backfill the original confirmatory decision.
- Stress-only findings remain stress-only unless representativeness was established prospectively; they cannot be used as a shortcut to representative mechanism justification.
- Workload selection or continuation may not depend on which mechanism class, vendor, service, or architecture the investigator hopes to justify.

These rules do not prohibit scientifically justified future scale studies. They prohibit outcome-driven escalation masquerading as a preregistered Gate-2 decision.

## 51. Mechanism class versus infrastructure adoption

Stage 04 operates only at the level of abstract functional mechanism classes. Current implementation symbols and named infrastructure choices are not frozen science.

Named products/services or familiar implementation patterns may appear in explanatory prose elsewhere in the repository as illustrations, but they have no eligibility weight and are never implied by a class label. Any later product/implementation comparison requires its own frozen treatment definition, availability constraints, costs/risks, and separate authority.

`ELIGIBLE_FOR_LATER_EVALUATION` therefore means:

- a measured deficit is sufficiently established for its declared scope;
- a functional class has a supportable hypothesis worth testing;
- a later comparative evaluation may be designed if separately authorized.

It explicitly does **not** mean:

- adopt that class;
- choose a named technology;
- change production architecture;
- expand workload until the class wins;
- authorize provider/model activity;
- authorize protected-media/scored execution;
- promote Gate 2.

## 52. Machine-readable projection

`GATE2_WORKLOAD_MATRIX.json` projects the Stage 04 contract with ordered decision outcomes, evidence prerequisites, reproducibility structure, deficit records, causal/mapping status fields, all-of eligibility predicates, and workload-escalation stop rules.

The machine-readable reducer state is authoritative for eligibility classification. Narrative notes may explain a decision but cannot override a failed predicate, missing observation, invalid protocol state, or stop rule.

## 53. Stage 04 decision-state table

| Material Stage 04 decision | Decision state | Disposition |
| --- | --- | --- |
| Ordered fail-closed outcome vocabulary and precedence. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Required evidence-prerequisite families, complete-attempt accounting, reproducibility structure, and no post-outcome threshold/tier mutation. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| `NOT_OBSERVED` remains an availability marker and routes missing required evidence to insufficiency rather than success/zero. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Deficit and candidate mechanism-class mapping are separate records; a deficit alone cannot select a mechanism. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Causal/relevance uncertainty and alternative explanations must be represented explicitly before class eligibility. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| `ELIGIBLE_FOR_LATER_EVALUATION` is evaluation eligibility only and never adoption or Gate-promotion authority. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Bounded workload envelope and no outcome-driven escalation/threshold hunting. | `FROZEN_SCIENTIFIC_CORE` | Frozen. |
| Exact numerical deficit thresholds, repetition counts, uncertainty estimators/multiplicity rules, and target-population profile values. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Bind prospectively from accepted prior-gate/Root-T evidence before scored Gate-2 execution; never after outcome visibility. |
| Exact run fields, reducer schema bindings, collector names, commands, APIs, paths, and mechanism-comparison implementation symbols. | `DEFERRED_INTERFACE_BINDING` | Chapter 2B/R2 only. |
| Actual mechanism evaluation, product selection/adoption, infrastructure hardening, and Gate promotion. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Require valid Stage-04 eligibility plus separate design/authorization; none is authorized here. |

## 54. Stage 04 adversarial checks

Stage 04 is invalid if a later binding permits any of the following:

- selecting a mechanism merely because a deficit exists;
- treating free text, operator judgment, or a vendor/product name as able to override a failed machine-readable eligibility predicate;
- interpreting `NOT_OBSERVED` or unavailable validation as zero, success, or evidence of adequacy;
- defining or changing the materiality threshold, representative tier, repetition rule, exclusion rule, or uncertainty criterion after outcome visibility to obtain the desired state;
- repeatedly increasing workload after null results solely until a deficit appears;
- escalating beyond the preregistered maximum stress envelope without a new prospectively versioned scientific question;
- converting a stress-only deficit into a representative deficit without prospectively established representativeness;
- hiding failed attempts or successful-retry masking while determining reproducibility;
- inferring causal mechanism relevance from temporal coincidence or metric association without recording alternative explanations and attribution uncertainty;
- treating `SUFFICIENT_FOR_CLASS_EVALUATION` as causal proof or adoption evidence;
- mapping directly from a deficit family to a named product/service/architecture as if the mapping were scientifically unique;
- changing the original deficit definition during the later mechanism comparison;
- inferring provider/model/protected-media/scored-execution/main-mutation/Gate-promotion authority from eligibility.

The changed-file review must also reject placeholders, claimed real observations that did not occur, provider/model commitments, protected-media assumptions, and exact Chapter-1/Chapter-2 API bindings that belong in 2B.

## 55. Stage 04 disposition and stop boundary

Stage 04 freezes the evidence prerequisites for reproducible Gate-2 deficits, ordered fail-closed decision states, causal/relevance uncertainty representation, deficit-to-abstract-mechanism-class mapping contract, all-of eligibility predicate, and bounded workload-escalation stop rules.

No real reliability/scale deficit, real failure incidence, mechanism-class superiority, mechanism adoption need, or infrastructure requirement was measured or selected. No provider/model call, model download, protected-media activity, scored execution, production render/export, infrastructure adoption, Gate promotion, or canonical-main mutation is authorized or implied.

At the Stage-04 freeze, Stage 05 remained separately launcher-gated. The owner has now supplied the Stage-05 launcher; Sections 56–64 record that bounded falsification pass without reopening Stage 04.


## 56. Stage 05 extension — adversarial falsification and no-premature-infrastructure closure

Stage 05 attacks the ways a superficially correct Gate-2 result could still be manufactured by accounting, state-condition, fault-construction, contention, tier-selection, or mechanism-adoption leakage. It adds no empirical observations and selects no infrastructure.

The Stage-05 falsification target is a **decision-bearing cohort**: the prospectively frozen set of planned workload units, their attempt/retry/recovery lineage, and the scenario/state conditions whose outcomes are eligible to support a Gate-2 conclusion. A decision-bearing result is invalid or insufficient if the cohort cannot be closed without silently dropping planned units, launched attempts, failures, metric-unavailable attempts, or scenario-validity evidence.

The detailed adversarial findings and residual classifications are recorded in `GATE2_FALSIFICATION_MATRIX.md`. The machine-readable projection is in `GATE2_WORKLOAD_MATRIX.json`.

## 57. Closed-cohort accounting and hidden-attempt defense

A planned workload unit receives its scientific identity before any eligible launch. Every planned unit must close in exactly one auditable way:

- no eligible launch occurred and the preregistered prerequisite/non-launch state is preserved; or
- one or more uniquely identified attempts were launched and every launched attempt remains in immutable lineage through a terminal or explicitly unresolved state.

The primary decision cohort cannot be summarized as complete while a planned unit, launch state, retry relation, recovery attempt, or required metric/validation state is dangling.

A launch-status ambiguity is not permission to relabel an attempt as “not launched.” If execution may have started but the protocol cannot determine whether it did, the ambiguity remains explicit. A proven accounting/identity loss is `INVALID_PROTOCOL`; an otherwise valid run whose required launch observation is unavailable routes to `INSUFFICIENT_EVIDENCE`. Exact transactional/serialization mechanics for reserving an attempt identity and observing launch remain `DEFERRED_INTERFACE_BINDING`.

Decision-bearing summaries must therefore be reconstructable from the frozen workload plan to every terminal attempt record. Side effects or outputs that cannot be attributed to a planned unit and attempt identity are not silently ignored; they are a protocol-validity finding until reconciled by prospectively valid evidence.

## 58. Survivor-only throughput and retry-masking attacks

`effective_throughput_units_per_second` remains a completed-work estimand, but it cannot stand alone as a reliability conclusion. Every decision-bearing throughput report must preserve the full cohort alongside:

- planned workload-unit count;
- launched-attempt count;
- first-attempt terminal outcomes;
- total attempts including retries/recoveries;
- valid completed work units;
- failed/timed-out/interrupted/invalid or metric-unavailable attempts;
- retry/recovery burden; and
- the frozen run/cohort wall-clock boundary.

A retry never creates a fresh primary denominator or restarts the primary cohort clock merely because the retry succeeds. Eventual completion may be reported as a separate episode-level property, but it cannot replace first-attempt outcome, attempt-level failure accounting, or retry burden.

Success-conditioned latency/throughput remains secondary. It may describe successful service behavior, but it cannot be substituted for the all-attempt/cohort result when making a reliability or mechanism-eligibility decision.

Exact censoring estimators and cross-attempt statistical aggregation remain a Root-T convergence matter rather than a Root-R-local numeric rule.

## 59. Cold/warm boundary falsification

A warm result is scientifically valid only when the preconditioning episode and the reusable state it created are attributable. Each warm measured attempt must link to a prospectively declared preconditioning identity or explicitly declare why no separate preconditioning episode is applicable.

Warm steady-state latency/throughput may exclude the preconditioning window only when it is labeled as a steady-state estimand. The preconditioning work and its durable/resource effects remain separately recorded; a warm steady-state result cannot be presented as total operational cost.

Cold-versus-warm comparisons require the same application-state semantics, workload role, and prospectively declared comparison rule. Uncontrolled operating-system/filesystem/device/hardware cache state remains uncontrolled or `NOT_OBSERVED`; it cannot be used to claim a stronger cold-state reset than was actually established.

Outcome-selected preconditioning, post-hoc reset changes, or a warm/cold label changed after seeing performance makes the affected comparison `INVALID_PROTOCOL`.

## 60. Constructed-fault validity and recovery false-positive defense

A constructed-fault recovery episode is eligible only when the scientific fault condition itself is valid. Before outcome interpretation, the frozen scenario must identify the intended interruption window relative to workload progress/durability semantics and the evidence needed to establish that the constructed interruption actually occurred in that window.

For a decision-bearing constructed-fault episode, the record must distinguish:

- intended fault/interruption condition;
- whether the eligible target condition/window was reached;
- whether fault delivery/interruption was actually observed;
- the attributable interruption event;
- the frozen pre-interruption durability frontier when applicable; and
- recovery-validation availability.

If the fault was not delivered, happened outside the eligible window, or cannot be distinguished from an ordinary completion, the episode cannot be counted as a successful recovery-under-fault observation. It remains preserved as an invalid/insufficient constructed scenario according to the cause. Exact signals, process controls, hooks, or fault-injection commands remain `DEFERRED_INTERFACE_BINDING`.

Recovery success also cannot be established solely by command success, exit zero, self-reported resume state, or eventual output existence. The applicable frozen completeness/integrity checks against the durability frontier and required-effect set must be available and pass. Missing load-bearing validation evidence routes to `INSUFFICIENT_EVIDENCE`, not validated recovery success.

## 61. Contention ambiguity and scale-tier outcome selection

An intended contention condition is not evidence that contention actually occurred. A decision-bearing contention contrast requires a prospectively frozen method capable of establishing the realized overlap condition and the relevant shared-resource/state relationship at the scientific level. If realized overlap is absent or required overlap evidence is unavailable, the result cannot be interpreted as “no contention effect.”

The paired isolated reference and contention arm must retain the same workload/profile and state semantics except for the prospectively declared contention dimension(s). Material unplanned differences are confounding evidence, not a clean contention contrast.

For scale/tier conclusions:

- every preregistered profile in the frozen decision scope remains reportable regardless of result;
- the worst-performing tier cannot be selected post hoc to manufacture a representative deficit;
- the best-performing tier cannot be selected post hoc to manufacture adequacy;
- stress-only results remain stress-only unless representativeness was prospectively established;
- null results do not authorize escalation beyond the frozen maximum envelope merely to find a deficit; and
- a new scientifically justified post-outcome workload question requires a new prospective matrix version and cannot retroactively confirm the original decision.

Exact representative values and activation of conditional dimensions remain `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`.

## 62. No-premature-infrastructure audit

Stage 05 distinguishes **deficit evidence**, **abstract functional mechanism-class eligibility**, **later comparative evaluation**, **product/implementation selection**, and **adoption authority**.

A valid deficit can make an abstract functional class eligible for separately authorized study. It does not authorize implementation work, deployment, production-architecture change, infrastructure hardening, or Gate promotion. A successful later mechanism comparison likewise does not by itself create adoption authority unless a separately governed decision explicitly does so.

Named infrastructure references in the Root-R artifacts are permitted only as prohibitions, nonbinding illustrations, or examples of choices that are **not** frozen. They may not appear as required architecture, default implementation, or implied future winner. Current implementation symbols and infrastructure choices remain outside the frozen scientific core.

The Stage-05 changed-file scan found no provider/model commitment, protected-media assumption, real-observation claim, or exact Chapter-1/Chapter-2 API binding introduced by this stage.

## 63. Residual classification and decision states

Residual classification is orthogonal to the three decision states. It tells the next owner **where** an unresolved item belongs; it does not create a fourth decision state.

| Residual | Classification | Decision state | Disposition |
| --- | --- | --- | --- |
| Survivor-only throughput, hidden attempts, retry masking, warm/cold semantic leakage, constructed-fault validity, recovery false positives, contention ambiguity, tier cherry-picking, and eligibility→adoption leakage. | `ROOT_R_CLOSED` | `FROZEN_SCIENTIFIC_CORE` | Closed by Sections 57–62 and the machine-readable Stage-05 contract. |
| Exact numerical materiality thresholds, repeat counts, censoring/uncertainty estimators, multiplicity, and common cross-gate statistical treatment. | `CROSS_GATE_CONVERGENCE_REQUIRED` | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Root-T/common statistical contract must bind prospectively before scored execution. |
| Exact attempt-ledger fields, transactional launch reservation, cache reset/preconditioning commands, fault-delivery controls, overlap collectors, validators, APIs, paths, and reducer wiring. | `DEFERRED_INTERFACE_BINDING` | `DEFERRED_INTERFACE_BINDING` | Bind in Chapter 2B/R2 against accepted final software without weakening the frozen semantics. |
| Representative workload values, target-population construction, applicability of optional dimensions/scenarios, and evidence-backed stress envelope. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Freeze prospectively from authorized prior-gate/population evidence before scored Gate-2 execution. |

No Root-R-owned scientific defect identified by the Stage-05 falsification matrix remains open.

## 64. Stage 05 disposition and stop boundary

Stage 05 closes the Root-R-local falsification surface for all-attempt accounting, retry masking, state-condition semantics, constructed-fault validity, recovery completeness, contention validity, scale-tier selection, and no-premature-infrastructure rules.

No real workload was measured. No real reliability/scale deficit or naturally occurring failure incidence was observed. No mechanism class was shown superior. No named infrastructure, provider, model, product, queue, scheduler, database, service, or persistence implementation was selected or adopted.

Provider/model activity: `NONE`. Model download: `NONE`. Protected-media activity: `NONE`. Scored execution: `NONE`. Canonical main mutation by this stage: `NO`.

At the Stage-05 freeze, Stage 06 remained separately launcher-gated. The owner has now supplied the Stage-06 launcher; Sections 65–70 record the bounded final reconciliation and terminal Root-R handoff.


## 65. Stage 06 final-reconciliation basis

Stage 06 reconciles the complete Root-R 2A protocol without executing a real workload and without modifying Root T. Its input is the Stage-05 branch head `386b5efe580463d3f460f7c910e98dfa11eb058c`, whose Stage-05 receipt is `COMPLETE`. The Stage-06 prompt blob is `d08c560e6f19ef3814b77bdc8a3fe4fe3c85f61f`.

The read-only Root-T snapshot available during this reconciliation is not terminal: Root T descends from the same frozen 2A anchor and currently contains Stages 01–04, while its Stage-05/06 handoff and cross-gate falsification matrix are not yet present. The common-method comparison below therefore records Root-R's current position and explicit convergence obligations; it does not claim to freeze or amend Root T.

Read-only Root-T artifact blobs observed for this reconciliation:

- `STATISTICAL_CONVENTIONS.md`: `11be9f1bf0b08dab2406755ee3bc648b2c1a7afe`;
- `CROSS_GATE_PREREGISTRATION_AND_EVIDENCE_CONTRACT.md`: `6b39f86fb5b2c18024295e8c2b001a7b5918a594`;
- `EXPERIMENT_ID_AND_LINEAGE_CONTRACT.json`: `c84e13b4338a0c20e695fa8a893941bacf15cff6`.

Convergence must compare Root R against the later terminal Root-T blobs rather than treating this Stage-04 snapshot as final common authority.

## 66. Explicit common-method conflict register for 2A convergence

The following items are deliberately surfaced for convergence. No sibling/T file is edited here.

| Conflict ID | Root-R state entering Stage 06 | Current Root-T/common state observed read-only | Root-R reconciliation / required convergence action | Decision state |
| --- | --- | --- | --- | --- |
| `R06-CM-01_GATE2_THRESHOLD_REPEAT_OWNERSHIP` | Stage 05 grouped exact materiality thresholds, repeat counts, censoring/uncertainty estimators, multiplicity, and common treatment under a broad Root-T/common-convergence residual. | Root T explicitly leaves Gate-specific estimands, practical decision thresholds, denominator consequences, and scientifically necessary Gate rules with P/Q/R/S; T supplies common governance/defaults. | **Superseding Root-R interpretation:** Gate-2 materiality thresholds and Gate-2 repeat/confirmation rules are owned by Root R/Gate 2 and remain `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`; they must be prospectively frozen before scored execution. Root T does not own those Gate-2 choices. T/convergence owns the common statistical governance/default surface. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |
| `R06-CM-02_RUN_ATTEMPT_REPLICATE_BOUNDARY` | Root R uses repetition ordinals plus unique attempt/retry identities and previously used “repeated attempt” generically. | Current T distinguishes run from attempt: a retry after technical failure is a new attempt under the same frozen run, while an independent repeat after an eligible success is a new run by default; retries are not independent scientific replicates. | Root R adopts that distinction as its convergence position: retry/recovery attempts never become independent replicates; an independent successful repeat contributes a new run unless a prospectively justified Gate-specific rule says otherwise. Exact serialization remains `DEFERRED_INTERFACE_BINDING`. Terminal T must confirm the shared terminology. | `FROZEN_SCIENTIFIC_CORE` |
| `R06-CM-03_DENOMINATOR_VS_LEDGER_RETENTION` | Root R requires failed/retried/metric-unavailable attempts to remain in accounting and says exclusions remain ledgered. | Current T permits a prospectively frozen `EXCLUDED` disposition to remove a unit from a particular analysis population while preserving lineage/provenance. | Clarification: “remain in the ledger” does **not** mean every excluded unit is numerically counted in every Gate-2 estimand denominator. Gate-2 analysis denominators follow the prospectively frozen estimand/exclusion rule; all planned/attempt/exclusion lineage remains auditable. | `FROZEN_SCIENTIFIC_CORE` |
| `R06-CM-04_MISSINGNESS_DISPOSITION_CROSSWALK` | Root R uses outcome/validity states such as `INVALID_PROTOCOL`, `INSUFFICIENT_EVIDENCE`, explicit metric unavailability, and the project availability marker `NOT_OBSERVED`. | Current T defines common disposition categories including `NO_RESULT`, `RUNTIME_FAILURE`, `INVALID_PROTOCOL`, `UNAVAILABLE_ARM`, `NOT_ASSESSED`, and `EXCLUDED`. | Root R does not silently substitute `NOT_OBSERVED` for T's disposition taxonomy. `NOT_OBSERVED` remains an availability/state marker; convergence must freeze the crosswalk from Gate-2 attempt/metric states to the terminal common disposition contract without changing Gate-2 scientific meaning. | `FROZEN_SCIENTIFIC_CORE` |
| `R06-CM-05_UNCERTAINTY_MULTIPLICITY_DEFAULTS` | Root R requires uncertainty and multiplicity handling but intentionally did not invent numeric common defaults. | Current T defaults to a two-sided 95% interval unless prospectively justified otherwise, dependence-aware analysis/resampling, retries not treated as independent replicates, and strong familywise control for multiple independently decision-enabling claims with Holm as the default adjusted-p method absent a better preregistered method. | Root R is compatible with these defaults and does not override them in 2A. Convergence must bind the terminal T version; any Gate-2-specific departure must be prospective, justified, versioned, and recorded through the common override/conflict process. | `FROZEN_SCIENTIFIC_CORE` |
| `R06-CM-06_CENSORING_AND_VERSIONING_OWNERSHIP` | Stage 05 routed “exact censoring estimators” broadly to Root T and allows workload-matrix versioning after a new prospective question. | Current T imposes no universal censoring/imputation rule and requires a new protocol/analysis version for material changes to estimand, denominator, exclusions, or decision rules. | Gate-2 owns any censoring rule that changes its Gate-2 estimand/denominator and must freeze it prospectively; T supplies common governance, not a universal censoring algorithm. A matrix-only version is sufficient only for workload-profile changes that preserve the frozen scientific protocol; material scientific changes require the common protocol/analysis version transition. | `FROZEN_SCIENTIFIC_CORE` |

Until terminal Root T is available and 2A convergence resolves these rows, the conflict register is an explicit handoff surface, not permission for scored execution.

## 67. Final Root-R internal consistency ruling

The Root-R workload tiers, measurement boundaries, scenario taxonomy, recovery/idempotency rules, failure accounting, and mechanism-eligibility rules remain internally compatible after the Stage-06 ownership correction:

- workload profiles remain prospectively versioned vectors, with representative values conditional on authorized prior-gate/population evidence;
- wall-clock, latency, throughput, RAM, disk, I/O, artifact-growth, failure, recovery, and integrity measurements retain declared boundaries and missingness handling;
- cold, warm, restart, constructed-interruption, recovery, contention, and idempotency conditions remain distinct scientific scenarios rather than infrastructure prescriptions;
- every eligible launch/retry/recovery stays attributable in lineage, while an analysis-specific exclusion may affect the numerical estimand only under a frozen exclusion rule and never erases provenance;
- recovery success still requires applicable completeness/integrity validation, not process exit or eventual output alone;
- contention still requires realized-overlap evidence rather than intended concurrency alone;
- a valid no-deficit result remains a legitimate Gate-2 outcome and does not trigger workload escalation merely to manufacture a deficit; and
- mechanism-class eligibility remains separate from mechanism comparison, product/implementation selection, adoption authority, and Gate promotion.

## 68. Effective ownership after Stage 06

Stage-05 residual language is historical and remains visible in Git. For the living Root-R terminal handoff, the effective ownership is:

- **Gate-2 materiality threshold/invariant:** Root R/Gate 2; `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`; freeze prospectively.
- **Gate-2 repeat/confirmation rule and independent-run design:** Root R/Gate 2; `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` where exact counts/design depend on evidence; retries are never silently promoted to replicates.
- **Gate-2 censoring/missingness treatment that changes a Gate-2 estimand or denominator:** Root R/Gate 2, under common Root-T governance; freeze prospectively.
- **Common uncertainty level/default, dependence rules, paired/independent governance, and multiplicity default:** Root T/common convergence, subject to a prospectively justified Gate-specific override.
- **Exact runtime fields, APIs, commands, paths, reservation/collector/validator/reducer wiring:** Chapter 2B/R2; `DEFERRED_INTERFACE_BINDING`.
- **Representative workload/profile values, optional scenario activation, evidence-backed stress envelope:** `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`.

No current Chapter-1 symbol, API, CLI, schema field, path, product, provider, or infrastructure choice is part of this frozen scientific ownership split.

## 69. Final no-real-workload / no-adoption statement

Stage 06 performed reconciliation only.

No real or archive-scale workload was executed or measured. No naturally occurring failure incidence was observed. No real reliability/scale deficit was established. No mechanism class was empirically shown superior. No mechanism, queue, scheduler, database, vector service, persistence layer, cache, provider, model, or other infrastructure was selected, recommended as a winner, adopted, deployed, or authorized for adoption.

Provider/model activity: `NONE`. Model download: `NONE`. Protected/archive-media activity: `NONE`. Scored execution: `NONE`. Production render/export: `NONE`. Gate promotion: `NONE`.

## 70. Root-R terminal disposition

Root R 2A is terminal after this Stage-06 reconciliation. Its frozen scientific core is ready to be **reviewed by the owner/coordinator and later consumed by 2A convergence**, subject to the explicit common-method conflict register, terminal Root-T comparison, prior-gate-evidence conditions, and Chapter-2B interface bindings above.

This Stage does not run convergence, does not merge or mutate canonical `main`, and does not authorize any later stage.
