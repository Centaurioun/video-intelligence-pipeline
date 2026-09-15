# Video Duplicate Finder — Deep Source Analysis for Editorial Archive Intelligence

**Date:** 2026-09-16  
**Project branch:** `planning/editorial-reels-quality-v1`  
**Status:** BRAINSTORMING / SOURCE-CODE RESEARCH / NOT AN APPROVED DESIGN / NO IMPLEMENTATION AUTHORIZATION  
**Upstream repository:** `https://github.com/0x90d/videoduplicatefinder`  
**Upstream commit analyzed:** `657605427548d37f4b49402cd57b152588671c0a` (`master`, verified 2026-09-16)

## 0. Why this document exists

The owner clarified that near-term productization is **not** the objective. The immediate objective is to make the local video-intelligence/editorial workflow work as well as possible for the owner's own archive. The owner therefore explicitly prefers not to re-discover already-solved engineering if Video Duplicate Finder (VDF) already contains a useful implementation. Direct reuse is acceptable in principle.

That preference changes the research question from:

> “What ideas can we copy conceptually from VDF?”

into:

> “Which parts of VDF can we use substantially as-is, which parts should be adapted, which parts should remain separate from our existing system, and what evidence can VDF add to an editorial archive index?”

This document is a **deep source analysis only**. It does **not** authorize downloading VDF, downloading its AI model or runtime, executing it on real archive media, vendoring AGPL code, modifying the Video Intelligence Pipeline implementation, or changing any Gate status.

---

# 1. Executive conclusion

VDF is substantially more useful to this project than a conventional “duplicate-file finder.” At the analyzed commit it contains five capabilities that map directly onto the editorial-archive problem:

1. **whole-video visual duplicate / transformed-copy matching**;
2. **partial-clip → longer-source matching by audio fingerprint**;
3. **partial-clip → longer-source matching by dense visual embeddings even when audio is absent or changed**;
4. **robust long-running-library engineering**: caching, checkpointing, crash quarantine, bounded memory, drive-aware concurrency, moved-file relinking, corruption recovery;
5. **duplicate-group hygiene**: multiple match methods, method provenance, threshold/quorum logic, anti-daisy-chain validation, and quality metadata for choosing a preferred member.

For our project, the strongest interpretation is:

> **VDF can become a local “source-family / derivative-lineage engine” alongside—not instead of—the existing semantic editorial index.**

The existing SigLIP persistent index answers:

> “Where are moments semantically similar to this natural-language request?”

VDF answers a different question:

> “Which files or excerpts are actually the same underlying visual/audio material, perhaps re-encoded, cropped, mirrored, trimmed, muted, or re-dubbed?”

Those two questions should stay separate and then meet at query/edit time.

The first integration option worth testing later is **not a port of VDF into Python**. It is to pin a known VDF CLI build/source commit and use it as a **local sidecar analyzer**, consuming its JSON results into our own source-family relation tables. This reuses far more proven VDF behavior with less reinvention. If later we need tighter integration, selected algorithms can be vendored/adapted deliberately.

---

# 2. What VDF should NOT replace

A deep source review makes several boundaries clearer.

## 2.1 Do not replace our canonical source identity

Our persistent index uses full source SHA-256 identity. VDF uses path, size, timestamps, and a cheap OpenSubtitles-style `OsHash` for some relocation/reuse decisions.

VDF's cheap fingerprint is excellent as a **candidate relocation hint**, but it is weaker than our full SHA-256. Our canonical content identity should remain SHA-256.

Rule proposed for future design:

> cheap fingerprint may nominate a likely moved/copy relationship; full SHA-256 proves byte identity before reusing canonical content rows.

## 2.2 Do not replace our source-native temporal discipline

VDF's partial-clip match can output a coarse offset in seconds. Its dense AI matcher explicitly uses tolerance around a common time offset. That is good enough to say:

> “this short clip appears to come from approximately this point in the longer source.”

It is **not** sufficient to become an edit boundary.

Our project invariant remains:

- partial-match offset = `MATCHED` candidate evidence;
- source-native PTS/timebase refinement = exact temporal evidence;
- never infer VFR frame position as seconds × nominal FPS.

## 2.3 Do not replace the text-image semantic search space

VDF's AI matcher uses **DINOv2-small image embeddings**. DINOv2 is appropriate for visual similarity and transformed-copy matching, but it is not the same task as text-to-image semantic retrieval.

Our current semantic retrieval evidence is tied to the frozen SigLIP text/image preprocessing and float32 embedding space. VDF's DINO embeddings should be a separate **duplicate/source-family representation**.

## 2.4 Do not replace our committed-vector / SQLite authority protocol

VDF has sophisticated persistence, but its database solves a different problem. Our current SQLite + `vectors.f32` generation protocol already provides stronger explicit row/byte commit authority for the semantic index.

VDF persistence ideas should improve sidecars and reliability; they should not replace the existing semantic index's authority model without separate evidence.

---

# 3. The most practical reuse strategy: VDF as a local sidecar analyzer

VDF already has a CLI, persistent scan database, JSON/CSV/text result output, and all of the duplicate/partial-match machinery behind one program.

The CLI JSON output groups `DuplicateItem`s and preserves fields including:

- group id;
- similarity;
- file path;
- file size;
- duration;
- frame size;
- video/audio format metadata;
- flags describing match type;
- partial-clip offset.

Relevant upstream code:

- `VDF.CLI/Output/ResultFormatter.cs`
- `VDF.Core/ViewModels/DuplicateItem.cs`
- `VDF.Core/DuplicateFlags.cs`

This suggests a clean later architecture:

```text
archive
  |
  +--> our semantic editorial index (SigLIP / tags / captions / quality / shot map)
  |
  +--> pinned VDF local analysis
          |
          +--> JSON relationship evidence
                   |
                   v
        our source-family relation tables
```

The project would **not** use VDF deletion actions. Its media input remains read-only. We would consume only analysis results and VDF's own sidecar/cache files.

### Why this is attractive

- avoids reimplementing hundreds/thousands of lines of mature duplicate logic;
- keeps the semantic-retrieval implementation focused;
- preserves VDF's tested failure handling;
- gives us explicit provenance (`AiMatched`, `PartialClip`, `PHashMatched`, etc.);
- makes replacing/upgrading VDF later easier than deeply forking it immediately.

### Important limitation

VDF's current `OnnxEmbedder` creates an ONNX Runtime session without configuring a GPU execution provider. At this analyzed commit its DINOv2 inference path is therefore effectively CPU-oriented. That may be slower than our MPS SigLIP path on Apple Silicon. This is not necessarily a problem because source-family analysis is a one-time/background job and quality is the owner's priority, but it should be measured before archive-wide use.

---

# 4. Match evidence: preserve the method, not only “duplicate=true”

VDF's `DuplicateFlags` currently include:

- `Flipped`
- `PartialClip`
- `AiMatched`
- `GrayscaleMatched`
- `PHashMatched`

This is exactly the kind of provenance our project should preserve.

A future source-family relationship should not contain only:

```text
same_content = true
```

It should look more like:

```text
relation_id
object_a_sha256
object_b_sha256
relation_type
match_method
similarity
candidate_offset
transform_flags
model_or_algorithm_identity
thresholds
observed_at
source_tool
source_tool_commit
```

Illustrative relationships:

```text
FULL_VISUAL_DUPLICATE / PHASH
FULL_VISUAL_DUPLICATE / DINO
PARTIAL_CLIP / AUDIO_FINGERPRINT
PARTIAL_CLIP / DINO_OFFSET_CONSISTENCY
HORIZONTAL_FLIP_MATCH
```

Within the project's evidence vocabulary, these relationships are primarily **MATCHED** evidence. A VDF partial offset remains MATCHED candidate timing, not MEASURED edit timing.

---

# 5. VDF's classic matchers: still useful even in an AI-heavy system

VDF does not throw away conventional matching after adding AI. Instead, AI is an **additional union pass**.

In `ScanEngine.CheckIfDuplicate`:

1. classic grayscale/pHash logic is tried;
2. if classic says match, that result remains a match;
3. if classic rejects and AI is enabled, the DINO embedding comparison may add the pair;
4. AI does not veto a classic match.

This is a strong architecture principle for us:

> keep cheap/transparent evidence arms and allow model evidence to add coverage; do not force one model to become the sole authority.

## 5.1 pHash quorum rather than one lucky frame

VDF's pHash comparison requires a configurable fraction of sampled positions to pass individually. Current default is 60%.

The code explicitly documents why: a single black intro/title frame can make unrelated videos appear similar, while one divergent sample can also hide a true duplicate if the logic is too brittle.

Relevant paths:

- `VDF.Core/Settings.cs` — `PHashRequiredMatchingSampleRatio = 0.6f`
- `VDF.Core/ScanEngine.cs` — `TryComparePHashes`
- `VDF.Core.Tests/PHashQuorumTests.cs`

This suggests a broader editorial-index rule:

> important relationships should be supported by a **quorum / consistent pattern of evidence**, not one coincidental frame.

## 5.2 pHash implementation itself

VDF's current pHash uses a 32×32 grayscale image and computes only the 8×8 low-frequency DCT block needed for the 64-bit hash.

Relevant code:

- `VDF.Core/pHash/PerceptualHash.cs`

This code is a reasonable direct-reuse candidate if we later need a fast perceptual-hash signal in a C# helper. If the main integration is VDF CLI, there is no reason to copy it separately at first.

---

# 6. DINOv2 whole-video matching

VDF's local AI pass uses:

- DINOv2-small;
- ONNX Runtime;
- 224×224 RGB frames;
- ImageNet normalization;
- L2-normalized embeddings;
- 384 dimensions;
- optional int8 quantization for storage.

Relevant code:

- `VDF.Core/AI/OnnxEmbedder.cs`
- `VDF.Core/AI/EmbeddingMath.cs`
- `VDF.Core/AI/EmbeddingPipeline.cs`
- `VDF.Core/AI/UnionEmbeddingStore.cs`

Current pinned model metadata in `AiComponents.cs`:

```text
model file: dinov2-small-int8.onnx
model SHA-256: 3afdc8bc63b50558d6e5770f5b799bb82455c2311183a2de43803f343a29d917
ONNX Runtime: 1.23.2
```

No model/runtime download is authorized by this document.

## 6.1 Why DINO is useful to us

DINO visual embeddings can catch relationships that pixel/pHash methods miss, including transformed copies such as:

- crops;
- mirror transforms;
- zoom;
- letterboxing;
- substantial color grading;
- re-encoding;
- some other heavy edits.

That is particularly useful for a social-media archive where the same source footage may have been exported repeatedly in altered forms.

## 6.2 Why DINO must remain separate from SigLIP

DINO answers “do these visuals look like the same underlying content?”

SigLIP answers “does this visual match a textual concept?”

Do not collapse them into one vector space or reuse DINO thresholds for semantic retrieval.

---

# 7. VDF's quantized embedding storage

`EmbeddingMath.cs` quantizes an L2-normalized 384D float vector to signed int8 using approximately `round(x * 127)`.

The result is only 384 bytes per frame rather than 1,536 bytes for float32 384D, and much smaller than our current 768D float32 semantic vectors (3,072 bytes/sample).

VDF then computes cosine-like similarity from integer dot products and uses SIMD where available.

### Reuse recommendation

For **duplicate/source-family embeddings**, this is a strong technique worth keeping if we use VDF's DINO implementation.

For our **semantic SigLIP vectors**, do not quantize simply because VDF does. Our real-media retrieval and 320k exact-search evidence was produced using float32. Any quantization there would be a separate representation/quality benchmark.

---

# 8. Sign-signature prefilter

VDF derives a sign-bit signature from each quantized DINO vector and uses Hamming distance as a cheap prefilter before the exact dot product.

Relevant functions:

- `EmbeddingMath.SignSignature`
- `EmbeddingMath.HammingDistance`
- `EmbeddingMath.SignatureHammingBound`

This is a clever way to cut the number of expensive exact comparisons in the dense partial-clip matcher.

### Where it fits

Potentially useful for:

- source-family candidate generation;
- very large all-vs-all duplicate comparisons.

### Where it does not automatically fit

Do not put this prefilter in front of the semantic natural-language retrieval path without recall testing. A duplicate detector can tolerate a differently calibrated tradeoff than a creative editorial retrieval system where missing a unique shot may matter more than extra candidates.

---

# 9. Dense visual partial-clip detection — one of VDF's most valuable components

This is probably the single most directly useful algorithm for our archive lineage problem.

Relevant file:

- `VDF.Core/ScanEngine_AiPartial.cs`

VDF samples dense keyframes, computes DINO embeddings, and asks:

> Can several frames in this shorter video be located inside the longer video at one consistent temporal offset?

## 9.1 Sampling policy

At the analyzed commit:

```text
max dense frames per file = 400
interval = max(clamp(duration / 60, 5s, 15s), duration / 400)
```

So the partial-duplicate pass deliberately remains coarse/bounded. It is designed for **identity/containment detection**, not editorial micro-analysis.

This is appropriate for source-family detection and should not be confused with our future 0.25–1.0 s editorial sampling discussion.

## 9.2 Matching rule

For every plausible clip-frame/source-frame pair:

1. invalid dense slots are ignored;
2. sign-Hamming prefilter rejects implausible pairs cheaply;
3. exact quantized cosine is computed for survivors;
4. a frame hit is recorded if similarity passes the threshold;
5. each hit implies a candidate time offset: `source_time - clip_time`;
6. hits are sorted by offset;
7. VDF looks for a cluster around the median offset;
8. at least four consistent hits are required.

Current important constants/settings include:

```text
minimum consistent hits = 4
candidate offset tolerance = ±30 s
AI partial frame-hit threshold = 89% default
```

The corresponding tests prove several critical behaviors:

- a clip cut from a longer source is found at the expected coarse offset;
- unrelated content is rejected;
- fewer than four hits is rejected;
- visually matching frames scattered at inconsistent offsets are rejected;
- invalid/dark/duplicate slots do not contribute;
- different sampling cadences can still align by **time**, not just frame-array index.

Test path:

- `VDF.Core.Tests/AI/AiPartialMatcherTests.cs`

## 9.3 What we should reuse

The **offset-consistency idea** is directly valuable.

Example archive case:

```text
original_master.mov        12:00 long
old_instagram_export.mp4   00:27 long
```

VDF might establish:

```text
old_instagram_export.mp4 ≈ original_master.mov @ ~00:04:38
```

Our system can then:

1. record a MATCHED partial relationship;
2. prefer the master file for new editing;
3. open a bounded region around ~04:38;
4. perform source-native PTS refinement if the relationship is needed for an edit.

The ±30-second VDF clustering tolerance must **never** be mistaken for edit precision.

---

# 10. Dense frame filtering: bad semantic sample ≠ useless temporal evidence

`DenseFrameFilter.cs` excludes:

- dark frames;
- frames byte-identical to the previous raw sampled frame.

The rationale is excellent: dark frames can embed almost identically regardless of underlying content, and duplicated sampled frames can multiply one accidental hit into an artificial evidence quorum.

### Our refinement

In our editorial system the correct model is not “delete bad frame.”

Instead preserve states such as:

```text
sample exists
semantic_embedding_eligible = false
reason = DARK_FRAME
transition_evidence_eligible = true
```

A dark frame may be useless for semantic content matching but highly informative as a fade-to-black or transition marker.

VDF's separate **empty slot** design in `DenseEmbeddingStore` is particularly good: it keeps the temporal slot even when no embedding is stored, so index-to-time mapping does not collapse.

---

# 11. Dense embedding sidecar — a useful storage pattern

`DenseEmbeddingStore.cs` stores dense visual duplicate embeddings outside the main database.

Each record contains:

```text
file size
mtime
sampling interval
ordered frame slots
```

Important behaviors:

- empty/invalid frame slots are preserved;
- cache corruption is treated as recomputable, not fatal;
- truncated frame data is detected;
- saving uses a temp file followed by replace;
- records can be pruned only against the **whole known database**, avoiding loss when alternating between different libraries or offline drives.

### Use in our project

The principle is strong:

> bulky, recomputable model products can live in representation-specific sidecars while canonical source identity/provenance remains in the main index.

But VDF validates by path + size + mtime. Our adaptation should anchor model products to canonical SHA-256 object identity plus representation-generation identity.

---

# 12. Streaming embeddings with bounded backpressure

`EmbeddingPipeline.cs` separates media decode from AI inference through a bounded queue.

Architecturally:

```text
multiple decode workers
       |
       v
bounded RGB-frame queue
       |
       v
one batching inference worker
       |
       v
embedding sidecar
```

The queue capacity is bounded, so fast decoders cannot allocate unlimited 224×224 RGB frames while waiting for the model.

If inference fails, the pipeline drains/discards safely rather than allowing producers to deadlock indefinitely.

### Why this matters to our future quality-heavy indexer

If we later compute in one archive pass:

- semantic frame embeddings;
- DINO duplicate embeddings;
- quality scores;
- tag/caption candidates;
- motion analysis;

then uncontrolled parallelism can easily trade speed for memory pressure and instability. VDF's producer/consumer/backpressure pattern is a useful template.

---

# 13. Exact-size buffer pooling

`FramePool.cs` exists because 224×224×3 RGB buffers are 150,528 bytes each. VDF's source comments document a real memory failure mode: repeatedly allocating these large objects under dense parallel sampling caused multi-gigabyte process growth; pooling reduced the live requirement dramatically.

### Reuse decision

- If we execute VDF as a sidecar, we get this behavior for free.
- If we create a C# dense-analysis helper, the class is a strong direct-copy candidate (with license preservation).
- If the analysis stays Python/MPS, copy the principle, not necessarily the C# implementation: bounded reusable buffers and bounded in-flight batches.

---

# 14. Audio partial-clip detection

VDF also detects a short video inside a longer source using audio fingerprinting.

Relevant code:

- `VDF.Core/FFTools/ChromaprintEngine.cs`
- partial-match code in `VDF.Core/ScanEngine.cs`
- vendored chroma/fingerprint implementation under `VDF.Core/Chromaprint/`

The engine:

- decodes audio to mono 11,025 Hz PCM;
- streams PCM rather than holding whole audio in RAM;
- produces roughly one aggregated fingerprint block per second;
- compares a short fingerprint against a longer one using a sliding-window Hamming similarity;
- uses SIMD where available and exits bad offsets early;
- rejects silent/all-zero fingerprints because they otherwise match other silent tracks spuriously.

Default relevant settings:

```text
minimum clip/source ratio = 10%
audio partial similarity = 80%
visual confirmation = ON
visual confirmation threshold = 85%
```

## 14.1 Visual confirmation after audio candidate

This is especially thoughtful.

Two unrelated videos may share the same song. VDF therefore can use the audio match only to propose an offset, then sample interior visual points (typically 25%, 50%, 75% on longer clips) at corresponding positions and compare them.

That is a useful general pattern:

> cheap/robust modality proposes → independent modality verifies.

## 14.2 Where audio matching helps our archive

- previously exported Reels containing original source audio;
- short promo clips cut from a longer rehearsal/performance;
- alternate encodes with visual transforms where audio survives;
- locating a derivative even if image match is ambiguous.

## 14.3 Evidence discipline

An audio-only source relationship must remain method-labeled MATCHED evidence. Do not silently upgrade it to visually verified identity.

For muted/re-dubbed exports, VDF's visual partial matcher is the complementary arm.

---

# 15. Full duplicate and partial duplicate are deliberately separate problems

VDF does not use the same candidate rules for every relationship.

For partial matching it treats clips near the source's full duration differently and applies clip/source-ratio gates before expensive matching. This reduces the pair space and prevents “almost same duration” files from being routed through the partial matcher when the ordinary duplicate pass is the correct path.

This suggests our source-family schema should distinguish at least:

```text
same/full-copy relationship
partial/contained relationship
```

A partial child should carry a candidate source offset and duration/coverage information; a whole-file derivative generally should not.

---

# 16. Anti-daisy-chain grouping: essential for source families

Naive grouping has a dangerous failure mode:

```text
A matches B
B matches C
therefore group A+B+C
```

But A may not actually match C.

VDF has explicit protection against this.

Relevant code:

- representative validation in `ScanEngine.ScanForDuplicates`
- `VDF.Core/Utils/DaisyChainSplitter.cs`
- `VDF.Core.Tests/DaisyChainSplitterTests.cs`
- `VDF.Core.Tests/DaisyChainScanTests.cs`

The splitter builds a compact pairwise similarity graph, repeatedly removes members connected to fewer than half of the other remaining members, then re-clusters removed components and validates them again.

It also avoids a naïve `bool[n,n]` memory explosion by storing only the upper triangle as bits.

### Direct relevance

If we create `source_family` groups, we must **not** simply union every pairwise match transitively.

Example:

- A = master performance;
- B = cropped export of A;
- C = visually similar but different performance;
- B can accidentally bridge A and C at a permissive threshold.

Anti-chain validation prevents one weak bridge from contaminating the family.

This component is a strong candidate for direct reuse if source-family grouping is brought inside a C# helper. If VDF CLI produces already-validated groups, we can first consume those groups instead.

---

# 17. Choosing the “best” member of a duplicate family

VDF's `HighlightBestMatches` marks members that are best on individual technical metrics:

- longest duration;
- smallest file size;
- highest FPS;
- highest video bitrate;
- highest audio sample rate;
- highest audio bitrate;
- strongest HDR format rank;
- largest frame dimensions.

`DeletionStrategy.PickHighestQuality` primarily prefers highest bitrate, then frame size, then file size.

Relevant paths:

- `VDF.Core/ScanEngine.cs` — `HighlightBestMatches`
- `VDF.CLI/Actions/DeletionStrategy.cs`
- `VDF.Core/ViewModels/DuplicateItem.cs`

### Useful, but not sufficient for us

VDF's “best” is designed for duplicate-file housekeeping, not editorial selection.

For our source family, preferred source should consider at least:

```text
native/original likelihood
resolution
bitrate
codec/generation loss
HDR/color metadata
orientation
frame integrity
full vs partial duration
visual/aesthetic condition
9:16 cropability for the current task
editor preference
```

Therefore use VDF's technical metrics as **inputs**, not as the final editorial master decision.

A 4K master can be technically superior, while a lower-resolution derivative may already have a perfect vertical crop. We may keep both and choose per edit role.

---

# 18. Moved/renamed file relinking — useful but weaker identity

VDF implements a cheap OpenSubtitles-style fingerprint in:

- `VDF.Core/Utils/OsHashUtils.cs`

The exact fingerprint is:

```text
file size
+
64-bit word sum of first 64 KiB
+
64-bit word sum of last 64 KiB
```

It is used to recognize a likely move/rename and reuse prior expensive analysis.

The relink logic is intentionally fail-closed:

- search only same-size analyzed candidates;
- only candidates whose previous path is now missing can be a “move” source;
- if exactly one missing candidate has the same fingerprint, relink;
- if zero or multiple candidates match, treat as new rather than guessing.

### Our adaptation

This is excellent as a **fast relocation candidate filter**.

But our final content identity should remain full SHA-256.

Potential future workflow:

```text
new path appears
  -> size candidate bucket
  -> cheap OsHash candidate
  -> if unique candidate: full SHA-256 confirmation
  -> update location relation without re-embedding
```

This may save I/O when maintaining a large archive whose files move between folders/drives.

---

# 19. Deleted vs offline is a real distinction

VDF distinguishes:

- file disappeared while its drive is mounted → likely deletion/tombstone;
- file missing because its drive itself is unavailable → offline, not deleted.

This is very relevant if the archive later spans:

- external drives;
- NAS;
- Cloudflare-backed/local mirror arrangements;
- intermittently mounted storage.

Our future source-location model should avoid converting “drive offline” into “source deleted.”

Content identity and location availability should be separate concepts.

---

# 20. Crash quarantine: a major reliability lesson

Long archive indexing has a nastier failure than ordinary process interruption:

> one malformed media file can reproducibly crash a native decoder, causing every restart to die on the same file forever.

VDF handles this through `ScanCrashJournal`.

Relevant paths:

- `VDF.Core/Utils/ScanCrashJournal.cs`
- quarantine application logic in `VDF.Core/ScanEngine.cs`
- tests under `VDF.Core.Tests/Utils/ScanCrashJournalTests.cs` and `CrashQuarantineTests.cs`

Before risky operations it records a small breadcrumb naming the file and phase. On a clean completion it clears the marker. If the entire process dies, the marker survives. The next run can identify and quarantine the suspect file instead of crashing again.

### Very strong fit for our owner workflow

The owner explicitly accepts multi-day indexing. Therefore the system should be able to say:

```text
12,413 files complete
1 file quarantined after decoder crash
continue with 12,414 ...
```

rather than losing the entire batch.

Our current per-source atomic commit protects index consistency. A VDF-style crash-suspect journal would protect **forward progress** against deterministic native-media crashes.

---

# 21. Checkpointing and pause/resume

VDF's source history records a real lesson: a dense AI sweep once saved its sidecar only at the very end, so a crash after hours of processing lost all work. The implementation now checkpoints periodically.

Relevant elements:

- `Settings.DatabaseCheckpointIntervalMinutes = 5`
- `PeriodicCheckpoint`
- dense embedding store checkpointing
- database checkpointing
- explicit background database flush on `Pause()`

### Principle to adopt

For a 400-hour archive, the unit of durable progress should be small enough that shutdown costs minutes, not days.

Potential future project state per source/stage:

```text
PROBED
SHOT_MAP_COMPLETE
SEMANTIC_FRAMES_COMPLETE
DUPLICATE_EMBEDDINGS_COMPLETE
QUALITY_COMPLETE
TAGS_COMPLETE
FINALIZED
```

A restart should not redo already-certified expensive stages unless their representation identity changed.

---

# 22. Database writes: streaming and recoverable

VDF's current database format writes entries one at a time rather than serializing the entire object graph into one huge memory buffer. It writes a temporary database and then replaces the current database.

On load:

- if a temp database exists and is valid, it can be used;
- if the temp file is corrupt/torn, it is discarded and the main database is retried;
- a corrupt main DB is quarantined rather than silently replaced with empty data.

Relevant code:

- `VDF.Core/Utils/DatabaseUtils.cs`

Our current SQLite transactional design should remain, but the broader principle is worth preserving for every future sidecar:

> corrupt recomputable cache may rebuild; corrupt canonical evidence must fail loudly; never silently turn corruption into an empty successful index.

---

# 23. Cache/pipeline migration and healing

VDF contains several examples of an important maintenance principle:

- an old image-hash pipeline is detected and invalidated when its outputs are no longer comparable;
- old wrong-sized gray-frame caches are healed by resampling;
- a historically poisoned audio-fingerprint state gets a bounded one-time repair.

This reinforces our current “representation generation / semantic space ID” architecture.

If we later change:

- model;
- tokenizer/processor;
- crop policy;
- sampling cadence;
- DINO model;
- quality model;
- scene detector;

then we should either create a new representation generation or explicitly migrate/recompute affected products. Silent mixing is unacceptable.

---

# 24. Media-read parallelism and compute parallelism are different knobs

VDF deliberately separates:

- **media read/decode concurrency**, which is constrained by storage;
- **CPU comparison concurrency**, which can use many cores without seeking the disks.

This distinction is easy to miss and directly useful for our future multi-day indexer.

Running eight CPU comparisons in parallel may be excellent. Reading eight unrelated files from one spinning HDD in parallel may be much worse than reading one or two sequentially.

---

# 25. Drive-aware scheduling

`DriveScanPlanner.cs` groups files by actual drive/mount and classifies a drive as fast/slow using:

1. explicit user override;
2. network-share heuristic;
3. OS seek-penalty information where available;
4. seek-latency probe fallback.

It then assigns per-drive concurrency and tracks progress per drive.

### Future value

This is not needed for our next quality experiment, but it is highly relevant to the owner's intended workflow:

> “I can index the archive in daily chunks and I do not need to hammer the machine.”

A future **gentle/background mode** could combine:

- per-drive caps;
- CPU/GPU concurrency caps;
- thermally conservative batching;
- pause/resume;
- scheduled daytime/nighttime profiles.

Do not optimize this before quality evidence requires archive-scale execution.

---

# 26. Native FFmpeg resilience patterns

VDF's FFmpeg layer contains several mature operational lessons.

Relevant file:

- `VDF.Core/FFTools/FfmpegEngine.cs`

Examples:

### 26.1 Native failure circuit breaker

When the native binding repeatedly fails, VDF can stop using it for the rest of the scan and fall back to out-of-process FFmpeg instead of generating thousands of failures.

### 26.2 Log-volume protection

VDF caps full native failure detail after repeated failures so one broken class of files does not create an enormous log.

### 26.3 Actual decoded frame properties beat stale metadata

The code treats the decoded frame's actual pixel format and dimensions as authoritative for conversion rather than assuming container/open-time metadata is always correct. This was added because corrupt or changing streams can contradict their metadata and crash conversion code.

### 26.4 In-process native decode has a larger blast radius

VDF explicitly avoids one native/hardware path known to crash the whole process on some setups and notes that an out-of-process FFmpeg crash is easier to isolate.

### Project conclusion

These are excellent reliability patterns, but **do not replace our current one-pass measured-PTS sampler merely to reuse VDF FFmpeg code**. Our temporal evidence requirements are stricter and already working. Reuse VDF's failure-isolation principles around future archive-scale processing.

---

# 27. Model acquisition/pinning pattern

`AiComponents.cs` pins both runtime and model identity.

Current verified constants:

```text
ONNX Runtime 1.23.2
DINOv2-small int8 ONNX
model SHA-256 3afdc8bc63b50558d6e5770f5b799bb82455c2311183a2de43803f343a29d917
```

It validates presence/version, uses unique temporary download paths, and verifies the model hash.

This is aligned with our project's frozen-model principle.

However:

> No download is currently authorized.

If we later execute VDF AI matching, the owner must explicitly authorize the exact model/runtime acquisition or provide already-local verified components.

---

# 28. VDF result previews and thumbnails

`DuplicateItem` carries thumbnail bytes and timestamps, and VDF's GUI/Web layers support lazy/high-quality result previews.

This is not the core intelligence, but it reinforces a useful editorial UX principle:

> search/match results should be visually inspectable without forcing the editor to manually open each full source file.

For our system, a source-family or semantic candidate card could show:

```text
thumbnail / filmstrip
source family
source quality indicators
semantic score
editorial quality score
match provenance
refined usable range
alternates
```

The earlier Video Hub App filmstrip idea complements this well.

---

# 29. VDF's test corpus gives us a ready-made specification vocabulary

Instead of inventing all expected behaviors, we can reuse VDF's **test ideas** even when the implementation remains separate.

Particularly valuable scenarios include:

### Visual partial/source-family tests

- exact clip cut from longer source → match at correct coarse offset;
- unrelated content → no match;
- only three consistent hits when four required → no match;
- similar frames at scattered offsets → no match;
- dark/duplicate frame slots → do not create false quorum;
- source and clip sampled at different cadences → still align by time;
- silent/muted/re-dubbed clip → visual path can still work.

### Whole-video duplicate tests

- classic passes while AI rejects → keep classic result;
- classic fails while AI strongly matches → AI can add result;
- dark frame guard → AI abstains;
- missing embedding → AI abstains;
- too few valid positions → AI abstains rather than overclaim;
- horizontal flip handling is explicit.

### Persistence/reliability tests

- torn cache/database;
- wrong model/vector length;
- crash during decode;
- stop/cancel must not poison future retries;
- moved file relink ambiguous → do not guess;
- offline drive ≠ deleted file;
- checkpoint during mutation;
- old-cache migration.

### Grouping tests

- A~B and B~C but not A~C → do not let weak bridge create a misleading family;
- very large groups must stay memory-bounded.

These should become part of any future source-family subsystem acceptance plan.

---

# 30. What can be taken nearly as-is vs what needs adaptation

## 30.1 Strong candidates to use substantially as-is through VDF CLI

- classic grayscale/pHash duplicate pass;
- DINOv2 whole-video matching;
- audio partial-clip detection;
- DINO visual partial-clip detection;
- duplicate grouping and anti-daisy-chain handling;
- VDF's internal caches/checkpoints/crash protections;
- JSON result formatter;
- technical duplicate-member metadata.

This is the highest-leverage “do not reinvent” option.

## 30.2 Strong code-level candidates if we later vendor a helper

- `DenseFrameFilter.cs`
- `EmbeddingMath.cs`
- `DenseEmbeddingStore.cs`
- `EmbeddingPipeline.cs`
- `FramePool.cs`
- relevant `ScanEngine_AiPartial.cs` offset-consistency logic
- `DaisyChainSplitter.cs`
- `ScanCrashJournal.cs`
- `PeriodicCheckpoint.cs`
- `DriveScanPlanner.cs`
- `OsHashUtils.cs` as a *hint* layer
- `ChromaprintEngine.cs` and its fingerprint stack if audio lineage is brought in-process
- pHash implementation if classic matching is brought in-process.

## 30.3 Must be adapted before joining our canonical index

- VDF path/size/mtime cache identity → map to our SHA-256 object identity;
- VDF second-level partial offset → store only as candidate MATCHED evidence;
- VDF source group IDs → import into our own stable relation schema;
- VDF “best quality” flags → supplement with our editorial/multidimensional quality model;
- VDF DINO vectors → separate representation space, never mingle with SigLIP vectors;
- VDF dense invalid slots → preserve but enrich with reason/provenance and transition usefulness;
- VDF model/runtime identity → pin in our own generation/third-party manifest.

## 30.4 Do not copy / not useful for current objective

- destructive duplicate-deletion actions;
- assumptions that “best bitrate” automatically means best editorial source;
- VDF GUI as our final editor interface;
- VDF's database as a replacement for our semantic SQLite/vector protocol;
- VDF's coarse sampling as a replacement for our high-quality editorial analysis;
- VDF's coarse partial offsets as edit boundaries.

---

# 31. Proposed source-family layer for our editorial index

A future design could add something conceptually like:

```text
source_objects
  sha256
  duration
  technical metadata
  locations...

source_family_relations
  relation_id
  a_sha256
  b_sha256
  relation_kind
  method
  score
  candidate_offset
  transform_flags
  evidence_class = MATCHED
  tool = videoduplicatefinder
  tool_commit = 657605...
  model_identity
  threshold_config
  created_at

source_families
  family_id
  family confidence/state

family_member_preferences
  sha256
  technical preference components
  editorial preference components
  selected-for-current-task reason
```

A family should be a relationship graph, not a magical statement that every member is byte-identical.

---

# 32. Practical example: what changes for a real Reels request

Suppose the archive contains:

```text
A_master_4k.mov
A_old_export_1080.mp4
A_vertical_crop.mp4
A_20sec_instagram.mp4
B_other_performance.mp4
```

Without source-family intelligence, semantic search may return four versions of A in its top results and crowd out B.

With VDF-derived relationships:

```text
Family A
  A_master_4k.mov          full visual relationship
  A_old_export_1080.mp4    transformed/re-encoded relationship
  A_vertical_crop.mp4      DINO visual relationship
  A_20sec_instagram.mp4    partial relationship @ coarse source offset

Family B
  B_other_performance.mp4
```

Then the Reels planner can:

1. retrieve candidate **moments** semantically;
2. collapse repeated derivatives into source families;
3. choose the best source version for each desired moment;
4. retain derivative alternatives where a vertical crop is editorially useful;
5. avoid building a 30-second Reel from the same underlying performance five times merely because it exists under five filenames;
6. refine selected source regions using measured PTS/timebase before edit-plan construction.

This is a material quality improvement, not merely storage cleanup.

---

# 33. Practical example: learning from old finished Reels

A potentially powerful later use is to index previously published/finished short edits as **derivatives**, not just ordinary archive videos.

If VDF can map a 25-second old Reel back to its longer masters, we can recover:

```text
finished reel slot 1 -> master X ~time A
finished reel slot 2 -> master Y ~time B
...
```

After deterministic refinement, this could become training/feedback evidence for:

- what the human editor historically selected;
- preferred shot lengths;
- preferred source types;
- frequently reused archive moments;
- preferred transitions/styles.

This is only a future research opportunity. Do not automatically treat old published edits as ground-truth “best” examples.

---

# 34. VDF is not the quality-scoring model

VDF can identify duplicates and technical preferred members, but it does **not** solve the owner's broader requested ranking:

> “Same movement exists in two performances; which one is aesthetically and editorially better for this Reel?”

That still requires our planned multi-axis editorial scoring, likely including:

- semantic relevance to current brief;
- technical quality;
- aesthetic/composition quality;
- action completeness;
- transition safety;
- subject visibility;
- vertical cropability;
- motion energy;
- novelty/diversity;
- editor feedback.

VDF reduces duplicated candidates and helps choose among derivative versions of the **same underlying content**. It is complementary to quality scoring, not a substitute.

---

# 35. One important architectural refinement: two kinds of “similarity”

The brainstorm must explicitly distinguish:

## A. Content identity / lineage similarity

> “Are these the same underlying shot/performance or one derived from the other?”

Tools:

- pHash/grayscale;
- DINO visual matching;
- audio fingerprint;
- temporal offset consistency.

## B. Editorial semantic similarity

> “Do these different moments satisfy the same creative brief?”

Tools:

- SigLIP text-image retrieval;
- future short-video/action representation;
- tags/captions;
- editorial scores.

A beautiful different performance should be an **editorial alternative**, not a duplicate. A re-encoded copy should be a **source-family member**, not creative diversity.

This distinction is central to getting good Reel variants.

---

# 36. Why direct VDF reuse is currently reasonable, and the license boundary

VDF states that it is AGPLv3. Its optional DINOv2-small model and ONNX Runtime have their own licenses (documented by VDF as Apache-2.0 and MIT respectively).

The owner has stated that current use is for their own workflow, not productization, and direct reuse is acceptable.

Operationally, that makes a pinned VDF tool/sidecar attractive.

However, **directly copying AGPL code into this repository is not license-neutral**. If code is vendored or modified, preserve upstream copyright/license notices and record the exact upstream commit. Distribution or network-service use can create additional AGPL obligations. This document is an engineering note, not legal advice.

A technically and provenance-clean path is:

1. first evaluate VDF as a separate pinned local tool;
2. import its results into our own schema;
3. only vendor selected code if sidecar boundaries become a real limitation;
4. if productization ever becomes real, do a deliberate licensing review then rather than rewriting historical provenance.

---

# 37. Candidate future experiment — NOT AUTHORIZED YET

A small, safe experiment could eventually answer whether VDF materially improves our editorial archive workflow before any large integration.

Potential synthetic/bounded design:

1. create or use non-protected test videos representing:
   - exact re-encode;
   - horizontal mirror;
   - crop/zoom;
   - color grade;
   - silent copy;
   - re-dubbed copy;
   - 20-second partial clip from a longer source;
   - different but visually similar ballet performance;
2. run VDF classic + AI + partial methods;
3. inspect whether correct source families form without merging distinct performances;
4. import JSON into a prototype relation schema;
5. verify that semantic search diversity improves after family collapse;
6. preserve coarse offsets as MATCHED only;
7. compare candidate master selection against human judgment.

This experiment would require separate authorization for any VDF/model/runtime acquisition or execution.

---

# 38. Six-cycle refinement of the VDF integration idea

## Cycle 1 — “Can VDF replace our index?”

No. It solves lineage/duplicate relationships, not natural-language editorial retrieval.

**Refinement:** keep VDF as a separate source-family arm.

## Cycle 2 — “Should we port its algorithms into Python immediately?”

Probably not. The CLI already exposes results and includes mature persistence/recovery behavior.

**Refinement:** test VDF as a pinned local sidecar first.

## Cycle 3 — “Can VDF's group ID become our source family?”

Not blindly. Imported groups need provenance and our object identities; weak transitive relationships must remain inspectable.

**Refinement:** relation graph + family grouping, with VDF method/score/config preserved.

## Cycle 4 — “Can VDF's offset tell Premiere where to cut?”

No. It is coarse matching evidence.

**Refinement:** use it to narrow the source region, then deterministic PTS refinement supplies edit timing.

## Cycle 5 — “Can the technically best duplicate automatically be the source used for a Reel?”

Not always.

**Refinement:** technical source preference plus query-specific editorial/crop suitability.

## Cycle 6 — “Does direct code reuse now make sense?”

Yes, because the owner prioritizes a working local system and does not currently prioritize productization. But the highest-leverage reuse is initially **tool-level reuse**, not copying every C# class into the Python codebase.

**Refinement:** preserve AGPL provenance, pin exact upstream commit, isolate representation identity, and vendor only where evidence justifies tighter coupling.

---

# 39. Current recommended architecture after this deep review

```text
                         IMMUTABLE SOURCE ARCHIVE
                                  |
                 +----------------+----------------+
                 |                                 |
                 v                                 v
      EDITORIAL SEMANTIC ARM              SOURCE-LINEAGE ARM
      (existing/future project)              (VDF candidate)
                 |                                 |
      - shot/scene map                    - classic duplicate
      - dense semantic frames             - pHash quorum
      - short motion windows               - DINO duplicate
      - SigLIP embeddings                  - audio partial
      - tags/captions                      - DINO visual partial
      - quality/editability                - anti-daisy-chain
                 |                                 |
                 +---------------+-----------------+
                                 |
                                 v
                       EDITORIAL CANDIDATE GRAPH
                                 |
                    collapse same source-family
                    preserve distinct performances
                    choose best source/version
                    preserve alternates
                                 |
                                 v
                      LOCAL TEMPORAL REFINEMENT
                        source-native PTS/timebase
                                 |
                                 v
                       EDIT PLAN / NLE PACKAGE
```

This preserves each tool's strengths without confusing duplicate identity with semantic relevance.

---

# 40. Concrete “take / adapt / leave” decision table

| VDF capability | Current view | Why |
|---|---|---|
| VDF CLI as local analyzer | **Strong take candidate** | Maximum reuse, JSON output, mature behavior |
| Classic grayscale duplicate matching | **Take via VDF** | Cheap transparent evidence |
| pHash + sample quorum | **Take via VDF** | Guards against single-frame accidents |
| DINO whole-video matching | **Take via VDF** | Finds transformed derivatives |
| Audio partial matching | **Take via VDF** | Strong containment/offset signal when audio survives |
| DINO visual partial matching | **Take via VDF** | Works when audio is absent/replaced |
| Anti-daisy-chain grouping | **Take / preserve** | Critical to clean source families |
| DINO int8 sidecars | **Take for lineage space** | Compact; already integrated/tested |
| Dense invalid-slot semantics | **Take + enrich** | Preserve temporal grid while excluding unsafe embeddings |
| Checkpoint/pause/resume patterns | **Take concept / potentially code** | Multi-day indexing reliability |
| Crash journal/quarantine | **High-value adaptation** | Prevent one poison file killing every restart |
| Drive-aware concurrency | **Later adaptation** | Useful at scale, not quality frontier yet |
| OsHash | **Hint only** | Fast but weaker than canonical SHA-256 |
| VDF “best quality” flags | **Use as features** | Technical, not sufficient editorial quality |
| VDF DB as canonical project DB | **Leave** | Our SQLite/vector authority is better suited |
| VDF DINO as semantic text search | **Leave** | Wrong representation/task |
| VDF coarse sampling as editorial sampling | **Leave** | Duplicate detection cadence is intentionally coarse |
| VDF partial offset as edit boundary | **Never** | Violates temporal evidence discipline |
| Automatic deletion actions | **Never for archive pipeline** | Source media must remain immutable |

---

# 41. Important upstream code map

For later implementation planning, these are the first files to reopen at the exact analyzed commit.

## AI / visual lineage

- `VDF.Core/AI/AiComponents.cs`
- `VDF.Core/AI/OnnxEmbedder.cs`
- `VDF.Core/AI/EmbeddingMath.cs`
- `VDF.Core/AI/EmbeddingPipeline.cs`
- `VDF.Core/AI/FramePool.cs`
- `VDF.Core/AI/UnionEmbeddingStore.cs`
- `VDF.Core/AI/DenseEmbeddingStore.cs`
- `VDF.Core/AI/DenseFrameFilter.cs`
- `VDF.Core/ScanEngine_AiPartial.cs`

## Classic / audio lineage

- `VDF.Core/ScanEngine.cs`
- `VDF.Core/pHash/PerceptualHash.cs`
- `VDF.Core/FFTools/ChromaprintEngine.cs`
- `VDF.Core/Chromaprint/`

## Reliability / scale

- `VDF.Core/Utils/DatabaseUtils.cs`
- `VDF.Core/Utils/PeriodicCheckpoint.cs`
- `VDF.Core/Utils/ScanCrashJournal.cs`
- `VDF.Core/Utils/DriveScanPlanner.cs`
- `VDF.Core/Utils/OsHashUtils.cs`
- `VDF.Core/FFTools/FfmpegEngine.cs`

## Group/result model

- `VDF.Core/DuplicateFlags.cs`
- `VDF.Core/ViewModels/DuplicateItem.cs`
- `VDF.Core/Utils/DaisyChainSplitter.cs`
- `VDF.CLI/Output/ResultFormatter.cs`
- `VDF.CLI/Actions/DeletionStrategy.cs`

## High-value tests

- `VDF.Core.Tests/AI/AiPartialMatcherTests.cs`
- `VDF.Core.Tests/AI/AiUnionMatchingTests.cs`
- `VDF.Core.Tests/AI/DenseEmbeddingStoreTests.cs`
- `VDF.Core.Tests/PHashQuorumTests.cs`
- `VDF.Core.Tests/DaisyChainSplitterTests.cs`
- `VDF.Core.Tests/DaisyChainScanTests.cs`
- `VDF.Core.Tests/CrashQuarantineTests.cs`
- `VDF.Core.Tests/Utils/ScanCrashJournalTests.cs`
- `VDF.Core.Tests/Utils/OsHashUtilsTests.cs`
- `VDF.Core.Tests/ModifiedDetectionTests.cs`
- `VDF.Core.Tests/TombstoneRelinkInteractionTests.cs`
- `VDF.Core.Tests/DriveScanPlannerTests.cs`
- `VDF.IntegrationTests/FFTools/AiFrameExtractionTests.cs`
- `VDF.IntegrationTests/Comparison/DeterministicSimilarityTests.cs`

## Benchmarks

- `VDF.Benchmarks/`
- especially compare-phase, decoder reuse, frame extraction and pHash microbenchmarks.

---

# 42. New ideas generated by the deep VDF review

These are brainstorm candidates, not requirements.

## 42.1 Source-family-aware semantic diversity

When semantic search returns many candidates from the same source family, reserve only the best representative in the primary result set and push siblings into an “alternate source version” drawer. This gives creative diversity without losing alternate encodes/crops.

## 42.2 Derivative graph rather than flat duplicate group

Store direction where supported:

```text
master-ish source
   -> full transformed derivative
   -> partial derivative @ candidate offset
```

Do not infer a true historical parent unless evidence supports it; label it `contains/derived-content-match`, not “was definitely exported from.”

## 42.3 Preferred source can be task-specific

Maintain both:

- `technical_master_candidate`
- `task_preferred_variant`

For a Reels job, a native vertical derivative might be preferable even if a 4K horizontal master exists.

## 42.4 Reuse finished edits as feedback evidence

Once partial relations are reliable, old published edits could become weak supervision for human editorial preference, while never becoming unquestionable ground truth.

## 42.5 Poison-media registry

A crash-quarantined source should stay discoverable in the catalog with state such as:

```text
INDEXING_BLOCKED_DECODER_CRASH
```

rather than silently disappearing. It can later be remediated with a safer decoder/process path.

## 42.6 Representation-specific invalidity

A source can be valid for one representation and invalid for another:

```text
semantic frame: valid
DINO duplicate frame: invalid-dark
transition detector: useful
quality assessor: valid
```

Do not use one global `bad_frame` boolean.

---

# 43. What remains unknown / must be measured later

Even after this source review, the following are **NOT OBSERVED** for our archive:

- VDF DINO precision/recall on ballet/dance footage;
- rate of false source-family merges between visually similar performances;
- coverage of heavily edited social exports;
- runtime on the owner's Apple Silicon machine and actual 400-hour archive;
- storage size of VDF dense sidecars on the real archive;
- value of audio fingerprinting when music is frequently replaced;
- correct VDF thresholds for this archive;
- whether the VDF CLI alone exposes every provenance detail we eventually want;
- whether direct sidecar invocation is sufficient or code-level integration is later justified;
- interaction with future Cloudflare/local synchronization;
- licensing implications of any future distribution/productization.

These should remain open instead of being guessed.

---

# 44. Current disposition

**VERIFIED:** VDF contains mature, directly relevant source-lineage/duplicate/partial-clip algorithms and long-running-library reliability mechanisms at upstream commit `657605427548d37f4b49402cd57b152588671c0a`.

**FAVORED BRAINSTORM DIRECTION:** treat VDF as a separate local source-family analyzer feeding relationship evidence into the Editorial Video Index; first prefer tool-level reuse via pinned CLI/JSON rather than immediate reimplementation.

**PRESERVE:** our SHA-256 source identity, semantic SigLIP space, SQLite/vector commit authority, source-native PTS/timebase discipline, immutable media policy, and evidence classes.

**PENDING:** benchmark/experiment design and owner approval.

**NOT AUTHORIZED:** installing/downloading VDF dependencies, downloading DINO/ONNX components, executing VDF on real media, vendoring AGPL code, modifying the implementation, archive-wide indexing, cloud/network egress, Gate promotion, or production use.

This analysis intentionally records both attractive reuse opportunities and the reasons several VDF mechanisms must remain bounded to source-family/lineage duties rather than silently replacing the existing editorial retrieval architecture.
