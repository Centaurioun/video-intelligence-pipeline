# Discriminating future verification strategy — no execution authorization

**Status:** design only. No source modification, model install, provider call, protected media scan, or new benchmark ran for this audit. Owner must authorize future fixtures and machine budget. Existing 130 ballet samples are **reported distinct recordings with no mere trimmed exported copies**; they can form visually hard negatives only after explicit permission, never presumed positive duplicate pairs.

## Matrix and oracle

| Fixture | Positive ground truth / expected class | Essential false-positive / false-negative control |
|---|---|---|
| F01 same exact bytes at two paths, renamed | `EXACT_BYTE_DUPLICATE` by SHA-256; provenance keeps two occurrences | Must not call same *path* source ID |
| F02 same footage re-encoded H.264↔H.265, bitrate/container shift | `SAME_FOOTAGE_DERIVED_ENCODING`; if truly same frames, relation positive independent of file hash | Misrecognition due to encode artifacts is FN |
| F03 same footage 1080p→720p / 4K→SD | `SAME_FOOTAGE_DERIVED_RESOLUTION` | Resolution independence; maintain source revisions |
| F04 shortened 30s from 10min, nonzero starting offset | `PARTIAL_OVERLAP` with measured reference interval from fixture construction, candidate VDF approximate offset only | Wrong offset and wrong source are severe |
| F05 near-full-length trim and 2 distinct disjoint overlaps | Explicit known relation; VDF ratio `>=.95` may skip one mode | Report mode coverage gap not “negative” |
| F06 stage performance same music, lighting, choreography, *independent takes* | `DISTINCT_RECORDING_VISUALLY_SIMILAR`; hard negative | **Costliest FP:** mistaken family collapses editorially distinct performance |
| F07 same dance from two camera angles | `SAME_EVENT_DIFFERENT_VIEW`, not same recorded source | May share soundtrack; audio-only match insufficient |
| F08 same show, adjacent separately filmed clip | `SAME_SESSION_DIFFERENT_CLIP`; source sequence relation separate | Do not auto-equate |
| F09 two clips of same performance, identical audio, different cuts | `SAME_EVENT_DERIVED_MONTAGE` or partial match per oracle | Record non-contiguous alignment not single offset |
| F10 nearly black intros, bright red lighting/costumes | Controlled separate positive/negative | pHash single-sample false matches; dark frame dropping FN |
| F11 rotation/display matrix, anamorphic SAR, crop/letterbox | Positive for transformed same footage, label transformation | Native decode vs FFmpeg CLI parity |
| F12 VFR source and CFR transcode | Source identity edge can match, but exact evidence via source PTS ordinal/timebase | **Never** derive frame from seconds × nominal fps |
| F13 same visual content with mutated metadata/timestamps | Content relation remains; metadata changes cannot rewrite source bytes | Path/mtime cache invalidation disagreements |
| F14 deliberately corrupted/truncated video & missing audio | Refuse unverifiable evidence; per-file failure recorded, bounded resource cost | No false zero-fingerprint match or runaway crash loop |
| F15 repeated scan; forced termination mid-batch; restart | Immutable media unchanged; report cache hits/misses/checkpoint provenance | No silent omission, partial-store corruption, retry storm |
| F16 same footage muted/replaced audio / same audio with different footage | Visual positive when same footage, audio-only negative when different | Probe **both** VDF AI and audio+visual mechanisms separately |
| F17 100/1k/10k synthetic varied-duration source inventories | Size/read cost / throughput only | No fabricated relevance extrapolation from synthetic archive |

**Truth authority:** generate fixture source with deterministic synthetic FFmpeg settings and immutable manifest (when authorized); store SHA-256, parent transformation, expected source-frame index/PTS from probe, scene/recording identity, nonoverlap and asset-rights evidence. Label true footage-level relationships independently of algorithm. Where real ballet hard negatives are used, obtain two blinded human judgments and adjudicate disagreement; never substitute model score for human footage identity. VDF “group” is an output under test, not the oracle.

## Metrics, costs and stopping conditions

- **Classification:** pair precision, recall, F1, false discovery rate, FP/FN by class, precision–recall vs thresholds; separate `exact`, `same-footage-encoded`, `partial`, `same-event-different-camera`, `distinct`. Penalize FP on independent performances more than FN on duplicate efficiency; **do not select threshold for one aggregate F1 alone**.
- **Temporal relation:** absolute source offset error (seconds) and overlap IoU vs fixture-known ground truth; VDF offset integer seconds is *approximate*; PTS native identity separately pass/fail; no semantic scoring on frame-cut boundaries.
- **Candidate retrieval:** compare useful-moment recall@K, MRR, nDCG, diversity/source coverage, number of distinct recordings per Top-K, human relevance acceptance, over-filter/review cost. A source-family grouping rule must beat not-grouping, especially on 130 distinct hard-negative set.
- **Runtime:** cold/warm scan wall time, decoded frames/min, CPU/GPU/RSS max, IO bytes, cache disk bytes per source, incremental-scan cost, cache invalidation; checkpoint write time, restart time, completed/skipped/retried entries and failure attribution.
- **Reproducibility:** pinned original git SHA and VDF binary digest; flags/settings, FFmpeg/runtime versions, processor/model checksum *if separately approved*, source SHA, test manifest, OS/architecture, RNG seeds, CLI JSON schema, exit code and exception classification.
- **Correctness acceptance:** **zero automatic deletions, zero automatically promoted frame cuts, zero provenance-distinct item collapse; zero unreviewed high-risk FP for an eventual conservative policy**. More permissive thresholds require prespecified justification.
- **Resource budgets:** freeze budgets *before execution* (e.g., first dry synthetic pilot bounded to 10-20 tiny fixture pairs, no downloaded models; later budgets based on first observed decode rate); no arbitrary absolute benchmark latency claims from this audit.
- **Recovery:** compare interrupted batch journal against exact expected input set, invariant source SHA before/after, repeated scan restart status, and canonical inventory reconciliation.

## Authorization matrix

| Proposed operation | This prompt allows? |
|---|---|
| Reading GitHub source, source commits, PR metadata | YES |
| Document drafting and new docs-only PR | YES |
| Running any source/archive video through VDF/FFmpeg | NO, requires scoped owner approval |
| Downloading/installing ONNX model/runtime, initiating provider egress | NO |
| Running fresh synthetic performance benchmarks | NO |
| Altering VIP source or `main` / existing PR #269 | NO |
| Importing VDF source into repository | NO; additional architecture/licensing review |
| Real-media editing/render/QC or Gate promotion | NO |

**Verification-before-completion:** source assertions link to exact SHAs; code/test existence verified, runtime behavior and measured accuracy **NOT_OBSERVED**. Publication verification has a separate machine-readable receipt.