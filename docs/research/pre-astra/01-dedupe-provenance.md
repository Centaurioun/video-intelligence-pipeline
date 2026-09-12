# Pre-Astra Memo — Dedupe and Provenance Boundary

**Phase 0.5 / Stream A / issue #2 context**

**Capture date:** 2026-09-12

**Analyzed source:** `external/videoduplicatefinder`

**Pinned revision:** `657605427548d37f4b49402cd57b152588671c0a` (detached sparse checkout)

**Recorded origin:** `https://github.com/Centaurioun/videoduplicatefinder.git`
**Reference-pack first:** `reference-pack/videoduplicatefinder/NOTES.md`, `reference-pack/manifest.yaml`, and `reference-pack/selection-manifest.json` were read before targeted source inspection.

This memo is architecture evidence, not an implementation approval. No VDF command, media scan, delete action, model download, or media mutation was run for this memo.

## 1. Scope, identity, and evidence boundary

### OBSERVED EVIDENCE

- **VERIFIED / MATCHED:** The local checkout is at the pinned SHA above, with a detached `HEAD`; the selected source paths and the exact SHA are recorded in `reference-pack/manifest.yaml` and `reference-pack/videoduplicatefinder/NOTES.md`.
- **VERIFIED / source text:** The checked source declares AGPLv3 in the headers of `VDF.CLI/Program.cs`, `VDF.CLI/Commands/ScanAndCompareCommand.cs`, `VDF.Core/ScanEngine.cs`, and other inspected files. The Phase-0 copy boundary therefore keeps raw VDF source in ignored `external/` and uses the map-only `reference-pack/selection-manifest.json` entry (`copy_source: false`).
- **VERIFIED / source text:** The repository’s own policy says the v1.0 report is preserved evidence, VDF is not to be merged into `src/`, and source media must not be automatically deleted (`AGENTS.md`, `video-intelligence-pipeline-prompt.md`, and `docs/decisions/ADR-0001-reference-pack-copy-boundary.md`).
- **NOT_OBSERVED:** No real archive, test fixture, VDF binary, FFmpeg installation, macOS run, AI component download, or CLI result was exercised here. Consequently no accuracy, latency, resource, or deployment claim is measured.

### REASONED INFERENCE

- The appropriate Phase-0 question is the boundary contract—what VDF can contribute to archive identity and candidate relations—not whether VDF alone can produce an approved canonical archive.
- The AGPL source and the absence of a committed source snapshot make a separately pinned CLI/tool boundary materially safer for this research workspace than embedding or copying VDF code. This is an engineering/licensing-risk inference, not legal advice.

### UNVERIFIED ASSUMPTION

- A future VDF release or packaged binary may differ from the inspected source at this SHA; the memo must not be read as a current-release or runtime certification.
- Whether the intended deployment can legally and operationally distribute or invoke a VDF CLI remains unresolved and requires a source-specific licensing/deployment review.

### RECOMMENDATION FOR ASTRA

- Treat the pinned SHA and exact source paths as the only VDF evidence for the audit. Keep VDF outside `src/`; decide later whether the approved integration is `WRAP`, `BENCHMARK`, or `IGNORE` after a fixture-based and licensing review.
- Require all future VDF observations to carry a run identifier, source revision/binary digest, command/settings digest, capture date, and explicit evidence state (`VERIFIED`, `PARTIALLY_VERIFIED`, `NOT_OBSERVED`, or `FAILED`).

## 2. VDF capabilities and match semantics

### OBSERVED EVIDENCE

- **VERIFIED / source text:** `external/videoduplicatefinder/README.md` documents classic visual similarity matching across resolution/frame-rate changes and watermarks, optional pHash, audio-fingerprint partial-clip detection, and optional local DINOv2/ONNX AI matching for crop, mirror, zoom, letterbox, color-grade, heavily edited, and visual-partial cases.
- **VERIFIED / MATCHED:** The classic verdict in `VDF.Core/ScanEngine.cs:1499-1571` combines grayscale sample comparison or pHash (and optionally both), with duration and folder gates in `:1822-1850`; the pHash path requires a configurable quorum of sampled positions (`:1583-1617`).
- **VERIFIED / MATCHED:** The AI full-file pass is an additional union pass, not a replacement: `VDF.Core/ScanEngine.cs:1505-1528` accepts a pair when mean sampled embedding similarity reaches `Settings.AiPercent`, marks an AI-only result with `DuplicateFlags.AiMatched`, and does not produce a temporal offset.
- **VERIFIED / MATCHED:** Match records expose path, similarity, media metadata, flags, and `PartialClipOffset` through `VDF.Core/ViewModels/DuplicateItem.cs:31-95, 97-180`; flags distinguish `Flipped`, `PartialClip`, `AiMatched`, `GrayscaleMatched`, and `PHashMatched` in `VDF.Core/DuplicateFlags.cs:17-29`.
- **VERIFIED / MEASURED:** FFprobe metadata is requested in `VDF.Core/FFTools/FFProbeEngine.cs:35-52`; the parser retains duration, dimensions, codec, channels, bitrate, pixel format, frame rate, and HDR-related fields in `VDF.Core/FFTools/FFProbeJsonReader.cs:144-217`.

### REASONED INFERENCE

- VDF is a useful **same-or-derived-footage detector** with multiple evidence modes, not a semantic event index. A VDF match can establish a relationship candidate without establishing what occurs in the footage.
- “Duplicate” is an algorithmic classification, not proof of byte identity or editorial interchangeability. The classic and AI passes can produce near/transformed matches with different quality, duration, crop, audio, or temporal coverage.
- A full-file transformed-copy result is pair/group evidence only. Because the full-file AI pass aligns fixed sampled positions and emits no offset field, it cannot by itself map a short candidate to a source range.

### UNVERIFIED ASSUMPTION

- The README’s advertised behavior and thresholds may not generalize to this archive’s codecs, VFR sources, crop styles, watermarks, or camera motion; no benchmark set was run.
- A high similarity score is not assumed to be calibrated probability or a universal confidence value. Its meaning depends on mode, settings, sampled positions, and source media.

### RECOMMENDATION FOR ASTRA

- Model VDF output as typed **relationship evidence**: `match_mode`, `flags`, `similarity`, `left_asset`, `right_asset`, and optional offset evidence. Keep semantic retrieval and editorial analysis as separate downstream stages.
- Preserve the exact mode/settings that produced each relation. Do not collapse classic, AI, audio-partial, and visual-partial evidence into one undifferentiated “duplicate” boolean.

## 3. Approximate evidence versus deterministic media facts

### OBSERVED EVIDENCE

- **VERIFIED / MATCHED:** Classic comparison is sampled: `VDF.Core/ScanEngine.cs:1583-1617` compares sampled pHash positions; the grayscale path compares the sampled gray frames at `:1620-1634`. A pair can pass or fail based on a sample quorum and threshold rather than every frame.
- **VERIFIED / MATCHED:** The audio partial path uses one 32-bit fingerprint value per roughly one-second audio block. `VDF.Core/FileEntry.cs:77-82` documents the aggregate fingerprint; `VDF.Core/Chromaprint/Pipeline/FingerprintCalculator.cs:20-71` shows per-frame chroma comparisons and majority aggregation.
- **VERIFIED / MATCHED:** The audio partial offset is an integer block/second result from `SlidingWindowCompare` (`VDF.Core/ScanEngine.cs:2341-2375`) and is stored as `TimeSpan.FromSeconds(offsetSec)` (`:2169-2174`). CSV output explicitly serializes it with `F0` seconds (`VDF.CLI/Output/ResultFormatter.cs:45-70`).
- **VERIFIED / MATCHED:** The AI visual-partial path samples at a duration-dependent 5–15 second interval, caps each file at 400 frames, requires at least four consistent hits within a ±30-second offset tolerance, takes a median, and rounds the result to an integer second (`VDF.Core/ScanEngine_AiPartial.cs:25-38, 274-327`).
- **VERIFIED / MEASURED:** VDF’s stored/output model includes duration and FPS but not a resolved frame PTS, stream time base, source start time, or the actual decoded frame timestamp (`VDF.Core/ViewModels/DuplicateItem.cs:121-180`; `VDF.Core/FFTools/FFProbeJsonReader.cs:144-217`).
- **VERIFIED / source text:** Native sampling does use the stream time base internally: `VDF.Core/FFTools/FFmpegNative/VideoStreamDecoder.cs:152-174` converts a requested `TimeSpan` to a target PTS, seeks, then decodes until frame PTS reaches the target (`:247-253`). This internal PTS is not exported into the duplicate result.
- **VERIFIED / source text:** Process-mode frame sampling places `-ss` before `-i` and explicitly calls this acceptable for sampling but potentially less accurate (`VDF.Core/FFTools/FfmpegEngine.cs:651-669`).

### REASONED INFERENCE

- VDF’s partial offset is **MATCHED approximate evidence**, with practical precision bounded by audio blocks, AI sampling interval, jitter tolerance, median/rounding, and decoder seek behavior. It must not be represented as a frame-accurate edit point.
- VDF’s duration/FPS/codec fields are **MEASURED metadata** from FFprobe, but they are not a substitute for a source-specific PTS/timebase record—especially for VFR, non-zero start-time, or timestamp-discontinuous media.
- The safest handoff preserves two layers: an approximate VDF candidate range and a later deterministic range produced by a separate refinement step. The latter should only be labeled frame/PTS-accurate when it has actually been computed and validated.

### UNVERIFIED ASSUMPTION

- The precision and bias of VDF’s integer-second offset on the target archive are NOT_OBSERVED; do not copy the v1.0 report’s acceptance tolerance into a contract before benchmark evidence exists.
- Whether VDF’s native decoder and process fallback resolve the same frame on every VFR/timebase/codec family is NOT_OBSERVED.

### RECOMMENDATION FOR ASTRA

- Make precision explicit in the future schema, for example: `candidate_start_sec`, `candidate_end_sec`, `candidate_precision: rounded_second`, `candidate_evidence_class: MATCHED`, then optional `refined_start_pts`, `refined_end_pts`, `time_base`, and `refinement_precision`.
- Never overwrite the VDF candidate with a refined value. Keep both values, the method/tool versions, the source revision, and any failed/ambiguous refinement reason.

## 4. Duplicate groups, transformed copies, partial clips, and offsets

### OBSERVED EVIDENCE

- **VERIFIED / MATCHED:** Classic groups are assembled with a fresh `Guid.NewGuid()` in `VDF.Core/ScanEngine.cs:1729-1789`; groups may be merged only after representative comparison, and three-or-more-member groups receive a later daisy-chain validation/split (`:2435-2542`).
- **VERIFIED / MATCHED:** The output formatter groups by `GroupId`; JSON emits group objects with `GroupId` and ordered `Items`, while CSV emits one row per item (`VDF.CLI/Output/ResultFormatter.cs:34-72`).
- **VERIFIED / MATCHED:** Audio partial detection runs after ordinary duplicate comparison and excludes paths already present in earlier groups (`VDF.Core/ScanEngine.cs:2031-2045, 2093-2097`). It requires a shorter clip between the configured minimum ratio and 95% of the longer source, then applies the audio threshold and optional visual gate (`:2100-2142`).
- **VERIFIED / MATCHED:** The audio visual gate samples only 1–3 clip/source frame pairs around the offset (`VDF.Core/ScanEngine.cs:2235-2313`). If no usable frames are sampled, the code allows the audio match to decide; quarantined decode-error pairs are also retained (`:2207-2215`).
- **VERIFIED / MATCHED:** AI visual-partial detection is audio-independent and works from dense sampled embeddings, but it skips videos already grouped by earlier passes (`VDF.Core/ScanEngine_AiPartial.cs:41-60`). It emits `PartialClip | AiMatched` and an integer-second offset (`:226-250`).
- **VERIFIED / MATCHED:** Overlapping partial matches are assigned in source/clip index order; because the input is duration-descending, the first assignment binds a clip to the longest matching source and later candidates are dropped (`VDF.Core/ScanEngine.cs:2315-2338`).
- **VERIFIED / MATCHED:** `DuplicateItem` contains quality indicators such as best bitrate/frame size/duration, but those are presentation/selection fields, not a canonical-source identity (`VDF.Core/ViewModels/DuplicateItem.cs:118-170`; group highlighting at `VDF.Core/ScanEngine.cs:2986-3035`).

### REASONED INFERENCE

- A VDF `GroupId` is run-scoped clustering output, not a durable archive identity: it is randomly generated, may be merged or regenerated after daisy-chain splitting, and is not derived from paths or content.
- The “already grouped” rule means a single VDF run can intentionally omit some partial relations once an item has been captured by an earlier full-duplicate group. The result is useful for review but is not a complete duplicate graph.
- The longest-source-first partial assignment is deterministic for the observed run ordering, but it is a policy choice, not proof that the longest file is the original or canonical master.
- Transformed copies, re-encodes, crops, and short clips should be represented as directed provenance relations (source/derived), not flattened into an unordered equivalence class. A crop or edited export can be related to an original while still being a valid deliverable in its own right.

### UNVERIFIED ASSUMPTION

- No real result was generated, so the exact JSON serialization of `TimeSpan`, group ordering across runs, and behavior on multiple overlapping source candidates remain NOT_OBSERVED.
- The archive may contain several legitimate camera takes with high visual/audio similarity. VDF thresholds alone are not assumed to distinguish a duplicate export from a separate take.

### RECOMMENDATION FOR ASTRA

- Use a project-owned canonical graph, not VDF `GroupId`: stable `asset_id`, `content_hash`/strong identity, `source_asset_id`, `derived_asset_id`, `relation_type` (`byte_identical`, `near_duplicate`, `transformed_copy`, `partial_clip`, `unknown`), `match_mode`, score, flags, candidate offset, precision, and review status.
- Preserve every source and derived file. Canonicalization should attach variants to a selected source under a reversible policy; it must not delete or move media automatically. “Best quality” may be a review hint, never an implicit master decision.
- If a complete relation graph is required, run/compose bounded passes intentionally and record exclusions (already-grouped, no-audio, decode failure, below ratio) rather than treating absent edges as evidence of non-duplication.

## 5. Canonical-source and asset identity strategy

### OBSERVED EVIDENCE

- **VERIFIED / source text:** VDF’s `FileEntry` identity is path-based (`VDF.Core/FileEntry.cs:50-60, 179-187`), while cached file state carries path, dates, size, media metadata, sampled gray/pHash data, audio fingerprint, and an `OsHash` (`:61-90`).
- **VERIFIED / source text:** `OsHashUtils` at `VDF.Core/Utils/OsHashUtils.cs:20-52` is an OpenSubtitles-style fingerprint composed of file size plus a 64 KiB head/tail checksum; it is used for move/rename relinking in `VDF.Core/ScanEngine.cs:686-810`.
- **VERIFIED / source text:** A moved file is relinked only when size and `OsHash` match and the old path is missing; ambiguous candidates are treated as new (`ScanEngine.cs:768-810`). Same-size timestamp changes are similarly retained only when the content fingerprint matches (`:741-766`).
- **VERIFIED / source text:** VDF’s main database is `ScannedFiles.db`, with atomic temp-save replacement; AI embeddings are separate `UnionEmbeddings.db`/`DenseEmbeddings.db` sidecars keyed by path and validated by size/mtime (`VDF.Core/Utils/DatabaseUtils.cs:47-57, 223-249`; `VDF.Core/AI/UnionEmbeddingStore.cs:23-85, 127-169`; `VDF.Core/AI/DenseEmbeddingStore.cs:23-49, 103-159`).
- **VERIFIED / source text:** None of these VDF identity/cache fields is a project-owned canonical ID or a full archive provenance record. The sidecar keys are absolute paths and the group IDs are generated during matching.

### REASONED INFERENCE

- `OsHash` is useful as a move/rename optimization but is not adequate as the project’s durable content identity: it is a partial checksum, not a full cryptographic digest, and it is not designed to identify transformed or partial copies.
- A canonical archive layer should own stable IDs independent of path, VDF database location, or VDF cache version. Paths should be locations attached to an asset revision, not the asset’s identity.
- A canonical source is a governance decision over provenance and intended use, not simply the largest/highest-bitrate member of a similarity group.

### UNVERIFIED ASSUMPTION

- The project’s final hash algorithm, duplicate retention policy, and rules for selecting a source/master are not approved. The v1.0 report’s canonical mapping is a hypothesis, not a settled contract.
- Whether partial checksums are sufficient as a cheap prefilter for the project’s archive scale is NOT_OBSERVED.

### RECOMMENDATION FOR ASTRA

- Require a project-owned identity layer: at minimum a full-content digest for byte identity, a revision/ingest record, normalized source location(s), file size/mtime for change detection, and a separate relation table for VDF evidence. Keep a content hash distinct from a path and from a VDF cache key.
- Persist the VDF run/configuration digest and result-schema version with every imported relation. Treat VDF caches as disposable accelerators; never make canonical lineage depend on `ScannedFiles.db`, `UnionEmbeddings.db`, or `DenseEmbeddings.db`.
- Canonical-source selection should be explicit, reviewable, and reversible. Preserve `source_role`/`canonical_status` and a reason rather than deleting alternatives.

## 6. FFmpeg/PTS handoff contract

### OBSERVED EVIDENCE

- **VERIFIED / MEASURED:** VDF invokes ffprobe as a subprocess with JSON, `-show_format`, `-show_streams`, and `-sexagesimal` (`VDF.Core/FFTools/FFProbeEngine.cs:35-52`), but its parser stores no `time_base`, `start_time`, frame-level PTS, or packet/frame timestamp arrays (`FFProbeJsonReader.cs:144-217`).
- **VERIFIED / MATCHED:** VDF’s native path uses stream `time_base` and frame `pts` to satisfy a requested sample position (`VDF.Core/FFTools/FFmpegNative/VideoStreamDecoder.cs:152-174, 247-273`), then returns a decoded frame to the comparison pipeline; the resolved PTS is not included in `DuplicateItem` or CLI output.
- **VERIFIED / MATCHED:** Process-mode sampling uses an input `-ss` before `-i`; the source explicitly calls this faster and potentially less accurate, acceptable for frame sampling (`VDF.Core/FFTools/FfmpegEngine.cs:651-669`).
- **VERIFIED / MATCHED:** Both partial modes store only integer-second offsets in `DuplicateItem.PartialClipOffset`; the CSV formatter rounds/prints whole seconds (`VDF.Core/ScanEngine.cs:2169-2174, 2341-2375`; `VDF.CLI/Output/ResultFormatter.cs:50, 68`).

### REASONED INFERENCE

- VDF is suitable for proposing a source/clip correspondence and a coarse search window. It is not suitable as the final cut-list authority for VFR, variable time bases, non-zero start times, discontinuities, or frame-sensitive edits.
- The handoff must be one-way and lossless: VDF contributes an approximate candidate; deterministic FFprobe/FFmpeg (or an equivalent approved media tool) validates/refines it against the actual source revision. Semantic timestamps and deterministic edit evidence remain separate fields.
- A later frame refinement should compare the clip against the candidate source window and report an actual source PTS/timebase or a typed failure/ambiguity state. It should not silently promote a rounded second to `frame_accurate`.

### UNVERIFIED ASSUMPTION

- The exact FFmpeg version, demuxer behavior, frame selection, and PTS normalization strategy for the target media are NOT_OBSERVED.
- No evidence currently proves that a VDF integer offset is biased high/low or that a fixed ±N-second refinement window is sufficient for this archive.

### RECOMMENDATION FOR ASTRA

- Define the handoff as two records, for example:

  ```text
  vdf_candidate: source_asset_id, clip_asset_id, start_sec, end_sec,
                 precision=rounded_second, evidence_class=MATCHED,
                 match_mode, score, flags
  deterministic_refinement: source_revision_id, stream_index, start_pts,
                             end_pts, time_base, start_time, method,
                             ffmpeg_version, evidence_class=MEASURED,
                             status=verified|ambiguous|failed
  ```

- Re-probe the canonical source and derived clip before refinement, retain stream/time-base/start-time metadata, and use PTS/timebase-aware decode/refinement. Do not calculate a final frame by multiplying seconds by nominal FPS.
- Gate any OTIO/Premiere/FFmpeg cut on `deterministic_refinement.status=verified`; otherwise expose the candidate as a review window and keep the source unmodified.

## 7. External CLI boundary and operational controls

### OBSERVED EVIDENCE

- **VERIFIED / source text:** `VDF.CLI/Program.cs:17-26` exposes `scan-and-compare`, separate `scan`, `compare`, `mark`, and `database` commands. `ScanAndCompareCommand.cs:23-80` accepts include paths, matching settings, output format/path, and optional deletion actions.
- **VERIFIED / source text:** The CLI supports repeatable `--include`/`--exclude`, custom `--db`, thresholds, pHash/combined matching, partial audio/AI passes, `--settings`, and `text|json|csv` output (`VDF.CLI/Commands/SharedOptions.cs:51-190`).
- **VERIFIED / source text:** `ScanRunner` bridges the scan and compare phases and can download ONNX Runtime/model components when AI options are enabled (`VDF.CLI/Commands/ScanRunner.cs:24-52`). The source says this is approximately 100 MB and writes to VDF’s AI folder; no such download was performed here.
- **VERIFIED / source text:** The CLI can move matches to trash or permanently delete them when deletion flags are supplied (`ScanAndCompareCommand.cs:28-45, 69-76`; README’s CLI section). This is outside the project’s non-destructive default.
- **VERIFIED / source text:** The CLI writes output to a requested file or stdout (`ScanAndCompareCommand.cs:79-94`) and reports progress/errors through stderr (`ScanRunner.cs:97-121`).

### REASONED INFERENCE

- A future adapter can be provider-neutral while treating VDF as one external detector: invoke a pinned executable, isolate its database/cache directory, parse machine-readable output, and import evidence into the project-owned schema.
- JSON is the preferred starting format because it preserves grouped items and typed fields; CSV is still useful for inspection but its `PartialClipOffset` is explicitly rounded to whole seconds. The exact JSON `TimeSpan` wire shape must be fixture-tested before a production parser is approved.
- The adapter must be read-only by construction. Passing VDF deletion options would violate the project’s source-preservation policy and could make a provenance result destructive.

### UNVERIFIED ASSUMPTION

- Real exit codes, cancellation semantics, malformed-output behavior, partial-output behavior, and cross-platform path escaping are NOT_OBSERVED because no CLI run occurred.
- The intended deployment may not have .NET/runtime prerequisites, FFmpeg/FFprobe binaries, or permission to download AI components; packaging and air-gapped behavior remain open.
- A separately invoked AGPL CLI may or may not meet the eventual distribution model; this needs explicit legal/operational review.

### RECOMMENDATION FOR ASTRA

- Prefer a narrow external adapter contract:

  1. materialize an allowlisted settings file and a unique run directory;
  2. invoke only read-only scan/compare flags with explicit include/exclude roots and `--format json --output`;
  3. reject/never expose `--action`, `--delete`, or `--delete-permanent`;
  4. capture executable SHA/version, VDF commit, FFmpeg/FFprobe versions, settings digest, input inventory revision, stdout/stderr, exit code, and output digest;
  5. import results idempotently by `(run_id, result_row_id)` and never replace source media;
  6. keep VDF DB, ONNX weights, sidecars, logs, and temporary files outside this repository.

- Make the adapter fail closed on unknown output schema, missing source paths, duplicate/malformed rows, or an offset with no precision/evidence label. An empty result is not proof that no duplicates exist.
- Resolve the AGPL/deployment question before selecting `WRAP` as an implementation commitment; until then, classify VDF as external-tool evidence and benchmark candidate.

## 8. Astra decision points and open questions

### OBSERVED EVIDENCE

- **VERIFIED:** The current workspace already records VDF as an external-tool/CLI-adapter hypothesis and explicitly warns that semantic retrieval, stable canonical IDs, and frame-accurate offsets are outside the observed VDF contract (`reference-pack/videoduplicatefinder/NOTES.md`; `reference-pack/manifest.yaml`).
- **NOT_OBSERVED:** No target-archive benchmark, known duplicate/variant fixture, VFR sample, overlapping partial-clip fixture, or VDF CLI output artifact exists from this memo.

### REASONED INFERENCE

- The highest-value next evidence is a small, versioned, non-sensitive fixture matrix covering byte-identical copies, re-encodes, resolution/FPS changes, crop/mirror/watermark, silent/re-dubbed partial clips, audio-only false matches, VFR, moved files, and multiple possible sources.
- The architecture audit should decide whether the project needs a complete relation graph or only a conservative canonicalization candidate set; VDF’s “already grouped” and longest-source-first policies make that distinction operationally important.
- Any accepted implementation should preserve reversibility: all uncertain/ambiguous relations remain visible for review and can be re-imported after VDF/settings/tool upgrades.

### UNVERIFIED ASSUMPTION

- It is not yet known whether VDF’s CPU/ONNX throughput, thresholds, or false-positive profile is acceptable for the intended archive size.
- It is not yet known whether the project’s final source identity should be a full SHA-256, a different content-addressed digest, or a layered identity (full hash plus media revision).
- It is not yet known whether VDF’s AGPL boundary is acceptable for the target private deployment and any future distribution.

### RECOMMENDATION FOR ASTRA

- Before implementation approval, require decisions on:

  - external CLI versus alternate detector;
  - canonical graph schema and stable asset identity;
  - relation types and confidence/evidence semantics;
  - complete versus conservative partial-edge policy;
  - FFprobe/PTS refinement tool/version and acceptance gate;
  - fixture benchmark thresholds and human-review policy;
  - cache/database retention and cleanup outside the repo;
  - licensing and packaging posture.

- The current evidence supports **“VDF as pinned, read-only candidate detector behind an adapter, with project-owned provenance and deterministic FFmpeg/PTS refinement later”** as a reversible hypothesis. It does not support automatic canonicalization, automatic deletion, frame-accurate offsets, or a frozen production dependency.

## Source map used for this memo

### OBSERVED EVIDENCE

All paths below refer to the detached checkout at `657605427548d37f4b49402cd57b152588671c0a`:

- `external/videoduplicatefinder/README.md`
- `external/videoduplicatefinder/VDF.CLI/Program.cs`
- `external/videoduplicatefinder/VDF.CLI/Commands/ScanAndCompareCommand.cs`
- `external/videoduplicatefinder/VDF.CLI/Commands/SharedOptions.cs`
- `external/videoduplicatefinder/VDF.CLI/Commands/ScanRunner.cs`
- `external/videoduplicatefinder/VDF.CLI/Output/ResultFormatter.cs`
- `external/videoduplicatefinder/VDF.Core/ScanEngine.cs`
- `external/videoduplicatefinder/VDF.Core/ScanEngine_AiPartial.cs`
- `external/videoduplicatefinder/VDF.Core/Settings.cs`
- `external/videoduplicatefinder/VDF.Core/FileEntry.cs`
- `external/videoduplicatefinder/VDF.Core/ViewModels/DuplicateItem.cs`
- `external/videoduplicatefinder/VDF.Core/DuplicateFlags.cs`
- `external/videoduplicatefinder/VDF.Core/Utils/OsHashUtils.cs`
- `external/videoduplicatefinder/VDF.Core/Utils/DatabaseUtils.cs`
- `external/videoduplicatefinder/VDF.Core/AI/UnionEmbeddingStore.cs`
- `external/videoduplicatefinder/VDF.Core/AI/DenseEmbeddingStore.cs`
- `external/videoduplicatefinder/VDF.Core/Chromaprint/Pipeline/FingerprintCalculator.cs`
- `external/videoduplicatefinder/VDF.Core/FFTools/FFProbeEngine.cs`
- `external/videoduplicatefinder/VDF.Core/FFTools/FFProbeJsonReader.cs`
- `external/videoduplicatefinder/VDF.Core/FFTools/FfmpegEngine.cs`
- `external/videoduplicatefinder/VDF.Core/FFTools/FFmpegNative/VideoStreamDecoder.cs`

### REASONED INFERENCE

- This source map is intentionally a targeted reading list, not a claim that the whole external repository was inspected.

### UNVERIFIED ASSUMPTION

- Files outside this map may contain behavior that changes a future implementation decision; they were not inspected unless named above.

### RECOMMENDATION FOR ASTRA

- Start with the committed VDF note and this memo, then open only the pinned external paths needed to answer a concrete audit question. Do not recursively ingest or vendor the external checkout.
