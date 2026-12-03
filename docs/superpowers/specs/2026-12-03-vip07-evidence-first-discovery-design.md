# VIP-07 Evidence-First Discovery — Written Design

**Status:** Draft for independent builder review and Principal Architect adjudication  
**Prepared:** 2026-12-03  
**Authority:** VIP-07-ADR-001 and VIP-07-ADR-001-A authorize this written design and its publication on a dedicated docs-only branch. They do not authorize implementation, evaluation operation, model acquisition/inference/training, protected-media access, native application launch, deployment, merge to `main`, or Gate promotion.

## 1. Decision and intended outcome

Retain Approach A: move VIP from qualified synthetic discovery surfaces toward a useful, local-first video and useful-moment discovery workflow, with one shared retrieval core accessible directly and through MCP, a dedicated visual library, and an independently governed research frontier. Treat operational EmbeddingGemma 2 (EG2) as a separately admitted local runtime profile. Keep synthetic mode explicit and usable for deterministic qualification.

VIP-07 product completion requires a person to query through direct local and independent MCP access, inspect attributable candidate moments in the dedicated visual library, and achieve the predefined held-out human-judged usefulness criterion. The visual library is required for completion, not a conditional add-on. Its real-runtime path must have a verified process/startup boundary; if that boundary or its authority dependency is unresolved, P3 and the product milestone remain incomplete while independent CLI/MCP and research work can proceed. A passing synthetic path establishes interface behavior, not usefulness. Visual-reference queries remain conditional studies unless the Architect promotes them to a required acceptance capability.

Editing, montage, NLE interchange, rendering, and export remain deferred. The design does not prescribe a new vector database, model migration, pose classifier, fine-tuned checkpoint, provider, or autonomous-agent framework.

## 2. Verified reference state

Repository identity and commit identities below were independently checked through GitHub on 2026-12-03. These are immutable design references, not authorization to merge or execute.

| Reference | Verified identity/state | Use in this design |
|---|---|---|
| Canonical `main` | `92788977033515770c58444592dbcc65fde31ae6`; tree `c668bf26103a7129c32afcf8ba5743942067e083` | Current governance, docs, research pack, project handoff |
| Accepted VIP-06 product candidate | `8fcae9665f34b6952899a730fd8c4567516f1f2a`; tree `87e5c9b3654ff61d2e4f3d91c9e02e335b36aa23` | Product implementation reference; not selected by itself as next base |
| Common base | `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d` | Static path comparison point |
| PR #331 | OPEN, DRAFT, UNMERGED; head remains accepted candidate above | Preserve identity and state |
| Documentation reconciliation PR #335 | MERGED | Its changes are present in canonical `main` |
| Research spike `main` | `78a34995af8521955924200ae314b7d474107b02` | Experiment provenance and limitations |

GitHub comparison from the common base reports 30 changed paths on current `main` and 85 on the accepted candidate, with zero same-path overlaps. The 30-path `main` side includes the documentation/research reconciliation. The exact `main` versus candidate relation is divergent (main is five commits ahead of the common base; candidate is 52 commits ahead); this is static changed-path evidence only. It does not prove clean mergeability, semantic compatibility, or test success. No reconciliation is performed by this design.

The canonical EG2 research pack (`docs/research/embeddinggemma2-cookbook-2026-12-01/`) is repository evidence, not proof that every upstream notebook is applicable or executable in VIP. The spike report (`docs/FINAL_EXPERIMENT_REPORT.md` at spike `main` `78a34995af8521955924200ae314b7d474107b02`) describes a 130-video, 710-CONTEXT-segment pilot with roughly 1.8 hours of local processing and mixed relevance. Its high cosine values do not establish useful retrieval. Fine-tuning has not been performed. A retrospective 59-frame / 177-cell review gap remains open and is not a prospective benchmark.

## 3. Capability and evidence boundary

| Capability | State | Evidence boundary / remaining gap |
|---|---|---|
| CLI/shared discovery and retrieval contracts | Implemented in accepted candidate; synthetic qualification exists | Existing passing jobs exercise synthetic fixtures. Real-world usefulness and real EG2 operation are not established. |
| MCP retrieval | Implemented in accepted candidate; synthetic-only route | MCP server currently requires `fake_embedder=True`; remove neither the requirement nor its protection without a safe runtime admission design. |
| Desktop bridge and visual library | Implemented in accepted candidate; synthetic qualification | Bridge also uses fake embedder. Real media preview/playback and end-user value are not established. |
| Shared query/retrieval core | Candidate has shared handlers and modality/representation contracts | MCP and local access should remain adapters over one core; verify exact parity for user-visible results and provenance. |
| EG2 local embedding | Existing authorized local seam exists in `src/vip_fvs/cli.py` and `experiments/persistent_local_index/local_model.py` | `_real_runtime` calls checked local model loading, binds model/processor identity and semantic space. Candidate bridge/MCP does not yet admit it. Model files/runtime operation are not authorized now. |
| Representation compatibility and provenance | Admission/lifecycle contracts exist in candidate; research pack describes EG2 roles | Must preserve exact semantic-space compatibility, model/config identity, generation provenance, and fail-closed mismatch behavior across startup and retrieval. |
| Useful-moment quality | Not established | Existing synthetic outcomes are not relevance evidence. Spike rankings are exploratory and mixed. Human labels remain incomplete. |
| Visual-reference query | Typed reference modalities exist; actual reference payload embedding/use is not observed as end-to-end supported | Image/video reference support must be feature-detected by the local runtime and qualified separately; do not claim it from types alone. |
| Exact temporal evidence | Partial / constrained | Model timestamps are candidate evidence. Exact claims require source-native PTS/timebase. Preserve cross-interface identity and temporal-evidence limitations. |
| Native readiness | Blocked/open | `VIP06-PROBLEM-W06-A-001` stays OPEN. Startup-bound storage configuration, runtime isolation, and process-bound native operator control remain dependencies if P4 enters scope. |
| Fine-tuning | Research preparation only | No training, acquisition, checkpoint adoption, or provider activity is authorized. |

The smallest useful incomplete workflow is: configure an authorized local EG2 runtime once at process startup; query the same indexed collection through direct local and MCP surfaces; inspect the attributed result in the dedicated visual library through a verified startup/lifecycle boundary; and demonstrate the predefined useful-moment retrieval gain on independent held-out human judgments. If library startup requires unresolved W06 controls, CLI/MCP work may progress but VIP-07 is not declared product-complete. Embeddings or ranked cosine scores alone do not complete the workflow.

## 4. Successor integration design (P0)

Create a future successor integration branch whose starting tree contains both current canonical documentation/governance and the accepted product candidate, while leaving `main` and PR #331 unchanged. The candidate must not be silently replaced by a new fork from `main`, and current `main` governance must not be dropped by selecting the candidate alone.

The planned integration base is a new, immutable reconciliation commit with two explicitly recorded parents: current verified canonical `main` (`927889...`) and accepted product candidate (`8fcae9...`). The first-parent choice should be `main` so current governance remains the default review context. The two original snapshots remain inspectable at their parent commits. The resultant tree must preserve every non-conflicting path from both snapshots; every overlap, rename, deletion, and conflict must have an explicit path-level disposition. This is a design recommendation; the actual reconciliation must be a later authorized action and must re-verify that both parent SHAs and trees still match. Do not reuse the historical integration branch as an implicit base.

Before reconciliation, compare exact changed paths against the common base and classify every path as main-only, candidate-only, same-path overlap, or rename/delete conflict. The presently observed zero overlap lowers textual collision risk, but newly advanced heads can invalidate it. If either ref advances, recompute ancestry, path comparison, and affected contracts before proceeding. After constructing the successor, verify both parents, tree contents, expected path preservation, and product/governance contract references; run only checks later authorized by the execution grant. A successful static comparison is never reported as a successful merge or compatibility verification.

PR #331 remains open/draft/unmerged and its candidate SHA remains historically immutable. Do not close, retarget, rewrite, merge, or rebase it as part of P0. A future review vehicle for the successor is an Architect decision after reconciliation; this design does not create one.

## 5. Runtime and representation admission (P1)

Use the existing authorized local runtime seam as the implementation reference: `src/vip_fvs/cli.py:_real_runtime` constructs an explicit local runtime through `persistent_local_index.embedding`, session loading, `LocalModelSpec`, and `open_local_model`; `experiments/persistent_local_index/local_model.py` validates offline local assets, device choice, and model/processor identity. Reuse that checked path through a narrow startup factory rather than duplicating loader logic.

At process startup, resolve exactly one configured runtime profile:

1. **Synthetic profile:** explicitly selected fake embedder, deterministic and isolated from real artifacts. Keep it available for synthetic tests and demos.
2. **Local EG2 profile:** explicitly selected model and processor locations, immutable model revision/content identity, processor/preprocessing identity, device policy, expected semantic-space identifier/dimensions/normalization, and explicit source/index authorization context. Verify local assets and representation contract before serving requests.

Startup rejects incomplete, ambiguous, unavailable, unauthorized, or incompatible configuration. After startup, each request uses the admitted runtime and cannot choose model paths, change representation, trigger downloads, or cause an automatic synthetic/provider fallback. A failed local EG2 load fails closed with an actionable error. Synthetic and real profiles must never share mutable model/index state. Preserve existing generation identities and do not reinterpret incompatible vectors as EG2-compatible. Query-side aliases or fusion do not change stored-vector identity; any new embedding representation requires a separately versioned generation and compatibility evidence.

Provenance for each derived representation records source identity and revision, run/attempt, model and processor identities, preprocessing/config, runtime/device, semantic-space identity, artifact identity, and applicable authorization/policy. The authorization gate applies before any source is opened or processed. Model bytes, media, or protected archives are not acquired by runtime discovery.

The operational question is admission correctness and useful discovery, not whether every surface can independently load models. The local CLI should own process startup; MCP should receive the already admitted runtime through the shared service boundary. Desktop bridge should use the same local service when its own startup/lifecycle can safely establish that boundary. No per-request model loading.

## 6. Product surfaces and visual evidence (P2–P3)

**P2 shared retrieval core:** maintain one provider-neutral service for query normalization, supported modality validation, retrieval, attribution and response construction. Direct local CLI and MCP are the required independent access surfaces over that service. MCP remains independently usable without launching the desktop UI. Both surfaces receive the same collection, runtime profile, policy context and representation generation. Surface-specific errors may differ, but candidate identity, ranking basis, evidence class and temporal values must not silently diverge. The desktop library is a required P3 acceptance surface. It must consume an already admitted local service through an explicitly verified lifecycle boundary, or establish a separately admitted process with equivalent startup-bound checks. Synthetic desktop behavior does not satisfy P3. If either route depends on W06/P4, P3 remains blocked and the product milestone remains incomplete; this does not block independent CLI/MCP or R1/R3 work.

**Query and retrieval boundary:** retain the original query text alongside any normalized/expanded query. Multilingual aliases are query-side recall aids with versioned provenance; never overwrite the user’s wording. Support dense/lexical fusion (for example existing local FTS5 plus semantic retrieval) only as a bounded, named strategy with frozen weights and a comparator. Do not assume multi-query aggregation, visual RAG, reference images, or agentic retrieval improve utility; these are separate R2 comparisons. Existing supported AI clients may be considered only if their local/offline execution and authorization contracts apply; do not introduce provider egress.

**P3 visual inspection:** the library displays source identity/revision, candidate interval, retrieval explanation, evidence availability, and preview/playback state. The user can inspect the source or a documented proxy and see why the moment was returned. Keep semantic/model interval, technical window, matched offset, proxy coordinate, source-native PTS/frame, and rendered coordinate distinct. A semantic timestamp is approximate candidate evidence, not a frame-accurate cut. Exact temporal statements require source-native PTS/timebase. No automatic media deletion, rewriting, dedup exclusion, or scheduler skip follows a match result.

Reference image/video queries are conditional capabilities, not implied by modality enums. The query payload must be explicitly admitted, locally processed under source and privacy policy, and attributed to its query-side representation; the feature must fail clearly when the selected runtime does not support that modality. No image/video is acquired or processed under this design authorization.

## 7. Native readiness (P4, conditional)

Keep `VIP06-PROBLEM-W06-A-001` OPEN and do not reopen native qualification automatically. P4 covers only the dependency if the proposed product route needs native storage or operator control: explicit startup-bound storage configuration, runtime isolation, and process-bound native operator controls with auditable state. These controls cannot be substituted by per-request flags or simulated as proven native behavior.

P4 does not block contract work, synthetic qualification, or safe CLI/MCP progress that does not touch protected/unqualified native state. If a product requirement cannot be met without W06 resolution, report the dependency and park only that descendant. Native qualification needs its own bounded scope, evidence, and authorization before any native launch.

## 8. Retrieval quality and causal evaluation (R1)

The 59-frame / 177-cell material is an existing retrospective human-review gap. First audit its source/event/query coverage, label status, and previous exposure. Preserve its historical identity and do not count it as fresh prospective evidence. Never promote AI consensus or model scores to human-validated gold labels.

Before opening evaluation results, freeze a protocol and its digest containing: source/event/performance-level split; predefined query set and inclusion rules; complete candidate-generation/pooling policy; independent blinded human relevance rubric and adjudication; primary endpoint; strongest relevant baseline comparator; minimum meaningful gain; uncertainty method; missingness policy; cost/latency/resource ceilings; and stop rules. Keep held-out sources and events separate from development. A source-derived crop or adjacent clip is not independent merely because its filename differs.

**Proposed primary endpoint for Architect adjudication:** macro mean binary human-rated useful precision at 5 (`useful@5`) across a fixed set of held-out queries tied to independent source/event groups. For each query and system, score the first five unique source-occurrence candidates; each adjudicated `useful` item contributes 1, `not useful` or `not enough evidence` contributes 0, and a missing rank contributes 0. The denominator is always 5, so incomplete results cannot improve the score. Before calculating the endpoint, every pooled top-five occurrence must have an adjudicated label; an unjudged item makes its query outcome incomplete and the primary result INCONCLUSIVE rather than shrinking the denominator. Compare systems pairwise on identical query rows and the same judged corpus; macro-average per-query score differences with each query equally weighted. A candidate minimum meaningful gain is +0.10 absolute macro `useful@5`, with a source/event-clustered 95% interval for the paired difference whose lower bound exceeds zero. Resample predeclared source/event clusters with replacement, retaining all associated queries and labels per draw; do not resample individual ranked items as independent observations. The minimum independent cluster count and interval-precision feasibility rule must be fixed before results; if not met, label INCONCLUSIVE. This threshold and method are proposals, not an approved benchmark result or universal product standard; ratify feasibility before any result is inspected. Report per-query and per-source distributions, strict relevance separately from broad topical relevance, not-enough-evidence rate, and retrieval coverage. Do not lower the threshold post hoc.

Judges see candidate evidence with all system/comparator identity and score fields masked, and rate usefulness with a written rubric; two independent ratings per pooled item with adjudication of disagreements. Pooling includes the chosen system and comparators in randomized order. Deduplicate identical occurrences for judging using a frozen key of source revision plus stream plus typed interval (source PTS/timebase where available, otherwise the explicit candidate interval identity); retain the hidden system-to-occurrence/rank mapping for evaluation. Freeze pool inclusion, duplicate handling, query assignment, rank presentation and tie rules in the protocol digest. Judges must be able to mark “not enough evidence” and temporal attribution uncertainty. Retain all judgments, disagreement rates, unjudged items, exclusions, and query-level outcomes. The study must not leak held-out labels into alias construction, query selection, thresholds, or representation changes.

## 9. Bounded retrieval studies and independent research (R2–R3)

Separate causes of a retrieval change rather than blending them:

| Factor | Controlled comparison | Keep constant |
|---|---|---|
| Query-side treatment | Original query vs curated multilingual aliases vs controlled multi-query | Model, vectors, corpus, sampling, preprocessing, candidate pool |
| Candidate coverage | Existing versus added segment/action candidates | Query, representation, temporal sampling, preprocessing |
| Temporal sampling | Existing CONTEXT versus bounded alternative scale(s) | Query, model, source cohort and preprocessing |
| Preprocessing | Current versus one named alternative | Query, model, sampling, candidates |
| Adaptation | Frozen EG2 baseline versus separately approved adapter/checkpoint | Cohort split, query set, sampling, preprocessing |
| Fusion | Dense-only, lexical-only, and frozen dense+lexical fusion | Candidate corpus and query representation |

Each experiment names one primary factor, uses paired held-out queries/sources where possible, records cost and coverage, and does not combine multiple changes in a way that hides cause. Do not repeat exploratory spike campaigns unless a specific uncovered evidence gap is named. Consider reference-image/video search, visual RAG, and agentic retrieval only when supported by the local runtime and when a preregistered evaluation can separate their contribution. MediaPipe pose/action classification is not a default: the pilot’s coarse/distal footage limitation and mixed relevance require an explicit value case and comparison. No new vector store is justified until the current local index fails a measured requirement.

**R3 fine-tuning preparation proceeds independently of product retrieval failure.** It is research planning only: verify the upstream canonical EG2 recipe, licensing/reuse conditions, expected data schema and leakage controls, local reproducibility requirements, evaluation plan, artifact identity/provenance, and separate data/compute/network/model authorization gates. The design does not acquire a model or dataset and does not train. Fine-tuned product adoption requires its own held-out comparative win and representation compatibility evidence. Separate future experiments for query/alias/RRF, frozen-vector reranking, image-text, and video adaptation; do not conflate them. A trained checkpoint never replaces the immutable baseline in place.

## 10. Work areas and dependency graph

P0–P4 and R1–R3 are design ownership areas, not fixed agent counts or mandatory serial phases. The later approved plan may divide tasks only where distinct ownership and resource leases justify it.

```mermaid
flowchart LR
  P0[P0 successor-base reconciliation] --> P1[P1 EG2 startup admission]
  P0 --> P2[P2 shared local and MCP core]
  P1 --> P2
  P2 --> P3[P3 attributable visual inspection]
  P1 --> R1[R1 held-out human retrieval evaluation]
  P2 --> R1
  P3 --> R1
  R1 --> R2[R2 bounded capability studies]
  R3[R3 fine-tuning research preparation] -. independent .-> P0
  R3 -. independent .-> R1
  P4[P4 conditional native readiness] -. only if native dependency .-> P3
```

The graph is a minimum dependency model, not an execution schedule:

- P0 is a hard dependency for integrating accepted candidate product work with current governance. Static architecture analysis and research protocol writing can progress before it, but product integration work cannot.
- P1’s API/contract design can proceed before P0; implementation against product contracts requires P0. P1 is a hard dependency for real EG2 retrieval, not synthetic tests.
- P2 service-contract work can proceed in parallel with P1 behind a stable interface. Direct and MCP surfaces share behavior; there are no separate ranking implementations.
- P3 data contracts can proceed in parallel, but P3 acceptance requires the real visual library to inspect attributable results through a verified P1/P2 startup/lifecycle path. Real preview/playback depends on approved local-media access; exact-time claims depend on native PTS/timebase evidence. If the runtime path requires W06/P4, only P3 is blocked, and product completion remains pending.
- P4 is conditional and only blocks descendants needing protected/native storage or operator control.
- R1 protocol preparation and source-coverage audit are independent; actual human study requires explicitly authorized data access and judge capacity. Product claims wait for R1 evidence.
- R2 follows a concrete gap in R1 or a narrowly specified product question; it does not repeat broad exploration by default.
- R3 preparation is independent. Training and model/data acquisition are outside current authorization; product adoption is separately evidence-gated.

Implementation integration, if later approved, uses one controlled successor branch, exclusive writers, immutable candidate SHAs, adaptive resource leases, independent feature-level review, and one convergence path. No duplicate work is created to occupy capacity. Independent study/data owners preserve blinding and do not share the held-out answer key with builders.

## 11. Acceptance criteria proposed for later plan

### P0 — successor base

- New immutable reconciliation commit has verified `main` and accepted candidate as its recorded parents; both originals remain available by parent identity, every non-conflicting path is retained, and each overlapping, renamed, deleted, or conflicting path has an explicit disposition.
- Every path conflict/rename/delete is explicitly dispositioned; changed-path comparison is refreshed from exact parents.
- PR #331 remains unchanged, open, draft, and unmerged; canonical main is unchanged.
- No claim of successful product compatibility until independently selected authorized checks run on the exact successor SHA.

### P1 — runtime admission

- Startup selects exactly one explicit synthetic or local EG2 profile; incomplete/mismatched/unavailable/unauthorized state fails closed before serving requests.
- Real profile verifies local model, processor, preprocessing, semantic-space and device identities; no request can choose a model, download, fallback, or cross-contaminate synthetic state.
- Existing representations remain readable only under their admitted compatibility contracts; a changed embedding identity uses a new generation and explicit migration evidence.
- Every materialized output records the required source, run, runtime, representation, artifact and policy provenance.

### P2 — shared core

- Direct local and MCP access invoke the same retrieval handler and return consistent ordered candidate IDs, evidence classes, attribution, and temporal domains for identical inputs/policy.
- MCP remains independently callable without launching the desktop app.
- Dense, lexical, alias and multi-query strategies are separately named and measurable; user wording and original evidence are preserved.

### P3 — visual inspection

- Every result has resolvable source/revision identity, a typed candidate interval, evidence/preview state, and reproducible path to inspect the source or approved proxy.
- Semantic candidate time is clearly approximate; exact time claims require recorded source-native PTS/timebase. Cross-interface IDs resolve to the same occurrence.
- No automatic destructive media action follows similarity or duplicate/match findings.

### R1 — utility evidence

- Protocol digest precedes test execution and held-out reveal; sources/events are independent of development decisions.
- Human judgments are blinded, independently collected and adjudicated; no AI-derived labels count as human gold.
- Primary endpoint/comparator/minimum gain and uncertainty method are fixed before results. Report coverage, strict/broad relevance, disagreement, cost and all exclusions.
- Outcome is one of: threshold met; threshold not met; inconclusive; or not run due authority/resource boundary. Synthetic success is reported separately.

### R2/R3 — research gates

- Every retrieval study isolates its causal factor, names a specific evidence gap, and uses the approved frozen protocol.
- Fine-tuning preparation delivers reproducibility, rights, data-leakage, artifact and evaluation design only. Any training/acquisition request is a separate authority gate.
- Product checkpoint adoption requires a held-out comparative result and compatibility evidence; no cosmetic similarity-score or consensus claim substitutes.

## 12. Alternatives, selection, and revisit triggers

| Approach | User outcome and benefit | Existing parts / cost and risk | Evidence and decision |
|---|---|---|---|
| **A. EG2 runtime admission + shared local/MCP discovery + attributable library; independent R1/R3** | One useful-moment workflow available through independent local and MCP access; operational EG2 without losing synthetic qualification | Reuses checked local loader, representation admission, shared handlers, MCP tools, bridge/library, preview and lifecycle. Moderate integration plus evaluation cost. Main risks: unsafe startup admission, representation mismatch, unqualified usefulness, P0 stale-base errors. | Recommended. Require successor contract checks, admission failure tests later, shared-surface parity, visual source attribution, and frozen human-judged utility protocol. |
| **B. Stabilize synthetic shared retrieval/library first; defer real EG2 admission** | Improves accessible workflow and deterministic contract quality, but does not serve operational EG2 users | Lowest near-term risk; reuses candidate. Leaves required runtime gap open and can create rework if synthetic-only contracts diverge. | Reconsider if local EG2 assets/API cannot be safely admitted within approved resource limits or if startup contracts fail to preserve compatibility. Must not be presented as completed product milestone. |
| **C. Research-first retrieval campaign (query expansion, sampling, fusion, or fine-tuning)** | May improve rankings on a bounded corpus; little end-user value until runtime and inspection work | Reuses spike, EG2 pack, query modality, FTS5, multi-query contracts. High evaluation/compute/media demands; risks confounded effects and overfitting exploratory data. | Reject as top-level milestone. Run only a specific R2/R3 study after a frozen evidence gap or independently as prep; no acquisition/training now. |
| **D. Native-first P4 and desktop playback qualification** | Could strengthen local evidence and inspection on target hardware | Uses desktop library/bridge but W06 remains open; startup storage and operator control remain unresolved. Highest native/environment coupling, may stall CLI/MCP. | Do not front-load P4 as a global prerequisite. If the required P3 library boundary depends on native storage or process-bound operator control, block P3 and keep the milestone incomplete while independent paths proceed; qualify P4 only under its own grant. |

Approach A is selected because it closes the operational runtime gap while building on already implemented independent access and inspection surfaces, and it ties completion to evidence of usefulness rather than feature count. It keeps research valuable and separately measurable. Query-side changes, deeper visual RAG, agentic retrieval, new vector stores, pose classification, fine-tuning adoption and native readiness are not bundled into the minimum workflow.

## 13. Reversibility, resources and authority

Reversible choices: keep synthetic and EG2 profiles side by side; expose named retrieval strategies; preserve baseline vectors; make visual-reference support capability-conditional; use an integration branch; keep research experiments and their output generations isolated. Potentially costly/irreversible choices needing later evidence and approval: rebasing/merging the successor; creating a new embedding generation; processing protected media; changing source retention; acquiring/producing model artifacts; adapting training data/checkpoints; native storage/policy changes; any publication or Gate promotion.

Resource and authority boundaries for this design:

- **Authorized now:** read-only repository/research analysis, local draft/review, and publishing this written design on the dedicated docs-only branch based on exact verified `main`, then submitting it to the Architect in the specified conversation.
- **Not authorized now:** product code/test changes, evaluation execution, model acquisition or inference, training/fine-tuning, archive/protected media, native launch, provider/cloud work, production, merge to main, PR #331 changes, Gate promotion, or destructive cleanup.
- **Later implementation:** requires Architect approval of this document, then a separately prepared and approved implementation plan, then a concrete execution grant. Any separate protected-media, model/data, compute/network, financial, disclosure, native, deployment, or Gate permission remains specific and must be present before the relevant action.
- **Humans/resources:** R1 requires independent blinded human judges and an adjudicator; builder and reviewer must not access the answer key. P1 uses local compute only under later grant and calibrated resource leases. R3 preparation is lightweight; actual training needs a separately scoped compute/data/model acquisition grant. No provider client is a default dependency.

## 14. Risks and unresolved problems preserved

1. `VIP06-PROBLEM-W06-A-001` remains OPEN; storage/operator controls are not qualified.
2. Cross-interface identity and temporal-evidence limitations remain. Semantic/model timestamps are candidates only; exact claims require source-native PTS/timebase.
3. Static changed-path disjointness does not establish merge or runtime compatibility. Both heads can advance; stale comparisons must be recomputed.
4. Candidate synthetic qualification is not real EG2 or human usefulness evidence. The spike has mixed relevance and no generalization result.
5. The 59-frame / 177-cell retrospective gap is not a clean benchmark; reuse only after audit and keep it historically labeled.
6. Image/video modality declarations do not prove reference-query execution. Local payload processing requires explicit capability, attribution, privacy and authorization.
7. Startup config can become a trust boundary: reject request-controlled paths/config and never silently fall back or trigger downloads.
8. Alias/fusion tuning can leak evaluation knowledge; freeze protocol and separate source/event identities before building query expansions.
9. Fine-tuning can improve one query set while harming multilingual or visual performance and making vectors incompatible; retain frozen baseline and independent holdouts.
10. Surface-specific wrappers may drift in ranking or policy. Shared handler and parity evidence are acceptance requirements.

## 15. Six-cycle refinement record

| Cycle | Challenged assumption | Refinement retained in design |
|---|---|---|
| 1 — Outcome | “More retrieval features” means progress | Define user success as finding an attributable useful moment on held-out human judgments; keep editing/export deferred. |
| 2 — Runtime | Removing fake-embedder requirement is enough to make EG2 operational | Add startup-bound explicit runtime profiles, fail-closed admission, checked local loader reuse, no request-path selection/download/fallback. |
| 3 — Representation | A model name or high cosine implies compatible vectors | Bind processor/preprocessing, semantic space, model/content identity and generation; isolate incompatible representations. |
| 4 — Evaluation | Spike scores or AI consensus establish relevance | Preserve retrospective 59/177 gap, use independent held-out sources, predeclare endpoint/comparator/gain, blind human ratings, source/event uncertainty. |
| 5 — Integration/execution | Either main or candidate is an obvious next base; more workers means faster progress | Propose exact two-parent successor from current main plus accepted candidate; recompute stale path evidence; use exclusive ownership, one integration path and only genuine parallel work. |
| 6 — Scope/research | Native qualification and fine-tuning must precede useful product work | Keep W06 conditional/open; let independent R3 preparation proceed without training; gate native, data, compute and model activity separately. |

## 16. Adjudications requested from the Principal Architect

1. Approve, revise, or reject the proposed P0 successor base: a new reconciliation commit with current `main` as first parent and accepted candidate as second parent, created only in a later authorized execution.
2. Ratify or replace the proposed R1 endpoint (`macro useful@5`), +0.10 meaningful gain, and clustered interval rule before any evaluation results are inspected; confirm which existing/untouched source groups and retrospective labels may be considered later.
3. Confirm the proposed required P3 desktop library boundary: connect to an already admitted local service or admit its own process at startup; identify whether startup storage/runtime isolation/operator control require P4/W06, without treating P3 as optional for milestone completion.
4. Decide whether visual-reference queries are a VIP-07 acceptance requirement or a conditional capability study; current code contracts alone do not establish executable support.
5. Confirm the R3 research-preparation deliverable boundary and whether upstream license/data-rights documentation is sufficient prep absent a training grant.

Until the Architect rules on this written design, it is a design proposal. No implementation plan, task packet, test run, model operation or media evaluation follows from publication alone.

## Source register

- `AGENTS.md`; `docs/INDEX.md`; `PRODUCT.md`; project charter, state/handoff, orchestration design, state maintenance protocol, VIP-06 terminal handoff.
- Current AI-first retrieval design: `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` at canonical `main` `92788977033515770c58444592dbcc65fde31ae6` (verified present/readable).
- Current research pack: `docs/research/embeddinggemma2-cookbook-2026-12-01/{README.md,CAPABILITY_REPORT.md,INTEGRATION_OPPORTUNITIES.md,FINE_TUNING_RESEARCH.md,SIX_CYCLE_REFINEMENT.md,SOURCES.md}`.
- VIP-06 accepted candidate implementation references: `src/vip_fvs/{cli.py,mcp_server.py,mcp_tools.py,query_modality.py,representation_admission.py,representation_lifecycle.py,preview_catalog.py,preview_cache.py,desktop_workspace.py}`; `experiments/persistent_local_index/local_model.py` and `search.py`; current Phase 2 execution ledger and relevant task plans.
- EG2 research spike: `Centaurioun/vip-embeddinggemma2-mediapipe-spike@78a34995af8521955924200ae314b7d474107b02`, specifically `docs/FINAL_EXPERIMENT_REPORT.md`, including the 130-video pilot/report and limitations.
- Superpowers brainstorming skill and VIP-METHOD-001 Six-Cycle Iterative Refinement were applied to challenge the previous approach and refine its boundaries; no execution-planning or implementation skill is invoked here.
