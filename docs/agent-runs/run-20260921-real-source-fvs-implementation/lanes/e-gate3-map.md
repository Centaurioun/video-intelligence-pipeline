# Lane e-gate3-map — Gate-3 Task 5 interface map

## Handoff

- Run: `run-20260921-real-source-fvs-implementation`
- Lane: `e-gate3-map`
- Mode: `REVIEW_ONLY` (no implementation, media, provider, model, or dependency activity)
- Effective executor: `gpt-5.6-luna`, reasoning `medium`
- Base/HEAD at preflight: `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- Worktree: `/Users/yusuf/.codex/worktrees/real-fvs-e-gate3-map/video-intelligence-pipeline`
- Branch: `agent/run-20260921-real-source-fvs-implementation/e-gate3-map`

## Preflight

`git status --short --branch` reported the expected lane branch with no tracked or
untracked changes. `git rev-parse HEAD` and `git log -1` both identified
`b1784038e3f5a3e648ce5c8d5470c41fd286e2a9` (`docs: record final pilot synchronization`).
No package installation, subprocess media probe, provider request, model download,
or real-media access was performed.

Authority read for this map:

- approved design: `20e7630b67901783a299b6f0168b3ac494caa0f6`
- corrected implementation plan: `cc55653ecfe5130997c94561ecb352ea36200a7d`
- implementation packet: `1cd71d61038b3a80cde49241714a8b412c397d44`
- repository Gate-3 source at the frozen base: `src/gate3/{editorial,plan,placement,timeline,mapping,refinement}.py`

## Task 5 construction map

The implementation should own `src/vip_fvs/real_plan.py` and expose the packet's
interfaces:

```text
to_gate3_editorial_decision(decision: HumanDecisionArtifact)
    -> gate3.editorial.EditorialDecision
build_real_edit_plan(bundle: ReviewBundle, decision: HumanDecisionArtifact,
                     *, plan_id: str, plan_revision: int)
    -> RealPlanArtifacts
```

`RealPlanArtifacts` must retain the typed plan, typed placement, focused
`SourceTimelineMapping`, both mapping/placement digests, and the projected Gate-3
decision. The plan and placement/mapping should be persisted together by later CLI
work; a preview consumer must not reconstruct authority from a placement ID alone.

### 1. Editorial projection

Current constructor (`src/gate3/editorial.py`):

```python
EditorialDecision(
    decision_id: str,
    principal_kind: str,
    principal_ref: str,
    decided_on_refinement: str,
    decided_on_revision: int,
    decision_class: str,
    rationale: str,
    options_considered: list = [],
    presentation_manifest_ref: str | None = None,
    accepted_sub_interval_ref: str | None = None,
    requested_modification: str | None = None,
    fixture_scope: str | None = None,
)
```

Projection is ACCEPT-only. Set `principal_kind="human"`, preserve the decision ID,
human `principal_ref`, rationale, decision class, refinement ID, target plan
revision, and any options/manifest/sub-interval references permitted by the
validated artifact. Do not project REJECT or MODIFY into a plan. The constructor
rejects non-human/`SYNTHETIC_HUMAN`, empty rationale, and classes outside
`ACCEPT|REJECT|MODIFY`; Task 5 should fail closed before calling it for an invalid
decision.

Important distinction: `real_authority_eligible` is only a declaration-level check
(`principal_kind == "human"`, no fixture scope, non-fixture principal reference).
`principal_authority_evidence` is currently always `None`; a bare human reference
does not supply authority evidence. Do not fabricate this property. Consequently,
the resulting REAL plan can be structurally valid but must remain
`export_eligible == False`.

### 2. Focused mapping record (not `gate3.mapping.MappingArtifact`)

The current Gate-3 mapping hop enum is:

```text
source_pts_to_frame
frame_to_proxy
proxy_to_timeline
timeline_to_rendered
```

There is no direct `source_pts_to_timeline` hop. Do not extend the enum or force a
fake multi-hop artifact for this FVS. `SourceTimelineMapping` is an intentionally
separate focused record with the plan-packet fields:

```text
mapping_id, source_refinement_id,
source_timebase_num, source_timebase_den,
source_start_pts, source_end_pts,
timeline_domain, offset_ticks, scale_num, scale_den,
record_digest
```

Its v1 invariants are exact and direct:

- source and timeline `TimeBase` are identical positive rational values;
- `source_start_pts` and `source_end_pts` are measured source-PTS integer bounds,
  with `end > start` and half-open semantics;
- `offset_ticks == -source_start_pts`, `scale_num == 1`, `scale_den == 1`;
- `timeline_tick = source_pts - source_start_pts`;
- canonical digest covers the complete mapping record (with the digest field
  excluded only for preimage calculation, then inserted);
- mapping references the reviewed refinement ID and cannot substitute a semantic
  seconds interval or a changed source digest/pin.

The Gate-3 `MappingArtifact` constructor itself additionally requires
`artifact_type="mapping_artifact"`, a recognized hop/method, nonempty provenance
(`digest`, `parents`, `retention`, `availability`, `producer_attempt_id`), integer
validated samples, and internally recomputable exactness. Those constraints are
useful evidence for why the focused FVS record must stay distinct; they are not a
reason to alter Gate-3 mapping core.

### 3. Timeline domain and placement

`TimeBase(num, den)` (`src/gate3/rational.py`) requires positive integers and
normalizes only through its validation; `TimelineDomain(domain_id, time_base,
domain_name="timeline_time")` is the explicit coordinate owner. Construct a new
domain for the plan using the source timebase, with a stable plan/run-local domain
ID. `TimelinePlacement` takes:

```python
TimelinePlacement(
    placement_id, plan_id, plan_revision,
    source_interval_ref, editorial_decision_ref,
    track, order_index,
    timeline_start_ticks, timeline_end_ticks,
    mapping_artifact_ref, timeline_domain,
    playback_speed="1.0", transition="HARD_CUT",
    endpoint_semantics="half_open",
)
```

Required refs (`source_interval_ref`, `editorial_decision_ref`,
`mapping_artifact_ref`) must be nonempty; `order_index` must be present; end must
be strictly greater than start; only the initial speed/transition/half-open
semantics are admitted. Task 5 must construct exactly one placement with
`track="V1"`, `order_index=0`, `timeline_start_ticks=0`, and
`timeline_end_ticks=source_end_pts - source_start_pts`. The placement's mapping
ref is the mapping ID (while `RealPlanArtifacts` retains its digest separately).

`validate_placement_set` is called by `EditPlanRevision.__post_init__`; it checks
same-track interval overlap in the full typed placement objects and rejects
non-comparable timeline domains. Keep the typed placement in the plan's internal
`placements` list. `EditPlanRevision.to_record()` projects placements to placement
ID strings only for the emitted Gate-3 record; supplying bare IDs internally would
make overlap validation vacuous.

### 4. REAL plan constructor and authority pins

`EditPlanRevision` takes:

```python
EditPlanRevision(
    plan_id, plan_revision, placements,
    pinned_refinements, pinned_decisions,
    source_revision_ids=[], supersedes=None,
    derived_from_refs=[], plan_scope="REAL",
    policy_decision_ref=None, prior_revision=None,
    pinned_evidence_digests={},
)
```

For a first v1 plan, pass `plan_scope="REAL"`, one typed placement, one
`pinned_refinements` entry keyed by the exact refinement ID, one projected
`EditorialDecision` under the same key, and `source_revision_ids` containing the
non-empty refinement `source_revision_id`. Pass
`pinned_evidence_digests={refinement_id: refinement["evidence_digest"]}`.
Leave `policy_decision_ref` absent/`None`: a fabricated production policy or
principal-authority evidence would violate the contract. `supersedes` and
`prior_revision` apply only when making a later plan revision, and `supersedes`
must be the prior plan's lowercase digest.

`__post_init__` enforces the load-bearing constraints: each refinement must be a
mapping and `is_binding_eligible(refinement)` must be true; its
`refinement_id` must equal the pin key; REAL refinements must declare a nonempty
source revision listed in `source_revision_ids`; the pinned decision must be an
`EditorialDecision` naming the same refinement and a revision between 1 and the
plan revision; and the pinned evidence digest must exactly match the refinement's
`evidence_digest`. A semantic `semantic_seconds` record, a structural-only
refinement, a source digest substitution, or missing evidence pin must be rejected
before construction. The Gate-3 binding predicate requires byte-bound, measured
source evidence, not merely a declared `binding_eligible` flag.

The resulting plan should have `export_plan_structurally_valid == True` when all
shape checks pass, `real_authority_eligible == True` from the REAL scope, and
`export_eligible == False` because no evidence-backed principal authority exists.
Do not add `principal_authority_evidence` to make the final property change.

## Acceptance and non-authority boundaries

Task 5 accepts only a validated ACCEPT decision bound to the sealed bundle's exact
record/dependency/source/refinement/evidence identities. It creates no plan for
REJECT or MODIFY, does not mutate the ReviewBundle, does not upgrade MATCHED
semantic evidence, and never derives frame accuracy from nominal FPS, seconds, or
decode-order timestamps. It must remain local/synthetic-fixture-tested only; no
real source, provider, model download, production export, or Gate promotion is
authorized by this lane.

## Verdict

`READY_FOR_TASK_5_IMPLEMENTATION`: the existing constructors support the approved
one-clip REAL bridge without changes to Gate-3 core. The only new authority surface
needed is the focused `SourceTimelineMapping`; preserve all source-native PTS,
binding-eligibility, exact digest, human-decision, and export-ineligible constraints
above.
