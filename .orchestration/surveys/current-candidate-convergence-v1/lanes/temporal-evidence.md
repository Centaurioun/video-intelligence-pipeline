# Temporal and evidence convergence survey

**Lane:** `TEMPORAL-EVIDENCE`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
**Branch:** `survey/ccv1-temporal-evidence`
**Scope:** read-only comparison of current Gate-0, persistent local semantic index, VIP-FVS, and Gate-3 temporal/evidence contracts and implementations. No product behavior was changed.

## Finding

The candidates converge on a sound authority pipeline, with two seams needing explicit normalization in any merged design:

1. **Semantic locator is not a technical boundary.** Persistent-index / VIP-FVS results are candidate or match evidence; source-native deterministic measurement/refinement alone may emit binding `source_pts` or `source_frame` coordinates, and human editorial decision remains separate.
2. **Temporal-domain vocabulary is not fully aligned.** Canonical contracts and Gate-3 use lowercase domains including `semantic_seconds`, `source_pts`, and `source_frame`. Gate-0's machine schema uses uppercase `SOURCE_PTS`, `NORMALIZED_PTS`, `TIMELINE`, `TECHNICAL_WINDOW`, while its label builder defaults to `SOURCE_PTS` and `precision="semantic-interval"`. That combination is ambiguous unless the label's actual coordinate basis and precision are supplied explicitly. Treat this as an integration contract seam; the static evidence here does not establish a runtime failure.

The five assertion classes are already consistent in the canonical contract and FVS report validator: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is status/availability only. Do not use retrieval rank/score or human acceptance to upgrade a class.

## Candidate comparison

| Candidate / lineage | Temporal representation and evidence | Convergence / distinction |
| --- | --- | --- |
| Gate-0 diagnostic retrieval | Exact rational technical windows and sampled source PTS/frame provenance; semantic matching is a benchmark relation against blinded gold labels. Spec says semantic seconds map from normalized PTS + declared time base and window bounds; this is coordinate mapping for scoring, not frame-accurate/edit authority. | Shares typed intervals, provenance, coverage, and the no-nominal-FPS rule. Its four-second windows / 2-FPS sample targets serve evaluation and representation coverage, not FVS retrieval-time cut selection. |
| Persistent local semantic index (experiment lineage) | One-pass decode binds sampled pixels to observed source-native PTS from the same decode; stores PTS, time base, readable time and thumbnail with vector result. Semantic query match remains candidate evidence. | Supplies the indexed locator used by VIP-FVS. It is adjacent to, and may feed, source refinement; its sampled PTS is evidence for that sampled frame, not an interval endpoint oracle for nearby semantic action. |
| VIP-FVS retrieval + refinement | Retrieval adapter emits `semantic_seconds`, `MATCHED`, `binding_eligible=false`; refinement checks selected-stream observed frame PTS and exact equivalent time base, then emits half-open `source_pts`; measured refinement is revalidated and digest-bound before publication. | Strongest end-to-end convergence surface. Retrieval identity/locator is a hard input to bind a candidate to the correct source and perform refinement, but semantic seconds/rank/score must not determine the measured interval. |
| Gate-3 source-native refinement/editorial lineage | Precision tokens distinguish `semantic-window`, `source-pts`, `source-frame`, timeline, and rendered output. Binding requires byte-backed remeasurement; source PTS and presentation ordinal are separate domains; editorial decision precedes plan use. | Downstream authority boundary and adjacent consumer of the measured refinement. It shares temporal primitives with VIP-FVS but Gate-3's ISO-BMFF measurement/byte authority is a distinct implementation and must not be collapsed into ffprobe-based evidence by vocabulary alone. |

## Dependency classification

- **Hard dependency:** source revision identity/digest, selected stream, locator-to-source binding, exact time base, and observed source PTS are required to bind/refine a candidate. If any is absent or mismatched, retain `NOT_OBSERVED`/refusal rather than inventing seconds or endpoints.
- **Hard authority ordering:** semantic candidate → measured source-native refinement → explicit human editorial decision → plan/placement. No transition upgrades the earlier assertion class. A model timestamp is not a frame-accurate cut; a measured frame/PTS does not prove the semantic event starts/ends there.
- **Adjacency:** Gate-0 temporal windows and evaluation metrics can inform sampling/localization benchmarks, but they are not runtime prerequisites for VIP-FVS refinement. Persistent index sampling is a locator producer; Gate-3 byte-bound remeasurement is a separate authority route. Evidence taxonomy is a shared contract, not a dependency on any one candidate implementation.

## Specific seams / conflict risks

1. **Domain enum case and set differ.** `docs/architecture/CANONICAL_CONTRACTS.md:90-113` defines lowercase domains, including `semantic_seconds`, `source_pts`, `source_frame`, `timeline_time`, and `rendered_output`. `schemas/gate0/gold_events.json:1` constrains labels to uppercase `SOURCE_PTS|NORMALIZED_PTS|TIMELINE|TECHNICAL_WINDOW`; `schemas/vip_fvs/review_bundle.json:46-52` uses lowercase `semantic_seconds` and `source_pts`. A shared merged schema needs an explicit mapping/versioned enum decision, not a silent case conversion.
2. **Gate-0 gold-label defaults can contradict intent.** `src/gate0/labels.py:57-66` defaults evidence to `VISUALLY_OBSERVED`, time domain to `SOURCE_PTS`, time base to `1/1`, and precision to `semantic-interval`. Gold labels are human content observations, but their coordinate system depends on the annotation process. Require explicit coordinate metadata or document the actual convention before deriving cross-candidate matches. Do not infer from defaults that the label was frame/PTS measured.
3. **Locator PTS is weaker than measured PTS despite shared integer shape.** `src/vip_fvs/refinement_adapter.py:52-77` preserves retrieval PTS/time-base alongside a `semantic_seconds` locator and marks it `MATCHED`/not eligible. `src/vip_fvs/real_source_service.py:237-265` separately requires exact time-base equality and membership in selected-stream frame-presentation PTS before constructing `[pts,next_pts)`; that separation is load-bearing. Ensure downstream consumers never treat the preserved retrieval PTS field itself as measured merely because it is an integer.
4. **One-pass sample timing precision.** `experiments/persistent_local_index/media.py:137-175` obtains showinfo `pts_time` and image from one decode, then reconstructs integer PTS via float round-trip with the probed source time base. This is good same-frame binding and avoids `seconds × nominal FPS`; it is not equivalent to Gate-3's later byte-bound remeasurement. Preserve the distinction in any common evidence envelope.

## Evidence references

- Canonical evidence classes and typed interval/authority rules: `docs/architecture/CANONICAL_CONTRACTS.md:43-69`, `:88-113`.
- Gate-0 approved interval, sample-target and matching rules: `docs/implementation-spec-v1.1.md:111-119`, `:321-328`, `:340-356`; exact rational sampling implementation: `src/gate0/temporal.py:25-52`, `:93-147`.
- Gate-0 annotation serialization and schema enum: `src/gate0/labels.py:57-66`; `schemas/gate0/gold_events.json:1`.
- Persistent index same-frame pixels/PTS invariant and exact time-base round-trip: `experiments/persistent_local_index/media.py:9-19`, `:120-176`; terminal lineage states semantic retrieval is not an edit boundary: `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-terminal-implementation.md:83-94`.
- VIP-FVS retrieval candidate typing: `src/vip_fvs/refinement_adapter.py:48-85`; coarse candidate stays non-binding: `src/vip_fvs/real_source_service.py:130-139`.
- VIP-FVS measured endpoint checks: `src/vip_fvs/real_source_service.py:191-234`, `:237-265`, `:407-443`; bundle schema's separated semantic candidate/source-PTS refinement: `schemas/vip_fvs/review_bundle.json:46-52`.
- Gate-3 precision/domain map and byte-bound refinement: `src/gate3/temporal.py:1-18`, `src/gate3/refinement.py:1-23`, `:56-117`.
- Current workflow chain and non-promotion limits: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:160-172`, `:226-245`.

## Handoff recommendation

Keep the canonical typed-interval/evidence envelope as the shared semantic contract. Make each adapter declare both its original coordinate domain and any mapping artifact; never normalize candidate semantic seconds into source PTS by numeric casting. Resolve the Gate-0 label domain/default precision ambiguity before using Gate-0 gold annotations as shared interval fixtures. Preserve source PTS/frame and frame-ordinal domains separately, and preserve evidence class through review/refinement. The essential dependency is identity-bound locator → independent source-native measurement; benchmark windows and editorial choices are adjacent stages with their own evidence and authority.
