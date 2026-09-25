# Gate 1 Benchmark Protocol

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-q`  
**Phase:** `2A_NOW_CHATGPT`  
**Stage:** `01-bootstrap-scope-question`  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Scientific scope:** interface-independent representation/capability benchmark frame  
**Execution authority created here:** none

## 1. Purpose and scope

Gate 1 asks which representation, modality, model, provider, or retrieval capability deserves broader study. This protocol freezes the scientific frame for answering that question without presupposing which representation, implementation, model, provider, or execution boundary will be available or superior.

This document is deliberately upstream of the final Chapter-1 implementation interface. It defines what must be compared and interpreted scientifically, not how a current class, CLI, schema, adapter, provider API, or runtime happens to expose it.

Current benchmark evidence state:

- representation superiority: `NOT_OBSERVED`;
- capability superiority: `NOT_OBSERVED`;
- model superiority: `NOT_OBSERVED`;
- provider superiority: `NOT_OBSERVED`;
- cost/latency superiority: `NOT_OBSERVED`;
- an eligible Gate-1 winner: `NOT_OBSERVED`.

`NOT_OBSERVED` is an availability/state marker, not an evidence class. This protocol does not create empirical evidence.

## 2. Benchmark question

> Among policy-eligible and protocol-eligible representation/capability arms evaluated on the same preregistered comparison population, which arms, if any, produce evidence strong enough to merit broader study across declared quality, failure, cost, latency, and resource estimands?

The question is intentionally compatible with a future implementation whose API differs completely from the current repository. A valid answer may be that no arm is eligible, that available arms are not scientifically comparable, that no arm materially distinguishes itself, or that one or more arms merit broader study.

`NO_ELIGIBLE_WINNER` is therefore a legitimate future outcome. Gate 1 does not require a winner.

## 3. Scientific object of comparison

### 3.1 Arm

An arm is a preregistered instantiation of a scientific capability description plus all treatment-defining settings required to reproduce the comparison. The scientific description is distinct from the implementation/provider binding used later to execute it.

An arm may differ along one or more declared treatment axes, but hidden differences are not allowed. If two arms receive materially different information, sampling coverage, preprocessing, retrieval candidates, or post-processing, those differences are part of the treatment and must be recorded rather than treated as incidental implementation detail.

### 3.2 Capability taxonomy

The frozen taxonomy is capability- and operation-first, not provider-first. Later arms may occupy one or more of these conceptual families:

| Axis | Interface-independent scientific meaning | Stage-01 disposition |
| --- | --- | --- |
| Operation role | representation generation; retrieval/scoring; direct semantic observation; transcription/acoustic extraction; reranking/fusion | `FROZEN_SCIENTIFIC_CORE` |
| Input modality | text, image, sampled visual windows, native video, audio, transcript, or explicitly declared multimodal combinations | `FROZEN_SCIENTIFIC_CORE` |
| Output role | representation artifact, ranked candidate set, observation/assertion, transcript/acoustic artifact, or reranked/fused candidate set | `FROZEN_SCIENTIFIC_CORE` |
| Coverage/sampling | the declared temporal/spatial/audio coverage actually presented to the arm; coverage must not be upgraded into exhaustive observation | `FROZEN_SCIENTIFIC_CORE` |
| Composition | single-capability, transcript-assisted, multimodal, reranked, or fused processing; composition is a treatment property when used | `FROZEN_SCIENTIFIC_CORE` |
| Execution boundary | local or externally executed implementation characteristics that affect policy, latency, cost, and resources but do not define scientific superiority by themselves | `FROZEN_SCIENTIFIC_CORE` semantics; exact binding deferred |
| Model/provider/runtime identity | provenance needed to reproduce an executed arm; provider family never implies capability | `DEFERRED_INTERFACE_BINDING` |
| Repository/API/CLI symbols | implementation mechanism only | `DEFERRED_INTERFACE_BINDING` |

Provider or model names are not scientific capability classes. Provider availability, account eligibility, runtime support, pricing, or implementation convenience may determine whether an arm can be executed, but they do not by themselves establish quality or scientific superiority.

### 3.3 Comparability

Only arms answering the same declared scientific task over a commensurate population may enter a direct superiority comparison. Incomparable capability families may be benchmarked in parallel subquestions, but they must not be forced into a single ordinal ranking merely because a common software envelope can carry their outputs.

## 4. Comparison population and units

### 4.1 Population

The future scored population must be preregistered before outcome visibility and must be source-disjoint from any development/tuning material used to choose or tune Gate-1 treatments. The population must preserve its declared strata and eligibility rules even when an arm fails or becomes unavailable.

Stage 01 freezes the following population principles:

- the same frozen comparison population is presented to all directly comparable eligible arms;
- the query/task population is frozen before scored outcomes are inspected;
- source-disjointness is required between benchmark evaluation material and treatment-tuning material where such tuning exists;
- labels, relevance judgments, or reviewer decisions used for scoring are not exposed to an arm during inference;
- any capability-specific eligibility restriction is recorded explicitly and cannot silently shrink a competing arm's denominator.

Exact corpus size, strata, query inventory, and sampling counts are open scientific questions for later Root-Q stages and cross-gate preregistration convergence; they are not guessed here.

### 4.2 Units

The conceptual comparison units are:

1. **comparison episode** — one frozen task/query evaluated against the declared eligible population under one arm;
2. **paired scientific unit** — the same task/query/population observed under two or more directly comparable arms;
3. **attempt unit** — one actual arm execution attempt, including failed or partial attempts, used for latency/resource/failure accounting;
4. **judgment unit** — one immutable reviewer/label judgment associated with the exact query, source revision/interval, rubric, and benchmark version.

Later stages may refine statistical aggregation, but they may not erase failed attempts or change the population after outcome visibility.

## 5. Arm availability and eligibility

Availability is not a quality result. The later treatment matrix must be able to represent, without fabricating output, at least these semantic conditions:

- an arm is scientifically eligible and executable under the frozen protocol;
- an arm is scientifically eligible but unavailable in the authorized runtime/account/environment;
- an arm is technically available but not eligible for the declared capability/task;
- an arm is blocked by policy/authorization rather than by capability;
- arm availability has not yet been observed.

The exact machine-readable availability tokens and per-arm rows belong to later Root-Q treatment-matrix work. Stage 01 freezes only their semantics.

Rules:

- an unavailable arm produces no synthetic score and no imputed benchmark output;
- unavailability is not evidence of inferiority;
- capability mismatch is not equivalent to runtime failure;
- policy ineligibility is not equivalent to capability failure;
- a missing output from an attempted eligible arm is retained as failure/missingness evidence and is not silently removed from the denominator;
- retries are separate attempts and must not overwrite the failed attempt that motivated them.

## 6. Estimand families

Stage 01 freezes the dimensions that a valid Gate-1 benchmark must cover. Exact formulas, primary/secondary designation, thresholds, uncertainty procedures, and multiplicity handling are finalized in later Root-Q/common stages before scored execution.

### 6.1 Quality

A quality estimand must be task-family appropriate and computed only over a preregistered denominator. Candidate dimensions include:

- retrieval/relevance usefulness for ranked candidate outputs;
- ranking quality where ordering is part of the declared capability;
- coverage/completeness where a capability can return partial coverage;
- observation correctness for future observation-style tasks when an independent reference is available;
- reviewer-defined usefulness where the protocol explicitly calls for human judgment.

Quality scores from scientifically incomparable tasks must not be collapsed into a universal model/provider score.

### 6.2 Latency and throughput

Latency/resource reporting must distinguish scopes that can materially change interpretation, including initialization/setup from steady-state attempt work where applicable. A future protocol may estimate end-to-end latency, per-unit latency, throughput, or both, but the measurement boundary must be declared before outcomes are visible.

### 6.3 Resource use

Resource dimensions may include compute occupancy, memory, storage, transferred bytes, persistent artifact footprint, and other reproducible machine-local measurements justified by the final execution environment. Exact telemetry bindings are deferred.

### 6.4 Monetary cost

Where an arm incurs monetary cost, the benchmark must preserve the pricing snapshot, billable unit, currency, and attempt scope used to compute it. Failed and partial attempts are not free for accounting purposes merely because they yield no quality score.

### 6.5 Joint interpretation

No single quality/cost/latency/resource scalar is assumed in advance. Any composite decision rule must be preregistered rather than chosen after seeing which arm it favors.

## 7. Failure and missing-output accounting

A benchmark that reports only successful arm outputs is invalid for comparative interpretation.

The future evidence package must preserve:

- every eligible execution attempt;
- terminal success, partial, failure, unsupported/unavailable, and policy-blocked conditions without conflating their meanings;
- missing output coverage and the exact unit affected;
- retry lineage as new attempts;
- resource/cost consequences of failed and partial attempts;
- the difference between no result, low-quality result, invalid result, and unavailable arm.

A partial provider/runtime result may contain individually valid assertions, but partial coverage cannot be upgraded to full benchmark success. Invalid protocol execution cannot yield a winner.

## 8. Leakage and asymmetry controls

A valid Gate-1 comparison must be falsifiable against the following leakage classes:

1. **source leakage** — evaluation sources overlap with treatment selection/tuning material;
2. **label leakage** — relevance labels, reviewer judgments, or gold outputs reach the arm or tuning process;
3. **query leakage** — scored queries are used to tune prompts, weights, preprocessing, fusion, thresholds, or routing;
4. **denominator leakage** — failures, no-results, or difficult strata disappear from one arm's denominator;
5. **information-budget asymmetry** — one arm receives extra metadata, transcript, frames, audio, context, or candidate sets not declared as part of the treatment;
6. **arm-specific outcome tuning** — an arm is retuned after seeing scored outcomes while competitors remain frozen;
7. **availability leakage** — only currently convenient/available implementations are treated as the scientific universe;
8. **synthetic-to-real leakage** — synthetic rehearsal success is presented as real benchmark evidence.

Any intentional asymmetry must be represented as a treatment difference and interpreted accordingly.

## 9. Nonclaims

This Stage-01 protocol does **not** claim:

- that any representation, capability, model, provider, modality, fusion method, or retrieval method is superior;
- that any named implementation is currently available, eligible, affordable, fast, or policy-permitted;
- that provider documentation proves this account's runtime behavior;
- that one provider family supports every capability implied by another;
- that a missing or blocked arm is inferior;
- that semantic/provider/model timestamps are exact edit boundaries;
- that Gate-1 results establish archive-scale reliability or justify Gate-2 infrastructure;
- that Gate-1 results constitute a human editorial decision or Gate-3 QC;
- that protocol/synthetic work is empirical evidence;
- that a Gate-1 result automatically promotes a model/provider/capability into production.

## 10. Outcome semantics

The frozen top-level outcome semantics are:

| Outcome | Meaning | Consequence |
| --- | --- | --- |
| `BENCHMARK_NOT_RUN` | no valid scored Gate-1 execution has occurred | all superiority claims remain `NOT_OBSERVED` |
| `INVALID_PROTOCOL` | execution or evidence violates a load-bearing preregistered rule | no superiority/winner claim may be produced |
| `NO_ELIGIBLE_ARMS` | no arm satisfies the future scientific, policy, and execution eligibility conditions | preserve the negative availability result; do not invent a substitute |
| `NO_ELIGIBLE_WINNER` | valid eligible evidence does not justify selecting any arm as the Gate-1 winner under the preregistered rule | legitimate terminal scientific result; no forced promotion |
| `EVIDENCE_SUPPORTS_BROADER_STUDY` | one or more eligible arms satisfy a future preregistered rule for broader study | creates evidence for an owner/coordinator decision, not automatic production adoption or Gate promotion |

Where several scientifically incomparable capability families each produce valid evidence, the protocol may report family-specific results without manufacturing an overall winner.

Current state: `BENCHMARK_NOT_RUN`; superiority remains `NOT_OBSERVED`.

## 11. Root decision-state table

Every material Stage-01 decision is classified below using the Chapter-2A decision-state discipline.

| Decision | State | Frozen meaning / boundary |
| --- | --- | --- |
| Gate-1 question is representation/capability science, not provider selection | `FROZEN_SCIENTIFIC_CORE` | benchmark asks what merits broader study without assuming a winner |
| Capability taxonomy is operation/modality/output/coverage/composition first | `FROZEN_SCIENTIFIC_CORE` | provider family does not imply capability |
| Direct comparison requires a commensurate scientific task and common frozen population | `FROZEN_SCIENTIFIC_CORE` | incomparable families are not forced into one ranking |
| Failures, missing outputs, and partial coverage remain visible | `FROZEN_SCIENTIFIC_CORE` | no survivor-only benchmark denominator |
| Unavailable/policy-blocked arms do not receive fabricated outputs | `FROZEN_SCIENTIFIC_CORE` | availability is not quality evidence |
| Quality, cost, latency, and resource evidence remain distinct dimensions unless a composite rule is preregistered | `FROZEN_SCIENTIFIC_CORE` | no outcome-selected scalarization |
| `NO_ELIGIBLE_WINNER` is a legitimate future outcome | `FROZEN_SCIENTIFIC_CORE` | benchmark need not produce a winner |
| Exact model/provider/runtime identities and repository/API/CLI bindings | `DEFERRED_INTERFACE_BINDING` | bound only after the immutable Chapter-1 candidate exists and later Root-Q/2B work authorizes it |
| Exact telemetry adapters, provider account/runtime checks, pricing capture, and run manifests | `DEFERRED_INTERFACE_BINDING` | implementation and current availability are not frozen scientific facts |
| Scored Gate-1 execution depends on valid prerequisite Gate evidence and preregistration | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | protocol design does not manufacture Gate-0 validity or execution authority |
| Any later Gate promotion or production adoption | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | requires separately valid evidence and owner/coordinator authority |

Open scientific questions are not silently converted into decisions. When resolved in later 2A stages they must receive one of the three allowed decision states.

## 12. Deferred bindings

The following are intentionally not fixed in Stage 01:

- the concrete treatment-matrix rows;
- named models, providers, checkpoints, endpoints, or account availability;
- exact Chapter-1 class/function/schema/CLI bindings;
- exact corpus size, strata counts, and query inventory;
- exact primary/secondary metric formulas, thresholds, uncertainty, and multiplicity rules;
- exact treatment eligibility/availability state tokens;
- exact warm/cold latency convention and telemetry source;
- exact monetary normalization and pricing snapshot mechanism;
- exact fusion/reranking parameters or modality weights;
- exact execution packets, attempt manifests, and result validators.

These omissions are deliberate protocol boundaries, not placeholders authorizing implementation choice.

## 13. Open questions carried forward

1. Which scientifically comparable treatment families should enter the first Gate-1 matrix once Stage-02 capability/population work is complete?
2. What population strata are required to prevent a representation from appearing strong only on one visual/task class?
3. Which task-family quality estimands are primary, and which remain secondary?
4. How should cross-gate statistical defaults from Root T constrain uncertainty, multiplicity, missingness, and exclusions?
5. What rule defines materially better evidence for broader study without collapsing quality, cost, latency, and resources into an outcome-selected score?
6. How are unavailable, policy-blocked, and scientifically ineligible arms represented mechanically while preserving the intended population?
7. Which prerequisite Gate-0 evidence state is sufficient for later scored Gate-1 execution under the approved architecture?

## 14. Stage-01 adversarial check

### 14.1 Interface replacement

**Question:** Would the benchmark remain meaningful if the final Gate-1 implementation API changed completely?  
**Result:** yes. The frozen question, treatment axes, population principles, failure accounting, leakage controls, nonclaims, and outcome semantics contain no repository function/class/CLI dependency.

### 14.2 Provider/model presupposition

**Question:** Does the protocol assume a specific provider/model must be included or win?  
**Result:** no. Concrete identities are deferred; unavailable arms are representable; provider family does not imply capability; `NO_ELIGIBLE_WINNER` is valid.

### 14.3 Missing/unavailable output

**Question:** Can a missing or unavailable arm be represented without fabricating output?  
**Result:** yes. Availability, policy eligibility, capability eligibility, attempted missing output, and low-quality output are separate concepts; no imputed score is permitted.

## 15. Stage boundary

This file is the Stage-01 benchmark frame only. It does not create the treatment matrix, finalize estimand formulas, execute a benchmark, call a provider/model, download a model, access protected/archive media, bind Chapter-1 interfaces, mutate canonical main, or promote any Gate.
