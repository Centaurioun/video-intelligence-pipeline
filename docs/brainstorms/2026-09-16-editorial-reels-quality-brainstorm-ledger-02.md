# Editorial Reels Quality — Brainstorm Ledger, Part 2

**Date:** 2026-09-16  
**Branch:** `planning/editorial-reels-quality-v1`  
**Status:** BRAINSTORMING / NOT AN APPROVED DESIGN / NO IMPLEMENTATION AUTHORIZATION

This file continues, rather than rewrites, `2026-09-16-editorial-reels-quality-brainstorm-ledger.md`. The owner explicitly asked that changing ideas, positive/negative judgments, rejected alternatives, and emerging product preferences be preserved rather than silently collapsed into a final answer.

## 19. Owner idea: quality scoring attached to indexed moments

The owner proposed that indexed material should not only carry semantic embeddings, tags and descriptions, but also one or more **quality scores** so that two semantically similar moments can be ranked by editorial usefulness.

Illustrative owner example: two different videos may both contain the same ballet movement, but one may be a much better-looking and more usable shot. The system should be able to distinguish these rather than treating semantic relevance alone as sufficient.

This is considered a strong idea, with one important refinement: avoid pretending that a single universal `90/100` number is objective truth. Prefer storing several component scores with provenance, and optionally derive a user-facing 0–100 composite later.

Candidate component dimensions raised during the brainstorm:

- semantic relevance to a query (query-time, not fixed at index time);
- technical image/video quality (blur, exposure, compression, shake, focus);
- aesthetic/compositional quality;
- action completeness (preparation -> action -> recovery, where applicable);
- shot-boundary safety / transition contamination;
- framing suitability for vertical social output;
- subject visibility / occlusion;
- camera stability versus intentional camera motion;
- motion energy;
- editorial usability / clean handles;
- novelty/diversity relative to other selected clips;
- confidence/provenance for any model-generated assessment.

Important distinction: many of these are **not facts**. They are model/editorial judgments and should remain `EDITORIAL_INFERENCE` or equivalent scored predictions, not silently upgraded to `MEASURED` evidence.

## 20. Generic quality score vs task-specific score

Current favored interpretation:

1. **Index-time intrinsic scores** describe the clip itself, e.g. technical quality, aesthetic quality, sharpness, motion amount, shot-boundary cleanliness, framing.
2. **Query-time contextual score** describes how useful that clip is for the current request, e.g. “energetic children’s ballet reel with instructor appearing sometimes.”

This separation matters because the same shot may be excellent for one request and poor for another. For example, a static, beautifully composed teacher portrait may have high intrinsic quality but low usefulness for an “energetic movement” reel.

A composite ranking can then combine intrinsic and contextual dimensions without destroying the underlying component scores.

## 21. External quality-assessment reference observation

The DOVER video-quality work is a useful architectural reference because it explicitly separates **technical quality** and **aesthetic quality** rather than claiming one universal quality dimension. This does not authorize adopting DOVER or downloading model weights; it supports the design intuition that quality should be multidimensional.

The DOVER project also cautions that absolute quality scales are dataset-dependent; relative/ranked interpretation is often more meaningful. This strengthens the case for preserving raw component scores and calibration/provenance rather than presenting a naked 0–100 number as objective truth.

## 22. Owner idea: score groups/windows, not only individual frames

The owner explicitly noted that a useful score should often apply to a **group/segment/movement**, not just one sampled frame. This aligns with the current multi-layer direction.

Possible hierarchy:

- frame-level technical observations;
- short-window motion/action observations;
- shot-level quality summary;
- refined usable-range quality;
- query-time candidate score;
- final timeline-level diversity/coherence score.

This avoids declaring a whole three-second movement bad merely because one sampled frame is blurred during a turn, or declaring it good because one isolated frame is beautiful while the surrounding motion is unusable.

## 23. Owner preference: final output may intentionally over-supply material

The final AI output does not need to be an immutable, exactly-30.000-second finished Reel.

The owner is comfortable with the system returning a stronger **editorial assembly** that may be longer than the requested target if this gives the human editor useful trimming/discard room. Examples discussed:

- requested target ~30 seconds;
- AI may create a ~30-second primary cut plus extra alternate material;
- or AI may create a somewhat longer working cut (e.g. ~45–60 seconds) from which the editor trims;
- safe handles should remain available around selected clips so the editor can shorten/extend without source hunting.

The optimization target is therefore **minimum editor labor**, not exact duration at all costs.

## 24. Owner idea: alternatives for disliked clips

The system should support iterative editorial correction without restarting archive search from scratch.

Example interaction:

> “I like this Reel, but I do not like clip 4. Give me alternatives for that slot.”

The index should be able to return several replacement candidates that satisfy the same semantic/editorial role, ideally with scores and preview thumbnails/ranges.

This implies that retrieval should preserve more than the single winning result. A practical candidate bundle may contain:

- primary choice;
- several alternates;
- why each candidate ranked highly;
- source identity and refined usable range;
- compatibility with the role it is replacing (energy, subject, action, shot length, etc.).

## 25. Owner idea: generate multiple edit variants from one prompt

Because a large archive may contain many valid solutions, the AI may generate multiple distinct edits for the same brief instead of pretending there is one unique best answer.

Examples:

- Variant A: energetic / fast-cut;
- Variant B: elegant / slower pacing;
- Variant C: instructor-forward;
- Variant D: student/group-forward;
- or multiple variants with the same stated style but different source combinations.

The variants should be intentionally diverse, not ten trivial permutations of the same clips.

This can also be used as an editor-assistance strategy: the editor can borrow clip 3 from Variant B to replace clip 3 in Variant A.

## 26. Adobe Premiere feasibility observation for multiple variants

Current Adobe documentation confirms that one Premiere project can contain **one or more sequences**, and multiple sequences can be open as separate timeline tabs. Therefore the concept of delivering several alternative Reel timelines inside one editing project/work package is technically plausible.

Premiere also supports nested sequences and automatically created duplicate sequences in workflows such as Auto Reframe. These are useful interface precedents; they do not yet determine the exact interchange/export implementation for this project.

Current Adobe documentation also exposes Scene Edit Detection, which can add cut points, subclips or markers at detected scene changes. This independently reinforces the value of retaining scene/shot boundaries as first-class editorial metadata.

## 27. Existing commercial precedent: scoring + AI curation + NLE handoff

OpusClip publicly advertises a combination of:

- AI clip curation;
- natural-language/co-pilot clipping;
- a “virality score” for candidate short clips;
- automatic reframing;
- export to Adobe Premiere for further editing.

This is useful product-pattern evidence: the owner’s ideas of scoring candidate clips, generating AI-selected shorts, and handing the result to a human editor in Premiere are not unusual or inherently impractical.

It is **not** evidence that OpusClip’s scoring methodology is correct for ballet/dance footage, nor that virality should become this project’s objective function. The project’s scoring should remain archive/editorial-task specific and evidence-preserving.

## 28. Music integration preference

The owner already has paid music-library subscriptions and expects music search/selection to be integrated later. Music availability is therefore not perceived as the main bottleneck.

Current product priority remains:

1. find the right source moments;
2. select high-quality/editable ranges;
3. assemble coherent alternatives;
4. later fit timing/cuts to music where useful.

Music search/provider integration should remain a separate subsystem so it does not distort the first retrieval-quality benchmark.

## 29. Additional quality ideas emerging from the current direction

The following ideas were added as design candidates, not approved requirements:

### 29.1 Multi-axis scoring instead of one opaque score

Store separate scores and explain the final rank. Example:

```text
semantic_match        0.91
technical_quality     0.86
aesthetic_quality     0.82
action_completeness   0.94
transition_safety     0.99
vertical_cropability  0.77
editorial_usability   0.90
```

A UI may later display an easy 0–100 composite, but the system retains the components.

### 29.2 Role-aware selection

A Reel brief can be decomposed into editorial roles, e.g. opening hook, group action, instructor appearance, close detail, high-energy movement, ending image. Candidate clips can then be selected for roles rather than simply taking the globally highest semantic scores.

### 29.3 Diversity penalty

Do not return five nearly identical shots from the same source merely because they all score highly. Penalize near-duplicates and encourage variation across shot, movement, people arrangement and source video.

### 29.4 Alternate-candidate cache

When a primary clip is chosen, preserve a shortlist of strong alternates so an editor can replace it instantly without re-running expensive archive analysis.

### 29.5 Edit-confidence vs semantic-confidence

Keep “I am confident this depicts ballet” separate from “I am confident this 3.2-second range is a clean edit.” These are different judgments.

### 29.6 Safe handles

For every proposed edit-ready range, retain a wider source-native handle range when available. This reduces editor friction and avoids re-searching the original source just to extend a clip by half a second.

### 29.7 Vertical-crop suitability

Because the output target often includes Instagram Reels, score whether the important action/subjects can survive a 9:16 crop. Adobe’s Auto Reframe is an example of an editing-stage tool that follows action, but the index can still store cropability as a candidate-selection attribute.

## 30. Current refined product concept

The desired system is moving from “semantic video search” toward an **AI editorial assistant over a persistent archive**.

A likely interaction is:

> “Create an energetic, aesthetic Reel showing children doing ballet, with the instructor appearing occasionally.”

The system should be able to:

1. interpret the brief;
2. retrieve many semantically relevant moments;
3. use tags/metadata and intrinsic quality scores to rerank them;
4. preserve shot boundaries and action completeness;
5. refine the best candidates to source-native usable in/out ranges with handles;
6. build one or more coherent timeline variants;
7. attach alternative candidates to weak/replaceable slots;
8. optionally select/fit music in a later stage;
9. deliver a preview plus editable timeline/project interchange;
10. let a human editor replace, trim or reorder clips with minimal source-search work.

## 31. What is currently considered weak or misleading

- One universal quality score with no component explanation.
- Choosing only one candidate per semantic request and discarding useful alternates.
- Treating a beautiful isolated frame as proof that the surrounding movement is edit-ready.
- Forcing exact requested duration if doing so causes poor cuts.
- Optimizing search latency ahead of retrieval/edit quality.
- Generating many “variants” that are merely trivial permutations of the same clips.
- Treating automatically generated tags/quality judgments as measured fact.

## 32. Six-cycle refinement — second pass

### Cycle 1 — retrieval
Semantic relevance alone cannot choose the best source among repeated movements. Add intrinsic quality and editability evidence.

### Cycle 2 — scoring
Do not collapse quality too early. Preserve component scores and derive task-specific composite ranking at query time.

### Cycle 3 — temporal/editorial
Score windows/ranges as well as frames. Action completeness and clean in/out matter more than a single pretty image.

### Cycle 4 — human-in-the-loop
The best automation target is not necessarily a final post-ready Reel; it is a high-quality rough cut plus alternates that minimizes human search and assembly work.

### Cycle 5 — variant generation
The archive may support several equally valid creative solutions. Generate intentionally diverse sequences and preserve alternates per slot.

### Cycle 6 — interoperability
Prefer outputs that remain linked to immutable source identities and measured ranges, so Premiere or another NLE can adjust them without losing provenance.

## 33. Current open design questions

Still unresolved:

- exact controlled tag vocabulary versus free tags/captions;
- exact quality-score dimensions and calibration;
- whether scoring is frame, window, shot or all three;
- how many alternates per selected slot;
- how many full edit variants to generate by default;
- whether the first benchmark should include 9:16 cropability and music-fit scoring;
- whether the primary handoff target should be Premiere, OTIO/interchange, or a provider-neutral edit-plan first;
- exact policy for over-length working cuts versus target-duration cuts;
- model/provider choices for action understanding, quality assessment and aesthetic scoring.

## 34. External observations added in this part

- Adobe Premiere: projects support multiple sequences; Scene Edit Detection can create cuts/subclips/markers; Auto Reframe can duplicate and reframe sequences for social formats.
- DOVER: separates technical and aesthetic video-quality assessment, supporting a multidimensional quality concept.
- OpusClip: public product precedent for AI clip curation, clip scoring, natural-language selection and Premiere export.

These are reference observations only. No external dependency, model download, provider call, or implementation is authorized by this brainstorm.
