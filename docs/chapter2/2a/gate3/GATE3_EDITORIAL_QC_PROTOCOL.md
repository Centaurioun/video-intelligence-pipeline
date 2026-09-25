# Gate 3 Editorial / QC Validation Protocol — Stage 06 Final Reconciliation / Terminal Handoff

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-s`  
**Chapter:** `2A_NOW_CHATGPT`  
**Stage:** `06-final-reconciliation-handoff`  
**Status:** Stages 01–05 scientific cores retained and reconciled; Stage 06 publishes the terminal Root-S handoff for owner/coordinator 2A convergence review. Convergence and scored execution are not performed here.  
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
| Detailed falsification thresholds and rubric/evidence closure rules | `FROZEN_SCIENTIFIC_CORE` | Stage 05 freezes interface-independent falsification and closure rules in Sections 52–60; exact executable bindings remain deferred to Chapter 2B. |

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
- Stage 04: visual/audio observation, inter-rater analysis, and blinding are frozen in Sections 41–51 below; exact software serialization remains deferred to Chapter 2B;
- Stage 05: adversarial falsification, rubric integrity, criteria versioning, and evidence-discipline rules are frozen in Sections 52–60 below; exact executable bindings remain deferred to Chapter 2B;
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

At Stage-03 closeout, Stage 04 and later were not executed. Sections 41–51 below now supersede that historical stop boundary. Stage 05 and later remain unexecuted.


## 41. Stage-04 human-observation evidence gate

Stage 04 freezes the implementation-neutral rules under which a future authorized human review may support `VISUALLY_OBSERVED` or `AUDIO_OBSERVED` claims. It performs no observation now.

A statement may become `VISUALLY_OBSERVED` only when a human reviewer actually inspects the visual modality of the exact immutable target revision under an attributable review event. A statement may become `AUDIO_OBSERVED` only when a human reviewer actually listens to the audio modality of the exact immutable target revision under an attributable review event.

For either modality, the observation record must retain at least:

- immutable review-event identity;
- reviewer identity or approved pseudonymous reviewer reference;
- reviewer role/qualification category relevant to the observed construct;
- exact target identity and revision;
- modality actually assessed;
- the declared observation question or condition family;
- review coverage sufficient to delimit what was inspected, such as the reviewed interval/segment set or an explicit whole-target coverage declaration;
- observation response state;
- review protocol/rubric version and reviewer-package version;
- order/presentation assignment sufficient to distinguish repeated reviews;
- conflict/familiarity state and blinding/unblinding state;
- uncertainty, abstention, or invalid-package reason when applicable.

Display, playback, monitoring, accessibility, or environment details must also be retained when they are scientifically material to whether the reviewer could validly perceive the construct. Exact machine field names and capture mechanisms remain `DEFERRED_INTERFACE_BINDING`.

An observation is scoped to that reviewer, target revision, modality, construct, and coverage. It must not be generalized to uninspected regions, another target revision, another reviewer, another modality, or the entire reviewer population.

## 42. Visual-observation contract

A valid visual-observation opportunity has these mutually distinguishable states:

- **condition observed** — the reviewer reports the specified visual condition within the declared coverage; evidence class: `VISUALLY_OBSERVED`;
- **no specified condition observed within coverage** — the reviewer actually inspected the declared coverage and reports that the specified condition was not seen there; evidence class: `VISUALLY_OBSERVED`, but the negative claim is limited to that coverage;
- **uncertain** — the reviewer was eligible to inspect but cannot make a defensible observation from what was presented;
- **abstain** — qualification, independence, sensory access, policy/access, conflict, or another declared reason prevents a valid observation;
- **not observed / not assessed** — no qualifying visual observation exists.

`NOT_OBSERVED` is an availability/state marker, never an evidence class. A missing field, empty note, absence of a defect comment, or a favorable editorial judgment must never be interpreted as “no visual defect observed.”

A machine measurement may identify a region for human inspection, but it cannot create `VISUALLY_OBSERVED` evidence. Likewise, a visual observation does not become `MEASURED` merely because the reviewer records an approximate or exact reference coordinate.

## 43. Audio-observation contract

Audio uses the same evidence discipline with the modality kept separate.

A valid audio-observation opportunity has these mutually distinguishable states:

- **condition observed** — the reviewer reports the specified audible condition within the declared coverage; evidence class: `AUDIO_OBSERVED`;
- **no specified condition observed within coverage** — the reviewer actually listened to the declared coverage and reports that the specified condition was not heard there; evidence class: `AUDIO_OBSERVED`, limited to that coverage;
- **uncertain**;
- **abstain**;
- **not observed / not assessed**.

No audio conclusion may be inferred from a silent reviewer note, from visual review, from technical stream-presence metadata, or from editorial acceptability. In particular, “no audio comment” means no audio conclusion unless an attributable audio-observation state explicitly says otherwise.

Measured stream presence, sample timing, loudness-like measurements, decode status, or synchronization measurements remain `MEASURED` when established by measurement. Human perception of an audible defect remains `AUDIO_OBSERVED`. Whether that condition is acceptable for the declared editorial purpose remains `EDITORIAL_INFERENCE`.

## 44. Modality and editorial-inference separation

The review model must expose visual observation, audio observation, and editorial inference as separate fields or field groups. One cannot silently satisfy another.

At minimum the scientific projection distinguishes:

1. **visual observation record** — expected evidence class when observed: `VISUALLY_OBSERVED`;
2. **audio observation record** — expected evidence class when observed: `AUDIO_OBSERVED`;
3. **editorial acceptability/usefulness judgment** — evidence class: `EDITORIAL_INFERENCE`.

A reviewer may base an editorial inference on one or more observations or measurements, but the inference record must reference those supports rather than overwrite them. Conversely, an editorial judgment such as `ACCEPTABLE` does not prove that a visual or audio modality was assessed.

If a modality is not applicable to the target or question, use an explicit not-applicable state distinct from `NOT_OBSERVED`. If a modality should have been assessed but was not, preserve `NOT_OBSERVED`/not-assessed rather than converting it to not-applicable.

## 45. Reviewer replication strategy

Inter-rater evidence exists only when two or more eligible reviewers independently assess the same immutable target revision, same declared construct, same rubric/protocol version, and materially equivalent reviewer-facing evidence before any adjudication or exposure to one another's responses.

The frozen replication rules are:

- a single review may support only that reviewer's attributable observation or inference; it cannot support a population-level agreement claim;
- where an inter-rater claim is intended, each analyzable review unit requires at least two eligible pre-adjudication reviewer responses;
- reviewers complete the primary rating independently; other reviewers' ratings, aggregate scores, adjudication outcomes, and treatment/provider/model identity remain hidden until the independent rating is locked unless the protocol explicitly defines a non-independent collaborative review;
- repeated ratings by the same reviewer are not interchangeable with independent raters and must be labeled as repeat/intra-rater observations;
- if the same reviewer sees the same target revision again, prior exposure/familiarity is recorded and the repeat cannot be represented as independent unless the later frozen protocol explicitly justifies that design;
- reviewer assignment and any planned replication depth must be set before scored outcome visibility for the applicable protocol version.

For **nominal/categorical judgments**, the agreement analysis must respect category identity and category prevalence rather than relying only on raw percent agreement. For **ordinal judgments**, the analysis must respect category order and use a prespecified order-sensitive/weighted agreement approach when weighting is scientifically justified. Binary judgments are a categorical special case.

Root S intentionally does not select the final named agreement coefficient, weighting matrix, confidence-interval procedure, or multi-rater implementation. Those common statistical choices must be reconciled with Root T before the Chapter-2A frozen protocol set and preregistered before scored execution. This deferral cannot be used to erase the replication, denominator, missingness, or pre-adjudication requirements frozen here.

## 46. Disagreement, adjudication, abstention, and insufficient evidence

Raw independent responses are immutable scientific evidence records. Adjudication may add a later decision; it must never replace, delete, average away, or relabel the pre-adjudication ratings.

Disagreement handling distinguishes at least:

- **substantive disagreement** — eligible reviewers chose different substantive categories or report conflicting modality observations;
- **uncertainty** — an eligible reviewer cannot make a defensible directional judgment;
- **abstention** — the reviewer declines or is ineligible to judge for a declared reason;
- **not observed / not assessed** — the required modality observation did not occur;
- **not applicable** — the construct genuinely does not apply;
- **invalid review package** — wrong/mismatched target, broken provenance, unusable presentation, or another package defect invalidates the review opportunity.

A future adjudication event, when the protocol requires one, must:

- occur only after primary independent responses are locked;
- identify the adjudicator and qualification/role;
- identify which review events are being adjudicated;
- preserve the original ratings unchanged;
- record what additional evidence, if any, was exposed;
- record the adjudication rationale and resulting decision;
- record whether treatment/provider/system identity was revealed;
- remain distinguishable from the inter-rater dataset.

Adjudication resolves a downstream decision when permitted; it does not retroactively manufacture agreement. Agreement statistics use the preregistered pre-adjudication ratings unless the later frozen analysis plan explicitly defines a separate adjudicated analysis.

No rubric may force a substantive answer when the correct state is `UNCERTAIN`, `ABSTAIN`, `NOT_APPLICABLE`, `NOT_OBSERVED`, or invalid-package/blocked.

## 47. Blinding, randomized presentation, and order effects

Blinding is applied only to information that is nonessential to valid review and plausibly capable of biasing the target judgment. Governance retains the hidden mapping needed for attribution and analysis.

Where scientifically useful and safe, reviewer-facing packages use neutral labels and hide nonessential provider/model/system/arm identity, implementation symbols, prior scores/rankings, cost/latency results, and producer/operator identity. The package must still expose enough information to verify that the intended target revision, declared editorial purpose, applicable source/revision/stream attribution, policy restrictions, and relevant coordinate/mapping status are valid.

Presentation-order rules are:

- when multiple eligible targets or variants are reviewed, order must be randomized or counterbalanced within the relevant reviewer/assignment structure unless a documented scientific, safety, accessibility, or provenance reason requires fixed order;
- assignment retains an auditable presentation-assignment identity and the order position/session or block needed to study order effects;
- paired or comparative presentation is used only when the declared construct is comparative; absolute-usefulness or defect judgments must not silently become pairwise preference judgments;
- repeated variants of the same underlying source/target should not be placed in a systematically revealing sequence; any unavoidable adjacency or grouping is recorded;
- reviewers must not receive prior reviewer responses or aggregate outcomes before locking their own primary rating;
- planned breaks, session-size controls, or other fatigue mitigations may be defined later, but any observed session/order information needed to assess fatigue/carryover cannot be discarded.

Unblinding is permitted for safety, attribution validation, protocol-defined adjudication, or package-defect investigation. Record the reason, scope, timing, information revealed, and whether the affected review remains eligible for the blinded primary analysis. Unplanned pre-rating unblinding means the review cannot be represented as blinded.

Exact randomization algorithm, seed serialization, assignment software, and final form fields are `DEFERRED_INTERFACE_BINDING`; the scientific requirement for auditable assignment and order-effect control is `FROZEN_SCIENTIFIC_CORE`.

## 48. Inter-rater denominator and analysis contract

The inter-rater analysis population is defined from assigned review opportunities before looking at favorable/unfavorable outcomes. At minimum, reporting must preserve:

- total assigned review opportunities;
- completed eligible substantive ratings;
- `UNCERTAIN` responses;
- `ABSTAIN` responses;
- `NOT_APPLICABLE` responses;
- `NOT_OBSERVED`/not-assessed modality opportunities;
- invalid-package/blocked opportunities;
- pre-adjudication disagreements;
- adjudication events, if any, as a separate downstream layer.

Missing, abstained, uncertain, invalid, or not-observed opportunities may affect whether an agreement coefficient is mathematically analyzable, but they do not disappear from the frozen denominator/accounting ledger. Any statistic-specific analyzable subset must be reported alongside the full assignment accounting and its exclusion rule.

Percent agreement may be descriptive but is not sufficient as the sole inter-rater reliability analysis when a chance-aware categorical/ordinal method is applicable. The exact named statistic, uncertainty procedure, weighting rule, small-sample behavior, and multiplicity treatment are coordinated with Root T and frozen before scored execution.

No agreement statistic upgrades the evidence class of the underlying records. High agreement among editorial ratings remains agreement among `EDITORIAL_INFERENCE`; high agreement among visual observations remains agreement among `VISUALLY_OBSERVED` records.

## 49. Machine-readable rubric projection

`GATE3_REVIEW_RUBRIC.json` Stage 04 must explicitly encode:

- separate visual-observation, audio-observation, and editorial-inference fields;
- the expected evidence class for each observed human field;
- explicit `NOT_OBSERVED`/not-assessed behavior for missing modality observations;
- reviewer provenance and modality coverage requirements;
- independent replication rules for any agreement claim;
- categorical-versus-ordinal analysis requirements without selecting a Root-S-only final statistic;
- disagreement/adjudication preservation;
- blinding, unblinding, randomized/counterbalanced presentation, and order metadata;
- the prohibition on treating missing comments as evidence of sensory absence.

The JSON is a scientific projection, not a Chapter-1 product schema.

## 50. Stage-04 decision-state closure

| Material decision | Decision state |
| --- | --- |
| Conditions and provenance required for `VISUALLY_OBSERVED` and `AUDIO_OBSERVED` | `FROZEN_SCIENTIFIC_CORE` |
| Visual, audio, and editorial-inference fields remain separate | `FROZEN_SCIENTIFIC_CORE` |
| Negative sensory observation requires actual attributable review and remains coverage-scoped | `FROZEN_SCIENTIFIC_CORE` |
| Single-reviewer evidence cannot be generalized into inter-rater agreement | `FROZEN_SCIENTIFIC_CORE` |
| Independent pre-adjudication replication, denominator preservation, and raw-rating immutability | `FROZEN_SCIENTIFIC_CORE` |
| Categorical analyses are chance-aware; ordinal analyses are order-sensitive when applicable | `FROZEN_SCIENTIFIC_CORE` |
| Final named agreement statistic/weighting/CI/multiplicity procedure is coordinated with Root T before 2A freeze | `FROZEN_SCIENTIFIC_CORE` |
| Bias-relevant identity is blinded when nonessential; assignment/order effects remain auditable | `FROZEN_SCIENTIFIC_CORE` |
| Exact form/schema names, randomization implementation, seeds, software bindings, and serialization | `DEFERRED_INTERFACE_BINDING` |
| Candidate eligibility and production-readiness conclusions | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 51. Stage-04 adversarial check and stop boundary

Stage 04 is acceptable only if all of the following remain true:

1. One reviewer's observation remains one attributable review record; it is never generalized to all reviewers or represented as inter-rater agreement.
2. A missing audio field, no audio comment, or visual-only review cannot be interpreted as “no audio defect”; absent qualifying audio review is explicitly `NOT_OBSERVED`/not assessed.
3. The rubric permits uncertainty, abstention, not-applicable, not-observed, invalid-package, and blocked states rather than forcing a substantive judgment.
4. Adjudication preserves original independent responses and cannot inflate the preregistered agreement analysis.
5. Reviewer-facing treatment/provider/system identity is hidden when nonessential, but blinding never erases target/provenance/safety information required for validity.
6. Presentation order is randomized or counterbalanced when useful and safe, with enough metadata retained to audit order/carryover effects.
7. No protected/archive media was inspected, viewed, heard, decoded, rendered, or scored in this stage.
8. No real visual or audio observation was fabricated; both remain `NOT_OBSERVED` for the real validation population.
9. No semantic/model/provider timestamp was upgraded into an exact source boundary, and no frame identity was inferred using seconds × nominal FPS.
10. No current Chapter-1 API/schema/class/function symbol, final randomization implementation, or final statistical coefficient was frozen as scientific truth.
11. No provider/model activity, download, scored execution, production render/export, Gate promotion, or canonical-main mutation is authorized or claimed.
12. No unresolved implementation placeholder is introduced by Stage 04.

As of Stage 04:

- real Gate-3 editorial validation: `NOT_OBSERVED`;
- real visual observation: `NOT_OBSERVED`;
- real audio observation: `NOT_OBSERVED`;
- real technical/render QC execution: `NOT_OBSERVED`;
- inter-rater result on real validation media: `NOT_OBSERVED`;
- production-readiness evidence: `NOT_OBSERVED`;
- provider/model activity: none;
- model download: none;
- protected-media activity: none;
- scored execution: none;
- production render/export: none;
- Gate promotion: none.

At Stage-04 closeout, Stage 05 and later were not executed. Sections 52–60 below now supersede that historical stop boundary. Stage 06 remains unexecuted.

## 52. Stage-05 falsification and positive-disposition rule

Stage 05 attacks any path by which a review package, receipt, render, or reviewer record could appear valid without the primitive attributable evidence required by the frozen protocol.

A positive Gate-3 validation disposition may be supported only when every applicable load-bearing claim is backed by the required evidence class and provenance for the exact target revision. Internal consistency, successful serialization, a producer-authored assertion, a receipt status, or a verifier summary may summarize evidence but cannot create evidence that is otherwise absent.

A falsification hit is either **claim-blocking** (the claim cannot pass until attributable evidence resolves the defect) or **revision-requiring** (the affected decision, plan, render, reviewer package, rubric, or analysis requires a new immutable version). Negative, null, uncertain, abstained, blocked, and revision-required outcomes remain valid. The protocol must not be relaxed merely to make a target pass.

## 53. Human-provenance falsification gate

No visual or audio observation claim survives without human provenance.

For `VISUALLY_OBSERVED` or `AUDIO_OBSERVED`, the package must establish an actual eligible human review event bound to the exact immutable target revision, modality actually assessed, declared construct, and recorded coverage. Reviewer identity may use an approved pseudonymous reference, but the governance layer retains the attributable linkage required by policy.

The following cannot create human-observation evidence: a machine/model assertion; an unattributed producer note saying an output was watched or heard; stream-presence, decode-success, waveform, timing, or other machine measurements; an editorial acceptability judgment without a separate modality observation; or an empty field/no-comment/absence-of-defect note. If qualifying human provenance is missing, the modality remains `NOT_OBSERVED`/not assessed rather than becoming an observed negative.

## 54. Technical-QC evidence versus self-certification

Technical QC is not satisfied by producer assertion or receipt self-certification.

A producer, renderer, runner, or verifier may emit a status or receipt, but a positive technical claim still requires attributable artifact-bound evidence appropriate to that claim: exact artifact/revision and relevant stream, inspection or measurement method identity, observed values or failure facts, and any cross-artifact mapping needed for a source/plan/render claim.

A receipt may be cryptographically or internally consistent and still be scientifically insufficient if the primitive evidence it cites is absent, mismatched, stale, or incapable of supporting the asserted claim. A forged but internally consistent receipt cannot replace underlying evidence. Where a later protocol requires an independent reviewer/verifier, that requirement also applies; Stage 05 does not let summary assertions self-create their own evidence.

## 55. Exact temporal falsification gate

An exact timing claim is claim-blocked unless it survives source-native presentation-evidence review.

An exact source boundary requires immutable source identity/revision, exact source stream identity, source-native presentation PTS for the relevant presentation unit(s), that stream's rational timebase, explicit endpoint/inclusion semantics, and deterministic mapping provenance for any proxy/timeline/render/match/other non-source coordinate.

Semantic/model/provider timestamps, display/UI seconds, matched offsets without deterministic source-native mapping, unmapped render/timeline/proxy coordinates, DTS, decode order, packet order, unlabeled packet time, and seconds multiplied by nominal FPS (including rounded variants) cannot independently support an exact source boundary. Missing, ambiguous, stale, or wrong-stream/revision presentation evidence makes the exact claim `BLOCKED`, not approximate.

No exact FFmpeg, ffprobe, API, CLI, class, function, or command-line binding is frozen here. Those bindings remain Chapter-2B work against the accepted immutable software candidate.

## 56. Identity, aliasing, stream, and revision falsification

Identity roles do not collapse merely because names, paths, labels, or bytes appear similar.

A positive disposition is blocked by source/render aliasing that prevents role/revision proof; wrong or unresolved source revision; wrong or unresolved source/render stream; a decision/edit plan/render/review bound to a stale or superseded revision without valid lineage; a mutable filename/UI/export/treatment label or receipt status substituted for immutable identity; or a later favorable revision used to erase an earlier defect, disagreement, or review record.

Byte identity alone does not erase provenance roles: a pass-through or byte-identical derivative may be valid only when lineage and declared role are explicit. Every new revision is a new attributable target. Earlier evidence remains historical evidence only for the revision it actually assessed.

## 57. Reviewer leakage, forced judgment, and primary-rating integrity

Bias-relevant treatment/provider/model/system identity, prior scores/rankings, unrelated cost/latency results, and producer/operator identity remain hidden when nonessential. Any unplanned pre-rating exposure is recorded and the affected review cannot be represented as blinded.

Identity leakage does not authorize deleting the record. Eligibility for a blinded primary analysis follows the frozen analysis rule; any retained non-blinded use must be explicitly labeled.

The rubric must never force a substantive favorable or unfavorable response when the scientifically correct state is `UNCERTAIN`, `ABSTAIN`, `NOT_APPLICABLE`, `NOT_OBSERVED`/not assessed, invalid-package, or blocked. Primary ratings remain immutable after lock. Adjudication is downstream and cannot retroactively manufacture agreement.

## 58. Generated-media and outcome-selected-criteria falsification

Generated or synthetic media may support rehearsal, software validation, and reviewer-form mechanics, but cannot be represented as real protected/archive-population validation, production-readiness evidence, or real-population visual/audio observation merely because a human reviewed it.

The applicable rubric version, review criteria, category definitions, inclusion/exclusion logic, reviewer-assignment rule, and primary analysis interpretation must be frozen before scored outcome visibility for the protocol version.

After scored candidate quality or reviewer outcomes become visible, a criterion may change only through a new immutable protocol/rubric version with an attributable reason and effective boundary. The new version must not be back-applied and represented as the original preregistered rule. Outcome-informed analyses are post-hoc/exploratory unless a newly preregistered run executes under the new version. Prior results and their governing criteria remain preserved.

A reviewer criterion changed after seeing candidate quality without versioning is a falsification failure, not a repair of the original run.

## 59. Frozen-core implementation-dependency audit and convergence finding

Stage 05 audited the Stage-04 Root-S frozen-core documents for accidental current implementation or tool-command dependencies.

Observed in the Stage-04 inputs:

- `src/` path bindings: none;
- FFmpeg command bindings: none;
- ffprobe command bindings: none;
- Python command/import bindings: none;
- concrete current API/class/function invocation bindings: none.

Generic references to future API/CLI/schema/tool bindings are explicitly deferred and are not current dependencies. Therefore `CHAPTER1_INTERFACE_DEPENDENCY=NONE_FOR_FROZEN_CORE` remains valid.

One cross-root statistical/inter-rater convergence item remains open:

- **S-T-IRR-01:** Root S freezes independent pre-adjudication replication, denominator preservation, raw-rating immutability, chance-aware categorical analysis, order-sensitive ordinal analysis when applicable, and criterion-version integrity. The exact named agreement coefficient, ordinal weighting rule, uncertainty/interval procedure, small-sample behavior, and multiplicity treatment remain to be selected consistently with Root T at 2A convergence before scored execution.

This finding does not weaken Root-S evidence/falsification rules and does not authorize Root S to write sibling/common artifacts.

## 60. Stage-05 decision-state closure, adversarial answers, and stop boundary

| Material decision | Decision state |
| --- | --- |
| Receipt/verifier/producer summaries cannot substitute for primitive attributable evidence | `FROZEN_SCIENTIFIC_CORE` |
| Visual/audio observation requires actual human provenance for the exact target/modality/coverage | `FROZEN_SCIENTIFIC_CORE` |
| Exact timing cannot survive without source-native presentation PTS/timebase/stream evidence and required mapping | `FROZEN_SCIENTIFIC_CORE` |
| Source/render roles, stream identity, revision lineage, and stale-target handling remain explicit | `FROZEN_SCIENTIFIC_CORE` |
| Uncertainty/abstention/not-observed/invalid states cannot be forced into substantive judgments | `FROZEN_SCIENTIFIC_CORE` |
| Generated/synthetic review cannot become real-population validation evidence | `FROZEN_SCIENTIFIC_CORE` |
| Rubric/review criteria are version-frozen before scored outcome visibility; outcome-informed changes require a new version | `FROZEN_SCIENTIFIC_CORE` |
| Exact named inter-rater statistic/weighting/uncertainty/multiplicity convention is reconciled with Root T before scored execution | `FROZEN_SCIENTIFIC_CORE` |
| Exact final API/CLI/schema/tool commands, validators, field names, and serialization | `DEFERRED_INTERFACE_BINDING` |
| Candidate eligibility and any production-readiness conclusion | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

Stage-05 adversarial answers:

1. **Can a forged or internally consistent receipt replace independent underlying evidence?** No. It may only summarize evidence that independently satisfies the applicable claim.
2. **Could an exact timing claim survive without source-native presentation evidence?** No. The claim is blocked rather than inferred from semantic seconds, nominal FPS, decode order, or unmapped derivative coordinates.
3. **Could a reviewer criterion change after seeing candidate quality without versioning?** No. The changed criterion cannot be represented as the original preregistered rule.

As of Stage 05, real Gate-3 editorial validation, real visual/audio observation, real technical/render QC execution, real-media inter-rater results, and production-readiness evidence remain `NOT_OBSERVED`. Provider/model activity, model download, protected-media activity, scored execution, and production render/export remain none; no Gate promotion occurred.

At Stage-05 closeout, Stage 06 had not yet executed. Sections 61–64 below are the Stage-06 terminal reconciliation and supersede only that historical stop instruction; they do not alter the frozen Stage-01–05 scientific semantics.

## 61. Stage-06 terminal reconciliation

Stage 06 performed document-only reconciliation of the cumulative Root-S artifacts. No new empirical observation, execution, render, media inspection, or Gate decision was introduced.

| Reconciled surface | Terminal Root-S state |
| --- | --- |
| Editorial usefulness | Remains an attributable human/editorial judgment and therefore `EDITORIAL_INFERENCE`; it is not sensory observation or machine measurement. |
| Source / candidate / decision / plan / render attribution | Immutable role-specific identity, revision, lineage, stream, and target binding remain required for positive disposition. |
| Exact temporal authority | Exact boundaries require source-native presentation PTS, rational timebase, exact stream/revision identity, endpoint semantics, and deterministic mapping where coordinates cross domains. Semantic/model/provider seconds and seconds × nominal FPS remain non-binding. |
| Technical QC | Primitive artifact-bound measurements/inspection evidence remain distinct from producer/verifier/receipt summaries; self-certification cannot create missing `MEASURED` evidence. |
| Human visual/audio observation | `VISUALLY_OBSERVED` and `AUDIO_OBSERVED` require an actual eligible human event on the exact immutable target revision with modality, construct, coverage, and reviewer provenance. Missing observation remains `NOT_OBSERVED`. |
| Inter-rater / disagreement / adjudication | Independent pre-adjudication ratings, assignment denominator preservation, raw-rating immutability, abstention/uncertainty handling, and downstream-only adjudication remain frozen. |
| Blinding | Bias-relevant identity and prior outcome information remain hidden when nonessential; unplanned exposure is recorded and cannot be labeled blinded. |
| Evidence taxonomy | Exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`; `NOT_OBSERVED` remains a state marker only. |
| Markdown / JSON projection | The terminal rubric projects the same evidence, temporal, human-observation, falsification, decision-state, and convergence rules as this protocol. |
| Chapter-1 binding | `NONE_FOR_FROZEN_CORE`; exact executable/API/CLI/schema/tool bindings remain Chapter-2B `DEFERRED_INTERFACE_BINDING`. |

No Stage-06 reconciliation item requires weakening or reopening the Stage-01–05 frozen core.

## 62. Root-T convergence binding: S-T-IRR-01

Root T is now terminal at handoff blob `cd2e480612b736ceaa02491b29d41d4d4807ca9e`, with common statistical conventions blob `bd5752f48327dccbac30a582eda04f7fa19b455d` and cross-gate preregistration/evidence contract blob `08a092ea41767c68d5bf8f59978e6632c186c0e7`. These are read-only inputs to this reconciliation; Root S does not edit sibling/common artifacts and does not execute convergence.

Root T preserves Gate-specific ownership of scientifically justified agreement measures. Its common defaults relevant to Root S are:

- a two-sided 95% uncertainty interval unless a prospectively justified Gate-specific alternative is frozen;
- dependence-aware inference/resampling at the scientifically valid independent or clustered unit;
- strong familywise control when multiple preregistered inferential claims can independently enable the same positive conclusion;
- Holm's step-down adjusted-p procedure as the fallback when adjusted p-values are used and no more appropriate preregistered simultaneous method exists.

Therefore **S-T-IRR-01 remains OPEN_FOR_2A_CONVERGENCE** rather than being silently resolved here. Convergence must prospectively select and version the exact named agreement/reliability coefficient, ordinal weighting rule when applicable, uncertainty/interval algorithm and small-sample behavior, and the multiplicity family/treatment for any confirmatory agreement claims. If Root S requires a scientifically justified departure from a Root-T common default, convergence must record the Gate-specific override under the Root-T conflict/override procedure before scored outcome visibility.

This is a methods-binding dependency, not an implementation dependency and not evidence that real inter-rater performance has been observed.

## 63. Deferred interface bindings and human-observation dependencies

The following remain `DEFERRED_INTERFACE_BINDING` for Chapter 2B against an owner-accepted immutable Chapter-1 software candidate:

- exact API/CLI/class/function names and repository paths;
- final review-form, result-envelope, receipt, provenance, and QC schema field names/serialization;
- executable validators, PTS/timebase comparison helpers, render/run manifest wiring, and statistics scripts/libraries;
- randomization/blinding implementation details, seeds, and machine realization of the frozen reviewer protocol.

Future `VISUALLY_OBSERVED` or `AUDIO_OBSERVED` evidence additionally depends on separately authorized real validation activity with an eligible human reviewer, exact immutable reviewed target/revision, modality actually accessed, declared construct, review coverage, reviewer identity or approved pseudonymous reference, blinding/exposure state, and attributable observation record. A synthetic/generated rehearsal or a machine measurement cannot satisfy that dependency.

Candidate eligibility and any production-readiness conclusion remain `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` plus future separately authorized validation evidence.

## 64. Terminal no-real-validation statement and stop boundary

Stage 06 makes the following explicit terminal nonclaims:

- real Gate-3 editorial validation: `NOT_OBSERVED`;
- real protected/archive-media visual observation: `NOT_OBSERVED`;
- real protected/archive-media audio observation: `NOT_OBSERVED`;
- real technical/render QC execution: `NOT_OBSERVED`;
- real-media inter-rater result: `NOT_OBSERVED`;
- production-readiness evidence: `NOT_OBSERVED`;
- provider/model activity: none;
- model download: none;
- protected-media activity: none;
- scored execution: none;
- production render/export: none;
- Gate promotion: none;
- canonical-main mutation by Root S: none.

Root S is terminal for Chapter 2A. The next safe action is owner/coordinator review of the Root-S terminal handoff. **Do not run 2A convergence, Chapter 2B binding, real/scored validation, protected-media activity, production render/export, or any later stage from this root.**

