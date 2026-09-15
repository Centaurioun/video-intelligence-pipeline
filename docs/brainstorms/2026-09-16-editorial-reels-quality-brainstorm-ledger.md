# Editorial Reels Quality — Brainstorm Ledger

**Date opened:** 2026-09-16  
**Branch:** `planning/editorial-reels-quality-v1`  
**Base:** `main@d2af2486e666c101d256cbc59a0f528446a19e25`  
**Status:** BRAINSTORMING / NOT AN APPROVED DESIGN / NO IMPLEMENTATION AUTHORIZATION

## Purpose

Append-only planning record for the quality-first editorial-video direction discussed with the owner. This ledger intentionally preserves changing preferences, rejected or uncertain ideas, positive and negative findings, source observations, and unresolved questions. It is not a Gate promotion, implementation plan, provider selection, or authorization for broader real-media execution.

## 1. Owner's actual product objective

The core desired user experience is approximately:

> Give the system a natural-language editorial request such as “Create an energetic, aesthetic 30-second Reels video showing children doing ballet, with the instructor appearing from time to time,” and have the system locate suitable moments across the indexed archive, derive usable source ranges, assemble a coherent edit, and leave the human video editor as little corrective work as practical.

The owner does **not** prioritize post-index search latency. Waiting roughly 3, 10, 20, or even 30 seconds for a high-quality search result is acceptable if the returned material is correct and editorially useful. One-time indexing may take multiple days or even longer if additional analysis materially increases quality. The archive does not have to be indexed in one uninterrupted run; it may be processed incrementally in daily batches.

The owner’s quality preference supersedes the earlier optimization emphasis: indexing should be **quality-first**, then as fast as practical without materially sacrificing that quality.

## 2. Current measured starting point

The current experimental persistent local semantic index has already demonstrated:

- one authorized ~4.4-minute real source indexed in ~51 seconds at ~4.5 s sampling;
- 59 measured-PTS samples persisted;
- repeated text queries against the persisted index without query-time media decode or image re-embedding;
- synthetic 320k-row target-scale exact search;
- a later bounded metadata/result-materialization optimization preserving exact output semantics.

These results establish a useful retrieval substrate. They do **not** establish the final editorial-quality system described above.

## 3. Important correction to earlier framing

Earlier discussion said the index should mainly answer “the useful moment is approximately here” and a later deterministic step should find exact edit boundaries.

Owner correction: the final system should aim to get **as close as practical to edit-ready source in/out ranges**. It is acceptable for semantic retrieval to first return an approximate area, but the automated pipeline should then refine that candidate so the output delivered to the editing stage is as close as possible to a usable cut.

This does **not** revoke the temporal-evidence invariant. Semantic/model timestamps are still candidate evidence only. Final usable edit ranges must be mapped/refined against source-native PTS/timebase evidence. The desired improvement is therefore:

`semantic candidate -> dense/local refinement -> measured source range -> editorially usable in/out`

rather than treating a sparse semantic timestamp itself as exact.

## 4. Reels/editing quality problem

A naïve workflow that simply takes a few seconds around each semantic hit can produce poor edits: a clip may begin with the last 1–2 seconds of the previous action, cut in the middle of a movement, or end before landing/recovery. For dance footage, useful extraction should respect both technical shot boundaries and action completeness where possible.

The intended system should therefore distinguish:

- **shot/camera boundaries** — hard cuts, fades, transitions;
- **semantic event boundaries** — e.g. a jump, turn, group movement, teacher demonstration/correction;
- **editorial usable range** — the portion suitable for inclusion in an edit, optionally with safe handles before/after;
- **final timeline choice** — how much of the usable range is actually used in a specific Reels edit.

## 5. Quality-first indexing directions raised so far

### 5.1 Dense frame/image sampling

Current experimental sampling is ~4.5 seconds. The owner is open to substantially denser analysis (e.g. around 1 second or denser) if it materially improves recall and editorial usefulness. Indexing duration is secondary.

Dense sampling alone may still miss temporal semantics such as a pirouette, jump sequence, teacher gesture, or synchronized group movement because a single image does not encode motion history.

### 5.2 Two-eye / multi-representation idea

Proposed conceptual split:

1. **Frame/image representation** for objects, people, environment, composition, costumes, mirrors, studio, etc.
2. **Short video/temporal representation** for actions, motion, sequence, teacher/student interaction, synchronized movement, take-off/landing, turns, etc.

This is a hypothesis for later benchmark, not an approved provider/model choice.

### 5.3 Shot-aware segmentation

Previous repository research had already proposed hybrid segmentation: detect shot/cut boundaries as fences, create overlapping short semantic windows inside shots, optionally adjust with motion evidence, then deterministically refine selected candidates against the source.

Owner independently recalled Subtitle Edit’s scene-change feature and asked whether scene/shot changes can be explicitly indexed alongside semantic samples. This is considered highly plausible and potentially important.

## 6. Subtitle Edit observation — verified

User-provided source: `https://github.com/SubtitleEdit/subtitleedit`.

Current repository documentation explicitly provides **Video -> Generate/import shot changes** and states that it detects scene/shot changes using FFmpeg. The implementation’s default FFmpeg arguments are:

`-i "{video}" -vf "select=gt(scene\,{threshold}),showinfo" -threads 0 -f null -`

This confirms the owner’s memory: Subtitle Edit uses FFmpeg scene scoring and `showinfo` to generate shot-change times, with a sensitivity threshold exposed to the user.

Important interpretation:

- this makes shot-change detection a practical, existing capability rather than a speculative idea;
- the FFmpeg threshold method is a useful transparent baseline;
- it is not guaranteed perfect, especially for gradual fades, compression artifacts, fast camera motion, or ambiguous transitions;
- detected boundaries should be stored with detector/version/threshold/provenance and, when used as hard edit fences, mapped to source-native timing evidence.

## 7. Other shot-boundary options observed

PySceneDetect exposes multiple detector families rather than one scene threshold:

- content difference for fast cuts;
- adaptive detection using a rolling baseline, useful where camera motion would otherwise trigger false cuts;
- threshold-style detection for fades/black transitions;
- histogram and perceptual-hash variants.

TransNetV2 is a trained neural shot-boundary detector with published benchmark results and an inference implementation. It may be useful as a later comparator, but adopting/downloading it is **not authorized** merely by this brainstorm.

Community reports reinforce that no single detector is perfect: users report both false cuts and missed fades, and some tools can be a frame off after timeline/frame-rate transformations. This supports keeping shot detection versioned, benchmarked, and source-time-aware rather than assuming one detector is ground truth.

## 8. Owner idea: explicit tags / labels alongside embeddings

Owner proposed that each indexed moment/window also carry descriptive tags such as:

- child ballet students;
- teacher/instructor visible;
- mirror;
- group movement;
- jump / turn / other movement category;
- camera static;
- studio / outdoors;
- etc.

This is conceptually sound and should **not replace** semantic embeddings. It creates a second retrieval surface that can complement semantic search.

Important distinction:

- **embedding/vector** = open-ended semantic similarity; useful when wording differs or the user asks an unanticipated natural-language concept;
- **tags/structured metadata** = explicit facts/categories that can be filtered, counted, combined, weighted, and audited;
- **free-text caption/description** = human-readable descriptive record that can also support lexical/full-text retrieval;
- **shot boundary record** = technical temporal structure, not a semantic tag.

Automatically generated tags are not automatically facts. They should carry provenance and confidence/evidence status. Model-generated `teacher=true`, for example, must not silently become MEASURED evidence.

## 9. Hybrid retrieval concept

A likely high-quality query path is not “vector OR tags”; it is hybrid:

1. parse the editorial request into open-ended semantic intent plus explicit constraints/preferences;
2. semantic retrieval finds broad candidate moments/windows;
3. structured metadata/tags filter or rerank where appropriate;
4. temporal/video representation improves action matching;
5. shot boundaries prevent candidates from crossing technical cuts;
6. candidate-local refinement returns measured source-native in/out ranges and safe handles;
7. an editorial selector chooses a diverse, coherent set of clips for the requested duration/style.

Example request:

> “Create an energetic and aesthetic 30-second Reels video showing children doing ballet, with the instructor appearing sometimes.”

Possible structured interpretation (illustrative only):

- semantic intent: ballet/dance activity, energetic, aesthetic;
- desired subject: children/students;
- soft inclusion: instructor/teacher in some clips;
- diversity: avoid near-duplicate clips from one shot;
- editorial constraints: complete-looking movements, usable composition, coherent clip boundaries;
- target duration: ~30 seconds.

The system should still retain free semantic retrieval so it can answer requests that were never anticipated in a fixed tag vocabulary.

## 10. One index vs multiple indexes — current interpretation

The owner asked whether scene transitions, semantic embeddings, and tags require separate indexes.

Current best conceptual answer: **not necessarily separate user-visible indexes**. Prefer one coherent per-source/per-generation editorial index with multiple evidence/representation layers, for example:

- source + stream provenance;
- shot-boundary table;
- dense frame samples;
- short semantic windows;
- image embeddings;
- later video/temporal embeddings if justified;
- tag/attribute rows;
- captions/free-text descriptions;
- motion/editability metrics;
- source-native timing/refinement records.

Different embedding models/spaces must remain separate versioned vector spaces; they must not be numerically mixed. But they can belong to the same logical editorial-index generation and share the same source/shot/window identities.

## 11. Important sampling implication raised by the owner

If dense sampling becomes ~1 second, scene changes should not simply be ignored. A better rule is likely:

- preserve shot/transition boundaries explicitly;
- do not allow a semantic window to cross a confirmed shot cut;
- avoid using an ambiguous transition/fade frame as the only representative of a shot;
- sample inside each shot, possibly including a representative shot frame plus regular/dense samples and motion/change peaks;
- keep the transition itself as technical metadata because it is useful for editing.

This is more useful than “take one snapshot every second regardless of what the video is doing.”

## 12. TwelveLabs reference observations

The project already contains curated TwelveLabs research. Current TwelveLabs documentation also shows:

- multimodal video search over visual actions/objects/events, OCR, audio and speech modalities;
- natural-language segment search;
- image and composed image+text queries;
- search grouping at clip/video level;
- filtering using system-generated and user-provided metadata.

These interfaces validate the general product shape of combining semantic retrieval with metadata filtering. They are **not evidence that TwelveLabs should become the production dependency**, and provider-returned segment seconds still require deterministic source refinement before edit-boundary use.

## 13. Existing project research aligns with this direction

The repository’s pre-Astra temporal-segmentation research already recommended a hybrid dance-footage profile:

- shot/cut boundaries as hard fences;
- overlapping 2–6 s semantic windows inside shots;
- motion-aware adjustment around dance events;
- candidate refinement against original source PTS/frame evidence before edit timeline creation.

The owner’s current quality-first direction strengthens the motivation to benchmark this architecture rather than treating fixed 4.5 s snapshots as the final indexing scheme.

## 14. Editable output goal

The preferred final product should minimize human editor labor. Likely outputs include:

1. a rendered preview/proxy of the proposed Reels;
2. a versioned edit plan with exact source identity and measured in/out ranges;
3. an editable timeline/interchange artifact that a video editor can open in an NLE such as Adobe Premiere and adjust with minimal work.

The human editor should mainly perform creative approval/corrections, not manually search the archive, find source clips, and reconstruct rough cuts from scratch.

## 15. Six-cycle refinement — current pass

### Cycle 1 — user value
Search latency is explicitly secondary. Optimize indexing and representation for downstream edit quality, not for millisecond query performance.

### Cycle 2 — retrieval quality
Dense frame embeddings alone improve recall but may still fail on action semantics. Preserve frame retrieval as a layer, not the whole answer.

### Cycle 3 — temporal coherence
Shot boundaries and motion-aware windows are needed to avoid incoherent clips that begin/end across unrelated scenes or mid-action.

### Cycle 4 — hybrid semantics
Embeddings and explicit tags are complementary. Embeddings preserve open-ended recall; tags/metadata add precision, filters and explainability.

### Cycle 5 — editability
The pipeline should refine candidates to measured source-native in/out ranges and safe handles, then assemble an editable timeline—not merely return timestamps.

### Cycle 6 — maintainability/evidence
All layers must be versioned and provenance-preserving. Model labels/tags cannot silently become measured facts; different embedding spaces cannot be mixed; provider timestamps cannot silently become edit boundaries.

## 16. Current favored direction (not yet approved)

A **multi-layer editorial index** appears more promising than either fixed snapshots alone or one giant VLM analysis pass:

`source inventory/provenance`
`-> shot/transition structure`
`-> dense image sampling inside shot fences`
`-> overlapping short temporal windows`
`-> image embedding + optional temporal/video embedding`
`-> structured tags/captions/editability metadata`
`-> hybrid retrieval`
`-> candidate-local dense refinement`
`-> measured PTS in/out + handles`
`-> editorial selection`
`-> versioned edit plan / editable timeline / preview render`

This remains a brainstorming hypothesis until the owner approves a design after further questions and comparison of alternatives.

## 17. Explicit non-decisions / open questions

Not yet decided:

- exact dense frame interval (1 s, 0.5 s, adaptive, etc.);
- exact semantic-window lengths/overlap;
- whether a temporal/video embedding arm materially improves dance/action retrieval over dense frames;
- which shot detector or ensemble wins on this archive;
- controlled tag vocabulary vs open attributes vs both;
- which tags should be generated once at indexing time versus inferred at query time;
- whether audio/music/speech become part of the first quality benchmark;
- how final clip duration and music rhythm should influence in/out adjustment;
- exact NLE interchange target;
- local-only versus later cloud-mirrored storage/search architecture;
- any model/provider download or cloud authorization.

## 18. Sources inspected during this brainstorm

- Subtitle Edit repository: shot-change documentation and current default FFmpeg scene-detection arguments.
- Existing Video Intelligence Pipeline pre-Astra temporal-segmentation research.
- Existing curated TwelveLabs plugin/reference notes.
- Current TwelveLabs documentation for modalities, search, clip grouping, and metadata filtering.
- Current PySceneDetect documentation for content/adaptive/threshold/histogram/hash detector families.
- TransNetV2 public repository/paper descriptions as a possible future comparator.
- A small number of Reddit/editor community reports used only as anecdotal operational context, not as correctness authority.

---

**Ledger rule:** future brainstorming changes should be appended or clearly marked as superseding earlier ideas; do not silently rewrite earlier owner preferences or rejected alternatives.
