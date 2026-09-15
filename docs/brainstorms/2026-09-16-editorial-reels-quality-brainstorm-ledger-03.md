# Editorial Reels Quality — Brainstorm Ledger, Part 3

**Date:** 2026-09-16  
**Branch:** `planning/editorial-reels-quality-v1`  
**Status:** BRAINSTORMING / EXTERNAL-REFERENCE ANALYSIS / NOT AN APPROVED DESIGN / NO IMPLEMENTATION AUTHORIZATION

This file continues Parts 1–2 without rewriting them. The owner explicitly asked that useful and rejected ideas, changing preferences, external precedents, trade-offs, and uncertain hypotheses be preserved. This part analyzes two owner-supplied open-source references in detail:

- `whyboris/Video-Hub-App`
- `0x90d/videoduplicatefinder`

No external code is imported into this repository by this record. No model download, media scan, provider call, real-media execution, or implementation is authorized by this analysis.

## 35. Why these two references matter

The owner used both products previously and recalled two useful capabilities:

1. Video Hub App creates a browsable local video catalog with representative images/filmstrips, tags, ratings and search-like organization.
2. Video Duplicate Finder identifies perceptually similar/duplicate videos, including versions that may differ in encoding or resolution.

Both directly overlap with the emerging quality-first editorial archive concept, but in different layers:

- Video Hub App is primarily a **human-browsable local media catalog / curation UX reference**.
- Video Duplicate Finder is primarily a **media identity / similarity / duplicate-family / partial-source-match reference**.

The strongest architecture direction is not to adopt either product wholesale. Instead, extract the reusable concepts and integrate them into the project's provider-neutral editorial index while preserving the project's stronger source identity, PTS/timebase and evidence rules.

---

# 36. Video Hub App — verified current state

Analyzed current default branch:

- repository: `whyboris/Video-Hub-App`
- branch: `main`
- inspected head: `6fd5d17b0d6e7045f8e2d06dbf81e47efdbc7f68`
- package version: `3.3.0`
- license declared by package/README: MIT
- platform: Electron + Angular; FFmpeg/ffprobe used locally

The repository is actively maintained in 2026. Recent commits include tag-tray improvements, playlists, favorites-only view, improved thumbnail/filmstrip display, drag-and-drop thumbnail replacement, more compact metadata details, times-played/last-played sorting, and release work for 3.3.0.

### 36.1 What Video Hub App actually indexes

Its per-video data model stores useful catalog metadata including:

- file path/source folder relation;
- duration;
- file size and derived bitrate;
- width/height/resolution bucket;
- fps;
- a lightweight file hash used for change/screenshot identity;
- creation/modification timestamps;
- screenshot count;
- star rating;
- times played / last played;
- optional notes;
- optional playlist membership;
- optional user tags;
- optional default screenshot.

This is a strong **catalog UX** pattern, but it is not source-native editorial timing evidence. In particular, its stored `fps` is a simple reported/rounded frame-rate field and should not replace this project's PTS/timebase discipline.

### 36.2 Thumbnail and filmstrip extraction

Video Hub App uses FFmpeg to generate:

- a single representative thumbnail;
- an evenly distributed filmstrip across the video;
- optionally a preview clip composed from snippets spread across the video;
- a preview thumbnail.

The filmstrip generator places screenshots at evenly distributed temporal positions. Screenshot count can be fixed or derived from video duration, with guardrails for minimum/maximum counts.

**Useful idea:** a lightweight filmstrip/contact-sheet derivative is excellent for human review, editor browsing and quick validation.

**Weakness for our product goal:** evenly spaced thumbnails are a browsing convenience, not a high-recall editorial retrieval strategy. They can miss short actions and do not respect shot boundaries or semantic event boundaries. Therefore they should be treated as a derivative preview layer, not the core semantic index.

### 36.3 File-system watching / incremental ingest

Video Hub App uses fast directory enumeration plus `chokidar` watchers. New files are queued for metadata extraction, then thumbnail extraction. Deleted files are reflected in the catalog. Metadata and thumbnails are handled as separate queues.

This strongly matches the owner's intended long-term usage: after the historical archive is processed once, new daily videos should be picked up incrementally rather than forcing a full archive rebuild.

**Potential adaptation:** preserve a multi-stage ingest state such as:

`DISCOVERED -> PROBED -> SHOT-MAPPED -> SEMANTIC-INDEXED -> QUALITY-SCORED -> READY`

and allow lightweight metadata/thumbnail availability before expensive semantic/temporal analysis completes.

### 36.4 Tags — important correction to the owner's memory

Current Video Hub App does support manual tags extensively: per-video tags, tag colors, frequency lists, batch editing, tag trays and filtering.

It also has "automatic tags", but current code shows that these automatic tags are derived from **video file names / repeated filename words**, not visual AI understanding of the video content. The worker searches repeated one-word/two-word patterns across filenames.

Therefore Video Hub App is useful evidence for **tag UX and curation**, but not a ready-made visual auto-tagging engine.

For this project, visual/action tags would require our own model-derived tag/caption layer with confidence/provenance.

### 36.5 Ratings, favorites, notes and playlists

Video Hub App supports:

- star ratings;
- favorites (implemented as a top rating state);
- free-form notes;
- playlists;
- times-played / last-played data;
- manual representative-thumbnail choice.

These are highly relevant to the emerging editor-feedback layer.

Possible adaptation:

- editor approval/rejection can become durable feedback;
- "favorite" can become an explicit human editorial preference marker;
- notes can store human comments on why a clip is useful;
- playlists can inspire candidate bins / named editorial collections;
- a manually chosen representative frame can override an automatically chosen thumbnail without changing source evidence.

### 36.6 Similar-video feature — important limitation

Video Hub App has a "related/similar videos" tray, but the inspected similarity implementation compares **words in cleaned filenames**. It is not visual/perceptual video similarity.

Therefore this specific feature should **not** be used as a technical reference for duplicate or semantic similarity. Its UI pattern is still useful: "show related material next to the current item" is valuable for an editor.

### 36.7 Fuzzy search

Video Hub App uses Fuse.js fuzzy text search over cleaned filenames. This reinforces a useful UX principle: semantic vector search should not eliminate ordinary filename/path/tag/text search. A future editorial archive should support multiple query surfaces together:

- semantic embedding search;
- tag/structured-filter search;
- caption/full-text search;
- filename/path search;
- provenance/duplicate-family navigation.

### 36.8 Remote/local-server concept

Video Hub App can expose a simplified local server UI to another device on the same network. This is not a current project requirement, but it is a useful future UX precedent for a local-first archive: heavy indexing may remain on the workstation while a phone/tablet/browser can browse previews and make curation decisions.

### 36.9 What to reuse from Video Hub App

**High-value ideas to adapt:**

- watch folders / incremental ingest;
- separate ingest stages and queues;
- fast catalog browsing;
- per-video filmstrips/contact sheets;
- manual tags + tag colors + batch operations;
- ratings/favorites/notes;
- playlist/candidate-bin concept;
- manually replaceable representative thumbnail;
- related-items UI;
- filename/fuzzy/text search alongside semantic search;
- local-first remote browsing as a later UX possibility.

**Do not copy as core semantics:**

- filename-derived "auto tags" as if they were visual labels;
- filename-word "similar videos" as if it were perceptual similarity;
- evenly distributed filmstrip samples as the final retrieval index;
- rounded FPS as edit-boundary timing evidence;
- lightweight path/hash identity in place of the project's SHA256/provenance model.

---

# 37. Video Duplicate Finder — verified current state

Analyzed current default branch:

- repository: `0x90d/videoduplicatefinder`
- branch: `master`
- inspected head: `657605427548d37f4b49402cd57b152588671c0a`
- current README describes the 4.1.x line
- license: AGPLv3

This project has evolved substantially beyond a simple perceptual-hash duplicate finder. Current features include classic visual similarity, pHash, audio-based partial-clip matching, optional DINOv2/ONNX image-embedding matching, visual partial-clip matching, persistent caches, CLI/Web/Docker surfaces and explicit rescan/reuse behavior.

## 38. Classic duplicate matching — useful but not the whole answer

The classic path samples frames from videos and compares perceptual/gray-image representations. The UI describes configurable frame counts spread across the timeline; increasing sample count reduces false matches at additional scan/database cost.

This is relevant as an **archive deduplication baseline**, not as semantic retrieval.

Potential role in our pipeline:

- detect exact/nearly identical exports cheaply;
- collapse obvious duplicate families before running expensive semantic analysis on every copy;
- still retain every source/location record so no media is silently discarded.

## 39. Partial-clip matching is especially relevant

Current VDF can identify when a shorter video is a segment of a longer video.

It has two complementary approaches:

### 39.1 Audio fingerprint partial matching

The README describes Chromaprint-style audio fingerprints and a sliding-window Hamming-similarity match. A matching shorter clip receives a temporal offset into the longer source and can be visually confirmed.

### 39.2 Visual partial matching

The newer AI path samples dense keyframes, computes local DINOv2 image embeddings, and looks for multiple frame matches that agree on a consistent temporal offset. The code requires several consistent hits rather than trusting one coincidentally similar frame.

This works even for silent, muted or re-dubbed clips where audio fingerprinting cannot help.

**Very high-value implication for this project:** many archive folders may contain exports, excerpts, cropped versions, social-media derivatives or re-encodes of longer sources. If we can establish a relation such as:

`short_clip MATCHED to long_source around offset X`

then semantic analysis can avoid treating every copy as an unrelated event. Search results can also cluster duplicates and prefer the highest-quality/canonical source while still exposing alternatives.

This relation fits the project's `MATCHED` evidence class. It must **not** automatically become exact source PTS. An approximate clip offset still requires deterministic source-native refinement before edit use.

## 40. AI image-embedding duplicate matching

VDF currently uses a local DINOv2-small ONNX image embedding model for an optional AI pass. The documented purpose is robust matching of transformations that classic pixel methods can miss, including:

- crop;
- mirror;
- zoom;
- letterboxing;
- color grading;
- other heavy visual edits.

The model runs locally. The code L2-normalizes embeddings and supports compact quantized storage for its sidecar caches.

This is highly relevant to archive identity, but should remain conceptually separate from our semantic text-to-video retrieval representation. DINOv2-like image embeddings are useful for "is this visually the same content?" even when a text-aligned SigLIP-like space is used for "does this match my natural-language request?"

This reinforces the multi-representation design:

- **identity/similarity embedding space**;
- **text-aligned semantic retrieval space**;
- later **temporal/action representation space**;

all sharing source/shot/window IDs but never numerically mixed.

## 41. Dense keyframe cache and sidecar storage

VDF deliberately keeps neural embeddings out of its main file metadata object/database and uses a separate sidecar cache. Records are validated by file size + mtime and stored independently so users who do not need AI matching do not pay the full memory/database cost.

Our project already has a stronger generation/space identity mechanism, but the pattern remains useful:

- optional representations should be independently versioned;
- expensive derivatives should be regenerable;
- a representation can be absent without corrupting core provenance;
- model-space changes should not force unrelated metadata layers to be rewritten.

The VDF quantized-cache approach is an interesting future storage optimization, but quality-first retrieval should **not** switch our semantic vectors from float32 merely for storage savings without a measured quality/equivalence benchmark.

## 42. Frame-usability filtering

VDF's dense AI pass contains a streaming frame filter that excludes:

- very dark frames, because they can embed deceptively similarly regardless of content;
- byte-identical consecutive frames, because repeated identical frames can manufacture false evidence for a partial match.

This is directly useful as a design clue for our quality-first index, with an important refinement:

- a black/dark frame may be useless as a semantic content embedding;
- but it may be valuable technical evidence of a fade/transition;
- therefore "do not semantic-embed as ordinary content" should **not** mean "throw away the timestamp or transition evidence".

A future sampling policy can classify samples such as:

`CONTENT_USABLE`, `TRANSITION_DARK`, `DUPLICATE_FRAME`, `MOTION_BLUR`, etc.

and decide separately whether each feeds semantic embeddings, shot detection, quality scoring or only provenance.

## 43. Incremental caching and crash/restart lessons

VDF's current code contains an explicit lesson from prior failures: writing a multi-hour dense-embedding cache only at the very end caused users to lose all work after interruption. The current implementation checkpoints the sidecar periodically during long scans.

This is directly relevant to the owner's willingness to let archive indexing run over days/weeks.

The quality-first archive index should therefore not merely be "restartable per source". It should also expose visible, durable progress across a multi-day batch:

- source completed;
- shot detection completed;
- frame/video embeddings completed;
- tags/captions completed;
- quality scores completed;
- candidate/local refinement state if applicable;
- explicit failure/retry state.

Long processing time is acceptable; losing hours/days of completed quality analysis is not.

## 44. Storage-aware concurrency is a useful operational idea

VDF partitions scanning work by storage device and assigns different concurrency to avoid seek-thrashing HDDs/network shares while allowing faster media on SSDs to use more workers. It also separates media-read concurrency from CPU matching concurrency.

This is a strong future reliability/scale idea for the owner's archive, especially if media eventually spans:

- internal SSD;
- external disks;
- NAS/network volumes;
- cloud-mounted/cache locations.

It is not needed to define retrieval quality, but it can later let us spend more analysis time per video without making the workstation unusable.

## 45. Moved-file recognition and derivative reuse

VDF stores an OpenSubtitles-style content fingerprint so a moved file can be recognized and its derived metadata reused instead of re-decoding from scratch.

Our project already prefers full SHA256 as stronger source identity. The reusable product lesson is nevertheless important:

> physical path is a location, not content identity.

If a source moves from one folder/disk to another, the expensive semantic/editorial index should follow/reassociate with the same content identity rather than recompute solely because the path changed.

Our existing SHA256 source-object/source-location separation is therefore directionally stronger than VDF's lightweight moved-file identity and should be retained.

## 46. Multi-arm matching as a general pattern

A particularly useful VDF design principle is that the optional AI matching pass **adds** strong matches rather than silently replacing/hiding the classic path. Multiple signals have distinct strengths:

- cheap metadata / exact identity;
- perceptual frame hashing;
- audio fingerprinting;
- visual neural embeddings;
- temporal-offset consistency.

This is a strong precedent for our editorial index:

- do not bet the whole system on one model;
- preserve independent evidence arms;
- allow multiple weak/strong signals to support a candidate;
- keep provenance so we know *why* two clips were grouped or a moment was selected.

## 47. VDF licensing caution

VDF is AGPLv3. That is materially different from Video Hub App's MIT license.

For this brainstorming the safest posture is:

- freely study its algorithms, architecture and operational lessons;
- reimplement needed concepts independently against our own specifications/tests;
- do not casually copy VDF source code into this project;
- if direct reuse is ever proposed, perform a deliberate license review first, especially because future productization remains conceivable even if current use is private/internal.

This is an engineering-risk note, not legal advice.

---

# 48. Combined insight: introduce a "duplicate / source-family" layer before editorial selection

The strongest new idea from VDF is that duplicate detection should become a first-class archive relation rather than a cleanup afterthought.

Possible logical records:

```text
source_object A
source_object B
relation = EXACT_DUPLICATE | NEAR_DUPLICATE | PARTIAL_CLIP | TRANSFORMED_COPY
similarity_method = sha256 | perceptual | audio_fingerprint | visual_embedding | mixed
confidence / thresholds / model-version
matched_offset_candidate
relation_evidence = MATCHED
```

This can improve editorial quality in several ways:

1. avoid filling Top-K with five encodes of the same performance;
2. choose the highest technical-quality copy as the preferred editing source;
3. use a shorter derivative as a retrieval clue but map back to a better master source where possible;
4. keep alternate versions available if crop/orientation differs and one version is better for Reels;
5. reduce unnecessary repeated expensive indexing of identical content;
6. preserve provenance instead of deleting duplicates.

This is much more valuable than simply "delete duplicates".

## 49. Combined insight: distinguish duplicate suppression from editorial diversity

Two separate concepts must not be collapsed:

- **duplicate-family suppression:** same or nearly same underlying footage;
- **editorial diversity:** different usable moments that happen to depict similar ballet content.

The system should strongly suppress true duplicate copies while still allowing multiple genuinely different performances/angles of the same movement.

This suggests hierarchical grouping:

`source family -> shot/event family -> candidate clips`

rather than one flat nearest-neighbor list.

## 50. Combined insight: human feedback becomes a first-class index layer

Video Hub App's stars/favorites/tags/notes/playlists suggest a valuable human-feedback plane over the machine-generated index.

Possible editor actions to persist:

- accepted clip;
- rejected clip;
- favorite source/shot;
- replacement requested;
- manually adjusted in/out;
- manually selected representative thumbnail;
- custom tag added/removed;
- quality score overridden;
- final clip used in exported Reel.

The first version does **not** need to train a model from this feedback. Simply preserving it creates future opportunities to learn institution/editor preferences while immediately improving re-ranking and avoiding repeated bad suggestions.

## 51. Combined insight: preview derivatives should be cheap and regenerable

Video Hub App's thumbnail/filmstrip/preview-clip pattern is valuable for editor UX, while VDF demonstrates on-demand/high-quality thumbnail paths and cache separation.

Proposed derivative hierarchy:

- tiny thumbnail per indexed moment/window;
- shot-level filmstrip/contact sheet;
- optional low-res preview clip for a candidate range;
- original source remains immutable and authoritative;
- previews are cache artifacts, never timing evidence;
- missing/corrupt previews can be regenerated without invalidating semantic/provenance records.

## 52. Combined insight: do not process every frame equally

Both references support a more selective quality-first philosophy:

- Video Hub App shows that representative previews can be sparse for browsing;
- VDF shows that dark/identical frames can be poor embedding evidence;
- our own shot-aware discussion shows boundaries and motion peaks deserve special treatment.

A future high-quality sampler therefore need not blindly embed every 1.000 seconds. It can preserve a guaranteed dense baseline while allocating more analysis around:

- shot starts/ends;
- high motion/action;
- changing subject/layout;
- potentially high-quality moments;
- ambiguous candidates requiring refinement.

A possible benchmark structure is:

1. fixed 1.0 s baseline;
2. fixed 0.5 s high-recall baseline;
3. shot-aware 1.0 s + boundary samples;
4. shot + motion adaptive profile;
5. add temporal/video embeddings to the best image-sampling profile.

Quality must determine the winning profile, not processing speed alone.

## 53. Six-cycle refinement — external-reference pass

### Cycle 1 — archive identity
VDF demonstrates that duplicate and partial-copy relations are valuable data, not merely deletion candidates. Add a source-family/provenance layer rather than indexing all copies as unrelated media.

### Cycle 2 — human browsing/curation
Video Hub App demonstrates that thumbnails, filmstrips, tags, ratings, notes, favorites and playlists materially improve human handling of a large local archive. Add these as a UI/feedback layer without confusing them with semantic evidence.

### Cycle 3 — retrieval quality
Keep multiple retrieval/evidence arms: text-aligned semantic embeddings, identity/perceptual similarity, structured tags/captions and later temporal/action embeddings. Do not collapse them into one opaque vector space.

### Cycle 4 — temporal robustness
Partial-copy offset consistency and shot-boundary structure both reinforce the need to reason over *sequences*, not isolated still frames. Candidate-local source refinement remains required before edit-ready in/out.

### Cycle 5 — long-running operations
Multi-day archive indexing needs checkpointing, incremental ingest, cache reuse and visible stage progress. A quality-first system may be slow, but it must be safely interruptible and resumable.

### Cycle 6 — product/editor workflow
The index should surface a browsable editorial catalog with related/alternate material, human override and reusable candidate bins. The strongest product is not an opaque auto-Reel generator; it is an AI editorial assistant that can generate strong rough cuts while keeping its evidence and alternatives inspectable.

---

# 54. Reuse classification after this analysis

## Video Hub App

**ADAPT CONCEPTS / POSSIBLY REUSE SMALL MIT-LICENSED IMPLEMENTATION IDEAS AFTER REVIEW**

Highest-value areas:

- library/watch-folder UX;
- staged metadata/thumbnail queues;
- filmstrip/contact-sheet UX;
- manual tags/ratings/favorites/notes/playlists;
- related-item browsing;
- local-first remote browsing.

Do not treat its filename similarity, filename tags or screenshot timing as our semantic/timing engine.

## Video Duplicate Finder

**ADAPT ALGORITHMIC/ARCHITECTURAL IDEAS / CLEAN-ROOM REIMPLEMENT PREFERRED**

Highest-value areas:

- duplicate families;
- transformed-copy detection;
- partial-clip/source matching;
- audio + visual complementary matching;
- consistent temporal-offset quorum;
- dark/duplicate frame filtering;
- sidecar derivative caches;
- periodic checkpoints;
- per-drive concurrency;
- moved-file derivative reuse concept.

AGPLv3 makes casual direct code incorporation undesirable without explicit license review.

---

# 55. What this changes in the favored editorial-index concept

Previous favored concept:

`source -> shot map -> dense frames + temporal windows -> embeddings/tags/quality -> retrieval -> precise refinement -> edit timeline`

Refined concept after these two repositories:

`source inventory + immutable identity`
`-> duplicate/source-family matching`
`-> technical probe`
`-> shot/transition map`
`-> guaranteed dense + adaptive sampling`
`-> image semantic representation`
`-> optional temporal/action representation`
`-> tags + captions + intrinsic quality/editability scores`
`-> preview derivatives (thumbs/filmstrips)`
`-> hybrid search + duplicate suppression + editorial diversity`
`-> candidate-local dense refinement`
`-> measured source-native usable ranges + handles`
`-> role-aware primary/alternate clip bundles`
`-> edit variants / editable timeline`
`-> durable editor feedback`

This remains a design hypothesis, not an approved architecture.

# 56. New open questions created by this analysis

- Should duplicate/source-family detection happen before expensive semantic indexing, after it, or in a cheap preliminary pass plus later enrichment?
- Which archive relations warrant exact full-SHA identity, perceptual similarity, audio match and visual-embedding match?
- How aggressively should semantically identical duplicate copies be suppressed at search time?
- If a transformed social-media copy is easier to retrieve but a master source has better quality, when should the system automatically prefer/map back to the master?
- Which preview derivatives should be generated eagerly versus only when an editor requests them?
- Which human feedback signals should immediately alter ranking, and which should only be logged for later study?
- Should representative-thumbnail override be per source, per shot or per candidate range?
- Should low-quality/dark/duplicate frames be omitted from semantic embedding but retained as technical/transition records?
- Should quantized identity embeddings be studied separately from full-precision semantic embeddings?

# 57. Sources inspected in this pass

Video Hub App:

- current README/package metadata;
- per-video `ImageElement` / screenshot settings model;
- FFmpeg thumbnail/filmstrip/preview extraction;
- fast scan + chokidar watcher/queues;
- automatic filename-tag worker;
- manual tag paths;
- fuzzy filename search;
- filename-word similarity implementation;
- current 2026 commit history around tags, playlists, thumbnails, favorites and metadata.

Video Duplicate Finder:

- current README / 4.1 feature contract;
- current master head;
- dense visual partial-match implementation;
- DINOv2 ONNX embedder and quantized cache path;
- dense frame filter;
- cached file-entry identity/derivative fields;
- checkpoint behavior;
- scan/concurrency architecture;
- pHash/sample-count settings and quality-selection references;
- AGPLv3 license declaration.

---

**Ledger rule:** preserve future external-reference findings append-only. If a later benchmark disproves a favored idea, record the reversal and its evidence rather than rewriting this brainstorm as though the earlier hypothesis never existed.
