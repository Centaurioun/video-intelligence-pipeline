# Source identity

- Logical ID: crop_seek.
- Source used: the public upstream repository mrnkim/crop-seek, not a user fork.
- Source URL: https://github.com/mrnkim/crop-seek
- Local research checkout: external/crop_seek.
- Current exact-name fork check: NOT_OBSERVED. Authenticated GitHub lookup for Centaurioun/crop-seek did not resolve. This is not proof that a private, inaccessible, renamed, or historical fork cannot exist.
- Relationship: GitHub metadata identifies the selected source as public and non-fork. No further ancestry claim is made. The upstream source is used read-only for Phase-0 evidence.
- Capture date: 2026-09-11.

# Exact analyzed revision

- Default branch: main (VERIFIED from upstream metadata and the pinned origin/main ref).
- Analyzed commit: b57bdbc3e9408f24462dec9f2e9e99fc488bb43d.
- Observed commit date: 2026-02-12.
- Local checkout state: clean detached sparse, shallow partial clone with blob:none; its configured sparse paths are README.md, package.json, app/api/, ImageCropArea.js, and SearchResultList.js.
- GitHub-reported repository disk usage: 7,077 KB. The local sparse checkout was approximately 344 KiB after targeted reads and is not a full-repository-size measurement.
- Curated capture: 7 selected source files, approximately 22,912 source bytes at capture, under reference-pack/crop_seek/source/. Each retained file keeps its original source-relative path; curation follows reference-pack/selection-manifest.json.

# Purpose

Crop & Seek is a Next.js demonstration of image and text queries against a pre-existing Twelve Labs video index. Its distinctive interaction is browser-side crop-to-image-query followed by clip-result preview.

# Why it matters to this project

It is a compact reference for a future image-to-video query experience: let a user crop a reference image, search semantic visual matches, and inspect bounded candidate clips. It does not establish the future provider, retrieval architecture, or editing pipeline.

# Relevant architecture

- Next.js 14.2.35 and React 18 presentation application.
- Direct server-route coupling to a Twelve Labs API base URL and index ID supplied through environment variables.
- Text search requests visual and audio search options. Image search requests visual search, clip grouping, fixed confidence/threshold options, and a bounded page size.
- A result-list component obtains HLS and system metadata for each provider result, then previews it with ReactPlayer.
- The crop UI creates a query image in the browser. Crop geometry and query provenance are not persistently represented.

# Data flow

Browser text or image/file/URL input -> local Next.js search route -> configured provider /search endpoint -> provider result data and page information -> local getVideo route for candidate metadata/HLS -> ReactPlayer clip preview.

For an image, the browser may first crop a displayed image, turn that crop into a File/Data URL, and send it through the image-search route. That is useful UX evidence only; it is not a durable evidence or provenance flow.

# Relevant interfaces

- app/api/textSearch/route.js: accepts a text search request and forwards visual plus audio search options.
- app/api/imgSearch/route.js: accepts an image file or image URL and forwards a visual clip-search request.
- app/api/getVideo/route.js: resolves provider video metadata and HLS for a candidate video ID.
- components/ImageCropArea.js: browser crop-to-query interaction.
- components/SearchResultList.js: pagination and bounded HLS preview behavior.

# Reuse hypothesis

Preliminary only:

- OPTIONAL
- REIMPLEMENT CONCEPT: crop-to-semantic-query UX and candidate-preview interaction.
- DO NOT USE: direct provider wrapper, remote-image proxy, timestamp handling, or persistence-free identity model.

No code-reuse recommendation is made. GitHub reports no declared license for this source, so reuse permission is NOT_OBSERVED.

# Key files

Curation intent: preserve the smallest set that explains the query, crop, and preview contracts, without importing the complete UI or assets.

| Original source path | Why retained |
| --- | --- |
| README.md | Stated scope, configuration contract, and source-era model/API claims. |
| package.json | Runtime/dependency boundary. |
| app/api/imgSearch/route.js | Image file/URL to visual clip-search contract. |
| app/api/textSearch/route.js | Text to visual/audio search contract. |
| app/api/getVideo/route.js | Candidate metadata/HLS enrichment contract. |
| components/ImageCropArea.js | Crop-to-image-query UX. |
| components/SearchResultList.js | Result pagination and clip-preview behavior. |

# What was intentionally omitted from the curated pack

- Public/demo assets, screenshots, and media.
- Full frontend pages and unrelated client components.
- Other provider-browsing/proxy routes, including the remote-image proxy route.
- Tests, configuration boilerplate, dependency lockfiles, generated dependencies, and Git history.

The omitted proxy route is still discussed below because targeted inspection showed a security concern; it is not architecture evidence to copy.

# Known limitations / outdated assumptions

- This is a direct provider demo, not a provider-neutral adapter.
- README claims about Twelve Labs API v1.3 and Marengo 2.7/Pegasus 1.2 are source-era assertions. Current API/model compatibility is NOT_OBSERVED.
- Image search has provider/semantic limitations; it is not exact object matching or deterministic crop localization.
- Search results use provider start/end values, but preview floors both values to integer seconds before seeking/stopping an HLS player. These are semantic candidate-preview values, never frame-accurate cut evidence.
- No source-media hash, canonical asset identity, analyzed revision, evidence frames, query provenance, or timestamp-precision field was observed in the selected flow.
- No local processing, deduplication, authentication, rate limit, tenant boundary, audit log, or durable provenance store was observed.
- The inspected remote-image proxy performs an unrestricted axios.get on caller-provided URLs. Treat that as a potential SSRF/privacy and unbounded-fetch pattern; do not reuse it.
- No declared license was observed in upstream metadata, so code-reuse permission remains NOT_OBSERVED.

# Open architecture questions

- Which provider-neutral image-query interface can retain crop coordinates, query identity, and retrieval provenance?
- What source hash/canonical ID and semantic-window model should bind a returned candidate to original footage?
- How will a semantic candidate interval be deterministically refined to measured PTS/frame boundaries?
- What image-fetch validation, privacy, SSRF protection, authentication, and rate limits are required?
- What current provider API/model capabilities should be benchmarked rather than assumed?
- Is any code reuse permitted after an explicit license review?

# Verification state

| Item | State | Evidence |
| --- | --- | --- |
| Upstream identity, visibility, non-fork status, and default branch | VERIFIED | Authenticated GitHub metadata inspection. |
| Exact analyzed SHA and clean local checkout | VERIFIED | Local Git revision, status, remote, and pinned main ref inspection. |
| Exact-name Centaurioun fork | NOT_OBSERVED | Authenticated exact-name lookup did not resolve; scope is current accessible state only. |
| Curated source selection | VERIFIED | Current source directory and selection manifest inspection. |
| Runtime behavior, provider compatibility, and retrieval quality | NOT_OBSERVED | No credentials/index were supplied and no third-party runtime was executed. |
| Frame-accurate timestamp support | NOT_OBSERVED | Static source shows integer-second HLS preview rather than PTS/frame refinement. |
| License permission for code reuse | NOT_OBSERVED | GitHub metadata reported no license declaration. |
