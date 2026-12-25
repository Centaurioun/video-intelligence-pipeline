# Brainstorming and eight cumulative iterative refinement cycles — frozen

## Method

Applied the research/exploration aspects of [Superpowers brainstorming](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming/SKILL.md) and [verification-before-completion](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/verification-before-completion/SKILL.md). User explicitly requested independent research and publication, not an approved design or implementation; no implementation-plan transition, product scaffolding, dependencies, actual-media trials or approval claim. Eight cumulative author-led critique/refinement passes follow; these are analytical passes, not eight independent external agents or empirical experiments. Each preserves prior constraints and makes a tangible decision change. No source-derived conclusion is silently upgraded.

## Initial hypothesis R0 and alternatives

Intent: make a large local performing-arts library navigable by visual memory and natural-language moments; browse offline, inspect context, and retain selection with reliable provenance. Non-goals: full NLE, automatic cuts, cloud-first search, destructive dedup, one mandatory framework, replacing existing implementation without evidence.

- **A — asset browser first:** conventional metadata tree + thumbnail grid, with source detail. Fast, familiar and works with no semantic index. Fails when one knows a moment rather than filename/source.
- **B — semantic search first:** query-centric ranked clip workspace with drill-down. Powerful for known intent; weak for no-query browsing, offline readiness or exploratory viewing. Can conceal missing index coverage.
- **C — dual-mode discovery:** same catalog/projection supports browse, moment search, temporal inspection and compare/shortlist; one selected-source inspector. More complex interaction state but best fit to observed tasks. Proposed research direction, not design approval.
- **D — agent-only chat:** fast for explicit requests but poor visual scanning, verification, comparison, persistent scope and accessibility. Keep agent as an optional read-only client, not sole UI.

R0: C with simple cards and context inspector. Retain A as empty-query fallback and B as focused mode. No adoption decision.

## Cycle 1 — first-use and offline reality

Challenge R0: a semantic-first app can be empty for hours and mark disconnected media as missing. VHA guide/FAQ and NeoFinder docs establish the alternative workflow of catalog plus derived offline thumbnails. Adobe's cache controls demonstrate separately reusable analysis.

Revision R1: separate inventory, derived preview and search readiness; catalog visible immediately even if no analysis. Source/location availability and cached derivative availability independent. No automatically deleting a disconnected volume. Include queued, in-progress, partial, stale, failed and unavailable states. Keep visible coverage count in search. New acceptance hypothesis: with a cold catalog and one disconnected volume, all known sources remain discoverable, unavailable playback is disabled/explained, and no source is treated as deleted without explicit reconciliation.

## Cycle 2 — density versus continuous decoding

Challenge R1: visual coverage without responsiveness makes the archive unusable. VHA static strip scrub and VDF wrapped composite provide non-decoding browse patterns. Mosaic separates derivative creation from presentation; Vidstack/Video.js document storyboard sprites. Raw decoded-memory arithmetic in findings shows why count limits alone fail.

Revision R2: static poster first; tiered contact sheet/sprite; explicit focused motion only. Cap display pixels, cache bytes, pending requests and number of active decoders. Viewport overscan and predictive near-focus loading; cancel stale work. Keep aspect, orientation, tone-map policy and actual frame-to-cell mapping. Alternate view: dense list for slow device, adaptive strip for rapid recognition. Falsification: measure individual images vs tiled sprites under identical first-paint, cache and interaction load; choose simpler representation if pack/sprite benefit is absent.

## Cycle 3 — retrieval relevance is not result usefulness

Challenge R2: 100 near-identical hits from a single source defeat cross-archive discovery. VideoSeek grouping, TwelveLabs selected-source clips and VBS temporal context show separate global and local view. FrameScout channel representation suggests explicit reasons.

Revision R3: preserve raw candidates with rank/score; source-diverse presentation toggle default candidate, collapse short within-source groups with expand and temporal context. Do not merge cross-source identity; related/duplicate grouping separate. Stable pagination bound to query generation, with deterministic tie-break; group memberships visible. Display raw similarity separately from lexical hits; no probability without calibration. Test skewed repeated-frame archive, temporal chains, equal scores and page boundaries; report both per-moment recall and per-source coverage, time-to-first-acceptable hit. If grouping hides useful distinct moments, disable default or tune with evidence.

## Cycle 4 — movement and temporal truth

Challenge R3: still frames cannot always distinguish pirouette from a held pose or ordered actions; a nominal-FPS seek can appear accurate but fail on VFR. FrameScout extraction is counterexample; VDF native seek is a partial improvement but accepts unknown PTS. VBS reports ordered-query alternatives; Mosaic provides display-only summaries.

Revision R4: three independent temporal domains: semantic candidate, presentation preview and measured source observation. UI labels approximate candidate ranges; neighboring keyframes or focused motion help recognition but do not certify exact boundaries. Exact frame authority would require separate source-native qualification. Ordered temporal query or motion embeddings only as separate representation study. Test VFR, B-frame, nonzero stream start, missing PTS, rotation, short/long GOP, stage-light changes; fail closed on unmeasured exact claims. No editing implementation introduced.

## Cycle 5 — restart, resource and corruption discipline

Challenge R4: background extraction can block UI, corrupt caches or exhaust handles. VDF packed cache explicitly avoids slow work under lock and reports previous stalls; VDF drive planner separates storage classes. FiftyOne separates item lifecycles; VideoSeek bounds detached images; Mosaic cancels batches.

Revision R5: derivative asset service owns generation manifest and invalidation; use versioned keys, deduped in-flight jobs, atomic artifact publication, bounded byte/entry/handle budgets, cancellation, explicit partial/error states, foreground priority and per-volume concurrency experiments. Loose files are baseline; pack is alternative only if inode/metadata/random-access cost measured. Never assume comments about Linux stalls establish our workload. Test simulated write interruption, corrupt index, zero-byte output, process timeout, rapid scroll/search switching, offline volume reconnect and concurrent source revision. Preserve previous complete artifact and retry missing derivatives; never delete original source.

## Cycle 6 — query agency and data disclosure

Challenge R5: agent integration is valuable only if it shares facts with the UI and cannot guess paths or escalate. VideoSeek demonstrates explicit local API/docs/MCP and also the risks of implicit saved scope, unauthenticated local service, and mutating tools. Jumper and FrameScout show visible scope/negative conditions; TwelveLabs demonstrates API result view.

Revision R6: shared read-only discovery contract for GUI/agent with explicit scope, query mode, requested generation and budgets; typed status/errors; opaque candidate/source handles and optional low-res preview references. No arbitrary path, implicit cloud, automatic index jobs, source writes or export. Keep actual permissions outside agent prompt. Query expansion can be surfaced as proposed alternatives; user can inspect actual effective terms and mode. Add test matrix for hostile/ambiguous agent queries, unsupported modality, stale refs, unauthorized preview, query limits and attempt to escape scope. Fail closed on unsupported and unready states.

## Cycle 7 — economics and reuse without architectural lock-in

Challenge R6: copying several successful applications could accumulate conflicting licenses, runtimes and product assumptions; vector/pack/native decode may optimize non-bottlenecks. VHA/Mosaic MIT, FrameScout/FiftyOne Apache-2.0 candidates have no full dependency audit. VDF/VideoSeek AGPL and Czkawka NOASSERTION require legal decisions. Adobe/Jumper/NeoFinder are closed. VS Lance source shows implementation possibility, not performance superiority. Academic benchmarks differ from target.

Revision R7: pattern-first reuse taxonomy, with permissive source candidates behind notice/compatibility gates and independently designed interfaces. Separate product surface from mechanism experiment. Compare native vs web/hybrid render only with same static dataset and representative interactions; compare simple retrieval before ANN/DB; compare sparse seek versus sequential/native only when decode cost measured. Preserve rejected alternatives with reconsideration triggers. Budget new dependencies only against measured user benefit and complexity. No framework/model/database selected.

## Cycle 8 — measurable discovery, accessibility and closure

Challenge R7: technically fast browser can still fail editorial tasks or become a premature full editor. VBS evaluates interactive search success, and VHA/Resolve alternate views show why a single grid is insufficient. Screenshot observations show visible source context, but no live testing here proves accessibility or utility.

Revision R8: prioritize human time-to-useful-moment and coverage alongside latency/resource measures. Test paired task scenarios: known file, unknown scene, recurring choreography, same soundtrack/different performance, disconnected source, failed index, visual reference, shortlisting and comparing alternates. Keep query/review state across view changes. Keyboard and touch equivalents for hover, clear focus, visible state labels, no mandatory audio or motion. Preserve raw result evidence and selection; editing/export is outside discovery proposal. Define a staged investigation: synthetic catalog and static derivatives → candidate grouping/context projection → compare focused preview and search mechanisms on approved fixtures → agent read contract tests → decision only when evidence justifies. No Gate promotion or implementation authority. Evaluation/acceptance proposals remain provisional pending owner review.

## Cumulative result and rejected alternatives

R8 contains R1–R7 constraints; no cycle silently removes earlier safeguards. Preferred conceptual shape: dual-mode catalog/moment discovery, source-aware inspector, non-destructive shortlist, explicit offline/status semantics, bounded derivative lifecycle, scoped optional agent and clear evidence boundary. Reject full NLE clone, semantic-only startup, agent-only UI, one decoder per tile, all-file animated preview generation, automatic deletion and canonicalization, approximate times as exact, hidden scope/fusion, automatic provider disclosure and speculative dependency adoption. Reconsider only if a specific authorized user task or measured deficit establishes need.

Open design questions for owner, not blockers to research: actual target viewport and OS, acceptable preview fidelity/latency, catalog organization across volumes, task mix between known-item/semantic discovery, need for motion/ordered-query retrieval, when relation review and annotation deserve their own workspace, and whether external review projection is acceptable. No independent reviewer/agent review was performed; source inspection and the eight cumulative critiques are single-author work.
