# Gate 1 Benchmark Protocol

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-q`  
**Phase:** `2A_NOW_CHATGPT`  
**Stage:** `06-final-reconciliation-handoff`  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Scientific scope:** interface-independent representation/capability treatment, frozen estimands, failure accounting, cost/latency/resource semantics, adversarial falsification, leakage control, and provider neutrality  
**Execution authority created here:** none

## 1. Purpose and scope

Gate 1 asks which representation, modality, model/capability, provider/runtime implementation, or retrieval capability deserves broader study. This protocol freezes the scientific comparison model without presupposing which implementation, model, provider, account, runtime, API, or repository symbol will later be available or superior.

Stages 01-05 established and adversarially tested the benchmark frame, treatment/capability and comparison-population semantics, quality estimands, denominator/failure accounting, measurement boundaries, availability/nonclaim rules, provider-neutral treatment identity, leakage controls, and valid result-state semantics needed before any scored execution. Stage 06 reconciles that cumulative Root-Q protocol as the terminal 2A handoff. The protocol therefore freezes:

- what constitutes a scientifically meaningful treatment axis;
- what belongs to treatment identity versus nuisance/configuration or descriptive metadata;
- the provider-neutral capability description required before implementation binding;
- the comparison population and evaluation-unit structure;
- paired versus unpaired comparison semantics;
- arm eligibility/availability semantics and pre-outcome arm-set rules;
- the Gate-0 evidence dependency that must remain unresolved until valid prerequisite evidence and separate authority exist.

Current benchmark evidence state remains:

- representation superiority: `NOT_OBSERVED`;
- capability superiority: `NOT_OBSERVED`;
- model superiority: `NOT_OBSERVED`;
- provider/runtime superiority: `NOT_OBSERVED`;
- cost/latency/resource superiority: `NOT_OBSERVED`;
- an eligible Gate-1 winner: `NOT_OBSERVED`.

`NOT_OBSERVED` is an availability/state marker, not an assertion-level evidence class. This protocol creates no scored empirical evidence.

## 2. Benchmark question

> Among policy-eligible and protocol-eligible representation/capability arms evaluated on the same preregistered comparison population, which arms, if any, produce evidence strong enough to merit broader study across declared quality, failure, cost, latency, and resource estimands?

A valid future outcome may be that no arm is executable, that available arms are not scientifically comparable, that no arm materially distinguishes itself, or that one or more arms merit broader study.

`NO_ELIGIBLE_WINNER` remains a legitimate future outcome. Gate 1 does not require a winner.

## 3. Scientific object of comparison

### 3.1 Arm

An **arm** is a preregistered instantiation of:

1. one provider-neutral scientific capability description;
2. the complete set of treatment-defining axis values needed to reproduce the scientific intervention;
3. the declared comparison-population relationship;
4. later, a separately bound implementation/provenance identity.

The scientific arm definition is distinct from the implementation/provider binding used later to execute it.

Two implementations are not the same scientific arm merely because they are marketed under the same provider/model family. Conversely, two implementation bindings need not constitute different scientific treatments when their scientifically material behavior and information budget are demonstrably identical under the frozen protocol.

### 3.2 Materiality test

A variable is **treatment-defining** when all of the following hold:

- changing it can plausibly alter the information available to the arm, the transformation performed, the candidate universe, the scoring/ranking behavior, or the produced scientific output;
- the change is intentional or uncontrolled across arms rather than held fixed by protocol;
- the variable is relevant to the scientific contrast being interpreted.

A variable is **not automatically a treatment axis** merely because it appears in an API, configuration file, provider dashboard, model card, runtime manifest, or repository schema.

If a variable is scientifically material but differs between arms, the difference must be part of the treatment identity or explicitly modeled as a nuisance/blocking factor. It may not disappear into implementation detail.

### 3.3 Frozen treatment-axis semantics

The following axis families are scientifically meaningful when the materiality test is satisfied.

| Axis family | Provider-neutral scientific meaning | Treatment rule | Decision state |
| --- | --- | --- | --- |
| Representation | The information representation used for the scientific task, including its semantic granularity and whether it is dense, sparse/symbolic, direct-observation, transcript-derived, acoustic, visual, or a declared composite | Treatment-defining when the representation available to scoring/retrieval/observation differs | `FROZEN_SCIENTIFIC_CORE` |
| Information modality | The channels of information actually made available: text, image, sampled visual windows, native video, audio, transcript, metadata, or declared multimodal combinations | Treatment-defining when information budget differs; descriptive only when identical across compared arms | `FROZEN_SCIENTIFIC_CORE` |
| Model/capability | The transformation capability applied to the declared inputs and scientific task, independent of brand identity | Treatment-defining when algorithmic/capability behavior differs; exact model/checkpoint identity is bound later | scientific semantics `FROZEN_SCIENTIFIC_CORE`; exact identity `DEFERRED_INTERFACE_BINDING` |
| Provider/runtime implementation | The execution implementation/provenance that realizes a scientific capability | Not a scientific capability class by itself. It becomes treatment-defining only when the comparison intentionally studies implementation/runtime effects or when it changes scientifically material behavior | semantics `FROZEN_SCIENTIFIC_CORE`; concrete binding `DEFERRED_INTERFACE_BINDING` |
| Treatment-defining configuration | Settings that alter coverage, information budget, retrieval/scoring behavior, prompt/instruction content, sampling, fusion/reranking, thresholds, candidate limits, or other scientific behavior | Must be frozen into treatment identity when material; otherwise held constant or modeled as nuisance | `FROZEN_SCIENTIFIC_CORE` |
| Pre/post-processing composition | Any preprocessing, candidate generation, transcript assistance, reranking, fusion, filtering, or post-processing that changes the information or output used by the scientific task | Treatment-defining whenever it can alter scored output | `FROZEN_SCIENTIFIC_CORE` |
| Coverage/sampling | Temporal, spatial, acoustic, textual, or candidate coverage presented to the arm | Treatment-defining when coverage differs; partial coverage cannot be upgraded into exhaustive observation | `FROZEN_SCIENTIFIC_CORE` |

Other axis families may be introduced only when the same materiality test is satisfied and the reason is frozen before outcome visibility. New axes may not be invented after outcomes are inspected merely to explain a preferred result.

### 3.4 Descriptors that are not automatically treatment axes

The following are descriptive dimensions first. They become treatment axes only if deliberately manipulated and scientifically material:

- **operation role** — representation generation, retrieval/scoring, direct semantic observation, transcription/acoustic extraction, reranking/fusion;
- **input form** — how the task payload is encoded or transported when the underlying information content is unchanged;
- **output role** — representation artifact, ranked candidate set, observation/assertion, transcript/acoustic artifact, or reranked/fused candidate set;
- **serialization/API shape** — request/response syntax, class name, CLI flag, schema field name, endpoint, or transport wrapper;
- **repository implementation symbol** — function/class/module identity.

Operation role and input/output form are essential capability descriptors and eligibility constraints, but they must not be misclassified as causal treatment axes merely because two systems expose different interfaces.

### 3.5 Treatment identity versus nuisance variables

A **nuisance/configuration variable** is a variable that can affect a measured outcome but is not the scientific factor intended to define the contrast.

Examples include, where applicable:

- machine load or concurrent unrelated work;
- cache state when not itself under study;
- network path or region when not the scientific question;
- hardware/runtime resource contention;
- attempt order;
- random seed or stochastic draw when repeated as part of the same treatment;
- logging verbosity, serialization detail, or telemetry transport that does not change scientific behavior.

Nuisance variables must be handled prospectively by one or more of:

- holding them constant;
- blocking/stratifying;
- randomizing/counterbalancing attempt order;
- repeating within the same treatment;
- recording them for preregistered adjustment or sensitivity analysis.

A nuisance variable may be promoted into a treatment axis only **before scored outcome visibility**, with a versioned protocol amendment and a scientific rationale. It may not be promoted post hoc to rescue a preferred interpretation.

### 3.6 One-axis versus bundled comparisons

Every direct arm contrast must declare a **treatment-delta vector** over all material axis families.

A contrast may be described as a **one-axis comparison** only when:

- exactly one material treatment axis differs;
- all other material treatment axes are equal or prospectively controlled as nuisance variables;
- the same frozen comparison population and scientific task are used;
- the information budget is equal except for the declared axis when equal information budget is required by the question.

If two arms differ on two or more material axes, the comparison is a **bundled treatment comparison** unless a preregistered factorial/multifactor design can identify separate effects. A bundled comparison may still be scientifically useful, but it cannot attribute the observed difference to one component.

Provider or model branding must never be used as shorthand to hide a multi-axis treatment delta.

## 4. Provider-neutral capability descriptor

### 4.1 Purpose

A capability descriptor must remain meaningful even if the final implementation is unknown or the eventual API changes completely.

A valid descriptor therefore states **what scientific operation is available and under what information contract**, not which company, model family, endpoint, package, or repository symbol provides it.

### 4.2 Frozen descriptor fields

Each future arm must be describable by the following provider-neutral fields:

| Descriptor | Meaning |
| --- | --- |
| Scientific task | The question the capability is asked to answer, such as producing a representation, scoring/retrieving candidates, direct semantic observation, transcription/acoustic extraction, or reranking/fusion |
| Operation role | The conceptual transformation performed |
| Accepted information channels | The actual text/image/video/audio/transcript/metadata channels available to the capability |
| Information-budget/coverage contract | The temporal/spatial/context/candidate coverage actually exposed |
| Output role | The scientific output class used by the benchmark |
| Output granularity | Item, segment/window, ranked list, assertion, transcript unit, fused candidate set, or another prospectively defined granularity |
| Composition dependencies | Upstream candidate sets, transcripts, representations, or other capabilities required for the arm to operate |
| Treatment-defining configuration | All material settings that can change the scientific output |
| Stochasticity/repetition contract | Whether repeated attempts under unchanged treatment may vary and how that fact is represented |
| Comparability family | The scientific family within which direct superiority claims are permitted |

Exact machine-readable field names, schemas, provider/model identifiers, endpoints, and Chapter-1 symbols are deferred to later Root-Q/2B binding.

### 4.3 Capability descriptor sufficiency rule

A provider/model name alone is never a sufficient capability descriptor.

If the scientific behavior cannot be described without using provider branding, the arm is not yet scientifically specified enough for preregistration.

## 5. Comparison population

### 5.1 Population object

The **comparison population** is the preregistered universe of task instances on which a direct scientific comparison is intended to generalize.

Its frozen scientific definition includes:

- task/query eligibility;
- source/evaluation-material eligibility;
- declared strata;
- the candidate/search universe where applicable;
- reference-judgment eligibility;
- any capability-family restrictions that are scientifically necessary;
- the denominator-preservation rule.

Exact corpus counts, query inventory, stratum sizes, and sampling counts remain for later Root-Q/common preregistration work. Stage 02 freezes the structure, not guessed counts.

### 5.2 Frozen-population principles

Before scored outcome visibility:

1. the population definition and strata are versioned and frozen;
2. development/tuning material is source-disjoint from benchmark evaluation material where treatment tuning exists;
3. all directly comparable arms receive the same eligible task instances and comparison universe;
4. labels/relevance judgments/reviewer decisions used for scoring are not exposed to the arm during inference;
5. arm-specific execution failure does not remove a population unit;
6. an unavailable arm does not cause the population to be redefined;
7. a scientifically necessary capability-family restriction creates an explicitly different comparison family rather than a hidden denominator shrinkage.

After scored outcome visibility, primary population membership may not be changed to improve an arm's result.

### 5.3 Evaluation units

The frozen conceptual units are:

1. **task instance** — one preregistered scientific question/query with its frozen evaluation context;
2. **comparison episode** — one task instance evaluated against the declared population under one arm;
3. **paired scientific unit** — the same task instance and comparison population observed under two or more directly comparable arms;
4. **attempt unit** — one actual arm execution attempt, including failed or partial attempts, nested within an arm and task instance;
5. **judgment unit** — one immutable human/reference judgment bound to the exact task, source revision/interval where applicable, rubric, and benchmark version.

Repeated attempts are not new independent task instances merely because execution is repeated.

### 5.4 Paired comparisons

Paired comparison is the default for direct arm contrasts when the same task instance can be presented to all arms.

A valid paired comparison requires:

- the same frozen task instance;
- the same population/candidate universe;
- the same reference-judgment target;
- the same denominator rule;
- declared treatment deltas only.

If one arm fails on a paired unit, the unit remains in the frozen comparison set. The failure is handled by the preregistered missingness/failure rule rather than deleting the pair.

### 5.5 Unpaired comparisons

An unpaired comparison is permitted only when pairing is scientifically impossible or when the question explicitly concerns different populations.

Unpaired evidence must:

- state why pairing is impossible or inappropriate;
- define each population separately before outcomes are visible;
- avoid one-axis causal language unless the design independently identifies that effect;
- avoid collapsing population differences into a provider/model-quality conclusion.

Capability families that answer materially different scientific tasks may be reported as parallel family-specific benchmarks rather than forced into a single ranking.

## 6. Arm eligibility and availability

### 6.1 Independent state dimensions

Eligibility and availability are separate dimensions. Stage 02 freezes their semantics but does not freeze final machine-readable token names.

Every proposed arm must be classifiable along at least these dimensions:

| Dimension | Frozen semantic possibilities |
| --- | --- |
| Scientific eligibility | eligible for the declared task/population; ineligible; not yet resolved |
| Protocol specification | completely specified before outcome visibility; incomplete; invalid for the frozen comparison |
| Policy/authorization | permitted for the contemplated execution; blocked; not yet decided |
| Implementation availability | executable in the authorized environment; unavailable; not yet observed |
| Population comparability | directly comparable on the frozen population; family-specific only; not comparable |
| Preregistration timing | frozen before scored outcome visibility; added/changed after visibility and therefore ineligible for the original primary comparison |

These dimensions must not be collapsed into one status code that erases why an arm is absent from a scored comparison.

### 6.2 Scored-entry rule

An arm may enter a future primary scored comparison only when, before outcome visibility:

- the scientific capability is fully specified;
- all material treatment axes are declared;
- the comparison population relationship is declared;
- the arm is scientifically eligible;
- required policy/owner authorization exists;
- an executable implementation is actually available under that authority;
- the arm was frozen into the preregistered primary arm set;
- all prerequisite Gate evidence required by governing authority is satisfied.

An arm failing any of these conditions receives no fabricated quality score.

### 6.3 Availability is not quality

The following distinctions are load-bearing:

- scientifically ineligible is not the same as unavailable;
- policy-blocked is not the same as capability failure;
- unavailable is not evidence of inferiority;
- not-yet-observed availability is not unavailability;
- attempted failure is not the same as pre-execution unavailability;
- low-quality output is not the same as missing output.

A missing output from an attempted eligible arm remains failure/missingness evidence and stays on the denominator according to the preregistered rule.

### 6.4 Adding or removing arms before outcome visibility

The primary arm set may be amended **only before any scored quality, failure, cost, latency, or resource outcome from the benchmark is visible to the decision-makers who control arm membership**.

A pre-outcome amendment must:

1. be versioned;
2. record the reason for addition/removal;
3. preserve the frozen population unless a separately versioned new experiment is created;
4. declare all material treatment axes for added arms;
5. re-run eligibility/comparability review;
6. update any preregistered multiplicity/statistical obligations in the common methodology before execution;
7. leave a durable record of removed or unavailable arms rather than erasing them.

An arm may be removed from the future executable set before outcomes only for a prospectively defensible reason such as scientific ineligibility, policy prohibition, or observed non-availability. That removal is not evidence of inferiority.

### 6.5 After outcome visibility

After scored outcome visibility begins:

- the original primary arm set is frozen;
- an unavailable, failed, or invalid arm is recorded with its disposition rather than deleted;
- a newly available arm requires a new versioned experiment or an explicitly secondary/exploratory analysis;
- a post-outcome configuration change creates a new treatment identity;
- no arm may be dropped because its observed outcome is inconvenient;
- no new arm may be added to the primary analysis because its observed or expected performance is attractive.

This rule prevents outcome-informed arm-set selection.

## 7. Gate-0 dependency and execution conditionality

The Gate-1 protocol can be designed now, but scored Gate-1 execution does not automatically follow from protocol completion.

The following decisions are `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`:

1. whether Gate 1 is eligible to proceed to a real/scored benchmark at all;
2. which validity-bearing Gate-0 terminal milestone/receipt is sufficient under the governing architecture;
3. whether the owner/coordinator separately authorizes the corresponding Gate-1 execution packet;
4. whether any Gate-0 result narrows, changes, or terminates the scientific need for a particular Gate-1 family.

Current repository handoff states that real Gate-1 benchmark/winner evidence is `NOT_OBSERVED` and that the real benchmark frontier is parked pending an exact validity-bearing Gate-0 terminal milestone/receipt. Stage 02 does not invent that future prerequisite SHA or treat a continuation/development base as sufficient evidence.

Therefore:

- protocol design may continue;
- candidate scientific arm definitions may continue;
- scored execution remains unauthorized;
- provider/model calls remain unauthorized;
- no winner or promotion may be inferred from protocol maturity.

## 8. Comparison integrity controls

### 8.1 Hidden multi-axis differences

For every direct contrast, the preregistration must enumerate the treatment-delta vector.

If more than one material axis differs, the report must use bundled/multifactor language unless the design identifies separate effects. A one-axis label is invalid when hidden material differences remain.

### 8.2 Information-budget asymmetry

If one arm receives additional transcript, audio, metadata, frames, context, temporal coverage, candidates, or other information, the asymmetry is treatment-defining unless the scientific question explicitly declares it as the axis under study.

Equal API syntax does not imply equal information budget.

### 8.3 Provider-brand substitution

Provider, model-family, product-tier, or runtime branding may be recorded later for provenance, but it cannot substitute for the provider-neutral capability descriptor.

No brand label establishes that two arms are comparable or that one supports a capability.

### 8.4 Population/denominator drift

A difficult stratum, no-result unit, failure, or unsupported unit may not disappear from one arm's denominator after outcomes are visible.

If a capability is scientifically incapable of operating on a stratum, that limitation must be declared before scoring and either:

- define a distinct family-specific population; or
- remain as a prespecified missingness/failure condition in the common population.

The choice must not be made after seeing which option benefits the arm.

## 9. Stage-03 quality estimands

### 9.1 Frozen notation and target population

For each comparability family \(f\):

- \(P_f\) is the frozen comparison population defined before scored outcome visibility;
- \(i\) indexes the independent task instances in \(P_f\);
- \(a\) indexes a protocol-eligible arm;
- \(w_i\) is the preregistered population/stratum weight for task \(i\). Equal weights are the default. Non-equal weights are permitted only when the target-population rationale and values are frozen before outcomes;
- \(q_{ai}\in[0,1]\) is the arm's full-contract task-quality score after applying the failure/missingness rules in Section 10.

A family-specific task scoring function is part of the scientific protocol, not an implementation convenience. It must be frozen before any scored output is visible.

The scoring contract is output-role specific:

1. **ranked retrieval / reranking:** the task score is a normalized graded-relevance ranking score over a preregistered cutoff \(K_f\), with missing ranks contributing zero gain. `nDCG@K_f` is the default scientific score unless a family-specific preregistration justifies another normalized ranking score before outcomes;
2. **structured observation / extraction:** the task score is the macro-average of the preregistered required-field rubric, normalized to \([0,1]\); omitted required fields contribute zero for those fields;
3. **unranked set / coverage output:** the task score is a preregistered normalized set-quality score over the full required output universe, not merely over returned elements;
4. **representation-generation arms:** a representation is not declared superior from an intrinsic embedding-distance statistic alone unless that statistic is itself the preregistered scientific task. Representation arms are ordinarily scored through a fixed downstream scientific task with all non-representation treatment axes controlled.

If a future comparability family cannot be mapped to one of these roles, it requires a versioned pre-outcome protocol amendment defining its normalized task score. No new score may be introduced after scored results are visible.

### 9.2 Primary scientific quality estimand Q1 — failure-inclusive arm utility

The primary arm-level scientific quality estimand is the frozen-population weighted mean:

\[
Q_a = \frac{\sum_{i\in P_f} w_i q_{ai}}{\sum_{i\in P_f} w_i}.
\]

This is explicitly **failure-inclusive**. An attempted eligible task cannot disappear because the arm failed, returned nothing, or returned only part of the required output.

For a preregistered repeated-attempt design with \(R_f>1\) fixed attempt slots per task, the task score \(q_{ai}\) is the arithmetic mean over those fixed slots after each slot receives its own success/failure score under Section 10. An unscheduled retry does not replace a failed primary slot.

### 9.3 Primary scientific quality estimand Q2 — paired treatment contrast

For arms \(a\) and \(b\) that are directly comparable on the same frozen population, the primary comparative quality estimand is:

\[
\Delta Q_{a,b}
= \frac{\sum_{i\in P_f} w_i(q_{ai}-q_{bi})}{\sum_{i\in P_f} w_i}.
\]

The pair is never reduced to "units where both arms succeeded." A failed or missing attempted output remains in the pair through its Section-10 task score.

An arm that was scientifically ineligible, policy-blocked, or not executable before any attempt receives no fabricated \(q_{ai}\) values. Such an arm remains visible in the arm-state table but is not converted into a zero-quality treatment effect.

### 9.4 Secondary quality and diagnostic metrics

Secondary metrics may explain the primary estimand but may not replace it after outcomes are seen.

At minimum, result packages must expose:

- complete-evaluable output rate;
- partial-output rate;
- attempted-failure rate;
- missing-output rate;
- invalid-output rate;
- delivered-output coverage against the full required contract;
- success-conditional quality \(Q^{success}_a\), clearly labeled **survivor-conditioned / descriptive** and never substituted for \(Q_a\);
- output-role component metrics, for example `Recall@K_f`, reciprocal rank, or success-at-\(K_f\) for ranked retrieval when those metrics are preregistered for that family;
- stratum-specific primary quality and failure summaries when strata were frozen prospectively.

A success-only table is allowed only as a secondary diagnostic table beside the failure-inclusive primary table.

### 9.5 Retrieval/usefulness is not exact edit-boundary accuracy

Gate-1 quality may evaluate whether an arm retrieves, ranks, identifies, or describes a **useful candidate region**.

It must not convert a semantic/model/provider timestamp into an exact source-frame/edit-boundary claim.

Therefore:

- semantic/model timestamps may support candidate-region relevance or coarse localization metrics only when the metric is explicitly labeled as candidate localization;
- no Gate-1 primary or secondary metric may claim exact cut-boundary error in frames, samples, or source-native PTS merely from semantic/model output;
- VFR frame identity is never inferred by `seconds × nominal FPS`;
- exact temporal-boundary accuracy requires deterministic source-native PTS/timebase/frame evidence and belongs to a separately authorized refinement/edit-QC question.

This boundary is `FROZEN_SCIENTIFIC_CORE`.

## 10. Stage-03 denominator, failure, and missing-output accounting

### 10.1 Frozen denominator

For an eligible attempted arm, the primary quality denominator is the entire preregistered \(P_f\), with the frozen weights \(w_i\).

The following may not shrink that denominator after scored outcome visibility:

- difficult tasks or strata;
- no-result tasks;
- arm runtime failures;
- timeouts;
- malformed or invalid arm outputs;
- partial outputs;
- unsupported behavior discovered only after execution;
- retry success after an earlier failure.

A scientifically necessary capability-family restriction may create a different population only if that restriction was declared before outcomes. It may not be retrofitted because an arm performed poorly.

### 10.2 Terminal state and primary-quality contribution

Each preregistered arm × task episode has exactly one primary terminal state for accounting.

| Episode state | Primary quality contribution | Denominator treatment | Interpretation |
| --- | ---: | --- | --- |
| complete, protocol-valid, evaluable output | family task score in `[0,1]` | retained | ordinary scored unit |
| partial but protocol-valid output | score against the **full required contract**; omitted required elements/ranks receive zero | retained | partial coverage is visible and cannot be upgraded to complete success |
| attempted failure / terminal error | `0` | retained | arm failure, not a removable missing value |
| attempted timeout | `0` | retained | failure; observed time-to-timeout remains latency evidence |
| attempted missing/no output | `0` | retained | missing output is failure evidence, not silent exclusion |
| arm-produced invalid output while benchmark protocol itself remains valid | `0` | retained | invalid arm output is an arm failure state |
| pre-execution scientific ineligibility | no fabricated score | not entered as an attempted arm | preserve state; not evidence of inferiority |
| pre-execution policy/authorization block | no fabricated score | not entered as an attempted arm | preserve state; not evidence of inferiority |
| pre-execution implementation unavailable / not executable | no fabricated score | not entered as an attempted arm | preserve state; not evidence of inferiority |
| benchmark/protocol contamination that invalidates the scientific comparison | no inferential score released for affected scope | affected scope is invalid, not silently deleted | yields `INVALID_PROTOCOL` unless contamination can be prospectively and demonstrably bounded |

The distinction between **arm-produced invalid output** and **invalid benchmark protocol** is load-bearing. The first is a treatment failure. The second invalidates the affected scientific inference.

### 10.3 Partial outputs

Partial output is scored against the complete requested contract.

Examples of the frozen principle:

- a ranked output shorter than the required cutoff has zero gain at unfilled ranks;
- a structured output with missing required fields receives zero for the missing fields;
- a coverage/set output is evaluated against the full required universe, not only the items it returned.

A partial result may still contain individually valid observations, but primary quality cannot condition on the subset the arm chose to return.

### 10.4 Attempts, repetitions, and retries

Every attempt is immutable and visible.

- Planned replicate attempts occupy prospectively fixed attempt slots and all slots enter the primary repeated-attempt task score.
- An unplanned retry is a new attempt with explicit parent/trigger lineage.
- A successful retry never erases or rewrites the earlier failure.
- Unless the preregistration explicitly defines retries as fixed primary attempt slots, unplanned retries are **secondary operational evidence**, not replacements for the primary scientific attempt.
- Cost, latency, and resource accounting includes the consequences of failed, partial, and retried attempts according to Sections 11 and 12.

### 10.5 Benchmark-system and reference-judgment failures

A failure outside the treatment arm must not be mislabeled as arm inferiority.

Examples include:

- benchmark-runner corruption before the arm starts;
- missing reference judgment required to score all arms;
- broken common input material;
- a common validator defect that makes the scientific result unknowable.

Such failures require an explicit protocol/measurement disposition. If the affected scope cannot be bounded independently of arm outcomes, the result is `INVALID_PROTOCOL`; if valid measurements remain but planned inference cannot be supported, the result is `DESCRIPTIVE_ONLY_RESULT` or `INSUFFICIENT_EVIDENCE` as defined in Section 17.

### 10.6 Failure estimands

Quality and failure are reported separately.

For each attempted arm:

\[
F_a = \frac{\#\{\text{attempted task episodes ending in failure, timeout, missing, or arm-invalid output}\}}{\#\{\text{preregistered attempted task episodes}\}}.
\]

The result package also reports the component proportions separately: failure, timeout, missing, partial, and arm-invalid-output.

No failure rate is inferred for an arm that was never executed because it was ineligible, policy-blocked, or unavailable.

### 10.7 No double counting

A failed/missing episode contributes zero to failure-inclusive primary quality **and** remains visible in the failure estimand. This is not an accidental double penalty: the two estimands answer different questions.

- \(Q_a\) asks what utility a user receives over the frozen task population when failures are part of real arm behavior.
- \(F_a\) asks how often the arm fails to produce a complete valid episode.

They are reported as separate dimensions and are never algebraically collapsed into a new post-hoc composite score.

## 11. Latency measurement semantics

### 11.1 Primary episode boundary

Latency is measured over an arm-specific episode with a provider-neutral boundary:

**start:** common benchmark inputs are ready in the frozen canonical form and the first arm-specific operation is about to begin;

**terminal:** the arm has reached a terminal success, partial, missing, timeout, or failure state and the required artifact/state is durable enough for the common validator to classify that terminal state.

This boundary includes arm-specific preprocessing, model/runtime invocation, provider transport/queue time when applicable, arm-specific post-processing, and any preregistered retry work that is part of the measured episode.

It excludes:

- common corpus preparation shared identically across arms;
- human relevance judging after arm output;
- unrelated scheduler delay or researcher think time;
- downstream editorial refinement not part of the Gate-1 arm.

Exact clocks, hooks, telemetry fields, and implementation symbols are `DEFERRED_INTERFACE_BINDING`.

### 11.2 Cold and warm states

Cold and warm latency are distinct estimands when reusable state can materially change latency.

- **cold:** no reusable arm-specific state established by the benchmark is assumed before the episode, except immutable installation/runtime prerequisites that are outside the episode by protocol;
- **warm:** a preregistered warm-up procedure has established the reusable state allowed for that arm.

Cold and warm observations are never pooled into one unlabeled primary latency scalar.

The exact implementation-specific warm-up action and observable cache/model-load state are deferred to 2B, but the scientific distinction is frozen here.

### 11.3 Latency summaries and failure visibility

For each declared state, result packages report at minimum:

- median terminal episode latency;
- 95th percentile terminal episode latency when sample size supports it;
- paired per-task latency difference or ratio for directly comparable arms;
- success-conditional latency as a secondary survivor-conditioned diagnostic;
- timeout/failure counts beside latency summaries.

Failed attempts retain their observed time to terminal failure or timeout. An arm is not allowed to appear "fast" merely because failed attempts were removed.

A fast-failure pattern must be interpreted jointly with the separate failure estimand; latency never overrides scientific quality/failure adequacy by itself.

## 12. Cost and resource measurement semantics

### 12.1 Monetary cost

The primary monetary quantity is **direct attributable episode cost per frozen task**, including:

- arm-specific billable invocation/inference/processing;
- arm-specific preprocessing or post-processing if separately billable;
- failed and partial attempts;
- preregistered retry work that belongs to the episode.

List price, marketing price, or public documentation does not become measured cost automatically.

If an actual attributable monetary charge is not available, the measured monetary value is `NOT_OBSERVED`; a separate descriptive price-model estimate may be reported only if labeled as such and frozen before outcome interpretation.

The provider-neutral accounting policy for taxes, credits/discounts, one-time versus episode charges, and any required currency normalization is part of the `FROZEN_SCIENTIFIC_CORE`: it must be prospectively declared before scored outcome visibility and applied consistently across directly compared arms. Exact billing parsers, provider billing-unit mappings, machine field names, and any exact conversion-snapshot identity remain `DEFERRED_INTERFACE_BINDING`, but they must be bound before scored execution and may not be selected after outcomes are visible. If truthful monetary normalization cannot be performed for a direct comparison, the affected cross-arm monetary comparison remains `NOT_OBSERVED` or is reported as explicitly descriptive rather than silently normalized.

Primary cost reporting uses the mean attributable episode cost per frozen task over the arm's prospectively planned attempted population. For a direct paired cost contrast, the task set is the same prospectively frozen paired set used for that comparison; failed, partial, timeout, and arm-invalid attempts remain in it. Missing monetary telemetry remains `NOT_OBSERVED` rather than causing task deletion. If an arm is pre-execution ineligible, policy-blocked, or unavailable and therefore is not attempted on the common planned set, no paired monetary-cost contrast is fabricated for that arm pair. A success-only or common-observed cost subset may be shown only as a clearly labeled secondary diagnostic and cannot support the primary superiority interpretation.

### 12.2 Resource dimensions

Resource measurements remain a vector, not a score.

Where scientifically relevant and actually observable, the frozen conceptual dimensions include:

- peak resident memory;
- CPU time;
- accelerator/device active time;
- read/write bytes or equivalent storage-I/O quantity;
- network ingress/egress bytes where network transport is part of the arm;
- persistent storage growth attributable to the arm;
- one-time initialization/model-load resource cost when the declared cold-start question includes it.

Exact local/provider telemetry sources and units are bound in 2B. A quantity that cannot be observed truthfully remains `NOT_OBSERVED`.

### 12.3 No post-hoc quality/cost/latency composite

The benchmark does **not** preregister a weighted scalar such as:

`quality - α × latency - β × cost - γ × memory`.

No weights may be invented after outcomes are seen.

Quality, failure, latency, cost, and resource dimensions are reported separately. A later broader-study rule may apply prospectively frozen adequacy constraints or a prospectively frozen multi-objective rule, but it must be versioned before scored outcome visibility and may not be reverse-engineered from the observed winner.

## 13. Leakage controls retained and refined

The protocol must remain falsifiable against:

1. **source leakage** — evaluation sources overlap with treatment selection/tuning material;
2. **label leakage** — relevance labels, reviewer judgments, or gold outputs reach the arm or tuning process;
3. **query leakage** — scored queries tune prompts, weights, preprocessing, fusion, thresholds, routing, or treatment membership;
4. **denominator leakage** — failures/no-results/difficult strata disappear from one arm's denominator;
5. **information-budget asymmetry** — undeclared extra modalities/context/candidates reach one arm;
6. **arm-specific outcome tuning** — one arm is changed after scored outcomes while competitors remain frozen;
7. **availability leakage** — current convenience is mistaken for the scientific universe;
8. **synthetic-to-real leakage** — synthetic rehearsal is presented as real benchmark evidence;
9. **arm-set leakage** — arms are added or removed after scored outcome visibility;
10. **axis leakage** — a multi-axis bundled contrast is reported as a one-axis effect;
11. **evaluation-to-construction leakage** — held-out labels, evaluator judgments, scored outcomes, or outcome-derived diagnostics influence arm inclusion, the provider-neutral capability descriptor, representation mapping, treatment-defining configuration, treatment identity, primary/secondary metric selection, or the decision to call a contrast one-axis versus bundled.

## 14. Nonclaims

This Gate-1 protocol does **not** claim:

- that any representation, capability, model, provider, modality, fusion method, runtime, or retrieval method is superior;
- that any named implementation is currently available, eligible, affordable, fast, or policy-permitted;
- that provider documentation proves this account's runtime behavior;
- that provider identity is a scientific capability definition;
- that a missing, blocked, or unavailable arm is inferior;
- that the future arm set is currently executable;
- that any exact model/checkpoint/provider/runtime identity is frozen;
- that exact population counts or all family-specific metric parameters are already frozen; Stage 03 freezes the core estimand/metric semantics while family-specific cutoffs, rubric parameters, and any permitted alternative score must still be frozen prospectively before scored outcome visibility;
- that semantic/provider/model timestamps are exact edit boundaries;
- that Gate-1 results establish archive-scale reliability or justify Gate-2 infrastructure;
- that Gate-1 results constitute a human editorial decision or Gate-3 QC;
- that protocol/synthetic work is empirical evidence;
- that Gate-1 execution is authorized merely because this protocol is complete;
- that a Gate-1 result automatically promotes a model/provider/capability into production.

## 15. Uncertainty, resampling, and paired-comparison logic

### 15.1 Independent uncertainty unit

Attempts and judgments are nested observations, not independent sampling units.

The resampling/inference unit is the **highest independent population-sampling cluster** declared by the preregistration.

- If each task instance is independently sampled and no source/query grouping creates dependence, the task instance is the resampling unit.
- If multiple task instances share one source, query family, performer/event, or another sampling cluster that makes them dependent, the whole cluster is the resampling unit.
- Attempt slots, retries, repeated model draws, and multiple judgments for the same task are carried with that cluster and are never resampled as if independent tasks.

This prevents pseudoreplication.

### 15.2 Paired resampling

For a direct arm contrast, resampling is paired by construction:

1. sample the frozen independent clusters;
2. preserve the frozen strata/target weights;
3. carry every compared arm's outcomes for the sampled cluster together;
4. recompute \(Q_a\), \(Q_b\), and \(\Delta Q_{a,b}\) on the same resampled cluster set.

An arm failure remains inside the paired cluster through its zero task-quality contribution. Pairwise resampling must never select only clusters where both arms succeeded.

### 15.3 Interval and multiplicity authority

Gate 1 freezes the estimand, pairing, and resampling unit here.

The exact confidence-interval construction, confidence level, small-sample fallback, and family-wise multiplicity convention are governed by the cross-Gate Root-T common methodology.

If the Root-T common rule is not frozen and compatible before scored execution, the Gate-1 benchmark is **not inferentially execution-ready**.

Any Gate-1-specific override must:

- be scientifically justified;
- be versioned before scored outcomes;
- state the exact family of comparisons it applies to;
- preserve the independent-cluster and paired-resampling principles above.

### 15.4 Descriptive finite-population result

If the benchmark intentionally measures the entire finite target population rather than a sample intended for broader generalization, the finite-population point estimates may be reported descriptively.

That does not authorize a generalization claim beyond the measured population.

If inferential uncertainty required by the preregistration cannot be produced validly, the result state is `DESCRIPTIVE_ONLY_RESULT` or `INSUFFICIENT_EVIDENCE`, not a fabricated confidence interval.

## 16. Stage-03 decision-state table

| Decision | State | Frozen meaning / boundary |
| --- | --- | --- |
| Primary arm quality is failure-inclusive weighted task utility over the frozen comparison population | `FROZEN_SCIENTIFIC_CORE` | attempted failures/missing outputs do not shrink the denominator |
| Primary direct comparison is the paired difference in failure-inclusive task utility | `FROZEN_SCIENTIFIC_CORE` | the same frozen units remain paired even when one arm fails |
| Ranked retrieval/reranking uses a normalized graded-relevance ranking score by default; other output roles require a pre-outcome normalized full-contract score | `FROZEN_SCIENTIFIC_CORE` | score selection may not be changed after outcomes |
| Partial outputs are scored against the full requested output contract | `FROZEN_SCIENTIFIC_CORE` | omitted required elements/ranks contribute zero rather than disappearing |
| Attempted failure, timeout, missing output, and arm-invalid output contribute zero primary quality and remain separate failure states | `FROZEN_SCIENTIFIC_CORE` | survivor-only primary quality is prohibited |
| Pre-execution ineligible, blocked, or unavailable arms receive no fabricated quality score | `FROZEN_SCIENTIFIC_CORE` | absence is not evidence of inferiority |
| Planned replicate slots remain fixed; unplanned retries never erase failed primary attempts | `FROZEN_SCIENTIFIC_CORE` | retry lineage and consequences remain visible |
| Latency episode starts immediately before arm-specific work and ends at a durable terminal state | `FROZEN_SCIENTIFIC_CORE` | common preparation and human judging are outside the Gate-1 episode |
| Cold and warm latency are distinct states when reusable state is material | `FROZEN_SCIENTIFIC_CORE` | no unlabeled pooling |
| Monetary cost is direct attributable episode cost; unobserved actual cost remains `NOT_OBSERVED` | `FROZEN_SCIENTIFIC_CORE` | list price is not silently upgraded to measurement |
| Resource evidence remains a vector of physical dimensions | `FROZEN_SCIENTIFIC_CORE` | no post-hoc scalarization |
| No quality/cost/latency/resource composite may be invented after outcomes | `FROZEN_SCIENTIFIC_CORE` | any multi-objective decision rule must be frozen prospectively |
| Independent sampling cluster is the resampling unit; attempts/judgments are nested | `FROZEN_SCIENTIFIC_CORE` | avoids pseudoreplication |
| Direct arm uncertainty preserves paired clusters and frozen strata | `FROZEN_SCIENTIFIC_CORE` | failures stay paired; success-only resampling is invalid |
| Gate 1 consumes Root-T common interval/multiplicity defaults rather than selecting favorable defaults after outcomes | `FROZEN_SCIENTIFIC_CORE` | compatible Root-T method must exist before inferential execution |
| Machine implementation/identifiers of the Root-T statistical method | `DEFERRED_INTERFACE_BINDING` | bound only after the common method is frozen |
| Exact clocks, telemetry sources, billing parsers, currency normalization, warm-up commands, and machine-readable field names | `DEFERRED_INTERFACE_BINDING` | bound only after immutable Chapter-1 candidate / 2B |
| Exact model/checkpoint/provider/runtime identity | `DEFERRED_INTERFACE_BINDING` | no provider/model commitment is frozen here |
| Scored Gate-1 execution and any broader-study/winner decision | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | requires accepted Gate-0 prerequisite evidence and separate authority |
| Exact validity-bearing Gate-0 terminal milestone/receipt | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | not guessed by Stage 03 |

## 17. Valid outcome states

Outcome state is evaluated per scientifically coherent benchmark scope/comparability family.

| Outcome | Meaning | Consequence |
| --- | --- | --- |
| `BENCHMARK_NOT_RUN` | no valid scored Gate-1 execution has occurred | superiority remains `NOT_OBSERVED` |
| `INVALID_PROTOCOL` | a load-bearing preregistered rule was violated and contamination cannot be bounded away from the scientific inference | no superiority or winner claim for the affected scope |
| `NO_ELIGIBLE_ARMS` | no arm satisfies the required scientific, policy, execution, preregistration, and prerequisite-evidence conditions | preserve the negative availability result; do not invent a substitute |
| `DESCRIPTIVE_ONLY_RESULT` | valid measurements exist, but the design or available evidence does not support the preregistered inferential comparison/generalization | report descriptive estimates only; no inferential winner claim |
| `INSUFFICIENT_EVIDENCE` | the intended comparison is scientifically valid but evidence is too incomplete, imprecise, or underpowered under the preregistered adequacy rule to support the decision | do not convert uncertainty into inferiority or force a winner |
| `NO_ELIGIBLE_WINNER` | evidence is decision-adequate under the preregistered rule, but no eligible arm satisfies the broader-study criterion | legitimate terminal scientific result; no forced promotion |
| `EVIDENCE_SUPPORTS_BROADER_STUDY` | one or more eligible arms satisfy the prospectively frozen broader-study rule | creates evidence for a separate owner/coordinator decision; not automatic production adoption or Gate promotion |

`INSUFFICIENT_EVIDENCE` and `NO_ELIGIBLE_WINNER` are intentionally distinct.

- `INSUFFICIENT_EVIDENCE` means the benchmark cannot support the intended decision.
- `NO_ELIGIBLE_WINNER` means the benchmark can support the decision and the answer is that none qualifies.

Where scientifically incomparable families each produce valid evidence, family-specific outcome states are reported without manufacturing an overall winner.

Current state remains `BENCHMARK_NOT_RUN`; superiority remains `NOT_OBSERVED`.

## 18. Result-package failure visibility requirements

A valid Gate-1 result package must make unsuccessful behavior mechanically visible.

At minimum it must contain, directly or through immutable referenced artifacts:

1. the full preregistered arm registry, including arms that were ineligible, blocked, unavailable, or never executed;
2. the frozen population/strata definition and denominator counts;
3. a task × arm terminal-state matrix;
4. the complete attempt ledger, including failed, partial, timeout, missing, invalid, and retried attempts with lineage;
5. the failure-inclusive primary quality table;
6. a separately labeled success-conditional quality table if reported;
7. failure/missing/partial/invalid component rates;
8. latency summaries with the exact episode boundary and cold/warm state;
9. cost/resource summaries with measurement provenance and `NOT_OBSERVED` values preserved;
10. uncertainty/resampling metadata identifying the independent sampling cluster, paired logic, strata, and Root-T statistical-method identity;
11. protocol, sample/population, metric, and analysis-version identities;
12. an explicit outcome-state record from Section 17.

A package that exposes only successful outputs, only successful-arm means, or only successful-attempt latency/cost is invalid for primary interpretation.

## 19. Deferred bindings and remaining open findings

The following remain intentionally unfrozen because they depend on Root T, later Root-Q population specification, 2B interface binding, or future authorization rather than the already-frozen Gate-1 scientific semantics:

- concrete primary-arm rows and their later observed availability/provenance bindings; the arm-state machine-readable tokens themselves were already frozen by Stage 04;
- exact model/provider/checkpoint/runtime identities;
- exact Chapter-1 class/function/schema/CLI/API bindings;
- exact machine-readable result-envelope field names;
- exact corpus size, stratum counts, query inventory, and family-specific \(K_f\)/rubric parameter values that must be preregistered before scoring;
- Root-T exact confidence-interval construction, confidence level, multiplicity family, and small-sample fallback;
- exact clocks, process hooks, telemetry collectors, warm-up commands, billing parsers, currency conversion snapshot, and cost normalization implementation;
- exact fusion/reranking parameters or modality weights;
- exact execution packets, attempt manifests, and result validators;
- exact broader-study adequacy/decision thresholds, which must be frozen prospectively before scored outcome visibility;
- the exact validity-bearing Gate-0 milestone/receipt that later authorizes consideration of scored Gate-1 work.

These are deliberate boundaries. None authorizes an executor to choose a favorable value after outcomes are visible.

The remaining open scientific/governance questions for later Root-Q/T work are:

1. Which provider-neutral arm families populate the first treatment matrix under the Stage-02 treatment-axis rules?
2. Which exact family-specific ranking cutoff/rubric parameters are preregistered for each comparability family?
3. Which Root-T interval and multiplicity defaults become binding for Gate 1?
4. What exact prospectively frozen adequacy/broader-study rule converts valid evidence into `NO_ELIGIBLE_WINNER` versus `EVIDENCE_SUPPORTS_BROADER_STUDY`?
5. What exact concrete arm population and observed availability/provenance bindings will later populate the Stage-04 registry contract without changing its frozen state vocabulary?
6. Which exact validity-bearing Gate-0 evidence record will governing authority accept as the prerequisite for any real/scored Gate-1 execution?

## 20. Stage-03 adversarial check

### 20.1 Survivor-denominator attack

**Question:** Can an unreliable arm look better by failing on difficult units and shrinking its denominator?  
**Control:** no. Attempted failures, timeouts, missing outputs, and arm-invalid outputs remain in the frozen population and contribute zero to failure-inclusive primary quality. Success-only quality is secondary and explicitly survivor-conditioned.

### 20.2 Partial-output attack

**Question:** Can an arm return only easy fields/candidates and be scored on that smaller output?  
**Control:** no. Partial output is scored against the full required contract; omitted required elements contribute zero and partial coverage is reported separately.

### 20.3 Retry masking attack

**Question:** Can a successful retry erase a failed first attempt?  
**Control:** no. Attempts are immutable; planned slots are fixed and unplanned retries remain secondary operational evidence with full lineage/cost/latency consequences.

### 20.4 Inconsistent latency-boundary attack

**Question:** Could cost/latency be compared across arms using inconsistent accounting boundaries?  
**Control:** no. The provider-neutral episode starts immediately before arm-specific work and ends at the durable terminal state. Common preparation and human judging are excluded consistently; exact hooks are later implementation bindings.

### 20.5 Fast-failure attack

**Question:** Could an arm appear low-latency or low-cost because it fails quickly?  
**Control:** failure-inclusive terminal latency/cost is reported together with failure rates; success-only performance is secondary. No scalar composite can trade failure away.

### 20.6 Unmeasured-price attack

**Question:** Could public list pricing be presented as measured monetary cost?  
**Control:** no. Unobserved actual attributable cost remains `NOT_OBSERVED`; any price-model estimate is separately labeled descriptive evidence.

### 20.7 Composite-score attack

**Question:** Could analysts invent weights after seeing which arm wins under different quality/cost/latency/resource trade-offs?  
**Control:** no. Post-hoc scalarization is prohibited. Any broader-study multi-objective rule must be prospectively frozen.

### 20.8 Pseudoreplication attack

**Question:** Could repeated attempts, multiple judgments, or many tasks from one source be treated as independent observations to make uncertainty look narrower?  
**Control:** no. Resampling occurs at the highest independent population-sampling cluster; nested attempts/judgments move with the cluster.

### 20.9 Exact-boundary authority attack

**Question:** Does any metric imply exact edit-boundary authority from semantic/model timestamps?  
**Control:** no. Gate-1 semantic timestamps remain candidate-region evidence only. Exact source-frame/PTS boundary claims require deterministic source-native evidence.

### 20.10 Scope/interface scan

Stage 03 introduces no:

- provider/model commitment;
- exact provider endpoint or API binding;
- current Chapter-1 class/function/schema/CLI binding;
- protected/archive-media assumption;
- real-observation claim;
- scored benchmark result;
- exact cut-boundary claim;
- production render/export authority;
- Gate promotion.

## 21. Interface-independence and scope scan

The frozen scientific core intentionally contains no dependency on:

- `src/**`;
- repository import paths;
- current Chapter-1 class/function names;
- CLI command names;
- provider endpoints;
- account identifiers;
- model/checkpoint names;
- protected/archive media;
- exact future execution packets.

Any later occurrence of those implementation bindings belongs in `DEFERRED_INTERFACE_BINDING` work.

Stage 03 performed no provider/model call, no model download, no protected-media access, no scored empirical execution, no production render/export, no Gate promotion, and no canonical-main mutation.

## 22. Stage boundary

This file now contains the Stage-01 benchmark frame, the Stage-02 treatment/capability/population model, and the Stage-03 estimand, denominator/failure, latency, cost/resource, uncertainty-unit, and outcome-state rules.

Stage 03 freezes the scientific accounting needed to prevent survivor bias and post-hoc scalarization. It does **not** create the concrete treatment matrix, bind exact model/provider/runtime identities, bind exact Chapter-1 interfaces, execute a benchmark, call a provider/model, download a model, access protected/archive media, measure real cost/latency/resources, mutate canonical main, or promote any Gate.

Stage 04 and later work are not executed by this stage.

## 23. Stage-04 machine-readable treatment-matrix contract

Stage 04 adds `GATE1_TREATMENT_MATRIX.json` as the machine-readable projection of the already-frozen Gate-1 treatment, availability, eligibility, comparison, outcome-state, and nonclaim semantics.

The JSON is a scientific protocol contract, not a concrete implementation inventory. In particular:

- exact provider, model, checkpoint, runtime, endpoint, repository symbol, and Chapter-1 binding identities remain `DEFERRED_INTERFACE_BINDING`;
- the actual primary arm rows are a future population and are not asserted to exist, be available, be eligible, or be executable now;
- provider/model/runtime names may later appear only as provenance/binding fields after the relevant facts are observed and before scored outcome visibility where required;
- a capability descriptor defines the scientific information/operation contract only and is not evidence that a real implementation has that capability;
- `NOT_OBSERVED` remains an availability/state marker and is not an evidence class.

If the Markdown protocol and the JSON disagree on a frozen scientific rule, Stage 04 is internally inconsistent and must not be used for scored execution until reconciled.

### 23.1 Frozen machine-readable state dimensions

The Stage-04 tokens are:

| Dimension | Frozen tokens |
| --- | --- |
| Scientific eligibility | `ELIGIBLE`, `INELIGIBLE`, `UNRESOLVED` |
| Protocol specification | `COMPLETE`, `INCOMPLETE`, `INVALID` |
| Policy/authorization | `PERMITTED`, `BLOCKED`, `UNDECIDED` |
| Implementation availability | `AVAILABLE`, `UNAVAILABLE`, `NOT_OBSERVED` |
| Population comparability | `DIRECTLY_COMPARABLE`, `FAMILY_SPECIFIC_ONLY`, `NOT_COMPARABLE` |
| Preregistration timing | `FROZEN_PRE_OUTCOME`, `POST_OUTCOME_ADDED_OR_CHANGED` |

These dimensions remain independent. They must not be collapsed into one state that hides why an arm did or did not enter a scored comparison.

### 23.2 Future arm-registry rule

The JSON freezes the required shape and scientific constraints of a future arm registry without populating a final model/provider inventory.

A future concrete row must carry:

- a provider-neutral capability descriptor;
- all material treatment-axis values;
- comparison-population and comparability-family relationship;
- eligibility, specification, authorization, availability, comparability, and preregistration-timing states;
- later implementation/provenance identity as `DEFERRED_INTERFACE_BINDING`.

No named provider/model/runtime is frozen by Stage 04. The future primary arm set may be populated or amended only before scored outcome visibility under the versioning, eligibility, comparability, and common-statistics obligations already frozen in Sections 6 and 15.

## 24. Stage-04 treatment-delta and comparison closure

Every direct contrast must enumerate its material treatment-delta vector over:

1. representation;
2. information modality;
3. model/capability;
4. provider/runtime implementation when scientifically material or intentionally studied;
5. treatment-defining configuration;
6. pre/post-processing composition;
7. coverage/sampling.

A comparison is one-axis only when exactly one material axis differs and the remaining material axes are equal or prospectively controlled as nuisance variables. If two or more material axes differ, the result is a bundled comparison unless a preregistered factorial/multifactor design identifies separate effects.

Therefore no provider/model/runtime brand name may compress several material changes into a claimed single-axis comparison.

Information-budget asymmetry remains treatment-defining unless the information budget itself is the declared axis under study.

## 25. Stage-04 availability, eligibility, and unavailable-arm outcomes

Pre-execution states are not quality outcomes:

- `INELIGIBLE` -> no fabricated quality score; not evidence of inferiority;
- policy `BLOCKED` -> no fabricated quality score; not a capability failure;
- implementation `UNAVAILABLE` -> no fabricated quality score; preserve the arm row and reason as a negative availability result;
- implementation availability `NOT_OBSERVED` -> do not relabel as `UNAVAILABLE`;
- an attempted failure/timeout/missing or invalid output -> remains on the frozen denominator and contributes zero primary quality under Stage-03 accounting.

After scored outcome visibility begins, the original primary arm set is frozen. Unavailable, failed, or invalid arms are recorded with their disposition rather than deleted. A newly available arm requires a new versioned experiment or an explicitly secondary/exploratory analysis.

The valid benchmark-level outcome vocabulary remains:

`BENCHMARK_NOT_RUN`, `INVALID_PROTOCOL`, `NO_ELIGIBLE_ARMS`, `DESCRIPTIVE_ONLY_RESULT`, `INSUFFICIENT_EVIDENCE`, `NO_ELIGIBLE_WINNER`, and `EVIDENCE_SUPPORTS_BROADER_STUDY`.

`NO_ELIGIBLE_WINNER` is a valid terminal scientific outcome and must never be replaced by a forced winner.

## 26. Stage-04 JSON/Markdown semantic cross-check

The machine-readable artifact and this Markdown protocol agree on the following load-bearing rules:

- provider/model identity is not a scientific capability descriptor;
- concrete identities remain `DEFERRED_INTERFACE_BINDING`;
- availability and scientific eligibility are independent;
- pre-execution unavailability does not create a quality score;
- attempted failure is distinct from pre-execution unavailability and remains in the failure-inclusive denominator;
- one-axis claims require exactly one material treatment delta;
- bundled comparisons cannot attribute an observed difference to one component;
- arm-set membership may not be outcome-selected;
- `NO_ELIGIBLE_ARMS` and `NO_ELIGIBLE_WINNER` remain valid non-success states;
- protocol/synthetic specification is not measured capability evidence;
- scored Gate-1 execution remains `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` and separately authorized.

## 27. Cross-gate statistical items for later Root-T convergence

Gate 1 supplies these frozen statistical constraints to Root T:

- the highest independent population-sampling cluster is the resampling unit;
- direct paired comparisons preserve paired clusters;
- frozen strata are preserved;
- failure-inclusive primary analysis retains failures rather than resampling successes only.

The following common statistical bindings remain open for Root-T convergence before inferential scored execution:

1. exact confidence-interval construction;
2. confidence level;
3. multiplicity family and adjustment convention;
4. small-sample fallback;
5. the common multiplicity-update protocol when the primary arm set is versioned before outcome visibility.

Machine implementation identifiers for the eventual Root-T method remain `DEFERRED_INTERFACE_BINDING`.

The exact prospectively frozen broader-study adequacy/decision threshold also remains unresolved; it must be fixed before scored outcome visibility but is not invented by this Stage-04 matrix.

## 28. Stage-04 adversarial check

### 28.1 Current-provider lock-in attack

**Question:** Does the matrix force currently known providers/models into the future benchmark?  
**Answer:** No. The actual arm rows are a future population, and concrete provider/model/checkpoint/runtime identities remain `DEFERRED_INTERFACE_BINDING`.

### 28.2 Outcome-informed arm-drop attack

**Question:** Can an unavailable arm be silently dropped after outcome visibility?  
**Answer:** No. Primary arm membership freezes at outcome visibility; unavailable/failed/invalid rows remain durably represented with their disposition.

### 28.3 Synthetic-to-real capability attack

**Question:** Can a provider-neutral or synthetic capability descriptor be mistaken for real measured capability?  
**Answer:** No. The descriptor defines the scientific contract. Real capability/availability requires later observation under authorized execution and retains the appropriate evidence/state semantics.

### 28.4 Scope/interface scan

Stage 04 introduces no:

- named provider/model/checkpoint/runtime commitment;
- exact provider endpoint/API binding;
- current Chapter-1 class/function/schema/CLI binding;
- protected/archive-media assumption;
- real-observation or measured-capability claim;
- scored benchmark execution or result;
- production render/export authority;
- Gate promotion.

## 29. Stage-04 boundary

Stage 04 freezes the machine-readable treatment-axis, capability-descriptor, arm-registry, availability/eligibility, treatment-delta, unavailable-arm, outcome-state, and scientific-nonclaim contract.

It does **not** populate the final concrete provider/model/runtime inventory, bind Chapter-1 interfaces, execute any benchmark, observe real implementation availability, resolve Root-T statistical defaults, access protected/archive media, call a provider/model, download a model, mutate canonical main, or promote any Gate.

Stage 05 and later work are not executed by this stage.


## 30. Stage-05 adversarial falsification closure

Stage 05 attempts to falsify the frozen Gate-1 protocol and the Stage-04 treatment-matrix contract before terminal reconciliation. The durable attack catalogue is `GATE1_FALSIFICATION_MATRIX.md`; this section records the root-owned repairs and the protocol rules that those attacks must not be able to bypass.

The falsification exercise creates no empirical evidence and no execution authority. Representation, capability, model, provider/runtime, quality, cost, latency, resource, and winner superiority remain `NOT_OBSERVED`.

### 30.1 Evaluation blindness and construction freeze

Before any held-out scored outcome or evaluator/gold judgment for the benchmark becomes visible to a person or process that can change the primary treatment set or analysis:

1. arm inclusion/exclusion and comparability-family membership must be frozen;
2. provider-neutral capability descriptors and every material treatment-axis value must be frozen;
3. treatment-defining prompts/instructions, preprocessing, representation mapping, routing, thresholds, fusion/reranking, candidate limits, coverage, and other material configuration must be frozen;
4. primary metric semantics and any family-specific cutoff/rubric parameters used by the primary analysis must be frozen;
5. the one-axis versus bundled classification for each planned contrast must be frozen.

Held-out labels, evaluator judgments, gold outputs, primary/secondary scored outcomes, or outcome-derived diagnostics may not be used to construct or tune those primary treatment definitions. If such information affects a treatment, arm membership, metric, or contrast classification after outcome visibility, that changed object belongs to a new versioned treatment/experiment or an explicitly secondary/exploratory analysis; it cannot remain in the original primary analysis.

Development/tuning information may be used only when its source/evaluation material is prospectively separated from the benchmark evaluation material under Section 5. Equality of query text alone does not prove absence of leakage; source, label, judgment, and outcome provenance must respect the same freeze boundary.

### 30.2 Treatment identity integrity and the three-way alias attack

Scientific treatment identity is the tuple of:

- the provider-neutral capability descriptor;
- all scientifically material treatment-axis values;
- the declared comparison-population/comparability-family relationship.

Deferred implementation/provenance identity is recorded separately and may not erase a scientific treatment delta.

During later 2B binding, implementation-facing names may expose concepts such as `requested_model`, `canonical_representation`, and `configuration`. These strings are used here only as an adversarial alias example; they are **not** frozen Chapter-1 field names or a required API/schema.

The falsification rule is:

- if the values represented by `requested_model`, `canonical_representation`, and `configuration` all differ between two bound arms, every scientifically material difference must be projected into the frozen treatment-delta vector;
- that contrast cannot be reported as one treatment change, one model effect, one representation effect, or any other one-axis effect merely because a later implementation collapses the values into one row or one display label;
- if two or more material scientific axes differ, the contrast is bundled unless a prospectively preregistered factorial/multifactor design identifies separate effects;
- canonicalization, hashing, provider branding, arm IDs, or descriptor equality may not merge materially different interventions into one scientific treatment.

Conversely, different implementation/provenance identifiers do not automatically imply different scientific treatments when all material scientific behavior and information budgets are prospectively demonstrated equivalent. Provider/runtime identity becomes treatment-defining only under the existing materiality rule.

### 30.3 Descriptor identity is not material-equivalence evidence

A provider-neutral capability descriptor is a scientific contract, not empirical proof that two implementations behave equivalently.

Therefore:

- equal descriptor text does not override an observed or prospectively known material difference in information budget, transformation, coverage, preprocessing, configuration, or output semantics;
- different descriptor or implementation labels do not prove a scientifically material difference by themselves;
- any equivalence claim needed to keep two bindings under one scientific treatment must be justified before scored outcome visibility using the frozen materiality criteria, not by provider marketing, API naming, canonicalization, or post-outcome convenience;
- real implementation availability/capability remains future observed state and may not be inferred from a synthetic descriptor.

### 30.4 Cost, latency, and resource boundary consistency

Direct cross-arm operational comparisons must use a prospectively common scientific accounting boundary.

For primary interpretation:

- the latency episode boundary remains the Section-11 start/terminal boundary for every arm;
- failed, partial, timeout, and arm-invalid attempts remain visible and are never dropped to make latency or cost appear favorable;
- primary paired cost comparison uses the prospectively frozen paired task set rather than a post-outcome success intersection;
- missing telemetry is represented as `NOT_OBSERVED`, not as zero and not as permission to shrink the denominator;
- taxes, discounts/credits, one-time charges, and currency-normalization policy are declared prospectively and applied consistently;
- exact provider billing fields, parser code, telemetry hooks, and conversion snapshot identifiers remain later interface bindings.

An arm that never entered execution because it was ineligible, blocked, or unavailable receives no fabricated zero cost, zero latency, or resource value.

### 30.5 Outcome-selected metrics and analysis drift

A primary result is invalid for confirmatory/winner interpretation if the primary metric, its cutoff/rubric parameters, treatment membership, or one-axis/bundled classification is changed after scored outcomes are visible in order to improve an arm's result.

Allowed post-outcome work must be versioned and labeled secondary/exploratory. Root T retains authority for the common analysis-versioning, interval, confidence-level, multiplicity, and small-sample conventions; Root Q does not edit those common contracts here.

### 30.6 Availability, PASS, and adoption non-equivalence

The following implications are prohibited:

- `AVAILABLE` -> scientifically superior;
- `UNAVAILABLE` -> scientifically inferior;
- protocol/schema/validator/harness `PASS` -> benchmark winner;
- benchmark execution completion -> adoption authority;
- `EVIDENCE_SUPPORTS_BROADER_STUDY` -> production promotion.

A conformance or execution-status `PASS` means only that the specifically named validation/execution condition passed. Scientific superiority requires the frozen benchmark estimands and valid measured evidence; adoption/promotion remains a separate owner/governance decision.

### 30.7 Frozen-core provider/interface audit

Stage 05 scanned the frozen-core protocol and treatment matrix for concrete provider, model/checkpoint, endpoint, package, repository implementation symbol, and current Chapter-1 API/class/function/CLI names.

Result: no concrete provider/model/checkpoint identity or exact provider endpoint/API is frozen into the scientific core. Generic words such as `provider`, `model`, `API`, `CLI`, and `src/**` occur only in scientific category descriptions, negative/interface-independence statements, or deferred-binding boundaries. Metric names such as `nDCG@K_f` and `Recall@K_f` are scientific metric semantics, not provider/interface bindings.

The later-binding aliases `requested_model`, `canonical_representation`, and `configuration` appear only in the adversarial attack above and in the falsification matrix; they do not become frozen machine-readable Chapter-1 field requirements.

## 31. Stage-05 residual classification

| Residual / finding | Classification | Required handling |
| --- | --- | --- |
| Root-owned leakage, treatment-identity, descriptor/materiality, unavailable-arm, denominator, cost-boundary, outcome-selected-metric, provider-neutrality, synthetic-to-real, and PASS/adoption attacks | `ROOT_Q_CLOSED` | controls are frozen in this protocol, the JSON projection, and the falsification matrix |
| Exact confidence-interval construction, confidence level, multiplicity family/adjustment, small-sample fallback, and common analysis-versioning compatibility | `CROSS_GATE_CONVERGENCE_REQUIRED` | reconcile with Root T; Root Q must not edit T |
| Exact broader-study adequacy/decision rule where it depends on the common uncertainty/multiplicity contract | `CROSS_GATE_CONVERGENCE_REQUIRED` | freeze compatibly before scored outcome visibility |
| Exact Chapter-1 field/API/schema mapping; concrete provider/model/checkpoint/runtime identities; concrete arm rows; telemetry hooks; billing parsers; currency-conversion snapshot identity; family-specific implementation bindings | `DEFERRED_INTERFACE_BINDING` | bind in later authorized 2B work without changing frozen scientific semantics |
| Exact validity-bearing Gate-0 terminal milestone/receipt and permission to execute the scored Gate-1 benchmark | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | require governing prerequisite evidence plus separate owner/coordinator authorization |

No Stage-05 root-owned falsification defect is left unclassified.

## 32. Stage-05 boundary

Stage 05 produces the adversarial falsification matrix and repairs only Root-Q-owned protocol/matrix defects. It does not edit Root T or any sibling root, bind current Chapter-1 interfaces, populate a concrete provider/model inventory, call a provider/model, download a model, access protected/archive media, execute a scored benchmark, observe real cost/latency/resources, mutate canonical main, promote a Gate, or make an adoption decision.

Stage 06 and later work are not executed by Stage 05.

## 33. Stage-06 terminal reconciliation and 2A handoff

Stage 06 reconciles the complete Root-Q artifact set without executing a benchmark or selecting a winner. The current empirical state remains `BENCHMARK_NOT_RUN`; representation, capability, model, provider/runtime, cost, latency, resource, and winner superiority remain `NOT_OBSERVED`.

### 33.1 Internal semantic reconciliation

The terminal Root-Q reading is:

- **treatment semantics:** scientific treatment identity is the provider-neutral capability descriptor plus every scientifically material treatment-axis value plus the declared comparison-population relationship; deferred implementation/provenance identity may not erase a material scientific delta;
- **population/comparison:** direct comparisons use the same preregistered comparison population and preserve pairing where scientifically possible; failures do not create an outcome-selected population;
- **estimands:** primary scientific quality remains failure-inclusive weighted task utility and paired failure-inclusive contrast; operational dimensions remain separate vectors rather than a post-hoc composite;
- **failure accounting:** attempted failure, timeout, missing output, and arm-invalid output retain the frozen unit and contribute zero primary quality; pre-execution ineligibility, policy block, or implementation unavailability receives no fabricated score;
- **availability:** `AVAILABLE`, `UNAVAILABLE`, and `NOT_OBSERVED` remain implementation-availability states independent of scientific eligibility and quality;
- **nonclaims:** protocol completeness, validation `PASS`, synthetic rehearsal, implementation availability, provider branding, or broader-study support does not itself imply superiority, adoption, production selection, or Gate promotion;
- **JSON/Markdown equivalence:** the machine-readable treatment matrix projects the same treatment-axis, arm-state, comparison, leakage, nonclaim, and outcome-state semantics as this Markdown protocol.

A stale Stage-03 carry-forward item is explicitly closed here: Stage 04 already froze the machine-readable arm-state vocabulary. What remains deferred is the future concrete arm population and observed provenance/availability binding, not the state-token vocabulary.

### 33.2 Root-Q positions for 2A convergence

Root Q does not adjudicate or edit mutable sibling-root artifacts in this terminal slice. The coordinator can nevertheless recover every Root-Q cross-root surface from this table without the chat transcript.

| Item ID | Counterpart | Classification | Root-Q position for convergence |
| --- | --- | --- | --- |
| `Q-T-UNCERTAINTY-MULTIPLICITY` | Root T | `CROSS_GATE_CONVERGENCE_REQUIRED` | Before inferential scored Gate-1 execution, the common method must freeze a compatible exact confidence-interval construction, confidence level, multiplicity family/adjustment convention, small-sample fallback, arm-set-amendment multiplicity update rule, and common analysis-versioning convention while preserving Q's independent-cluster and paired-resampling rules. |
| `Q-T-BROADER-STUDY-ADEQUACY` | Root T | `CROSS_GATE_CONVERGENCE_REQUIRED` | The prospectively frozen rule separating `INSUFFICIENT_EVIDENCE`, `NO_ELIGIBLE_WINNER`, and `EVIDENCE_SUPPORTS_BROADER_STUDY` must be compatible with the common uncertainty/multiplicity contract before scored outcome visibility. |
| `Q-P-GATE0-PREREQUISITE` | Root P / governing Gate-0 evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Root Q freezes no prerequisite SHA. Any real/scored Gate-1 execution remains blocked until governing authority identifies an exact validity-bearing Gate-0 terminal milestone/receipt and separately authorizes the Gate-1 execution packet. A continuation/development base is not silently upgraded into validity evidence. |
| `Q-R-SHARED-METHOD-SURFACE` | Root R | `FROZEN_SCIENTIFIC_CORE` convergence check | Root Q freezes no Gate-2 workload/mechanism rule. Convergence need only ensure that shared T-owned experiment identity, evidence-class, preregistration, exclusion/missingness bookkeeping, and analysis-versioning conventions do not contradict Q's failure-inclusive benchmark semantics. No direct Q-to-R outcome dependency is asserted here. |
| `Q-S-SHARED-METHOD-SURFACE` | Root S | `FROZEN_SCIENTIFIC_CORE` convergence check | Root Q freezes no Gate-3 editorial/QC rule. Convergence must preserve the common evidence vocabulary and temporal boundary: Gate-1 semantic/model timestamps remain candidate-region evidence only and cannot become exact editorial cut authority. No direct Q-to-S winner or promotion dependency is asserted here. |

### 33.3 Deferred interface bindings

The following remain `DEFERRED_INTERFACE_BINDING` and may not alter the frozen scientific semantics:

- exact Chapter-1 field/API/schema/CLI/repository-symbol mapping;
- concrete provider/model/checkpoint/runtime identities;
- concrete primary-arm rows and provenance;
- family-specific implementation bindings;
- exact execution packet/result-envelope field names;
- telemetry hooks, clocks, warm-up commands, billing parsers, provider billing-unit mappings, and exact currency-conversion snapshot identity;
- machine implementation identifiers for the eventual Root-T statistical method.

### 33.4 Conditional dependencies and terminal nonclaims

The exact validity-bearing Gate-0 terminal evidence and permission to run a scored Gate-1 benchmark remain `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`.

This terminal Root-Q handoff performed no provider/model call, model download, protected/archive-media access, scored benchmark execution, real cost/latency/resource measurement, production render/export, Gate promotion, winner selection, sibling-root mutation, convergence execution, or canonical-main mutation.

Root Q is terminal for its bounded 2A slice and is ready only for owner/coordinator review and later 2A convergence. It does not itself run convergence.

