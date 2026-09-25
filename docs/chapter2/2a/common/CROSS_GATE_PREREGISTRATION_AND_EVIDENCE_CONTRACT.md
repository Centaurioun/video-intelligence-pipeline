# Chapter 2A — Cross-Gate Preregistration and Evidence Contract

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-t` — Cross-Gate Statistics, Evidence, and Preregistration  
**Stage:** 06 — Final Root-T reconciliation and terminal handoff  
**Status:** Root-T Chapter-2A terminal common contract; Stages 01–06 reconciled; convergence not executed  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Chapter-1 interface dependency:** `NONE_FOR_FROZEN_CORE`

## 1. Purpose

Root T establishes common cross-Gate conventions for evidence, preregistration, analysis governance, and reproducibility.

The cross-Gate objective is **consistent evidence and analysis governance**, not one universal metric, one universal statistical test, one universal denominator, or one centrally imposed scientific estimand.

Gate-specific roots P/Q/R/S retain ownership of their Gate-specific scientific questions, populations, primary estimands, primary outcomes, and scientifically necessary Gate-specific rules. Root T supplies common conventions/defaults, records cross-Gate conflicts, and defines how a Gate may depart from a common default without silently rewriting either the common contract or the Gate's science.

## 2. Authority boundary

Root T may define cross-Gate conventions and defaults under:

- `docs/chapter2/2a/common/**`;
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/**`.

Root T does **not** own P/Q/R/S files and must not rewrite their Gate-specific primary scientific estimands.

A Gate-specific root may identify an explicit conflict between its scientific protocol and a Root-T common default. Such a conflict is not silently resolved by Root T. It is recorded, versioned, and carried to Chapter-2A convergence for reconciliation.

This contract creates no authority for:

- Chapter-1 product or `src/**` changes;
- current product schema/API/CLI names to become frozen scientific requirements;
- provider/model calls;
- model/checkpoint downloads;
- protected/archive media;
- scored empirical execution;
- production render/export;
- Gate promotion;
- canonical-main mutation.

## 3. Canonical scientific invariants

The following project-wide invariants apply unchanged.

### 3.1 Evidence classes

Assertion-level evidence classes are exactly:

- `MEASURED`
- `MATCHED`
- `VISUALLY_OBSERVED`
- `AUDIO_OBSERVED`
- `EDITORIAL_INFERENCE`

`NOT_OBSERVED` is an availability/state marker, not an evidence class.

No review, successful stage, downstream use, or common convention may silently upgrade the evidence class of an assertion.

### 3.2 Temporal evidence

Semantic/model/provider timestamps identify candidate regions only.

Exact temporal refinement requires deterministic source-native evidence such as source stream, PTS/timebase, frame evidence, and retained measurement derivation. VFR frame identity must never be inferred as `seconds × nominal FPS`.

Technical refinement does not itself constitute an editorial decision.

### 3.3 Source and provenance preservation

Source media is immutable by default. Locator-like identifiers are not canonical content identity.

Derived claims must retain enough provenance to resolve their source revision, input artifacts, producer attempt, and applicable policy. Corrections and later analyses supersede/version prior claims rather than erasing their provenance.

## 4. Cross-Gate methods frame

Stage 01 establishes the following sections and ownership boundaries. It does **not** freeze the later-stage detailed syntax, algorithms, thresholds, field schemas, or Gate-specific scientific choices.

### 4.1 Experiment / protocol / run / attempt identity

Cross-Gate governance uses distinct identities for distinct scientific or execution objects. Identity is not inferred from a path, branch name, timestamp, provider ID, filename, UI ID, or other mutable locator.

Stage 02 freezes the following distinctions:

- **experiment identity** — the durable identity of one empirical scientific objective/family. It groups protocol versions but does not identify one execution.
- **protocol-version identity** — one immutable version of the scientific protocol governing an experiment. A material scientific change creates a new protocol version rather than mutating an issued one.
- **run identity** — one frozen planned execution unit under exactly one protocol version and one frozen run-level binding set. A run is not a retry counter.
- **attempt identity** — one concrete execution invocation intended to realize one run. A fresh invocation after failure/abort is a new attempt.
- **artifact identity** — one immutable provenance-bearing artifact instance. Equal bytes do not erase distinct provenance; the same content produced by different attempts may have equal content digests but remains different artifact lineage.
- **analysis identity** — one immutable version of an analysis procedure/specification. A change to analysis logic creates a new analysis identity/version; outcome-visible changes may not retain the preregistered analysis identity.
- **reviewer identity** — a stable study-scoped or pseudonymous reviewer identity where reviewer linkage is scientifically required. It need not disclose a real-world identity.
- **observation identity** — one immutable reviewer/observer act against one declared target/context. A correction or reassessment creates a new observation identity linked to the prior observation; it does not overwrite it.
- **software-candidate identity** — one immutable software candidate/revision used by a run. A mutable branch or moving tag is not sufficient identity.
- **harness identity** — one immutable execution/measurement harness revision, distinct from both the scientific protocol and the software candidate it exercises.

The exact textual ID syntax, storage field names, registry implementation, repository paths, canonical serialization, and executable schema bindings remain `DEFERRED_INTERFACE_BINDING` for Chapter 2B.

### 4.2 Immutable lineage

Lineage is append-preserving and typed. Every identity reference names the identity type as well as the identifier so that a run cannot be confused with an attempt, artifact, analysis, or software candidate.

Required conceptual lineage includes:

- every protocol version is a version of exactly one experiment;
- every run is governed by exactly one protocol version;
- every run binds exactly one software-candidate identity and one harness identity when those are applicable to execution;
- every attempt belongs to exactly one run;
- every retry attempt records the prior attempt it retries when a prior attempt exists;
- every execution-result artifact identifies the producing attempt;
- every derived/analysis artifact identifies its source artifact(s) and governing analysis identity;
- every observation identifies its reviewer identity (or approved study-scoped reviewer token), its observed target, and the applicable protocol/review context;
- corrections, supersessions, invalidations, and replacements point to prior identities without altering the prior records.

Failed, aborted, interrupted, invalidated, or otherwise unusable attempts remain in lineage with their terminal state and retained available artifacts/diagnostics. Their absence of an eligible result is not converted into a stronger evidence class.

### 4.3 Protocol versioning

Preregistered scientific protocols are versioned artifacts.

A protocol change that materially changes an estimand, metric, denominator, exclusion rule, treatment/arm definition, population, or decision rule requires an explicit new version rather than silent in-place mutation.

Gate-specific protocol content remains owned by P/Q/R/S. Root T governs only the cross-Gate versioning convention.

Detailed protocol-version semantics are deferred to later Root-T stages.

### 4.4 Freeze timing

Before the first scored execution governed by a protocol version, the load-bearing scientific protocol and the identities of the corresponding analysis/metric implementation, run manifest, and expected result contract must be frozen together as required by the approved Chapter-2 design.

Outcome-visible changes cannot be represented as if they were part of the original preregistration.

The exact freeze package and timing mechanics are deferred to Root-T Stage 03 and future 2B binding.

### 4.5 Missingness

Missing results, unsupported outputs, failed attempts, incomplete coverage, and unavailable observations must remain explicit.

They must not silently disappear from the frozen population or denominator unless the Gate-specific preregistered estimand explicitly requires that treatment.

Root T will later define common missingness defaults; P/Q/R/S retain authority over Gate-specific estimand semantics.

Detailed missingness rules are deferred to Root-T Stage 03.

### 4.6 Exclusions

Every exclusion must retain a reason and timing record sufficient to distinguish preregistered eligibility rules from outcome-visible post hoc removal.

Hidden exclusions and survivor-only analysis are prohibited.

A Gate-specific scientifically necessary departure from a common exclusion default must use the override/conflict procedure in Section 6.

Detailed exclusion rules are deferred to Root-T Stage 03.

### 4.7 Uncertainty

Uncertainty must be represented rather than suppressed when the scientific claim requires it.

Root T does not impose one universal confidence interval, resampling method, variance estimator, or inferential framework across all Gates at Stage 01.

Common defaults and conditions for Gate-specific alternatives are deferred to Root-T Stage 04.

### 4.8 Multiplicity

Multiplicity must be handled transparently when multiple confirmatory claims, outcomes, contrasts, or families are present.

Stage 01 does not select a universal multiplicity correction or redefine any Gate's primary scientific outcome.

Common defaults, scope-of-family conventions, and exception handling are deferred to Root-T Stage 04.

### 4.9 Evidence classes

All downstream claims must preserve the canonical five evidence classes in Section 3.1 and the distinction between evidence strength and availability.

Synthetic/generated fixtures may support protocol or software validation but do not become real empirical observations merely because they are well formed.

Detailed cross-Gate evidence enforcement and falsification rules are deferred to Root-T Stage 05.

### 4.10 Analysis versioning

Preregistered primary analysis and later secondary/exploratory analysis must be distinguishable by durable version identity.

Outcome-visible changes to analysis logic require a new version and an explicit label; they may not masquerade as the frozen primary analysis.

Detailed analysis-versioning rules are deferred to Root-T Stage 05.

### 4.11 Reproducibility package

Each empirical evidence package must ultimately make the governing protocol, population/input identity, run/attempt lineage, software/harness identity, analysis identity, produced artifacts, failures/missingness, and relevant decision records reconstructable.

Stage 01 freezes that requirement at the conceptual level only. Exact machine-readable schemas and repository bindings belong to later Root-T stages and Chapter 2B.

### 4.12 Decision ledger

Material cross-Gate decisions must be durable, attributable, versioned, and assigned exactly one allowed Chapter-2A decision state.

The ledger must preserve the decision source, owning root or authority, affected scope, and any conflict/override relationship.

Exact ledger serialization is deferred; the Stage-01 decision-state table appears in Section 5.

## 5. Decision-state table

Every material Chapter-2A decision is exactly one of:

- `FROZEN_SCIENTIFIC_CORE`
- `DEFERRED_INTERFACE_BINDING`
- `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`

| Decision | State | Owner / effect |
| --- | --- | --- |
| Cross-Gate objective is consistent evidence/analysis governance, not one universal metric | `FROZEN_SCIENTIFIC_CORE` | Root T common contract |
| Root T defines common conventions/defaults only and cannot rewrite P/Q/R/S primary scientific estimands | `FROZEN_SCIENTIFIC_CORE` | Cross-root authority boundary |
| Canonical evidence classes remain exactly the five project classes; `NOT_OBSERVED` remains a state marker | `FROZEN_SCIENTIFIC_CORE` | All Gates |
| Semantic/model/provider time remains candidate evidence; exact temporal work remains source-native | `FROZEN_SCIENTIFIC_CORE` | All Gates |
| Missingness/failure/exclusion history may not be silently hidden or used to shrink a frozen denominator | `FROZEN_SCIENTIFIC_CORE` | Common default; Gate-specific estimand semantics remain Gate-owned |
| Outcome-visible analysis changes require a new version and explicit labeling | `FROZEN_SCIENTIFIC_CORE` | All Gates |
| Current Chapter-1 implementation symbols, API names, CLI names, and product schemas are not frozen cross-Gate science | `DEFERRED_INTERFACE_BINDING` | Exact binding waits for Chapter 2B / accepted immutable Chapter-1 candidate |
| Exact machine-readable identity, lineage, run-envelope, statistics-code, and reproducibility schema bindings | `DEFERRED_INTERFACE_BINDING` | Later Root-T detail and Chapter 2B |
| Any rule whose applicability depends on an actual prior-Gate empirical outcome remains explicitly outcome-gated | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | No downstream eligibility or promotion is assumed in advance |
| A Gate-specific departure from a common default is permitted only through recorded/versioned override plus conflict reporting | `FROZEN_SCIENTIFIC_CORE` | Gate owns science; convergence owns reconciliation |

## 6. Gate-specific override procedure

A Root-T common default is a governance default, not a license to overwrite Gate-specific science.

When P/Q/R/S concludes that a common default is scientifically inappropriate for its Gate-specific estimand, the Gate must record an override before convergence. At minimum the record must identify:

1. the Gate/root;
2. the common default being departed from;
3. the Gate-specific rule that replaces it for that protocol;
4. the scientific reason for the departure;
5. the affected estimand, denominator, missingness, exclusion, uncertainty, multiplicity, or evidence interpretation;
6. whether the departure was defined before or after outcome visibility;
7. the applicable protocol/analysis version consequence;
8. the Chapter-2A decision state;
9. a conflict identifier if the departure creates a cross-root incompatibility.

The override must not be implemented by Root T editing a sibling Gate file.

An override that is only an implementation/API accommodation is `DEFERRED_INTERFACE_BINDING`; it must not be disguised as a scientific-core change.

An override whose applicability depends on an actual prior-Gate outcome is `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`; it must not be treated as already satisfied.

## 7. Conflict reporting

Cross-root conflicts are first-class outputs.

A conflict exists when Root T and a Gate-specific root cannot simultaneously preserve both the common convention and the Gate's scientifically necessary protocol without an explicit exception or reconciliation.

Conflict reports must:

- identify all affected roots;
- identify the exact convention/decision in conflict;
- preserve each side's authoritative rationale rather than silently selecting one;
- state whether the conflict is blocking or can be represented as a versioned Gate-specific override;
- preserve the relevant decision states;
- remain unresolved until the Chapter-2A convergence process records the resolution source.

Root T does not merge sibling branches and does not resolve a Gate-specific scientific conflict by unilateral rewrite.

## 8. Stage-01 adversarial check

### 8.1 Does T accidentally choose Gate-specific primary outcomes?

No. This contract explicitly reserves Gate-specific primary scientific estimands and outcomes to P/Q/R/S and defines only common governance.

### 8.2 Can a Gate override a common default without recording/versioning the reason?

No. Section 6 requires a durable reason, timing, version consequence, decision state, and conflict record where applicable.

### 8.3 Does any section imply current product schema names are frozen cross-Gate science?

No. Current implementation/API/schema names are explicitly `DEFERRED_INTERFACE_BINDING`.

### 8.4 Placeholder / drift / exclusion / evidence / 2B-binding scan

- No unresolved implementation placeholder is used as a scientific rule.
- No outcome-visible analysis change is permitted to retain the original preregistered identity.
- Missingness and exclusions must remain explicit; hidden denominator shrinkage is prohibited.
- Evidence-class upgrades are prohibited.
- No current Chapter-1 API, CLI, function, class, or product schema is bound as frozen cross-Gate science.
- Detailed identity, statistical, evidence-enforcement, and machine-readable rules remain assigned to later Root-T stages rather than being prematurely executed here.

## 9. Stage-02 identity semantics

### 9.1 Identity is immutable after issuance

Once an identity is issued, the object-defining bindings associated with that identity do not change. Correcting metadata that is not object-defining may be represented as an append-only correction record, but it may not make an existing identity refer to a different scientific or execution object.

The minimum semantic identity key is the typed tuple:

`program scope + identity type + identity identifier`.

Chapter 2B may choose the concrete syntax and registry mechanism, but it must preserve typed uniqueness and non-reuse.

### 9.2 Experiment and protocol-version boundary

An experiment identity groups protocol versions for the same empirical scientific objective. It is not reused for a materially different scientific objective.

A new **protocol version** is required when a change materially alters any load-bearing scientific element, including an estimand, primary/confirmatory outcome, population/eligibility definition, treatment/arm definition, denominator rule, exclusion rule, decision rule/threshold, or preregistered analysis requirement.

Formatting, repository location, or later interface-binding changes that preserve the frozen science do not by themselves require a new protocol version; those are `DEFERRED_INTERFACE_BINDING`.

### 9.3 Run boundary

A run is one frozen planned execution unit. Its identity binds, conceptually, the protocol version plus the run-level execution intent needed to make its results interpretable. At minimum, a run may not silently change its protocol version, software-candidate identity, harness identity, declared input/population snapshot, arm/treatment configuration, or other load-bearing run-level configuration while retaining the same run identity.

A deliberate independent replicate or repeat after an eligible completed run is a **new run**, even when it intentionally uses the same protocol/software/harness configuration.

### 9.4 Attempt boundary

An attempt is one concrete invocation of one run.

A **new attempt under the same run** is appropriate only when the run-level scientific and execution bindings are unchanged and another invocation is being made to realize that same frozen run after a technical failure, abort, interruption, or other non-scientific inability to complete it.

A fresh invocation after a terminal eligible success is not silently appended as another attempt to select a preferred outcome. The cross-Gate default is that an independent repeat after success is a new run. Any scientifically necessary exception must be preregistered or use the Gate-specific override/conflict procedure.

An explicitly resumable execution may remain within one attempt only while it preserves one continuous attempt lineage and does not reinitialize the run as a fresh invocation. Exact process/runtime mechanics are deferred to Chapter 2B and Gate-2-specific protocol rules.

### 9.5 Software-candidate and harness separation

The software candidate under study and the harness that invokes/measures it are separate identities. One run ID may not silently refer to two software candidates or two harness revisions.

A mutable branch name, working-tree state, latest-build alias, or moving tag is not by itself an immutable software-candidate or harness identity. Chapter 2B must bind these concepts to immutable repository/content references once the accepted Chapter-1 candidate exists.

## 10. Artifact, analysis, reviewer, and observation lineage

### 10.1 Artifacts

An artifact identity represents one provenance-bearing artifact instance.

An execution-result artifact must identify the attempt that produced it. Moving or copying an artifact does not create a new scientific identity if its immutable content and lineage remain unchanged. Transforming content or changing producer provenance creates a new artifact identity.

Two artifacts may have the same content digest while retaining different artifact identities when their producer lineage differs. Therefore a content digest is an integrity/reference property, not a universal substitute for provenance-bearing artifact identity.

### 10.2 Analysis

An analysis identity identifies one immutable analysis procedure/version. Analysis outputs must reference:

- the analysis identity;
- the exact input artifact identities or frozen input set;
- the protocol version whose claim context they analyze;
- their own output artifact identities.

Changing analysis logic, model specification, metric computation, multiplicity handling, or other result-bearing procedure creates a new analysis identity/version. If the change occurs after outcome visibility, the new analysis must be explicitly labeled as later/secondary/exploratory as required by later Root-T stages; it may not masquerade as the frozen primary analysis.

### 10.3 Reviewer and observation

Reviewer identity and observation identity are distinct.

A reviewer identity may be study-scoped, role-scoped, or pseudonymous when that preserves the scientific design. An observation identity represents one review/observation act and binds the reviewer token, target, applicable protocol/review context, and any required blinding/context state.

A corrected or repeated assessment receives a new observation identity with an explicit supersession/repeat relation. The original observation remains immutable and visible in lineage.

## 11. Failure, abort, invalidation, correction, and supersession

Failed and aborted attempts are durable historical objects. A later attempt does not overwrite, delete, renumber into, or reuse the identity of the earlier attempt.

At minimum, retained attempt history must distinguish:

- the attempt identity;
- parent run identity;
- terminal state;
- retry/supersession relation where applicable;
- available produced artifacts/diagnostics;
- reason record when the attempt did not yield an eligible result.

An invalidated artifact or observation is retained with the invalidation/supersession relation and reason; it is not rewritten as though it never existed.

Identity/lineage status does not upgrade evidence. In particular, a successfully linked object is not thereby `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, or `EDITORIAL_INFERENCE`. Evidence classification remains a separate assertion-level property.

## 12. Digest and immutable-reference concepts

Stage 02 freezes concepts, not final algorithms or serialization:

- **identity identifier** — opaque durable identifier for a typed object;
- **content digest** — integrity reference over a defined byte/canonical-content representation;
- **immutable object reference** — repository object/content-addressed/bundle reference that cannot move to different content;
- **lineage reference** — typed reference from one identity to another, optionally accompanied by an expected digest/object reference;
- **human label/version label** — readable alias only; never sufficient canonical identity when mutable.

The concrete digest algorithm, canonicalization procedure, identifier grammar, UUID/ULID/hash choice, manifest field names, database/indexing strategy, file naming, and exact repository schema are `DEFERRED_INTERFACE_BINDING` to Chapter 2B.

## 13. Collision and reuse prevention

Cross-Gate identity issuance must fail closed on collision or reuse.

The frozen rules are:

1. an issued typed identity is never reassigned to a different object;
2. a duplicate identity whose object-defining bindings differ is invalid;
3. retired, failed, aborted, superseded, or invalidated identities remain reserved and are never recycled;
4. if a record presents the same run identity with a different protocol, software candidate, harness, or frozen run-level binding, the record set is invalid rather than merged;
5. if an execution-result artifact lacks a producing attempt, it is invalid as an attributable execution result;
6. if the same artifact identity resolves to different content digests or producer lineage, the record set is invalid;
7. if an observation identity resolves to a different reviewer/target/context tuple, the record set is invalid;
8. if one analysis identity resolves to different analysis logic/version content, the record set is invalid.

Chapter 2B must implement a registry/validation mechanism that enforces these semantics, but Stage 02 does not prescribe whether that mechanism is JSON Schema, code, a ledger, a content-addressed store, or another final implementation.

## 14. Gate-specific override/conflict procedure for identity defaults

A Gate may add stricter identity or lineage requirements when its scientific design requires them, and may define a more specific rule for when a repeat constitutes a new run rather than a new attempt.

It may not silently weaken the project invariants that an issued identity is immutable, failed/aborted history is retained, evidence is not upgraded by lineage, or a run identity cannot refer to conflicting protocol/software/harness bindings.

Any Gate-specific departure from a Root-T default must use Section 6 and must state:

- the common identity/lineage default being replaced;
- the Gate-specific scientific reason;
- the affected identity types and lineage relations;
- whether the decision occurred before or after outcome visibility;
- the protocol/analysis version consequence;
- one allowed Chapter-2A decision state;
- a conflict identifier when cross-root reconciliation is required.

Root T does not edit the sibling Gate protocol to enforce the departure.

## 15. Decision-state classification for Stage 02

| Material decision | State |
| --- | --- |
| Distinct experiment, protocol-version, run, attempt, artifact, analysis, reviewer, observation, software-candidate, and harness identities | `FROZEN_SCIENTIFIC_CORE` |
| Issued identities and historical lineage are immutable/append-preserving | `FROZEN_SCIENTIFIC_CORE` |
| Failed/aborted attempts remain in lineage and cannot be overwritten by retries | `FROZEN_SCIENTIFIC_CORE` |
| Same-run retry is allowed only when frozen run-level bindings are unchanged; deliberate repeat after eligible success defaults to a new run | `FROZEN_SCIENTIFIC_CORE` |
| Material scientific changes require a new protocol version | `FROZEN_SCIENTIFIC_CORE` |
| Execution-result artifacts must remain attributable to their producing attempt | `FROZEN_SCIENTIFIC_CORE` |
| Collision/reuse is fail-closed; retired/superseded identities are never recycled | `FROZEN_SCIENTIFIC_CORE` |
| Exact ID grammar, digest algorithm, canonicalization, registry, file layout, executable schema, API/CLI binding, and repository field names | `DEFERRED_INTERFACE_BINDING` |
| Exact immutable Chapter-1 software-candidate and harness references | `DEFERRED_INTERFACE_BINDING` |
| Any run/eligibility identity whose existence depends on a prior Gate outcome remains unsatisfied until that evidence exists | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 16. Stage-02 adversarial check

### 16.1 Could a rerun overwrite a failed attempt and erase history?

No. A fresh invocation receives a new attempt identity; the failed/aborted attempt remains reserved and retained with its terminal state and available diagnostics. A retry may reference it but cannot replace it.

### 16.2 Could one run ID silently refer to two different protocol/software identities?

No. Protocol version, software candidate, harness, and other frozen run-level bindings are object-defining. Conflicting bindings under one run identity are an invalid state.

### 16.3 Could an artifact be detached from the attempt that produced it?

Not if it is claimed as an execution result. Such an artifact must retain a producing-attempt relation. A detached execution-result artifact is invalid as attributable empirical evidence.

### 16.4 Drift / exclusion / evidence / interface scan

- No outcome-visible analysis change may retain the original frozen analysis identity.
- Identity rules do not create a mechanism for hidden exclusions; failed, aborted, invalidated, or missing-result attempts remain visible to later missingness/exclusion rules.
- Identity/lineage validity never upgrades assertion-level evidence class.
- No Chapter-1 function, class, CLI command, product schema, provider API, or executable harness field is frozen here.
- Exact schema/file/API implementation remains Chapter-2B work.

## 17. Stage boundary

Stage 02 ends with the identity/lineage rules above, the machine-readable conceptual contract, and its durable receipt.

It does **not** execute:

- Stage 03 preregistration-freeze/missingness/exclusion rule definition;
- Stage 04 statistical/uncertainty/multiplicity defaults;
- Stage 05 evidence/analysis-versioning falsification;
- Stage 06 final reconciliation/handoff;
- Chapter 2B executable interface/schema binding;
- any provider/model call, download, protected/archive-media activity, scored execution, render/export, or Gate promotion.

The next safe action is to wait for the owner to send the Stage 03 launcher.


---

## 18. Stage-03 preregistration freeze and outcome visibility

Stage 03 freezes the cross-Gate rules that determine when scientific choices become immutable and how missing, invalid, unavailable, not-assessed, and excluded observations remain visible in the empirical record. These are common governance defaults. They do not replace Gate-specific primary estimands owned by P/Q/R/S.

### 18.1 Outcome-visibility boundary

For one protocol/run lineage, the **outcome-visibility boundary** is crossed when a person or agent able to change the scientific protocol, estimand, denominator, exclusion rule, treatment definition, or analysis procedure first gains access to information that can reveal a scored empirical outcome or materially reveal its direction, availability, failure incidence, or comparative performance.

Outcome-bearing information includes, when applicable:

- primary or secondary outcome values;
- per-unit scored labels or result values;
- arm/treatment comparisons;
- aggregate metrics derived from scored units;
- missingness, failure, or availability patterns when those patterns are themselves an endpoint, a component of an endpoint, or sufficiently informative about comparative performance;
- human-review observations used in the empirical claim.

Administrative or technical information remains outside the outcome-visibility boundary only when the protocol has already classified it as non-outcome-bearing and it cannot reasonably reveal scored performance. If that distinction is uncertain, the conservative default is to treat the information as outcome-bearing.

A Gate-specific protocol may permit a blinded operational inspector to see bounded technical information without crossing the scientific decision-maker's outcome-visibility boundary only when all of the following were fixed beforehand:

1. the inspector cannot change the scientific protocol or analysis;
2. the accessible information is explicitly bounded;
3. the accessible information cannot reveal the scored outcome under that protocol;
4. the access and its purpose are durably recorded.

Absent those controls, access counts as outcome visibility.

Outcome visibility is irreversible for the affected protocol/run lineage. A later independent run may be prospectively registered under a new protocol version, but earlier visible outcomes remain part of the provenance and may not be erased from the design history.

### 18.2 What must be frozen before scored outcomes are visible

Before the outcome-visibility boundary for a scored run is crossed, the following must be fixed for that protocol/run as applicable:

- protocol identity and protocol version;
- population, sampling, eligibility, and unit-of-analysis rules;
- primary estimand;
- denominator rule for the primary estimand;
- exclusion criteria and how each criterion affects the denominator;
- treatment/arm definition and the rule for assigning or determining treatment availability;
- missingness/failure disposition semantics needed to interpret the estimand;
- analysis identity/version when a defined analysis procedure is required to produce the scored claim;
- any prior-Gate conditional rule that can activate, block, or select a downstream preregistered branch.

Stage 03 freezes these scientific semantics, not final executable field names, schemas, APIs, file formats, or code bindings. Exact machine-readable and Chapter-1 interface bindings remain `DEFERRED_INTERFACE_BINDING` for later Root-T/Chapter-2B work.

A scientific choice that was not frozen by this boundary cannot later be represented as though it had been part of the original preregistration.

## 19. Missingness, failure, invalidity, availability, assessment, and exclusion

### 19.1 Required semantic categories

For each affected protocol version and analysis opportunity, the empirical record must preserve enough information to distinguish at least these categories:

| Category | Frozen cross-Gate meaning | What it does **not** mean automatically |
| --- | --- | --- |
| `NO_RESULT` | A planned/eligible opportunity yields no eligible result for the target analysis, without being more specifically attributable to a runtime failure, protocol invalidity, unavailable arm, or unperformed assessment. | It does not automatically remove the unit from the denominator. |
| `RUNTIME_FAILURE` | Execution, measurement, transport, process, tool, or other technical failure prevents an eligible result from being produced or completed. | It is not evidence that the unit was scientifically ineligible or excluded. |
| `INVALID_PROTOCOL` | A run, attempt, observation, or result cannot support the intended protocol claim because a frozen protocol or integrity requirement was violated. | It is not permission to delete the underlying attempt/artifact or silently shrink the denominator. |
| `UNAVAILABLE_ARM` | A planned treatment/capability arm cannot be instantiated for that unit/run under the protocol's recorded availability/eligibility conditions. | It is not synonymous with runtime failure and does not by itself define the Gate's estimand. |
| `NOT_ASSESSED` | An otherwise relevant planned assessment was not performed or recorded, such as a human review that never occurred. | It is not a negative outcome and is not the same as exclusion. |
| `EXCLUDED` | A unit is outside a particular analysis population because a recorded exclusion/eligibility rule valid for that protocol version applies. | It is not a generic label for missing, failed, unavailable, invalid, or inconvenient outcomes. |

A Gate may record finer-grained reasons beneath these categories, and one execution lineage may contain several event facts, but the final analysis disposition must preserve the distinctions above rather than collapsing them into one generic missing bucket.

### 19.2 Missingness is not exclusion

`NO_RESULT`, `RUNTIME_FAILURE`, `INVALID_PROTOCOL`, `UNAVAILABLE_ARM`, and `NOT_ASSESSED` are not automatically exclusions. They remain observable disposition states and must be counted/reported according to the Gate-specific frozen estimand and denominator rule.

`EXCLUDED` affects an analysis denominator only when an exclusion/eligibility rule applicable to that analysis was frozen prospectively or is otherwise represented through an explicit later version as required below.

Therefore:

- a missing or failed unit may remain inside a frozen denominator;
- an unavailable arm may or may not change eligibility depending on the Gate-specific estimand;
- a protocol-invalid attempt remains in lineage even when it cannot support the target claim;
- an unperformed human assessment remains `NOT_ASSESSED`, not a negative rating;
- no category silently authorizes complete-case analysis or any other denominator reduction.

Root T deliberately does not choose one universal denominator or missing-data estimand for all Gates.

## 20. Exclusion timing, reason provenance, and denominator integrity

### 20.1 Required exclusion provenance

Every exclusion applied to a scientific analysis must be attributable to a durable reason record that preserves, conceptually:

- the affected unit/attempt/observation/artifact identity or frozen unit set;
- the protocol version;
- the exclusion rule or eligibility rule that authorized the disposition;
- the factual reason/evidence supporting the rule's application;
- who or what made the determination;
- when the determination was made;
- whether the relevant scored outcome was visible at determination time;
- the effect on the named estimand/denominator;
- any supersession, correction, or amendment relation.

Exact field names and serialization remain Chapter 2B work.

### 20.2 Prospective exclusion

An exclusion is prospective when both the rule and its denominator consequence were frozen before outcome visibility for the affected protocol/run lineage.

The factual condition may be discovered before or after execution. What controls preregistration integrity is whether the rule existed prospectively and whether the later determination can be made without using the observed outcome to decide that the rule applies.

### 20.3 Late discovery of a preregistered exclusion condition

A preregistered exclusion condition discovered only after outcome visibility may still be applied under the original protocol when:

1. the exclusion rule itself was frozen prospectively;
2. its denominator consequence was frozen prospectively;
3. the factual determination does not depend on whether the observed outcome is favorable or unfavorable;
4. the late discovery and its timing are explicitly recorded;
5. the original run/attempt/artifact history remains retained.

This is a late discovery of an existing rule, not a new exclusion criterion.

### 20.4 New post-outcome exclusion criteria

A new exclusion rule invented or materially broadened after outcome visibility may not silently alter the original preregistered population or denominator.

Such a change requires a new protocol and/or analysis version as applicable. The original frozen analysis remains reconstructable under its original rule set. Any analysis using the new rule must be explicitly represented as a post-outcome amended, secondary, sensitivity, exploratory, or later prospective analysis according to its actual status; it may not masquerade as the original preregistered primary analysis.

Unfavorable or inconvenient results are never, by themselves, an exclusion reason.

### 20.5 No deletion as a substitute for disposition

Excluded, invalid, failed, aborted, unavailable, missing, or not-assessed units remain in provenance. The analysis view may omit an eligible `EXCLUDED` unit according to the frozen rule, but the historical object and the reason for its disposition are retained.

## 21. Protocol and analysis amendment/versioning rules

### 21.1 Changes before outcome visibility

Before outcome visibility:

- a material scientific change to population, sample rule, estimand, denominator, exclusion rule, treatment definition, decision threshold, or analysis requirement creates a new protocol version;
- a material change to the result-bearing analysis procedure creates a new analysis identity/version as defined in Stage 02;
- a previously issued run whose object-defining bindings are affected is not mutated in place; it must be closed/aborted as appropriate and a new run must bind the new protocol version;
- a non-scientific correction that does not change object-defining scientific semantics may be represented as an append-only correction rather than a new scientific version.

All superseded versions remain retained.

### 21.2 Changes after outcome visibility

After outcome visibility, a material scientific or result-bearing analysis change cannot preserve the fiction that the original preregistration was unchanged.

The amended record must preserve:

- the prior protocol/analysis identity and version;
- the new identity/version;
- the amendment reason;
- the time of amendment;
- the outcome-visibility state;
- the affected runs/analyses;
- the effect on the interpretation of preregistered versus later analyses.

The original preregistered analysis remains reproducible under the original frozen rules whenever its inputs remain valid. A later analysis may be scientifically useful, but its later status is part of the evidence and may not be hidden.

### 21.3 No return to a pre-visibility state

Once outcome-bearing information has been seen by the scientific decision process, the affected protocol/run lineage does not return to `pre-outcome` merely because files are hidden, a different operator takes over, or a new analysis script is created.

A genuinely independent later study/run can be preregistered prospectively under a new protocol version, but the design record must preserve that prior outcomes existed and were visible before the later design was frozen.

## 22. Conditional-on-prior-Gate evidence without retroactive preregistration rewrite

A downstream rule whose applicability depends on a real prior-Gate empirical outcome is `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` until the required prior evidence exists and is valid.

Where a downstream protocol preregisters alternative branches, it must freeze:

- the condition to be evaluated;
- the acceptable prior-Gate evidence source/type;
- the permitted branch alternatives;
- the effect of each branch on downstream eligibility, treatment, or analysis;
- the rule for unresolved/invalid prior evidence.

When the prior-Gate evidence becomes available, the resolution is an append-only decision event. It records the immutable prior evidence reference, the condition evaluated, the branch selected, the time/source of resolution, and the downstream protocol/run identity it activates or blocks.

Resolving a preregistered conditional branch does **not** rewrite the earlier preregistration and does not change the meaning of the earlier Gate's run.

If the observed prior-Gate evidence motivates an action that was not among the frozen alternatives, that action requires a new downstream protocol version before downstream outcome visibility. The old preregistration remains historical truth.

If the required prior-Gate evidence is absent, invalid, or insufficient, the conditional state remains unresolved; it must not be silently treated as satisfied.

## 23. Gate-specific override procedure for Stage-03 defaults

Section 6 remains the governing cross-Gate override mechanism. For a Stage-03 deviation, the Gate-specific record must additionally identify:

1. the exact common missingness/exclusion/freeze default being replaced;
2. the Gate-specific replacement rule;
3. the scientific reason the replacement is necessary for that Gate's estimand;
4. the affected population, denominator, category mapping, exclusion logic, or amendment rule;
5. whether the replacement was frozen before or after outcome visibility;
6. the protocol/analysis version consequence;
7. exactly one allowed Chapter-2A decision state;
8. a conflict identifier when cross-root convergence is required.

An override does not permit Root T to edit P/Q/R/S artifacts. A post-outcome override cannot retroactively relabel the original preregistered analysis as though the override had always existed.

## 24. Stage-03 decision-state classification

| Material decision | State |
| --- | --- |
| Outcome-visibility boundary and irreversibility for an affected protocol/run lineage | `FROZEN_SCIENTIFIC_CORE` |
| Population/sample rule, primary estimand, denominator, exclusion rule, treatment definition, and applicable analysis identity must be frozen before scored outcome visibility | `FROZEN_SCIENTIFIC_CORE` |
| Missing/no-result, runtime failure, protocol invalidity, unavailable arm, not assessed, and excluded are semantically distinct | `FROZEN_SCIENTIFIC_CORE` |
| Missingness/failure categories do not silently shrink a denominator | `FROZEN_SCIENTIFIC_CORE` |
| Exclusions require durable reason/timing provenance and historical retention | `FROZEN_SCIENTIFIC_CORE` |
| New post-outcome exclusion criteria or result-bearing analysis changes require explicit versioning and cannot rewrite original preregistration | `FROZEN_SCIENTIFIC_CORE` |
| Exact record field names, enums, timestamps, schema grammar, registry, storage layout, API/CLI bindings, and executable validators | `DEFERRED_INTERFACE_BINDING` |
| Exact Chapter-1 software/harness bindings used to enforce these rules | `DEFERRED_INTERFACE_BINDING` |
| Actual resolution of a downstream branch that depends on valid prior-Gate empirical evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 25. Stage-03 adversarial check

### 25.1 Can an exclusion be created after seeing an unfavorable outcome without a new analysis/version label?

No. A new or materially broadened exclusion rule after outcome visibility requires a new protocol and/or analysis version and cannot alter the historical identity of the original preregistered analysis. A late-discovered **pre-existing** exclusion rule may be applied only when its application is outcome-independent and the late discovery is recorded.

### 25.2 Can missing and excluded be conflated?

No. Section 19 distinguishes missing/no-result, runtime failure, protocol invalidity, unavailable arm, not assessed, and excluded. Missing/failure states do not automatically remove units from a frozen denominator.

### 25.3 Can a prior-Gate outcome retroactively alter the preregistered meaning of an earlier run?

No. A prior-Gate result may resolve a previously frozen conditional branch through an append-only decision event. It cannot rewrite the earlier Gate's protocol, run, estimand, or analysis identity.

### 25.4 Placeholder, drift, hidden-exclusion, evidence, and 2B-binding scan

- No unresolved placeholder marker is used as a scientific rule.
- Outcome-visible analysis drift cannot retain the original frozen analysis identity.
- Hidden exclusions and silent denominator shrinkage are prohibited.
- Missing/failure states and exclusions remain visible in provenance.
- No identity, missingness, or exclusion status upgrades an assertion-level evidence class.
- No Chapter-1 function/class/CLI/API/product schema is bound as frozen science.
- Exact machine-readable enforcement remains later Root-T/Chapter-2B work.
- Stage 04 statistical/uncertainty/multiplicity defaults are not executed here.

## 26. Stage-03 closure carried forward

The Stage-03 freeze, missingness, exclusion, amendment, and conditional-resolution rules above remain frozen. Stage 04 extends them; it does not reopen or weaken them.

## 27. Stage-04 statistical preregistration requirements

Before outcome visibility, every inferentially interpreted Gate-specific analysis must freeze, as applicable: estimand/effect scale; scientific unit of inference; clustering/nesting/repeated/block/reviewer/source/query/workload dependence; paired versus independent status; interval level and sidedness; uncertainty method or selection rule; resampling unit; primary/secondary/descriptive/exploratory claim status; multiplicity family and decision/error-control rule; missing/failure relationship to the estimand and denominator; any practical threshold or margin; and any planned sensitivity analysis affecting a scored claim.

Exact software libraries, functions, schemas, seed/RNG mechanics, validators, APIs/CLIs, and report-generation details remain `DEFERRED_INTERFACE_BINDING`.

## 28. Dependence-aware uncertainty

The uncertainty procedure follows the scientific unit supporting the intended generalization. Rows, candidates, frames, ratings, repeated measurements, and retry attempts are not presumed independent merely because separately recorded.

Where a defensible interval is appropriate, the common default is a two-sided 95% interval around the Gate-owned effect estimate. A different level or one-sided interval requires prospective scientific justification.

When resampling is used and no more appropriate design-specific method was preregistered, resample the independent sampling/assignment unit or the highest cluster needed to preserve relevant dependence. Pairing, blocks, repeated measures, and treatment linkage remain intact. Pseudo-replication by lower-level candidate or rating resampling is prohibited when it exaggerates precision.

A new attempt for the same frozen run is not a new independent scientific replicate. Independent repeat runs count separately only when the Gate protocol prospectively defines them as such.

If too few independent units or a degenerate design makes a defensible interval unavailable, report the estimate, independent-unit count, and limitation rather than fabricate precision.

## 29. Paired and independent comparisons

A paired comparison requires a prospectively meaningful common or matched scientific unit observed under compared conditions. The within-pair/block contrast is primitive, and pair/block identity is preserved in resampling. A post-outcome convenience match does not retroactively create a paired design.

An independent comparison requires distinct independent scientific units and no valid pairing/block relation. Other shared source, reviewer, workload, repeat-run, or clustering dependence must still be modeled or preserved.

Incomplete pairs and unavailable arms follow the frozen Gate-specific missingness/denominator rule; they are not silently dropped to simplify analysis.

## 30. Multiplicity

Multiplicity families are defined before outcome visibility by the claims that can independently support a shared scientific conclusion or decision, not by every reported statistic.

One preregistered primary inferential claim requires no multiplicity adjustment merely because descriptive metrics are also reported.

When multiple inferential claims can each independently trigger the same positive decision, the common default is strong familywise error control. If adjusted p-values are used and no better design-appropriate simultaneous method was preregistered, Holm's step-down procedure is the default.

A Gate may prospectively use a joint all-must-pass rule, hierarchical gatekeeping, simultaneous intervals, or another scientifically justified structure. Such a structure must be frozen or validly recorded through the override/conflict procedure.

An explicitly descriptive family need not receive formal correction if it cannot independently create a confirmatory claim. Descriptive reporting emphasizes effect magnitude, uncertainty where meaningful, independent-unit counts, and disposition counts rather than significance mining.

False-discovery-rate procedures are not the common default; they require prospective Gate-specific justification for a genuinely discovery-oriented family.

Unrelated Gate-specific families are not automatically pooled into a portfolio-wide family. A cross-Gate family exists only for an actual preregistered joint decision.

Outcome-dependent repeated looks, stopping, selection, or continuation are part of the statistical decision process. If required, their control rule must be preregistered; otherwise later looks are post-outcome analyses.

## 31. Missingness, effect magnitude, and decision thresholds

The uncertainty population and denominator must match the frozen estimand. `NO_RESULT`, `RUNTIME_FAILURE`, `INVALID_PROTOCOL`, `UNAVAILABLE_ARM`, and `NOT_ASSESSED` are not silently dropped because an uncertainty algorithm expects complete observations.

Root T imposes no universal imputation rule. Imputation, censoring, model-based missing-data procedures, or sensitivity analyses affecting a scored claim require prospective Gate-specific justification or explicit later-analysis status.

Effect estimate, uncertainty interval, hypothesis-test quantity when used, and practical/Gate-specific decision threshold are distinct. Statistical significance does not define practical importance. A conventional-null crossing does not automatically fail a Gate, and a small p-value does not automatically succeed or promote a Gate.

## 32. Gate-specific statistical override/conflict record

A Gate-specific replacement for a common Stage-04 default must durably identify: Gate/root; protocol/analysis identity; default replaced; replacement rule/method; scientific justification; affected estimand/effect scale; unit of inference/dependence; pairing/block/repeated structure; uncertainty level/sidedness/method/resampling unit; multiplicity family and correction/gatekeeping/descriptive rule; missing/failure and denominator implications; decision-threshold implication; timing relative to outcome visibility; protocol/analysis version consequence; exactly one allowed Chapter-2A decision state; and a convergence conflict identifier when required.

An override cannot waive dependence-aware inference or the prohibition on pseudo-replication; prospective primary/secondary/exploratory status; denominator and missing/failure provenance; separation of effect, uncertainty, and thresholds; evidence-class invariants; or append-preserving protocol/analysis history.

Root T does not edit sibling P/Q/R/S files. Unresolved scientific conflicts are carried to Chapter-2A convergence.

## 33. Stage-04 decision states

| Material decision | State |
| --- | --- |
| Unit of inference/dependence governs uncertainty and resampling | `FROZEN_SCIENTIFIC_CORE` |
| Common interval default is two-sided 95% when a defensible interval is appropriate | `FROZEN_SCIENTIFIC_CORE` |
| Pairing must be prospectively meaningful and preserved | `FROZEN_SCIENTIFIC_CORE` |
| Retry attempts are not independent scientific replicates by default | `FROZEN_SCIENTIFIC_CORE` |
| One primary inferential claim needs no correction solely because descriptive metrics exist | `FROZEN_SCIENTIFIC_CORE` |
| Multiple independently decision-enabling claims default to familywise control; Holm is default adjusted-p method absent a better preregistered method | `FROZEN_SCIENTIFIC_CORE` |
| Descriptive secondary reporting may remain unadjusted only while non-confirmatory | `FROZEN_SCIENTIFIC_CORE` |
| Effect, uncertainty, test quantity, and decision threshold remain distinct | `FROZEN_SCIENTIFIC_CORE` |
| Exact executable statistics, schemas, libraries, RNG/seeds, APIs/CLIs, and report mechanics | `DEFERRED_INTERFACE_BINDING` |
| Resolution of a preregistered statistical branch depending on valid prior-Gate outcome evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 34. Stage-04 adversarial check

Candidate-level or rating-level resampling cannot be treated as independent when source/query/reviewer/workload/run or another higher unit is the independent unit.

A secondary, descriptive, or exploratory metric cannot become the preregistered primary metric after its favorable outcome is visible; that is a later analysis/version.

The multiplicity rule is a default, not authority to rewrite a Gate-specific estimand. A scientifically different decision structure uses Section 32 and convergence if unresolved.

Uncertainty calculations cannot create a hidden complete-case denominator. Statistical precision, significance, or reproducibility does not upgrade assertion-level evidence class. No current Chapter-1 function/class/CLI/API/product schema or statistical library becomes frozen scientific core.

## 35. Stage-04 boundary

Stage 04 freezes only the cross-Gate statistical defaults and override/conflict rules above. It does **not** execute Stage 05 or Stage 06, Chapter 2B executable statistics/schema/API binding, provider/model calls or downloads, protected/archive-media access, scored empirical execution, production render/export, or Gate promotion.

The next safe action is to wait for the owner to send the Stage-05 launcher.

## 36. Stage-05 evidence taxonomy enforcement

Stage 05 closes the evidence-enforcement detail that earlier Root-T stages intentionally deferred. Assertion-level evidence classes remain exactly:

- `MEASURED`
- `MATCHED`
- `VISUALLY_OBSERVED`
- `AUDIO_OBSERVED`
- `EDITORIAL_INFERENCE`

`NOT_OBSERVED` remains an availability/state marker and is not a sixth evidence class.

Evidence strength is append-preserving. An existing assertion is not silently rewritten to a stronger class because a stage completed, lineage is internally consistent, an estimate is precise, a result is statistically significant, multiple reviewers agree, a synthetic fixture is realistic, or a downstream consumer trusts it. If genuinely stronger evidence is later collected, the stronger assertion is a new provenance-bearing assertion or superseding record that references the new evidence; the earlier record remains historical truth.

### 36.1 `NOT_OBSERVED` is not negative evidence

`NOT_OBSERVED` means that the required observation/evidence is unavailable, absent from the collected record, or not yet collected under the relevant protocol. By itself it cannot establish that an event, feature, defect, match, sound, visual property, or outcome is absent, false, zero, or negative.

A Gate-specific estimand may prospectively define how a no-result or not-assessed disposition contributes to a metric. That statistical rule does not convert `NOT_OBSERVED` into assertion-level negative evidence.

### 36.2 Human observation provenance

`VISUALLY_OBSERVED` and `AUDIO_OBSERVED` require attributable human observation provenance under a declared target and observation context. Model/provider output, generated labels, automated validators, or metadata do not become those classes merely because they concern visual or audio content.

A human may visually or audibly observe a synthetic/generated artifact. In that case the observation class may describe what the human observed in that synthetic target, but the assertion must retain synthetic/generated target provenance and cannot be promoted into evidence about a real/archive/production source that was not observed.

### 36.3 Inference is not measurement

`EDITORIAL_INFERENCE` may synthesize or interpret other evidence, but it does not inherit the strongest source class automatically. `MATCHED` does not become `MEASURED`, and statistical or deterministic agreement does not by itself create visual/audio human observation.

Exact Gate-specific rules for which assertions receive which class remain Gate-owned where scientifically necessary, subject to the non-upgrade invariants above.

## 37. Pre-scored freeze bundle for protocol and analysis identity

Before the first scored attempt for a run, and before outcome-bearing information from that run is visible to the scientific decision process, the following semantic roles must be frozen together by immutable identities or immutable object references:

1. **protocol-version identity** — the scientific protocol governing population/eligibility, estimands, outcomes, denominators, exclusions, treatment/arm semantics, decision rules, and preregistered analysis requirements;
2. **metric-code identity** — the immutable result-bearing implementation or specification that computes scored metric quantities from eligible inputs;
3. **statistics/analysis-code identity** — the immutable result-bearing implementation or specification for inferential transforms, uncertainty, resampling, multiplicity, sensitivity logic, and other preregistered statistical analysis;
4. **run-manifest identity** — the immutable planned-execution manifest binding the run to its declared population/input snapshot and other load-bearing run configuration;
5. **expected-result-schema identity** — the immutable structural result contract used to decide whether produced result artifacts are interpretable and complete under the protocol.

Existing run-level software-candidate and harness identities remain separately bound when applicable. A single immutable artifact may satisfy more than one code role only when the freeze record explicitly binds every role it serves; conceptual roles are not collapsed merely because bytes are shared.

The expected-result schema is a structural contract, not a desired outcome. It may define required fields, types, disposition/provenance requirements, and validation semantics, but it must not be populated or altered after outcome visibility to encode observed or preferred numerical results.

Every freeze reference must be immutable. A moving branch, mutable tag, latest-file path, UI alias, or other locator that can resolve to different bytes is insufficient as the sole frozen identity.

Exact Git/object fields, digest algorithms, canonical serialization, schema grammar, registry implementation, and Chapter-1 API/CLI bindings remain `DEFERRED_INTERFACE_BINDING` for Chapter 2B.

## 38. Freeze drift and analysis-version consequences

A frozen run may not silently substitute a different member of the Stage-05 freeze bundle.

Before outcome visibility, a load-bearing change is handled prospectively:

- a scientific protocol change creates a new protocol version;
- a result-bearing metric/statistics change creates a new analysis/code identity;
- a run-manifest change to object-defining run bindings creates a new run;
- a load-bearing expected-result-schema change creates a new schema identity and, when it changes run/result eligibility or interpretation, a new run or protocol/analysis version as applicable.

After outcome visibility, any result-bearing metric/statistics/analysis change is explicitly post-outcome for already visible data. It cannot retain the preregistered primary-analysis identity or be described as though it were frozen before the outcomes were known.

For already visible data, a changed result-bearing analysis is reported as a versioned secondary analysis (including sensitivity/corrective analysis) or as exploratory analysis according to its scientific purpose. The exact subtype label may be Gate-specific, but its post-outcome secondary/exploratory status is mandatory.

A formal new preregistration can make the changed method primary only for a new future run whose scored outcomes are not yet visible under that new freeze. It does not retroactively convert a post-outcome reanalysis of old visible data into the old preregistered primary analysis.

If a defect is discovered in the frozen primary implementation after outcomes are visible, the defect, original identity, original outputs when available, and invalidation/correction record are retained. A result-bearing fix receives a new identity and later-analysis status for those already visible data; history is not rewritten.

## 39. Cross-Gate override and conflict provenance

Root T supplies cross-Gate defaults and invariants; P/Q/R/S retain ownership of Gate-specific scientific estimands and primary outcome definitions.

A Gate-specific departure from a common Stage-05 default is valid only through a durable override/conflict record containing at least:

1. Gate/root and affected protocol/analysis identity;
2. exact common default being replaced;
3. Gate-specific replacement rule;
4. scientific justification;
5. affected evidence interpretation, freeze-bundle role, estimand, denominator, exclusion, metric, or analysis logic;
6. timing relative to outcome visibility;
7. protocol/run/analysis/schema version consequence;
8. exactly one allowed Chapter-2A decision state;
9. immutable provenance for the authority/evidence supporting the override when applicable;
10. convergence conflict identifier when reconciliation is required.

An override without this provenance is not a valid silent exception. Root T does not edit sibling Gate artifacts to make them conform. A real conflict is carried to Chapter-2A convergence.

If applicability depends on valid prior-Gate outcome evidence, it remains `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` until that evidence exists and the preregistered condition is resolved. Resolution instantiates the previously frozen branch; it does not rewrite the earlier protocol.

## 40. Stage-05 decision-state classification

| Material decision | State |
| --- | --- |
| Canonical evidence classes are exactly the five project classes | `FROZEN_SCIENTIFIC_CORE` |
| `NOT_OBSERVED` is availability/state only and cannot serve as negative evidence by itself | `FROZEN_SCIENTIFIC_CORE` |
| Evidence strength cannot be silently upgraded; stronger later evidence creates a new/superseding provenance-bearing assertion | `FROZEN_SCIENTIFIC_CORE` |
| Visual/audio observation classes require attributable human observation provenance for the declared target/context | `FROZEN_SCIENTIFIC_CORE` |
| Synthetic/generated provenance is retained and cannot silently become real/archive/production evidence | `FROZEN_SCIENTIFIC_CORE` |
| Protocol, metric code, statistics/analysis code, run manifest, and expected-result schema roles are frozen before scored execution/outcome visibility | `FROZEN_SCIENTIFIC_CORE` |
| Result-bearing post-outcome analysis changes require a new identity and later-analysis status for already visible data | `FROZEN_SCIENTIFIC_CORE` |
| A formal new preregistration may establish a changed method as primary only for a new future run | `FROZEN_SCIENTIFIC_CORE` |
| Exact field names, digest algorithms, serialization, schema grammar, repositories, APIs/CLIs, and executable validators | `DEFERRED_INTERFACE_BINDING` |
| Actual resolution of a preregistered branch whose applicability depends on valid prior-Gate evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 41. Stage-05 adversarial check

**Could an analysis script change after outcomes and still be labeled the preregistered primary analysis?** No. A result-bearing change creates a new identity and is post-outcome for already visible data. Only a new prospectively frozen preregistration/run can make the changed method primary for new future scored outcomes.

**Could `NOT_OBSERVED` be converted into negative evidence?** No. It records non-availability/non-collection of the required observation. A prospective metric may account for a no-result disposition, but the state itself does not prove absence.

**Could a synthetic/generated observation be promoted to `VISUALLY_OBSERVED` or `AUDIO_OBSERVED` without human provenance?** No. Those classes require attributable human observation of the declared target. Even when a human observes a synthetic artifact, the target remains synthetic and cannot be relabeled as real/archive evidence.

The Stage-05 audit also rejects ID reuse, historical-lineage rewrite, hidden exclusions, denominator drift, outcome-selected primary metrics/analyses, mutable freeze references, evidence-class upgrades, synthetic-to-real upgrades, and cross-Gate overrides without provenance. Detailed adversarial cases are frozen in `CROSS_GATE_FALSIFICATION_MATRIX.md`.

No Chapter-1 function/class/API/CLI/product schema, concrete digest algorithm, statistical library, model/provider, runtime, or future 2B implementation surface is frozen by this stage.

## 42. Stage-05 boundary

Stage 05 freezes the evidence taxonomy enforcement, pre-scored freeze-bundle roles, post-outcome analysis-versioning rules, and common falsification contract above.

It does **not** execute Stage 06, Chapter-2A convergence, Chapter 2B executable binding, provider/model calls or downloads, protected/archive-media access, scored empirical execution, production render/export, or Gate promotion.

The next safe action is to wait for the owner to send the Stage-06 launcher.

## 43. Stage-06 final reconciliation

Stage 06 reconciles the Root-T artifacts into one terminal Chapter-2A common-methods contract. Earlier Stage-01 through Stage-05 boundary/next-action statements remain historical intra-root markers; this section is the terminal Root-T authority for the current branch.

### 43.1 Reconciled common defaults

The reconciled common defaults are:

- P/Q/R/S retain ownership of Gate-specific scientific questions, populations, treatments/arms, primary estimands, primary/confirmatory outcomes, denominators, and scientifically necessary Gate-specific rules. Root T governs common evidence/analysis discipline only.
- Experiment, protocol-version, run, attempt, artifact, analysis, reviewer/observation, software-candidate, and harness identities remain typed and immutable once issued; retries do not erase failed/aborted history.
- Load-bearing scientific protocol, metric/statistics analysis identity, run manifest, expected-result contract, population/denominator rules, and other result-bearing analysis choices are frozen before scored outcome visibility.
- Missing, failed, invalid, unavailable, not-assessed, and excluded units remain explicit. No hidden exclusion, survivor-only denominator shrinkage, or outcome-selected exclusion is permitted.
- Inferential claims report the Gate-owned effect estimate and defensible uncertainty when supported. The common interval default is two-sided 95% unless a prospectively frozen scientifically justified alternative applies.
- Inference/resampling follows the independent sampling/assignment unit and preserves relevant dependence. Retry attempts are not independent scientific replicates merely because they are separate invocations.
- Multiple claims that can independently enable the same positive conclusion default to strong familywise control; Holm is the default adjusted-p procedure only when no more appropriate preregistered simultaneous method applies. Descriptive/exploratory outputs remain non-confirmatory.
- Assertion-level evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` remains an availability/state marker and is not negative evidence.
- Result-bearing post-outcome metric/statistics/analysis changes receive a new immutable identity and explicit later secondary (including sensitivity/corrective) or exploratory status for already visible data; they cannot retain the original preregistered-primary identity.
- Exact product/API/schema/library/digest/serialization bindings remain `DEFERRED_INTERFACE_BINDING`; any branch whose applicability depends on valid prior-Gate empirical evidence remains `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`.

### 43.2 Chapter-2A convergence conflict categories

The convergence coordinator can classify every Root-T/common-method conflict into one or more of the following categories:

- **`T-C01-PRIMARY-SCIENCE`** — Gate-specific scientific question, population, treatment/arm, primary estimand, primary/confirmatory outcome, denominator, or decision rule conflicts with a Root-T common default. **State:** `FROZEN_SCIENTIFIC_CORE`. **Handling:** Preserve Gate ownership; record a versioned scientific override/conflict for convergence. Root T does not rewrite the Gate artifact.
- **`T-C02-IDENTITY-LINEAGE-FREEZE`** — Identity boundaries, run/attempt lineage, immutable references, freeze timing, or protocol/run version consequences conflict. **State:** `FROZEN_SCIENTIFIC_CORE`. **Handling:** Preserve immutable history and both authorities; reconcile without ID reuse or historical rewrite.
- **`T-C03-MISSINGNESS-EXCLUSION-DENOMINATOR`** — Missing/failure/invalid/unavailable/not-assessed/excluded treatment or denominator semantics differ. **State:** `FROZEN_SCIENTIFIC_CORE`. **Handling:** Keep dispositions and exclusion timing visible; Gate-specific estimand semantics may override only with prospective/versioned provenance.
- **`T-C04-STATISTICAL-INFERENCE`** — Effect scale, inferential unit, dependence, pairing/blocking, uncertainty, resampling, multiplicity, or practical decision threshold differs. **State:** `FROZEN_SCIENTIFIC_CORE`. **Handling:** Use the Gate-specific scientifically justified method through the override record; pseudo-replication and outcome-selected rules remain prohibited.
- **`T-C05-EVIDENCE-PROVENANCE`** — Evidence class, source/target provenance, human-observation provenance, synthetic/real status, or temporal-evidence interpretation conflicts. **State:** `FROZEN_SCIENTIFIC_CORE`. **Handling:** Never strengthen evidence silently; preserve the canonical five classes and NOT_OBSERVED as a state marker.
- **`T-C06-ANALYSIS-VERSIONING`** — Metric/statistics/analysis identity, expected-result schema, or post-outcome result-bearing change conflicts. **State:** `FROZEN_SCIENTIFIC_CORE`. **Handling:** Preserve the original freeze; result-bearing post-outcome changes get new immutable identity and later secondary/exploratory status for visible data.
- **`T-C07-INTERFACE-BINDING`** — Conflict is only about field names, ID grammar, digest/canonicalization, serialization, repository layout, executable schema, library, API/CLI, or accepted Chapter-1 binding. **State:** `DEFERRED_INTERFACE_BINDING`. **Handling:** Do not convert implementation accommodation into scientific disagreement; defer to Chapter 2B binding.
- **`T-C08-PRIOR-GATE-CONDITIONAL`** — Applicability depends on valid empirical evidence from a prior Gate. **State:** `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`. **Handling:** Remain unresolved until the preregistered prerequisite evidence exists; resolution instantiates the frozen branch rather than rewriting it.

An empty Root-T conflict list is **not** evidence that P/Q/R/S have no conflicts. Root T does not own those sibling artifacts. Gate-specific conflicts are `NOT_OBSERVED` by Root T until convergence compares the terminal sibling handoffs against this contract.

### 43.3 Provenance-preserving override/conflict procedure

A Gate-specific departure from a common default is valid only when the convergence record preserves both sides rather than rewriting either history. At minimum it must retain:

1. an immutable conflict identifier and the category/categories above;
2. the Root-T common default by artifact/version and section or equivalent immutable reference;
3. the Gate/root, governing Gate protocol/analysis identity, and immutable Gate artifact/handoff reference;
4. the Gate-specific replacement rule and scientific reason;
5. the affected estimand, population/denominator, missingness/exclusion, inference/multiplicity, evidence/provenance, identity/freeze, or analysis-versioning surface;
6. timing relative to outcome visibility;
7. protocol/run/analysis/schema version consequence;
8. exactly one allowed Chapter-2A decision state for each material decision;
9. any prior-Gate evidence dependency and its immutable evidence reference when it exists;
10. the convergence resolution source/authority, recorded append-only.

Convergence may accept a common default, accept a Gate-specific override within that Gate's scientific scope, split scopes, defer an interface-only binding, retain an evidence-conditioned branch, or leave a conflict unresolved. Whatever the resolution, the losing/previous rule and its provenance remain reconstructable. Root T never implements an override by editing P/Q/R/S files.

### 43.4 JSON/Markdown consistency

`EXPERIMENT_ID_AND_LINEAGE_CONTRACT.json` retains `stage=02` / `stage_slug=identity-lineage` as the artifact's origin-stage metadata and now declares that it is reconciled through Stage 06. That origin marker must not be misread as saying the terminal JSON is stale. The Markdown contracts carry Stage-06 terminal status explicitly.

### 43.5 No empirical activity

Stage 06 claims no empirical outcome and performs no scored execution. Provider activity, model download, protected/archive-media activity, and production render/export are all `NONE`. No evidence class is upgraded by this reconciliation.

## 44. Root-T terminal boundary

Root T Chapter 2A is terminal at Stage 06 on this branch. This stage does not execute Chapter-2A convergence, Chapter 2B executable binding, provider/model calls or downloads, protected/archive-media access, scored empirical execution, production render/export, Gate promotion, sibling-root mutation, or canonical-main mutation.

The next safe action is `OWNER_COORDINATOR_REVIEW_ROOT_T_TERMINAL; DO_NOT_RUN_CONVERGENCE`.
