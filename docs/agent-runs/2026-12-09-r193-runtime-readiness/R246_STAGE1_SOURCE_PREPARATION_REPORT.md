# R246 — Stage 1 Source Preparation Report

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R246-OWNER-AUTHORIZED-SOURCE-PREPARATION-AND-TRUST-DESIGN`
**Disposition:** `EIGHT_SOURCE_TECHNICAL_PREPARATION_COMPLETE / OWNER_RIGHTS_ATTESTATION_RECORDED / STAGE2_HELD`

## 1. Authority and scope

The Project Owner nominated exactly eight local videos and attested that the rights needed for the specified local preparation operations are held. The Architect authorized the exact eight-file allowlist for existence/identity verification, SHA-256 hashing, local FFprobe, stream/codec/resolution/duration inventory, source-native PTS/timebase analysis, bounded local frame/window preparation, and workload/resource estimation. The Owner also approved local-only handling and a 14-day retention period.

The rights statement is an **Owner attestation**, not independently verified third-party rights documentation. No rights, consent, performer-release, custody or lineage record was inspected; contradiction review for those matters is `NOT_OBSERVED`. The technical checks found no file-identity or probe inconsistency. Content suitability and legal rights beyond the Owner's attestation remain `NOT_OBSERVED`. Any later contradictory rights/privacy/provenance evidence requires holding the affected source. The eight-file path list is an exact allowlist; its directory is not an authorization for neighboring files.

## 2. Measured source inventory

All eight exact allowlisted paths were present as regular files, were hashed and successfully probed by locally installed FFmpeg/FFprobe `9.0.2`. Source SHA-256 values, exact source locators, per-source metadata, source-local sampling PTS, and their mapping are held only in the restricted local evidence bundle; they are omitted here to avoid publishing identifying source locators or stable raw media digests.

Aggregate technical observations:

| Measurement | Result |
|---|---:|
| Exact nominated files found, hashed and FFprobed | 8 / 8 |
| Total source bytes | 339,656,925 bytes |
| Aggregate FFprobe format duration | 590.236294 seconds |
| Video streams | 8 HEVC streams |
| Audio streams | 8 AAC streams; audio was not decoded or extracted |
| FFprobe-reported video dimensions | 5 at 1920×1080; 1 at 1280×720; 2 at 606×1080 |
| Declared average frame rate | 7 streams at 30/1; 1 at 30000/1001 |
| Video time base | 7 streams at 1/15360; 1 at 1/30000 |
| Source identity checks after sampling | 8 / 8 hashes and size/mtime/inode unchanged |

The reported frame rates are stream metadata, not proof that every frame interval was enumerated or that any source is VFR/CFR throughout. No nominal-FPS arithmetic was used to infer a frame location. For each selected sample, FFmpeg `showinfo` supplied the decoded frame's integer source PTS, source time base and frame duration. The 24 ordered one-frame source windows are privately preserved as half-open PTS intervals with source ID, exact locator/hash mapping, stream index, stream time base, frame PTS and duration. Their domain is `SOURCE_NATIVE_PRESENTATION_PTS`.

## 3. Bounded sampling and preparation limits

Limits were recorded after inventory and before sampling:

- exactly three seek targets per nominated file (25%, 50%, 75% of its measured format duration), at most 24 distinct temporal samples total;
- each seek bounded to 60 seconds, one FFmpeg process at a time, and total task wall time capped at 1,800 seconds;
- no audio extraction or decoding; no exhaustive frame extraction;
- final derived image long edge at most 960 pixels, at most 1 MiB per sample and 24 MiB cumulative output;
- original source files immutable; all outputs local; no model, inference, index, provider, external transfer or publication of media.

The fractions select seek targets only. The actual frame and window coordinates were read from source-decode PTS/timebase output, not computed from seconds × nominal FPS. Final sampling produced 24 distinct source frames and 24 bounded image derivatives. Their cumulative retained size is 4,059,513 bytes, including first-pass evidence and corrected derivatives. Final bounded samples are 539×960, 540×960 or 960×540; each is below its one-MiB cap.

### First-pass limit failure and repair record

The first image filter capped width, but FFmpeg's automatic display rotation made the portrait output height 1,706 pixels for 21 of the 24 samples. The failed first-pass images were preserved unchanged as evidence. The same 24 selected frames were then resized as derivatives into a 960×960 aspect-preserving box; no additional source-frame positions were selected or extracted. All 24 final derivatives pass the long-edge, per-file and cumulative-byte checks. The private transformation ledger links all 24 source identities/windows to source rotation side data, first-pass dimensions and digests, the exact resizing filter, final dimensions and derivative digests. The first-pass mismatch and bounded derivative repair remain visible in the local evidence record; this is not represented as a failure-free first pass.

## 4. Resource observations and prospective workload limits

Inventory and sampling used the existing local FFmpeg/FFprobe installation. The inventory pass read 339,656,925 source bytes for hashing and metadata probing. Sampling took 4.584 seconds elapsed for the sequential 24-frame FFmpeg sampling and per-sample validation loop; derivative resizing and validation took 1.129 seconds. The measured retained image output is 4,059,513 bytes across first-pass and final derivatives. These observations describe Stage 1 only. Future model-load time, encoded-input count, model RSS, MPS-driver memory, temporary-storage use and actual Stage 2 wall/resource costs are `NOT_ESTIMATED`; no model was loaded and no inference was run. No Stage 2 ceiling is derived from these preparation measurements.

The preparation work did not select a single eventual pilot source. The sample positions provide a coarse, ordered source-native preparation set only. They are not a semantic query-to-source crosswalk, gold judgments, coverage proof for the pirouette query, a frozen Stage 2 workload, or authorization to index/retrieve. The first actual-pilot source and workload remain separate decisions after review.

## 5. Private evidence handling and retention

The source-to-locator/hash crosswalk, exact PTS table, full FFprobe JSON, first-pass images, final bounded images, preparation limits, sample hashes, post-read identity checks and private retention record are stored in an access-restricted local evidence directory with mode `0700`; files are mode `0600`. The private bundle records a 14-day retention deadline of **2026-12-24 14:40:10 +03:00**. No evidence or source is automatically deleted at that time; any later deletion requires the applicable explicit authorization. No real media, frames, source paths, raw source digests, rights documents or credentials are in Git.

The non-identifying ordered-window commitment is `3fd630cfdfab4c5c13114e032995185161553ccbd132ca8d57fd58d8232d3c67`, computed over the private 24-window PTS projection using domain `VIP07:R246:STAGE1-ORDERED-PTS-SAMPLES:v1`. It is a commitment to the local ordered sample windows, not a source-rights proof or Stage 2 authorization.

## 6. Evidence classification and limits

- `MEASURED`: file sizes and SHA-256; FFprobe technical properties; decoded source PTS/timebases/frame durations; extracted image dimensions/byte sizes; elapsed sampling/resize time; local permission bits.
- `MATCHED`: source size, modification time, inode and SHA-256 were unchanged between pre- and post-sampling checks.
- `VISUALLY_OBSERVED`: `NOT_OBSERVED`; frame pixels were not reviewed for semantic content.
- `AUDIO_OBSERVED`: `NOT_OBSERVED`; audio was neither decoded nor played.
- `EDITORIAL_INFERENCE`: none asserted. No claim that any clip contains a pirouette or is suitable for the initial query.
- `NOT_OBSERVED`: independent rights/consent/lineage records, content relevance, query crosswalk, human judgments, actual model workload/ceilings, Stage 2 authority and actual-pilot output.

## 7. Explicit holds

No source was modified. No model was loaded; no inference, semantic indexing, retrieval, actual-pilot admission, key generation, operational trust activation, provider call, download, external media transfer, canonical-main integration or Gate promotion occurred. Stage 2 remains unauthorized. Trust implementation remains subject to the separate design review and future grant.
