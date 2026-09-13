# Gate 1 — Representation / Capability Benchmark Design

**Date:** 2026-09-13  
**Gate:** Gate 1 — Representation / Capability Benchmark  
**Status:** OWNER-APPROVED ARCHITECTURE; WRITTEN SPECIFICATION PENDING OWNER REVIEW  
**Scope:** design/specification only; no implementation authorization  
**Controller branch:** `controller/gate1/portfolio-v1`  
**Controller base used for this specification:** `4aae6351fc837d1fd44c03a3776ac2259d6e085b`  
**Canonical shared-authority base used for this specification:** `origin/main@b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`  
**Canonical contract binding:** `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`  
**Current maturity:** `M1_CONTRACTED`  
**Current Gate-1 benchmark/winner evidence:** `NOT_OBSERVED`

---

## 1. Purpose

Gate 1 answers one question at a time:

> Which representation, modality, model, provider, retrieval capability, baseline, window profile, fusion method, or other declared comparison axis merits broader study under a valid preregistered comparison?

This specification converts the owner-approved Gate-1 B′ architecture into an implementation-planning-ready design while preserving current project authority.

The approved design is intentionally narrower than a generic multimodal benchmark platform. Gate 1 is not authorized to discover a winner by experimentation before a valid comparison is preregistered. It is not authorized to normalize heterogeneous capabilities into a fake universal service. It is not authorized to import Gate-2 infrastructure or Gate-3 editing semantics.

The design must support reversible synthetic preparation now and real benchmark execution only after all upstream and authorization prerequisites exist.

---

## 2. Authority and precedence

This specification is governed by the following authority order:

1. explicit current owner authorization approving Gate-1 B′ with coordinator amendments;
2. current canonical repository authority on `origin/main@b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`;
3. Gate-local controller authority on `controller/gate1/portfolio-v1@4aae6351fc837d1fd44c03a3776ac2259d6e085b`;
4. the immutable shared-contract binding identified above;
5. this written design specification once the owner approves it;
6. a later implementation plan;
7. later task packets and implementation choices.

Lower layers may not widen higher-layer authorization.

The Gate-1 controller branch contains stale copies of some shared project handoff documents relative to canonical `origin/main`. Shared authority therefore resolves from `origin/main`, not from those stale worktree copies. This specification does not repair or rewrite shared handoff files.

### 2.1 Governing repository decisions inherited without redesign

The following are inherited architecture, not Gate-1 inventions:

- evidence classes and `NOT_OBSERVED` semantics;
- immutable identity/provenance records and rebuildable projections;
- namespaced status fields;
- typed temporal domains;
- fail-closed policy/egress decisions;
- `space_id` and `representation_id` compatibility semantics;
- capability- and operation-specific provider contracts;
- tagged operation-specific result variants rather than a fake common analyzer response;
- model/provider/input mode/sampling/fusion/metric/vector-database/cloud-role reversibility;
- one named Gate-1 comparison at a time;
- Gate-2 adoption of scale mechanisms only after measured need;
- Gate-3 separation of semantic candidates from source-native refinement and editorial decisions.

No shared-contract change is proposed by this design.

---

## 3. Explicit non-goals and hard prohibitions

This design does not authorize or require:

- provider/cloud inference;
- provider transport or credentials;
- network egress;
- protected/archive-media processing;
- model download or model change;
- a real Gate-1 benchmark run;
- winner selection;
- Gate promotion;
- a persistent vector service;
- a queue, scheduler, durable event platform, Drive materializer, proxy lifecycle service, or other Gate-2 mechanism;
- source-native temporal refinement, edit plans, rendering, export, or QC;
- a universal Analyzer payload;
- a second `space_id`, `representation_id`, or compatibility truth model;
- a frozen benchmark task-family taxonomy;
- automatic cross-operation abstraction;
- direct merge to canonical `main`.

Current provider/cloud execution state is:

`PROVIDER_CLOUD_EXECUTION = NOT_AUTHORIZED`

Current real-benchmark personnel state is:

- `CORPUS_AUTHORITY = NOT_ASSIGNED`
- `LABEL_REVIEWER_1 = NOT_ASSIGNED`
- `LABEL_REVIEWER_2 = NOT_ASSIGNED`

These are not blockers for synthetic design/scaffolding. They become hard prerequisites before real Gate-1 preregistration/execution.

---

## 4. Core B′ architecture

Gate 1 uses five layers.

### Layer A — declared comparison contract

Every benchmark instance begins with exactly one declared comparison primitive:

`DECLARED COMPARISON QUESTION`

`+ ESTIMAND`

`+ ONE CHANGED AXIS`

`+ PINNED CONTROLS`

This is the fundamental scientific unit. The implementation must reject a supposedly controlled comparison when more than one material axis is changed without a separate explicitly preregistered design that defines that compound comparison.

No generic benchmark task-family taxonomy is required. Repeated task structures may be factored later only if empirical implementation pressure shows that doing so reduces duplication without erasing scientific distinctions.

### Layer B — canonical descriptor projections

Gate-1 capability and representation descriptors are projections of existing canonical contracts. They may expose Gate-1-specific validation views, but may not define a second compatibility identity.

A descriptor projection may include, as applicable:

- capability revision;
- provider/deployment/trust boundary;
- operation;
- allowed input/output modalities;
- input mode;
- requested model;
- resolved backend or `NOT_OBSERVED`;
- API/runtime revision;
- configuration digest;
- processing/sampling/window profile;
- query/index modality compatibility;
- output type and timing semantics;
- documentation/validation evidence;
- canonical `space_id` reference;
- canonical `representation_id` reference;
- policy eligibility reference.

If a Gate-1 schema needs a field already owned by `CANONICAL_CONTRACTS.md`, it references or projects that field; it does not rename the concept into a competing identity.

### Layer C — operation-specific request/result contracts

Operations remain typed and capability-specific.

The initial design recognizes the inherited operation-result shapes:

- **Embedding** — vector or governed artifact reference, canonical space/representation identity, dimension/dtype/serialization, normalization/metric, input identity and coverage.
- **Observation** — assertion references, evidence modality, supplied-input references, semantic interval if emitted, and no implied embedding membership.
- **Transcription** — text spans, language, ASR provenance, typed timing, and no implicit visual evidence or deterministic transcript truth.
- **Rerank** — candidate identities, rank/score outputs, algorithm/config identity, input-result revision, and no assertion overwrite.

Additional operations require a versioned extension consistent with D14/P-01. Provider family must never imply capability.

A minimal operation-specific adapter seam may be implemented for a same-operation comparison whenever needed. The prohibition is on premature cross-operation universal abstraction, not on adapters themselves.

### Layer D — common canonical benchmark envelope

Different operation payloads share a common benchmark envelope that carries cross-cutting provenance and validity, not fake payload equivalence.

At minimum the envelope records:

- comparison/run/attempt identity;
- exact authority and dependency references;
- exact arm identity;
- request/attempt reference;
- source/query/input identities;
- consumed input coverage;
- raw response artifact reference or governed absence reason;
- per-item omission/error records;
- requested/resolved model identity where applicable;
- configuration digest;
- policy decision reference where applicable;
- measured resource/runtime observations where available;
- judgment/label version references;
- benchmark validity state;
- benchmark outcome state;
- retained failure records.

Provider `PARTIAL` remains a provider status. It does not become benchmark validity, assertion truth, or benchmark success.

### Layer E — deterministic comparison/reporting projection

Reports are rebuildable projections over immutable inputs, judgments, arm outputs, failure records, and frozen comparison rules.

The reporting layer must:

- refuse a winner/outcome claim from an invalid protocol;
- preserve per-arm failures and omissions rather than dropping them;
- expose the primary estimand and its exact calculation;
- report secondary diagnostics separately from the primary decision rule;
- preserve uncertainty and coverage limits;
- record exact threshold/budget/tie/retry rules used;
- keep winner language outside the `benchmark_status` namespace;
- be rebuildable from retained eligible inputs and recipes, or explicitly state when exact rebuildability is unavailable.

A Gate-1 decision may conclude that one arm merits broader study. It must never rewrite source truth, evidence class, representation identity, or provider status.

---

## 5. Comparison eligibility and preregistration boundary

### 5.1 Real Gate-1 execution prerequisite

Real Gate-1 execution requires a future terminal, validity-bearing Gate-0 result/receipt or an explicit later owner authorization changing that prerequisite.

The current Gate-0 continuation base `865c55c30147eb5320a80b70344f6201f98332f8` is explicitly **not** the Gate-1 dependency binding.

Current dependency state:

`PARKED_UPSTREAM_DEPENDENCY — EXACT_GATE0_TERMINAL_EVIDENCE_SHA_NOT_YET_AVAILABLE`

When eligible Gate-0 evidence exists, Gate-1 must bind the exact accepted milestone/receipt SHA. Text such as “valid Gate 0” is insufficient for execution.

### 5.2 Preregistration freeze set

Before any real scored comparison, the preregistration must freeze at least:

1. the declared comparison question;
2. the primary estimand;
3. the one changed axis;
4. all pinned controls;
5. eligible arms and their exact identities/configurations;
6. corpus authority and source-disjoint split identity;
7. query set and query-version digest;
8. judgment protocol, reviewer identities, label/adjudication version;
9. arm capability/operation contracts;
10. experimental unit and matching/pairing rule;
11. primary metric and decision rule;
12. secondary diagnostics and their non-gating status where applicable;
13. invalid-protocol conditions;
14. failure accounting and coverage rules;
15. tie rule;
16. retry policy;
17. threshold/stop/resource budgets;
18. policy eligibility per governed artifact/arm;
19. artifact inventory and retention/rebuildability expectations;
20. exact upstream dependency SHAs;
21. owner approval reference.

Gate-0 numeric thresholds are not inherited as Gate-1 thresholds. Every Gate-1 comparison freezes its own decision rule before execution.

### 5.3 One changed axis

The changed axis may be, for example:

- representation/model within the same operation;
- window/sampling profile;
- stronger baseline;
- modality;
- fusion/reranking method;
- provider capability;
- exact-vs-ANN indexing strategy;
- another separately approved capability axis.

The implementation must make the changed axis machine-visible and validate pinned controls. A compound comparison is not forbidden forever, but it requires an explicitly different preregistered design and cannot masquerade as a one-axis comparison.

---

## 6. Same-operation and cross-operation comparisons

No first real Gate-1 question is frozen by this design.

The current scientific default is:

**prefer a same-operation-class comparison first** because it isolates one uncertainty and minimizes causal ambiguity.

Examples include two compatible embedding representations, two sampling profiles for the same retrieval operation, or exact scoring versus ANN for the same eligible representation space.

Cross-operation comparisons remain possible only as separately preregistered experiments when the owner research question and evidence justify them. A cross-operation comparison must define a scientifically coherent common estimand and must not rely on a universal payload abstraction.

Cross-operation shared code should be introduced only after actual eligible operation classes demonstrate repeated invariant behavior worth factoring. Common provenance/policy/judgment envelopes are already inherited and do not count as a new cross-operation service abstraction.

---

## 7. Representation compatibility rules

Canonical `space_id` and `representation_id` semantics are authoritative.

Gate 1 must never infer compatibility from:

- equal vector dimension;
- matching provider family;
- similar model names;
- identical serialization shape;
- a shared vector database collection;
- a UI or provider identifier.

For direct vector-space comparison/search, compatible query/index encoders and the full canonical space definition must match according to existing contract semantics.

A changed model/weights resolution, processor, instruction set, preprocessing, pooling, runtime/quantization behavior, dimension, dtype, normalization, or metric creates a different space unless canonical evidence explicitly establishes compatibility.

Changed window/sampling provenance creates a distinct representation identity even when the abstract space is unchanged.

Mixed-space scoring/search is refused unless a separately preregistered cross-space comparison protocol defines a valid common estimand without pretending the vectors share one compatibility identity.

---

## 8. Provider/cloud boundary

Provider-neutral descriptors are permitted because they are inherited conceptual contracts. Provider execution is not.

During the current synthetic phase:

- provider/cloud arms are non-executable;
- provider credentials are absent and must not be introduced;
- no network client is required by the synthetic harness;
- runtime/account eligibility, exact backend resolution, retention, quality, cost, undocumented modality limits, and provider-specific behavior remain `NOT_OBSERVED` unless later separately authorized and measured.

Future provider execution requires, at minimum:

- explicit owner authorization;
- an effective exact `ALLOW` policy decision;
- current capability/endpoint validation;
- exact governed input/egress manifest;
- requested and resolved model/backend provenance;
- retention/usage/resource evidence appropriate to the comparison.

Local failure never grants cloud fallback authority.

---

## 9. ANN / vector indexing boundary

ANN/vector indexing is not globally forbidden to Gate 1, but it is not a default Gate-1 dependency.

Gate 1 may later compare exact scoring with an ANN/vector-index strategy as a separately preregistered named comparison when:

- the research question is explicitly about that axis;
- the representation space and all other controls are pinned;
- benchmark validity does not depend on adopting a persistent service;
- current authority permits the comparison.

For current synthetic preparation, exact/local deterministic comparison machinery is preferred unless the approved comparison itself is ANN-focused.

The following remain Gate-2 evidence-gated adoption decisions:

- persistent vector service adoption;
- archive-scale vector persistence as an operational dependency;
- durable queue/scheduler coupling;
- recovery/lease/backoff infrastructure;
- production-scale indexing topology.

A positive Gate-1 ANN benchmark does not itself authorize production persistence/service adoption.

---

## 10. Synthetic design and fail-closed behavior

The synthetic harness exists to prove that the Gate-1 protocol machinery can distinguish valid comparisons from invalid ones before any real benchmark authority is exercised.

Synthetic execution must be local-only and deterministic. It must not require a provider, model download, protected media, or network egress.

The harness should use deterministic mock arms and small synthetic fixtures sufficient to exercise comparison validity, provenance, failure accounting, and report rebuilding. Mock behavior must be clearly marked synthetic and must never be presented as model/provider evidence.

Gold/judgment information must be structurally unavailable to ranking/arm code except through the evaluation stage. A report may consume judgments; an arm may not.

---

## 11. Maturity semantics

### `M1_CONTRACTED` — current

Gate-1 scope, authority, canonical contract bindings, and high-level architecture exist, but implementation scaffolding has not yet earned readiness.

### `M2_SCAFFOLDED`

M2 is earned only when approved Gate-1 contract/schema/harness scaffolding exists and is demonstrably fail-closed.

### `M3_SYNTHETIC_READY`

M3 is earned only when the synthetic protocol can be deterministically exercised, invalid cases are rejected, provenance/rebuildability is verified, and no real benchmark outcome or winner is implied.

Neither design completion nor code existence alone advances maturity.

---

## 12. Proposed M2 acceptance matrix

This matrix is **proposed for freeze by owner approval of this written specification**. It is not implementation evidence.

All rows must pass before claiming `M2_SCAFFOLDED`.

| ID | Required evidence | Why it is required |
| --- | --- | --- |
| M2-01 | Gate-1 contract/schema namespace exists without modifying canonical shared contracts. | Preserves ownership and prevents a second truth model. |
| M2-02 | A machine-readable per-comparison schema requires question, estimand, changed axis, pinned controls, arm identities, metric/decision rule, validity rules, dependency refs, and policy eligibility fields. | Makes scientific comparison structure explicit before execution. |
| M2-03 | Descriptor schemas are demonstrable projections/references of canonical `space_id`, `representation_id`, identity, policy, evidence, and status semantics; no rival compatibility identifier exists. | Enforces B′ and D17/P-04. |
| M2-04 | Operation-specific result contracts exist at least for every operation used by the synthetic fixtures, with a common benchmark envelope separate from operation payloads. | Enforces D14/P-01 without overbuilding unused operations. |
| M2-05 | A comparison-eligibility validator fails closed on missing required controls, an invalid dependency state for the selected execution mode, incompatible representation use, invalid policy eligibility, or malformed provenance. Synthetic mode must explicitly represent `EXACT_GATE0_TERMINAL_EVIDENCE_SHA_NOT_YET_AVAILABLE` as a parked real-execution dependency while still allowing synthetic validation; real-execution mode must refuse to proceed without the eligible exact Gate-0 SHA. | Prevents accidental real scored execution from incomplete contracts without falsely making Gate-0 terminal evidence a prerequisite for synthetic scaffolding. |
| M2-06 | Synthetic mode has no provider/network/model-download dependency and has an explicit zero-egress boundary. | Preserves current authorization. |
| M2-07 | Ranking/arm interfaces have no gold/judgment input path; evaluation consumes judgments only after candidate production. | Prevents label leakage. |
| M2-08 | Reporting schema keeps `benchmark_status` separate from winner/conclusion text and prevents `PASS` when validity is false. | Preserves namespaced status semantics. |
| M2-09 | Artifact/run identities and rebuild recipe references are present for all synthetic outputs, including failures/omissions. | Makes projections attributable and rebuildable. |
| M2-10 | Static/deterministic verifier can validate the complete synthetic artifact set and fail closed on unexpected/missing required artifacts. | Establishes a trustworthy scaffold boundary before broader synthetic certification. |

M2 does not require real corpus authority, reviewers, Gate-0 terminal evidence, provider access, or real models.

---

## 13. Proposed M3 acceptance matrix

This matrix is **proposed for freeze by owner approval of this written specification**. It defines later synthetic certification, not implementation tasks by itself.

All rows must pass before claiming `M3_SYNTHETIC_READY`.

### 13.1 Valid synthetic cases

| ID | Synthetic case | Required result |
| --- | --- | --- |
| M3-V01 | Same-operation comparison with exactly one changed axis and all controls pinned. | `benchmark_status=VALID` before outcome calculation; deterministic report produced. |
| M3-V02 | Exactly tied arms under the preregistered tie rule. | Stable deterministic ordering/conclusion; no fabricated superiority. |
| M3-V03 | Arm returns explicit partial coverage/omissions. | Partial records retained; missing coverage visible; no silent row dropping; PASS only if preregistered rules permit and validity remains intact. |
| M3-V04 | Valid quality failure under a frozen protocol. | Run remains valid negative evidence and yields FAIL/negative conclusion rather than INVALID_PROTOCOL. |
| M3-V05 | Valid resource/operability failure under a frozen protocol. | Failure retained as attributable negative evidence; no post-hoc arm/config mutation. |
| M3-V06 | Complete retained inputs and recipes rebuilt twice. | Identity-relevant outputs/report digests match under declared deterministic normalization; volatile runtime observations are not mistaken for identity fields. |
| M3-V07 | Retention removes a rebuild-required artifact while preserving permitted tombstone/provenance. | Exact rebuildability claim is refused; provenance remains; no secret/locator leakage is introduced by the tombstone. |

### 13.2 Invalid synthetic cases

Each case below must be rejected as `INVALID_PROTOCOL` or equivalent fail-closed pre-execution invalidity, and must not produce a winner/PASS claim.

| ID | Invalid condition | Rationale |
| --- | --- | --- |
| M3-I01 | More than one material changed axis while claiming a one-axis comparison. | Violates the approved comparison primitive. |
| M3-I02 | Required pinned control absent or differs silently between arms. | Breaks causal interpretability. |
| M3-I03 | Corpus/split provenance violates the frozen source-disjointness rule or another preregistered non-leakage grouping constraint. | Prevents source leakage without imposing an unapproved universal match-group policy. |
| M3-I04 | Gold/judgment data reaches ranking/arm code or candidate production is conditioned on labels. | Invalid label leakage. |
| M3-I05 | Mixed/incompatible canonical spaces are searched/scored as if compatible without a separately preregistered cross-space protocol. | Enforces canonical compatibility semantics. |
| M3-I06 | Required identity/provenance/run/config digest fields are missing or inconsistent. | Prevents unattributable comparison results. |
| M3-I07 | A governed arm/artifact lacks an effective eligible policy decision, or policy is denied/expired/revoked for the attempted action. | Enforces fail-closed policy semantics. |
| M3-I08 | A provider-shaped synthetic record claims a resolved backend/runtime observation that was not actually observed. | Prevents synthetic data from upgrading `NOT_OBSERVED`. |
| M3-I09 | Threshold, metric, arm configuration, tie rule, retry rule, or changed axis is modified inside a frozen synthetic run. | Prevents post-hoc protocol mutation. |
| M3-I10 | Report attempts `PASS`/winner conclusion while benchmark validity is false or required failure/coverage records are missing. | Prevents invalid promotion logic. |

### 13.3 Determinism requirements

At M3, repeated execution from identical synthetic inputs and frozen configuration must produce identical:

- candidate identities and eligibility;
- coverage accounting;
- rank ordering under the declared tie rule;
- primary estimand value;
- benchmark validity/outcome state;
- identity-relevant artifact/report digests after documented normalization.

Measured wall-clock/resource observations may vary and must remain recorded as observations rather than identity inputs unless a later protocol explicitly says otherwise.

### 13.4 M3 evidence boundary

An M3 receipt must explicitly state:

- all real model/provider quality/cost/runtime claims remain `NOT_OBSERVED` unless separately measured under authority;
- no winner exists;
- no real corpus was scored;
- no provider/cloud execution occurred;
- no Gate promotion occurred.

---

## 14. Artifact and schema design boundaries

A later implementation plan may propose Gate-local paths such as:

- `schemas/gate1/` for Gate-1 projection/experiment schemas;
- `config/gate1/` for synthetic/default Gate-1 configuration;
- `src/gate1/` for Gate-1 harness code;
- `tests/gate1/` for synthetic fixtures/tests;
- `docs/gates/gate1/` for Gate-local state/receipts;
- `docs/agent-runs/<run_id>/` where governing execution protocol requires durable lane evidence.

These paths are design targets only. This specification does not create them.

The later plan must keep shared contract ownership outside Gate-1 implementation and must not rewrite `CANONICAL_CONTRACTS.md` merely to make implementation convenient.

---

## 15. Error and failure semantics

Gate 1 distinguishes at least:

- **invalid protocol** — identity/policy/provenance/leakage/comparison-definition failure; no PASS/winner is permitted;
- **valid quality failure** — protocol valid, quality rule not met; negative evidence is retained;
- **valid resource/operability failure** — protocol valid, resource rule not met; negative evidence is retained;
- **partial provider/arm output** — omissions are first-class records; benchmark treatment follows the frozen preregistration;
- **technical execution failure** — attempt fails and is retained; retry only if the preregistered retry rule permits it;
- **authorization failure** — action is denied before dispatch and cannot be reclassified as a quality result.

A run may never silently change arms, thresholds, models, windows, metrics, or retry rules to rescue an outcome.

---

## 16. Reporting and decision semantics

`benchmark_status` retains the canonical namespace. Gate 1 must not invent values such as `WINNER`, `PROMOTED`, or `SELECTED` inside that status field.

A decision/report may state, outside that namespace:

- arm A merits broader study;
- no arm demonstrated a meaningful advantage under the preregistered estimand;
- the comparison was invalid;
- the comparison produced valid negative evidence;
- evidence is insufficient because coverage/uncertainty limits prevent a supported conclusion.

Any broader-study recommendation must cite:

- exact comparison/run identity;
- validity result;
- primary estimand and rule;
- relevant resource/failure evidence;
- policy boundary;
- exact arm/config identities;
- applicable upstream dependency SHA;
- owner decision/approval if promotion-like action is later requested.

No automatic Gate promotion exists.

---

## 17. Rejected alternatives and reconsideration triggers

### R1 — universal Analyzer/adapter payload across capability classes

**Rejected.** It violates D14/P-01 and erases operation-specific evidence semantics.

**Reconsideration trigger:** none within current shared contracts. Reintroducing it requires an explicit shared-contract architecture amendment.

### R2 — a second Gate-1 `space_id`/`representation_id` compatibility system

**Rejected.** Canonical compatibility semantics are already frozen.

**Reconsideration trigger:** only an explicit accepted change to the canonical contracts.

### R3 — frozen benchmark task-family taxonomy

**Rejected now.** The scientific primitive is per-comparison question/estimand/changed-axis/pinned-controls.

**Reconsideration trigger:** multiple implemented comparisons demonstrate stable repeated structure where a taxonomy reduces duplication without changing estimands or evidence semantics.

### R4 — cross-operation universal abstraction before eligible operation classes exist

**Rejected now.** Common envelopes are inherited; additional shared service abstractions must be earned.

**Reconsideration trigger:** at least two eligible operation classes exhibit duplicated invariant behavior that can be factored without normalizing away capability distinctions.

### R5 — capability-specific harnesses normalized only at report time

**Rejected.** Provenance, validity, failure, and policy constraints must be enforced before/report-throughout execution, not reconstructed after the fact.

**Reconsideration trigger:** none unless the canonical provenance/evidence architecture changes.

### R6 — persistent vector service as default Gate-1 architecture

**Rejected.** Gate 1 may benchmark ANN/index strategies, but production persistence/service adoption is Gate-2 evidence-gated.

**Reconsideration trigger:** a measured capacity/recovery deficit and the appropriate Gate-2 decision.

### R7 — provider/cloud arm now

**Parked, not rejected forever.**

**Reconsideration trigger:** explicit owner authorization plus exact effective policy eligibility, current capability validation, and all required runtime/retention/provenance conditions.

### R8 — binding Gate 1 to Gate-0 continuation base `865c55c…`

**Rejected.** It is not a terminal validity-bearing Gate-0 result.

**Reconsideration trigger:** none for that SHA. Gate 1 instead binds a future eligible terminal Gate-0 result/receipt SHA.

---

## 18. Remaining parked questions and blockers

The following remain intentionally unresolved because current authority does not justify freezing them yet:

1. **Exact first real Gate-1 comparison question** — parked until eligible Gate-0 terminal evidence/failure attribution and the owner research question exist.
2. **Exact Gate-0 dependency SHA** — parked as `EXACT_GATE0_TERMINAL_EVIDENCE_SHA_NOT_YET_AVAILABLE`.
3. **Corpus authority** — `NOT_ASSIGNED` until real preregistration preparation.
4. **Two label reviewers** — `NOT_ASSIGNED` until real preregistration preparation.
5. **Provider/cloud arms** — not executable under portfolio-v1 current authorization.
6. **Real local model arm identities** — not selected here; model download/change remains unauthorized.
7. **Cross-operation comparison need** — not demonstrated.
8. **ANN comparison need** — permitted in principle but not selected as the first question.

None of these blocks implementation planning for synthetic M2/M3 scaffolding after the owner approves this written specification.

---

## 19. Design-to-implementation planning boundary

This design specification authorizes no implementation by itself.

After owner review and explicit approval of this written specification, the next permitted step is a separate Superpowers `writing-plans` task that converts this approved design into executable implementation tasks.

That implementation plan must:

- bind the exact approved spec commit SHA;
- preserve current `origin/main` and Gate-controller authority references or explicitly reconcile legitimate advancement;
- use test-driven development for behavior changes;
- create no provider/cloud/network/model/protected-media execution path;
- preserve exclusive writer ownership and parent-only integration;
- define exact M2 then M3 verification tasks from the acceptance matrices above;
- stop before any real Gate-1 benchmark execution.

Implementation must not begin merely because the plan exists. Execution requires the separate authority applicable at that later step.

---

## 20. Final design verdict

Subject to owner approval of this written specification:

**GATE1_B_PRIME_DESIGN_READY_FOR_IMPLEMENTATION_PLANNING**

with these boundaries:

- current maturity remains `M1_CONTRACTED`;
- no Gate-1 benchmark/winner evidence exists;
- no provider/cloud execution is authorized;
- no real corpus/reviewers are assigned;
- no terminal Gate-0 evidence SHA is yet bindable;
- no shared-contract modification is proposed;
- synthetic M2/M3 scaffolding may be planned only after explicit approval of this written specification.
