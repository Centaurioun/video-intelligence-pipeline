# VIP-07 Evidence-First Discovery — Written Design

**Status:** Targeted revision after VIP-07-ADR-002; awaiting Principal Architect re-adjudication  
**Previous published design commit preserved:** `5d514ddf2662c9dd7f7cf07f175213470e1cfed4`  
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
| Local runtime and EG2 | Reusable runtime/admission contracts and a model-specific local encoder path exist in the accepted candidate; the separate EG2 spike has its own video encoder | Candidate `_real_runtime` calls `load_session`, `embed_images`, and `embed_texts`; the concrete embedding implementation and processor defaults are SigLIP/SigLIP2-specific, not an EG2 adapter. The MCP/desktop routes remain synthetic. EG2 ordered-video behavior is in the separate spike and is not yet integrated into VIP. |
| Representation compatibility and provenance | Admission/lifecycle contracts exist in candidate; research pack describes EG2 roles | Must preserve exact semantic-space compatibility, model/config identity, generation provenance, and fail-closed mismatch behavior across startup and retrieval. |
| Useful-moment quality | Not established | Existing synthetic outcomes are not relevance evidence. Spike rankings are exploratory and mixed. Human labels remain incomplete. |
| Visual-reference query | Typed reference modalities exist; actual reference payload embedding/use is not observed as end-to-end supported | Image/video reference support must be feature-detected by the local runtime and qualified separately; do not claim it from types alone. |
| Exact temporal evidence | Partial / constrained | Results may be points, intervals, or explicitly unavailable. Model times are candidate evidence. Exact temporal claims require source-native PTS/timebase. Preserve identity and timing limits across interfaces. |
| Native readiness | Blocked/open | `VIP06-PROBLEM-W06-A-001` stays OPEN. Startup-bound storage configuration, runtime isolation, and process-bound native operator control remain dependencies if P4 enters scope. |
| Fine-tuning | Research preparation only | No training, acquisition, checkpoint adoption, or provider activity is authorized. |

The smallest useful incomplete workflow is: configure the authorized EG2 runtime at process startup through a verified model-family adapter; query the same admitted representation through direct local and independent MCP; inspect attributable visual results in the dedicated library through the existing desktop-owned subprocess with verified startup/storage isolation; and meet the independent human-judged usefulness criterion. If native startup remains blocked by W06, the CLI/MCP and research frontiers may progress independently, but VIP-07 is not product-complete. Embeddings or cosine scores alone do not complete the workflow.

## 4. Successor integration design (P0)

Create a future successor integration branch whose starting tree contains both current canonical documentation/governance and the accepted product candidate, while leaving `main` and PR #331 unchanged. The candidate must not be silently replaced by a new fork from `main`, and current `main` governance must not be dropped by selecting the candidate alone.

The approved future P0 base is an immutable reconciliation commit with current canonical `main` (`927889...`) as first parent and accepted product candidate (`8fcae9...`) as second parent. Reconcile with true three-way semantics against common base `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`; do not build a naïve union of snapshots. Preserve rename and intentional-deletion semantics, and record an explicit disposition for every conflict or ambiguous path outcome. Both parent snapshots remain immutable and inspectable. Verify the resultant tree against both parents, including unchanged product files, contracts, and governance; design-only commits must not obscure the accepted product baseline. Recheck exact parent SHAs and path comparisons before any later authorized reconciliation. No reconciliation is performed by this design revision.

Before reconciliation, compare exact changed paths against the common base and classify every path as main-only, candidate-only, same-path overlap, or rename/delete conflict. The presently observed zero overlap lowers textual collision risk, but newly advanced heads can invalidate it. If either ref advances, recompute ancestry, path comparison, and affected contracts before proceeding. After constructing the successor, verify both parents, tree contents, expected path preservation, and product/governance contract references; run only checks later authorized by the execution grant. A successful static comparison is never reported as a successful merge or compatibility verification.

PR #331 remains open/draft/unmerged and its candidate SHA remains historically immutable. Do not close, retarget, rewrite, merge, or rebase it as part of P0. A future review vehicle for the successor is an Architect decision after reconciliation; this design does not create one.

## 5. Runtime and representation admission (P1)

Separate reusable runtime/admission contracts from the current model-family implementation. In the accepted candidate, `src/vip_fvs/cli.py:_real_runtime` calls `persistent_local_index.embedding.load_session`, `embed_images`, and `embed_texts`; the concrete implementation and processor assets are SigLIP/SigLIP2-specific, so `_real_runtime` is not an EG2 runtime. Preserve that historical profile; do not reactivate SigLIP2 as a competing migration or assume that changing a model name makes it compatible. Reuse compatible authorization, identity, offline-loading, and `SemanticSpace` checks only after validating their model-family assumptions.

Define a separate EG2 adapter boundary from the verified spike implementation: `src/vip_embed_spike/model.py` distinguishes `embed_query`/`encode_query` from `embed_video`/video encoding; `processor_receipt` checks ordered frame retention and records processor tensor/config identity. `src/vip_embed_spike/media.py` provides selected-frame PTS ordering and profile sampling; `profiles.py` defines FINE/ACTION/CONTEXT sampling profiles. VIP’s adapter must explicitly bind supported query modalities, video/frame encoding path, processor and preprocessing identities, chronological sample order, selected PTS/provenance, token/frame policy, exact EG2 model revision/content identity, vector normalization, dimension, and semantic-space identifier. It must not route video frames through the SigLIP image encoder by assumption. The spike proves a local experiment path, not a production VIP adapter.

At process startup, resolve exactly one configured runtime profile:

1. **Synthetic profile:** explicitly selected fake embedder, deterministic and isolated from real artifacts. Keep it available for synthetic tests and demos.
2. **Historical local profile:** preserve its explicit model-family identity and compatibility rules; do not silently reclassify its vectors as EG2.
3. **Local EG2 profile:** a future, separate adapter with explicit model revision/content identity, processor/preprocessing and video sampling contracts, device policy, expected semantic-space identifier/dimensions/normalization, and source/index authorization context. Admit only after its local assets and representation contract are verified before serving requests.

Startup rejects incomplete, ambiguous, unavailable, unauthorized, or incompatible configuration. After startup, each request uses the admitted runtime and cannot choose model paths, change representation, trigger downloads, or cause an automatic synthetic/provider fallback. A failed local EG2 load fails closed with an actionable error. Synthetic and real profiles must never share mutable model/index state. Preserve existing generation identities and do not reinterpret incompatible vectors as EG2-compatible. Query-side aliases or fusion do not change stored-vector identity; any new embedding representation requires a separately versioned generation and compatibility evidence.

Provenance for each derived representation records source identity and revision, run/attempt, model and processor identities, preprocessing/config, runtime/device, semantic-space identity, artifact identity, and applicable authorization/policy. The authorization gate applies before any source is opened or processed. Model bytes, media, or protected archives are not acquired by runtime discovery.

Each surface shares retrieval contracts and handler behavior, not an assumed shared long-lived process. Direct CLI and the independent MCP server each initialize an explicitly selected runtime once at their own process startup; neither loads a model per request. For the current desktop architecture, keep the existing desktop-owned bridge subprocess as the design reference rather than adding a daemon or new persistent IPC layer. That process must receive explicit runtime, authorization, and collection-storage configuration at startup and fail closed if any is absent. Its current inherited environment, fake embedder, and possible host-default collection fallback do not qualify this boundary. This P3 path depends on P4/W06 until startup storage, isolation, and process-bound operator attribution are qualified.

## 6. Product surfaces and visual evidence (P2–P3)

**P2 shared retrieval core:** direct local CLI and independently callable MCP use the same query, retrieval, attribution and response contracts. Each process selects and admits its runtime at startup; MCP requires no desktop launch. Equivalent calls must resolve to equivalent underlying admitted evidence and ranking basis, not identical transient public references. Where the milestone claims cross-interface equivalence, compare source occurrence/revision/content, selected stream, time evidence where available, representation/generation, evidence class, and policy inside an authorized trusted verifier. Ephemeral references remain opaque and session-bound; do not expose private mapping data through MCP to simplify parity checks. The desktop library remains a required P3 surface and uses the existing desktop-owned bridge process with explicit startup-bound runtime, authority, and collection storage. It depends on relevant P4/W06 qualification. Synthetic desktop behavior does not satisfy product completion.

**Query and retrieval boundary:** retain the original query text alongside any normalized/expanded query. Multilingual aliases are query-side recall aids with versioned provenance; never overwrite the user’s wording. Support dense/lexical fusion (for example existing local FTS5 plus semantic retrieval) only as a bounded, named strategy with frozen weights and a comparator. Do not assume multi-query aggregation, visual RAG, reference images, or agentic retrieval improve utility; these are separate R2 comparisons. Existing supported AI clients may be considered only if their local/offline execution and authorization contracts apply; do not introduce provider egress.

**P3 visual inspection:** the library displays source identity/revision, retrieval explanation, evidence availability, and preview/playback state. Temporal evidence is a typed point, interval, or explicitly unavailable value. A valid point stays a point; never fabricate an interval to satisfy display or parity needs. Keep semantic/model time, technical window, matched offset, proxy coordinate, and source-native PTS/frame distinct. Semantic time is a candidate, not a frame-accurate cut; exact temporal statements require source-native PTS/timebase. No automatic media deletion, rewriting, dedup exclusion, or scheduler skip follows a match result.

Reference image/video queries are conditional capabilities, not implied by modality enums. The query payload must be explicitly admitted, locally processed under source and privacy policy, and attributed to its query-side representation; the feature must fail clearly when the selected runtime does not support that modality. No image/video is acquired or processed under this design authorization.

## 7. Native readiness (P4, conditional)

Keep `VIP06-PROBLEM-W06-A-001` OPEN and do not reopen native qualification automatically. P4 covers only the dependency if the proposed product route needs native storage or operator control: explicit startup-bound storage configuration, runtime isolation, and process-bound native operator controls with auditable state. These controls cannot be substituted by per-request flags or simulated as proven native behavior.

P4 does not block contract work, synthetic qualification, or safe CLI/MCP progress that does not touch protected/unqualified native state. If a product requirement cannot be met without W06 resolution, report the dependency and park only that descendant. Native qualification needs its own bounded scope, evidence, and authorization before any native launch.

## 8. Retrieval quality and causal evaluation (R1)

The 59-frame / 177-cell material is an existing retrospective human-review gap. First audit its source/event/query coverage, label status, and previous exposure. Preserve its historical identity and do not count it as fresh prospective evidence. Never promote AI consensus or model scores to human-validated gold labels.

Before opening evaluation results, freeze a protocol and its digest containing: source/event/performance-level split; predefined query set and inclusion rules; complete candidate-generation/pooling policy; independent blinded human relevance rubric and adjudication; primary endpoint; strongest relevant baseline comparator; minimum meaningful gain; uncertainty method; missingness policy; cost/latency/resource ceilings; and stop rules. Keep held-out sources and events separate from development. A source-derived crop or adjacent clip is not independent merely because its filename differs.

**Primary endpoint (Architect-approved, subject to prospective feasibility):** macro mean binary human-rated useful precision at 5 (`useful@5`) over frozen held-out query families, with the selected retrieval treatment compared pairwise against the strongest relevant frozen comparator on the same admissible corpus and candidate evidence. The comparator must include the strongest existing EG2 single-query baseline when available; metadata-only retrieval cannot be the sole comparator for an EG2 improvement claim. For each query/system, score the first five distinct useful-moment units; `useful`=1, `not useful` or `not enough evidence`=0, missing rank=0, denominator fixed at five. Multiple distinct useful moments from the same source remain separate. Near-duplicate windows that map to the same human-adjudicated event/moment count once per query/system, retaining the highest-ranked occurrence; freeze the event assignment and overlap/dedup rules before results.

Require complete human adjudication of every pooled top-five moment; unjudged positions do not disappear from the denominator and make the affected primary outcome INCONCLUSIVE. Compare paired per-query scores on identical queries/corpus and macro-average the paired differences equally over the query families. Acceptance requires observed mean difference `Δ̂ ≥ +0.10` absolute and the clustered 95% lower confidence bound for `Δ` above zero. This only supports an observed meaningful gain with evidence against zero; it does not establish with 95% confidence that the true gain exceeds +0.10.

Freeze query-family/source-event dependence assignment before evaluation. Every query family is associated with the source/event groups that generated its query and relevance intent; queries sharing an origin group stay in one cluster. A query spanning multiple groups is assigned jointly to the connected cluster of those groups and is never split. Resample whole predeclared clusters, preserving all associated queries/labels, for the paired interval; do not resample items as independent observations. If the dependency graph collapses to too few independent clusters, report INCONCLUSIVE. Before evaluation, use a permitted blinded feasibility set or simulation to establish sample size, expected reviewer completeness, Type I behavior, power at `Δ=+0.10` (proposed planning target: at least 80%), and interval precision under this exact clustering method. State the planning target and method; do not invent a cluster count as proof of adequacy. If feasibility fails, do not loosen the threshold post hoc.

Previously indexed source groups may be proposed only if genuinely untouched by development, query/alias tuning, or relevance inspection and their specific rights are established. No evaluation dataset is admitted now. Preserve the 59/177 material as retrospective assessment only. Report per-query/source outcomes, strict versus broad relevance, incomplete evidence, coverage, and cost.

Judges see candidate evidence with system/comparator identity and scores masked; two independent ratings per pooled moment are adjudicated. Pool chosen treatment and the strongest frozen comparator in randomized order. Deduplicate only candidates that independent adjudication maps to the same source event/moment; retain distinct events in one source. Freeze moment identity, event boundaries, query-family assignment, candidate pooling, rank presentation and tie rules in the protocol digest. Keep private occurrence mappings in the trusted evaluation boundary. Judges may mark `not enough evidence` and temporal attribution uncertainty. Preserve all judgments, disagreement, unjudged items and exclusions. Held-out labels cannot feed query construction, alias tuning, thresholds or representation changes.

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

**R3 fine-tuning preparation is an independent research workstream, not contingent on P0, P3, R1 completion, or product retrieval failure.** Its design deliverable must specify the data schema, concept/label rubric, independent source/event/performer grouping and split, rights and consent gates, strongest non-training controls, trainer/model-family compatibility checks, checkpoint provenance, leakage controls, evaluation protocol, and bounded compute/stop plan. Upstream recipe/license documentation alone is insufficient. This stage performs preparation only: no dataset/model acquisition, media processing, training, or cloud execution. Preserve the objective of eventually conducting a genuine bounded experiment, including the possibility of a negative result. Product adoption of a trained checkpoint remains separately gated by comparative held-out evidence and representation compatibility; never replace the frozen baseline in place.

## 10. Work areas and dependency graph

P0–P4 and R1–R3 are design ownership areas, not fixed agent counts or mandatory serial phases. The later approved plan may divide tasks only where distinct ownership and resource leases justify it.

```mermaid
flowchart LR
  P0[P0 successor-base reconciliation] --> P1[P1 EG2 adapter and admission]
  P0 --> P2[P2 local and MCP integration]
  P1 --> P2
  P2 --> P3[P3 desktop visual library]
  P4[P4 W06 native startup isolation] --> P3
  R1a[R1 preparation: protocol and source eligibility] --> R1b[R1 execution: authorized data + frozen inputs + reviewers]
  R1b --> R1c[R1 acceptance: complete judgments + prespecified analysis]
  R1c --> DONE[Full product completion]
  P3 --> DONE
  P2 --> DONE
  R1a --> R2[R2 bounded capability studies]
  R3[R3 independent fine-tuning preparation]

```

The graph separates work readiness, operational authorization, qualification readiness and product acceptance; it is not an execution schedule:

- P0 is required only to integrate accepted product code with canonical governance. R1 and R3 preparation have no P0 dependency.
- P1 defines and admits the distinct EG2 adapter; existing SigLIP/SigLIP2 loading is not reused as EG2. P1 precedes real EG2 product retrieval but not synthetic qualification or independent research preparation.
- P2 integrates shared contracts and adapters for direct CLI and MCP. These surfaces independently initialize at process startup and need no desktop launch.
- P3 desktop visual-library completion depends on the existing bridge process receiving verified startup-bound runtime, authority and collection-store configuration. This invokes P4/W06. If P3 is blocked, separately accepted headless CLI/MCP milestones can still complete; full VIP-07 product completion cannot.
- R1 preparation (protocol, source eligibility, sample feasibility) is independent. R1 execution requires specifically authorized sources, frozen query/treatment outputs, complete attributable candidate evidence and human reviewer capacity. R1 acceptance requires complete judgments and the frozen analysis; none requires native P3 completion.
- R2 is a bounded study for a specific retrieval gap or capability question; separate query-side, representation, coverage, temporal sampling, preprocessing and adaptation factors.
- R3 preparation proceeds independently of P0, P3, R1 and product success/failure. Any actual acquisition, data processing, training or cloud operation requires separate authorization.
- Full product completion is a convergence of accepted P1/P2 retrieval, P3 visual-library inspection and R1 useful-moment evidence. P3 and R1 can progress independently.


Implementation integration, if later approved, uses one controlled successor branch, exclusive writers, immutable candidate SHAs, adaptive resource leases, independent feature-level review, and one convergence path. No duplicate work is created to occupy capacity. Independent study/data owners preserve blinding and do not share the held-out answer key with builders.

## 11. Acceptance criteria proposed for later plan

### P0 — successor base

- New immutable reconciliation commit has verified `main` and accepted candidate as its recorded parents; both originals remain available by parent identity, every non-conflicting path is retained, and each overlapping, renamed, deleted, or conflicting path has an explicit disposition.
- Every path conflict/rename/delete is explicitly dispositioned; changed-path comparison is refreshed from exact parents.
- PR #331 remains unchanged, open, draft, and unmerged; canonical main is unchanged.
- No claim of successful product compatibility until independently selected authorized checks run on the exact successor SHA.

### P1 — runtime admission

- Startup selects exactly one explicitly named synthetic, historical local SigLIP/SigLIP2, or separate EG2 profile; they are non-interchangeable and incomplete/mismatched/unavailable/unauthorized state fails closed before serving requests.
- EG2 profile verifies model family/revision/content, processor/preprocessing, ordered-video modality and frame-retention/sampling contract, semantic-space, normalization and device identities. No request can choose a model, download, fallback, or cross-contaminate another profile.
- Existing representations remain readable only under their admitted compatibility contracts; a changed embedding identity uses a new generation and explicit migration evidence.
- Every materialized output records the required source, run, runtime, representation, artifact and policy provenance.

### P2 — shared core

- Direct local and MCP use the same retrieval contracts and resolve to equivalent underlying admitted evidence/ranking for identical inputs and policy; opaque session references may differ.
- Any claimed cross-interface equivalence is checked by a trusted verifier against occurrence/revision/content, stream, temporal evidence where available, representation/generation, evidence class and policy; internal mappings are not exposed through MCP.
- MCP remains independently callable without launching the desktop app.
- Dense, lexical, alias and multi-query strategies are separately named and measurable; original query wording and evidence are preserved.

### P3 — visual inspection

- Every result displays resolvable source/revision identity and typed temporal evidence: point, interval, or explicitly unavailable; do not fabricate an interval.
- The library exposes evidence/preview availability and a reproducible path to an authorized source or proxy. Semantic time is approximate; exact claims require recorded source-native PTS/timebase.
- Where cross-interface equality is claimed, the trusted verifier proves underlying evidence correspondence; session-local opaque IDs may differ.
- No automatic destructive media action follows similarity or duplicate/match findings.

### R1 — utility evidence

- Freeze protocol and query/treatment inputs before held-out reveal; source/event groups must be independent of development decisions.
- Human judgments are blinded, independently collected and adjudicated; no AI-derived labels count as human gold.
- Primary endpoint (`useful@5`), strongest comparator, `+0.10` observed-gain threshold, result unit/dedup rules, cluster assignment, dependence method, feasibility precision and missingness rules are frozen before evaluation.
- Outcome is threshold met, threshold not met, INCONCLUSIVE, or not run due authorization/resource boundary. Synthetic success is separate.

### R2/R3 — research gates

- Every retrieval study isolates its causal factor and uses a frozen protocol. R1 feasibility/analysis must account for query/source-event dependence and complete judgments.
- R3 preparation specifies schema, concept rubric, independent group split, strong non-training controls, trainer compatibility, checkpoint provenance, evaluation and bounded compute/stop plan.
- Actual acquisition, processing, training or cloud execution is separately gated. Product checkpoint adoption requires comparative held-out evidence and compatibility; similarity score or AI consensus cannot substitute.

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

## 16. Binding rulings and remaining gates

VIP-07-ADR-002 adjudicated the following design decisions, incorporated here:

- **P0 base:** canonical `main` `92788977033515770c58444592dbcc65fde31ae6` is first parent; accepted product candidate `8fcae9665f34b6952899a730fd8c4567516f1f2a` is second parent. Use true three-way reconciliation and preserve both immutable parent identities. Reverify both before any later authorized reconciliation.
- **P1 runtime:** separate reusable admission contracts from model-family-specific encoders. Existing `_real_runtime` is a SigLIP/SigLIP2 path, not EG2. Define EG2 from verified spike ordered-video behavior and explicit modality, model, processor, preprocessing, sampling, normalization and semantic-space contracts.
- **P3/P4:** desktop visual-library inspection is required for full product completion and the current desktop-owned subprocess path invokes P4/W06 startup/storage/isolation/operator controls. Headless CLI/MCP engineering can progress without native qualification; those milestones are not full VIP-07 product completion.
- **R1:** retain macro `useful@5`, minimum observed absolute gain `+0.10`, and clustered 95% lower confidence bound above zero. This supports observed meaningful gain with evidence against zero, not confidence that the true gain exceeds `+0.10`. Comparator, moment unit, deduplication, cluster/dependence method and feasibility must be explicit before evaluation. No data set is currently admitted; untouched appropriately authorized groups may only be proposed.
- **R2:** image-reference, video-reference and mixed-modality search are conditional capability studies, not initial natural-language slice acceptance.
- **R3:** independent preparation is approved and must include schema, concept rubric, independent group split, strong non-training controls, trainer compatibility, checkpoint provenance, evaluation, and bounded compute/stop plan. Documentation of license/rights alone is insufficient. Actual acquisition, processing, training and cloud operations remain separately gated.

Remaining open gates belong to a later approved plan: exact eligible source-group inventory and rights, prospective evaluation feasibility on those groups, and concrete task-level implementation/verification sequencing. No evaluation data, model, training, media, native launch, or P0 reconciliation is authorized here. This revised design remains subject to Architect re-adjudication; publication is not implementation authority.

## Source register

- `AGENTS.md`; `docs/INDEX.md`; `PRODUCT.md`; project charter, state/handoff, orchestration design, state maintenance protocol, VIP-06 terminal handoff.
- Current AI-first retrieval design: `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` at canonical `main` `92788977033515770c58444592dbcc65fde31ae6` (verified present/readable).
- Current research pack: `docs/research/embeddinggemma2-cookbook-2026-12-01/{README.md,CAPABILITY_REPORT.md,INTEGRATION_OPPORTUNITIES.md,FINE_TUNING_RESEARCH.md,SIX_CYCLE_REFINEMENT.md,SOURCES.md}`.
- VIP-06 accepted candidate implementation references: `src/vip_fvs/{cli.py,mcp_server.py,mcp_tools.py,query_modality.py,representation_admission.py,representation_lifecycle.py,preview_catalog.py,preview_cache.py,desktop_workspace.py}`; `experiments/persistent_local_index/local_model.py` and `search.py`; current Phase 2 execution ledger and relevant task plans.
- EG2 research spike: `Centaurioun/vip-embeddinggemma2-mediapipe-spike@78a34995af8521955924200ae314b7d474107b02`; `src/vip_embed_spike/{model.py,media.py,profiles.py,index.py}` documents EG2 query/video encoding, selected-frame PTS sampling, processor retention receipts, profiles and index representation; `docs/FINAL_EXPERIMENT_REPORT.md` records the 130-video pilot and its limitations.
- Superpowers brainstorming skill and VIP-METHOD-001 Six-Cycle Iterative Refinement were applied to challenge the previous approach and refine its boundaries; no execution-planning or implementation skill is invoked here.
