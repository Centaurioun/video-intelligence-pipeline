# Gate 3 Editorial / QC Validation Protocol — Stage 03 Temporal / Technical QC Core

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-s`  
**Chapter:** `2A_NOW_CHATGPT`  
**Stage:** `03-temporal-technical-qc`  
**Status:** Stage-01 frame and Stage-02 editorial/reviewer core retained; Stage-03 source-native temporal and technical-QC core frozen. Stage 04 and later Root-S stages remain unexecuted.  
**Chapter-1 interface dependency:** `NONE_FOR_FROZEN_CORE`

## 1. Authority and scope

This protocol frames Gate 3 as a future real-media editorial and technical validation problem. It is a Chapter-2A documentation artifact only. It does not itself create empirical evidence, authorize protected/archive-media access, authorize provider/model activity, authorize model downloads, authorize scored execution, authorize production render/export, promote a Gate, or mutate canonical `main`.

The frozen scientific frame is interface-independent. Current Gate-3 classes, functions, schema field names, CLI names, or other implementation symbols are non-binding orientation and are not scientific truth. Exact software bindings belong to Chapter 2B after the final Chapter-1 software candidate is immutable and accepted.

Canonical assertion-level evidence classes remain exactly:

- `MEASURED`
- `MATCHED`
- `VISUALLY_OBSERVED`
- `AUDIO_OBSERVED`
- `EDITORIAL_INFERENCE`

`NOT_OBSERVED` is an availability/state marker, not an evidence class. Evidence strength must not be silently upgraded.

## 2. Gate-3 validation question

The Gate-3 validation question is:

> **Do eligible candidates, attributable human decisions/edit plans, and resulting renders survive attributable editorial and technical validation under the frozen evidence and temporal rules?**

This is deliberately not the abstract question “does the software work?”. A software path can execute while an editorial decision, source attribution, temporal mapping, render, or review outcome remains invalid, unacceptable, ambiguous, or unobserved.

Likewise, a technically valid source-native interval or render does not itself establish editorial usefulness. Editorial acceptance remains a separate human decision.

## 3. Eligibility boundary

Gate-3 validation may only evaluate an item whose prerequisites are eligible under the governing prior-gate evidence and policy at the time of future execution. Stage 01 does not assert that any current candidate, plan, or render is eligible.

At minimum, future validation must preserve the chain:

`eligible candidate`
→ `deterministic source-native refinement where exact timing is required`
→ `attributable human editorial decision`
→ `versioned edit plan`
→ `render/export under separate authority`
→ `technical QC + editorial QC`

Where exact temporal boundaries matter, semantic/model/provider timestamps remain candidate evidence only. They cannot become exact cut boundaries by relabeling, rounding, or nominal-FPS arithmetic.

Generated or synthetic fixtures may support later protocol rehearsal and software verification, but they cannot be counted as real editorial validation, real visual observation, real audio observation, or production-readiness evidence.

## 4. Decision-state table

Every material Root-S decision is assigned exactly one Chapter-2A decision state.

| Material decision | Decision state | Stage-01 effect |
| --- | --- | --- |
| Gate 3 asks whether eligible candidates/plans/renders survive attributable editorial and technical validation | `FROZEN_SCIENTIFIC_CORE` | This is the governing validation question. |
| Human editorial decision is distinct from deterministic refinement and technical execution | `FROZEN_SCIENTIFIC_CORE` | No technical success may self-authorize editorial acceptance. |
| Exact temporal validation uses source-native PTS/timebase/frame evidence; semantic timestamps are non-binding | `FROZEN_SCIENTIFIC_CORE` | Semantic-to-exact upgrades are prohibited. |
| Source attribution and source/render lineage must remain inspectable | `FROZEN_SCIENTIFIC_CORE` | Validation without attributable inputs/outputs cannot pass. |
| Real visual/audio claims require future observation and cannot be manufactured from design or synthetic work | `FROZEN_SCIENTIFIC_CORE` | Current real visual/audio state is `NOT_OBSERVED`. |
| Candidate eligibility and any production-readiness conclusion depend on valid prior-gate/policy evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Stage 01 makes no eligibility or readiness claim. |
| Exact final Chapter-1 API/CLI/schema/class/function bindings | `DEFERRED_INTERFACE_BINDING` | Bind only in Chapter 2B against the accepted immutable software candidate. |
| Detailed editorial usefulness rubric and source-attribution review fields | `DEFERRED_INTERFACE_BINDING` | Root-S Stage 02 will define protocol details without binding current code symbols. |
| Detailed temporal-boundary and technical render/QC rules | `DEFERRED_INTERFACE_BINDING` | Root-S Stage 03 will define them. |
| Detailed visual/audio review, inter-rater analysis, and blinding rules | `DEFERRED_INTERFACE_BINDING` | Root-S Stage 04 will define them. |
| Detailed falsification thresholds and rubric/evidence closure rules | `DEFERRED_INTERFACE_BINDING` | Root-S Stage 05 will define them. |

## 5. Editorial usefulness

Editorial usefulness is a human judgment about whether an eligible candidate, decision, plan, or rendered result is suitable for the declared editorial purpose. Such judgments are `EDITORIAL_INFERENCE`, even when they are supported by measured technical evidence.

Stage 01 freezes only these boundaries:

- editorial usefulness is evaluated against a declared purpose, not generic aesthetic preference;
- reviewer judgment must remain attributable to a reviewer/review event and the exact reviewed artifact version;
- technical correctness does not imply editorial usefulness;
- reviewer acceptance does not upgrade the evidence class of underlying factual or technical claims.

The detailed rubric, scales, decision prompts, and acceptance rule are left to later Root-S stages.

## 6. Source attribution

Future Gate-3 validation must be able to trace each reviewed candidate, decision, plan, and render back to the intended source revision/stream and the relevant mapping/provenance evidence.

Stage 01 freezes the requirement that:

- source identity and revision are explicit;
- render/timeline/proxy coordinates cannot substitute for source-native coordinates without retained mapping evidence;
- source/render aliasing or revision mismatch blocks a positive validation disposition;
- review must target exact artifact versions rather than mutable filenames or UI labels.

Exact schema fields and software bindings are deferred to Chapter 2B.

## 7. Human decision review

Deterministic refinement provides technical bounds; it does not make the editorial choice.

Future human-decision review must therefore establish that:

- a human editorial authority made or reviewed the decision for the declared use;
- the decision refers to eligible attributable source material and the correct artifact revision;
- the decision is separate from technical execution status;
- disagreement, ambiguity, or revision is preserved rather than overwritten by a later favorable result.

Stage 01 does not freeze reviewer counts, rating scales, adjudication thresholds, or form fields.

## 8. Temporal boundary QC

Exact temporal boundary QC is governed by source-native evidence.

Future checks must use source-native PTS/timebase/frame mapping appropriate to the source and stream. For VFR media, `seconds × nominal FPS` is never a valid derivation of frame identity. Semantic/model/provider timestamps, technical windows, matched offsets, proxy times, timeline times, and rendered-output times remain distinct coordinate domains and require explicit validated mappings before they can support exact source-boundary claims.

A measured source boundary establishes coordinates, not semantic correctness or editorial approval.

Detailed endpoint, discontinuity, rounding, tolerance, frame-map, and source/render round-trip rules are deferred to Stage 03.

## 9. Technical render / QC

Technical render/QC and editorial review are separate validation dimensions.

Future technical QC must be attributable to the exact edit-plan and render versions and must be capable of detecting, as applicable:

- missing or wrong source attribution;
- broken source-to-timeline or timeline-to-render mapping;
- invalid or unverifiable temporal boundaries;
- render corruption, truncation, discontinuity, or unexpected transform;
- stream/container properties that violate the declared deliverable contract;
- provenance or policy breaks.

A render completing successfully is not, by itself, QC success. Detailed technical checks and acceptance thresholds are deferred to Stage 03.

## 10. Visual and audio observation

`VISUALLY_OBSERVED` and `AUDIO_OBSERVED` in this program are future human-observation evidence for the real editorial/QC validation activity.

**Current state:**

- real protected/archive-media visual observation for this Chapter-2A Root-S protocol: `NOT_OBSERVED`;
- real protected/archive-media audio observation for this Chapter-2A Root-S protocol: `NOT_OBSERVED`.

No real-media observation is claimed by this document.

A generated/synthetic fixture can validate protocol mechanics or software behavior later, but it cannot be relabeled as `VISUALLY_OBSERVED` or `AUDIO_OBSERVED` evidence for the protected/real-media validation population. Human visual/audio review must identify the reviewed artifact/revision and coverage.

Detailed observation forms, coverage rules, replay rules, and acceptable evidence packaging are deferred to Stage 04.

## 11. Reviewer protocol

Future reviewers must operate under an attributable review protocol that records who/what role reviewed which immutable artifact version, for which declared question, and with what result.

The protocol must preserve:

- reviewer identity or approved pseudonymous reviewer reference;
- review target identity/version;
- declared review purpose;
- applicable evidence available to the reviewer;
- result plus uncertainty/ambiguity where allowed;
- disagreement rather than forced harmonization.

Reviewer qualification criteria, reviewer count, assignment, repetition, adjudication, and exact review form are deferred to Stage 02 and Stage 04.

## 12. Inter-rater analysis

When more than one reviewer assesses the same declared construct, reviewer agreement/disagreement must be analyzed rather than hidden.

Stage 01 freezes only that:

- the analysis population and review unit must be explicit;
- missing reviews and abstentions/ambiguity cannot silently disappear from denominators;
- disagreement must remain inspectable;
- no agreement statistic can upgrade the evidence class of the underlying observation or editorial inference.

The exact agreement statistic, uncertainty method, weighting, adjudication policy, and minimum reviewer count are deferred to Stage 04 and the cross-gate statistical contract.

## 13. Blinding

Blinding is a bias-control tool where applicable, not an absolute requirement that overrides traceability or reviewer safety.

Future protocol design should blind reviewers to nonessential treatment/provider/system identity when that information could bias the target judgment, while retaining the hidden linkage required for later provenance and analysis.

The exact blinding unit, exceptions, unblinding rule, and audit trail are deferred to Stage 04.

## 14. Unacceptable artifacts

An artifact is unacceptable for a positive Gate-3 validation disposition when a load-bearing defect prevents attributable editorial or technical validation. Stage-01 defect families include:

- missing or conflicting source attribution;
- unresolved source revision or stream identity;
- semantic/model time substituted for exact source timing;
- invalid source-native mapping or VFR frame inference from nominal FPS;
- render/source aliasing or untraceable transform;
- technical corruption or incomplete output;
- visual/audio defect that fails the later human review rubric;
- unresolved reviewer ambiguity/disagreement where the later rule requires resolution;
- missing required provenance, policy, or review evidence;
- synthetic/generated evidence presented as real editorial validation.

Detailed severity levels and pass/revise thresholds are deferred to later stages.

## 15. Production-readiness evidence

Production readiness is not observed or granted by Stage 01.

A future production-readiness evidence package would require, at minimum, all applicable frozen scientific requirements to be satisfied on an authorized validation population with attributable:

- eligible inputs;
- source-native temporal evidence where exact timing matters;
- human editorial decisions;
- edit-plan identity;
- render identity;
- technical QC;
- human visual/audio/editorial review;
- disagreement/adjudication records where required;
- provenance/policy evidence;
- unresolved-defect accounting.

Even a future positive Gate-3 validation result does not itself authorize production deployment, export, or Gate promotion; those remain separate owner decisions.

This readiness conclusion is `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` and future authorized validation evidence.

## 16. Deferred bindings

The frozen scientific core intentionally does **not** bind to current Chapter-1 implementation names.

Deferred to Chapter 2B:

- exact API/CLI entrypoints;
- exact schema/class/function names;
- exact final decision/edit-plan/render/QC field names;
- exact runner/validator code;
- exact review-form serialization;
- exact artifact paths and executable manifests tied to the final software candidate.

Deferred within later Root-S 2A stages:

- Stage 02: editorial usefulness, source attribution, human-decision review, reviewer protocol;
- Stage 03: temporal-boundary QC, technical render/QC, source-native PTS rules;
- Stage 04: visual/audio observation, inter-rater analysis, blinding;
- Stage 05: adversarial falsification, detailed rubric closure, evidence-discipline checks;
- Stage 06: final Root-S reconciliation and handoff.

No later stage is executed by this Stage-01 artifact.

## 17. Outcome-state frame

Stage 01 freezes the **semantics** of the validation disposition, not its final machine-readable field/enum binding.

For an individual future validation target:

- **not yet observed/run:** required real validation evidence is unavailable; represent absence honestly and do not infer a result;
- **`BLOCKED`:** a prerequisite such as attribution, eligibility, policy, mapping, or required evidence prevents valid completion;
- **`REVISE`:** attributable validation found a defect that requires a new decision/plan/render/review version before a positive disposition;
- **`PASS`:** all applicable frozen validation criteria for the declared target were satisfied with the required attributable evidence.

`PASS` is scoped to the declared validation target and protocol. It is not Gate promotion, production authorization, or evidence that unrelated archive populations are valid.

Exact lifecycle/status serialization and any additional nonterminal states are deferred to the later protocol/binding stages.

## 18. Stage-01 adversarial check

This Stage-01 frame is acceptable only if all of the following remain true:

1. It claims no real protected/archive media was visually or audibly observed.
2. Synthetic/generated fixtures cannot be mistaken for real editorial validation.
3. No current Gate-3 class, function, schema, CLI, or implementation symbol is frozen as scientific truth.
4. Semantic/model/provider timestamps are never upgraded into exact source boundaries.
5. VFR frame identity is never inferred as seconds multiplied by nominal FPS.
6. Source attribution, human editorial decision, technical QC, and editorial QC remain distinct.
7. Production readiness, protected-media activity, provider/model activity, scored execution, Gate promotion, and canonical-main mutation remain unauthorized and unclaimed.

## 19. Stage-01 nonclaims

As of this Stage-01 protocol frame:

- real Gate-3 editorial validation: `NOT_OBSERVED`;
- real visual observation: `NOT_OBSERVED`;
- real audio observation: `NOT_OBSERVED`;
- production-readiness evidence: `NOT_OBSERVED`;
- protected-media activity: none;
- provider/model activity: none;
- model download: none;
- scored execution: none;
- production render/export: none;
- Gate promotion: none.

The Stage-01 frame above remains governing background. Stage 02 freezes the additional rules below; Stage 03 and later remain unexecuted.


## 20. Stage-02 editorial usefulness dimensions

Editorial usefulness is a human judgment against a declared editorial purpose and is always `EDITORIAL_INFERENCE`. Measurements, matches, visual observations, and audio observations may support that judgment but do not change its evidence class.

Stage 02 freezes six implementation-neutral dimensions:

1. **purpose fit** — whether the reviewed target serves the declared editorial intent;
2. **content relevance** — whether the included moment/content is materially relevant to that intent;
3. **boundary suitability** — whether start/end choices are editorially usable, without treating reviewer opinion as exact temporal measurement;
4. **continuity/coherence** — whether the selected or assembled material reads as a coherent editorial unit for the declared use;
5. **artifact acceptability** — whether known visible/audible/editorial defects available to the reviewer make the target unsuitable; detailed visual/audio observation evidence remains deferred;
6. **revision burden** — whether the target is usable as-is, usable only after bounded revision, or unsuitable enough to require rejection/new work.

For every applicable dimension the permitted review responses are:

- `ACCEPTABLE`
- `MODIFICATION_NEEDED`
- `UNACCEPTABLE`
- `UNCERTAIN`
- `NOT_APPLICABLE`
- `ABSTAIN`

These are reviewer-response semantics, not assertion-level evidence classes and not final implementation enum names.

`UNCERTAIN` means a qualified, permitted reviewer cannot make a defensible directional judgment from the available evidence. `ABSTAIN` means the reviewer declines to judge because qualification, independence, access, conflict/familiarity, or another declared reason prevents a valid judgment. Neither state may be silently recoded as favorable, unfavorable, or ordinary missingness.

## 21. Editorial outcome semantics without implementation lock-in

The scientific core freezes semantic families only:

- an **ACCEPT-like** outcome means the target is editorially usable for the declared purpose without a required new target revision;
- a **MODIFY-like** outcome means the target may remain viable but requires a new attributable decision/plan/render/review revision before positive validation;
- a **REJECT-like** outcome means the reviewed target is not suitable for the declared purpose as reviewed;
- a **BLOCKED/UNCERTAIN-like** outcome means a defensible editorial disposition cannot be made from the available attributable package.

Exact lifecycle/status serialization and final field/enum vocabulary are `DEFERRED_INTERFACE_BINDING`. Any later binding must preserve uncertainty, abstention, revision lineage, and the distinction between editorial judgment and technical evidence.

## 22. Reviewer-package attribution

A reviewer package must identify exactly what is being reviewed and must permit reconstruction of lineage without relying on mutable filenames, UI labels, treatment names, or provider/model identity.

### 22.1 Source attribution

Required concepts are:

- immutable source-content identity or equivalent canonical reference;
- source revision/version identity;
- source stream identity when relevant;
- source-native coordinate-domain declaration;
- provenance sufficient to distinguish source material from proxy, timeline, render, or other derivative coordinates;
- mapping/provenance reference whenever non-source coordinates are used.

Missing, conflicting, or unresolved source/revision/stream attribution blocks a positive validation disposition.

### 22.2 Candidate attribution

A reviewed candidate must carry:

- immutable candidate identity/version;
- originating source identity/revision;
- candidate coordinate domain;
- provenance of refinement or mapping used to present the candidate;
- eligibility reference/state when available from governing prior-gate evidence.

Semantic/model/provider timestamps may remain candidate provenance, but cannot be relabeled as exact source boundaries.

### 22.3 Human-decision attribution

A reviewed human decision must carry:

- immutable decision identity/version;
- source/candidate/revision to which the decision refers;
- declared editorial purpose;
- human decision-authority identity or approved pseudonymous reference;
- version ordering sufficient to distinguish superseded decisions;
- relation to any prior decision it modifies or supersedes.

Later favorable revisions do not erase earlier disagreement or defects.

### 22.4 Edit-plan attribution

A reviewed plan must carry:

- immutable plan identity/version;
- originating decision identity/version;
- source identities/revisions used by the plan;
- source-native temporal or mapping references where exact timing matters;
- transform/edit lineage sufficient to connect source decisions to planned output.

### 22.5 Render attribution

A reviewed render must carry:

- immutable render identity/version;
- originating plan identity/version;
- source/revision lineage reference;
- render/export configuration or manifest reference sufficient to distinguish revisions;
- QC/review-package linkage;
- mapping references needed to relate render/timeline coordinates to source coordinates when relevant.

A candidate or render that cannot be attributed through these concepts cannot be reviewed as though provenance were valid.

## 23. Reviewer identity, version, provenance, and independence

Every review event must preserve:

- immutable review-event identity;
- reviewer identity or approved pseudonymous reviewer reference;
- reviewer role/qualification category relevant to the construct;
- reviewer protocol/rubric version;
- exact review-target identity/version;
- declared editorial purpose/question;
- package/evidence version reviewed;
- review time/order sufficient to distinguish repeated reviews;
- declared conflict/familiarity state;
- response for every applicable rubric category;
- uncertainty or abstention reason where used.

Pseudonymization may protect reviewer identity in analysis or reviewer-facing materials, but governance must retain an auditable linkage under approved policy when attribution is required.

A reviewer must declare material familiarity including whether they created the target, selected/configured the treatment producing it, knew the treatment/provider/model identity, previously reviewed the same target revision, or had other material involvement likely to affect independence.

Familiarity is not automatically disqualifying because some editorial judgments intentionally require domain or production familiarity. However, a review designated independent or blinded cannot be represented as such when material authorship/familiarity or treatment knowledge was undisclosed.

## 24. Reviewer abstention and uncertainty

Reviewers must not guess to satisfy form completeness.

Use `ABSTAIN` when the reviewer lacks required qualification, independence, sensory access, policy clearance, or sufficient contextual authority to judge. Use `UNCERTAIN` when the reviewer is qualified and permitted but the presented evidence does not support a defensible directional judgment.

Both states remain explicit in the review record and later denominator/inter-rater handling. Neither can be silently dropped or harmonized into a favorable result.

## 25. Blinding principles

Blinding is a bias-control tool, not a reason to erase attribution or safety information.

When scientifically and technically feasible, reviewer-facing packages should hide nonessential:

- provider/model/system identity;
- arm or treatment labels;
- implementation branch/class/function names;
- prior benchmark scores/rankings;
- cost, latency, or resource results unrelated to the editorial question;
- engineer/operator identity.

Neutral randomized labels may be used while the governance layer retains the hidden linkage.

The review process must not blind away information required to establish that the intended attributable target is being reviewed. Depending on review type, the package must preserve or expose enough of:

- declared editorial purpose;
- target revision/version;
- source/revision/stream attribution needed to prevent wrong-source review;
- coordinate-domain/mapping status when relevant;
- policy/safety restrictions;
- artifact type and current revision.

Unblinding is permitted only for safety, attribution validation, protocol-defined adjudication, or investigation of a suspected package defect. Record what was revealed, why, when, and whether the review remains eligible for the blinded analysis population.

Detailed blinding unit, assignment/randomization implementation, and inter-rater analysis remain deferred to Stage 04/Chapter 2B as assigned.

## 26. Human-decision review

Deterministic refinement provides technical bounds; it does not make the editorial choice. A valid human-decision review must establish that:

- the decision is attributable to an eligible source/candidate revision;
- the reviewer judges the declared editorial purpose rather than execution success;
- decision and target revisions are explicit;
- technical evidence and `EDITORIAL_INFERENCE` remain distinguishable;
- disagreement, uncertainty, abstention, and revision are preserved rather than overwritten;
- a MODIFY-like outcome requires a new attributable revision before a later positive validation result.

A favorable editorial judgment cannot compensate for missing source attribution, ineligible inputs, or invalid temporal mapping.

## 27. Initial review-rubric projection

`GATE3_REVIEW_RUBRIC.json` is the Stage-02 machine-readable scientific projection. It is not a Chapter-1 product schema and does not freeze final implementation symbols.

It records:

- usefulness categories;
- allowed responses and response semantics;
- source/candidate/decision/plan/render provenance concepts;
- reviewer provenance/familiarity concepts;
- blinding constraints;
- overall outcome semantics;
- evidence-class prohibitions.

A future Chapter-2B adapter may rename or reshape implementation fields only if these semantics are preserved losslessly.

## 28. Stage-02 decision-state closure

| Material decision | Decision state |
| --- | --- |
| Usefulness dimensions and allowed judgment states | `FROZEN_SCIENTIFIC_CORE` |
| Editorial judgments remain `EDITORIAL_INFERENCE` | `FROZEN_SCIENTIFIC_CORE` |
| Attribution concepts for source/candidate/decision/plan/render | `FROZEN_SCIENTIFIC_CORE` |
| Reviewer identity/version/provenance, familiarity declaration, abstention/uncertainty semantics | `FROZEN_SCIENTIFIC_CORE` |
| Model/provider identity blinding when nonessential, with audit linkage retained | `FROZEN_SCIENTIFIC_CORE` |
| Final Chapter-1 schema/API/enum/serialization bindings | `DEFERRED_INTERFACE_BINDING` |
| Candidate eligibility and any future production-readiness conclusion | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |
| Stage-03 temporal/render specifics, Stage-04 observation/inter-rater mechanics, Stage-05 detailed falsification thresholds | `DEFERRED_INTERFACE_BINDING` |

## 29. Stage-02 adversarial check

1. Reviewer knowledge of model/provider identity can bias editorial judgment; therefore it is hidden when nonessential, while hidden linkage remains auditable.
2. An unattributed candidate/render cannot be reviewed as if provenance were valid; attribution defects block a positive disposition.
3. Editorial usefulness is `EDITORIAL_INFERENCE`; it cannot be mislabeled as `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, or `MEASURED`.
4. No protected/archive media was visually or audibly observed in this stage.
5. No semantic/model/provider timestamp was upgraded into an exact source boundary.
6. No VFR frame identity was derived as seconds multiplied by nominal FPS.
7. No current Chapter-1 API/schema/class/function symbol was frozen as scientific truth.
8. No provider/model activity, download, scored execution, production render/export, Gate promotion, or canonical-main mutation is authorized or claimed.
9. No unresolved placeholder markers remain in the frozen Stage-02 core.

## 30. Stage-02 nonclaims and stop boundary

As of Stage 02:

- real Gate-3 editorial validation: `NOT_OBSERVED`;
- real visual observation: `NOT_OBSERVED`;
- real audio observation: `NOT_OBSERVED`;
- production-readiness evidence: `NOT_OBSERVED`;
- provider/model activity: none;
- model download: none;
- protected-media activity: none;
- scored execution: none;
- production render/export: none;
- Gate promotion: none.

At Stage-02 closeout, Stage 03 and later were not executed. The Stage-03 sections below now supersede that historical stop boundary; Stage 04 and later remain unexecuted.


## 31. Stage-03 temporal authority

Stage 03 freezes the implementation-neutral temporal and technical-QC rules for future authorized Gate-3 validation. It does not execute media, render output, inspect protected/archive bytes, or bind current software APIs.

An **exact source-boundary claim** is valid only when it is attributable to all of the following concepts:

- immutable source-content identity and source revision/version;
- the exact source stream identity to which the boundary belongs;
- presentation timestamp value(s) obtained from the source stream rather than inferred from semantic/provider time;
- that stream's source-native rational timebase;
- explicit endpoint/inclusion semantics sufficient to distinguish which presented unit begins or ends the interval;
- deterministic mapping/provenance whenever a proxy, timeline, render, or other non-source coordinate is involved.

A seconds value may be derived from source PTS and timebase for display or comparison, but it is not a substitute coordinate authority. In particular, **frame identity must never be derived as seconds × nominal FPS**, including after rounding.

If a source stream lacks usable presentation timestamps, presents ambiguous/non-unique boundary evidence, contains an unresolved discontinuity, or cannot be deterministically mapped to the requested boundary, the exact-boundary claim is blocked rather than guessed.

## 32. Presentation PTS, frame identity, and decode-order separation

Presentation timing and decode transport are distinct domains.

For exact temporal QC:

- presentation PTS is authoritative for when a presentation unit belongs on the presentation timeline;
- a frame/sample identity may support the claim only when it is obtained from actual source-native enumeration/inspection and remains tied to its measured presentation PTS/timebase;
- DTS, decode-order position, packet order, demux order, or a decoder's internal sequence number must not be silently treated as presentation PTS;
- a packet timestamp is acceptable only when the recorded field is explicitly the presentation timestamp for the relevant stream/unit and its interpretation is preserved;
- codec reordering, including B-frame-like decode/presentation reordering, must not be flattened into a decode-order equals presentation-order assumption.

Where presentation identity remains ambiguous after deterministic inspection, the state is unresolved/blocked; no nominal-rate arithmetic may repair the missing evidence.

## 33. Source-versus-render identity and provenance

Technical QC must establish what source material the render is claimed to contain before judging whether the render is technically faithful.

The frozen provenance chain is conceptually:

`source content/revision + source stream`
→ `source-native boundary evidence`
→ `attributable human decision`
→ `versioned edit plan`
→ `render identity/version`
→ `render stream(s)`
→ `technical QC evidence`.

Future QC therefore requires, as applicable:

- immutable source identity and revision;
- selected source stream identity;
- immutable decision and edit-plan revision;
- immutable render identity/version;
- render stream identity;
- source-to-plan-to-render lineage or mapping reference;
- measurement record identifying the exact source/render artifact revision and stream inspected.

Mutable filenames, UI labels, export names, treatment labels, or receipt self-assertions are not sufficient provenance.

A wrong source revision, wrong source stream, wrong render revision, missing source-to-render mapping, or provenance mismatch blocks a positive technical disposition even if the output appears playable.

## 34. Duration and PTS-continuity concepts

Temporal continuity is evaluated from observed presentation timing, not from an assumed constant frame cadence.

Future technical QC must distinguish at least:

1. **source presentation sequence** — the ordered presentation PTS/timebase evidence for the selected source interval;
2. **planned mapping** — the declared relationship between selected source intervals and the intended output timeline;
3. **render presentation sequence** — the measured presentation PTS/timebase evidence for the produced render streams;
4. **expected discontinuities/transforms** — cuts, retimes, trims, transitions, resampling, or other explicitly attributable transformations allowed by the edit plan;
5. **unexplained discontinuities** — gaps, overlaps, repeated or missing presentation units, timing jumps, or drift not accounted for by source behavior or the declared plan.

Variable frame duration is not itself a defect. VFR material may have non-uniform PTS deltas. QC must compare actual presentation evidence and the declared mapping rather than force a constant nominal cadence.

Duration claims used for exact QC must be tied to measured presentation intervals and, where needed, presentation-unit/sample duration evidence. Container- or UI-reported aggregate seconds may support orientation but cannot replace the source-native boundary evidence.

For audio/video relationships, each stream retains its own identity and timebase. Any synchronization/drift conclusion must be derived from attributable measured timing/mapping evidence, not from nominal video FPS or an unlabeled wall-clock estimate.

## 35. Frozen technical-QC categories

Stage 03 freezes these implementation-neutral technical categories:

1. **provenance / identity integrity** — the inspected source, plan, render, and revisions are the intended attributable artifacts;
2. **stream identity integrity** — the intended video/audio/data stream(s), where applicable, are the ones selected, mapped, rendered, and inspected;
3. **boundary fidelity** — start/end boundaries are supported by source-native presentation PTS/timebase evidence and the declared mapping;
4. **temporal continuity / duration fidelity** — presentation sequence, duration, discontinuities, and transforms agree with source evidence and the declared plan;
5. **decode / render integrity** — applicable streams can be decoded/rendered through the inspected region without unexplained failure or corruption;
6. **content completeness** — no unexplained truncation, omission, duplication, or loss of required presented video frames/audio samples/segments is present;
7. **audio/video relationship where applicable** — stream presence and relative timing remain consistent with the declared source/plan/render mapping;
8. **declared deliverable conformance** — any future format/stream/property requirement is checked against the declared deliverable contract without turning a current implementation symbol into scientific truth.

Exact command lines, tool flags, implementation classes/functions, receipt APIs, numerical tolerances, and final machine field names remain Chapter-2B bindings.

## 36. Unacceptable technical artifact families

A future render/QC target is technically unacceptable for a positive disposition when a load-bearing defect includes, as applicable:

- output truncation or premature termination not declared by the plan;
- wrong source, wrong revision, wrong stream, or wrong mapped interval;
- missing required frames/presentation units;
- missing, truncated, duplicated, or unintended audio where audio is applicable;
- unexplained timing drift, PTS discontinuity, overlap, gap, duplication, reordering, or duration mismatch relative to the declared mapping;
- decode failure or render failure affecting the reviewed region/output;
- corruption or unreadable output that prevents valid inspection;
- source-to-render provenance mismatch or unresolvable lineage;
- exact-boundary evidence that depends on semantic/provider seconds, nominal-FPS arithmetic, DTS/decode order, or another non-authoritative coordinate substitution;
- a self-declared QC/pass/receipt flag presented in place of attributable measurement.

Whether a non-load-bearing defect is editorially acceptable remains a separate human judgment. Stage 03 does not freeze final severity thresholds or numerical tolerances.

## 37. Evidence-class rules for technical and human QC

The assertion-level evidence class is determined by how the claim was established, not by the section of the rubric in which it appears.

### 37.1 MEASURED

A technical claim is `MEASURED` only when it is supported by an inspection/measurement record bound to the exact immutable source/render artifact revision and relevant stream, with enough method/tool/configuration identity and observed values to make the claim auditable and reproducible.

Examples include attributable source/render PTS values, stream identities, measured presentation intervals, detected decode failures, measured duration relationships, or byte-/stream-bound property checks.

A receipt field, filename, operator statement, expected value copied from a plan, or self-declared `qc_pass=true`-like flag is metadata/claim state, not `MEASURED` evidence by itself.

### 37.2 VISUALLY_OBSERVED and AUDIO_OBSERVED

A claim that a human actually saw a visual defect is `VISUALLY_OBSERVED` only when the review event identifies the exact artifact/revision and applicable coverage. A claim that a human actually heard an audio defect is `AUDIO_OBSERVED` under the equivalent attributable conditions.

Technical measurements may direct a reviewer to a region, but they cannot be relabeled as human observation when no human observation occurred. Likewise, human observation does not become `MEASURED` merely because a timestamp was written next to it.

### 37.3 EDITORIAL_INFERENCE

Whether a technically measurable or human-observed condition is acceptable for the declared editorial purpose remains `EDITORIAL_INFERENCE`.

A technically conformant render can still be editorially unsuitable, and an editorially liked render cannot cure invalid temporal evidence, provenance, or a wrong-stream defect.

### 37.4 MATCHED

Where a future workflow establishes a correspondence through an approved matching operation rather than direct measurement, that correspondence remains `MATCHED`. A matched correspondence does not independently establish exact source-boundary PTS.

## 38. Byte-/artifact-bound evidence and self-certification prohibition

Positive technical QC requires evidence bound to the actual immutable artifact revision being judged.

The scientific core therefore requires future measurement packages to retain, conceptually:

- exact inspected artifact identity/revision;
- exact relevant stream identity;
- measurement/inspection method identity and configuration/version sufficient for audit;
- the observed values or failure facts supporting the claim;
- provenance linking source measurements, plan mapping, and render measurements where a cross-artifact claim is made.

A machine-readable receipt or verifier may summarize such evidence later, but its own `PASS`, `COMPLETE`, checksum-present, or equivalent self-declaration cannot substitute for the underlying artifact-bound evidence. Chapter 2B may bind concrete receipt/verifier schemas only if this distinction is preserved.

## 39. Stage-03 decision-state closure

| Material decision | Decision state |
| --- | --- |
| Exact boundaries require attributable source stream presentation PTS + source-native timebase + explicit endpoint semantics | `FROZEN_SCIENTIFIC_CORE` |
| Semantic/provider seconds and seconds × nominal FPS are non-binding and cannot establish exact frame identity | `FROZEN_SCIENTIFIC_CORE` |
| DTS/decode order/packet order cannot silently substitute for presentation PTS | `FROZEN_SCIENTIFIC_CORE` |
| Source/render/revision/stream identity and source-to-render lineage are prerequisites for positive technical QC | `FROZEN_SCIENTIFIC_CORE` |
| Technical-QC category families and evidence-class separation | `FROZEN_SCIENTIFIC_CORE` |
| Self-declared receipt/QC status cannot substitute for artifact-bound measurement | `FROZEN_SCIENTIFIC_CORE` |
| Exact implementation fields, APIs, verifier functions, command lines, tolerances, and final serialization | `DEFERRED_INTERFACE_BINDING` |
| Candidate eligibility and any production-readiness conclusion | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 40. Stage-03 adversarial check and stop boundary

Stage 03 is acceptable only if all of the following remain true:

1. Exact boundaries cannot be derived by **seconds × nominal FPS** or nominal-rate rounding.
2. A self-declared receipt/QC/pass flag cannot substitute for artifact-bound `MEASURED` evidence.
3. DTS, decode order, packet order, or an unlabeled packet timestamp cannot be silently treated as presentation PTS.
4. Semantic/model/provider timestamps remain non-binding candidate evidence only.
5. No protected/archive media was inspected, viewed, heard, decoded, rendered, or scored in this stage.
6. No real visual or audio observation was fabricated; both remain `NOT_OBSERVED` for the real validation population.
7. No current Chapter-1 API/schema/class/function/receipt/verifier symbol was frozen as scientific truth.
8. No final tool command line, numerical tolerance, or current verifier/receipt API was prescribed.
9. No provider/model activity, download, scored execution, production render/export, Gate promotion, or canonical-main mutation is authorized or claimed.
10. No unresolved placeholder marker remains in the Stage-03 frozen core.

As of Stage 03:

- real Gate-3 editorial validation: `NOT_OBSERVED`;
- real visual observation: `NOT_OBSERVED`;
- real audio observation: `NOT_OBSERVED`;
- real technical/render QC execution: `NOT_OBSERVED`;
- production-readiness evidence: `NOT_OBSERVED`;
- provider/model activity: none;
- model download: none;
- protected-media activity: none;
- scored execution: none;
- production render/export: none;
- Gate promotion: none.

Stage 04 and later are not executed here. The next safe action is to wait for the owner to send the Stage-04 launcher.
