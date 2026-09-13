# Lane G — Pre-Astra editing/QC design-evidence extraction (G3-WP1)

**Run:** `run-20260913-gate3-wp1-architecture`
**Lane:** `g-pre-astra-evidence`
**Mode:** READ-ONLY (child wrote nothing; memo persisted by the root controller)
**Base binding:** controller `HEAD` = `1d3a89bb21d9a3785458c80e10667e8e46e647cb`; canonical contracts blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; authority ref `origin/main` = `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Target artifact:** `docs/research/pre-astra/07-editing-qc.md` (833 lines), blob `ed1e362adbafb90a87ad054f1e0c8e95bf113c99`, identical at `origin/main`
**Disposition:** `INTEGRATED` (conflicts accepted into the G3-WP1 synthesis)

## Verdict

Usable as Gate-3 design evidence for temporal/edit-plan/QC **framing only**, under strict limits: it
self-declares as Phase-0.5 research, carries no canonical authority, re-opens questions
`CANONICAL_CONTRACTS.md` already settles, and contains **≥5 hard conflicts**. Where it differs,
`CANONICAL_CONTRACTS.md` and ASTRA §9/§16/§18/§21 win.

## Document status (self-declared)

- L5 "**Phase:** 0.5 research / pre-implementation audit"
- L7 "**Decision state:** Proposed constraints and contract; not an implementation approval"
- L11–15 "does not add a renderer, an OTIO adapter, an Premiere integration, an AI-QC provider, or a media-processing implementation"
- L208–209 "This is a contract proposal for architecture review, not a frozen production schema."

**Labeling hazard:** the document calls itself a "contract", but it is **not**
`docs/architecture/CANONICAL_CONTRACTS.md`. `docs/INDEX.md` L66–67 files it under "Architecture
provenance and challenge history"; `AGENTS.md` item 2 does not list it as current handoff.

## Consistent with canonical (selected)

Plan-first renderer-independent edit stage (L19); semantic analysis proposes but never authorizes a cut
(L21); versioned plan preserves identity/ranges/placement/crop/captions/audio/provenance (L22–23);
deterministic refinement required before any OTIO/Premiere export is valid and frame/PTS stay
`NOT_OBSERVED` until it ran (L24–26); each timeline clip keeps an independent source reference and
evidence trail (L27–29); preview ≠ final and cannot silently become frame-accurate evidence (L33–35);
AI QC runs on an immutable rendered artifact and revision never overwrites (L36–39); refined source range
is `MEASURED` with source timebase, frame/PTS method and source hash (L106); "A candidate decimal is not
allowed to masquerade as a measured PTS" (L331–332); "A renderer's output timestamp must not be copied
backward and presented as the source cut" (L367–369); Gates D1–D5 block "final" status (L448–500); QC
issue timestamps are rendered-output samples not source cuts (L668–687); finite loop bounds (L691–709);
10 PoC acceptance gates incl. "No fabricated sub-second precision appears" (L735–756); §12 what-not-to-
build-yet (L784–795) is consistent with ASTRA §21.

## Temporal / VFR / PTS extraction (highest-value, literal)

- L359–365 precision labels: `semantic-window` / `source-frame` / `source-pts` / `timeline-rational` /
  `rendered-output-frame`.
- L367–369 "Only a deterministic operation on the identified source revision may promote
  `semantic-window` to `source-frame` or `source-pts`."
- L371–379 must-freeze-before-implementation list: "source timebase representation and rational
  arithmetic; frame-number origin and whether in/out are half-open or inclusive; how VFR sources are
  represented; how an end PTS is chosen when a decoder exposes decode-order and presentation-order
  differences; how timeline positions are mapped to source PTS; what “duration” means when a transition
  overlaps adjacent clips."
- L381–382 "Until those choices are frozen, a decimal timestamp should be treated as a human-readable
  label only."
- L333–334 "`in < out` must be validated in the source's timebase. Out-of-bounds, negative,
  non-decodable, or missing ranges block export."
- L335–336 "Source coordinates, timeline coordinates, and rendered-output coordinates must be named and
  recorded separately."
- L337–339 "A source hash mismatch blocks automatic reuse of a refined range."
- L462–467 (Gate D2) "VFR and decode/presentation-order behavior have not been collapsed into an
  unqualified floating-point second."
- L743–744 (gate 5) "A fixture with VFR or non-integer source timing either resolves through the
  declared timebase contract or is explicitly blocked."
- L146–148 "The observed MoviePy write path forces `fps=30`. This is a renderer choice, not evidence
  that the source is 30 fps or that frame boundaries were preserved."
- **ABSENT:** the literal rule "seconds × FPS" never appears; **no `stream_index` field anywhere**
  (canonical §4 requires it); PTS "origin" as *selected stream presentation origin* is never stated —
  only "frame-number origin" (L374).

## Editorial boundary finding — present but ambiguous/incomplete

Present: L21 "Semantic analysis proposes candidate windows. It does not authorize a cut."; L425–426 "A
clip longer than the requested range must not be silently trimmed from a semantic timestamp. It needs
deterministic refinement or human approval."; L700–702 "A crop or cut issue observed by a model is a
proposal until the plan is regenerated and the result is reviewed."; L703–705 "Editorial-inference
issues should normally require human approval".

**Defect:** the boundary is **not** a required gate between refinement and plan consumption — the
selection step is "human/automated selection" (L45), the state machine goes
`RANGE_REFINED -> PLAN_VALIDATED` with no human editorial gate (L713–725), and trimming may rely on
"deterministic refinement **or** human approval" (L425–426). See C1.

## QC extraction

Named checks: `MEASURED` = output duration, dimensions, stream presence, decode failure, black-frame
detector, frame/sample manifest, loudness (L631); `MATCHED` = render clip maps to source ID/range,
duplicate relation, source revision match (L632); `VISUALLY_OBSERVED` = face/hand/foot crop, visible jump
cut, text overlap, subject lost, visible shake (L633); `EDITORIAL_INFERENCE` = weak hook, repetition,
emotional value, style, weak ending (L634).

Discipline is strong in prose — L113–116 "A confidence score is not a replacement for an evidence
class"; L636–638 "the pipeline should derive `MEASURED` fields from deterministic tools". It **never**
lets a model/QC score become measured evidence.

**Defects:** (a) lists only four classes and **omits `AUDIO_OBSERVED`** (L113, L629–634) while naming
"loudness measurement" as `MEASURED`; (b) L636 "An AI model **may propose the evidence class**" — a
class-laundering seam; (c) illustrative JSON labels all-null fields `MEASURED` (L266, L290).

## Tool-commitment finding — candidates, not frozen, with slot-level over-commitment

Candidate treatment is explicit: L58 "The final renderer remains reversible."; L202–204 "Option A does
not mandate FFmpeg or Premiere as the final renderer."; L587–588 "That is a useful hypothesis, not a
frozen dependency"; L601–602 select default only after fixture benchmark; L776 keeps "FFmpeg-only final
render versus OTIO/Premiere handoff" reversible; §12 does not authorize an OTIO/Premiere exporter or a
final FFmpeg graph. video2reel and Recurser treatments match ASTRA §16 rows.

**Over-commitment flag:** memo 07 elevates OTIO/Premiere from an OPTIONAL interchange candidate to a
gate/step in the preferred PoC path (L25, L52, L198, Gate D5 L490–497). **Under-commitment flag:** it
re-opens ASTRA's settled FFmpeg `WRAP` disposition by keeping the final-renderer choice reversible (L776).
No provider/model is frozen (L795).

## Conflicts

- **C1 (CRITICAL — ordering).** Doc permits "human/automated selection" (L45) with no human gate between
  `RANGE_REFINED` and `PLAN_VALIDATED` (L713–725), and trimming via "deterministic refinement or human
  approval" (L425–426). Canonical `CANONICAL_CONTRACTS.md` §4 L113: "A human editorial decision is
  separately required before a later edit plan consumes a refined range"; ASTRA §9 L105 "only human
  editorial decision selects it for a later plan"; ASTRA §18 L217–218 places the human editorial decision
  between refinement and the versioned edit plan. **Consequence:** adopting memo 07's pipeline verbatim
  permits an automated selection to consume a refined range with no human editorial decision, violating
  the canonical Gate-3 ordering. Gate 3 must insert the human editorial gate explicitly.
- **C2 (class set).** Doc retains only four classes (L113, L629–634). Canonical §2 L63 adds
  `AUDIO_OBSERVED`; ASTRA §4 L57 "Audio had no class. Add AUDIO_OBSERVED". **Consequence:** a
  loudness/ASR QC finding has no legal class in memo 07. Gate 3 must bind audio QC to `AUDIO_OBSERVED`,
  not fold it into `MEASURED`.
- **C3 (class laundering).** Doc's JSON labels all-null technical fields `"evidence_class": "MEASURED"`
  (L260–266) and an all-null `refined_source` with `"precision": "NOT_OBSERVED"` also `MEASURED`
  (L283–290). Canonical §2 L66 "A null field has no assertion class." **Consequence:** the example
  teaches class laundering and must not be copied into any Gate-3 schema or fixture. (Also recorded in
  `cross-critiques/06-global-consistency.md` L249–253.)
- **C4 (laundering seam).** Doc: "An AI model may propose the evidence class" (L636). Canonical §2 L50
  fixes `producer = human | deterministic_tool | model | comparison_method` with class/authority
  separation; ASTRA §7 L87–89 "A measured timestamp does not measure an action". **Consequence:** Gate 3
  must derive class from producer, not accept a model's proposed class.
- **C5 (status vocabulary).** Doc proposes `SOURCE_RESOLVED`, `PLAN_VALIDATED`, `PREVIEW_RENDERED`,
  `PREVIEW_REVIEWED`, `FINAL_RENDERED`, `QC_REPORTED`, `APPROVED`, `ERROR` (L713–725). Canonical §3 L80
  fixes `edit_qc_status` = `DRAFT`, `REFINED`, `REVIEWED`, `RENDERED`, `PASS`, `REVISE`, `BLOCKED`.
  **Consequence:** Gate 3 must map onto the canonical enum, not adopt memo 07's names. (Also
  `cross-critiques/06-global-consistency.md` L187–197.)
- **C6 (renderer ranking).** Doc makes an OTIO/Premiere/FFmpeg adapter a gated export target and a step
  of the preferred PoC pipeline (L25, L52, L198, L490–497). ASTRA §16 L201 ranks the OTIO/Premiere layer
  `OPTIONAL` (Gate-3 interchange candidate); §16 L186 fixes FFmpeg/ffprobe as `WRAP`; §21 L244 lists
  "OTIO/Premiere/export/rendering, Reel planner, AI QC" under WHAT NOT TO BUILD YET. **Consequence:**
  Gate 3 must treat the interchange adapter as OPTIONAL, FFmpeg/ffprobe as `WRAP`, and must not let Gate
  D5 make an OTIO/Premiere exporter a mandatory preflight.
- **C7 (missing policy gate — safety).** Doc's Gate D1 requires "Source path/drive identity resolves to
  an accessible file" (L450) with no policy/dispatch check in §4–§6 or §12. Canonical §5 L127–142
  requires a discovery authorization before bytes are read and an effective `ALLOW` policy decision
  before any non-discovery artifact (including proxy creation) or egress; ASTRA §10 L109–116 repeats it.
  **Consequence:** memo 07 would have Gate 3 read protected media at Gate D1 without the policy gate.
  Gate 3 must carry the policy gate and stay on synthetic fixtures.
- **C8 (re-litigation).** Doc presents VFR representation, frame-origin/half-open semantics and end-PTS
  choice as OPEN items to freeze before implementation (L371–379). Canonical §4 L101–105 already decides
  them (half-open `[start,end)`; never `seconds × FPS` for VFR), and ASTRA §9 L100–105 settles
  refinement eligibility. **Consequence:** Gate 3 must adopt the settled invariants as given and freeze
  only what canonical leaves open. Note the exact "seconds × FPS" rule and the `stream_index` field are
  absent from memo 07 entirely.
- **C9 (candidate class).** Doc hardcodes the illustrative candidate as `"evidence_class":
  "VISUALLY_OBSERVED"` (L275–281) while §5.1 permits candidates from "query match, manual selection,
  editorial role, or revision reason" (L420–422). Canonical §2 L62 restricts `VISUALLY_OBSERVED` to
  content claims grounded in identified frames/video. **Consequence:** transcript/vector/human-selected
  candidates would be mislabeled as visual frame observation; class must attach per-assertion with
  `modality`/`temporal_basis`.
- **C10 (record-type gap).** Doc makes "The edit plan and evidence ledger" the "durable project
  boundary" (L58–60) and the plan "Immutable, versioned" (L109). Canonical's authoritative record set is
  §1 L24–36; "edit plan" and "evidence ledger" are **not among them**. **Consequence:** Gate 3 needs an
  explicit mapping from plan/plan-revision/ledger to canonical record types (immutability, supersession,
  tombstone) before any plan artifact is treated as authoritative. This is a gap, not a contradiction.
- **C11 (minor, typing).** Illustrative `"duration_sec": 3.0` (L297) and montage diagram durations
  (L391–394) are untyped decimals, lacking the mandatory `time_domain` + `time_base_or_rate` +
  `precision` of canonical §4 L90–99. Illustrative only; the doc itself forbids reading them as measured
  precision (L381–382).

## Still open

**Raised by the doc (L799–815):** (1) rational timebase + interval semantics serving both FFmpeg and
OTIO/Premiere without losing VFR evidence; (2) smallest fixture set exposing source/timeline drift,
transition overlap, crop-trajectory error; (3) preview from a PTS-preserving proxy vs lower-settings
original; (4) crop-safe-area policy for 1/many subjects and fast motion, and when a human must set
keyframes; (5) permitted caption sources and how fabricated/demo captions are prohibited; (6) audio
handling in a cross-source 1–4 s montage; (7) which QC findings may auto-create a revision proposal vs
require human approval; (8) which renderer/export path meets the fixture gates while preserving
relinking/reproducibility. Also doc-left-open by its freeze list (L371–379).

**Not raised by the doc, still needed by Gate-3 architecture:** (9) **mapping artifacts** — canonical §4
L97,103 requires a retained `mapping_artifact_ref`; memo 07 only says coordinates must be "named and
recorded separately" and never defines a mapping artifact's identity/immutability; (10) **plan-versioning
immutability as a canonical record** — no plan-revision ID scheme, no supersession link equivalent to the
assertion `supersedes`/`superseded_by`; (11) **synthetic fixture identifiability** — nothing states how
synthetic/reversible fixtures are labeled and kept distinct from protected real media; (12)
**lease-respecting execution** — no mention of leases, idempotency keys, or stage-attempt identity;
(13) **policy decision at Gate D1** (see C7) and the discovery-authorization distinction; (14)
**retention/tombstone** — no expired-bytes tombstone/digest rule (canonical §1 L29, §6 L167–168);
(15) **no measurable definition of "frame-accurate final edit"** — L500 uses the phrase with no
acceptance criterion; (16) **candidate handoff from Gate-0/Gate-1** — memo 07 never binds "semantic
candidate" to Gate-0 typed windows/query manifest, so the upstream artifact contract for Gate 3 is
undefined; (17) **reviewer identity** — "human approval" is required but no `review_status`/reviewer-ref
record is specified; (18) **budget values** — finite retry/cost/timeout/storage bounds required but no
numbers or owner; (19) **match-relation mapping** — duplicate/match relations are preserved but not
mapped to the canonical Match relation record (§1 L33).

## Evidence hygiene

**Good:** explicit self-scoping (L5–15, L208–209, L642, L733); an evidence-surface table with per-row
states (L67–75); provenance with repo URLs, commit SHAs, capture dates and license caveats (L77–86); the
honesty note L88–90 "No external provider, source media, render, or frame-accuracy claim was run for
this audit. Live behavior, timing accuracy, renderer compatibility, performance, and subject-detection
quality are `NOT_OBSERVED`."

**Unmeasured tool-behavior assertions:** L590–591 "**FFmpeg preview:** likely low overhead and
reproducible…" (hedged); L593–594 "**FFmpeg final:** can be fully automated and reproducible"; L596
"**OTIO/Premiere final:** strong manual editing and review path" — asserted capability, no run; Option A
"gains" (L198) asserted not measured; L184–186 assertion about Recurser's value from static read only.

**Internal tension:** §4.3/§4.4 declares binding invariants (L327 "These invariants should be treated as
architecture gates", L333 "must be validated in the source's timebase") while the very timebase/interval
semantics they depend on remain open at L371–379.

**Timestamp/precision claims canonical would forbid:** none asserted as measured. The doc explicitly
demotes the report's `31.2–35.0` to "semantic, not frame-accurate" (L354–357) and labels the QC `4.2` as
`"rendered-output-sample"` with "intentionally not a frame-accurate source cut" (L684). Two proximity
hazards: the JSON `"evidence_class": "MEASURED"` on all-null fields (C3), and untyped `duration_sec`
decimals (C11).

## What the child could not verify

Did not inspect `external/video2reel/**`, `external/recurser/**`, or their reference-pack notes; did not
read the v1.0 report; read only memo-07-relevant portions of two cross-critiques; did not read
`ASTRA_DECISION_REGISTER.md`, `GATE_0_EXPERIMENT_CONTRACT.md`, `PRE_ASTRA_EVIDENCE_SYNTHESIS.md`, or the
Astra reviewer memos; no runtime/media/renderer/provider/fixture execution; no write or mutation.
