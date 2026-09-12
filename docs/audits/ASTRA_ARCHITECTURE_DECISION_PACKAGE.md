# Astra Architecture Decision Package

**Verdict:** ARCHITECTURE_READY_FOR_SPEC_DRAFTING for a later bounded Gate-0
specification. This is not implementation approval, runtime validation, or
authorization to process protected media.

**Evidence boundary:** issue #3; the preserved v1.0 report
(c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af),
Phase-0.5 synthesis, curated notes, and targeted provider documentation.
Current documentation does not prove execution, quality, cost, account access,
retention, or local model feasibility.

**Execution provenance:** `Astra` is the historical name of issue #3 and this
architecture gate. The run itself was mixed-model: Astra began the task but
exhausted its usage window early; Terra Medium completed the lead synthesis and
closeout. The artifact name therefore identifies the workflow/gate, not a claim
that every decision was generated or independently reviewed by Astra. A later
independent post-audit six-cycle review is recorded in
`docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`.

## 1. Executive architecture verdict

The accepted architecture is a small evidence-preserving retrieval experiment,
followed by independently justified representation, reliability, and editing
gates. It freezes conceptual contracts and safety invariants while keeping
technology choices reversible. It rejects the v1.0 programme-shaped pipeline as
the next build scope.

## 2. Problem statement Astra accepts/rejects

**Accepted:** an editor needs to find a useful known visual moment in a local
archive faster than with transparent filename/path metadata search.

**Rejected for Gate 0:** full semantic understanding, exact-origin search, audio,
editorial taste, automated Reels, frame-accurate editing, archive scale, and a
multi-provider product.

## 3. Major v1.0 assumptions retained, modified, or rejected

| v1.0 premise | Astra disposition |
| --- | --- |
| Semantic retrieval precedes editing. | Retained, narrowed to one retrieval question. |
| Semantic evidence differs from frame/PTS evidence. | Retained and made a typed contract. |
| Source media needs provenance and preservation. | Retained as a hard invariant. |
| VDF creates a canonical archive. | Rejected; it creates reviewed match evidence only. |
| Local-first plus named DeepSeek/Gemini roles. | Modified: Gate 0 is local; cloud roles are Gate-1 hypotheses. |
| Qwen, Qdrant/LanceDB, fusion, and UI are early architecture. | Rejected for Gate 0; reversible/deferred. |
| One 10-hour/400-hour path proves the concept. | Rejected; gates answer different questions. |

## 4. Phase-0.5 contradictions and resolutions

| Contradiction | Astra resolution |
| --- | --- |
| 60–120min, 10-hour, and 400-hour work were all called PoC. | Gates 0, 1, and 2; Gate 3 is an independent editing/QC branch. |
| Multiple records claimed truth ownership. | Immutable identity/evidence records are authoritative; state/index/UI/metrics are rebuildable projections. |
| Evidence, status, and time were overloaded. | Assertion-level evidence, separate namespaces, typed intervals. |
| Audio had no class. | Add AUDIO_OBSERVED; preserve the existing four distinctions. |
| VDF could affect inclusion. | Relation, review, and presentation policy are separate. |
| Cloud fallback conflicted with privacy. | Dispatch consumes an exact effective policy decision; Gate 0 has no cloud. |
| UI/edit/queue leaked into the first experiment. | They are prohibited Gate-0 dependencies. |

## 5. Final gate ladder

| Gate | Question | Inputs/outputs | Promotion and failure |
| --- | --- | --- | --- |
| 0 diagnostic | Does one local sampled-visual arm improve early useful-moment discovery? | Authorized 60–120min local corpus; baseline; one arm; manifests, rankings, judgments, metrics, failure ledger. | Owner reviews validity, quality, operations, safety. Invalid protocol stops; quality/resource failure is valid negative evidence. |
| 1 benchmark | Which representation/capability merits broader study? | Fresh source-disjoint stratified corpus; fixed protocol; one named arm/question at a time. | Requires valid Gate 0 and preregistration. |
| 2 reliability | Does an accepted workflow need scale/resume infrastructure? | Measured capacity target and fault cases. | Add only a mechanism shown necessary. |
| 3 editing/QC | Can eligible candidates become attributable outputs? | Source-native timing fixtures, human decisions, output policy. | Requires temporal round trip and reviewed output evidence; not dependent on archive scale. |

No automatic promotion exists. The owner records approval referencing the
evaluated run, validity result, safety result, and exact next question.

## 6. Canonical conceptual identity/data model

The model is defined in the Astra Canonical Contracts document. It separates
occurrence, revision, byte identity, artifact, attempt, invocation, assertion,
relation, representation/index, judgment, and policy decision. Every output
resolves to immutable input revisions and an attempt; mutable views are
reconstructible or visibly unavailable.

## 7. Evidence/assertion policy

Each claim is one assertion-level class: MEASURED, MATCHED, VISUALLY_OBSERVED,
AUDIO_OBSERVED, or EDITORIAL_INFERENCE. The envelope records subject, modality,
coverage, producer, uncertainty, review, supersession, and retention.
NOT_OBSERVED is availability, never a null-field promotion. A measured timestamp
does not measure an action; review acceptance does not convert an audio/model
claim into a frame-accurate fact.

## 8. Namespaced status model

Stage, provider, assertion, review, benchmark, and edit/QC statuses use separate
fields. Provider PARTIAL preserves coverage gaps and cannot become a successful
stage, assertion, or benchmark. Benchmark PASS requires a valid protocol and
named metric rule. Full mappings are in Canonical Contracts.

## 9. Typed time-domain contract

Intervals name source revision, stream, domain, origin, endpoints, endpoint
semantics, time base/rate, mapping artifact, precision, evidence, producer, and
refinement eligibility. Domains are semantic seconds, technical window, matched
offset, source PTS, source frame, proxy time, timeline time, and rendered output.
Only deterministic source-native measurement can create an eligible source PTS/
frame interval; only human editorial decision selects it for a later plan.

## 10. Security/egress policy contract

Discovery authorization binds occurrence/locator/custody before bytes are first
read and permits only local read-only hashing/probing. An effective policy then
binds the observed source revision and occurrence context, sensitivity/consent,
purpose, artifact types, processing boundary/provider/model, approval, retention,
expiry, and egress digest/limits. Dispatch checks it before non-discovery
derivatives or transfers. Unknown, expired, and revoked decisions deny, including
governed cache access; immutable provenance remains. Browser keys and direct
browser provider dispatch are prohibited. Gate 0 is local-only.

## 11. Retrieval/provider capability architecture

Provider family does not imply capability. A descriptor identifies operation,
input/output modalities, input mode, requested/resolved model, runtime/API
revision, configuration, timing semantics, policy eligibility, and validation.
Tagged results distinguish embeddings, observations, transcription, and reranking.

Targeted public documentation verification on 2026-09-12:

| Claim | State | Architecture effect |
| --- | --- | --- |
| Gemini video understanding documentation describes video input with audio/visual processing and static/agentic modes. | VERIFIED_CURRENT documentation only | Native-video transport never proves frame precision. |
| Same Gemini guide documents static-mode custom FPS/clipping and default sampling. | VERIFIED_CURRENT documentation only | Record requested coverage; do not infer exhaustive observed frames. |
| DeepSeek's current change log documents native multimodal visual understanding for V4.1-Flash, called with `deepseek-flash`; the previous V4 Flash Vision Exp model is retired and `deepseek-v4-flash-vision-exp` is temporarily routed to V4.1-Flash for compatibility. | VERIFIED_CURRENT documentation only | Preserve requested model name, resolved backend identity, and input mode as separate provenance fields; the legacy name does not prove retired weights are active. |
| Current documentation does not establish this account's exact response-side resolution, eligibility, retention, quality, or undocumented audio/video limits. | UNVERIFIED_CURRENT boundary | Future adapter validation must re-check current docs/API and record the resolved identity; do not infer runtime behavior from a compatibility alias. |
| Provider runtime, account eligibility, retention, quality, pricing, local Qwen fitness, TwelveLabs comparison. | UNVERIFIED_CURRENT | No provider winner or cloud role is frozen. |

The earlier audit was directionally correct that `deepseek-v4-flash-vision-exp`
was no longer the current model identity, but it did not preserve the distinction
between a retired requested name and the documented compatibility route. The
current correction records both the requested identifier and the unresolved
response-side backend identity.

Gate 0 admits one local text-to-sampled-visual-window arm. Local, DeepSeek,
Gemini, and TwelveLabs are later policy-qualified benchmark arms with disjoint
capabilities rather than a forced common service.

## 12. Vector/index/reindex architecture boundaries

Gate 0 permits exact local scoring and local derived vector artifacts. Space
identity captures model/weights, preprocessing, pooling, runtime, dimensions,
dtype, normalization, metric, and compatible query/index encoders.
Representation identity adds revision/window/sampling/attempt/output lineage.
Indexes are rebuildable projections. Changed space/window requires side-by-side
regeneration; no mixed-space or in-place winner claim. Vector DB, ANN, fused
vectors, RRF, weights, and routing belong to Gate 1/2 evidence.

## 13. Dedupe/canonicalization policy

VDF is WRAP, BENCHMARK, OPTIONAL: a later CLI relation source after fixture,
license, and operation review. It is not source-code dependency. Match
observation, review state, and presentation policy are distinct. No relation
deletes, rewrites, excludes, demotes, or skips a source without a separate
explicit policy and benchmark impact record.

## 14. Gate-0 experiment contract

The companion Gate 0 contract fixes corpus authority, 32 text-to-visual queries,
two-human labels, a transparent metadata floor, one local arm, typed windows,
artifacts, query-macro grade-2 Hit@10, provisional budgets, failure semantics,
repeatability, and limited pass authority. Its corrected 2 FPS profile samples at
0.5-second intervals. The metadata baseline is deliberately a floor, not a
validated model of human manual scrubbing or a strong production search engine.

## 15. Later benchmark strategy and promotion rules

Gate 1 uses fresh source-disjoint stratified data and one declared uncertainty:
another representation, window profile, modality, cloud capability, stronger
baseline, or fusion method. All arms share task definition, labels, policy
eligibility, identity/time contracts, resource/failure accounting, and outcome
rules. Gate 2 starts only with a measured capacity/recovery deficit. Gate 3 has
separate technical and editorial evidence.

## 16. Reuse matrix

| Reference family | Disposition | Boundary |
| --- | --- | --- |
| Video Duplicate Finder | WRAP, BENCHMARK, OPTIONAL | CLI relation evidence; AGPL/reuse and fixtures first. |
| FFmpeg/ffprobe | WRAP | Deterministic inspection/render tool with provenance. |
| SAGE | REIMPLEMENT, BENCHMARK, OPTIONAL | Comparison/coverage concepts only. |
| video2reel | REIMPLEMENT, BENCHMARK, OPTIONAL | Downstream candidate-to-render ideas. |
| Indexing-Tooling | REIMPLEMENT | Progress/failure isolation only. |
| Content Recommendation | REIMPLEMENT, BENCHMARK | Retrieval pattern, not cloud topology. |
| Content Intelligence | REIMPLEMENT, OPTIONAL | Structured enrichment shape only. |
| TwelveLabs DeepResearch | OPTIONAL, REIMPLEMENT | Post-retrieval enrichment only. |
| official TwelveLabs MCP/plugin patterns | ADAPT, OPTIONAL, BENCHMARK | Future async interface idea. |
| multi-modal-video-search | REIMPLEMENT, ADAPT, BENCHMARK | Gate-1 modality/fusion hypothesis. |
| video-embeddings-evaluation-framework | BENCHMARK, ADAPT | Metric discipline only. |
| Crop & Seek | REIMPLEMENT, OPTIONAL | Future reference-image UX. |
| Creator Discovery | ADAPT, REIMPLEMENT | Candidate/cache UX, no title identity. |
| Brand Integration Assistant | REIMPLEMENT, BENCHMARK | Multi-signal idea; unsafe routes excluded. |
| Recurser | REIMPLEMENT, OPTIONAL | Future feedback-loop shape only. |
| Google Video Analyzer | ADAPT, BENCHMARK, OPTIONAL | Timeline/progress concepts, no provider coupling. |
| OTIO/Premiere layer | OPTIONAL | Gate-3 interchange candidate. |

This is not license clearance; copied/adapted source needs separate license,
notice, distribution, and security review.

## 17. Google Video Analyzer disposition

Preserve the imported project untouched as static evidence. Retain only future
timeline, upload/progress, structured timecoded display, and comparison/demo
concepts. Reject browser credential injection, direct Gemini-shaped flow, file
lifecycle assumptions, and any Gate-0 UI dependency. A later UI consumes a
read-only result projection and never becomes the provider or policy boundary.

## 18. Editing/QC future boundary

semantic candidate → deterministic source-native refinement → measured source
PTS/frame interval → human editorial decision → versioned edit plan → render
with source/output mappings → technical and editorial QC assertions.

Each transition preserves prior evidence and names a source revision. Refinement
proves technical range, not semantic boundaries. OTIO, Premiere, rendering, crop,
Reel planning, and AI QC remain Gate-3 choices.

## 19. Orchestration/scale promotion conditions

Gate 0 is a bounded explicit run with manifests/attempts, no generic event
platform. Gate 2 may add durable queue/event projection only after a predeclared
workload/fault test shows the simple run cannot meet capacity, restart,
change-detection, or recovery targets. Add vector persistence, leases, backoff,
Drive materialization, proxy lifecycle, or cache controls only to solve an
observed deficit.

## 20. Decision register

The normalized register is in docs/architecture/ASTRA_DECISION_REGISTER.md.

## 21. WHAT NOT TO BUILD YET

- Full-archive indexing, Drive synchronization, automatic caching, source rewrite.
- Cloud dispatch, browser provider access, fallback, winner selection, uploads.
- VDF execution/canonicalization, automatic deletion, match-driven pruning.
- Qdrant/LanceDB, durable scheduler/event system, proxy manager, MCP orchestration.
- ASR, fusion, reranking, scores, reference image/video retrieval, model tournament.
- Google Analyzer refactor, UI, OTIO/Premiere/export/rendering, Reel planner, AI QC.

## 22. Residual blockers and unknowns

Architecture is not blocked, but Gate-0 execution is blocked until authorized
local corpus/retention decision; named owner and two label reviewers; frozen
source-disjoint split/query/gold manifest; offline-capable local model with
license/smoke feasibility; and target-machine capacity observations. Provider
quality/cost/retention, cloud eligibility, local runtime, VDF performance, VFR
fixtures, and edit round trips remain NOT_OBSERVED or UNVERIFIED_CURRENT.

## 23. Final verdict: ready/not ready for implementation-spec drafting

**ARCHITECTURE_READY_FOR_SPEC_DRAFTING.** A later task may draft a precise
Gate-0 implementation specification from these contracts without re-deciding
architecture. The project is not implementation-ready; actual execution must
pass its preflight/runtime gates. `docs/implementation-spec-v1.1.md` is now an
architecture-audit-complete stub awaiting that separate drafting task.
