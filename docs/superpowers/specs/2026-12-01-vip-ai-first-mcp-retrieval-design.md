# VIP — AI-first, MCP-enabled video discovery and quality-first indexing

**Date:** 2026-12-01  
**Decision:** OWNER_APPROVED_PRODUCT_DIRECTION — DOCUMENTATION ONLY  
**Scope:** Consolidated product and architecture decisions following the ten-video comparative investigation.  
**Canonical reconciliation base:** `9ac97331f4a63902d9f0eb292c18126e888827ac`. This is the observed pre-change main commit, not a new implementation certification.  
**Supersedes:** the active Reels/rough-cut product outcome in [ADR-0004](../../decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md) and the [2026-11-22 design](2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md), only as to current product purpose, priorities and finish line. Preserve both historical documents, frozen experiments, accepted evidence, Gate contracts and existing implementations.

## 1. Owner intent and product outcome

VIP is an AI-first, local-first video discovery and archive exploration system for a large performing-arts archive (target approximately 400 hours). Its job is to find relevant source videos and useful moments in them, return source-attributed temporal candidates, and make these candidates easy to inspect visually and play back. The user should be able to describe a desired scene, movement, object, formation, setting or editorially useful moment in natural language, rather than depend on predefined labels.

AI is the primary mode, not an optional afterthought. The Owner expects to use AI almost all the time. Direct local semantic search remains available when no account is connected, the provider is unavailable, a usage limit is reached, the network is unavailable, or the user simply prefers it. The desktop operator interface and headless MCP access are both first-class product surfaces.

The Owner explicitly prioritizes quality of future retrieval over the initial indexing time. A longer initial build is acceptable if it demonstrably improves useful search results. The examples of one, two or three weeks are illustrative, not measured runtime targets or unconditional resource budgets. This is **index and retrieval optimization**, not necessarily training or improving model weights.

### Current scope and preserved deferred scope

| Capability | Disposition |
| --- | --- |
| Inventory, source provenance, local indexing, source-native temporal evidence | IN CURRENT SCOPE |
| Natural-language, terminology-aware and AI-agent-assisted search | IN CURRENT SCOPE |
| Multiple temporal/visual representations and geometric supporting evidence | IN CURRENT SCOPE; exact profile selection evidence-dependent |
| Independent local MCP service and direct Codex use | IN CURRENT SCOPE; integration pending |
| Dedicated desktop operator interface, visual library, search, collections, incremental indexing | IN CURRENT SCOPE |
| Contact sheets, filmstrips, cached hover scrubbing, original-source playback/seek | IN CURRENT SCOPE |
| Automated clipping/cutting, rough-cut assembly, Reels generation, montage, sequencing, timeline/edit-plan generation, NLE handoff, rendering, media export and output QC | DEFERRED — OUT OF CURRENT PRODUCT SCOPE |
| New model training/fine-tuning, replacement or additional provider/model acquisition | DEFERRED PENDING EVIDENCE AND SEPARATE AUTHORIZATION |

Deferred is not deleted, disowned, or permanently rejected. Retain all existing code, tests, contracts, historical acceptance records, architecture rationale, branches and assets for editing/QC and Reels. Do not remove working modules merely to make the repository match the new product scope. Do not include the deferred capabilities in the active product completion denominator, require them as dependencies of discovery, or resume their development merely because historical plans describe them. Gate 3 remains preserved with its last recorded maturity/evidence and is parked by Owner scope; no promotion, demotion, re-certification or contract rewrite follows. Reopening editing requires an explicit future Owner scope decision, current dependency/authority assessment and a separately approved implementation plan. Search, source preview and playback do not authorize creation of edited media. Data/manifest handoff for search results is distinct from media export.

## 2. Basis and evidence limits

The recent private spike investigation compared ten distinct real archive videos using existing EmbeddingGemma 2 retrieval, local MediaPipe pose evidence and human-run ChatGPT/Gemini analyses. Conversation-level evidence reports a seeded draw from 86 inventory entries after Owner exclusions from 130 entries, 330 sampled frames, 59 contact sheets and MediaPipe detections on 288/330 sampled frames. The historical spike has reported 1,064 stored embeddings (710 CONTEXT, 60 ACTION, 294 FINE). These are historical research figures, not an archive-scale production index. The prior visual review described six active dance clips, one ballet classroom/context clip and three social/waiting clips; the later reviewer saw the previous evaluator outputs, so this is not a third blinded reference.

EmbeddingGemma 2 computes similarity between text and video representations; it did not generate definitive ballet labels. A high-ranked développé or cabriole query is a retrieval candidate, not a confirmed movement. Broad setting and descriptive visual cues appear promising; exact movement discrimination, independent expert accuracy and archive-wide recall are not established. MediaPipe pose coverage is not correct pose geometry, dance detection, stable subject tracking or ballet classification. Provider descriptions/agreements are provisional, not ground truth; sparse frames do not establish continuous motion, audio or exact event boundaries. Prior diagnostic language comparisons used different query formulations as well as languages, so English is a pragmatic default, not a proven universally superior language. Averaging French/English/Turkish embeddings did not consistently improve useful ranks in that sample.

The separate [research spike repository](https://github.com/Centaurioun/vip-embeddinggemma2-mediapipe-spike) is a candidate reuse source, not proof of canonical adoption. Its pinned historical [MR-01 results](https://github.com/Centaurioun/vip-embeddinggemma2-mediapipe-spike/blob/78a34995af8521955924200ae314b7d474107b02/docs/research/ballet/results-v1.md) record reproducibility and controlled 16/32-frame, 140/280-budget and temporal variation experiments. Score/rank differences without independent relevance judgments do not select the optimal profile. The more recent ten-video report is conversation/local evidence, not independently certified GitHub implementation evidence. Do not publish private manifests, paths, hashes, vectors, frames or individual participant data. External sharing authorization/rights are not established merely by the existence of evaluator outputs. No new authority to disclose or train on those outputs is granted.

## 3. Architecture choice

Considered alternatives: (A) only a standalone local search UI, which lacks the desired AI-first experience; (B) only a cloud/AI-driven system, which fails the offline/local fallback and custody requirements; (C) MCP only, which omits visual library and browsing; (D) adopt the entire Video Hub App or rebuild all components from scratch, which would duplicate or replace existing VIP work unnecessarily; (E) retain a shared local core with both a dedicated UI and an independent MCP adapter. **Select E.**

```text
       VIP desktop UI                         Codex / compatible AI client
         |    |                                      |
         |    +-- optional supported AI adapter -----+
         |                                           |
         |                                      VIP MCP server
         |                                           |
         +--------------- shared VIP core -----------+
                         | search + inventory + policy
                         | representation / temporal evidence
                         | preview / source availability
          semantic index | pose evidence | preview cache | source catalog
                         |
                    immutable source archive
```

There is one shared core and one authoritative source/index identity model, not a separate search implementation for each client. The UI may call the shared core or local service directly; it is not required to route all operations through MCP. The MCP server must be independently runnable without an open GUI, so Codex can use it as a local tool server/packaged plugin where supported. An optional in-app AI adapter may call the same search capability. Preserve a CLI or equivalent headless test/operation surface where already available. Use current existing code and compatible contracts before adding new libraries or services.

MCP tool families (capabilities, not frozen names/schemas): single and multi-query semantic search; similar video/moment retrieval; metadata and filtering; source and temporal candidate detail; cached overview/contact sheet/filmstrip; supporting pose evidence; source availability and archive inventory; user collections; index status. Read-only queries and privileged mutations must have separate authority. Default agent access is bounded read-only discovery. Do not expose unrestricted filesystem, arbitrary shell or source-edit functions via MCP. Return opaque identifiers and minimum necessary structured evidence; resolve private paths locally. Use bounded query/result limits, explicit unknown/failure states and policy enforcement at the tool boundary.

Use official, supported Codex/MCP and account-integration mechanisms. Native Codex MCP is the preferred first headless integration; an in-app Codex app-server/SDK or other supported account/API adapter is a later implementation choice, not a promise of eligibility or a subscription allowance. Confirm applicable provider/account terms, model availability and authentication at implementation time. Never bypass usage limits, reuse tokens outside permitted scope, export credentials or assume a local MCP tool means remote model inference/storage is local. AI is optional for direct search, not optional in the intended primary UX. Cloud sharing of protected media/derived evidence requires specific rights and authorization. The local query engine does not depend on an external AI service.

## 4. Search behavior

Preserve existing EmbeddingGemma 2 and MediaPipe as preferred research/reuse candidates; verify their compatibility and admission into canonical product code. No new model download, training, wholesale replacement or archive re-index is authorized by this document.

### Terminology and multilingual entry

Keep canonical French terms and original accents. Support Unicode normalization, case-insensitive/diacritic-insensitive lookup, curated aliases and bounded fuzzy/phonetic matching for common Turkish spellings (arabesk → arabesque, atitüd → attitude, pile/pliye/plie → plié, tendo → tendu, degaje/degage → dégagé, develope/developpe → développé, piruet/pirüet → pirouette, röleve/releve → relevé). These are proposed search aliases, not authoritative Turkish terminology. Preserve ambiguity: arabesk may mean music, and fuzzy matching must not silently override a user's actual intent. Normalize lookup text, not stored canonical terminology. Without AI, use the original query and local dictionaries/known aliases; unknown terms remain searchable rather than blocked.

English descriptive text is the preferred semantic query formulation. French canonical terms and other languages remain available. No compulsory multilingual embedding average. Distinguish alias/lexical matching from semantic video similarity; natural-language queries remain open vocabulary beyond any fixed concept bank. Expand concept coverage beyond ballet-specific movements to general motion, dance types, formations, environment, camera framing, non-dance social/behind-the-scenes footage and editorial usefulness.

### Agentic retrieval

With AI available, default to a bounded multi-query workflow: interpret intent and constraints; translate/rewrite into natural English when useful; generate several complementary queries (canonical term, visual description, context, component motion); execute independently against appropriate local profiles; deduplicate by source occurrence/revision and temporal evidence; fuse/rerank; optionally refine with supporting local geometric or authorized visual evidence; return grounded results with uncertainty. Additional query rounds may be useful but must be bounded and must not silently broaden required criteria.

Rank fusion (e.g. reciprocal rank fusion) is a proposed candidate, not an accepted winner. Keep original scores/query provenance and compare with single-query baseline; do not combine unrelated model spaces or treat cosine scores as probabilities. Preserve compound intent/constraints, distinguish broad matches from strict matches and allow abstention. A component pose alone is not proof of a full movement. Search results should include source identity, candidate time interval, evidence basis, availability, preview references and a useful explanation, not merely a score. Show raw scores in diagnostic detail where useful.

## 5. Quality-first indexing, not maximum computation

The Owner accepts substantially longer initial processing if it buys materially better retrieval and durable future reuse. Decide parameter values from measured search usefulness before committing the full archive. The following are distinct variables:

| Variable | Existing / historical experiments | Proposed options, not fixed values |
| --- | --- | --- |
| Frame sampling | 32-frame CONTEXT representation; 16/32-frame controlled tests; 1 Hz/2 Hz sampled MediaPipe/evaluator evidence in later comparison | denser frame inputs, including 0.5, 0.25 and 0.1 s spacing when supported |
| Window length | CONTEXT ~10 s; ACTION ~5 s; FINE ~1 s, selective coverage | other scales and ultra-fine subsecond representation where justified |
| Window stride | profile-specific | overlapping windows, e.g. 25/50/75% overlap |
| Model visual budget | 140/280 tested settings | other verified supported budgets and actual retained frames/tokens |
| Spatial representation | full frame | full frame plus independently specified subject/ROI variants |
| Temporal sampling policy | native-PTS sampling | scene/motion-aware complementary sampling |
| Pose evidence | sampled pose landmarks | denser sampling, visibility gates and validated multi-person temporal association |
| Search and fusion | existing vector ranks | query expansion, profile-aware search, reranking, diversity and temporal deduplication |

Sampling interval, frame count per embedding, temporal window length, stride and visual token budget are independent. Do not imply that the prior model used only one frame per second or that every sampled frame requires its own embedding. Do not assume the model supports any particular proposed frame count or token configuration. More samples can capture short events or overwhelm the representation with redundant frames; shorter windows may lose movement context. Overlap can reduce boundary failures but duplicate candidates. Multiple compatible representations may coexist and be queried together; do not collapse their provenance or silently mix incompatible embedding spaces.

For 400 hours, idealized nominal sampling counts at 1, 0.5, 0.25 and 0.1 s are 1.44, 2.88, 5.76 and 14.4 million samples respectively, before native-frame availability, deduplication and source boundary effects. These are not measured runtime, actual vector counts or JPEG storage requirements. Process inputs in memory or bounded temporary storage, retain only required durable vectors, evidence and intentionally selected previews.

Quality selection should use a small bounded representative corpus, comparable candidate opportunities, positive and hard-negative evidence, mixed dance/non-dance and context/motion queries, recorded model/processor configurations and held-out evidence where available. Compare useful result precision/first-hit rank, temporal relevance, missed positives only under a valid denominator, duplicated hits, coverage/abstention, indexing cost, memory and storage. Independently adjudicated reference evidence is needed for accuracy claims; provisional AI observations can diagnose failures but are not expert labels. Prior results can guide hypotheses, not silently become an independent test set. Prefer the highest demonstrated useful retrieval quality within supported resource/authority limits; equal quality favors less redundant work. Do not block usable product development on a giant exhaustive experiment.

Use independently versioned representations, immutable sources, resumable/checkpointed jobs and incremental reuse of unchanged sources. Retain configuration identity, source occurrence/revision, stream, native integer PTS/rational timebase, selected-frame provenance, actual model/processor identity, coverage and evidence state. A new profile may be added without erasing older profiles. A model-space change requires a distinct namespace and compatibility rules, not silent mixing. Re-index only affected derived artifacts when source/config changes warrant it. Archive-scale storage/restart and throughput mechanisms require measured justification, not automatic adoption of a particular vector database, queue or distributed stack.

## 6. Visual archive and Preview Engine

The [Video Hub App](https://github.com/whyboris/Video-Hub-App) is the preferred UX/reuse reference, not the replacement core. The Owner already has a fork; select existing usable components from that fork/upstream and VIP before rewriting. Reviewed upstream examples at tree `0340da6366b0c7d6309d7df08338e1abfa5e4b16` include [extraction](https://github.com/whyboris/Video-Hub-App/blob/0340da6366b0c7d6309d7df08338e1abfa5e4b16/node/main-extract.ts), [async cache/scan](https://github.com/whyboris/Video-Hub-App/blob/0340da6366b0c7d6309d7df08338e1abfa5e4b16/node/main-extract-async.ts), and [filmstrip view](https://github.com/whyboris/Video-Hub-App/tree/0340da6366b0c7d6309d7df08338e1abfa5e4b16/src/app/components/views/filmstrip). The reviewed code constructs horizontal image strips from duration-spaced FFmpeg seeks, uses cached previews and hover offsets, and detects new files. Reuse suitable code with its MIT notice and dependency/license obligations intact, without a new administrative workstream. The Owner's convenience preference does not waive license conditions. Do not copy upstream source deletion/cache cleanup behavior or approximate seek arithmetic into native-PTS evidence contracts. No wholesale fork migration.

Preview sampling is separate from analysis/index sampling. Three useful visual layers are whole-video contact sheet (duration-spread, e.g. 12–20 frames, compact, correct aspect ratio, little unused padding); filmstrip for whole source or matched interval (chronological ordered frames and time labels); and hover scrubbing from cached thumbnails/sprites (no live decode needed for an available cache). Add denser match detail only where useful. For a ten-minute video, 0.1 s nominal analysis sampling yields roughly 6,000 samples; a 20-frame whole-video overview still spans the ten minutes. Do not display all 6,000 as the overview or pretend the overview covers continuous motion. Reuse analysis-decoded pixels when compatible, but preserve separate policies and provenance. Cached match previews may be absent; do not fabricate them.

Use compact local JPEG/WebP or existing compatible local image codecs/tools, appropriate resolution and quality, and a cache policy bound to source revision and preview configuration. Prefer local compression (FFmpeg/Pillow or existing tools) over TinyPNG/cloud compression; no external image upload or account/quota circumvention is authorized. Preserve full-resolution source and relevant detail where needed. Precompute reusable visual cache during authorized indexing, avoid decoding on every search, and support incremental scan of new/changed files. Do not treat a temporarily disconnected disk as a deleted source or trigger destructive cleanup.

## 7. Operator UX and source availability

Proposed surfaces: **AI Search** (default), **Video Library** (Video Hub-style visual browsing, thumbnail/filmstrip/contact sheet, hover scrub, metadata filters, play/seek), **Collections** (saved source-attributed moments, not timelines or edit plans), **Index Manager** (watched/selected folders, new/changed sources, status, resume), **Settings** (supported AI account connection, local fallback, index/preview settings). These are agreed capability surfaces; exact native/web-desktop framework, screen layout, tool names and schemas are implementation decisions.

Results prioritize visual previews, source and time ranges, match reasons, uncertainty and availability over raw numeric scores. Open/play the original source at a candidate location where available. Source absence is visible; cached previews and index can remain accessible with the disk detached. If a preview is missing too, still show the available indexed evidence and clearly mark missing playback/visuals. No automatic source download/materialization or restoration. Users can browse the library without AI and search with no GUI via MCP. Accessibility: keyboard-accessible equivalent to hover, visible focus, clear non-color-only state and media controls.

## 8. Invariants and success criteria

Preserve all canonical evidence classes: MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE; NOT_OBSERVED is a state, not a sixth class. Source media remain immutable; source occurrence, revision and bytes identity are distinct. Semantic/provider timestamps are candidate regions, not exact cuts; source-native integer PTS/rational timebase and stream/frame evidence govern exact source positions; never use seconds × nominal FPS for VFR identity. A measured frame location does not establish semantic correctness. Preview creation and original playback are not authorization for edited media export. All existing private-data and execution boundaries remain in force.

Product success: a real natural-language request returns useful ranked source-attributed moments; the user can understand/inspect/seek the results or continue through MCP without a GUI; the same local engine supports disconnected AI fallback; missing disks/caches are honest states; and durable index quality, latency, useful coverage, incremental operation and resource costs can be evaluated on authorized workloads. No requirement for a generated Reel or edit/export to complete this product scope. Preserve historical editing acceptance separately. Synthetic tests and provider agreement alone are not authentic retrieval quality. Full 400-hour execution, new dependencies/models, provider disclosure, training, protected media operations, production deployment and Gate promotion require separate explicit authority.

## 9. Six-cycle consolidation

1. **Intent:** search and visual discovery are the final active deliverables; editing/assembly removed from the finish line, retained for possible future reactivation.
2. **Alternatives:** select shared core + independent MCP + desktop UX; reject AI-only, UI-only, whole-app replacement and premature training. Prefer existing code and approved tools.
3. **Causality:** distinguish sample rate, window length/stride, token budget, spatial representation, query wording and reranking. Measure search utility rather than equating more compute with more quality.
4. **Execution:** preserve current research; use incremental, resumable, versioned indexing and shared contracts. Prefer small usable increments, dependency-safe parallelism only where useful, and existing verified code rather than another evaluation infrastructure project.
5. **Adversarial review:** handle term ambiguity, false positive similarity, correlated windows, missing sources/caches, interrupted jobs, incompatible embeddings, AI unavailability, sensitive-data leakage and unsupported integration. Preserve exact native timing and enforce disclosure boundaries.
6. **Closure:** record Owner direction in canonical documentation; implementation plan only after appropriate approval and current code inventory. Open choices are exact profile settings, concrete MCP schemas/authentication/adapter, desktop implementation and compact preview codecs/layout. No new benchmark, implementation or archive operation is started by this consolidation.

## 10. Planning handoff and reconsideration

The next authorized planning task, when requested, should reconcile canonical implementation and reusable private spike/UI components; map the smallest practical shared-core, local search, MCP and visual-library delivery path; identify evidence-based profile choices before expensive full indexing; and avoid re-opening settled product brainstorming. A bounded diagnostic may run only with explicit execution authority and must answer a concrete quality question. Use Superpowers brainstorming consolidation and, after design approval, writing-plans; TDD for behavior changes, systematic debugging for actual failures, code review and verification before completion. Keep verification proportionate; do not manufacture agents, duplicate experiments or Gate promotions.

Reconsider deferred editing/production only on explicit Owner request after discovery utility is established. Reconsider new models/training only when measured retrieval deficits remain after query/representation optimization. Reconsider high-density profiles only when their measured incremental value justifies them. The 5+5 evaluation protocol is preserved as an optional future diagnostic, not a mandatory next step or substitute for human gold. Historical records and prior decisions remain intact; this new prospective scope takes precedence for current product planning.

**Documentation adoption only.** No code, model, source, private research artifact, external provider, Gate maturity, production grant or runtime has been changed by this decision.
