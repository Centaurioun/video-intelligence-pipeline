# Post-cleanup product evidence and next-task decision packet

**Date:** 2026-11-23
**Status:** `DOCS_ONLY / DECISION_PACKET / NOT_IMPLEMENTATION_AUTHORITY`
**Canonical main observed:** `841d39ed6c92f678ef02c451c785a44032b7c56b`
**Purpose:** Reconcile the seven proposed work areas with current source and recorded acceptance evidence, then identify the smallest evidence-backed next step toward a useful, human-editable multi-source Reels workflow.

This document does not modify the charter, adopt an architecture, authorize source-media access, run a model/provider, open a project in an NLE, enable rendering/export, or promote a Gate. The older [seven-block roadmap](16_2026-11-23_PROJECT_COMPLETION_GAP_ANALYSIS_AND_ROADMAP.md) remains a proposal and a useful historical comparison; it is not implementation authority.

## 1. Current integration and evidence anchor

The fetched repository `main` and `origin/main` were observed at `841d39ed6c92f678ef02c451c785a44032b7c56b`, the merge commit for PR #321. The prior portfolio readback recorded:

| PR | Current disposition | Verified merge/close facts |
|---|---|---|
| #319 | Merged | Merge commit `7d6d83753ef3a16064b5b3eed90bf1483b172019` |
| #320 | Merged | Merge commit `f8a5f4eb37c27fb950aa4e352c20526f5be7b5bc` |
| #321 | Merged | Merge commit `841d39ed6c92f678ef02c451c785a44032b7c56b` |
| #182 | Closed, not merged | Original work preserved and compared byte-identically on current `main` |
| #231 | Closed, not merged | All seven original documents preserved and compared byte-identically on current `main` |
| #274 | Open; `HOLD / PRIVACY_AUTHORITY_REQUIRED` | Keep open; no content/preservation action in this cycle |

These are repository integration dispositions, not product completion. In particular, #274's rights basis, participant consent, source and derived-data processing/redistribution authority, retention period and access boundary remain `NOT_OBSERVED`. No media or per-video records were accessed for this reconciliation.

### Gate status carried forward from current handoff

The current handoff records these Gate-local states; this documentation does not change them:

| Gate | Current recorded state | Boundary |
|---|---|---|
| Gate 0 | `M3_SYNTHETIC_READY`; T00–T11 synthetic implementation complete. Stage B remains `NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`; revised C² plan awaits Owner approval. | No Gate promotion. Real execution and the signed live hostname probe are not authorized by this record. |
| Gate 1 | `M3_SYNTHETIC_READY`; certified synthetic candidate `2db80cdc666ef28e00e078db53d107b00a2bd41c`; frontier `PARKED_UPSTREAM_DEPENDENCY`. | Real benchmark, model, provider, and winner evidence `NOT_OBSERVED`; no real benchmark authorization. |
| Gate 2 | `M3_SYNTHETIC_READY`; certified synthetic candidate `88bff2e1be00bf3717a48c00a3529cabce3d16b5`; frontier `PARKED_UPSTREAM_DEPENDENCY`. | Real reliability/scale deficit `NOT_OBSERVED`; M4 `NOT AUTHORIZED / NOT READY`; no archive-scale claim. |
| Gate 3 | `M1_CONTRACTED`; accepted bounded local synthetic functional prototype. | Real/protected editing, human editorial decisions, production/export and QC `NOT_OBSERVED` and unauthorized; no promotion. |

Gate evidence is as recorded in `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §§1, 4 and the Gate-local receipts it cites. A synthetic maturity label is not evidence of authentic archive behavior.

## 2. Seven-block source and evidence reconciliation

The status labels below apply to the named surface, not to an entire future Gate or product outcome. `IMPLEMENTED_AND_TESTED_SYNTHETIC` means only the cited generated-fixture path is exercised. Real-media quality, rights, and human acceptance remain separately classified.

| Block | Classification | Current source and recorded evidence | Missing outcome / dependency |
|---|---|---|---|
| 1. Integration, handoff, PR hygiene | `IMPLEMENTED_AND_TESTED_SYNTHETIC` for the M0–M8 integration workflow; current handoff refresh is this docs-only candidate. | PR #319–#321 integration and #182/#231 closure are recorded above. The M0–M8 synthetic workflow and its acceptance are summarized in the older roadmap; the present cycle reconciles subsequent PR dispositions. | Keep the global handoff aligned after review/merge of this documentation candidate. #274 stays held. No product implementation follows from PR closure. |
| 2. Authentic retrieval, models, and media evidence | `IMPLEMENTED_AND_TESTED_SYNTHETIC` for generated retrieval/refinement; `BLOCKED_BY_OWNER_AUTHORITY` for authentic media/model execution. | `src/vip_fvs/cli_reels_journey.py` enforces `synthetic_only`, uses generated sources/fake semantic runtime, and keeps export disabled. Authentic real-source preparation has a separate authorization path. The roadmap states authentic multi-source relevance and utility remain `NOT_OBSERVED`. | A bounded rights/consent-cleared source set, retention/access terms, local runtime/model identity and explicit media/model execution scope are needed before a pilot. No provider/cloud egress is implied. |
| 3. AI diagnostics and human ground truth | `DESIGN_ONLY` for the prospective 5+5 diagnostic; `BLOCKED_BY_OWNER_AUTHORITY` for any governed real-data/provider study. | Owner direction and the roadmap preserve the 5 ChatGPT + 5 Gemini idea as a design target, not execution. The historical 177 judgments remain pending under two-human review/adjudication; AI consensus is not accepted ground truth. | Decide whether the optional diagnostic is needed at all; separately settle data/image scope, provider egress, blind packet, budget, reviewer protocol and acceptance. Product work need not wait on this optional study if its own dependencies are met. |
| 4. Timeline interchange and NLE editability | `IMPLEMENTED_AND_TESTED_SYNTHETIC` for internal exact-rational interchange serialization; `SOURCE_PRESENT_UNVERIFIED` for the intended external-editor outcome. | `src/vip_fvs/timeline_interchange.py` builds a bounded interchange representation. `tests/vip_fvs/integration/test_proposal_interchange_roundtrip.py` asserts roundtrip and explicitly expects `external_nle_import == "NOT_OBSERVED"`. | Select target NLE/version and interchange format; verify the actual library/tool, source relinking and editability. A JSON roundtrip does not prove an NLE opened the project. Real-media NLE testing needs separately authorized media/app scope. |
| 5. Gate-3 decisions, human approval, render/QC | `IMPLEMENTED_AND_TESTED_SYNTHETIC` for nonbinding proposals and synthetic decisions; `BLOCKED_BY_OWNER_AUTHORITY` for real approval/render/QC. | `src/vip_fvs/reels_contracts.py` fixes proposal export eligibility to false; the M0–M8 journey marks artifacts synthetic-only and external NLE import `NOT_OBSERVED`. Current Gate 3 remains `M1_CONTRACTED`. | Human approval must be a distinct event with the governing evidence and authority. Real render/export and technical/visual/audio QC require separate explicit authorization and must not be inferred from a synthetic proposal or NLE interchange. |
| 6. Archive-scale reliability | `NOT_IMPLEMENTED` for measured authentic archive-scale acceptance; `BLOCKED_BY_OWNER_AUTHORITY` for a real archive workload. | The roadmap reports no authentic 400-hour throughput, latency, resource, recovery or incremental-update evidence. Existing synthetic readiness does not establish those properties. | First obtain authorized representative workload and success envelopes; measure before selecting scaling infrastructure. No ANN/vector database/sharding work is justified by archive size alone. |
| 7. UX, rights, maintainability | `DESIGN_ONLY` for UX prototype/design to implemented app; `BLOCKED_BY_OWNER_AUTHORITY` for unresolved #274 rights/consent; `SOURCE_PRESENT_UNVERIFIED` for current maintainability remediation. | Figma v1.4 synthetic prototype QA is recorded separately and is not frontend implementation. #274 remains open and held. CodeScene debt is tracked under Issue #312; that record is not blanket refactor authority. | Frontend adoption/design approval is separate. Resolve rights/consent/access/retention for any authentic research use. Reassess a bounded CodeScene hotspot only with a demonstrated behavior/maintainability task and scoped tests. |

### End-to-end chain

| Step | Classification | Evidence boundary |
|---|---|---|
| Natural-language request | `IMPLEMENTED_AND_TESTED_SYNTHETIC` | Query input and generated fake-runtime path exist; semantic usefulness on authentic footage is not established. |
| Multi-source useful moments | `IMPLEMENTED_AND_TESTED_SYNTHETIC` for generated fixtures; `BLOCKED_BY_OWNER_AUTHORITY` for authentic sources | Tests preserve multiple source occurrences; no authentic multi-source relevance evaluation was run here. |
| Distinct Reels drafts | `IMPLEMENTED_AND_TESTED_SYNTHETIC` | Generated variants have distinct signatures/source occurrences; these are proposals, not accepted edits. |
| Source-native PTS validation | `IMPLEMENTED_AND_TESTED_SYNTHETIC` for generated timing contracts; `BLOCKED_BY_OWNER_AUTHORITY` for new authentic pilot evidence | Exact rational/tick machinery exists. Do not derive VFR frame positions from nominal FPS or elevate semantic timestamps to cut boundaries. |
| Human-editable NLE project | `SOURCE_PRESENT_UNVERIFIED` | Internal/OTIO-like output round-trips synthetically; selected NLE import, relinking and human editability are `NOT_OBSERVED`. |
| Human approval, render and QC | `BLOCKED_BY_OWNER_AUTHORITY` | Synthetic decisions are not human approval. Real export and QC require independent authority and evidence. |

No additional synthetic code task was proven missing and dependency-ready by this inspection. The existing generated M0–M8 journey already spans the candidate workflow shape. Adding another synthetic variant, new indexing system or exporter without an observed gap would duplicate coverage or make an unapproved design choice.

## 3. One prioritized next task

### Priority: `BOUNDED_PRODUCT_VALIDATION_PILOT_DESIGN`

**Why this first:** the source already contains an end-to-end synthetic workflow, while the load-bearing gaps are authentic relevance, source-native evidence on selected sources, human utility judgments and an actual editable target-NLE handoff. Those claims cannot be closed by more fake-embedding tests. A compact protocol makes the prerequisites and eventual acceptance observable before any data or model operation.

This is **planning/documentation only**, not an implementation or execution grant. The Owner previously expressed a possible small first sample of about 15–20 videos; record that only as a planning preference, not permission to access or process them. Do not choose unresolved values for the Owner. The protocol should leave each item explicitly pending until the Owner supplies or approves it:

1. Source set and rights basis; participant consent where applicable; whether derived data may be created; retention, deletion and access boundary.
2. Exact local model/runtime and configuration; whether weights already exist locally; explicit no-egress boundary or any separately considered provider scope.
3. Query/task set and candidate-utility rubric. Draft a candidate query set that spans Owner-selected performing-arts intents, then freeze the exact wording before seeing retrieval results. Record human reviewer roles, blind/repeat policy if any, uncertainty/disagreement handling, and predeclared success/failure measures.
4. Source/stream identity and revision, source-native PTS/timebase evidence, and evidence capture rules for each selected moment.
5. Target NLE and version or interchange target, intended editable operations, relinking requirements and a bounded synthetic then authentic acceptance sequence.
6. Stop conditions, resource/budget cap, artifact retention and a rule that model proposals do not approve edits or enable export.

**Acceptance criteria for the protocol packet:** each required input has an owner, evidence field, allowed values or an explicit unresolved marker; the pilot boundary is small and fixed only after Owner input; acceptance measures are defined before observation; authentic media/model/NLE execution is explicitly marked `NOT_AUTHORIZED` until separately granted; the protocol states what its evidence cannot prove; and a later execution request can name exact source, runtime, target NLE, retention, egress and review scope without reopening architecture choices.

### Proposed evaluation structure for Owner review

This is a proposal to make the decision packet testable; unresolved decisions remain pending.

| Question | Candidate evidence to record | Must be set before observation |
|---|---|---|
| Were the retrieved moments useful for the written natural-language request? | For each query and source occurrence: relevant/not relevant/uncertain, rank, why rejected, and whether the moment supports the requested editorial intent. | Query wording, judgment rubric, reviewer roles, uncertainty/adjudication rule, minimum useful coverage. |
| Are the Reels drafts materially different and each worth considering? | Source/occurrence coverage, order, clip overlap, repeated moments, duration envelope, and independent human utility rating for each proposal. Distinctness is not inferred from different IDs alone. | Minimum number of alternatives, definition of material difference, minimum utility, and handling when fewer candidates qualify. |
| Are suggested moments safe to refine into edits? | Source occurrence/revision, selected stream, integer PTS/timebase/frame evidence, proposed interval and context, plus the reason for any refusal. Semantic timestamps remain candidate evidence. | Required source-native evidence fields, allowed tolerances and fail-closed cases; no nominal-FPS conversion for VFR. |
| Can an editor use the handoff? | Target NLE/version; project opens, sources relink to the intended occurrence, clips can be moved/trimmed/reordered, and timing remains bound to the source evidence. | Application/version, interchange format, test media scope and an explicit observable acceptance checklist. |
| What constitutes success or stop? | Per-query usefulness, proposal-level editor utility, source-native timing integrity, NLE editability, errors and stop events. Report denominators and uncertainty. | Numeric or categorical pass/fail thresholds, minimum coverage, budget/runtime limit and stop conditions. Do not infer or invent these thresholds. |

For source selection, the Owner should approve the exact set and inclusion rationale before any access. The packet may propose stratifying across a small number of Owner-selected dimensions (for example, performance type, capture condition, and source timing characteristics), but must not enumerate or inspect archive contents to choose examples. If the Owner confirms the prior 15–20-video preference, fix the final count and selection method in the separate execution grant. A pilot result applies only to the selected set and queries; it does not establish archive-wide quality or scale.

**Authority not needed to prepare this packet:** repository/document inspection and synthetic source-code review.

**Separate authority required before execution:** opening/processing authentic media, acquiring/loading model weights, provider/cloud calls or egress, collecting human evaluations, opening an authentic project in an NLE, rendering/exporting, any rights-sensitive redistribution, or Gate promotion.

### Rejected or deferred alternatives

- **Add more fake retrieval/proposal code:** rejected for now because generated M0–M8 code/tests already cover the workflow shape and no unmet synthetic behavior was demonstrated.
- **Pick an NLE or serialization format now:** deferred because compatibility need and Owner target/version are not observed; implementation would bake in an unsupported choice.
- **Build a new index or archive-scale architecture:** deferred until a rights-cleared workload produces a measured quality/performance/recovery bottleneck.
- **Run the 5+5 AI diagnostic:** optional and deferred; it is not human ground truth or a prerequisite for the first bounded product evaluation.
- **Direct render/export:** not part of the next task; it has separate human approval, authority, timing and QC dependencies.

**Reconsideration triggers:** Owner names the target NLE/format; rights/consent and retention evidence is supplied; local runtime/model scope is explicit; an authorized pilot yields measured retrieval/editorial outcomes; or synthetic tests expose a concrete contract defect not already covered by M0–M8.

## 4. Owner decisions and next action

1. Confirm the bounded pilot source set and its rights/consent/derived-data/retention terms.
2. Confirm whether the first pilot is local-only and identify an already-available model/runtime, without downloading or loading anything as part of this documentation task.
3. Select the human utility review method and success/failure measures before seeing pilot output.
4. Name a target editor/application/version or defer all NLE compatibility implementation until that choice is made.
5. State whether direct VIP rendering/export is a product requirement; this packet assumes an editable NLE project is sufficient for the first product outcome.

Until those decisions and the exact execution grant exist, work remains limited to documentation, synthetic fixtures, and source-only review. Preserve source immutability, occurrence identity, evidence classes and uncertainty. Do not claim seven-block or product completion, authentic retrieval acceptance, NLE interoperability, export readiness, or Gate promotion.
