# Gate 1 Benchmark Protocol

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-q`  
**Phase:** `2A_NOW_CHATGPT`  
**Stage:** `02-treatment-capability-population`  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Scientific scope:** interface-independent representation/capability treatment and comparison-population model  
**Execution authority created here:** none

## 1. Purpose and scope

Gate 1 asks which representation, modality, model/capability, provider/runtime implementation, or retrieval capability deserves broader study. This protocol freezes the scientific comparison model without presupposing which implementation, model, provider, account, runtime, API, or repository symbol will later be available or superior.

Stage 01 established the benchmark frame. Stage 02 refines that frame by freezing:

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

## 9. Estimand families retained from Stage 01

Stage 02 does not finalize exact formulas. The benchmark must still preserve distinct quality, failure, latency, cost, and resource estimand families.

No single quality/cost/latency/resource scalar is assumed in advance.

Exact primary/secondary metrics, uncertainty, multiplicity, failure penalties, warm/cold timing conventions, and cost normalization are Stage-03/common-method work and must be frozen before scored execution.

## 10. Failure and missing-output accounting retained from Stage 01

A benchmark that reports only successful arm outputs is invalid.

The future evidence package must preserve:

- every eligible execution attempt;
- success, partial, failure, unsupported/unavailable, invalid, and policy-blocked conditions without conflation;
- missing-output coverage and exact affected units;
- retry lineage as new attempts;
- resource/cost consequences of failed and partial attempts;
- the difference between no result, low-quality result, invalid result, and unavailable arm.

A partial result may contain individually valid assertions, but partial coverage cannot be upgraded to full benchmark success.

## 11. Leakage controls retained and refined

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
10. **axis leakage** — a multi-axis bundled contrast is reported as a one-axis effect.

## 12. Nonclaims

This Stage-02 protocol does **not** claim:

- that any representation, capability, model, provider, modality, fusion method, runtime, or retrieval method is superior;
- that any named implementation is currently available, eligible, affordable, fast, or policy-permitted;
- that provider documentation proves this account's runtime behavior;
- that provider identity is a scientific capability definition;
- that a missing, blocked, or unavailable arm is inferior;
- that the future arm set is currently executable;
- that any exact model/checkpoint/provider/runtime identity is frozen;
- that exact population counts or metric formulas are frozen;
- that semantic/provider/model timestamps are exact edit boundaries;
- that Gate-1 results establish archive-scale reliability or justify Gate-2 infrastructure;
- that Gate-1 results constitute a human editorial decision or Gate-3 QC;
- that protocol/synthetic work is empirical evidence;
- that Gate-1 execution is authorized merely because this protocol is complete;
- that a Gate-1 result automatically promotes a model/provider/capability into production.

## 13. Outcome semantics

The frozen top-level outcome semantics remain:

| Outcome | Meaning | Consequence |
| --- | --- | --- |
| `BENCHMARK_NOT_RUN` | no valid scored Gate-1 execution has occurred | all superiority claims remain `NOT_OBSERVED` |
| `INVALID_PROTOCOL` | execution/evidence violates a load-bearing preregistered rule | no superiority/winner claim may be produced |
| `NO_ELIGIBLE_ARMS` | no arm satisfies future scientific, policy, execution, and preregistration eligibility | preserve the negative availability result; do not invent a substitute |
| `NO_ELIGIBLE_WINNER` | valid eligible evidence does not justify selecting any arm under the preregistered rule | legitimate terminal scientific result; no forced promotion |
| `EVIDENCE_SUPPORTS_BROADER_STUDY` | one or more eligible arms satisfy a future preregistered rule for broader study | creates evidence for an owner/coordinator decision, not automatic production adoption or Gate promotion |

Where scientifically incomparable capability families each produce valid evidence, the protocol may report family-specific results without manufacturing an overall winner.

Current state remains `BENCHMARK_NOT_RUN`; superiority remains `NOT_OBSERVED`.

## 14. Stage-02 decision-state table

| Decision | State | Frozen meaning / boundary |
| --- | --- | --- |
| Treatment identity is a vector of all scientifically material differences | `FROZEN_SCIENTIFIC_CORE` | hidden multi-axis differences may not be attributed to one axis |
| Representation, modality/information budget, capability, material configuration, composition, and coverage are treatment-defining when the materiality test is satisfied | `FROZEN_SCIENTIFIC_CORE` | axis membership is scientific, not API-driven |
| Provider/runtime identity is provenance first, not a capability class | `FROZEN_SCIENTIFIC_CORE` | provider branding cannot substitute for capability semantics |
| Exact model/checkpoint/provider/runtime identity | `DEFERRED_INTERFACE_BINDING` | bound only after immutable Chapter-1 candidate and later authorization |
| Operation/input/output descriptors are not automatically causal treatment axes | `FROZEN_SCIENTIFIC_CORE` | they become axes only when deliberately manipulated and material |
| One-axis claims require exactly one material delta and a common frozen population | `FROZEN_SCIENTIFIC_CORE` | otherwise use bundled/multifactor language |
| Direct comparisons are paired by default on the same task instance/population | `FROZEN_SCIENTIFIC_CORE` | failures remain in denominator under later missingness rules |
| Unpaired comparisons require prospectively distinct populations and weaker attribution | `FROZEN_SCIENTIFIC_CORE` | no hidden one-axis superiority claim |
| Population membership/strata freeze before scored outcome visibility | `FROZEN_SCIENTIFIC_CORE` | no outcome-selected denominator |
| Arm eligibility and availability remain independent semantic dimensions | `FROZEN_SCIENTIFIC_CORE` | absence reason must be preserved |
| Exact machine-readable arm-state tokens/schema | `DEFERRED_INTERFACE_BINDING` | frozen in later Root-Q/2B work |
| Primary arm-set additions/removals stop after scored outcome visibility | `FROZEN_SCIENTIFIC_CORE` | later arms require new versioned experiment or secondary/exploratory status |
| Scored Gate-1 execution requires accepted prerequisite Gate evidence and separate authorization | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | protocol completion creates no execution authority |
| Exact validity-bearing Gate-0 milestone/receipt sufficient for Gate-1 | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | must be supplied by governing authority; not guessed here |
| Any Gate promotion or production adoption | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | requires separately valid evidence and owner/coordinator authority |

## 15. Deferred bindings

The following remain intentionally unfrozen at Stage 02:

- concrete treatment-matrix rows;
- exact model/provider/checkpoint/runtime identities;
- exact Chapter-1 class/function/schema/CLI/API bindings;
- final machine-readable eligibility/availability tokens;
- exact corpus size, stratum counts, and query inventory;
- exact primary/secondary estimand formulas and thresholds;
- uncertainty, multiplicity, and inferential procedures;
- exact warm/cold latency convention and telemetry source;
- exact monetary normalization and pricing snapshot mechanism;
- exact fusion/reranking parameters or modality weights;
- exact execution packets, attempt manifests, and result validators;
- the exact validity-bearing Gate-0 milestone/receipt that later authorizes consideration of scored Gate-1 work.

These are deliberate boundaries, not placeholders authorizing implementation choice.

## 16. Open questions carried forward

1. Which provider-neutral arm families should populate the first treatment matrix under the Stage-02 treatment-axis rules?
2. Which population strata are required to avoid a capability appearing strong only on one visual/task class?
3. Which quality estimands are primary within each comparability family?
4. How should failure/missingness enter quality estimands without double counting?
5. Which latency/cost/resource boundaries are primary versus secondary?
6. How do Root-T common uncertainty and multiplicity rules constrain future multi-arm comparisons?
7. What exact machine-readable availability/eligibility vocabulary should Stage 04 freeze?
8. Which exact validity-bearing Gate-0 evidence record will governing authority accept as the prerequisite for any real/scored Gate-1 execution?

## 17. Stage-02 adversarial check

### 17.1 Hidden multi-axis contrast

**Question:** Could two arms differ on multiple material axes while being described as a one-axis comparison?  
**Control:** every direct contrast requires a treatment-delta vector; one-axis language is valid only with exactly one material delta and common population.

### 17.2 Provider branding

**Question:** Could provider branding substitute for a capability definition?  
**Control:** no. Provider/model names are insufficient descriptors; every arm requires a provider-neutral capability description before binding.

### 17.3 Outcome-informed arm membership

**Question:** Could arm eligibility be changed after observing quality outcomes?  
**Control:** no. The primary arm set freezes before any scored quality, failure, cost, latency, or resource outcome becomes visible to arm-membership decision-makers.

### 17.4 Population shrinkage

**Question:** Could an arm silently drop hard units because it cannot process them?  
**Control:** no. The unit remains under the preregistered denominator/missingness rule, or the capability belongs to a prospectively distinct family-specific population.

### 17.5 Operation/input-mode misclassification

**Question:** Could a transport/input encoding difference be labeled a scientific treatment even when information content is unchanged?  
**Control:** no. Operation/input/output descriptors are treatment axes only when deliberately manipulated and scientifically material.

### 17.6 Gate-0 assumption leakage

**Question:** Could this protocol imply Gate-1 execution automatically follows from protocol completion?  
**Control:** no. Scored execution remains `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` and separately owner-authorized.

## 18. Interface-independence and scope scan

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

Stage 02 performed no provider/model call, no model download, no protected-media access, no scored empirical execution, no production render/export, no Gate promotion, and no canonical-main mutation.

## 19. Stage boundary

This file now contains the Stage-01 benchmark frame plus the Stage-02 treatment, capability, eligibility, and comparison-population model.

It does **not** create the concrete treatment matrix, finalize estimand formulas, execute a benchmark, call a provider/model, download a model, access protected/archive media, bind Chapter-1 interfaces, mutate canonical main, or promote any Gate.

Stage 03 and later work are not executed by this stage.
