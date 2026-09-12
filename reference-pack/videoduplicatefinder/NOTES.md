# Source identity

- Logical id: `videoduplicatefinder`.
- Observed local research checkout: `external/videoduplicatefinder`.
- Observed origin: `https://github.com/Centaurioun/videoduplicatefinder.git`.
- Capture date: 2026-09-11. The checkout is a detached, sparse `blob:none` research clone; it is not vendored source.
- The checked README identifies Video Duplicate Finder (VDF) as a cross-platform duplicate finder. It references the `0x90d` project, but fork ancestry is not asserted from the local Git configuration alone.

# Exact analyzed revision

- Default branch recorded by the Phase-0 source configuration: `master`.
- Analyzed commit: `657605427548d37f4b49402cd57b152588671c0a`.
- The local checkout was inspected at that detached SHA; no VDF command, scan, delete action, model download, or media mutation was run.

# Purpose

VDF detects exact, near, and derived video/image copies. Its documented and source-observed modes include classic visual comparison, audio-fingerprint partial-clip matching, and optional local DINOv2/ONNX visual matching for transformed or silent partial copies.

# Why it matters to this project

It is evidence for the future archive dedupe/provenance boundary: identify whether footage is the same or derived before semantic indexing. It does **not** establish what event is occurring in the footage and must not be treated as a semantic retrieval engine.

# Relevant architecture

- `VDF.CLI` exposes a headless automation boundary over `VDF.Core` scan, compare, output, cache, and checkpoint behavior.
- FFmpeg/ffprobe provide media inspection; classic comparison, audio fingerprints, and optional ONNX embeddings add match evidence.
- `ScannedFiles.db` holds scan state. AI embedding sidecars are separately cached and keyed by path/size/mtime; they are not canonical archive provenance.
- Duplicate output groups carry media fields, similarity, flags, and an optional partial-clip offset. `GroupId` is generated during matching, so it is not demonstrated as a stable cross-run canonical identifier.

# Data flow

```text
media paths
  -> scan / FFmpeg / ffprobe / cached scan record
  -> classic visual comparison
  -> optional audio or AI visual partial pass
  -> duplicate groups + flags + approximate partial offset
  -> text / JSON / CSV output
```

The audio path operates on aggregated one-second fingerprint blocks. The AI visual-partial path allows offset jitter and rounds its median match offset to integer seconds.

# Relevant interfaces

- `vdf-cli scan-and-compare`, include/exclude paths, `--db`, matching-parallelism, and checkpoint options: `VDF.CLI/Commands/SharedOptions.cs` and `ScanAndCompareCommand.cs`.
- Partial matching switches: `--partial-clip-detection`, `--ai-matching`, and `--ai-partial`.
- Output formats: `text`, `json`, and `csv` via `VDF.CLI/Output/ResultFormatter.cs`.
- CSV emits `GroupId`, match fields, flags, and `PartialClipOffset`; the offset is formatted with `F0` seconds. It is `MATCHED` evidence, not a frame-accurate in/out point.
- Delete-capable actions exist. They are outside this project's future default and were not invoked.

# Reuse hypothesis

Preliminary classification: **USE AS EXTERNAL TOOL**, **WRAP**, and **BENCHMARK ONLY**.

Keep VDF outside `src/` and invoke a pinned/reproducible CLI adapter later only after architecture approval. Do not copy VDF implementation into product code. The source declares AGPLv3, so any distribution or code-level integration needs a separate licensing review.

# Key files

The exact source-relative paths mapped for targeted review at the analyzed SHA are:

- `README.md` — capabilities, platform/CLI and license statements.
- `VDF.CLI/Commands/ScanAndCompareCommand.cs`, `SharedOptions.cs`, and `ScanRunner.cs` — automation, settings, progress, and component-download boundaries.
- `VDF.CLI/Output/ResultFormatter.cs` — machine-readable result contract and offset representation.
- `VDF.Core/ScanEngine.cs` and `ScanEngine_AiPartial.cs` — classic/audio/AI-partial matching and offset behavior.
- `VDF.Core/ViewModels/DuplicateItem.cs` and `DuplicateFlags.cs` — result fields and match classes.
- `VDF.Core/AI/{AiComponents,OnnxEmbedder,EmbeddingPipeline,UnionEmbeddingStore,DenseEmbeddingStore}.cs` — optional local embedding and recomputable-cache design.
- `VDF.Core/{DatabaseWrapper,FileEntry}.cs`, `VDF.Core/Utils/DatabaseUtils.cs` — scan state, recovery, and checkpoint patterns.
- `VDF.Core/Chromaprint/Pipeline/FingerprintCalculator.cs` and `VDF.Core/FFTools/{FFProbeEngine,FfmpegEngine}.cs` — audio and deterministic-media-tool seams.

# What was intentionally omitted from the curated pack

`reference-pack/selection-manifest.json` currently marks this reference `copy_source: false`. No raw VDF source snapshot is committed: this keeps the AGPL codebase, GUI/web surfaces, build products, tests, release binaries, scan databases, logs, downloaded ONNX runtime/model components, and media out of the architecture corpus. The source paths above remain available only through the ignored `external/videoduplicatefinder` checkout at the recorded SHA.

# Known limitations / outdated assumptions

- AGPLv3 is an observed source declaration; direct code reuse is not approved.
- Partial offsets are approximate seconds, not source PTS/frame evidence. Audio matching needs audio; AI matching is sampled and jitter-tolerant.
- The partial visual confirmation path is not a final editorial verification mechanism; decode/sample availability can affect its outcome. In the inspected source, unavailable usable visual samples can leave the audio result decisive, and quarantined decode-error pairs can bypass that verifier.
- VDF caches absolute paths and scan-derived state, which are not portable canonical source identities.
- Optional AI modes download components and create caches; they must never place model weights or caches in this repository.
- Delete and permanent-delete capabilities require explicit human-safe policy; this project must preserve source media and never automatically delete duplicates.

# Open architecture questions

- What stable source/content identifiers, VDF run identifiers, settings digest, and result-schema version should a future adapter persist?
- How should VDF's approximate partial offset be shown alongside later deterministic FFprobe/PTS refinement without implying frame accuracy?
- Which match flags/thresholds need a benchmark and human-review gate before canonicalization?
- Can a CLI wrapper remain operationally and licensing-safe for the intended deployment/distribution model?

# Verification state

- **VERIFIED:** local checkout path, origin, sparse-clone mode, analyzed SHA, and cited source text were inspected directly.
- **PARTIALLY_VERIFIED:** `master` is the configured/reference branch; upstream fork ancestry was not established solely from this local checkout.
- **NOT_OBSERVED:** live scan accuracy, macOS runtime behavior, model download/integrity behavior, CLI output from real media, false-positive rate, and performance.
- **NOT_APPROVED:** any production adapter, automatic canonicalization, deletion policy, or source-code reuse.
