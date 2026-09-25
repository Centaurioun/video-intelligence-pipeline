# Chapter 2A — Cross-Gate Preregistration and Evidence Contract

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-t` — Cross-Gate Statistics, Evidence, and Preregistration  
**Stage:** 02 — Experiment/run/attempt identity and immutable lineage  
**Status:** Stage-02 identity/lineage contract; statistical, missingness/exclusion, evidence-enforcement, and falsification details remain assigned to later Root-T stages  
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
