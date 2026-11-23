# Bounded Product Validation Pilot — Owner Decision Packet

**Date:** 2026-11-23
**Status:** `PROPOSED / DOCS_ONLY / OWNER_DECISIONS_REQUIRED`
**Design task:** `BOUNDED_PRODUCT_VALIDATION_PILOT_DESIGN`
**Design baseline:** `main@2c2abe518615dd25ea2823d32ec83f8982fb1202`
**Approval boundary:** This packet proposes how a first bounded product validation could be designed. It is not approval to select or open media, load/download a model, use a provider, run an NLE, render/export, modify product code, or promote a Gate.

## 1. Intent, constraints, and design classification

The user outcome is a natural-language request that retrieves useful moments from several performance videos and proposes materially different, source-attributed Reels drafts that a human editor can open and change. Current M0–M8 software covers this journey with generated fixtures and a fake semantic runtime. `test_end_to_end_generated_reels_operator_journey_all_stages` exercises the generated operator journey; `test_end_to_end_m2_to_m3_five_and_ten_variants_and_interchange_bridge` exercises synthetic retrieval-candidate refinement into proposal variants; and `test_five_variant_proposal_set_interchange_otio_and_gate3_roundtrip` checks five-variant synthetic proposal serialization and interchange roundtrips. These tests establish synthetic structure and contracts; they do not establish authentic retrieval usefulness, human preference, or external NLE import. The source and tests keep external NLE import as `NOT_OBSERVED`.

This is a **bounded product-validation design spike and Owner decision packet**. It does not alter system architecture or product interfaces. The task is to specify the smallest evidence that could validate a useful human-editable outcome while keeping unresolved sources, models, formats and thresholds as explicit Owner choices. Product implementation and pilot execution are outside this packet.

### Design assumptions and invariants

- The initial exercise is small and local-first if an authorized, already available model/runtime is suitable. The previously mentioned 15–20-video range is a planning preference only; it is neither a frozen sample nor an access grant.
- The Owner chooses an exact source set after documenting the applicable rights, consent, purpose, processing and retention boundary. The archive must not be enumerated or inspected to construct a sample before authority exists.
- Source files remain immutable. A source occurrence/revision and stream must be identified separately from a content digest or path.
- Semantic time is a retrieval hint. Exact candidate intervals require source-native integer PTS and rational timebase evidence; VFR positions must not be derived from nominal FPS.
- Retrieval relevance, proposal-set usefulness, source-native timing, NLE editability, human approval, render/QC, and Gate promotion are separate claims.
- A missing prerequisite means `HOLD` for that operation. It does not authorize substitution with a different source, model, provider, NLE or threshold.

## 2. Alternatives considered

| Option | Approach | Benefits | Costs and limits | Disposition |
|---|---|---|---|---|
| **A. Bounded local end-to-end pilot with human evaluation** | Freeze a small Owner-approved source set, query/task set and local runtime; evaluate retrieval and proposal utility separately; validate source-native timing; then open one selected editable project in an Owner-selected NLE. | Directly examines the intended user outcome in one traceable sample, while per-stage measures help locate a failure. Keeps the proposed workflow local if the required model is already available and approved. | Requires rights/consent and derived-data decisions, local runtime/model confirmation, two human reviewers, an editor target, and separate authority for authentic NLE testing. One small sample does not generalize to the archive. | **Recommended design target.** No step begins until its exact authority and inputs are recorded. |
| **B. Split retrieval relevance and editor/NLE validation into separate studies** | First study candidate retrieval relevance and human usefulness; only if that passes, prepare and validate an editable project in a later bounded task. | Lower coupling; retrieval failure can stop the sequence before NLE work. Makes study scope and debugging simpler. | Does not test proposal diversity or editor workflow in the first study. A successful retrieval-only result could still fail to produce an editable Reels handoff. | Viable fallback if source, reviewer, runtime or NLE authority cannot be granted together. Each stage needs a separate predeclared packet. |
| **C. AI-assisted 5+5 diagnostic before human evaluation** | Use five ChatGPT and five Gemini sessions to characterize disagreement/uncertainty and direct later human review. | May help prioritize review workload and expose within-family variability. It is an already proposed optional diagnostic direction. | Provider/data egress and service retention require separate authority. The ten sessions are dependent model outputs, not ten independent experts or human gold. AI consensus can share systematic error and cannot establish editor utility. | **Do not use as the first acceptance path.** Consider later only if the Owner approves the exact data/egress scope and keeps human judgments authoritative. |

Option A is recommended because the target claim is end-to-end usefulness and editability. Its measurements must remain separable: a successful NLE import cannot rescue irrelevant moments, and a relevant moment cannot prove that the generated edit plan opens correctly. If dependencies do not permit Option A, choose Option B explicitly. Do not silently downgrade the acceptance claim.

## 3. Proposed stages and authority gates

```mermaid
flowchart TD
    A[Owner supplies source rights, consent, purpose and retention boundary] --> B{Exact source and derived-data scope approved?}
    B -- No / unknown --> H[HOLD: no authentic access or processing]
    B -- Yes --> C[Freeze sample, tasks, runtime, reviewers and thresholds]
    C --> D{Model/runtime and no-egress scope explicitly authorized?}
    D -- No / unknown --> H
    D -- Yes --> E[Authorized bounded retrieval and proposal evaluation]
    E --> F{Identity and source-native PTS evidence complete?}
    F -- No --> X[Stop/refuse affected candidates; preserve reason]
    F -- Yes --> G{NLE target and authentic project-test authority approved?}
    G -- No / unknown --> P[Report retrieval/proposal evidence only; NLE remains NOT_OBSERVED]
    G -- Yes --> I[Bounded NLE import, relink, edit, save/reopen observation]
    I --> J[Owner reviews evidence and records disposition]
    J --> K[No automatic Gate promotion, render/export, or product-complete claim]
```

The diagram describes a possible future sequence, not active authorization. The current packet authorizes none of the execution boxes.

### Stage 0 — design and freeze

1. Decide whether to target Option A or B.
2. Name a pilot owner and evidence custodian; record who can access source and derived artifacts.
3. Complete the Owner decision matrix in §4. Unanswered items remain `PENDING` or `NOT_OBSERVED`; there is no inferred default.
4. Before any outcome is visible, freeze a versioned protocol manifest containing the exact eligible source list or a local-only restricted reference, sampling rule, query/task text, candidate-pool definition, model/runtime/configuration identity, reviewer plan, metric definitions, thresholds, resource cap, stop conditions and retention policy.
5. Record a digest of the frozen protocol and each material input. Sensitive IDs and hashes stay within their approved local access boundary and are not copied to this PR or public reports.

### Stage 1 — retrieval relevance

- Define a set of Owner-selected natural-language tasks that covers the intended performance-arts use without looking at their retrieval results. Freeze exact query text and intent labels.
- Define source/session/occurrence inclusion and how duplicate or related recordings are grouped. Do not treat copies as independent sources.
- Freeze the eligible candidate pool and whether it is complete. If the full pool is not judged, report the result as a bounded judged pool; recall is unavailable unless pool completeness and adjudicated labels are established.
- Judge candidates on a frozen rubric. Keep `STRICT`, `BROAD`, `IRRELEVANT`, `UNCERTAIN` and `UNJUDGED` distinct. `UNJUDGED` is never a negative. Keep relevance separate from editorial usefulness and evidence class.
- Report per-task rank/relevance and coverage (for example P@k, first-relevant rank/MRR and nDCG where their denominators are valid). Show numerators, denominators, missing/unjudged counts, no-positive tasks and uncertainty. Do not collapse them into one “accuracy” number.

### Stage 2 — proposal-set usefulness and variety

Evaluate each query’s returned set as a set, as well as each proposal individually:

- **Task fit:** Does the draft contain moments that serve the frozen request and intended editorial purpose?
- **Individual utility:** Would the editor consider the proposal worth editing, reject it, or modify it? Record why and how substantial the changes would be.
- **Material variety:** Are alternatives editorially different in selected moments, source/occurrence coverage, sequence or pacing, and useful enough to be genuine choices? Different IDs, ordering alone or small clip-boundary changes do not establish meaningful variety.
- **Redundancy:** Which alternatives repeat the same moments or serve the same editorial purpose? Record pairwise overlap/redundancy and reasons.
- **Editability:** Can the editor make the intended trims/reorders in the chosen NLE while retaining source identity and timing? This is separately scored from retrieval relevance.

The protocol must define the eligible number of proposals, what counts as “materially different,” what counts as “useful,” and how many useful nonredundant alternatives are required before results are observed. Those values remain Owner decisions; do not use current synthetic variant counts as real-world acceptance thresholds.

### Stage 3 — human review and adjudication

Recommended human design for a benchmark-like claim:

1. Two independent qualified reviewers score the frozen candidate pool and proposal sets. At least one should be an editor or domain user familiar with the intended Reels workflow; the Owner decides reviewer qualifications and independence.
2. Reviewers do not see retrieval rank/score, model identity where feasible, each other’s labels or AI judgments before submitting their own. Use neutral IDs and randomized presentation where practical.
3. A third reviewer adjudicates disagreements without seeing retrieval rank; preserve original judgments and adjudication separately.
4. The Owner reviews completeness, disagreements, limitations and the predeclared criteria, then records explicit acceptance/rejection of the evidence. Missing reviewers or adjudication means no accepted human-gold claim.

A small repeat subset may estimate reviewer stability, but its size and interpretation need Owner approval. Agreement statistics must account for the label scale and repeated/dependent cases; do not describe model runs or repeated items as independent experts. Any 5+5 AI diagnostic is optional, separately authorized, and may only triage a human queue; it cannot replace the review design above or retroactively repair the prior 177-cell human study.

### Stage 4 — source identity and temporal evidence

For every candidate selected for exact timing, the future authorized run should record at least:

- source revision/content identity and byte count;
- source occurrence ID and whether occurrence identity is proven;
- selected stream index and stream count, including how stream attribution was established;
- source timebase numerator/denominator and exact integer half-open PTS interval;
- observed presentation timestamps used to establish the interval/end point and associated evidence digest;
- context/handle interval and its relationship to the selected core interval;
- distinct target timeline domain/timebase and exact mapping to timeline ticks;
- refusal status and reason when identity, stream, PTS, timebase or precision cannot be established.

Use the measured source presentation timestamps to establish half-open boundaries. Never use `seconds × nominal FPS` to derive VFR frames. A path match, semantic timestamp, synthetic test, or float-converted JSON roundtrip is not proof of source timing. Missing/ambiguous identity or timing evidence fails closed for that candidate; do not choose another stream or infer an endpoint.

### Stage 5 — selected NLE acceptance

The Owner first selects one target editor/application, exact version/build and operating system, plus an interchange format/version and authorized import path. None is selected by current code or by this packet.

In a later separately authorized test, acceptance evidence should cover:

1. The project opens in that exact application/version and imports the declared track/clip structure.
2. If media is moved for the test, relinking resolves the same source revision, bytes, occurrence and stream; matching a path alone is insufficient.
3. Source in/out, half-open duration, context handles, track/order, speed and destination timeline coordinates match the frozen expected values. Compare exact rational/integer values where the format allows; record any rounding or precision limitation.
4. An editor can perform predeclared move, trim and reorder actions; save and reopen the project; and verify the edit remains bound to the expected source evidence.
5. Unsupported fields, missing/stale media, wrong stream, shifted boundary, relink ambiguity, failed save/reopen or lost editability are recorded as a failure/refusal, not an implicit pass.

NLE import/editability acceptance is not rendering or export acceptance. Rendering, publication, technical/visual/audio QC and Gate promotion require separate decisions and authority.

## 4. Owner decision matrix

Every row is unresolved for this proposed pilot unless the Owner supplies an exact, attributable decision and evidence. Prior task-specific authority does not automatically transfer to this pilot or another source.

| Decision | Current evidence/status | Required decision/evidence before execution |
|---|---|---|
| Exact source set and purpose | `NOT_OBSERVED` for this pilot. The user’s possible 15–20-video starting range is only a preference. | Identify exact source revisions and authorized purpose/operations. State who can access them and which inclusion/sampling criteria may be applied. |
| Copyright/source rights | `NOT_OBSERVED` | Identify rights holder/basis, permitted local processing, derived-data creation/use and any redistribution limits for the chosen materials. |
| Participant consent/withdrawal | `NOT_OBSERVED` | Record applicable consent/authorization, covered persons/purpose, limitations and withdrawal status. Do not infer from public/social-media availability. |
| Derived data | `NOT_OBSERVED` | State whether thumbnails, extracted frames, embeddings, indexes, candidate manifests, edit plans and evaluation records may be created, stored, viewed, copied or shared; define each artifact’s access boundary. |
| Retention, access and deletion | `NOT_OBSERVED` | Name permitted storage locations/users, retention deadline, deletion trigger, backup handling and evidence-retention exception if any. |
| Runtime/model/weights | Present suitability and availability are `NOT_OBSERVED`. A prior source-specific model/runtime record is not proof for this pilot. | Identify the exact already-present runtime and model revision/config, or leave blocked. Any asset download/acquisition/loading needs separate explicit authority. |
| Provider/cloud egress | `NOT_OBSERVED`; no egress is authorized here. | Prefer explicit local-only/no-egress for Option A. If considering a provider, separately name service, exact fields/images sent, purpose, retention, cost and rights basis; obtain explicit approval before use. |
| Query/task set and sampling | `PENDING` | Approve task/intent dimensions, exact query-freeze process, source/session/candidate counts, pool rule, duplicate/leakage handling and any repeated tasks. |
| Human reviewers | `PENDING` | Approve reviewer qualifications, number/independence, blinding, third-party adjudication, Owner disposition and repeat/audit process. |
| Metrics and thresholds | `PENDING` | Set coverage/completeness, usefulness, relevance, diversity, timing, reviewer-agreement and failure/stop thresholds before observing outcomes. Specify which metrics are unavailable when their assumptions are unmet. |
| NLE and interchange | `NOT_OBSERVED` | Select exact application/version/build/OS, format/version and test/import path. Do not implement a new adapter until a compatibility requirement and authority are recorded. |
| Budget, duration and stop rules | `PENDING` | Set runtime/resource caps, human review budget, abort conditions and how a partial/failed run is sealed and reported. |
| Render/export/QC/Gate | `NOT_AUTHORIZED` by this packet | Decide separately whether render/export is in product scope; any execution and Gate promotion require later explicit authority. |

Lane A found no evidence that resolves rights, consent, derived-data or retention for the new pilot. It also found that present model/runtime/weight availability is unknown; the historical September local pilot applies to a different source/scope. No protected data or PR #274 content was opened for that finding.

## 5. Frozen acceptance and stop conditions

### Before any authentic execution

The protocol is not execution-ready until all applicable decisions above are complete and the Owner authorizes an exact candidate scope. The freeze must bind:

- source set and permissions;
- evaluation/query/task and candidate-pool versions;
- runtime/model/configuration identity and network boundary;
- reviewer and adjudication procedure;
- utility/relevance definitions, denominators and thresholds;
- source-native timing requirements and NLE application/format;
- runtime/budget/retention/stop conditions.

The report should distinguish `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED` and `EDITORIAL_INFERENCE` assertions. `PENDING`, `BLOCKED` and `NOT_OBSERVED` are statuses, not evidence classes.

### Fail, hold or stop when

- rights, consent, purpose, access, retention or derived-data scope is missing or inconsistent;
- selected source revision or occurrence cannot be proven, or bytes change unexpectedly;
- runtime/model identity is incomplete, weights are absent/unauthorized, or an unapproved network route is attempted;
- a frozen manifest/query/config digest differs, a pool is incomplete but reported as complete, or review is unblinded early;
- reviewer completeness/adjudication is below the Owner’s predeclared rule;
- a candidate lacks selected-stream/source-native PTS evidence, exact timebase mapping or unambiguous half-open end;
- the chosen NLE fails the predeclared import, relink, timing, edit, save or reopen criteria;
- budget, time or retention limit is met.

Preserve a partial result with its denominator, omissions, refusal/stop reason and evidence class. Do not replace sources or queries, extend the budget, tune thresholds, or silently rerun after observing outcomes. A changed source/task/model/NLE scope requires a new versioned approval before execution.

## 6. Acceptance criteria for the design packet

The Owner may accept, revise or reject this design independently from authorizing a run. For the design packet to be ready for that decision, it must:

1. Keep retrieval relevance and proposal-set utility as separate outcomes.
2. State a source sampling and complete-pool rule without inspecting the archive or inventing sample counts.
3. Specify human review, uncertainty, blinding and adjudication; keep AI outputs provisional.
4. Define the exact source identity, stream, timebase, PTS and refusal evidence needed for edit candidates.
5. Define observable target-NLE import/relink/edit/save/reopen checks while leaving the actual editor/version/format to the Owner.
6. Require success/failure thresholds, coverage, reviewer and resource budgets to be frozen before results, without setting unsupported numeric values.
7. Map all rights, consent, derived-data, retention/access, model/runtime and egress decisions to a named authority/evidence field.
8. Separate a later authentic pilot grant from this design review, and leave export, QC and Gate promotion outside scope.

## 7. Decisions requested from the Owner

1. Choose Option A (one bounded end-to-end local pilot) or Option B (split retrieval and NLE validation); keep Option C deferred unless a provider-assisted diagnostic is separately justified.
2. Decide who will identify the exact rights/consent-cleared source set, and whether the earlier 15–20-video preference is still appropriate after that evidence is available.
3. Choose the first human evidence target: retrieval relevance, proposal-set editorial utility, or both in the staged Option A design.
4. Approve reviewer qualifications/independence, blind review, adjudication and whether AI is excluded or used only as separately authorized triage.
5. Name the NLE application/version/format, or explicitly defer NLE compatibility until after retrieval/proposal evidence.
6. Set pre-run acceptance thresholds, resource/budget cap and stop rules.
7. Confirm whether the eventual pilot is local-only. If model assets are not already present and authorized, pause rather than download or substitute.
8. State separately whether rendering/export belongs in the first product outcome. This packet assumes an editable project is sufficient and authorizes no rendering/export.

## 8. Rejected shortcuts and reconsideration triggers

- **Run against any available social-media/public footage:** rejected. Public availability and private repository access do not establish rights, consent or derived-data authority.
- **Use the prior one-video pilot as blanket source authority or model readiness:** rejected. Its exact source, runtime and purpose are task-specific historical evidence.
- **Treat 5+5 AI consensus as gold:** rejected. It is optional provisional diagnostic evidence and needs separate egress/data authority.
- **Accept an OTIO-like JSON roundtrip as NLE validation:** rejected. Current tests intentionally leave external NLE import `NOT_OBSERVED`.
- **Choose thresholds after reviewing outcomes:** rejected. This invites selection bias and changes what the result means.
- **Treat 15–20 videos as approved sample size:** rejected. It is only a prior planning preference; representativeness and exact inclusion are Owner decisions.

Reconsider implementation planning only after the Owner accepts this design, the rights/consent/derived-data and retention fields are evidenced for an exact source set, runtime/model and egress are resolved, reviewers and thresholds are frozen, and the NLE target is selected if the pilot claims editability. A separate execution authorization must still name the exact run scope. This document alone does not satisfy any of those gates.

## Evidence used

- Current product state and proposed roadmap: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `docs/project/16_2026-11-23_PROJECT_COMPLETION_GAP_ANALYSIS_AND_ROADMAP.md`, and merged post-cleanup decision record `docs/project/17_2026-11-23_POST_CLEANUP_PRODUCT_EVIDENCE_AND_NEXT_TASK.md`.
- Retrieval protocol and limits: `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md`; result status: `docs/agent-runs/vip-retrieval-quality-01/RESULTS_SUMMARY.md`.
- AI diagnostic proposal: `docs/superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md`.
- Synthetic retrieval/operator path: `tests/vip_fvs/integration/test_generated_reels_operator_journey.py::test_end_to_end_generated_reels_operator_journey_all_stages` and `src/vip_fvs/cli_reels_journey.py::run_generated_reels_journey` (generated fixtures and fake semantic runtime only).
- Synthetic proposal generation and serialization: `tests/vip_fvs/integration/test_multi_variant_reels_proposals.py::test_end_to_end_m2_to_m3_five_and_ten_variants_and_interchange_bridge` and `tests/vip_fvs/integration/test_proposal_interchange_roundtrip.py::test_five_variant_proposal_set_interchange_otio_and_gate3_roundtrip`.
- Identity/timing/interchange contracts: `src/vip_fvs/reels_contracts.py`, `src/vip_fvs/source_snapshot.py`, `src/vip_fvs/real_source_service.py`, and `src/vip_fvs/timeline_interchange.py`; synthetic checks include `tests/contracts/test_reels_shared_contracts.py::test_editable_timeline_interchange_and_otio_metadata_verification` and `tests/vip_fvs/unit/test_timeline_interchange.py::test_honest_classification_and_otio_verification_states`. These establish generated-contract behavior only; no authentic media or external NLE was exercised.
- Rights/consent/derived-data/retention status: only aggregate, metadata-only finding in `docs/audits/2026-11-23-pr274-metadata-only-preservation.md`. No PR #274 content, source media, per-video records or individual research data were opened or reused.

**Evidence limit:** this protocol design has no authentic-media experiment, human review, model run, NLE import, render, or production result. It is a proposed method awaiting Owner decisions.
