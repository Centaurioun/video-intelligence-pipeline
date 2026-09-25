# Root G Design V2 — Final Coordinator Adjudication

**Date:** 2026-09-25  
**Scope:** design adjudication only  
**Repository basis:** fresh GitHub verification after the user returned `ROOT G — CORRECTED DESIGN V2`

```
STATUS=ROOT_G_DESIGN_V2_READY_FOR_EXPLICIT_OWNER_APPROVAL
ARCHITECTURE_CLASSIFICATION=BOUNDED

OWNER_APPROVAL_OBSERVED=NO
SPEC_WRITING_AUTHORIZED=false
IMPLEMENTATION_PLAN_AUTHORIZED=false
IMPLEMENTATION_AUTHORIZED=false

ADMIN_NORMALIZATION_V1=VERIFIED_REMOTE_DURABLE
ADMIN_NORMALIZATION_V1_HEAD=5e638ae816293a49891810af8d49246c92a95545
THREE_EXISTING_FIXTURE_PATH_AMENDMENT=STILL_REQUIRED
```

## 1. Fresh repository anchors

Verified during this adjudication:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root G `=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root D `=332bce40bae94a636d32e02f82b8467d8ae41645`;
- bootstrap/admin `=5e638ae816293a49891810af8d49246c92a95545`;
- Root-G product target blobs remain stable.

The first admin normalization is valid and preserved. It allocates only the two new Root-G tests and grants no implementation authority.

## 2. V2 accepted design

The following design is accepted as technically coherent and bounded, subject to the coordinator clarifications in §3 and explicit owner approval.

### Revision authority

1. A newly supplied HumanDecisionArtifact used to construct revision N must project to `decided_on_revision == N`.
2. Revision 1 accepts no prior revision.
3. Revision N>1 requires the immediate same-plan N-1 predecessor.
4. Revision N>1 construction routes through existing `gate3.plan.new_revision`.
5. An older-target decision may exist only through prior-plan lineage; it may not be supplied as the new authority for N.
6. The REAL plan record must preserve `supersedes` and `derived_from_refs` across save/load.
7. Current CLI remains unchanged; an N>1 request that cannot supply a prior plan fails closed.

### Temporal authority

1. A locator PTS is not interpreted as an exact source tick until its `timebase_num/timebase_den` is structurally valid and exactly rationally equivalent to the measured probe timebase.
2. Comparison uses exact integer arithmetic only; no float, nominal FPS, or seconds×FPS inference.
3. Exact endpoint candidates come only from selected-stream frame/presentation evidence.
4. Packet PTS is corroborative/diagnostic only and cannot independently create an endpoint.
5. Top-level injected `pts_ticks` never confers REAL exact-endpoint authority.
6. The frame presentation alias order is `best_effort_timestamp -> pts -> pkt_pts`; the first valid lossless integer value is used. Invalid earlier aliases do not mask a later valid alias.
7. Duplicate frame presentation observations remain evidence; candidate coordinate selection does not erase their existence.
8. The already-produced authoritative Gate-3 refinement timebase is checked against probe timebase before ReviewBundle publication.
9. No second container parser is introduced.

### Fixture/test impact

The exact contemplated Root-G test set is five paths:

New:

- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
- `tests/vip_fvs/unit/test_real_plan_revision_binding.py`

Existing purpose-limited fixture updates:

- `tests/vip_fvs/integration/test_real_source_prepare.py`
- `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
- `tests/vip_fvs/integration/test_real_preview_cli.py`

No other `tests/vip_fvs/**` path is implied.

The three existing files still require an additive exact-path owner/admin amendment before implementation may edit them.

### Public interface delta

Accepted and explicitly recorded:

```
id=G-REALPLAN-LINEAGE-INPUT-1
type=BACKWARD_COMPATIBLE_PUBLIC_INTERFACE_EXTENSION
surface=vip_fvs.real_plan.build_real_edit_plan
change=optional keyword-only prior_revision input + N>1 lineage semantics
existing_revision1_callers=SOURCE_COMPATIBLE
cli=UNCHANGED_AND_FAILS_CLOSED_FOR_N_GT_1
```

## 3. Coordinator clarification — close the remaining `prior_revision` ambiguity

The V2 report leaves the input shape open between `EditPlanRevision`, `RealPlanArtifacts`, or a path-loaded representation.

That ambiguity is unnecessary.

The design is frozen as:

```python
prior_revision: EditPlanRevision | None = None
```

for `build_real_edit_plan`.

Rules:

- `RealPlanArtifacts` is **not** a second accepted parameter type.
- A caller holding `RealPlanArtifacts` passes `artifacts.plan`.
- A caller loading a sealed prior REAL plan passes `load_real_plan(path).plan`.
- Root G does not add a path parameter and does not widen CLI.
- `gate3.plan.new_revision` receives an `EditPlanRevision`, matching its actual existing contract.

This is the narrowest type-compatible design and avoids a union input that adds no authority or capability.

## 4. Coordinator correction — loaded revision can extend the chain

The V2 report's open problem claiming that a freshly loaded revision N cannot be advanced to N+1 without also supplying its predecessor is **rejected**.

Once Root G correctly restores `supersedes` and `derived_from_refs` when loading revision N, the loaded `EditPlanRevision` itself is the immediate predecessor needed for N+1.

Current `gate3.plan.new_revision(prev,...)` consumes:

- `prev.plan_id`;
- `prev.plan_revision`;
- `prev.digest`;
- `prev.source_revision_ids`;
- `prev.plan_scope`;
- `prev.policy_decision_ref`;
- `prev.pinned_evidence_digests`.

It does not require `prev.prior_revision`.

Therefore:

```
LOAD_THEN_EXTEND_RULE:
  prior = load_real_plan(path).plan
  build_real_edit_plan(..., plan_revision=prior.plan_revision + 1, prior_revision=prior)
  -> permitted if every other authority predicate passes
```

No predecessor-of-predecessor object is required merely to advance one revision.

This correction eliminates the V2 "chain extension after load" open problem.

## 5. Remaining non-design prerequisite

The only authority prerequisite newly blocking later Root-G implementation is the exact-path admin amendment for the three existing fixtures.

The already-durable v1 normalization must remain unchanged and historical.

The additive amendment must:

- cover only the three exact existing fixture paths;
- be purpose-limited to Root-G SearchHit/frame-presentation fixture alignment;
- preserve Root D historical provenance;
- transfer no other `tests/vip_fvs/**` path;
- preserve `implementation_authorized=false` until a separate implementation authorization.

Use the already-created continuation prompt:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/outputs/04_ADMIN_AUTHORITY_NORMALIZATION_REVISED_PROMPT.md`

## 6. Owner-approval disposition

No further Root-G brainstorming/design-correction turn is required before owner review.

The design can now move to:

```
EXPLICIT_OWNER_DESIGN_APPROVAL
-> SPEC
-> IMPLEMENTATION PLAN
-> OWNER REVIEW OF PLAN
-> SEPARATE IMPLEMENTATION AUTHORIZATION
-> TDD IMPLEMENTATION
```

Spec/plan work may be prepared in parallel with the additive admin amendment **only after the owner explicitly approves this design**. Any implementation plan must carry the admin amendment as an execution precondition if it is not yet durable.

Implementation remains unauthorized.

## 7. Final status

```
G_Q1=DESIGN_CLOSED
G_Q2=DESIGN_CLOSED
G_Q3=DESIGN_CLOSED_WITH_PENDING_ADMIN_EXACT_PATH_AMENDMENT
PUBLIC_INTERFACE_DELTA=RECORDED
PRIOR_REVISION_TYPE=EditPlanRevision_OR_NONE
LOAD_THEN_EXTEND=SUPPORTED_BY_DESIGN

FRESH_REPLACEMENT_ROOT_G=NO
ANOTHER_DESIGN_CORRECTION_TURN=NO

NEXT_ACTION=EXPLICIT_OWNER_APPROVAL_PLUS_SPEC_PLAN_AUTHORIZATION
IMPLEMENTATION_AUTHORIZED=false
```
