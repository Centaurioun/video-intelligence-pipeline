# Independent outside-in findings — frozen

## Executive conclusion

A useful local video archive is not a file explorer with a search box, a timeline editor, or a chatbot with a video attachment. It is a **visual discovery workspace** with distinct catalog, moment retrieval and temporal inspection modes sharing the same library and selection. The strongest design target is fast recognition of useful footage before playing a source, plus deliberate context expansion when a candidate is interesting. Local-first means control over media, derived assets and network disclosure; it does not mean a mandatory UI framework, model, database or packaging technology.

The evidence favors: (1) an offline catalog of files/locations and availability; (2) a responsive result canvas with compact representative frames, filmstrips and alternate views; (3) source-grouped moment search with explicit scope and modality; (4) selected-source context with neighboring frames and controlled playback; (5) a persistent, non-destructive review/shortlist surface; (6) a bounded agent interface over the same discovery operations. These are PROPOSALS derived from external observations; no production choices are made.

## 1. Scope and method

Start with the nine named references, then independently sample adjacent disciplines: contact-sheet tooling, duplicate analysis, professional NLE browse patterns, interactive multimedia retrieval research, and web-media presentation. Prefer first-party documentation and inspected source over promotional descriptions. Follow exact symbols and pinned source where feasible. No runtime benchmark or live media test. No product was installed. Source licenses are repo-level indications, not permission for copying arbitrary assets, codecs, models or transitive components. Selection was purposive, not exhaustive; versioned source is preferable to mutable marketing pages. All web pages accessed during research on 2026-12-12; retrieval may expose differing cached versions. Do not treat a page claiming exact timecodes as a technical timing guarantee.

### 1.1 Product landscape

| Reference | Evidence | Distinctive workflow | Transferable idea | Limit / decision |
|---|---|---|---|---|
| Video Hub App | CODE + DOC + IMAGE | Local hub, grid, filmstrip, all screenshots, combined filters | Static sprite scrubbing and immediate offline browsing; browse while background generation runs | Filename similarity is not semantic vision; sample seeks not exact; do not copy source-mutating controls |
| Video Duplicate Finder (0x90d) | CODE + DOC | Grouped content matches, comparable metadata and frame strips, comparer | Packed thumbnail cache, wrapped bitmap, drive-aware scheduling, relationship review | AGPL; matching is not identity; destructive cleanup rejected |
| Jumper | DOC | Natural-language or image search across analyzed media, including disconnected drives; editor handoff | Positive and negative query intent, scope beyond active project, alternative takes | Closed implementation; exact-time marketing not independently established |
| TwelveLabs | DOC + IMAGE | Multimodal clip results, visual/JSON modes, hover strip, full-video context | Result-to-source drill-down, explainable modality choices, API response inspection | Hosted service not local default; no upload/inference authorized; timestamps candidate-only |
| Adobe Premiere Media Intelligence | DOC + IMAGE | Local visual analysis, visual/text/metadata search, source monitor range | Reusable per-media analysis, similar-frame pivot, background priority for playback | Project-centric proprietary representation, non-portable analysis; no automatic adoption |
| FiftyOne | CODE + DOC | Dataset grid, similarity runs, sample/clip inspection, review | Frozen result projection, evaluation view, size-aware looker lifecycle | Not a ready archive product; database/runtime overhead must be measured |
| NeoFinder | DOC | Catalog folders/disks, metadata and thumbnails even offline; contact sheets | Library/location lifecycle separate from playback; offline availability visible | Closed implementation; writing XMP changes source; do not assume semantic search |
| VideoSeek | CODE + DOC | Local search by text/image/subtitles, scoped libraries, grouped results, Agent API/MCP | Adjacent-hit collapse, stable pagination, bounded previews, agent capability schema | AGPL; path/seconds assumptions and implicit desktop scope rejected; editing/export outside proposed discovery |
| FrameScout | CODE + DOC | Offline mixed images/videos, visual/OCR/notes, condition rows, saved searches | Visible AND/OR/exclude conditions and channel-specific match explanations | Extraction uses synthesized times; Windows-specific path logic; do not use as temporal authority |
| Mosaic | CODE + DOC | Batch contact sheets, screenshots and animated reels | Cancellable contact sheets with display geometry and HDR handling; preview-tier artifact pipeline | Not catalog/retrieval; full generation is expensive; no edit-proof claim |
| Czkawka | CODE + DOC | Similar-video scan with temporal-window hashes and configurable matching | Separate signature extraction from match thresholds and cache invalidation | Heuristic, sensitive to shared intros/crop; license clearance needed; no destructive adoption |
| DaVinci Resolve Cut | DOC | Icon, filmstrip, list and slate views of same media pool | Dense alternative views and contextual keyboard review | NLE-centric; not an offline archive index or license source |
| vitrivr / Video Browser Showdown | DOC (academic) | Multimodal retrieval, temporal context and ordered queries | Evaluate user time-to-find and coverage, not embedding accuracy alone | Competition corpus/tasks not dance archive; no transfer of performance claims |
| Vidstack / Video.js | DOC | Time-coded thumbnail storyboard sprites | Cheap timeline preview without continuous decoding | Browser time coordinates are presentation only, not source frame identity |

## 2. Mandatory references — specific findings

### 2.1 Video Hub App

The [official site](https://videohubapp.com/en/), [guide](https://videohubapp.com/en/guide/) and [FAQ](https://videohubapp.com/en/faq/) document a two-stage hub creation: metadata appears before image derivation completes, with a portable catalog file and companion image folder. The FAQ describes offline browsing of disconnected storage and failed playback until it reconnects. These are DOC; screenshots in the visual atlas show grid/strip presentation. Source confirms thumbnail coordinate selection and FFmpeg still/strip/reel generation (see code register VHA-1–3). The similarly named filename similarity service compares token overlap, not visual vectors. **Design implication:** instant catalog first paint can be independent of semantic readiness; show readiness by artifact type, not one global percent. A file can be cataloged while its previews or semantic index are pending. Prefer preview-first browsing with explicit full playback.

Failure cases: missing hub companion, moved sources, very long videos with sparse coverage, mixed aspect ratios and oversized strips. A pointer-to-cell formula should clamp out-of-range coordinates and handle touch/keyboard. Continuous autoplay is optional, muted and limited to an intentional focus; do not run a video element per tile.

### 2.2 Video Duplicate Finder

[Project](https://github.com/0x90d/videoduplicatefinder), [algorithm documentation](https://github.com/0x90d/videoduplicatefinder/wiki/How-Duplicate-Detection-Works), [workflow](https://github.com/0x90d/videoduplicatefinder/wiki/Setup-%26-Use). Documentation describes comparing distributed grayscale samples, adjustable similarity/duration thresholds and optional alternate matching, including audio-assisted partial matching and optional neural matching. It documents group review, synchronized comparison, resizing and wrapping preview strips. Source inspected for packed JPEG storage, bitmap layout, native decode and storage scheduling; see VDF-1–5. The repository describes AGPLv3, FFmpeg requirements, Avalonia, FFmpeg.AutoGen, MemoryPack and optional separately licensed inference components. The readme labels screenshots outdated; do not present them as current 4.x UI.

**Design implication:** use duplicate/alternate-angle/partial-overlap candidates as a relationship view, not a delete wizard. File size, bitrate and resolution are context, not an authoritative quality ranking. A high-similarity match may be a different performance on the same stage. Keep all sources, allow group expansion, report evidence and relation type. No automatic canonicalization.

### 2.3 Jumper

[Visual search product page](https://getjumper.io/features/visual-search) (search retrieval succeeded; direct page-open failed). Vendor describes on-device models, text/image queries, a negative search term with adjustable penalty, searching all analyzed media beyond the active project (including disconnected drives), and handoff into Premiere, Resolve, Final Cut or Media Composer. No source was available or inspected, and no live demo played. Treat “exact start and end” and performance claims as UNVERIFIED for frame accuracy or archive-specific performance.

**Design implication:** a scoped “all analyzed / selected collection / selected source” selector must be visible and query history should retain it. A negative condition should show whether it is exclusion (hard) or penalty (soft); let the user decide. An image pivot from a selected result is a valuable alternate-take workflow. Saved candidates can survive across projects without making a proprietary NLE the catalog authority.

### 2.4 TwelveLabs

[Search guide](https://docs.twelvelabs.io/docs/guides/search), [Playground](https://docs.twelvelabs.io/docs/resources/playground/search), [segmentation](https://docs.twelvelabs.io/docs/resources/playground/segment-videos), [quickstart](https://docs.twelvelabs.io/docs/get-started/quickstart/search). Documentation describes text, image and composed searches; visual/audio/transcription options; index scope; clip results; a full-video side panel containing matching clips; visual and JSON views. The side panel screenshot is in the atlas. The provider's current quickstart requires credentials and indexed video, making it an optional service comparator, not a local implementation. No provider calls, upload or API credentials were used.

**Design implication:** discover moments in a source-diverse view, expand a result to a selected-source match list and full context, expose raw hit metadata on demand. A single video with many high hits should not monopolize top results. Separate search clip ranges from final editable boundaries. Expose the query's selected modalities; do not display unsupported modality as a successful match. Agent/API serialization should mirror the UI without transferring hosted-service assumptions.

### 2.5 Adobe Premiere Media Intelligence

[FAQ](https://helpx.adobe.com/premiere/desktop/organize-media/file-organization/media-intelligence-and-search-panel.html) (updated 2026-08-19), [cache metadata](https://helpx.adobe.com/premiere/desktop/organize-media/file-organization/manage-media-intelligence-metadata.html) (2026-04-08), [similar visuals](https://helpx.adobe.com/premiere/desktop/organize-media/file-organization/search-for-similar-visuals-using-media-intelligence.html) (2026-08-18). Adobe documents local analysis and search, distinct visual versus literal transcript/metadata matching, multiple segments from one source, project analysis index (.prin), reusable .prmi sidecars, and background analysis prioritizing playback. It states the analysis results are specific to Adobe's models. Search panel screenshots corroborate result labels and mode selection but not ranking accuracy or local execution.

**Design implication:** versioned reusable per-source analysis, separate search channels, a quick visual-neighbor pivot, and scheduling that never starves interactive playback. Do not assume .prmi compatibility, copy proprietary analysis, or write sidecars adjacent to protected media by default. OCR/identity/audio inference capabilities must not be inferred from the visual feature.

### 2.6 FiftyOne

[App documentation](https://docs.voxel51.com/user_guide/app.html), [repository](https://github.com/voxel51/fiftyone). Documentation describes computing or importing similarity indexes and reusing search runs for inspection; the source's looker cache differentiates visible/pending/frozen/hidden items and bounds hidden items by count and estimated bytes. See FO-1–2. Useful as an independent review and benchmarking tool with frozen datasets; not proof it is the best consumer archive UI.

**Design implication:** create an evaluation/review projection with source identity, candidate time, query/run/representation, score and labels. Test false positives and failures as first-class items. A separate optional review tool can accelerate investigation without owning catalog or source identity.

### 2.7 NeoFinder

[Site](https://cdfinder.de/), [press kit](https://cdfinder.de/press-kit.html), [release notes](https://cdfinder.de/news.html). Vendor documents disk/folder cataloging, metadata search while original media is unavailable, movie thumbnails and contact sheets, media inspection and XMP editing. Press kit identifies developer and provides product references. No source or live execution inspected.

**Design implication:** distinguish media object, known physical location, availability, and derived preview availability. Offline files are not missing/deleted; disconnected, inaccessible, moved and changed are different. Provide relink/reconcile rather than silent purge. Search metadata without mounting every disk. Annotations should reside in a separate controlled store unless an explicit source-write policy exists.

### 2.8 VideoSeek

[Repository](https://github.com/6v17/VideoSeek), pinned agent docs and source in the register. Project describes local ONNX/Lance/FFmpeg with optional cloud embeddings, text/image search, hard-subtitle OCR, library scopes and preview/export. Source confirms grouping by video and nearby times, strict cross-video grouping, batch-stable display, LRU preview images, vector normalization and a stdio MCP adapter forwarding HTTP requests. Agent docs explicitly describe localhost default with no authentication and a UI-dependent service. Source paths and approximate floating seconds form part of the API, and a default omitted scope uses desktop state. These are design risks rather than templates to copy.

**Design implication:** bounded independent read-only discovery with opaque source handles, explicit scope, capabilities/readiness, validated parameters, stable query snapshot and structured failures. A bridge should not require GUI startup or silently start indexing or exports. Reject arbitrary path guessing, raw filesystem traversal and implicit cloud inference. A result group should always preserve all member evidence and allow expansion.

### 2.9 FrameScout

[Repository](https://github.com/bobgsning/FrameScout). Project documents offline natural-language/image/OCR/notes search, saved condition rows, visual clusters and video frame indexing. Code shows vector and literal channels separately represented, vector scores collected for all rows, and root prefix/batch filters; frontend holds query result caches and sort state. Extraction falls back from OpenCV to FFmpeg and includes a watchdog, raw RGB frame transfer and truncated-frame checks. Important negative finding: OpenCV seeks by nominal FPS-derived frame number and fallback timestamps derive from output sample count/probe FPS. Even a useful browsing system is not an exact source-frame evidence system.

**Design implication:** adopt channel provenance and visible filter semantics, not the timing shortcut. Use independent cache keys incorporating source revision and policy. Do not score all result metadata in the client unless measured cheaper and safe; backend filtering/pagination, stable result IDs and low-memory rendering are candidates.

## 3. Expanded search

### 3.1 Mosaic — derivatives as a reusable service

[Repository](https://github.com/mosaicvideo/mosaic). MIT repo metadata; Tauri/Rust with local FFmpeg. Contact-sheet source validates inputs, computes sample timestamps and layout, renders extracted thumbs in a cancellable batch, tiles them, optionally overlays metadata, and respects displayed dimensions/SAR and color transfer. Preview reel clamps duration to remaining source and avoids unnecessary upscale. See MOS-1–2. This is a strong isolated study candidate for preview derivatives. It does not answer ranking, offline identity or frame attribution. Avoid generating full animated reels for every video up front; use static first paint, focused motion preview on demand, optional background warm-up and an eviction quota. Separate display-only sample time from verified source time.

### 3.2 Czkawka — signatures and relation discovery

[Core guide](https://github.com/qarmin/czkawka/blob/master/instructions/Instruction_Core.md), [FAQ](https://github.com/qarmin/czkawka/blob/master/instructions/FAQ.md). It documents temporal-window perceptual signatures, duration prefilter, partial clips and optional audio. Source separates signature and compare configs, caches based on extraction settings and distinguishes comparison-stage thresholds; see CZ-1. Project's top-level GitHub license metadata is NOASSERTION; do not assume compatible code rights. FFmpeg/ffprobe are runtime prerequisites per docs. For dance footage shared scenery, similar choreography and same recording must be separated. Cache invalidation should be tied to extraction settings, not display sensitivity. No delete or hardlink workflow.

### 3.3 DaVinci Resolve Cut — interaction without copying an NLE

[Blackmagic Cut page](https://www.blackmagicdesign.com/uk/products/davinciresolve/cut) documents icon, filmstrip, customized list and slate views with metadata. Take the view-switching and compact information density as UX inspiration only. Editing controls, source-tape editing and export are separate product problems; a discovery application should not force timeline operations to inspect a candidate.

### 3.4 Academic interactive retrieval

[vitrivr](https://www.vitrivr.org/vitrivr.html) describes a retrieval engine, database and multiple user interfaces. The open-access study [Interactive video retrieval evaluation at a distance: comparing sixteen interactive video search systems in a remote setting at the 10th Video Browser Showdown](https://pmc.ncbi.nlm.nih.gov/articles/PMC8791088/) compares interactive systems, including vitrivr, VISIONE, VIRET and SOMHunter. The study reports common ranked keyframes plus contextual browsing; some systems rank scenes, support ordered temporal queries or use similarity-map exploration. This is evidence about interaction alternatives and evaluation methods, not measured performance in this archive. Ordered search such as “ensemble enters, then solo begins” is a worthwhile later hypothesis; compare against simple query/pivot sequences before implementing. Treat maps as optional exploration, not the only results view.

### 3.5 Storyboard and presentation technology

[Vidstack loading](https://vidstack.io/docs/player/core-concepts/loading/) and [Video.js thumbnail guide](https://videojs.org/docs/framework/html/guides/thumbnails) describe timestamp-indexed image/sprite fragments using WebVTT-like cues. A useful architecture-independent pattern: time-to-thumbnail mapping plus cell bounds, with separate assets for actual playback. A browser player may be an adapter; HTML time and CSS crop rectangles are not source PTS. Need test whether native gallery painting, webview/canvas or virtualized DOM delivers adequate performance on target hardware. Do not pick a player or desktop shell from this evidence alone.

## 4. Product capability model (PROPOSAL)

| User goal | Minimum credible behavior | Deferred complexity |
|---|---|---|
| See what is in the archive | Catalog, availability, preview grid/list/filmstrip, fast sort/filter | Face identity, automatic tagging, exhaustive animated previews |
| Find a moment | Text search, explicit scope, deterministic metadata search, result relevance and context; image pivot if independently justified | Multiple model fusion, provider inference by default |
| Avoid repetitive hits | Source-diverse default with expandable temporal clusters and stable ranking | Unbounded global graph clustering |
| Recognize movement | Short muted focused preview, adjacent frame strip, actual source playback when available | Always-playing motion grid, full auto montage |
| Review alternatives | Side-by-side compare, source metadata, non-destructive shortlist and notes | Automatic deduplication, destructive source modification |
| Reuse discovery | Saved query, immutable query/run references, reversible selections; optional read-only agent surface | Generic autonomous editing agent, cloud upload or cross-project hidden state |
| Explain uncertainty | Display provenance, readiness, modality and approximate time status | Uncalibrated scores labeled probabilities, invented exact intervals |

### 4.1 Conceptual interaction

Collection tree + connection/status filter | toolbar with query, scope and view options | central browse/search canvas | optional selected-source inspector. A result card has representative image, source label, candidate time/range label, modality/match explanation and availability. Expand on selection to temporal strip, current hit and adjacent hit groups; explicit play opens a single active player. Compare/shortlist works with opaque candidate IDs. Keyboard/touch equivalents for hover and clear focus state. Do not require every user to traverse a multi-step wizard to browse; the empty query is a real catalog mode.

For example, a query “three dancers in diagonal formation” can return an expandable group of three neighboring samples from one performance and other sources separately. Selecting a hit reveals nearby cached samples and optional playback; a source with no accessible media still exposes its catalog and existing cached previews. A source with missing previews gets a typed placeholder, not an invisible result. An “exact source frame” state is not implied by a hover position or search rank.

## 5. Technology and performance hypotheses (not benchmarks)

A. **Catalog / projection:** stable snapshot generation, independent source-location and derived-asset state. A portable embedded catalog (e.g. SQLite) vs a local service backend is an implementation hypothesis, not a selection.

B. **Preview pipeline:** immutable derived key = source identity/revision + stream + sample policy/version + chosen presentation size/color/orientation + derivation version; manifest includes target vs observed timestamps, tile coordinates, output digest and missing/failure state. Decode strategy candidates: one sequential sampling pass vs sparse indexed seek/FFmpeg subprocess vs native decode; compare GOP lengths, long videos, slow disks and VFR. Prefer cost-effective static thumbs, then sheets, then selective motion. Use scaled images, bounded concurrency, cancellation, prefetch around viewport, byte-aware decoded cache and separate compressed disk budget. Deduplicate in-flight requests; atomic publish of complete artifacts; quarantine corrupt/missing packs. No cache identity based on pathname alone.

C. **Presentation:** viewport virtualization and item recycling, stable keying and selection, row-level overscan, use shared static sprite plus clip rectangles where density justifies it. Large horizontal strips may exceed texture/decode budgets; choose tiled pages. Keep scroll anchors when data arrives, and never display stale previous-query results as current. Separate asset retrieval priority from index workers; one focused active decoder and bounded prefetch. Responsive thumbnail sizes should use distinct cache tiers. A byte budget is better than a count-only cap but measured live decoded images, pending jobs and GPU surfaces also matter.

D. **Retrieval:** lexical metadata baseline, explicit representation treatments, source-diverse result grouping without rewriting original candidate score. Candidate temporal merging should not imply identity. Preserve raw score, generation and rank; use calibrated confidence only if actually validated. Measure recall and human task utility before adding ANN or databases. Prefer transparent filter pushdown and top-K metadata materialization; stable cursor binds query/filter/sort/generation. A display grouping phase can be independent of matching. Treat text, OCR, audio, imagery and motion as separate channels until a fusion experiment establishes utility.

E. **Agent interface:** same read contract as UI, explicit library/query scopes, bounded result and preview budgets, typed readiness and stale-snapshot errors. Avoid transferring media to agents by default; return references and optional authorized low-resolution previews. Require capabilities and disclosure policies before any local/external tool call. Write/mutation/export permissions separate and default denied. No general-purpose arbitrary file reads.

### 5.1 Planning arithmetic (not workload measurement)

At 160×90 RGBA, a decoded thumbnail is 57,600 bytes (~56 KiB), excluding overhead; 1,000 images ≈ 55 MiB. At 320×180 RGBA, 1,000 images ≈ 220 MiB. A 5×8 320×180 atlas ≈ 8.79 MiB decoded, even if JPEG is small. An assumed archive of 400 h sampled every 5 s yields 288,000 frames, ~16.6 GB at 160×90 raw RGBA, motivating compressed disk assets and bounded decoded caches. At an assumed 10–40 KiB compressed/image, roughly 2.75–11 GiB before metadata and duplicated tiers. These are transparent capacity scenarios, not observed archive size, codec compression or performance. Duration, sample distribution, source count, cache locality and generation overlap change actual costs.

### 5.2 Proposed evaluation (separately authorized in future)

Use frozen synthetic catalogs and later separately approved nonprotected/reference media. Test controlled 1k/10k/100k file records and 50k/300k/1m candidate records; source cardinality and hit skew independently controlled. Measure cold/warm first paint, time to first useful image, p50/p95 query-to-first-page, viewport dropped frames/long tasks, input latency, peak RSS/GPU decoded memory, disk bytes, open handles, I/O queue and background throughput, cancellation delay, stale update count, restart/recovery and missing/offline behavior. Initial provisional target for exploration: warm interactive operations under 100 ms where feasible, scroll near 60 fps on a chosen baseline, no unbounded memory growth and zero stale-generation/identity violations. These are proposed targets, not pass thresholds or measured acceptance. Include long GOP, B-frame, VFR, missing PTS, rotation, anamorphic, HDR, audio-only, damaged files and unavailable disks; exact timestamp tests must compare measured source-native evidence. Include relevance tasks in ballet, dance, music, stage lighting and recurring sets; interleaved human time-to-first-acceptable moment, coverage, false positives, group expansion effort and reviewer agreement. Compare source-diverse vs flat result views; keyboard/touch equivalence, low-vision contrast and accessible availability/score labels. No protected archive run.

## 6. Decision radar

**Research first:** offline catalog and preview abstraction; sprite/strip vs individual tile; result grouping and context; bounded caches/worker lifecycle; modality/scope explanation; read-only agent contract. **Conditional:** scene/motion sampling, multimodal query, audio relation, packed cache, native decoding, vector-store change, annotation projection, alternate-angle grouping. **Reference only:** commercial visual UI, NLE transfer and provider behavior. **Reject for current discovery scope:** whole commercial clone, automatic source deletion/rewrite, unbounded autoplay, interpreting search timestamps as exact edits, provider upload by default, adopting new model or database on a marketing claim, generic autonomous editing.

No framework, player, persistence engine, inference model, provider, export path or implementation is selected by these findings. Unknowns: target OS/backend constraints, actual archive morphology, chosen preview latency/quality budget, query relevance under visually repetitive stages, offline storage topology, accessibility testing, license compatibility, and measured benefit over existing mechanisms.
