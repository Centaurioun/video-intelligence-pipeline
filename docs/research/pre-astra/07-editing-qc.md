# Pre-Astra Editing and QC Architecture Audit

## Status

**Phase:** 0.5 research / pre-implementation audit

**Decision state:** Proposed constraints and contract; not an implementation approval

**Scope owner:** Editing, render, subject-aware reframe, and post-render QC

This document is deliberately narrower than a production editing design. It
records the boundaries that a later architecture review should preserve and
the questions that must be resolved before code is written. It does not add a
renderer, an OTIO adapter, a Premiere integration, an AI-QC provider, or a
media-processing implementation.

## Executive decision summary

The edit stage should be plan-first and renderer-independent:

1. Semantic analysis proposes candidate windows. It does not authorize a cut.
2. A versioned edit plan preserves source identity, source ranges, timeline
   placement, crop/reframe, captions, audio policy, and provenance.
3. Source ranges are deterministically refined from the original media before
   an OTIO/Premiere export is considered valid. Frame/PTS fields remain
   `NOT_OBSERVED`/`null` until this step actually ran.
4. A 1–4 second multi-source montage is a timeline use case, not a
   video2reel-style single-source highlight loop. Every timeline clip keeps an
   independent source reference and evidence trail.
5. Subject-aware 9:16 cropping is an explicit transform with subject evidence
   and a crop trajectory. Center crop is a declared fallback, never an
   implicit claim that the subject is safe.
6. Preview and final rendering are different artifacts derived from the same
   plan revision. A preview can validate composition, but it cannot silently
   become frame-accurate or final-render evidence.
7. AI QC runs against an immutable rendered artifact. It produces measured,
   visually observed, and editorially inferred findings with different
   authority. A revision creates a new plan revision and artifact; it does not
   overwrite the prior render or source media.

The recommended shape is therefore:

```text
semantic candidates
    -> human/automated selection
    -> draft edit plan
    -> source identity + technical validation
    -> deterministic frame/PTS refinement
    -> plan validation
    -> quick preview render
    -> preview review / optional plan revision
    -> final FFmpeg or OTIO/Premiere render
    -> measured + visual + editorial QC
    -> bounded revision proposal
    -> new plan revision and render
```

The final renderer remains reversible. The edit plan and evidence ledger are
the durable project boundary; FFmpeg, OTIO, Premiere, MoviePy, or a provider
may be replaced without changing the meaning of a selected source clip.

## Evidence surface and verification state

The authoritative report is preserved evidence, not an approved design. The
following sources were read before this proposal:

| Evidence | Observed material | State and use |
| --- | --- | --- |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md` (7 September 2026) | Semantic vs deterministic timing split; edit pipeline; frame refinement; OTIO/Premiere; 9:16 crop; render QC; provenance and cost guardrails | **VERIFIED as report text.** Its hypotheses and future schemas remain challengeable. |
| `reference-pack/video2reel/NOTES.md` | Source identity, commit, single-video flow, integer-second parsing, center crop, MoviePy/30-fps output, omitted multi-source and OTIO behavior | **VERIFIED as curated static evidence.** Reuse is conceptual only. |
| `external/video2reel/backend/service/video_editor_service.py` | `extract_clip`, center-crop/fit transform, caption compositing, separate MP4 per highlight, fixed `fps=30` render | **VERIFIED by targeted source inspection** at the recorded checkout. No provider call or render was run. |
| `external/video2reel/backend/service/twelvelabs_service.py` | Free-text highlight parsing with integer-second regex patterns and transcript retrieval seam | **VERIFIED by targeted source inspection.** This is not deterministic source timing. |
| `external/video2reel/backend/routes/api_routes.py` | Single-source select/process orchestration, temporary download, highlight-to-reel calls, and output association | **VERIFIED by targeted source inspection.** Cleanup behavior is not suitable as a policy for original media. |
| `reference-pack/recurser/NOTES.md` | `edit -> render -> QC -> revise` adaptation, bounded attempts/status/log topology, and limitations | **VERIFIED as curated static evidence.** The source score is not an editorial evidence class. |
| `external/recurser/docs/ARCHITECTURE.md` and selected frontend forms/status files | Iterative loop, threshold/max-iteration inputs, polling, logs, and terminal status | **VERIFIED by targeted static inspection.** Provider-specific backend behavior and live scores are not observed. |

Recorded source provenance:

- `video2reel`: `https://github.com/Centaurioun/video2reel.git`, analyzed
  commit `08ec16911dae1d1b2986c82c96b2cb64a20e677a` (`Stable 3`), captured
  2026-09-11. The curated note records unresolved license status; do not copy
  its source as an implementation dependency.
- `recurser`: `https://github.com/aahilshaikh-twlbs/Recurser.git`, analyzed
  commit `9cda1a291e6aa08eb293d8d93e4b1458e68faa64`, captured 2026-09-11. The
  selected source declares MIT, but only the loop shape is in scope here; the
  provider/generation application is not an approved stack.

No external provider, source media, render, or frame-accuracy claim was run
for this audit. Live behavior, timing accuracy, renderer compatibility,
performance, and subject-detection quality are `NOT_OBSERVED`.

## 1. Problem boundary and domain language

The editing problem is not “turn an AI timestamp into an MP4.” It is to
transform selected, provenance-rich source windows into a timeline while
preserving the distinction between what a model saw, what a deterministic tool
measured, and what an editor inferred.

The following terms should remain distinct:

| Term | Meaning | Evidence expectation |
| --- | --- | --- |
| Source asset | Original or canonical video file selected from the archive | Stable path/drive identity, content hash, and measured technical metadata |
| Proxy | Derived lower-cost media used for inspection or preview | Must point back to source asset and record the derivation; never silently replace the source |
| Candidate window | Semantic interval proposed by retrieval/VLM/transcript logic | Usually `VISUALLY_OBSERVED` or semantic metadata; not a final cut |
| Refined source range | In/out boundaries resolved against original frames or PTS | `MEASURED`, with source timebase, frame/PTS method, and source hash |
| Timeline clip | A placement of one refined source range on a track | Has source coordinates and separate timeline coordinates |
| Reframe | A crop/scale/position transform applied to a timeline clip | Explicit transform, subject evidence, safe-area policy, and trajectory if animated |
| Edit plan | Immutable, versioned intent and its resolved placements/transforms | Provider-neutral canonical handoff to preview, renderer, or editor |
| Render artifact | A concrete output from one plan revision and render profile | Hash, renderer/version, input hashes, and output technical measurements |
| QC report | Findings about one immutable render artifact | Links each issue to measured output, sampled evidence, or an editorial judgment |

The report's `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, and
`EDITORIAL_INFERENCE` classes must be retained. A confidence score is not a
replacement for an evidence class: a highly confident model statement can
still be `VISUALLY_OBSERVED`, not `MEASURED`.

## 2. Reference findings and what they do not prove

### 2.1 video2reel: useful shape, insufficient contract

The inspected video2reel path is useful evidence for a thin flow:

```text
one provider video
    -> prose highlights
    -> regex-parsed start/end seconds
    -> source extraction
    -> portrait transform + captions
    -> one MP4 per highlight
```

The targeted source inspection also establishes the following limitations:

- `TwelveLabsService._parse_highlights_from_analysis` accepts narrow,
  integer-second prose patterns. The resulting values are semantic/provider
  candidates, not frame or PTS measurements.
- `VideoEditorService.extract_clip` accepts floating seconds but does not
  perform an independent source-frame refinement step.
- `resize_to_portrait(method='crop')` is a center crop. The source does not
  prove subject detection, safe-area preservation, or a crop trajectory.
- `process_multiple_highlights` loops over one `video_path` and emits
  independent MP4 files. There is no observed cross-source timeline, clip
  ordering contract, transition model, canonical source map, or OTIO/Premiere
  export.
- The observed MoviePy write path forces `fps=30`. This is a renderer choice,
  not evidence that the source is 30 fps or that frame boundaries were
  preserved.
- The API workflow downloads a temporary source and later removes it. That
  may be a demo cleanup behavior; it must not be adapted into a policy that
  deletes originals, canonical media, or unresolved provenance.
- Missing transcript data can lead to demo captions derived from highlight
  titles. Those captions are not transcript evidence.

Accordingly, video2reel is `REIMPLEMENT CONCEPT` / `BENCHMARK ONLY` for this
boundary. Its candidate-review, source-range, caption, and portrait-render
shape is useful. Its parser, center crop, renderer assumptions, and
single-source API are not a contract to wrap.

### 2.2 Recurser: useful loop topology, wrong score semantics

Recurser documents a visible iterative loop with status, logs, thresholds,
and bounded attempts. That topology can inform a future editorial loop:

```text
edit plan revision
    -> render artifact
    -> QC evidence
    -> constrained revision proposal
    -> human/automation gate
    -> next plan revision
```

The adaptation must be narrower than Recurser's generation workflow:

- A quality/confidence number in a video-generation application is not a
  measured frame-quality guarantee and must not be copied as the reel's QC
  score.
- Provider-specific analysis, generation prompts, and AI-detection searches
  are outside this editing boundary.
- The observed UI permits bounded attempts and warns about “unlimited” work.
  An editorial system should have a finite retry budget, cost/compute budget,
  and a human stop gate; “unlimited” is not a safe default.
- Polling, status transitions, and recent logs are useful observability
  patterns, but the durable state must be the plan/artifact/QC ledger rather
  than a rolling in-memory log.

Recurser is therefore `REIMPLEMENT CONCEPT` / `OPTIONAL` for the control-loop
shape, not an editing engine, source archive, or QC oracle.

## 3. Options and trade-offs

The key decision is where the source of truth lives and when deterministic
data is required. Three options were considered:

| Option | Shape | Gains | Gives up / risks | Audit recommendation |
| --- | --- | --- | --- | --- |
| A. Plan-first, deterministic refinement, preview renderer, optional OTIO/Premiere projection | Canonical edit plan is validated from original media; FFmpeg can make a quick preview; OTIO/Premiere consumes the same resolved plan | Provider/renderer neutrality; multi-source montage; reproducible revisions; automation and manual polish can coexist | Requires explicit timing/crop contract and adapter work; Premiere/OTIO compatibility remains to be tested | **Preferred direction for PoC**, subject to timing semantics and renderer tests |
| B. Renderer-first MoviePy/single-source flow | Parse a highlight and render immediately, as video2reel does | Small demo surface; quick initial result; low planning overhead | Semantic timestamps become cuts; source provenance is weak; center crop; separate MP4s; fixed output assumptions; poor multi-source/revision traceability | **Do not use as core architecture**; benchmark only |
| C. Premiere-first handoff | Build a sequence or project first and let an editor resolve timing/crop manually | Strong creative control; familiar final polish; human can handle ambiguous crop/cuts | Harder to automate and test; source-resolution mistakes are discovered late; a project file alone is not a portable evidence ledger | **Use as optional final polish**, not the canonical model |

Option A does not mandate FFmpeg or Premiere as the final renderer. It makes
the plan and measured source data portable enough that either can be selected
after a small compatibility benchmark.

## 4. Proposed edit-plan contract

This is a contract proposal for architecture review, not a frozen production
schema. Field names may change; the invariants must not be weakened.

### 4.1 Required concepts

An edit plan needs separate coordinates and separate evidence for each of the
following:

1. **Source identity:** stable source/canonical IDs, path or drive identity,
   content hash, analyzed revision, and measured technical metadata.
2. **Semantic candidate:** the original proposed interval and its evidence
   source, preserved even after refinement.
3. **Refined source range:** source frame/PTS in/out, timebase, and method,
   populated only after deterministic inspection of the original.
4. **Timeline placement:** track, order, timeline in/out, and intended
   duration. Timeline coordinates are not source coordinates.
5. **Reframe:** aspect-ratio policy, source-space crop/subject region, safe
   area, and optional keyframed trajectory.
6. **Text/captions:** text, timing coordinate system, transcript provenance,
   style/layout, and whether the text is editorial or transcript-derived.
7. **Audio:** source-track policy, mute/duck/crossfade choices, and whether
   audio timing is source- or timeline-relative.
8. **Render profile:** preview/final label, output geometry, codec settings,
   audio settings, renderer/version, and any proxy relationship.
9. **Provenance:** plan revision, source hashes, prompt/provider/model data for
   candidate/QC analysis, and all derived artifact hashes.
10. **Validation:** explicit pass/fail/`NOT_OBSERVED` gates; no implicit
    promotion from draft to final.

### 4.2 Illustrative contract shape

The following example intentionally leaves unresolved measurements as `null`
and records the reason. It is not a promise that these exact JSON names will
be implemented.

```json
{
  "schema": "edit-plan/proposed-v0",
  "plan_id": "PLAN_001",
  "revision": 0,
  "status": "DRAFT",
  "intent": {
    "description": "20 second energetic multi-source vertical montage",
    "target_duration_sec": 20.0,
    "target_aspect": "9:16"
  },
  "sources": [
    {
      "source_id": "SRC_0042",
      "canonical_id": "CAN_0042",
      "path": "NOT_OBSERVED",
      "sha256": "NOT_OBSERVED",
      "technical": {
        "width": null,
        "height": null,
        "timebase": null,
        "frame_count": null,
        "vfr": null,
        "evidence_class": "MEASURED"
      }
    }
  ],
  "clips": [
    {
      "clip_id": "CLIP_01",
      "source_id": "SRC_0042",
      "order": 1,
      "candidate": {
        "start_sec": 31.2,
        "end_sec": 35.0,
        "precision": "semantic-window",
        "evidence_class": "VISUALLY_OBSERVED",
        "provider": "provider-neutral",
        "evidence_refs": []
      },
      "refined_source": {
        "in_pts": null,
        "out_pts": null,
        "timebase": null,
        "in_frame": null,
        "out_frame": null,
        "precision": "NOT_OBSERVED",
        "evidence_class": "MEASURED",
        "method": "pending deterministic source inspection"
      },
      "timeline": {
        "track": "V1",
        "in": null,
        "out": null,
        "duration_sec": 3.0,
        "position_precision": "pending"
      },
      "reframe": {
        "mode": "subject-aware",
        "aspect": "9:16",
        "safe_area": "NOT_OBSERVED",
        "subject_evidence": [],
        "trajectory": []
      },
      "captions": [],
      "audio": {"policy": "pending"}
    }
  ],
  "render_profile": {
    "kind": "preview",
    "renderer": "pending",
    "renderer_version": "NOT_OBSERVED"
  },
  "provenance": {
    "created_at": "NOT_OBSERVED",
    "parent_revision": null,
    "analysis_refs": [],
    "source_revision": "NOT_OBSERVED"
  }
}
```

### 4.3 Contract invariants

These invariants should be treated as architecture gates:

- A timeline clip references exactly one source asset and never only a URL,
  display title, or provider video ID.
- A candidate window and a refined source range are different fields. A
  candidate decimal is not allowed to masquerade as a measured PTS.
- `in < out` must be validated in the source's timebase. Out-of-bounds,
  negative, non-decodable, or missing ranges block export.
- Source coordinates, timeline coordinates, and rendered-output coordinates
  must be named and recorded separately.
- A source hash mismatch blocks automatic reuse of a refined range. The plan
  may be re-resolved against a new source revision, but the old evidence stays
  attached to the old revision.
- A 1–4 second request is a target or editorial constraint until the refined
  source range and timeline placement are both measured. It is not evidence
  that the source itself contains a clean 1–4 second cut.
- Every transform that can change what is visible—crop, scale, rotation,
  speed, transition, caption, overlay, or audio offset—is explicit.
- A render cannot be labeled final when required source identity, refined
  in/out, or transform validation is `NOT_OBSERVED`.
- Plan revisions are append-only. A revision may supersede a prior plan, but
  it must not erase the prior plan, render, QC report, or source media.
- Provider/model identifiers are provenance fields, not required core domain
  dependencies. A provider failure cannot invalidate source identity.

### 4.4 Timing and precision policy

The report proposes values such as `31.2–35.0` for semantic windows. Those
values are useful for review and retrieval, but their precision is semantic,
not frame-accurate. The contract should therefore use explicit precision
labels such as:

```text
semantic-window
source-frame
source-pts
timeline-rational
rendered-output-frame
```

Only a deterministic operation on the identified source revision may promote
`semantic-window` to `source-frame` or `source-pts`. A renderer's output
timestamp must not be copied backward and presented as the source cut.

The implementation specification must freeze, before implementation:

- source timebase representation and rational arithmetic;
- frame-number origin and whether in/out are half-open or inclusive;
- how VFR sources are represented;
- how an end PTS is chosen when a decoder exposes decode-order and
  presentation-order differences;
- how timeline positions are mapped to source PTS;
- what “duration” means when a transition overlaps adjacent clips.

Until those choices are frozen, a decimal timestamp should be treated as a
human-readable label only.

## 5. Multi-source 1–4 second montage contract

The requested montage is materially different from video2reel's
single-source highlight loop. The unit of composition is a timeline of
independently identified clips:

```text
SRC_A / refined range A1 -> timeline clip 1 (1.8 s)
SRC_C / refined range C7 -> timeline clip 2 (2.4 s)
SRC_B / refined range B3 -> timeline clip 3 (1.2 s)
SRC_A / refined range A4 -> timeline clip 4 (3.1 s)
```

The contract must explicitly preserve:

- source and canonical IDs for every clip;
- source hash and source revision used for refinement;
- source in/out separate from timeline in/out;
- exact clip order and track;
- target duration versus measured/realized duration;
- transition type and overlap, if any;
- audio source, mute/duck/crossfade policy;
- crop/reframe transform per clip;
- captions and their timing coordinate system;
- duplicate/match relations without deleting or silently replacing a source;
- a deterministic reason when a candidate is rejected or shortened.

The planner may select multiple clips from one source, but each placement
must remain a separate timeline clip. Concatenating source media before the
plan is resolved destroys the ability to explain which source range produced
which output segment.

### 5.1 Candidate selection rules

- Candidate windows may overlap. Overlap resolution is an editorial decision
  or an explicit deterministic policy, not an accidental list-order effect.
- The planner should record why a clip was selected (query match, manual
  selection, editorial role, or revision reason) without confusing that reason
  with visual evidence.
- A clip shorter than the requested 1–4 seconds may be retained only as an
  explicit exception with a reason; padding or looping must be explicit.
- A clip longer than the requested range must not be silently trimmed from a
  semantic timestamp. It needs deterministic refinement or human approval.
- Cross-source joins should have an explicit transition policy. A hard cut is
  a valid policy and should be represented as such; it is not an absence of
  data.
- No source is deleted because it was not selected, matched, or rendered.

### 5.2 Why video2reel is not the montage contract

The observed `process_multiple_highlights` method emits one output per
highlight from one `video_path`. It therefore cannot establish the required
invariants for a multi-source montage: source-to-timeline mapping, clip order
across assets, inter-clip transitions, global duration, cross-source audio,
or revision-level provenance. Reusing that method as the canonical boundary
would force a later migration from independent MP4s to a timeline and would
make source evidence harder to recover.

## 6. Deterministic data required before OTIO/Premiere

OTIO or Premiere should be considered a projection/export target, not the
place where unresolved semantics are guessed. Before producing a claimed
final sequence, the following gates should pass:

### Gate D1 — source identity

- Source path/drive identity resolves to an accessible file.
- Content hash matches the plan's source revision.
- `ffprobe`-equivalent technical metadata is recorded: dimensions, streams,
  codec, duration, timebase, frame-rate fields, VFR indicators, and frame count
  where available.
- A proxy, download, or provider asset has a recorded relationship to the
  original; it is not substituted without an explicit source revision.

### Gate D2 — source range

- Candidate windows are retained for explanation but do not satisfy this
  gate.
- Start/end are resolved to source frame and/or PTS using the original file.
- The timebase and frame/PTS method are recorded.
- The interval is in bounds, decodable, and has the intended direction and
  duration.
- VFR and decode/presentation-order behavior have not been collapsed into an
  unqualified floating-point second.

### Gate D3 — timeline math

- Every clip has a track and an unambiguous order.
- Timeline in/out use the declared timeline timebase.
- Source-to-timeline speed changes, trims, transitions, and overlaps are
  explicit.
- Global duration and target aspect ratio are validated from the plan, not
  inferred from a rendered filename.

### Gate D4 — transforms and text

- Crop/reframe is valid for the source dimensions and has a declared fallback
  when subject evidence is absent.
- Subject trajectories, if present, are expressed in source coordinates and
  tied to measured or sampled evidence.
- Caption timings identify whether they are transcript-derived,
  manually-authored, or AI/editorial text. Missing transcription is never
  silently replaced by a fabricated transcript claim.
- Safe areas, caption styles, and overlays are explicit enough for preview and
  final render to apply the same intent.

### Gate D5 — export mapping

- The chosen OTIO/Premiere/FFmpeg adapter records its own version and mapping
  result.
- All referenced sources can be relinked by identity, not by a fragile
  temporary path alone.
- Export warnings are attached to the plan/artifact and block “final” status
  when a required mapping was unresolved.

If any gate is not observed, the result can still be a draft or diagnostic
preview, but it must not be described as a frame-accurate final edit.

## 7. Subject-aware 9:16 cropping

The report correctly identifies center crop as unsafe for a subject near the
edge. The architecture needs more than a boolean `vertical_crop=true` field.

### 7.1 Crop contract

For each timeline clip, record:

- source dimensions and orientation (`MEASURED`);
- output aspect and target dimensions;
- crop mode: `preserve`, `center`, `subject-aware`, or an explicitly named
  alternative;
- subject/motion regions in source coordinates;
- safe-area margins and the rule used to choose them;
- one static crop rectangle or a time-keyed crop trajectory;
- interpolation/easing policy between keyframes;
- evidence frame/PTS references for the subject regions;
- fallback and review state when a subject is missing, ambiguous, or split
  across the frame.

The crop trajectory should be tied to source time, not only to output frame
number, so it remains explainable if the preview and final render use
different output frame rates. A suggested conceptual record is:

```text
reframe:
  mode: subject-aware
  source_space: true
  output_aspect: 9:16
  safe_area: measured/declared policy
  keyframes:
    - source_pts: <measured>
      rect: {x, y, width, height}
      subject_refs: [evidence-frame-17]
  fallback: center + human-review
  evidence_class: VISUALLY_OBSERVED
```

The rectangle itself is a transform decision; the fact that a person was
observed in it may be `VISUALLY_OBSERVED`. The dimensions and PTS of the
underlying frame are `MEASURED`. Do not collapse those into a single model
score.

### 7.2 Safe behavior when subject evidence is missing

- Missing subject evidence is `NOT_OBSERVED`, not “subject centered.”
- Center crop may be used only when the plan explicitly requests it or when
  an approved fallback policy says so; it must be visible in the plan.
- A high crop-suitability score from an AI analysis is an
  `EDITORIAL_INFERENCE`, not proof that no hand, foot, face, or instrument is
  clipped.
- Multiple subjects need an explicit composition rule (all-subject fit,
  primary-subject priority, or editorial crop). The system must not silently
  oscillate between subjects.
- A dynamic crop that loses the subject during a fast move should produce a
  QC issue tied to evidence frames and a revision proposal, not a hidden
  change to the source range.

The detector/provider is intentionally left reversible. A local CV detector,
VLM, manual keyframes, or another provider can populate the same crop
contract if it supplies the required evidence and provenance.

## 8. Preview versus final render

Preview and final render must share the plan but not the status or evidence
meaning.

| Dimension | Preview | Final render |
| --- | --- | --- |
| Purpose | Fast composition/cut/crop review and early failure detection | Deliverable or editor handoff |
| Inputs | Same plan revision, often a linked proxy | Original source or an explicitly approved mezzanine |
| Resolution/codec | May be lower-cost/lower-resolution | Declared deliverable profile |
| Timing claim | Valid only for the preview artifact's own timebase | Must map to the approved source/timeline plan |
| QC role | Can find obvious composition and mapping problems | Produces the artifact that final QC describes |
| Provenance | Records proxy/source relationship and render profile | Records all source hashes, render profile, adapter/version, and output hash |
| Promotion | Never automatically final by filename or successful encode | Requires all plan and export gates plus final QC decision |

The preview should use the same crop/reframe and caption intent as final as
far as the renderer permits. If a proxy or lower resolution changes behavior,
that difference is recorded as a limitation. A preview can be deterministic
for its own output while still not being evidence of a source frame boundary.

### 8.1 Renderer options

The report suggests FFmpeg for quick preview and Premiere for final polish.
That is a useful hypothesis, not a frozen dependency:

- **FFmpeg preview:** likely low overhead and reproducible when filters and
  inputs are explicit; must record command/profile/version and avoid assuming
  source fps.
- **FFmpeg final:** can be fully automated and reproducible, but crop,
  captions, transitions, and color/audio policy need a compatibility benchmark.
- **OTIO/Premiere final:** strong manual editing and review path, but adapter
  support, relinking, effects, and round-trip precision must be tested.
- **MoviePy-like wrapper:** may be a useful experiment, but the observed
  video2reel behavior demonstrates why a fixed output fps, center crop, and
  single-source render loop are not sufficient as the canonical boundary.

The architecture audit should select a default only after a small fixture
benchmark with multi-source, VFR, edge-subject, caption, and transition cases.

## 9. Render → AI QC → revision evidence boundary

### 9.1 QC input and artifact identity

QC must identify exactly what was inspected:

```text
artifact_id
plan_id + plan_revision
source_ids + source hashes
render profile and renderer/version
output hash
measured output metadata
sampled frame/audio manifest
QC provider/model/version (if any)
prompt/schema version (if any)
analysis date and run id
```

An AI model that sees a downsampled video or selected frames has evidence only
for those inputs. It must not be allowed to claim unseen source frames,
frame-accurate cut boundaries, or a successful full-output audit.

### 9.2 QC classes and allowed claims

| QC class | Examples | Allowed claim | Typical action |
| --- | --- | --- | --- |
| `MEASURED` | Output duration, dimensions, stream presence, decode failure, black-frame detector result, frame/sample manifest, loudness measurement | Deterministic property of the named artifact and tool run | Automatic block or repair proposal when policy is deterministic |
| `MATCHED` | Render clip maps to a source ID/range; duplicate relation; source revision match | The named mapping or match was observed by the matching procedure | Block when mapping is absent or stale; never delete a source |
| `VISUALLY_OBSERVED` | Face/hand/foot crop, visible jump cut, text overlap, subject lost in a sampled frame, visible shake | The issue was seen in the supplied rendered frames/video | Create a localized revision proposal or human review; do not invent PTS |
| `EDITORIAL_INFERENCE` | Weak hook, repetitive sequence, emotional value, stylistic preference, weak ending | A judgment about editorial suitability | Human approval or explicit policy; never treat as a technical failure |

An AI model may propose the evidence class, but the pipeline should derive
`MEASURED` fields from deterministic tools and should preserve the sampled
input manifest. A model's “confidence” is supplemental provenance.

### 9.3 QC report shape

The following is a proposed minimum, not an approved schema:

```json
{
  "report_id": "QC_001",
  "artifact_id": "ARTIFACT_PLAN_001_R0_PREVIEW",
  "plan_id": "PLAN_001",
  "plan_revision": 0,
  "status": "REVISE",
  "observed_input": {
    "output_sha256": "...",
    "sample_manifest": "...",
    "render_profile": "preview-v0"
  },
  "analysis": {
    "provider": "provider-neutral",
    "model": "NOT_OBSERVED",
    "model_version": "NOT_OBSERVED",
    "prompt_version": "NOT_OBSERVED",
    "evidence_scope": "sampled-rendered-output"
  },
  "issues": [
    {
      "issue_id": "ISSUE_01",
      "class": "VISUALLY_OBSERVED",
      "severity": "blocking",
      "timeline_range": {
        "start": 4.2,
        "end": null,
        "precision": "rendered-output-sample",
        "evidence_refs": ["frame-manifest-042"]
      },
      "description": "Subject's foot appears clipped in sampled output frame.",
      "recommended_change": "Revise CLIP_03 crop trajectory or use human crop.",
      "confidence": null
    }
  ],
  "decision_basis": "evidence-scoped review",
  "created_at": "NOT_OBSERVED"
}
```

The sample timestamp above is intentionally not a frame-accurate source cut.
If a QC issue is mapped to a specific rendered frame, the report should
reference the measured output frame manifest and retain the mapping back to the
timeline. Mapping to source PTS requires a separately measured plan mapping.

### 9.4 Revision policy

- A revision proposal names the plan fields it would change: source range,
  clip order/duration, crop trajectory, caption placement, transition, or
  audio policy.
- The proposal carries the QC issue IDs that motivated it.
- The next attempt is a new plan revision with a new render artifact and QC
  report. Previous artifacts remain inspectable.
- Deterministic blockers (missing source, decode failure, invalid output
  dimensions, black output, out-of-bounds range) may be auto-blocked or
  repaired under an explicitly approved policy.
- A crop or cut issue observed by a model is a proposal until the plan is
  regenerated and the result is reviewed. It is not permission to edit source
  media or rewrite evidence.
- Editorial-inference issues should normally require human approval; the
  system may rank alternatives but must not silently change the creative
  intent.
- Provider/network failures are operational failures, not evidence that the
  edit is visually bad. They get a retry/error state separate from `REVISE`.
- Every loop has finite iteration, compute/cost, timeout, and artifact-storage
  bounds. There is no unbounded automatic loop.

### 9.5 Suggested state machine

```text
DRAFT
  -> SOURCE_RESOLVED
  -> RANGE_REFINED
  -> PLAN_VALIDATED
  -> PREVIEW_RENDERED
  -> PREVIEW_REVIEWED
  -> FINAL_RENDERED
  -> QC_REPORTED
       ├── PASS -> APPROVED
       ├── REVISE -> REVISION_PROPOSED -> DRAFT (new revision)
       └── BLOCKED/ERROR -> human or operational recovery
```

No state transition should be based only on a filename, a model score, or a
successful process exit. The transition record should point to its plan,
artifact, evidence, and tool run.

## 10. Acceptance gates for the future PoC

These are audit gates, not current implementation claims:

1. **Plan identity:** A fixture plan with at least three sources can be
   serialized and reviewed without a provider-specific ID.
2. **Source traceability:** Every output timeline clip maps to one source hash
   and an explicit source range; no source is removed during processing.
3. **Timing honesty:** A semantic candidate remains visibly distinct from a
   measured frame/PTS range. No fabricated sub-second precision appears.
4. **Montage correctness:** 1–4 second clips from multiple sources preserve
   order, durations, transitions, and source mapping.
5. **VFR/edge cases:** A fixture with VFR or non-integer source timing either
   resolves through the declared timebase contract or is explicitly blocked.
6. **Crop review:** Subject-aware, center, and missing-evidence fallback cases
   are distinguishable in the plan and visible in preview output.
7. **Preview/final separation:** A preview cannot be promoted by filename; the
   final artifact records its source hashes, plan revision, render profile,
   and output measurements.
8. **QC evidence:** A QC report can distinguish measured output failure from a
   visual observation and an editorial inference, with sampled-input
   provenance.
9. **Revision trace:** A QC-triggered revision creates a new plan/artifact and
   preserves the previous ones.
10. **Bounded loop:** Retry/iteration/cost/timeout limits are visible and
    tested; no unlimited default exists.

## 11. Decisions to freeze versus keep reversible

### Freeze before implementation

- Evidence-class vocabulary and claim rules.
- Source identity/hash and source-revision policy.
- Candidate-versus-refined timing distinction.
- Timebase, frame numbering, interval semantics, and VFR policy.
- Edit-plan revision immutability and artifact naming/identity.
- Minimum export preflight gates and source-preservation rule.
- QC report evidence scope and human gate for visual/editorial revisions.
- Finite retry, cost, timeout, and storage guardrails.

### Keep reversible during the PoC

- Local versus cloud candidate analysis provider.
- Subject detector (manual keyframes, local CV, or provider-assisted), as long
  as it emits the same crop evidence shape.
- FFmpeg-only final render versus OTIO/Premiere handoff.
- Caption/transcription engine and styling implementation.
- Vector database, UI, queue technology, and status transport.
- Exact schema field names and serialization library after invariants are
  tested.

## 12. What not to build yet

This stream does not authorize:

- a production edit-plan schema or database migration;
- an OTIO/Premiere exporter;
- a final FFmpeg graph or MoviePy rewrite;
- a subject detector or crop-tracking model;
- a render service, media cache, or automatic cleanup job;
- an AI-QC provider adapter or editorial scoring model;
- an autonomous revision loop;
- copying video2reel or Recurser source into this repository;
- deleting, deduplicating, or replacing source media;
- choosing TwelveLabs, DeepSeek, Gemini, or a local model as a dependency.

## 13. Open questions for the architecture audit

1. Which rational timebase and interval semantics best support both FFmpeg and
   OTIO/Premiere without losing VFR evidence?
2. What is the smallest fixture set that exposes source/timeline drift,
   transition overlap, and crop trajectory errors?
3. Should a preview be generated from an exact proxy preserving PTS, or from
   the original with lower output settings? What evidence is needed for either
   choice?
4. Which crop-safe-area policy is acceptable for one subject, multiple
   subjects, and fast motion? When must a human set keyframes?
5. What caption sources are permitted, and how are fabricated/demo captions
   prohibited at the contract boundary?
6. How should audio be handled in a cross-source 1–4 second montage: retain
   source audio, use one bed, duck speech, or mute by default?
7. What subset of QC findings may automatically create a revision proposal,
   and which require a human approval before a new render?
8. Which renderer/export path meets the fixture gates while preserving source
   relinking and reproducibility?

Until these questions are answered, the safe output of this stream is a
versioned, inspectable plan plus explicit `NOT_OBSERVED` fields—not an
apparently polished MP4 whose provenance or cut precision cannot be recovered.

## References

- [Authoritative v1.0 report](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md),
  especially sections 3.3, 4.2, 6.6–6.7, 32–44, 48, 60–65, 67, 69, and 73.
- [video2reel evidence note](../../../reference-pack/video2reel/NOTES.md).
- [Recurser evidence note](../../../reference-pack/recurser/NOTES.md).
- Targeted source paths at the recorded revisions:
  `external/video2reel/backend/service/video_editor_service.py`,
  `external/video2reel/backend/service/twelvelabs_service.py`,
  `external/video2reel/backend/routes/api_routes.py`,
  `external/recurser/docs/ARCHITECTURE.md`,
  `external/recurser/frontend/src/components/ProjectStatus.tsx`, and
  `external/recurser/frontend/src/app/status/page.tsx`.
