# Lane D — Render artifact / QC boundary (G3-WP1)

**Run:** `run-20260913-gate3-wp1-architecture`
**Lane:** `d-render-qc-boundary`
**Mode:** READ-ONLY (no files written by the child; this memo is persisted by the root controller)
**Base binding:** controller `HEAD` = `1d3a89bb21d9a3785458c80e10667e8e46e647cb`; canonical contracts blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; authority ref `origin/main` = `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Disposition:** `INTEGRATED` (evidence accepted into the G3-WP1 synthesis; not a design approval)

## Verdict

A renderer-neutral render/QC boundary is designable now without any shared-contract edit, but it is
only **partially** separable from the temporal model (~4 of 10 elements are hard-dependent, 6 concrete
decisions returned to that lane). Synthetic verification at M3 can legitimately cover **MEASURED plus
deterministic MATCHED technical QC only**; all `VISUALLY_OBSERVED` / `AUDIO_OBSERVED` /
`EDITORIAL_INFERENCE` QC remains `NOT_OBSERVED` and can never be self-certified by a synthetic pass.

Tools observed (presence/version only, nothing executed): ffmpeg 9.0.1, ffprobe 9.0.1.

## 1. Renderer-neutral seam

One narrow bidirectional `render_adapter` boundary, defined entirely in plan-core domain types.

**Crossing adapter-ward (read-only, fully resolved):** immutable `plan_revision_id` + digest; resolved
timeline (ordered clips, each with `source_revision_id`, `stream_index`, refined source interval,
timeline rational placement, explicit speed/transition records); explicit transform records each
declaring its coordinate space; `render_profile` (preview|final, geometry, declared output time-base/rate
policy, container/codec *policy*); the `policy_decision_ref` authorizing that artifact class; an opaque
`adapter_hints` blob the core never interprets.

**Crossing core-ward:** render artifact identity record; the mapping artifact; deterministic probe
measurements of the produced bytes; adapter identity (`adapter_id`, tool name/version/build, full
effective configuration digest, runtime observations, explicit `capability_deviations[]`); producer
attempt id.

**Must NOT cross:** renderer-specific filter graphs / OTIO schema / Premiere project structures as
*canonical* plan content (only inside the opaque `adapter_hints` blob); semantic candidate windows as cut
authority (only editorially-selected refined ranges cross); provider/model identity or confidence as a
plan-core requirement; any reinterpretation of the policy decision or evidence class; source bytes opened
writable; any assertion class other than `MEASURED` about the adapter's own output.

Neutrality test: every crossing type is a plan-core type and adapter-specific data is opaque-tagged, so a
first adapter can be `ffmpeg-synthetic-v0` (explicitly a reversible candidate, not a frozen dependency)
and be substituted later without changing plan-core meaning.

## 2. Render provenance (plan revision → render artifact)

First-class `Derived artifact` per `CANONICAL_CONTRACTS.md` §1: `artifact_id`; `artifact_type =
rendered_output`; content digest algorithm + digest + byte_count; parents = exact `plan_revision_id` +
digest + `source_revision_ids[]`; `producer_attempt_id`; `render_profile_id` + revision; `render_kind
= preview|final`; adapter identity block; `mapping_artifact_ref`; output technical measurement assertion
refs (MEASURED, from a separate deterministic probe); declared output coordinate basis (frame origin,
time base/rate, endpoint semantics, CFR/VFR declaration); `policy_decision_ref`; retention/availability/
tombstone; explicitly listed `NOT_OBSERVED` fields; `declared_determinism_scope`.

Composition with §6: the render is a Stage attempt in a run; the run manifest names exact input plan
revision and source revisions, policy decisions, profile/config digests, tool/runtime observations,
attempt ids and output digests; `producer_attempt_id` is the join. The idempotency key is content-derived
(plan_revision_digest + render_profile_digest + adapter_configuration_digest + ordered source_revision_ids)
and separate from `attempt_id`; retries are new attempts and "current" artifact is a rebuildable
projection. **Proposal:** require `declared_determinism_scope` rather than claiming blanket byte-identical
rebuild, because encoder muxing metadata/timestamps can differ. On parent expiry retain the authorized
tombstone/digest and record "exact rebuildability unavailable".

## 3. Mapping artifact (rendered output → timeline → source)

A distinct Derived artifact with its own id/digest/parents/producer, mutually cross-referenced with the
render artifact: `mapping_artifact_id`+digest+type; parents = rendered artifact digest + plan revision +
source revisions; `producer_attempt_id` MUST equal the render attempt; `mapping_form = affine |
piecewise_segments`; `from_domain = rendered_output` with declared frame origin, output time base/rate,
half-open endpoint semantics, CFR/VFR declaration; ordered `segments[]` each with rendered interval,
timeline interval (rational), source ref (revision, stream, interval), intra-segment relation (identity or
affine offset+scale), originating clip/transform id; `cut_boundaries[]`; `frame_disposition[]` for
dropped/duplicated output frames with reason; derivation method + named deterministic tool + inputs;
coverage/precision/uncertainty; a `reconstruction` flag that is false for the original.

**Affine vs piecewise rule (proposed):** piecewise by construction; affine permitted ONLY as a declared
degenerate case (single segment, single source/stream, constant speed, CFR both sides, zero
drops/duplicates). Assuming affine without `mapping_form` declaring it is invalid. Never derive source
frames from seconds × nominal FPS.

**Cut boundaries:** discontinuous at every cut; segments half-open and consecutive with distinct
out/in coordinates; a coordinate exactly on a boundary resolves by the half-open rule, and a *cut* query
must return both sides, never an interpolated blend.

**Dropped/duplicated frames:** rendered frames are the coordinate basis and must be enumerated; a dropped
output frame query returns `NOT_OBSERVED`, never nearest-neighbour interpolation; duplicates resolve to
the same source interval and must be flagged; CFR↔VFR conversion declares its rule and records per-frame
disposition.

**Proof-of-actual-mapping (structural, not prose):** (1) mutual exact binding — mapping's parent is the
exact rendered digest and `producer_attempt_id` equals the render's, with the render record carrying
`mapping_artifact_ref`; a mismatch invalidates the mapping for that artifact; (2) run-manifest join under
the same attempt; (3) derivation record naming the deterministic method/tool emitted during the render
attempt, not reconstructed; (4) explicit `reconstruction` marker so a post-hoc rebuild is a different,
lower-authority artifact; (5) optional independent corroboration as separate `MATCHED` evidence. Residual
adapter honesty cannot be eliminated by the mapping alone — only by that independent check — and must be
stated as an assumption.

## 4. QC evidence model — structural anti-promotion mechanism

Layered and structural, not policy prose:

1. **Producer-type admissibility gate.** The §2 envelope's `producer` enum is
   `human | deterministic_tool | model | comparison_method`; the contract fixes an admissibility matrix:
   only `deterministic_tool` may set `MEASURED`; only `comparison_method` may set `MATCHED`;
   `model`/`human` may set `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE` only. A violating
   record is **invalid at record validation**.
2. **Derivation requirement.** `MEASURED` additionally requires a derivation block (named tool + exact
   command/config digest + input artifact digest + the named byte/stream the number came from +
   recomputable formula). A confidence score has no such chain and therefore **cannot fill the shape**.
3. **Separate field.** Model/QC confidence lives in `model_confidence`, outside the `evidence_class`
   enum; no assignment path maps a score into `evidence_class`.
4. **Immutability/supersession.** `evidence_class` is fixed at creation and is not mutable; any
   reclassification is a NEW assertion whose producer must itself be admissible, so review acceptance can
   never promote a class in place (§2).
5. **Replay.** `MEASURED` must be independently recomputable from the named inputs by a different
   deterministic tool; a score is not.

## 5. QC table

| QC check | May emit | Must never emit | Tech/Editorial | Synth-verifiable | Anti-promotion |
| --- | --- | --- | --- | --- | --- |
| T1 container/stream/codec presence | MEASURED | VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE | Technical | Yes | producer gate + derivation |
| T2 output geometry W×H/SAR/DAR/aspect | MEASURED | MATCHED, EDITORIAL_INFERENCE | Technical | Yes | producer gate + derivation |
| T3 output duration/frame count/rate + CFR/VFR declaration | MEASURED | EDITORIAL_INFERENCE | Technical | Yes | derivation; rate measured, not inferred from plan |
| T4 decode integrity / truncation | MEASURED | VISUALLY_OBSERVED | Technical | Yes | derivation |
| T5 black/frozen-frame detector vs declared threshold | MEASURED | VISUALLY_OBSERVED, EDITORIAL_INFERENCE | Technical | Yes | derivation; threshold is declared config |
| T6 audio stream presence + R128 loudness/true-peak/silence span | MEASURED | AUDIO_OBSERVED | Technical | Yes | derivation; measured loudness ≠ heard content |
| T7 mapping↔artifact digest + attempt binding, plan digest match | MEASURED | MATCHED | Technical | Yes | digest recomputation |
| T8 rendered segment ↔ plan clip correspondence | MATCHED | MEASURED, EDITORIAL_INFERENCE | Technical | Yes | only comparison_method emits MATCHED |
| T9 output coord → timeline → source PTS resolution in coverage | MEASURED | VISUALLY_OBSERVED | Technical | Yes | derivation names exact mapping digest |
| T10 out-of-coverage / dropped / duplicated output frames | MEASURED (enumeration) | MATCHED-as-pass, MEASURED-as-continuity | Technical | Yes | missing frame is NOT_OBSERVED; interpolation prohibited |
| T11 caption/subtitle stream timestamps + text bytes | MEASURED | AUDIO_OBSERVED (transcript truth), VISUALLY_OBSERVED | Technical | Yes | derivation |
| T12 cut landing: output cut instant vs declared source PTS | MATCHED | MEASURED-as-semantic-correctness | Technical (boundary position only) | Yes | relation class; semantic correctness is separate editorial assertion |
| V1 subject/limb clipped in identified rendered frame | VISUALLY_OBSERVED | MEASURED, MATCHED | Visual | **No** (AI QC prohibited at M3; human only) | sample manifest + coverage limit |
| V2 visible jump/overlap/legibility in identified frames | VISUALLY_OBSERVED | MEASURED | Visual | **No** | sample manifest; coverage limit |
| A1 speech presence / dialogue intelligibility by listening | AUDIO_OBSERVED | MEASURED, VISUALLY_OBSERVED | Audio | **No** (ASR prohibited; human listening only) | channel + coverage required |
| E1 hook strength / pacing / repetition / ending quality | EDITORIAL_INFERENCE | MEASURED, MATCHED, VISUALLY_OBSERVED | Editorial | **No** | recommendation producers class-capped |
| E2 crop/composition acceptability | EDITORIAL_INFERENCE (may cite VISUALLY_OBSERVED) | MEASURED | Editorial | **No** | observation and judgment are separate assertions |
| X1 any model/provider "QC score" or confidence | NOT AN EVIDENCE CLASS (`model_confidence` provenance) | all five classes | n/a | n/a | score sits outside `evidence_class`; no assignment path exists |

## 6. Technical vs editorial QC

**Technical QC** = deterministic, replayable from named bytes/stream + tool identity + configuration
digest, independently recomputable; synthetic-verifiable because fixtures publish ground truth. Emits
`MEASURED`, and `MATCHED` for genuine relations. **Only this layer can be self-certified by a synthetic
pass at M3.**

**Editorial QC** = preference/recommendation/rubric score/interpretation linked to inputs. Emits
`EDITORIAL_INFERENCE`, may cite `VISUALLY_OBSERVED`/`AUDIO_OBSERVED`; never `MEASURED`, never
`MATCHED`-as-proof. Because AI QC, ASR, subject detection and caption engines are prohibited in this
gate and the only permitted verification surface is synthetic, the editorial layer and V/A rows remain
`NOT_OBSERVED` for the whole current frontier. This is a **definitional exclusion, not a scheduling gap**.

Composition with §3 `edit_qc_status`: the shared contract is epoch-immutable, so the technical/editorial
scope distinction MUST NOT be added to §3 by this gate. **Proposed:** the Gate-3 QC report carries an
explicit `qc_scope = technical | editorial`, and a §3 `PASS` is meaningful only read together with that
scope; a technical-only `PASS` never satisfies an editorial gate.

## 7. Synthetic round trip (proposed scope — nothing rendered)

Minimum scope: two deterministic synthetic fixtures with *different declared time bases* (one CFR, one
VFR), a few seconds each, each carrying a known frame-indexed pattern; one synthetic edit-plan revision
with ≥2 clips from ≥2 sources, exactly one cut boundary, one deliberate speed change, and one deliberate
CFR/VFR conversion forcing a drop/duplicate event; one adapter attempt producing one `rendered_output`
and its co-emitted `mapping_artifact`; technical QC only (MEASURED probe, MEASURED mapping-binding/digest
checks, MATCHED plan↔render correspondence, and a full mapping round trip from output frame → timeline →
source PTS/frame compared against the fixture's known pattern).

**Licensed claim:** "For the declared synthetic fixture set only, the render seam, artifact provenance,
mapping artifact, and evidence-class separation behave as specified, and measured outputs agree with the
fixtures' declared ground truth."

**Does NOT license:** authorization to edit/render/export protected or archive media; any Gate-3 maturity
promotion beyond synthetic; any editorial `PASS`; selection of FFmpeg or OTIO/Premiere as production or
permanent renderer; real-media frame accuracy; generalization of the mapping to arbitrary VFR media; any
AI/model QC claim.

## 8. Dependencies on the temporal model

**Hard dependencies:** (H1) source interval representation — PTS vs frame, rational time base, frame
origin, half-open/inclusive semantics, stream index, decode-vs-presentation order; (H2) representation of
VFR sources and permitted frame-list forms; (H3) refinement eligibility rules for
`source_pts`/`source_frame` and the semantics of the §4 `mapping_artifact_ref` slot; (H4) timeline
coordinate definition incl. transition/overlap effect on duration; (H5) whether a preview render is
`rendered_output` or `proxy_time`.

**Separable:** (S1) QC admissibility matrix + producer gate; (S2) technical/editorial split + `qc_scope`
composition; (S3) render artifact provenance field list; (S4) adapter seam shape except the coordinate
types crossing it; (S5) synthetic fixture scope.

**Decisions requested from the temporal lane:** (a) half-open vs inclusive; (b) VFR per-frame list
representation; (c) whether `rendered_output` reuses the identical §4 envelope shape or a variant;
(d) transition/overlap duration semantics; (e) speed ramp as transform vs first-class piecewise segment;
(f) whether one mapping contract covers both `proxy_time` and `rendered_output`.

## 9. Unresolved — needs human decision

1. How to express technical-vs-editorial scope without editing epoch-immutable §3 — (a) Gate-3-local
   `qc_scope` field [recommended]; (b) propose a new contract epoch; (c) leave implicit. Risk: a technical
   `PASS` misread as editorial approval.
2. Mapping artifact separate vs embedded. Risk: retention/verification coupling.
3. Preview render as `rendered_output` vs `proxy_time`. Risk: preview silently promoted to final evidence.
4. Byte-identical rebuild required, or is a declared determinism scope sufficient for §6? Risk:
   over-claimed rebuildability.
5. Is post-hoc mapping reconstruction ever permitted, under what authority/class? Risk: plausible
   reconstruction substitutes for the actual mapping.
6. Speed change as transform vs piecewise segment; do transitions/overlaps (a dissolve has no single
   source) need a third mapping class? Risk: mapping undefined exactly at transition regions.
7. Must the first synthetic adapter be a pure in-repo deterministic generator to avoid freezing FFmpeg,
   or is a synthetic FFmpeg path acceptable as a labelled reversible candidate? Risk: FFmpeg becomes a de
   facto permanent dependency by convenience.
8. Confirm `AUDIO_OBSERVED` coverage stays `NOT_OBSERVED` for this frontier rather than approximated.
   Risk: an unmeasured acoustical claim enters the ledger.

## 10. What the child could not verify

No render/transcode/round trip executed (prohibited). FFmpeg determinism/byte-reproducibility
`NOT_VERIFIED`. "Edit round trips" remains `NOT_OBSERVED` (ASTRA §22). OTIO/Premiere round-trip precision
unverified. Whether §3 can express QC scope is a contract-owner question. No sibling Gate-3 design
artifact existed to reconcile against at the time of the lane.
