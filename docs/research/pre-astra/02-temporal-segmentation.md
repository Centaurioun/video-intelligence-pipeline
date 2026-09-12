# Pre-Astra Research: Temporal Segmentation and Timing Boundaries

**Status:** Proposed research synthesis; not an implementation approval
**Scope:** semantic windows for dance footage, source-native timing, and edit
interchange
**Evidence boundary:** this note uses the v1.0 report, the curated
`reference-pack/`, and one targeted read of the pinned
`multi_modal_video_search` source. No provider call, media analysis, model
download, render, or external-source mutation was performed.

## Executive position

The pipeline should use a **hybrid segmentation profile** for the dance-footage
PoC:

1. identify shot/cut boundaries and treat confirmed cuts as hard fences;
2. within an uninterrupted shot, generate overlapping semantic windows whose
   target duration is in the proposed 2–6 second range;
3. use motion evidence to extend or shorten a window inside those fences when
   needed to retain a jump, pirouette, teacher correction, or group movement;
4. index the resulting windows for retrieval; and
5. refine only selected candidates against the original source using measured
   PTS/frame data before creating an edit timeline.

This is a **benchmarkable proposal**, not a claim that 2–6 seconds or 20–30%
overlap is already optimal. The report proposes those values for dance footage
and gives a 0–4, 3–7, 6–10 example, but no Phase-0 run measured their recall or
edit usefulness (`Video_Intelligence_Pipeline_Raporu_v1.0.md:777-815`).

The architectural invariant is more important than the initial numbers:

> A semantic interval answers “what appears to happen roughly here?” A
> deterministic source range answers “which presentation timestamps/frames are
> safe to cut?” They are different records, evidence classes, and pipeline
> stages.

Do not promote a provider-returned decimal second value to frame accuracy just
because it has three decimal places.

## Problem and scope

Dance footage combines long uninterrupted rehearsals, camera pans, static
instruction, fast motion, repeated takes, and occasional hard cuts. A single
rigid window size creates two opposite failures:

- short windows fragment preparation, action, and recovery, reducing the chance
  that a query retrieves the complete event;
- long windows dilute a useful action with irrelevant rehearsal context and
  produce poor edit candidates.

The report's intended archive slice includes ballet rehearsal, dance,
teacher/student interaction, static scenes, fast motion, both orientations,
duplicate exports, and short clips extracted from long videos
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:2089-2106`). This note covers the
temporal contract for that slice. It does not choose an embedding model,
provider, vector store, shot detector library, crop algorithm, or renderer.

### Non-goals for this phase

- no production segmenter, FFmpeg wrapper, database, UI, OTIO exporter, or
  Premiere integration;
- no assertion that a particular provider's `fixed`, `dynamic`, or model/API
  behavior is current or suitable for production;
- no automatic deletion, replacement, or mutation of source media;
- no invented sub-second or frame-accurate timestamps from sparse semantic
  observations;
- no claim that semantic tIoU, retrieval recall, or a visual preview proves a
  legal edit cut.

## Vocabulary and evidence classes

| Term | Meaning in this note | What it can support | What it cannot support |
| --- | --- | --- | --- |
| Source revision | Immutable source identity plus analyzed revision/hash and stream identity | Re-running the same analysis and mapping results back to the same media | Assuming a path alone identifies content |
| Shot boundary | A candidate or confirmed visual cut between shots | Resetting a window generator; a measured boundary only after source validation | A semantic label such as “new exercise” without visual evidence |
| Semantic window | A retrieval/index interval, normally expressed in stream seconds | Search, preview, candidate review, tIoU, and event coverage | A frame-accurate in/out point |
| Analysis frame grid | The frames actually supplied to an embedding/VLM step, with their source-time evidence | Reproducible model context and bounded semantic claims | Interpolating an unseen onset or offset |
| Refined source range | A source-native interval derived from presentation timestamps and/or validated frame positions | Candidate extraction and edit planning | Guaranteeing NLE import has not quantized the range |
| `MEASURED` | Deterministically extracted technical value, such as source PTS/timebase or stream metadata | Technical mapping and QC | Semantic meaning or editorial quality |
| `MATCHED` | Provenance relation such as duplicate/partial-clip matching | Linking a clip to a canonical source with caveats | Frame-accurate source in/out; VDF offsets remain approximate until refined |
| `VISUALLY_OBSERVED` | Content supported by supplied/inspected visual evidence | “A jump appears in this observed interval” | Exact onset/offset when the evidence is sparse |
| `EDITORIAL_INFERENCE` | Human/model judgment such as hook, crop suitability, or edit usefulness | Ranking and review | Technical timing or factual content not supported by evidence |

The report defines the same four evidence classes and requires model outputs to
remain separate from measured values (`Video_Intelligence_Pipeline_Raporu_v1.0.md:209-251`).
This note adds a timing precision field so that evidence class and temporal
precision cannot be confused.

## Candidate segmentation strategies

All profiles should be exposed behind a versioned, provider-neutral profile
name. The initial values below are hypotheses to compare on the PoC slice.

| Strategy | Definition | Advantages | Failure modes / cost | Phase-0 disposition |
| --- | --- | --- | --- | --- |
| Fixed windows | Partition a shot or full stream into equal-duration windows, optionally with a fixed stride | Deterministic, simple, easy to reproduce, good baseline for ablation | Splits a jump or correction at a boundary; too much context for short events; ignores cuts unless fenced | **Keep as baseline**; test 2/4/6 s and stride/overlap variants |
| Shot-aware dynamic | Let a shot/cut detector define intervals or use a provider's dynamic segmentation contract | Respects visual cuts and can vary with shot length | Detector false positives/negatives; long rehearsal shot remains too broad; provider semantics may drift | **Benchmark as an option**, not a settled dependency |
| Motion-aware adaptive | Use deterministic or model-derived motion/onset evidence to adjust windows around active movement | Better chance of retaining preparation → action → recovery; useful for fast dance | More parameters, detector noise, and possible editorial bias; motion is not the same as meaning | **Benchmark inside shot fences** |
| Hybrid | Hard shot fences, 2–6 s windows inside each shot, 20–30% proposed overlap, motion-based adjustment, then candidate refinement | Balances retrieval recall, context, and cut safety; provider-independent shape | More bookkeeping and deduplication; values need a measured benchmark | **Recommended PoC proposal** |

### What the curated references actually establish

The curated multimodal search note documents separate modality vectors and
timestamped clip records, but explicitly says its numeric segment seconds are
semantic boundaries, not frame-accurate cuts (`reference-pack/multi_modal_video_search/NOTES.md:22-38`).
Its source-era implementation exposes `fixed` and `dynamic` segmentation
parameters, with dynamic described as shot-boundary detection and fixed as a
duration; that is useful interface evidence only. The source is provider- and
cloud-specific, and current API/model behavior is not verified here
(`reference-pack/multi_modal_video_search/NOTES.md:73-87`).

The targeted read of the pinned source at commit
`9f6dc2edf20e11f40486b31b89aefe83778a633f` confirms only the *shape* of that
contract: a segmentation method, a fixed duration, a dynamic minimum duration,
and response records grouped by `startSec`/`endSec`. It does not establish
quality, shot-boundary correctness, VFR handling, or current provider behavior.
Those claims remain `NOT_OBSERVED`.

The evaluation reference is stronger as a metric vocabulary than as a runtime
dependency. It evaluates annotated temporal intervals using tIoU/mAP and
segmentation accuracy/edit/F1; it does not turn those metrics into source-frame
cut evidence (`reference-pack/video_embeddings_evaluation_framework/NOTES.md:22-35,66-78`).

## Proposed dance-footage profile

### Stage A — shot/cut fences

The first stage produces candidate shot boundaries. A boundary must carry:

```text
boundary_id
source_revision_id
stream_index
boundary_time_domain       # source_pts | source_seconds | analysis_grid
boundary_pts                # nullable until source refinement
boundary_sec                # presentation seconds, if derivable
detector_id
detector_version
thresholds_or_parameters
evidence_class
status                     # candidate | confirmed | rejected
```

The word *candidate* matters. A pixel-difference or provider detector can
propose a boundary; it does not prove that an editor would call it a new shot.
If a boundary is used as a hard fence for an edit, it must be validated against
the original source and recorded as `MEASURED` technical evidence (with any
human confirmation recorded separately). Semantic labels such as “new exercise”
remain `VISUALLY_OBSERVED`.

Windows must not cross a confirmed cut. A shot that is longer than the window
cap is not permission to emit an unbounded shot; it proceeds to Stage B.

### Stage B — windows inside each shot

For uninterrupted rehearsal footage, generate windows with:

- a target duration initially sampled from **2, 4, and 6 seconds**;
- a default benchmark stride that yields approximately **20–30% overlap**;
- a minimum duration policy for the final tail of a shot;
- a maximum duration cap so a long rehearsal does not become one retrieval
  record;
- deterministic ordering by source revision, stream, shot, start time, and
  profile version.

The proposed default profile can use 4 seconds with a 25% overlap for an
initial ablation, but the profile must preserve the requested duration and
stride in its provenance rather than hiding them as constants. The report's
0–4, 3–7, 6–10 sequence illustrates the idea; it is not a measured optimum.

Each window should carry both its shot relation and its generation lineage:

```json
{
  "window_id": "<stable-id>",
  "source_revision_id": "<immutable-source-revision>",
  "stream_index": 0,
  "shot_id": "SHOT_0007",
  "window_ordinal": 12,
  "start_sec": 31.0,
  "end_sec": 35.0,
  "start_pts": null,
  "end_pts": null,
  "precision": "semantic-window",
  "segmentation_profile": "DANCE_HYBRID_V0",
  "target_duration_sec": 4.0,
  "stride_sec": 3.0,
  "overlap_fraction": 0.25,
  "evidence": {
    "technical": "MEASURED",
    "visual": "VISUALLY_OBSERVED",
    "editorial": "NOT_OBSERVED"
  }
}
```

The numerical example is illustrative. It must not be copied as an observed
timestamp for any actual media.

### Stage C — motion-aware adjustment

Motion evidence may adjust a window **within** a shot fence. The adjustment
should preserve a bounded context around an event, for example:

| Dance event | Useful semantic context | Typical timing risk |
| --- | --- | --- |
| Jump or group jump | preparation, take-off, apex, landing/recovery | A rigid boundary can remove take-off or landing |
| Pirouette | preparation, rotation, completion | A sparse grid can miss the onset or completion |
| Teacher correction | approach/contact, correction gesture, settled position | “Correction” may be inferred from a glance or gesture |
| Group movement | synchronization onset, shared action, recovery | One dancer may lead/lag the group |
| Camera pan or studio reveal | enough stable lead-in and lead-out to understand the move | Camera motion is not automatically an editorial hook |

These are annotation and retrieval categories, not claims about any supplied
video. The event description remains `VISUALLY_OBSERVED` only when supported by
the actual inspected frames/video. A motion detector can suggest where to look;
it cannot by itself establish the semantic label.

Motion-aware adjustment should record the detector and threshold, and should
never silently replace the original fixed window. Retain parent-window lineage
so a benchmark can compare the proposal with the baseline and so a failure can
be rolled back to the baseline profile.

## Overlap, deduplication, and retrieval semantics

Overlap improves the chance that a short, high-motion event is fully contained
in at least one candidate. It also creates multiple records for one event.
Therefore:

1. overlap is a segmentation property, not extra evidence of multiple events;
2. each overlapping record keeps its own stable identity and provenance;
3. retrieval results should cluster or suppress near-identical windows from the
   same source/shot before presenting a top-K list;
4. the suppression rule and threshold must be versioned and measured; and
5. overlapping windows must not be merged into an edit range without source
   refinement and an explicit editorial decision.

The initial benchmark should report both event recall and redundancy (how many
top-K results represent the same ground-truth event). A high recall number
obtained by returning every overlapping copy is not a successful archive UX.

## Semantic time versus deterministic source timing

### Semantic candidate record

Semantic analysis may receive sampled frames, a video range, or provider output.
The record must state what was actually observed:

```text
semantic_start_sec / semantic_end_sec
precision = "semantic-window"
timing_evidence = VISUALLY_OBSERVED or NOT_OBSERVED
analysis_frame_refs = [source-relative observed frame/time records]
provider/model/model_version = nullable and versioned
prompt_version = nullable and versioned
sampling_rate_or_grid = explicit
```

The report requires the actual frame timestamps to accompany a frame-analysis
prompt and says that final edit frames must later be refined on the source
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:989-1027`). A model may describe
an event inside the sampled grid, but it must not invent an onset between
unseen samples. If an analysis only received a semantic provider interval,
`analysis_frame_refs` is `NOT_OBSERVED`, not guessed.

### Deterministic refinement record

Once a candidate is selected, a local source-native refinement step may produce:

```text
refined_start_pts / refined_end_pts
time_base_num / time_base_den
refined_start_sec / refined_end_sec   # derived from PTS and time base
source_start_frame / source_end_frame  # only when decode-validated
precision = "pts" or "frame"
refinement_tool_and_version
refinement_parameters
source_stream_index
evidence_class = MEASURED
```

The refined values are valid only when the provenance shows how they were
derived. The report's illustrative 31.433–33.267 range is explicitly allowed
only when calculated from deterministic source frame/PTS data
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:1621-1655`).

This two-record rule prevents several common errors observed in the references:

- provider seconds are semantic boundaries, not frame cuts
  (`reference-pack/multi_modal_video_search/NOTES.md:34-38`);
- integer-second preview or regex parsing is not sub-second/PTS validation
  (`reference-pack/video2reel/NOTES.md:42-49,69-76`);
- a preview that floors start/end values is presentation behavior, not source
  timing (`reference-pack/crop_seek/NOTES.md:83-99`).

## VFR and timebase safety

Variable-frame-rate handling is a correctness boundary, not an optimization.
The report explicitly warns against `frame / fps` on VFR sources and requires
PTS/timebase retention (`Video_Intelligence_Pipeline_Raporu_v1.0.md:676-705`).

### Inventory requirements

At ingest, record the raw stream values and the command/tool version used to
obtain them. At minimum, retain:

```text
source path or URI
source hash / canonical source ID
analyzed revision or file mtime policy
container and video stream index
duration and duration_ts when available
start_time and start_pts when available
time_base (numerator/denominator)
avg_frame_rate and r_frame_rate as reported, not a single replacement fps
frame count when available, marked optional
codec, pixel format, dimensions, audio stream identity
vfr = unknown | false | true
inventory_tool and version
```

`vfr` must be tri-state. Do not set `false` merely because a container reports
one nominal frame rate, and do not set `true` merely because two metadata rates
differ. A future verifier may classify a source from presentation-timestamp
delta analysis, but that policy is not implemented or approved in Phase 0.

### Rules for frame and time calculations

- Never derive source time as `frame_index / fps` for a VFR stream.
- Use presentation timestamps in the stream's time base for deterministic
  refinement; retain the original rational values and the conversion method.
- Treat decode order/DTS and presentation order/PTS as distinct. A frame index
  is a locator only until its presentation timestamp is validated.
- Do not assume the first decoded frame is presentation time zero. Preserve
  stream/container start offsets and edit-list effects when observed.
- If a proxy is used, record its source revision, transcode settings, and the
  mapping back to the original. A proxy frame number is not an original frame
  number unless that mapping is proven.
- For cloud-only or high-bitrate files, local caching may improve random access,
  but must preserve source identity and must not delete or overwrite the master.

The report permits an analysis proxy but requires final refinement on the
original and preservation of the original timestamp mapping
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:731-741`). The mapping itself is a
future verification obligation, not a fact supplied by a proxy transcode.

### Failure states

Use explicit states rather than coercing an uncertain time into a float:

```text
TIMING_UNAVAILABLE      # no trustworthy source timestamp
TIMING_SEMANTIC_ONLY    # candidate interval only
TIMING_PTS_MEASURED     # source PTS/timebase measured
TIMING_FRAME_VALIDATED  # PTS plus decode-validated frame positions
MAPPING_UNVERIFIED      # proxy/NLE mapping not proven
```

An edit exporter must reject or visibly quarantine `TIMING_SEMANTIC_ONLY`,
`TIMING_UNAVAILABLE`, and `MAPPING_UNVERIFIED` inputs when the user asks for a
frame-accurate cut. They may still be useful for search and review.

## Reproducible edit timing and OTIO/Premiere handoff

The canonical source of truth should be a provider-neutral edit plan plus a
sidecar timing/provenance manifest. OTIO, EDL, XML, or Premiere project data is
an interchange projection of that plan, not the only record of timing.

### Canonical edit-plan minimum

Every selected clip should carry:

```text
edit_clip_id
source_video_id
canonical_source_id
source_revision/hash
source_stream_index
semantic_candidate_id
refined_start_pts / refined_end_pts
time_base_num / time_base_den
refined_start_sec / refined_end_sec   # derived, not authoritative by itself
source frame positions when validated
precision and timing status
target sequence placement
crop/audio/caption references (separate concerns)
provenance: provider/model/prompt/sampling/refinement versions
```

The report's canonical segment sketch already separates source identity,
semantic seconds, nullable PTS, precision, evidence frames, and evidence
classes (`Video_Intelligence_Pipeline_Raporu_v1.0.md:1430-1479`). The edit plan
must preserve that separation rather than replacing it with a single pair of
floating-point seconds.

### OTIO projection

The proposed OTIO projection should be deterministic:

1. build tracks and clips in stable source/order sequence;
2. create each clip's source range only from a `TIMING_PTS_MEASURED` or
   `TIMING_FRAME_VALIDATED` record;
3. represent rate/time using explicit rational values where the source is
   constant-frame-rate and retain source timebase metadata in OTIO metadata;
4. retain the canonical PTS/frame values in a sidecar for VFR or any case where
   OTIO's rate-based representation is only an interchange approximation;
5. make gaps, transitions, track order, and target sequence rate explicit; and
6. write the export profile, schema version, tool version, and a hash of the
   canonical edit plan into the export manifest.

For VFR, the canonical PTS mapping remains authoritative. If a target NLE
requires a constant-rate representation, the workflow must choose explicitly
between a validated conform derivative and a user-reviewed approximation. It
must not silently round source PTS to a project frame rate.

### Premiere boundary

The report proposes OTIO as the primary export, with EDL/XML/JSON as possible
additional formats and a Premiere sequence/relink/manual-polish flow
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:1659-1683`). The references do not
show an implemented OTIO/Premiere path: the video2reel note explicitly says
multi-source montage, OTIO, Premiere, and frame/PTS refinement were not observed
(`reference-pack/video2reel/NOTES.md:42,76-84`). Therefore:

- Premiere import, relink, VFR behavior, and round-trip precision are
  `NOT_OBSERVED` until tested with representative source files;
- EDL/XML/other interchange formats are convenience outputs, never the
  canonical timing record;
- every interchange export must retain the sidecar manifest so a reviewer can
  compare NLE-facing ranges with the source-native refined ranges; and
- a failed relink or quantization check is a QC failure, not a reason to widen
  the semantic window silently.

### Reproducibility checks for a future PoC

The eventual export test should use at least one CFR source, one VFR source,
one proxy/original pair, one source with a non-zero start offset if available,
and overlapping candidate windows. It should verify:

- stable edit-plan hash for the same inputs/profile/version;
- stable clip order and explicit track placement;
- source hash/revision and stream index survive export and relink;
- canonical PTS/frame values round-trip through the sidecar unchanged;
- any OTIO/NLE quantization is reported in a diff, not hidden; and
- the rendered result's observed source ranges match the approved refined ranges.

No such run was performed here.

## PoC benchmark and acceptance gates

The segmentation decision should be made from an annotated, consented 10-hour
slice rather than a provider narrative. Compare at least:

```text
FIXED_2, FIXED_4, FIXED_6
SHOT_ONLY
MOTION_WITHIN_SHOT
DANCE_HYBRID_V0
```

For each profile, retain the exact parameters and calculate:

| Gate | Measurement | Why it matters |
| --- | --- | --- |
| Shot boundary | precision/recall against reviewed cut labels | Prevents hard-fencing on noisy detector output |
| Event coverage | fraction of labeled events covered by at least one window | Tests whether preparation/action/recovery survive segmentation |
| Retrieval | Recall@5/10, Precision@5, and redundancy after overlap suppression | Separates useful recall from duplicate windows |
| Temporal localization | tIoU at 0.10/0.25/0.50 and boundary error in semantic seconds | Uses the curated metric vocabulary without claiming frame precision |
| Candidate timing | semantic candidate within the report's proposed ±2 s target | A hypothesis for candidate search, not a legal edit guarantee |
| Refinement | source-native PTS/frame mapping success and measured boundary error | Tests the required deterministic stage |
| VFR safety | no frame/fps coercion; mapping status and tri-state VFR retained | Prevents silent timing drift |
| Edit interchange | OTIO/sidecar round-trip with no unreported timing drift | Tests reproducibility before Premiere adoption |
| Editorial usefulness | blinded human ranking of complete, usable dance actions | Captures the quality dimension metrics miss |

The report's top-10 retrieval, duplicate, ±2-second semantic candidate, and
frame/PTS refinement targets are hypotheses to validate, not Phase-0 results
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:2134-2169`). The evaluation
reference recommends tIoU/mAP and frame-label/edit/F1 vocabulary, but no
benchmark data or result was run (`reference-pack/video_embeddings_evaluation_framework/NOTES.md:26-35,66-72`).

## Preliminary ADR

### ADR-TEMP-001: Use provider-neutral hybrid semantic windows before deterministic refinement

#### Status

Proposed; pending architecture audit and PoC benchmark.

#### Context

Dance footage contains both hard cuts and long uninterrupted, high-motion
sequences. Fixed windows are reproducible but can split meaningful actions.
Shot-aware intervals respect cuts but can be too broad for rehearsals. Motion
signals can preserve an action but add detector complexity and do not establish
semantic meaning. Provider-produced seconds are useful for retrieval but are
not demonstrated PTS/frame evidence.

#### Decision

Keep fixed, shot-aware, and motion-aware strategies behind a versioned profile;
benchmark them against a hybrid proposal with shot fences, bounded overlapping
2–6 second windows, and motion-aware adjustment within shots. Store semantic
candidate timing separately from deterministic source PTS/frame refinement.
Make the refined source range, source revision, stream/timebase, evidence class,
and timing status mandatory inputs to any future edit export.

#### Consequences

**Easier:** provider replacement, reproducible ablations, event-recall
measurement, source-preserving search, and safe rejection of unrefined edit
ranges.

**Harder:** duplicate-window suppression, timing/provenance storage, VFR
testing, and a two-stage review/refinement path. The team gives up the apparent
simplicity of one provider interval in exchange for explicit timing safety.

## Decisions to freeze versus keep reversible

### Freeze before implementation

- semantic windows are not frame-accurate cuts;
- source identity/revision and stream identity accompany every interval;
- VFR is tri-state until verified, and PTS/timebase are retained;
- source media is preserved; proxies and exports are derivatives;
- evidence classes and timing precision are separate fields;
- edit export requires deterministic refinement or an explicit quarantine/error;
- every AI/provider result records provider/model/prompt/sampling provenance;
- benchmark data and labels are versioned and reproducible.

### Keep reversible

- final window duration and overlap values;
- fixed versus dynamic versus motion detector implementation;
- local/DeepSeek/Gemini/optional TwelveLabs role and model version;
- number and type of modality vectors;
- OTIO adapter details and any Premiere-specific projection;
- whether a validated CFR conform derivative is needed for a particular NLE;
- human review thresholds and candidate ranking weights.

## What not to build yet

- a provider-specific “dynamic segmentation” dependency;
- a full-archive high-FPS VLM pass;
- a database schema that stores only floating-point start/end seconds;
- a semantic model that emits frame-accurate cuts directly;
- an OTIO/Premiere exporter without source-native timing and sidecar tests;
- a proxy workflow that assumes frame-number equivalence with the original;
- an overlap merge that silently converts duplicates into one edit range;
- any automatic source-media deletion or replacement;
- a quality claim based solely on provider documentation, a preview seek, or
  unexecuted reference code.

## Evidence ledger and provenance

| Source | Use in this note | State |
| --- | --- | --- |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:156-172` | Semantic AI versus deterministic frame/PTS separation | Preserved report evidence |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:676-741` | FFprobe inventory, VFR warning, PTS/timebase, original-source refinement | Preserved report evidence |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:777-815` | Dance hybrid proposal, 2–6 s windows, 20–30% overlap | Proposed report hypothesis; not measured |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:989-1027` | Timestamped analysis frame grid and later source refinement | Preserved report design guidance |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:1391-1407` | Archive/semantic/candidate/frame-accurate mode separation | Preserved report design guidance |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:1430-1479` | Canonical segment timing/evidence fields | Preserved report schema sketch |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:1621-1683` | Deterministic refinement and OTIO/Premiere target flow | Proposed report design; interchange not run |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:2089-2169` | PoC dataset, query set, benchmark and acceptance hypotheses | Proposed; not measured |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md:2209-2256,2304-2324` | VFR risk, provenance, model versioning, profile shape | Preserved report guidance |
| `reference-pack/multi_modal_video_search/NOTES.md:22-38,73-87` | Timestamped semantic intervals and provider-specific limits | Static curated evidence; runtime `NOT_OBSERVED` |
| `reference-pack/video_embeddings_evaluation_framework/NOTES.md:22-49,66-78` | tIoU/segmentation metric vocabulary and limits | Static curated evidence; benchmark `NOT_OBSERVED` |
| `reference-pack/video2reel/NOTES.md:17-21,42-49,69-84` | Candidate-to-render shape and integer-second/PTS limitations | Static curated evidence; runtime `NOT_OBSERVED` |
| `reference-pack/crop_seek/NOTES.md:83-99` | Floored preview times are not frame cuts | Static curated evidence; runtime `NOT_OBSERVED` |
| `reference-pack/twelve_labs_claude_plugin/NOTES.md:38,73-85` | Provider task observability is not canonical timing provenance | Static curated evidence; provider behavior `NOT_OBSERVED` |
| `external/multi_modal_video_search/src/bedrock_client.py` at `9f6dc2e` | Targeted source-era fixed/dynamic request and `(startSec,endSec)` grouping shape | Observed source shape only; current API/quality `NOT_OBSERVED` |

No external source was changed, copied into production code, or treated as an
approved dependency.
