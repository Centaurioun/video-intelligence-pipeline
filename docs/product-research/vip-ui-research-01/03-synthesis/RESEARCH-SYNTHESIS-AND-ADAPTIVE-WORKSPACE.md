# VIP-UI-RESEARCH-01C — Independent synthesis and Adaptive Workspace assessment

**Date:** 2026-12-12. **Status:** research recommendation / Owner review pending. Documentation only.  
**Authority:** Owner requested an independent critical synthesis of Research A and B, Superpowers brainstorming, six cumulative refinement cycles and a separate PR. Owner already explicitly selected the name and principle **Adaptive Workspace**, plus a modular, easily changeable UI, after the research arms were launched. That is an accepted product-design principle, not approval of a specific layout, framework, component architecture, implementation plan, or any operational action.  
**Scope:** evaluate findings, decide which recommendations merit design exploration, preserve alternatives and qualification gaps. No product code, dependency, model, archive, provider, Gate, production, main, or engineering-controller change; no merge. No new independent competitor investigation or visual prototype requested.

## 1. Executive decision

**Clean-sheet user experience; selective reuse of verified technical investments; one shared discovery core; modular Adaptive Workspaces.** Do not mistake the current engineering inspection surface for an approved end-user design. Equally, do not rewrite a working backend, bridge, cache or native component simply to make the GUI look new. The current UI is a technical reference and possible reuse inventory, not the layout specification.

Research B is the requirements and authority baseline, subject to explicit Owner decisions and governing repository records. Research A is an evidence-backed option catalog, not a second requirements catalog. A+B convergence strengthens the rationale for visual local-first discovery, but cannot demonstrate usability, throughput, ranking quality or operational completion. Requirements tell us what jobs must work; external evidence tells us possible means; only qualified evidence can establish which means are appropriate. The Owner's newer Adaptive Workspace direction adds a missing presentation decision without changing retrieval semantics or the completion-first policy.

Recommend a small shared product shell and task-led workspace projections, rather than four independent UI implementations, a mandatory single fixed view, or an arbitrary docking/plugin platform. Start from the existing approved discovery journeys; select and explore the smallest coherent initial workspace set with the Owner. No new modality or speculative backend optimization is a prerequisite merely because a competitor offers it.

## 2. Immutable inputs and independent readback

| Input | Pinned reference | Observed scope |
|---|---|---|
| Shared canonical base | [8b726fdb38835b808deddf6a654b22575abb3889](https://github.com/Centaurioun/video-intelligence-pipeline/commit/8b726fdb38835b808deddf6a654b22575abb3889) | Current main readback at opening; PR #337 handoff only |
| A — outside-in | [PR #340](https://github.com/Centaurioun/video-intelligence-pipeline/pull/340), [head 17e15b604ea5c3094ea107fd03106b1afa6fb704](https://github.com/Centaurioun/video-intelligence-pipeline/tree/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in) | Open draft, unmerged, same base, two commits, seven added Markdown files, 502 additions, zero deletions |
| A independent freeze | [76c55a2bb837fd68b74ccb03a858104d17aa764d](https://github.com/Centaurioun/video-intelligence-pipeline/commit/76c55a2bb837fd68b74ccb03a858104d17aa764d) | Freeze-to-head comparison: two added reconciliation/handoff documents, no changes to frozen documents |
| B — inside-out | [PR #339](https://github.com/Centaurioun/video-intelligence-pipeline/pull/339), [head 359c91a178c703427bbfc48ddd53f2930e4c8eff](https://github.com/Centaurioun/video-intelligence-pipeline/tree/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out) | Open draft, unmerged, same base, two commits, five added Markdown files, 441 additions, zero deletions |
| B frozen needs | [ef69b7ce289e4fe0d615ebdbc933a32fa592c566](https://github.com/Centaurioun/video-intelligence-pipeline/commit/ef69b7ce289e4fe0d615ebdbc933a32fa592c566) | Freeze-to-head comparison: four added documents, frozen needs unchanged |
| B audited engineering snapshot | [009da153779fd9a6d77bf08d3335d6bf8bb9457a](https://github.com/Centaurioun/video-intelligence-pipeline/commit/009da153779fd9a6d77bf08d3335d6bf8bb9457a) | Historical unmerged technical snapshot; do not attribute its contents to main |
| Newer engineering continuation | [adc769806f22d392e6102294bb94045053cd5e95](https://github.com/Centaurioun/video-intelligence-pipeline/commit/adc769806f22d392e6102294bb94045053cd5e95) | Remote codex/vip07-r193-runtime-readiness-20261209 observed at opening; R275 Personal Local proposed design |

### Primary document register

- A1 [Independent findings](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/01-INDEPENDENT-FINDINGS.md).
- A2 [Source evidence and reuse](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/02-SOURCE-EVIDENCE-AND-REUSE.md).
- A3 [Visual reference atlas](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/03-VISUAL-REFERENCE-ATLAS.md).
- A4 [Eight cycles](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/04-BRAINSTORMING-AND-REFINEMENT.md).
- A5 [Post-freeze reconciliation](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/05-POST-FREEZE-VIP-RECONCILIATION.md).
- A6 [Research verification/handoff](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/06-RESEARCH-VERIFICATION-AND-HANDOFF.md); delivery claims separately checked where stated above, not a repeat upstream audit.
- B0 [Frozen needs catalog](https://github.com/Centaurioun/video-intelligence-pipeline/blob/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out/00-FROZEN-INITIAL-NEEDS.md).
- B1 [Repository evidence](https://github.com/Centaurioun/video-intelligence-pipeline/blob/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out/01-REPOSITORY-EVIDENCE.md).
- B2 [Final requirements and journeys](https://github.com/Centaurioun/video-intelligence-pipeline/blob/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out/02-FINAL-REQUIREMENTS-AND-JOURNEYS.md).
- B3 [Refinement, acceptance and Owner decisions](https://github.com/Centaurioun/video-intelligence-pipeline/blob/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out/03-REFINEMENT-ACCEPTANCE-AND-OWNER-DECISIONS.md).
- G1 [Dec 1 AI-first product design](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md).
- G2 [Dec 8 completion-first policy R164](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/superpowers/specs/2026-12-08-vip-post-integration-completion-design.md).
- G3 [Canonical handoff R192](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/project/01_CURRENT_STATE_AND_HANDOFF.md).
- G4 [R275 Personal Local proposal](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/docs/superpowers/specs/2026-12-12-vip-r275-personal-local-mode-design.md).
- G5 [AGENTS.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/AGENTS.md) and [state maintenance](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/project/STATE_MAINTENANCE_PROTOCOL.md).
- O1 Owner conversation immediately following dispatch of A/B: user-selectable workspace presentation, modular and extensible UI, low resource overhead, one application/shared engine. Owner explicitly confirmed the Adaptive Workspace name. This source is conversation evidence, not yet a governing repository spec.

Git comparisons establish the freeze commits' additive successors and path scope, not that every research claim is correct, that historical source reads were blinded, or that every baseline blob was independently rehashed here. Original A/B investigators report source inspections, not runtime testing; both had common project orientation. No independent upstream license/benchmark reproduction. A's screenshots are references (some historical), not proof of live interactions or rights to redistribute. B's history uses selective summaries, not verbatim full transcripts. No meaningful numeric performance comparison exists. These are material limitations, not objections to using the research.

## 3. Critical cross-research assessment

| Question | Assessment and correction |
|---|---|
| Is VIP a diagnostic console? | No. Both A1 and B2 support a visual discovery product. The current engineering surface remains a useful inspection/reference surface, not a mandatory public information architecture. Preserve relevant functionality and accepted tests. |
| Should A define the features? | No. A is a catalog of approaches; B and Owner authority define tasks. Use A to solve B's concrete needs. Do not import competitor feature lists. |
| Are all B mandatory labels release blockers? | Not literally. B's 45 needs + R46 mix product outcomes, invariants, internal mechanisms, optional proposals and historical exclusions. R46 governs sequencing, not another feature. Preserve IDs/intent; separate eventual product target, first bounded journey, qualification dependency and implementation method. A required outcome may not require a specific UI control or engine change. |
| AI-first vs direct browse | Both first-class. AI-first means AI-assisted discovery is a primary workflow when available, not compulsory account/network, universal chat panel, default home tab or new separate ranking engine. External MCP remains independent even with GUI closed. |
| Source-diverse grouping | A's VideoSeek grouping is useful, but visual presentation grouping is not semantic reranking, identity or duplicate detection. Prefer expandable per-source groups or flat moment view over hidden rank changes; preserve all raw hits, evidence, stable order/tie-breakers and omitted-count semantics. Test transitive chains, long windows, split pages and query invalidation. No canonical group identity. |
| Whole-source vs match-context preview | Both valuable but different: cover image, duration-spread contact sheet, chronological context strip, cached scrub. One six-sample tile of early offsets is not a full-video overview. Independent derivative policy and admitted provenance; no extra embeddings merely to supply preview images. |
| Offline | Source absent, source changed/unverified, cache absent, index partial/stale, local runtime unavailable, AI disconnected and disclosure denied are different. Catalog access need not depend on AI, decoder or inference worker. No deletion, silent rebinding, fabricated preview or forced hydration. |
| Performance claims | A has patterns, B has risks, neither has measurements. No guarantee of instant UI or lower RAM for SwiftUI/Tauri. Require identical fixtures and process-tree measurements; optimize actual observed deficits. |
| Reuse economics | Prefer reuse of existing VIP functions/identities and compatible native code; adopt external behavior selectively. Permissive repo metadata is not complete file/asset/dependency clearance. AGPL code is not categorically unusable, but copying/linking/adapting requires a compatible licensing decision; no automatic import. |
| Editing and additional modalities | Keep editing/export/QC parked and no model/provider/db/stack migration from this study. Reference-image/video retrieval, pose, OCR/audio, negative semantic conditions, ordered-motion query and relationship engines remain conditional unless Owner clarifies existing scope or evidence shows a necessary gap. Already accepted capabilities may remain without a first-release control. |
| Independent research | The separation/freeze is credible at the Git scope level. Not literally blind or experimental proof. Do not count 16 refinement passes as 16 empirical validations. |
| Product maturity | B's engineering-complete/operationally-useful distinction is helpful; add an independent design/prototype qualification layer and distinguish readiness for a bounded pilot from target-archive acceptance. No Gate promotion, full-scale or production claim. |

## 4. Targeted current-code reconciliation (static evidence only)

At the newer engineering SHA above I reread the following exact files, not only B's summary.

| Source | Observation | Consequence / disposition |
|---|---|---|
| [SharedRetrievalViews.swift L105–125](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/apps/macos/VIPDesktop/Sources/SharedRetrievalViews.swift#L105-L125) | VIDEO_WINDOW detail explicitly says playback, preview, similarity and collection actions unavailable. | Concrete approved-journey action gap. Design availability and disabled reasons now; do not manufacture point/session references, fabricate seek or claim parity. Route-specific bounded remediation must be coordinated separately. |
| [preview_catalog.py L24–138](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/src/vip_fvs/preview_catalog.py#L24-L138) | synthetic-only six-sample JPEG generation and requested offsets 0–5 s. | Existing cache/admission investment remains; practical whole-duration and candidate-context preview generation not demonstrated by this implementation. Do not turn sample offsets into measured frame evidence. |
| [desktop_workspace.py L135–179](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/src/vip_fvs/desktop_workspace.py#L135-L179) | source availability reads full source digest, library default limit 50. | Static I/O risk; cheap provisional availability and verified action-time identity are distinct. Avoid weakening digest verification. Measure bytes read and latency before changing verification strategy. |
| [desktop_workspace.py L226–242](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/src/vip_fvs/desktop_workspace.py#L226-L242) | index_manager calls self.library(), derives source_count from current page; BOUND uses all over page; plan compares context.manifest with itself; activation_state STATUS_ONLY. | Potential incorrect archive-level count/coverage, including empty-page and >50-source cases; current manifest-vs-self plan not a real delta. Distinguish status-only placeholder from actual reconciliation. Design truthful known/unknown total and separate recovery. No runtime failure asserted. |
| [desktop_workspace.py L12–91](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/src/vip_fvs/desktop_workspace.py#L12-L91) | separate synthetic recovery startup actually loads previous manifest and plans previous/current, performs authorization/preflight. | Do not generalize status preview defect to all recovery logic. Preserve separate trust boundary. |
| G3/G4 | W06/B3 last accepted hold in canonical evidence; R275 proposes separate Personal Local path for prepared VIDEO_WINDOW, CLI first, no GUI design in slice, strict unchanged/no fallback. | No evidence here that W06 is resolved; R275 proposal is not an implementation, safe native launch or execution grant. Reverify route-specific status before any integration. |

B's older implementation findings not independently reread above (e.g. full hybrid action mapping, complete hover/accessibility inventory, all 42 file references) remain attributed to B's pinned snapshot. A's external code observations remain attributed to A2; no re-audit of the 22 upstream source/doc references was performed. No measured runtime findings in C.

## 5. Feature and mechanism decisions

Disposition vocabulary: **retain outcome** = already-approved direction/invariant (not completion); **recommend** = C design recommendation pending Owner design approval; **conditional** = preserve candidate, reopen on demonstrated need and proper grant; **defer/reject** = no present adoption. Presentation priorities do not change authority, evidence maturity or completion denominator.

| Topic / source | Disposition | Reason and boundary |
|---|---|---|
| Natural-language and AI-assisted retrieval, direct local fallback, multilingual original query + aliases, independent MCP (B N01–N07/N25) | Retain outcome | One qualified engine, explicit scope, uncertainty; no mandatory separate conversational UI, no implicit upload. |
| Useful ranking/diversity and attributable candidate (B N08–N10) | Retain outcome | Keep raw ranks, evidence and native coordinates; candidate is not cut boundary. Source grouping as optional projection rather than mandatory reranker. |
| Visual library, contact sheets, strips and cached scrubbing (A VHA/Mosaic; B N11–N14/N22) | Retain outcome; recommend static-first | Duration-spread overview and match context, aspect/orientation, no live decode per hover; non-hover accessible equivalent. Existing preview identities first. |
| Playback/seek, offline availability, collections (B N15–N18) | Retain outcome with route-specific eligibility | Inspect original only when safe; offline and saved durable references with precise unavailable reasons. No path-only identity, no source mutation or silent substitute. |
| Index status, selection, incremental/recovery (B N19–N24) | Retain outcome | Truthful total/coverage, known/stale/unknown, meaningful planned changes, explicit root and workload; no forced watch daemon or new scheduler. Quality-first initial analysis and independently budgeted preview. |
| B N26–N29/N42 | Non-negotiable invariants | Bounded read-only MCP, least disclosure, immutable occurrence/revision/stream/digest, evidence classes, no destructive automation or quota bypass. |
| Keyboard, resource responsiveness, context, filters, recovery and diagnostics (B N30–N34/N38) | Retain/infer practical outcome; recommend proportional design | N32 context preservation now strongly follows Owner workspace switch choice; not every history/metadata filter must be built. Unknown metadata != negative. Measure and expose only useful settings. |
| Similar moment/video (part of B N35) | Conditional/high-value | Prefer existing admitted route; distinguish semantic relation from duplicate and preserve all members. May be important for Owner's tasks but no new duplicate engine by default. |
| Image/video-reference, pose (B N35–N37) | Conditional | Preserve accepted backend route, show only qualified actions. No new modality, model download or pose pipeline blocker without clarified requirement and evidence. |
| Portable search-session/result-data handoff (B N39, earlier discussion) | Conditional | Useful for external MCP-to-GUI workflow, but durable session format, scoped references and disclosure policy need design. Start with existing supported result-data flow and simple local collections; not media export or cloud sync. |
| Automated editing/export/QC, training/acquisition, historical CLI-only/Reels finish line (B N40–N41/N45) | Deferred/preserved | Explicit Owner reopen required; no silent denominator expansion. |
| Resource caps, quota, pause/resume options (B N43) | Conditional | Practical safe job controls when required; do not expose every parameter or invent user need. |
| Real usefulness/Owner acceptance (B N44) | Retain outcome; qualification gate | Rights-cleared representative tasks and judgments, authorized route and denominator; no claim that full 400h indexed/qualified. |
| R46 | Binding prospective governance | Every optional addition needs concrete necessity, proper scope and authority. Research C is not an execution packet. |
| Adaptive Workspace + modularity (O1) | Accepted principle; recommend bounded implementation shape | One application, shared components/state, configurable presentation, task-led workspaces. Exact number, labels, default, framework and implementation remain open. |

### External source-reuse ranking (A2 IDs, not license approval)

| Reference | My decision |
|---|---|
| VHA-1–2 | Highest UX value: independent visual catalog, distributed samples, cached pointer-to-cell scrub with clamp/keyboard, portable offline browsing. Adapt behavior; source copying only if genuinely beneficial and cleared. VHA-3 is filename-token overlap, not semantic visual retrieval: reject as visual search substitute. |
| MOS-1–2 (Mosaic) | Highest focused derivative reference: cancellation, displayed aspect/SAR, orientation and tone mapping, bounded preview. Inspect only if existing generator cannot meet approved outcome; printed times/requested seeks not PTS; per-sample subprocess/temp image cost uncertain. No Rust/Tauri import or new reel format by default. |
| VDF-2 and comparison views | Valuable behavior reference: one atlas/composite, render crop rectangles into wrapped layout; compare related candidates without destructive cleanup. AGPL clearance required for source reuse. |
| VDF-1 ThumbPack | Conditional optimization only: encode outside metadata lock, publish after validation, independent read handles, snapshot. Whole packed JPEG store adds recovery/compaction/index consistency risks. Loose files/content-addressed artifacts may suffice. Benchmark first. |
| VDF-3–5, Czkawka CZ-1 | Conditional storage-aware scheduling, bounded decode and relationship research. Don't use fixed drive thresholds, nominal/float time, audio reuse as proof of same recording, copy unreviewed licenses or native FFmpeg dependencies. Prior VDF audit preserved. |
| VS-1 VideoSeek grouping | Presentation concept only; preserve exact source identity, raw hits, stable member order. Avoid cross-source collapse and chain merges. AGPL/approximate timing/implicit scope unsuitable for wholesale adoption. |
| VS-2, FO-1–2 | Strong reference for byte-aware cache and component lifecycle. Budget decoded images, GPU textures, active/pending work as well as hidden cache; do not equate LRU entry count with total memory cap. No FiftyOne runtime dependency by default. |
| VS-3–5 | Explicit scope/status and structured agent API, generation-aware invalidation as reference. Reject GUI-dependent service, implicit scope, arbitrary paths, export/mutation defaults and path+rounded-seconds keys. No Lance migration. |
| FS-1–3 FrameScout | Multi-channel explanation and watchdog ideas; reject int(fps * sec) or output-frame-count synthetic timestamps as source-native timing. Boolean filter/query operators only when semantics supported and useful. |
| Jumper, Adobe, TwelveLabs | High-value task flow inspirations: scoped natural-language search, local reusable analysis where documented, result-to-source context, related visual pivot. Vendor-documented, not measured; no proprietary code/provider adoption, no negative soft-score/exclusion UI until distinction supported. |
| NeoFinder, Resolve Cut, Vidstack/Video.js | Offline catalog truth, alternative density/view modes, storyboard UX patterns only. No NLE clone or browser framework inference. |
| vitrivr / VBS, FiftyOne evaluation | Research methods: human time-to-useful-moment, context, coverage and failure inspection. Not direct performance baseline for ballet archive; ordered temporal query later only on need. |

No external source, binary, asset, dependency or model was imported. Existing VIP reuse is the first candidate for each approved journey.

## 6. Adaptive Workspace: design direction, not a framework specification

Alternatives:
1. **Four independent interfaces**: maximum divergent design freedom; rejects shared behavior/test consistency, multiplies maintenance, state drift and cache risk. Reject.
2. **One fixed shell**: simplest initial implementation; unnecessarily constrains different browse/search/review tasks and conflicts with the Owner's selected principle. Reject as product limitation, retain a coherent default layout within the adaptive shell.
3. **Composed task workspaces**: shared UI components + shared application/session state + task-specific presentation configuration. Preferred direction; explore after Owner review.
4. **Arbitrary docking/plugin host**: maximum configurability, high schema/migration/accessibility/lifecycle burden. Defer unless actual workflow cannot be served by bounded presets and toggles.

Three illustrative workspace presets, not a commitment: Library (browse sources), AI Search (query and candidate results), Research (inspect/compare/save). Minimal is an orthogonal presentation-density/focus preference, not necessarily another workspace. Index/Settings/Collections remain accessible as capabilities regardless of chosen shell; no mandatory screen-per-component mapping. Exact workspace count/default/order/labels/layout intentionally open. A task switch is not an AI-mode switch, model choice, index change, Strict/Personal profile switch or authorization change. Keep critical unavailable states and consent visible even in minimal mode.

Proposed conceptual seams:
- Shared product shell/navigation and workspace descriptors: arrange shared task views; no retrieval or policy logic in workspace layouts. Prefer typed, bounded configuration or existing framework mechanisms, not a general layout DSL, plugin ABI or second frontend framework.
- Shared presentation components: source card, candidate card, thumbnail/atlas, contact sheet, filmstrip/scrub, source inspector, player, query/filter controls, availability and failure display, collection reference action. Components accept explicit data/capabilities and emit intent; they do not hash, decode, retrieve, or authorize independently.
- Shared application session: current query snapshot (including original/effective intent and scope), results, stable IDs, selected occurrence/candidate, durable references, capability/availability projection. Local view state: scroll, density, panel sizes, sort/view preferences and focus. Persist preferences separately from collection truth and transient session handles. Version/migrate preferences only as needed; no credentials in layout.
- Existing shared core via compatible bounded adapters; independent MCP/CLI are peers, not children of UI. Preserve current source, index, generation, candidate and evidence contracts. No new API/schema adopted by this study. Reuse Python bridge/native presentation pieces only after suitability inventory, tests and controller coordination.
- Resource lifecycle: mount active presentation on demand, dispose offscreen decoded images/player handles, cancel orphaned preview fetches, ignore stale request generations. Shared search/index jobs are not canceled merely because the initiating view unmounts. Bound queues/in-flight decode, share cache and never instantiate a model or decoder per tile/workspace. Keep source admission/authority outside the UI.

Example journey: browse Library → query in AI Search → inspect selected candidate in Research → save to Collection → return to Library. No loss of safe shared state or silent query rerun; retain per-workspace scroll/focus where feasible. On changed generation, preserve durable saved evidence but invalidate stale transient action authority and explain next safe action. A workspace switch must not widen scope or disclose data; any external AI result handoff remains conditional.

Workspace modularity acceptance hypotheses: replace/reorder shared component or add bounded workspace without touching search engine or duplicating core logic; same source/candidate identity and eligibility across workspaces; correct state retention and invalidation; no redundant worker/model startup or background decode; keyboard access in all supported layouts; unavailable states and consent visible; measure transition cost and total process-tree resource use. These are proposed design tests, not achieved results.

## 7. Six cumulative refinement cycles (Superpowers brainstorming)

Each pass takes the preceding result as input and changes a specific decision. Single-author analytical self-review, not six independent reviewers, runtime tests or design approval.

### Cycle 1 — Authority before feature inventory
Input: A/B convergence and O1. Challenge: treating attractive capabilities as requirements, or treating B's 45 IDs as 45 mandatory new tasks, violates completion-first. Revision: retain original IDs and intent, distinguish required outcome, invariant, conditional opportunity and deferred work; G1/G2/O1 govern. A is means, B is needs, C adjudicates. Reject union-of-feature-lists. Revisit only on explicit scope change or necessary observed gap. Output: section 5 decision taxonomy.

### Cycle 2 — Correct architecture and state boundary
Input: cycle 1's task-led outcome set. Challenge: four complete UIs multiply logic, caches, stale state and future testing; one fixed layout violates O1. Revision: adaptive composition using shared view components, app session and per-workspace view preferences, minimal density as separate axis; no docking/plugin platform or duplicated model. Reject new frontend engine solely for visual design. Revisit arbitrary custom layouts only on concrete workflow limitations. Output: section 6, with core untouched by a visual transition.

### Cycle 3 — Search usefulness and honest temporal/offline experience
Input: shared state and current code observations. Challenge: a beautiful result grid cannot fix unavailable VIDEO_WINDOW actions, stale refs, six early samples, hidden duplicate/ranking changes or disconnected source. Revision: separate video browsing, source-grouped/flat moment presentation (optional grouping), meaningful cached whole-source and match-context inspection; truthful availability axes, eligible actions only, durable evidence, no nominal-FPS/time shortcuts. Reject fabricated exact seeks and automatic duplicate collapse. Revisit grouping when tasks show overload; resolve actual route gaps through separately authorized bounded core contracts. Output: sections 4–5 and task semantics.

### Cycle 4 — Resource and reuse economics
Input: preview-first discovery and modular projections. Challenge: four active layouts, continuous decoding, full-file hash per listing, unbounded atlas/cache, speculative packed store or framework rewrite can defeat local-first performance. Revision: static-first, virtualized/paged data, lazy presentation, cancellation and shared cache with explicit resource ownership; keep identity verification at action, distinguish provisional availability. Start with existing cache/native/bridge, compare mechanisms only against measured deficit. Reject adopting a whole external stack, new database or unqualified licensed code. Revisit if identical fixtures show material benefit net of maintenance/licensing. Output: performance/reuse decision ledger and qualification below.

### Cycle 5 — AI/authority orthogonality and operational boundaries
Input: shared core and performance constraints. Challenge: AI-first may be misread as required network, workspace as operating profile, Personal Local as W06 fix, or external AI result handoff as blanket disclosure. Revision: independent MCP/direct local fallback; task layout independent of AI/client/profile state; R275 remains proposed distinct Personal Local route, strict failure never routes through it. Default bounded read-only and minimum disclosure, explicit authority for derived media and mutations. No W06 retry or real workload, no new GUI in R275. Reject auto-upload, auto-index via agent, hidden account/authority changes. Revisit only with supported connection, explicit policy, actual route qualification. Output: security/availability boundaries.

### Cycle 6 — Adversarial completion and sequencing
Input: cycles 1–5. Challenge: research becomes an open-ended design/implementation program or makes every missing optional feature a release blocker; synthetic proof misrepresented as real usefulness. Revision: distinguish Owner design review, bounded synthetic presentation/interaction evidence, route-specific engineering acceptance, authorized real usefulness and later archive-scale qualification. Keep exact design/framework/first workspace set open; preserve C1–C9 as acceptance topics, distinguish required outcomes from implementation details. Parallel docs/design research has no controller/operational authority; implementation plan only after explicit approval and dependency/lease coordination. Reject all-at-once UI rewrite, full archive mandatory, duplicated benchmarking, feature drift. Output: sections 8–10; report only, no execution assignment.

## 8. Qualification recommendations and completion boundary

Retain B's C1–C9 as topics, not a new mandatory campaign. Map each to the exact approved journey and eligible route. Reuse accepted unchanged synthetic evidence; only invalidate when relevant dependency changes. Plan no operational activity here.

| B criterion | C adjustment |
|---|---|
| C1 real retrieval | Agree bounded representative tasks including hard negatives, varied footage/metadata and useful moment judgment; qualify exact runtime and corpus rights separately. Distinguish time-to-first-result vs time-to-useful-moment, recall denominator and unknown/unjudged. |
| C2 desktop and MCP | Verify comparable query/generation identity, no GUI dependency for MCP, independent fallback and supported client. In-app chat itself is not settled as first-release blocker. |
| C3 visual discovery | Essential preview/inspection outcomes incl whole-source overview, contextual chronological strip and keyboard-accessible scrub; not a mandated cache format or all display modes on day one. |
| C4 playback | Safe original identity + supported candidate action; no semantic-to-exact promotion. Native path held where unqualified. Distinguish inspection-only, eligible seek and unavailable; route-specific qualification required. |
| C5 offline/collections | Independent availability, persistent source references, disconnect/reconnect and stale evidence handling. No requirement for multi-user share/sync. |
| C6 indexing/recovery | Correct total/coverage, explicit scope and known delta, resumability and incremental reuse. No entire archive build, new queue or universal watcher just to complete first bounded journey. |
| C7 trust | Invariants internal and enforceable, user-facing reason/consent; Strict vs Personal explicitly distinct, no profile fallback or external data grant from UI. |
| C8 accessibility/performance | Representative essential journeys across selected workspaces, keyboard equivalents, focus retention, status not only color. Measure cold/warm first paint/scroll/scrub, query and transition latency, UI/worker/process-tree RSS/CPU, decoded image/texture and disk/cache/IO costs, background indexing responsiveness and recovery. No invented budgets. |
| C9 Owner acceptance | Owner reviews design first and later actual authorized bounded usefulness; separate target-archive qualification and Gate state. |

Suggested experiment only if a framework decision remains unresolved: equivalent synthetic catalog/result payload, same preview files and interaction tasks, compare optimized native baseline versus one credible alternative, process-tree resource use and package/maintenance costs. Include >50-source catalog and long duration, offline/cache-missing, window and point result types, stale generation, cancellation. No framework selection or benchmark execution. SwiftUI + targeted AppKit/AVKit + current Python core is plausible incumbent, Tauri/Qt/web alternatives not excluded; no measured reason to replace any stack. UI responsiveness and initial embedding compute are distinct costs. Preserve the completion-first policy: new features and architecture changes only after explicit design approval, evidence and scoped grant.

## 9. Owner decision register (no questions reopened unnecessarily)

| B open item | C recommendation |
|---|---|
| O-D1 usefulness | Set bounded task/acceptance workload before real qualification, not arbitrary threshold or entire archive. |
| O-D2 in-app/external AI | AI-first + external independent MCP and local fallback already decided; integrated conversational UI priority remains open. Do not block external supported path on new chat feature. |
| O-D3 platform/storage | Optimize for Owner's actual Mac/removable-source workflow first; exact OS/storage matrix and supported deployment still to confirm, no cross-platform promise. |
| O-D4 result shape/metadata | Explore source and moment views as adaptive projections; user-recognizable names, compact metadata, grouping optional, raw rank preserved. |
| O-D5 preview/index policy | Separate visual derivative policy from semantic representation; choose utility/storage/quality with measurements, not fixed max sampling. |
| O-D6 safe playback | Route-specific safety/identity evidence under controller; W06/B3 hold not lifted by research or R275. |
| O-D7 disclosure | Minimum necessary local/remote projection, default no protected visual egress; explicit rights/grants. |
| O-D8 collections | Durable references first; notes/tags/ordered/shared/export-data conditional. |
| O-D9 modalities | Preserve optional routes; no new model/mode as first-release blocker without demonstrated need and Owner decision. |
| O-D10 technology | No framework decision; evaluate proven existing native components after user-led design. |
| O-D11 accessibility/resource | Essential keyboard/feedback and representative performance required; specific thresholds to agree before qualification. |
| C-O12 (new) | Adaptive Workspace and modularity accepted as principles by Owner. Exact preset count, default startup, density/focus, panel customization, visual identity and composition architecture remain for design review. |

## 10. Final disposition and next boundary

Recommend accepting A and B as preserved research inputs, not accepting every proposed mechanism or changing canonical authority. C should remain a standalone draft PR based on common canonical main, linking exact A/B heads rather than cherry-picking their files or altering their freezes. Publication of research C is authorized, merge and product implementation are not. No global handoff update because this is a nonbinding synthesis branch and no runtime/engineering state changed.

After Owner review of C, the next candidate activity is visual design exploration: compare a small number of task-driven adaptive workspace compositions using synthetic placeholders, explicit task flows, state/availability examples, and performance assumptions. Preserve rejected alternatives and visual source attribution. This is not a new assignment to active Codex; do not start planning/implementation from this report. Design before plans, scoped grants before code, route qualification before actual media actions; one lead controller and no shared-path conflict if a UI lane is later authorized.

### Verification limits

Opening GitHub readback and comparisons support A/B refs, their added-only diff scope and unchanged frozen files. C inspected selected primary documents and current-code excerpts; not a comprehensive repeat upstream review, runtime test, exhaustive rehash of 2,321 baseline blobs, secret audit, license audit or visual evaluation. Connector-only publication: no local checkout, workspace verifier/Gitleaks, local test suite or actual GUI launch. A bounded textual publication check is not equivalent to these controls. Keep draft review status and require applicable local verification before any later integration. Six cycles are reasoning, not independent agents or measured results. No framework, backend policy or acceptance thresholds selected without Owner review. The analysis names decisions proposed by C explicitly; it grants no additional operational authority.

**Disposition:** `SYNTHESIS_RECOMMENDATION / OWNER_REVIEW_PENDING` — Adaptive Workspace principle preserved; exact design, implementation and operational qualification not approved by this report.
