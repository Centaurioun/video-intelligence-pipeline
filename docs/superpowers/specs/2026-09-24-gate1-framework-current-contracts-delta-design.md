# Gate-1 Framework Delta Against Current Contracts

**Status:** OWNER-APPROVED DESIGN DELTA; written specification pending owner review
**Owner approval:** 2026-09-24
**Portfolio / root / goal:** `execution-portfolio-20260924-v1` / `root-gate1-framework` / `goal-20260924-gate1-framework`
**Exact current-main and Root-E base:** `d3b477db97541d7cd2775e7c42381eb4875de519`
**Root-E branch:** `execution/execution-portfolio-20260924-v1/gate1-framework`
**Historical design reference:** `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`, design blob `0ee6fee4851a8087f63aba12f626b513c5563915`
**Historical synthetic plan blob:** `6910b3c74278255b533f74ebc0af413e44ea63e5`
**Historical readiness receipt blob:** `f1613ec922be7a96a81fcb079f500dd65a9bbbb9`
**Current resource policy:** `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`, blob `f3def71662197d6699714ecba1b7561e6b97263e`

## 1. Objective and authority

Define the minimum Gate-1-owned contract and verifier framework needed to compare capabilities under current canonical contracts. The framework supports local and synthetic evaluation preparation. It does not select a real comparison winner or authorize a real benchmark.

This specification is authorized by the owner’s 2026-09-24 approval of the Gate-1 Framework Delta Design and its narrow authorization for this file. The approved task packet and root expansion authorization govern scope. This file records the approved design for owner review; it does not authorize implementation by itself. An owner-approved implementation plan and separate implementation-stage authority remain prerequisites.

The exact base is frozen. This design does not authorize a rebase, sibling merge, canonical-main mutation, or edits outside this specification during the current spec-writing stage. Root-E implementation, if later authorized, is limited to `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, and `config/gate1/**` when justified. Gate-0, VIP-FVS, Gate-2, Gate-3, and canonical shared contracts remain read-only.

## 2. Current-main delta and historical relationship

Current main has no `src/gate1/`, `schemas/gate1/`, or `tests/gate1/` implementation surface at the exact base. The current handoff calls for reimplementation of capability descriptors/common envelope, controlled one-axis comparisons, pinned controls, source-disjointness, label firewall, omission/failure accounting, validity/outcome separation, and artifact/verifier/control behavior against current contracts (`docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`, §13). This is a new Gate-1-owned contract surface, not a revision of Gate-0 or the canonical contracts.

The historical Gate-1 design and synthetic scaffolding are prior art and test evidence. Reuse useful structural ideas selectively: typed capability projections, operation-specific payloads under a common provenance envelope, frozen comparison controls, deterministic result recomputation, artifact closure, and synthetic adversarial cases. Re-author schemas and invariants against current identities, evidence classes, policy, statuses, and artifact provenance. Do not merge the historical controller wholesale or treat its synthetic readiness as current implementation acceptance.

The historical design’s `REAL` mode is explicitly rejected. Its validator accepted any shape-valid 40-character Gate-0 SHA other than one hard-coded continuation SHA, without verifying a validity-bearing receipt or current semantic eligibility. That check is insufficient and is not carried forward. Historical fixture choices such as embedding-only comparison, cosine/Hit@1, `space_id` treatment, fixed thresholds, and arm count are not current real benchmark decisions.

## 3. Inherited canonical semantics

Gate-1 projects and references canonical concepts; it does not create replacement truth. Preserve these current contracts:

- Source occurrence, source revision, content identity, artifact, attempt, invocation, assertion, judgment, policy decision, representation, and index build have distinct identities and ownership.
- Paths and provider/VDF identifiers are locators or references. A digest establishes byte equality, not custody, consent, lineage, or preferred-source status.
- Every derived claim resolves to its source revision or eligible input artifact, producing attempt, and applicable policy. Immutable records are separate from rebuildable projections.
- Evidence remains assertion-level and uses only `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is availability/status, not an evidence class.
- Stage, provider, assertion, review, benchmark, and edit/QC statuses remain namespaced. Provider `PARTIAL` does not imply benchmark validity or outcome. `PASS` requires valid protocol and a named frozen metric rule.
- Typed temporal domains remain distinct. Semantic/model/matched timing does not become source-frame precision or authorize a cut.
- `space_id` and `representation_id` retain canonical compatibility meanings. Gate-1 descriptors reference them; they do not invent alternate compatibility identifiers.
- Policy eligibility is exact, current, and fail-closed where applicable. A synthetic/provider-shaped fixture does not establish policy, capability, or runtime behavior.
- `MATCHED` relations may inform a preregistered leakage constraint, but do not establish source identity, canonicality, deletion, demotion, exclusion, or scheduler skipping.

Primary sources are `docs/architecture/CANONICAL_CONTRACTS.md`, `docs/architecture/ASTRA_DECISION_REGISTER.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, and `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md` at the frozen base.

## 4. Gate-1 capability descriptors and common envelope

A Gate-1 capability descriptor is a closed, typed projection of the capability used by one arm. It identifies the operation and capability revision; tagged input/output modalities and input mode where applicable; canonical `space_id` or `representation_id` references where applicable; configuration digest; and requested/resolved model, provider/backend, runtime/API revision, and timing semantics when those values are observed or applicable. It binds relevant source/provenance and validation-evidence references. Per-use policy eligibility and exact decision references are evaluated in the comparison/run envelope and pinned across arms; authorization is not an intrinsic capability identity and is not a treatment axis.

Unknown identities remain unknown or `NOT_OBSERVED`; synthetic fixture labels must not be presented as a resolved model, provider, runtime, measured timing, or validated capability. The descriptor is not a universal adapter response and does not assert that a provider family supports an operation. Operation-specific result payloads remain tagged and separate from a common evaluation envelope.

The common envelope is partitioned by stage rather than used as one unrestricted record. Ranking, candidate-production, and arm-output envelopes bind experiment/protocol and comparison identities, arm and capability descriptor, source/split/query and allowed execution-input references, run/attempt/invocation identities, exact policy decision references, output artifact references, namespaced execution/provider status, coverage/failure references, and observed resource results. These envelopes, their identities and digests, their cache identities, and their transitive input lineage MUST NOT contain or depend on gold-label, judgment, reviewer, adjudication, or label-version references. Canonical source revision, sampling, representation, attempt, and artifact identities remain typed and resolvable; a field governed by a canonical contract is referenced or faithfully projected, never renamed into competing truth.

Frozen label, judgment, reviewer, and adjudication references MAY appear only in a downstream evaluation/reporting envelope after ranking outputs have been sealed. That envelope references the sealed ranking artifact and its digest, plus the frozen evaluation inputs and resulting report. Attaching or revising an evaluation/reporting envelope cannot mutate the sealed ranking artifact or change its identity, bytes, or digest.

## 5. One-axis comparison and pinned controls

A normal controlled comparison contains declared arms and exactly one owner-approved, preregistered **treatment** axis among allowlisted material capability/comparison fields. The axis must name an eligible field and take at least two values across arms. Arm count and axis levels are fixed by that comparison’s preregistration; this framework does not inherit the historical synthetic fixture’s arm count. `arm_id`, record IDs, paths, ordering, policy decisions, provenance, and other identity/authorization/control fields cannot serve as treatment axes. Identity or digest changes cannot hide underlying material drift: validation compares normalized material values and referenced records, not only IDs or digest strings.

All other material fields are pinned. The frozen pinned-control map names each control and its expected value; validation requires that value to equal the corresponding value on every arm. Controls include, as applicable, source/split/query versions, candidate universe, preprocessing and sampling, representation/configuration identity, operation/input mode, evaluator and metric/threshold, policy eligibility, requested/resolved model and runtime/backend/configuration identity, controlled execution conditions, and failure/missing-data rules. Frozen evaluation-label versions are bound only by the downstream evaluation/reporting envelope and held common across evaluated arms; they do not enter the comparison’s ranking/arm-input identity or lineage. Measured wall-clock time, latency, memory/resource use, and other runtime observations are outcomes/evidence; they need not be numerically equal across arms or repetitions. They are not pinned by default and do not silently become compatibility, identity, or validity fields. A separately owner-approved protocol may declare a specific runtime value as a controlled input, with its role explicit; that does not convert subsequent measured observations into identity fields. The validator also compares the full material-field projection across all arms, so an omitted pin cannot conceal a second difference. It rejects undeclared drift, an axis that does not vary, a changed field masquerading as an identity field, malformed provenance/identity, a pin that disagrees with any arm, or two-or-more changed material axes.

An intentional compound comparison is outside the normal primitive. It may be represented only by a separately owner-approved and explicitly preregistered design that names the compound treatment, controls, estimand, and interpretation. No generic exception flag may bypass the one-axis validator.

## 6. Source identity and disjoint splits

Source identity and leakage grouping are distinct records. A source occurrence may have multiple revisions, and separate occurrences may resolve to the same byte content without collapsing custody or policy scope. Each split member binds an opaque occurrence ID and source revision ID plus available content-identity evidence. Leakage-group membership is separately identified, versioned, and justified by explicit relation evidence or a preregistered non-leakage constraint. Exact-byte equality links are detected from digest algorithm, full digest, and byte count even when locators or occurrence/revision IDs differ.

Development and evaluation assignments must not cross an exact-byte link, a declared leakage-group link, or any other frozen non-leakage constraint. Validation checks membership uniqueness and completeness, resolves every referenced source/relation, and checks all linked members against the frozen partition. Unknown or contradictory identity evidence cannot be silently treated as disjoint.

A `MATCHED` relation contributes a cross-split constraint only when the protocol explicitly declares that relation class and its evidence/threshold/review rule as a leakage edge. Matching alone never collapses source records or changes source inclusion. A newly discovered qualifying link after split freeze invalidates that split version; it is not silently repaired by reallocating, deleting, or excluding sources. Component size and allocation imbalance are reported; an infeasible split remains blocked/invalid under its preregistered rule rather than breaking a component. Any missing, conflicting, or unsupported split claim is a protocol/prerequisite problem, not a quality score. Split units, ratios, stratification variables, and benchmark populations must be fixed by a later preregistration; this framework does not freeze them as scientific defaults.

## 7. Label firewall

Ranking inputs, candidate production, arm execution, arm-output envelopes and identities, ranking cache identity, and their complete artifact lineage are derived only from the frozen non-label inputs declared for those stages. Gold labels, judgments, reviewer/adjudication material, label-derived mappings, label-version references, and metric/report artifacts are forbidden as direct or transitive inputs or dependencies to those stages and outputs.

The artifact verifier resolves lineage references transitively and rejects label access regardless of filename, alias, path spelling, manifest nesting, or intermediate artifact. It checks the actual declared input closure, not merely a public function signature. Cache identity, if a later implementation introduces caching, may bind only allowed stage inputs and must not contain label/judgment/reviewer digests, versions, references, or mappings. Evaluation/reporting runs downstream after candidate production and may consume the frozen labels/judgments/reviewer references and sealed ranking outputs. Attaching or changing that downstream envelope cannot alter the earlier ranking artifact’s bytes or digest. A label revision may change evaluation results but cannot change ranking results or their identity when all ranking inputs are unchanged.

This is an information-flow invariant. A test showing that a ranker has no `gold` parameter is useful but insufficient without artifact-lineage and metamorphic checks.

## 8. Coverage and failure accounting

The protocol freezes the planned evaluation-unit population before execution. Every planned unit receives exactly one terminal disposition: `SUCCEEDED`, `FAILED`, `OMITTED`, or `QUARANTINED`. These are unit-accounting dispositions, not values in the canonical `stage_status` namespace. Each disposition is bound to its unit identity, relevant attempt/run/arm, reason where not successful, and applicable artifact/provenance references. Attempt status and unit disposition are separate: a failed attempt does not account for its planned units unless each unit has a terminal disposition. Duplicate, missing, multiply classified, or unplanned units are visible accounting defects; no row may disappear silently. Validate a one-to-one mapping from frozen planned-unit IDs to disposition rows before aggregate conservation, so balanced totals cannot conceal a missing/duplicate pair. Quarantine caused by protocol invalidation cannot be treated as an ordinary omission or a valid negative result.

Metrics use the frozen denominator for their declared estimand. Runtime failures and empty results remain represented under the frozen rule and cannot shrink the denominator to successful outputs. A permitted omission remains explicit and affects coverage according to the preregistered rule; it is not recoded as success or as a measured zero. Operational coverage and quality metrics retain their distinct denominators.

The framework does not choose Gate-1 query counts, strata, thresholds, retries, stop budgets, or a scientific primary metric. Those must be frozen by the specific future preregistration before outcome access.

## 9. Execution status, validity, and outcome

Execution status reports what an attempt did. Benchmark/protocol validity reports whether the frozen comparison was executed and accounted for under its identity, policy, leakage, label, coverage, and provenance rules. Benchmark outcome is derived only after validity from the frozen estimand and decision rule.

An invalid protocol cannot yield `PASS`, a winner, or an outcome conclusion. A fully accounted quality/resource miss may be valid negative evidence and produce `FAIL` under a preregistered rule; it is not converted into `INVALID_PROTOCOL`. Missing prerequisites before an eligible attempt may yield `NOT_RUN` or `BLOCKED`, not a quality negative. Validity and outcome use separate validated fields and are recomputed from evidence; unknown validity values fail closed. Reports are deterministic projections from frozen artifacts and rules; caller-supplied aggregate status or conclusion is not trusted. Winner language and any later recommendation remain separate owner-reviewed decisions, never automatic Gate promotion. A synthetic fixture may exercise a report status for verifier testing, but that is not a Gate-1 winner or evidence of real arm superiority.

## 10. Artifact and verifier model

Gate-1 defines a versioned, closed artifact registry and typed artifact envelopes in its own schema namespace. The registry declares artifact ownership, required/optional status for a run shape, schema version, identity, digest, producer attempt, parent/input references, and retention/rebuildability information as applicable. The verifier fails closed on missing or extra artifacts, malformed/noncanonical encodings, duplicate or dangling identities, digest/reference mismatch, unsupported schemas, or inconsistent cross-artifact claims.

The deterministic local/synthetic verifier checks:

1. exact artifact closure and canonical serialization, including rejection of undeclared files/directories within a run root;
2. digest, identity, provenance, and reference integrity;
3. capability and comparison consistency, exactly one changed axis, and pinned controls;
4. source/split constraints and frozen evaluation-unit membership;
5. label-free ranking lineage and downstream-only evaluation inputs;
6. exactly-one disposition and fixed-denominator conservation;
7. recomputed ranking/metrics/report values against frozen inputs and rules, including the expected query/candidate universe and digests of ranking inputs, judgments, and failure/accounting artifacts;
8. execution, validity, and outcome consistency, including suppression of PASS/winner claims for invalid runs;
9. synthetic-only evidence boundaries and explicit nonclaims.

Recomputation must be deterministic and must reject a forged report even if an outer artifact digest is recomputed. Verifier commands and modules belong to the Gate-1 surface only; no Gate-0 verifier registry, global workspace verifier, or sibling product path is changed under this design.

## 11. Synthetic-only execution and real-mode closure

Root-E implementation scope is local/synthetic only. Synthetic records may demonstrate validator behavior and deterministic arithmetic using synthetic fixtures. They cannot claim real provider/model capability, real runtime behavior, real benchmark quality, real corpus performance, or a Gate-1 result/winner.

Every run/verifier entry point accepts only the local/synthetic mode. Any real/unknown mode request is rejected before opening input paths, reading real benchmark inputs, loading a real model/provider, making a request, or creating an output root. Current real mode is `FAIL_CLOSED / OUT_OF_SCOPE`; there is no accepted real-mode code path in this scope.

Neither an arbitrary or fabricated 40-hex SHA, the continuation base, nor mere object existence satisfies a future real prerequisite. Future real execution requires a separately authorized, exact, validity-bearing upstream evidence/receipt binding whose semantic eligibility is verified against the governing current contract, together with current policy and other required authority. Synthetic records may record that prerequisite as `NOT_OBSERVED`/`PARKED`; they may not synthesize or infer satisfaction from a SHA-shaped value. A future owner-approved eligibility contract is required before any real execution design is considered.

## 12. Evidence semantics and nonclaims

The five canonical evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is a state/availability marker and cannot be used as a sixth class. Synthetic evidence remains explicitly synthetic and does not upgrade any real-world claim.

This design and its eventual synthetic implementation make no real Gate-1 winner, representation/provider superiority, Gate-promotion, archive-performance, or production-readiness claim. They do not change source media or authorize canonicalization, deletion, exclusion, demotion, or scheduler skipping.

## 13. Write boundary and contract deltas

The later implementation is limited to `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, and `config/gate1/**` when justified. Canonical Gate-0 evidence/provenance/temporal truth and Gate-0, VIP-FVS, Gate-2, and Gate-3 product surfaces remain read-only.

If implementation demonstrates that a shared surface or canonical contract must change, Root E will not edit it. Root E records a `PRODUCED_CONTRACT_DELTA` with the exact path/interface, reason, affected invariants and consumers, compatibility risk, and proposed convergence decision. The Gate-1 candidate remains locally scoped until a separately authorized convergence resolves the delta.

## 14. Explicit prohibited scope

This design does not authorize provider/cloud requests, credentials, model/checkpoint downloads or changes, protected/archive media, real benchmark expansion, multimodal/provider expansion, real winner declaration, Gate promotion, canonical-main mutation, sibling-root mutation, force push, production export/render, Gate-2 reliability infrastructure, Gate-3 editing/QC, source rewriting/canonicalization, or changes to shared product surfaces.

Resource/process controls follow the current resource-policy v4 blob identified above. Heavy local/model/FFmpeg execution remains serialized under that policy; this spec requires no heavy execution. Routine development prerequisite recovery does not expand the product or execution authority.

## 15. Acceptance criteria for a future implementation plan

A later implementation plan must preserve all of the following:

- closed Gate-1-owned schemas and typed descriptors/envelopes that project canonical identity and provenance;
- one material changed axis with exhaustive pinned-control validation and explicit rejection of undeclared drift;
- source identity distinct from leakage-group membership, with exact-byte and preregistered constraints enforced across splits;
- no inference from `MATCHED` to identity, canonicality, or source exclusion;
- label-free candidate/ranking/arm inputs, cache identity, and ranking lineage, with downstream-only evaluation;
- a frozen unit universe, exactly one explicit disposition per unit, and fixed metric denominators;
- independent execution, validity, and outcome fields with deterministic result recomputation;
- a closed artifact/verifier control surface covering integrity, split, firewall, accounting, recomputation, and status invariants;
- real execution rejected before real inputs or outputs, and no arbitrary-SHA eligibility shortcut;
- synthetic nonclaims and unchanged canonical evidence-class/`NOT_OBSERVED` semantics;
- changes restricted to Root-E write domains, with any shared need recorded as `PRODUCED_CONTRACT_DELTA`;
- no real benchmark, provider activity, model download, winner, or promotion claim.

Passing synthetic tests would establish only that the local/synthetic framework invariants behave as implemented. It would not certify scientific validity, real capability, a real winner, or Gate readiness.

## 16. Rejected alternatives and reconsideration triggers

| Rejected approach | Reason | Reconsider only when |
| --- | --- | --- |
| Wholesale merge of the historical Gate-1 controller | It carries stale schemas and an unsafe real-mode eligibility path; current identity, policy, validity, and provenance contracts must govern. | A later owner-authorized migration names exact reusable commits/files and independently resolves each stale contract. |
| Generic universal capability service before need is demonstrated | Provider family does not imply operation support; a universal response can erase operation-specific semantics. | Multiple implemented operation-specific consumers demonstrate stable shared structure without loss of meaning. |
| Multiple changed axes disguised as one controlled comparison | It prevents attribution to the declared treatment. | A separately owner-approved preregistration explicitly defines a compound treatment, estimand, controls, and interpretation. |
| Gold-label access during ranking or candidate generation | It leaks evaluation information into the measured output and can change the denominator or ranking. | It is not reconsidered for held-out evaluation; a separately identified development/tuning workflow must remain disjoint from evaluation labels. |
| Treating `MATCHED` as source identity, canonicality, or exclusion | A match is a relation with uncertainty, not byte identity or custody authority. | Never for identity/canonicality; a named relation class may become a leakage constraint under explicit preregistration and review. |
| Accepting arbitrary/fabricated Gate-0 SHAs for real eligibility | Shape and object existence do not establish validity or semantic eligibility. | A new owner-approved eligibility contract defines exact validity-bearing evidence and the verifier checks its semantics. |
| Real/provider/model execution during current Root E | It exceeds the local/synthetic scope and lacks current authority. | A separate owner authorization, verified upstream evidence, effective policy, and dedicated execution design exist. |
| Automatic winner selection or Gate promotion | A synthetic or single framework result cannot make an owner decision or promote a Gate. | A later owner-directed evaluation/promotion process defines the evidence, authority, and sign-off explicitly. |
| Rewriting canonical shared contracts for Gate-1 convenience | Root E has a bounded write domain; canonical truth is shared and must converge separately. | A separately authorized shared-contract change is reviewed and assigned to the convergence owner. |

## 17. Reconsideration triggers

Return to design review if current canonical contracts change materially; a proposed capability requires a new evidence modality or temporal domain; a descriptor would need to mint an alternate compatibility identity; source relations cannot be represented without changing shared semantics; label lineage cannot be verified within the Gate-1 boundary; a required verifier invariant needs a shared-surface edit; or any request would enable real/provider/model execution. None of these triggers silently widens Root-E authority.

## 18. Implementation-plan constraints

Only after owner review and approval of this written spec may `superpowers:writing-plans` be invoked. The implementation plan must:

- target the exact frozen Root-E base and assigned branch without rebase or sibling merge;
- use TDD for behavior, deterministic synthetic fixtures, and verification before completion;
- assign exclusive Root-E paths and keep all child product writers out of this spec-only stage;
- stay within the Root-E product write domains and leave all shared/sibling surfaces read-only;
- implement only LOCAL/SYNTHETIC behavior and fail real mode closed before inputs or outputs;
- omit provider/cloud execution, model downloads, real media, real benchmark runs, and Gate promotion;
- keep runtime, dependency, and heavy-resource use within resource-policy v4 and task-packet restrictions;
- record any discovered `PRODUCED_CONTRACT_DELTA` without editing the affected shared surface;
- separate implementation verification from scientific validation, certification, and Gate promotion.

No implementation plan, code, test, fixture, configuration, or benchmark run is authorized by this spec-writing task. Owner approval of this file is the next gate.
