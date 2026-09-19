# Klipa — Deep Reuse Analysis for Video Intelligence Pipeline

Date: 2026-09-19  
Project branch: planning/editorial-reels-quality-v1  
Status: BRAINSTORMING / SOURCE-CODE RESEARCH / NOT AN APPROVED DESIGN / NO IMPLEMENTATION AUTHORIZATION  
Analyzed repository: https://github.com/Centaurioun/klipa  
Analyzed Klipa commit: 887ad5ea8334cc58a2f1b19b5d702efd4cc05bc9 (main; only commit observed at analysis time)

---

## 0. Purpose

The owner requested a deep analysis of Klipa to determine not only whether its GUI is reusable, but whether it already models or implements parts of the larger Video Intelligence Pipeline goal: long-video ingestion, candidate discovery, ranking, vertical clip generation, captions, review, source library, processing queues, export, analytics, editor feedback and low-effort NLE handoff.

This document separates what Klipa actually implements today from what is demo/product copy, what can be reused nearly as-is, what should be adapted, and what must not weaken existing source/provenance/temporal rules.

No implementation is authorized by this document.

---

## 1. Executive conclusion

Klipa is currently NOT a working AI video-clipping engine. It is a polished Next.js/React demo/starter whose UI and mock data describe such a product.

The repository currently contains no implemented video upload backend, FFmpeg/video decode path, Kie.ai request path, Anthropic request path, Supabase persistence path, transcription engine, highlight detector, virality scoring model, vertical reframing engine, real clip renderer, publishing integration, real semantic index, or NLE timeline generator.

However, Klipa is highly useful to our project because it already provides a coherent human-facing editorial workbench concept that aligns closely with the owner’s independently developed requirements.

Favored interpretation:

Video Intelligence Pipeline remains the authoritative local engine.
Klipa becomes the future editor-facing workbench/client.

The pipeline remains responsible for source identity, PTS/timebase, shot structure, embeddings, tags, source-family evidence, quality metrics, candidate refinement, edit plans, render and QC.

Klipa can become the place where a human searches, reviews, compares, replaces, scores, captions, requests variants and exports.

---

## 2. Verified repository reality

Observed stack:

- Next.js 16
- React 19
- Tailwind CSS v4
- Recharts
- Lucide icons
- TypeScript
- next-themes
- custom TR/EN i18n

package.json contains no SDK/library for Kie.ai, Anthropic, Supabase, FFmpeg, background queues, video processing, video upload, or NLE interchange.

One observed commit:
887ad5ea8334cc58a2f1b19b5d702efd4cc05bc9 — Initial commit.

The current code is therefore best understood as a frontend/product prototype, not a mature video-processing backend.

---

## 3. README/product claims versus actual implementation

README and app.config.ts describe:

long video -> AI watches -> strongest moments -> 9:16 clips -> animated captions -> publish/download.

Declared integrations:

- Kie.ai: transcription, vertical reframing, clip rendering
- Anthropic: virality scoring, titles, descriptions, hashtags
- Supabase: videos, clips, publishing queue

Source inspection shows these are integration intentions only.

The auth layer explicitly uses a DEMO BYPASS.
Settings only checks whether environment variables exist.
The marketing Analyze interaction is simulated by a 1.5-second setTimeout.
Candidate clips, scores, durations and timestamps are hard-coded demo values.
The visible clip search is not a real search implementation.
Make clips, export, publish and download surfaces are currently UI only.

Therefore:

VERIFIED REAL CAPABILITY
- frontend rendering
- filters
- clip cards
- caption-style interaction
- theme/i18n
- dashboard/queue visualization

NOT IMPLEMENTED / NOT OBSERVED
- video AI
- video ingest
- transcription
- candidate discovery
- virality scoring
- reframe
- render
- social publishing
- persistence

This truth boundary must remain explicit if Klipa is reused.

---

## 4. Strongest direct reuse: GUI/workbench shell

Klipa already has useful surfaces:

- dark editorial workspace
- responsive sidebar/topbar
- source-video summary
- processing queue
- clip grid
- vertical 9:16 cards
- visible score pills
- duration/source/status display
- caption-style picker
- transcript-word interactions
- metrics tables/charts
- light/dark mode
- live TR/EN switching

Recommendation: reuse the frontend architecture and components while replacing demo data and fake actions with real pipeline read models and commands.

---

## 5. Engine versus Workbench boundary

Recommended conceptual split:

VIDEO INTELLIGENCE PIPELINE — authoritative engine
- immutable source identity
- measured PTS/timebase
- shot/scene structure
- dense semantic samples
- temporal/action representation
- tags/descriptions
- source-family relations
- quality/editability scores
- refined candidate ranges
- versioned edit plans
- render/QC evidence

KLIPA-DERIVED WORKBENCH — human interface
- search prompt
- candidate browsing
- side-by-side comparison
- clip replacement
- sequence variants
- caption styling
- crop previews
- editor feedback
- project status
- export requests

The UI should never become authority for exact timing or source identity.

---

## 6. ClipCard as Editorial Candidate Card

Current ClipCard already shows score, duration, title, source, caption, status/views and a 9:16 visual stage.

It can evolve into an editorial candidate card with:

- preview thumbnail or micro-preview
- source
- source-family badge
- shot id
- proposed in/out
- duration
- semantic relevance
- technical quality
- aesthetic quality
- movement completeness
- clean-cut suitability
- vertical-crop suitability
- overall editorial score
- number of alternatives

This is one of the strongest near-direct reuse components.

---

## 7. One visible score is useful; one backend score is not enough

Klipa’s 0–100 virality score is a good UX idea because it is easy to understand.

For our system the backend should preserve multiple dimensions, for example:

- semantic relevance
- technical quality
- aesthetic quality
- action completeness
- clean-cut suitability
- vertical-crop suitability
- novelty/diversity

A task-specific overall score can be derived for sorting.

Example:
An energetic Reels task can weight motion and novelty more heavily.
An elegant ballet task can weight composition and action completeness more heavily.
An instructor-focused task can weight instructor visibility/interactions.

The same archive index can support different rankings without re-indexing.

---

## 8. Candidate alternatives drawer

The owner previously described:
“I don’t like clip 3; give me alternatives.”

Klipa’s card/detail design is a natural place for:

- primary candidate
- same-event alternate
- different-performance alternate
- same-source wider/narrower range
- native vertical derivative
- source-family alternate version

This is strategically important because the editor should not have to restart archive search when one slot is rejected.

---

## 9. Multiple sequence variants

The same project can contain:

- Primary / Best Overall
- Energetic
- Elegant
- Instructor-heavy
- Student/group-heavy
- 30-second social cut
- 45–60-second extended editor cut

These should be versioned edit plans/sequences rather than ten unrelated rendered files.

Klipa can display variants as tabs/cards while the engine preserves exact source ranges.

---

## 10. Source-video library is conceptually present but actually missing

app.config.ts declares a Videos navigation route, but the analyzed tree contains no app/(app)/videos/page.tsx.

The dashboard only contains a demo source list.

A real Source Library page should combine lessons from Klipa, Video Hub App and Video Duplicate Finder:

- thumbnail / filmstrip
- canonical source SHA-256
- paths/locations
- local/cloud availability
- duration/resolution/orientation
- indexing status
- source-family membership
- master/derivative variants
- shot count
- semantic sample count
- analysis-generation identity
- quality warnings
- decoder problems
- tags/stars/notes
- last indexed time

This is a major missing GUI surface worth building later.

---

## 11. Processing queue is highly reusable

Klipa visually models current processing stage and progress.

For our quality-first multi-day pipeline, stages can become:

- inventory / hashing
- shot detection
- dense frame extraction
- image embeddings
- temporal/video embeddings
- tag/caption generation
- technical quality
- aesthetic/editability quality
- source-family analysis
- index commit
- ready

The queue should be resumable and show per-stage progress.

This maps naturally to VDF-inspired checkpointing and crash quarantine.

---

## 12. Failure states should be visible

Future queue states should include:

- READY
- INDEXING
- PAUSED
- WAITING_FOR_MODEL
- RETRYABLE_FAILURE
- DECODER_BLOCKED
- SOURCE_CHANGED
- SUPERSEDED
- MISSING_SOURCE
- QUALITY_ANALYSIS_PENDING

A poison/corrupt source should remain visible and diagnosable rather than silently disappearing.

---

## 13. Natural-language search should become the central screen

Klipa’s current visible search boxes are decorative.

Our central interaction should be a real editorial prompt such as:

“Create an energetic, aesthetic Reel showing children doing ballet, with the instructor appearing occasionally.”

The UI can show a plain-language interpretation:

- semantic intent: children performing ballet
- preference: energetic, aesthetic
- soft inclusion: instructor occasionally
- diversity: avoid same underlying footage repeatedly
- editing: prefer complete movements and clean boundaries
- output: 9:16, about 30 s

This makes AI behavior inspectable without exposing embedding mathematics.

---

## 14. Results should be grouped, not flat

A flat Top-K list is weak for editorial work.

Prefer grouping by:

- event/movement
- shot
- source family
- creative role
- alternate source version

Example:

EVENT: synchronized group exercise
- best candidate
- alternative performance 1
- alternative performance 2
- same-content vertical derivative

This prevents multiple encodes of the same footage from dominating results.

---

## 15. Klipa’s viral moment types reveal a useful abstraction

The demo uses speech-oriented categories:
hook, peak, quote, list, Q&A, recap.

Those exact labels do not fit ballet/dance well, but the abstraction is useful:
candidate moments have editorial roles.

Performing-arts examples:

- opening hook
- wide establishing shot
- children/group
- instructor
- close detail
- high-energy movement
- jump/leap
- turn/spin
- synchronized sequence
- elegant contrast
- ending/final pose

A Reel planner can fill roles rather than simply selecting the highest similarity scores.

---

## 16. 9:16-first design validates crop suitability as a quality dimension

Klipa visually assumes vertical output.

Our candidate evaluation should therefore include:

- subject centerability
- subject spread
- head/feet safety
- key action survival under 9:16 crop
- need for subject tracking
- whether important dancers leave crop
- availability of a native vertical derivative

The UI could later show side-by-side:
Original 16:9 vs proposed 9:16.

Output ratio is task configuration; the archive index still preserves source geometry.

---

## 17. Aspect-ratio presets are useful

Klipa models 9:16, 1:1 and 4:5.

These can be retained as output targets.

Different target ratios can generate different crop-suitability scores without re-indexing the source.

---

## 18. Captions workspace is valuable but downstream

Klipa’s caption page has:

- style picker
- 9:16 preview
- word-level transcript
- emphasis interaction
- font/color controls

This is useful later, especially for instructor/speech clips.

But captions should remain downstream:

retrieve/select/refine -> assemble timeline -> optional transcription/captions -> style -> render.

Dance-only montage work may not need it.

---

## 19. Distinguish archive content description from social caption

Two different concepts are needed.

Archive content description:
“Young ballet students perform a synchronized movement in front of mirrors while an instructor observes.”

Social caption:
“Watch them own the stage ✨”

Klipa currently emphasizes social captions.
Our index needs content descriptions for search and evidence.

Never conflate them.

---

## 20. Analytics expose a powerful feedback loop

Klipa models:

- views
- retention
- shares
- platform
- score
- caption-style usage

Future system can distinguish:

PREDICTION
- semantic score
- technical quality
- aesthetic quality
- editorial score

HUMAN OUTCOME
- editor accepted/rejected
- replaced clip
- shortened/extended
- changed crop
- reordered

PLATFORM OUTCOME
- views
- retention/completion
- shares/saves
- engagement

These sources should remain separate.

A later preference model can learn from them, but no automatic training is implied now.

---

## 21. Editor feedback should be designed in early

Candidate actions:

- Accept
- Reject
- Replace
- Shorten
- Extend
- Prefer this source
- Bad crop
- Bad movement boundary
- Repetitive
- Wrong subject
- Good shot
- Favorite
- Avoid

Feedback can be collected before any automated retraining exists.

This preserves high-value human preference data.

---

## 22. Klipa’s SourceVideo and Clip data models are too shallow for our authority

Current visible fields are useful for display, but the backend needs more.

A real candidate should reference:

- canonical source SHA-256
- source location(s)
- stream index
- measured in PTS
- measured out PTS
- timebase
- shot id
- source-family relation
- semantic representation version
- refinement method/version
- safe handles
- quality score components
- evidence/provenance
- edit-plan revision

The UI can hide these by default but must not lose them.

---

## 23. Friendly timestamps are display only

Klipa demo uses text timestamps such as 08:14.

For our system the UI can show friendly timestamps, but the engine must carry measured PTS/timebase underneath.

Final edit boundaries must never be sourced from display seconds alone.

---

## 24. Preview plus editable handoff

Klipa emphasizes MP4 output.

Our preferred deliverables are broader:

1. primary preview render
2. extended editor cut
3. alternative edit variants
4. per-slot replacement candidates
5. versioned edit-plan JSON
6. NLE interchange/editable timeline
7. source/provenance manifest

Klipa can become the review surface for these outputs.

---

## 25. Direct social publishing is later convenience, not current core

The hard problem is finding/preparing the right footage.

Direct TikTok/Reels/Shorts publishing should not delay:

- retrieval quality
- source lineage
- edit-ready boundary refinement
- candidate ranking
- editor workflow

Publishing can be a later adapter.

---

## 26. Music belongs to edit-stage orchestration

The owner has paid music-library access.

A future project can include:

- selected/imported track
- mood
- beat/onset analysis
- clip alignment within safe ranges

Video quality/action completeness should not be sacrificed merely to hit beats unless the editor policy allows it.

---

## 27. “Why this clip?” should be visible

Candidate detail can explain:

- strong match to brief
- instructor visible
- movement appears complete
- clean shot boundaries
- strong technical quality
- good 9:16 crop
- distinct from already selected source families

This is much more useful than one unexplained score.

---

## 28. Visual evidence/provenance drawer

The project’s evidence classes can become understandable UI:

Technical
- source SHA verified
- PTS measured
- shot boundary measured

Matched
- source-family relation: DINO/audio

AI observations
- children
- group ballet
- instructor visible

Editorial inference
- strong opening candidate
- good energetic transition

This preserves honesty about measured versus inferred facts.

---

## 29. Real shot/scene timeline can replace Klipa’s decorative waveform

Klipa already contains a timeline-shaped demo.

Future tracks can show:

- shot boundaries
- motion intensity
- semantic hits
- quality curves
- selected ranges
- safe handles

This can become a high-value inspection/editorial refinement interface.

---

## 30. Safe handles should be visible

For a candidate the UI can distinguish:

- entire shot
- safe usable handle range
- recommended in/out
- portion currently used in the edit

This maps directly to the project’s desired edit-ready refinement model.

---

## 31. Source-family UI

Building on VDF research, candidate detail can expose:

Same underlying footage:
- 4K master
- 1080p export
- vertical crop
- published derivative
- partial social clip

The engine can recommend one for the current job while the editor retains override.

---

## 32. Distinguish “same footage” from “similar creative moment”

Two UI buckets:

SAME FOOTAGE
- encode/crop/derivative variants

SIMILAR MOMENT
- different performance/shot satisfying the same creative intent

This distinction is essential for creative diversity.

---

## 33. Add an Editorial Project object

Klipa has source videos and clips but not a strong project abstraction.

Suggested object:

Project: Autumn Ballet Campaign
Brief: energetic children ballet Reel with instructor
Target: Instagram 9:16
Duration: around 30 s
Music: selected/pending
Candidate pool: 84
Sequences: Primary, Extended, Elegant Alt, Energetic Alt
Status: editor review

This separates a reusable long-lived archive index from one creative job.

---

## 34. Preserve candidate pool after first edit

Do not throw away good alternatives.

A project should retain:

- retrieved candidates
- refined candidates
- selected sequence
- unused alternatives
- rejected candidates
- editor feedback

Then “replace clip 3” becomes cheap.

---

## 35. Suggested editorial workflow states

Possible states:

- RETRIEVED
- REFINED
- SHORTLISTED
- IN_PRIMARY_EDIT
- ALTERNATE
- EDITOR_ACCEPTED
- EDITOR_REJECTED
- REPLACED
- FINAL

These are workflow states, not evidence classes.

---

## 36. Useful internal success metrics

Klipa displays “time saved.”

For our actual workflow, measure:

- archive search time avoided
- source-finding time avoided
- rough-cut preparation time avoided
- source-family duplicates suppressed
- editor replacements per Reel
- editor touch time per generated Reel
- refinement adjustment magnitude
- render/QC success

These are more valuable than search latency alone.

---

## 37. Per-stage candidate counts

Future project debugging can show:

- retrieved 240
- source-family collapsed 121
- quality-pass 68
- refined 32
- shortlisted 18
- used 8

This makes it possible to inspect where a good candidate was lost.

---

## 38. Human override is a core requirement

Klipa marketing says “no editor required.”

Our better framing is:

AI performs expensive archive search, candidate sourcing and rough/fine cut preparation.
Human retains control over important editorial decisions.

Correction should be cheaper than regeneration from scratch.

---

## 39. Bilingual infrastructure is directly useful

Klipa’s UI already supports TR/EN with persistent language choice.

This fits the owner well:
- Turkish UI and instructions
- English model-side canonical labels where advantageous
- multilingual natural-language search

The human should not be forced to speak English just because the model performs well in English.

---

## 40. app.config.ts is a good frontend pattern, but not a technical authority store

Centralizing UI/nav/integration metadata is useful.

A future internal configuration could contain UI defaults and feature flags.

But canonical source identity, evidence rules and temporal contracts must remain in the engine/repository authority, not in frontend config.

---

## 41. Demo mode remains useful for frontend development

Retain a clear separation:

EditorialDataSource
- DemoDataSource
- LocalPipelineDataSource

This lets UI development proceed without requiring live archive operations.

But demo records must be unmistakably synthetic and never enter real edit plans.

---

## 42. Missing real source search

The current topbar search is decorative.

Future search scopes can include:

- entire archive
- current project
- current source
- candidate pool
- source families
- user tags/notes

Modes can include:
- natural language
- structured filters
- reference image
- later reference video/clip
- exact tag
- filename/path

---

## 43. Missing explicit AI/user tag layer

Future tags may include:
- ballet
- children
- instructor
- group
- mirror
- studio
- outdoors
- jump
- turn
- static camera
- high motion

Each automatically generated tag should carry source/model/confidence/provenance and allow human override.

---

## 44. Missing exact candidate-local refinement UI

Top candidates should be inspectable around the local source neighborhood:

- preview
- nearby shot boundaries
- candidate center
- proposed in/out
- safe handles
- source-native frame/PTS stepping
- alternate boundaries

This is one of the key differentiators between generic viral-clipping software and our archive-intelligence system.

---

## 45. Missing lightweight multi-clip timeline

Future UI needs at least:

[clip1][clip2][clip3][clip4]

Operations:
- reorder
- replace
- shorten/extend inside safe handles
- lock accepted slot
- choose alternate
- target duration
- music
- preview render

This should reduce, not replace, the final NLE.

---

## 46. “Lock accepted slots” is a high-value new workflow

If editor likes clips 1, 2 and 5 but not 3 and 4:

lock 1,2,5
regenerate/replace only 3,4

This avoids destroying good work while iterating.

---

## 47. “Generate more alternatives” should not re-index

Once the index is rich, asking for five more alternatives should query the existing candidate graph with new diversity/exclusion constraints.

It should not rerun full source analysis.

This is one of the main reasons to invest in a deep high-quality index.

---

## 48. Multiple Reel variants should enforce diversity

If the system generates several versions:
- avoid repeating identical source moments unless requested
- diversify shots/performers
- collapse source-family duplicates
- keep style consistency

This produces genuinely useful variants rather than cosmetic permutations.

---

## 49. Social Cut + Editor Cut

Formalize two related outputs:

SOCIAL CUT
- approximately target duration
- AI’s current best proposed edit

EDITOR CUT
- longer
- more good material
- extra handles
- extra alternates
- easy for human editor to trim

This directly reflects the owner’s earlier idea.

---

## 50. Visual warnings on candidate cards

Compact flags can include:
- blur
- low light
- camera shake
- transition nearby
- difficult vertical crop
- source derivative
- audio mismatch
- action incomplete

The editor can understand why a semantically relevant clip is not top-ranked.

---

## 51. Source-neighborhood preview

For each candidate provide:
- candidate
- 5–10 seconds before
- 5–10 seconds after
- filmstrip/shot strip

This gives validation context without manually scrubbing the full source.

---

## 52. One-click “Open in source”

Editor can jump to original source at the measured candidate position.

This makes retrieval transparent and easy to validate.

---

## 53. NLE package status

Project can show:

- preview render: ready
- edit plan: ready
- NLE export: ready
- source relink: valid
- QC: pass

This connects the workbench to Gate-3-style deliverables.

---

## 54. Local/cloud location display

Future source objects may have:
- local file
- cloud mirror
- proxy
- offline archive

UI can show availability without confusing location with canonical content identity.

---

## 55. Technical master versus task-preferred variant

Show both:

Technical master: 4K landscape MOV
Recommended for this Reel: native 9:16 derivative

One global “best file” is not always the best source for a particular edit.

---

## 56. Benchmark/research UI

The same frontend could accelerate development:

- query
- expected scene
- top results
- rank
- score breakdown
- thumbnail
- human judgment
- before/after model comparison

This may be far easier than reviewing raw JSON benchmark reports.

---

## 57. Model/index generation details can live under Advanced

Editors normally see simple cards.

Advanced drawer can expose:
- semantic generation
- model
- sampling policy
- source-family analyzer
- shot detector
- quality model

Useful for reproducibility and debugging without clutter.

---

## 58. Do not inherit marketing/security/product promises blindly

Klipa contains product promises such as:
- content not used for training
- delete/download anytime
- direct publish
- no watermark

These are marketing/product claims, not verified technical facts for our pipeline.

Do not copy them unless they become governed and true.

---

## 59. Do not adopt Kie.ai simply because Klipa names it

There is no real Kie.ai implementation in the repository to evaluate.

The existing local-first engine and Gate-3 work remain primary.

Kie.ai can be separately researched later if useful.

---

## 60. Do not adopt Anthropic simply because Klipa names it

No Anthropic implementation exists here.

Editorial scoring, tags, descriptions and social copy should remain separable model/provider capabilities.

Selection stays evidence-driven.

---

## 61. Supabase is not needed for the current local-first prototype

Klipa expects Supabase for SaaS auth/data.

Our persistent index already has local storage/SQLite.

For immediate owner use, Supabase would add complexity without solving a measured bottleneck.

A local API or artifact adapter can expose engine data to the frontend.

---

## 62. Suggested future navigation

- Overview
- Archive
- Search
- Projects
- Candidates
- Edits
- Captions
- Jobs
- Settings

Advanced:
- Source Families
- Benchmarks
- Evidence/QC

This better matches the owner’s real workflow than a SaaS/publishing-first navigation.

---

## 63. Suggested Search page

- large natural-language prompt
- optional reference image/clip
- structured filters
- target ratio
- duration/style
- grouped candidate results
- score breakdown
- preview
- Add to Project
- More like this
- Alternatives
- Open source
- Reject/feedback

Likely one of the most important screens.

---

## 64. Suggested Project page

- brief/instructions
- target duration
- aspect ratio
- music
- primary timeline
- alternatives
- candidate pool
- per-slot replacements
- preview
- export MP4
- edit plan
- NLE interchange

This closely matches the owner’s desired final workflow.

---

## 65. Suggested Archive page

Combining Klipa + Video Hub App + VDF:

- video grid/table
- thumbnail/filmstrip
- duration/size/orientation
- status
- tags
- stars/notes
- semantic readiness
- source-family count
- master/derivative
- technical warnings
- generation
- last analyzed
- processing action

This can become the daily archive-management interface.

---

## 66. Suggested Jobs page

- current indexing jobs
- per-stage progress
- MPS/GPU state
- remaining work
- pause/resume
- failure states
- quarantine
- retries
- completed batches

This should be operational, not cosmetic.

---

## 67. Suggested Candidate Compare view

Three or more candidates side-by-side with:

- preview
- source
- time range
- score breakdown
- crop preview
- source family
- quality warnings
- alternatives

One-click selection.

This is likely much more useful than a flat rank list.

---

## 68. Progressive index quality levels — new brainstorm candidate

Klipa’s processing UX combined with the owner’s quality-first preference suggests a non-binary index state.

Possible profiles:

BASIC
- metadata
- thumbnail
- shot map
- sparse semantic samples

EDITORIAL
- dense semantic frames
- quality metrics
- tags
- source families

DEEP
- short-video/action representations
- richer captions/descriptions
- enhanced crop/editability analysis

Important folders could be processed more deeply first.

This is a brainstorm idea, not an approved design.

---

## 69. Reuse classification

TAKE NEARLY AS-IS
- Next.js shell
- sidebar/topbar
- theme system
- TR/EN i18n
- generic cards/buttons/badges
- ClipCard visual language
- dashboard layout
- processing queue visuals
- caption-style picker
- 9:16 preview layout
- generic charts/tables
- settings integration-status pattern

TAKE AND ADAPT
- Clip -> RefinedCandidate/TimelineSlot
- SourceVideo -> real SourceObject
- single score -> multi-axis task score
- viral moment types -> performing-arts editorial roles
- queue -> actual index/render pipeline
- search -> real hybrid archive search
- clips page -> candidate/edit library
- captions -> post-edit caption workflow
- publish/download -> render/NLE/export package
- analytics -> editor feedback + measured platform outcomes
- integration indicators -> real capability/runtime status

LEAVE / DO NOT TREAT AS REAL CAPABILITY
- hard-coded scores
- hard-coded timestamps
- fake analyze timeout
- fake waveform
- fabricated analytics/testimonials
- unimplemented Kie/Anthropic/Supabase claims
- demo auth as production auth
- “no editor required” promise

---

## 70. What Klipa already imagined that the owner independently requested

There is strong conceptual convergence:

- AI finds candidate moments
- visible 0–100 score
- multiple clips from long sources
- 9:16 output
- caption styles
- candidate preview
- source library concept
- processing state
- output/download
- per-clip analytics

We do not need to reinvent the interaction model from scratch.

Our contribution is to make it technically real, archive-scale, source-attributable and frame/PTS-correct.

---

## 71. What Video Intelligence Pipeline already has that Klipa lacks

- immutable source policy
- SHA/content identity
- source-native PTS/timebase
- VFR correctness
- evidence classes
- deterministic temporal refinement
- persistent semantic index
- real local SigLIP retrieval
- target-scale exact-search measurements
- source-lineage/VDF research
- edit-plan/render/QC architecture

Therefore Klipa belongs above the engine rather than replacing it.

---

## 72. Six-cycle refinement

Cycle 1 — Is Klipa a backend to integrate?
No. No real backend/video engine exists.

Refinement: treat it as a frontend/product starter.

Cycle 2 — Is it only GUI and therefore superficial?
No. Its data/interaction model exposes valuable editorial workflow ideas.

Refinement: reuse UI plus product concepts.

Cycle 3 — Should pipeline architecture be rewritten around it?
No.

Refinement: engine remains authority; Klipa is client/workbench.

Cycle 4 — Is one virality score enough?
No.

Refinement: multi-axis explainable editorial scoring, optionally collapsed to one task-specific display score.

Cycle 5 — Should the product eliminate the human editor?
No.

Refinement: AI editorial assistant that minimizes editor work while preserving override and editable outputs.

Cycle 6 — Does Klipa materially save development effort?
Yes.

Refinement: when implementation is authorized, adapting Klipa is likely cheaper than building a new editor UI from scratch.

---

## 73. Combined architecture after Klipa + VDF + current pipeline research

IMMUTABLE SOURCE ARCHIVE
        |
        +-- Editorial Intelligence
        |     shot map
        |     dense frames
        |     temporal windows
        |     embeddings
        |     tags/descriptions
        |     quality/editability
        |
        +-- Source Lineage / VDF
              duplicate relations
              partial matches
              source families
              master/variants

Both feed:
EDITORIAL CANDIDATE GRAPH
        |
semantic + quality + diversity
        |
LOCAL TEMPORAL REFINEMENT
measured source PTS/timebase
        |
VERSIONED EDIT PLAN
        |
        +-- preview/render
        +-- Klipa-derived workbench
              review
              compare
              replace
              variants
              captions
              feedback
              export
        |
        v
Premiere / NLE

---

## 74. Recommended current direction

Use Klipa as a future editorial workbench foundation.

Preserve:
- visual design
- clip cards
- vertical preview
- bilingual UI
- dashboard
- processing queue
- caption interface patterns
- score/status presentation
- analytics surfaces

Replace:
- demo data
- fake processing
- fake scoring
- provider assumptions

with the actual Video Intelligence Pipeline.

The strongest combined direction now is:

Video Intelligence Pipeline engine
+ VDF lineage/source-family arm
+ Klipa-derived editor workbench.

These solve three distinct problems:

1. find and understand footage;
2. identify same underlying footage and best source variants;
3. let a human efficiently review, revise and export the AI-generated edit.

---

## 75. Before any Klipa implementation

Do not immediately merge Klipa into the pipeline.

First define a narrow engine-to-UI interface:

- minimum source/candidate/project read models
- preview addressing
- exact timing representation
- edit-plan revisions
- feedback events
- source-family presentation
- job-progress reporting
- render/export requests
- read-only versus editorial mutations

Only after design approval should implementation planning begin.

---

## 76. Current status and non-claims

VERIFIED
- Klipa current source tree at analyzed commit
- one observed commit
- functional frontend/demo surfaces
- demo-only analysis/data behavior
- absence of implemented video/provider/backend integrations in the analyzed tree

BRAINSTORM / INFERRED
- future workbench role
- archive/search/project/candidate/timeline pages
- feedback learning
- source-family UI
- progressive index levels
- engine/UI interface

NOT AUTHORIZED
- Klipa modification
- pipeline integration
- provider/cloud activation
- real-media execution
- deployment
- Gate promotion

This document is durable research memory only.
