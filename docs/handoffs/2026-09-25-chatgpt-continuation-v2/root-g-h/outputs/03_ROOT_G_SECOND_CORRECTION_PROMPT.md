# DeepSeek Prompt — Root G Second Corrective Design Turn

## TARGET SESSION

Send this to the **same existing DeepSeek Root-G design session** that produced the user-returned corrected design.

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

This is still **design-only**.

---

CONTINUE AS THE EXISTING DEEPSEEK ROOT-G DESIGN CONTROLLER.

Your corrected design materially improved G-Q1/G-Q2, but independent repository review found three concrete closure defects.

Do not restart the whole design.

Perform one bounded corrective turn over the accepted design.

NO IMPLEMENTATION.
NO PRODUCT CODE.
NO TEST EDIT.
NO SPEC.
NO IMPLEMENTATION PLAN.
NO BRANCH/WORKTREE MUTATION.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED MEDIA.
NO GATE PROMOTION.
NO DESTRUCTIVE GIT.

## 1. READ CURRENT REVIEW

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/FINAL_G_H_SYNTHESIS.md`
- `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_CORRECTED_DESIGN_ADJUDICATION.md`

Then independently re-verify current `main`, Root G, Root D and bootstrap/admin refs.

If the target product blobs have changed, return:

`STATUS=ROOT_G_SECOND_CORRECTION_BLOCKED_STALE_TARGET`

and STOP.

## 2. PRESERVE THE ALREADY-ACCEPTED CORE

Do not reopen these unless fresh repository evidence falsifies them:

- newly supplied decision for revision N targets N exactly;
- revision N>1 requires immediate same-plan N-1 lineage;
- Root-D `editorial_plan.py` is the current semantic precedent;
- REAL lineage must survive save/load;
- locator timebase must be validated before locator PTS interpretation;
- locator/probe comparison uses exact rational arithmetic;
- packet PTS cannot independently establish exact presentation endpoints;
- authoritative refinement/probe timebase is checked before ReviewBundle publication using the already-produced measured refinement;
- no second container parser;
- no nominal-FPS or float-seconds reconstruction;
- CLI remains outside Root G and must fail closed for unsupported N>1.

## 3. REQUIRED CORRECTION A — EXISTING FIXTURE IMPACT

Your prior corrected design says missing locator `timebase_num/timebase_den` must fail closed.

That production rule is correct.

But current repository fixtures monkeypatch `retrieve_local_semantic` with hit-shaped objects that contain `pts` while omitting the real `SearchHit` timebase fields.

Fresh repository verification found the successful real-preparation fixtures requiring correction in exactly these files:

1. `tests/vip_fvs/integration/test_real_source_prepare.py`
2. `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
3. `tests/vip_fvs/integration/test_real_preview_cli.py`

Therefore your prior claim that existing tests need no delta/churn is false.

Correct the design as follows:

- Do **not** weaken the production locator-timebase rule.
- Future fixture updates must model the actual retrieval contract:
  - preferably instantiate the actual `SearchHit`, or
  - at minimum supply exact integer `timebase_num/timebase_den` matching the test's intended locator coordinate system.
- Record the three exact existing paths as future Root-G test dependencies.
- They remain **not writable now**.
- They require a higher owner/admin exact-path normalization before any later implementation.
- No other existing `tests/vip_fvs/**` path transfers to G.

The two already-proposed new tests remain:

- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
- `tests/vip_fvs/unit/test_real_plan_revision_binding.py`

Total contemplated Root-G test write set after a future exact owner amendment = exactly five paths.

## 4. REQUIRED CORRECTION B — NO TOP-LEVEL `pts_ticks` REAL ENDPOINT AUTHORITY

Your prior design proposed an open/recommended compatibility fallback in which top-level injected probe `pts_ticks` could supply exact endpoint authority when no frame/packet lists exist.

Remove that proposal.

The governing corrected design says exact endpoint-candidate PTS comes from **frame/presentation evidence**.

Therefore:

- the new authoritative presentation-PTS projection must never use top-level `pts_ticks`;
- top-level `pts_ticks` may remain visible only through the existing broad `_observed_pts` diagnostic/compatibility helper if preserving that helper is useful;
- `_observed_pts` is not exact endpoint authority;
- packet PTS remains corroborative/diagnostic only;
- a real-source preparation path without authoritative frame presentation evidence fails closed;
- do not create a test-only production authority bypass based on payload shape.

Two of the existing successful fixtures above currently rely on top-level `pts_ticks` for the preparation path. Their future exact-path fixture corrections should provide explicit frame presentation records instead.

Do not add `tests/vip_fvs/unit/test_real_source_service.py` to the write set merely because it tests `_observed_pts`; the helper may remain unchanged.

## 5. REQUIRED CORRECTION C — PUBLIC INTERFACE DELTA

Your prior response says:

`PRODUCED_CONTRACT_DELTAS=NONE`

but your own design adds an optional keyword-only `prior_revision` input to exported:

`vip_fvs.real_plan.build_real_edit_plan`

That is a backward-compatible public interface extension.

Record it explicitly, for example:

```
G-REALPLAN-LINEAGE-INPUT-1
TYPE=BACKWARD_COMPATIBLE_PUBLIC_INTERFACE_EXTENSION
SURFACE=vip_fvs.real_plan.build_real_edit_plan
CHANGE=optional keyword-only prior_revision input plus N>1 lineage semantics
REVISION1_EXISTING_CALLERS=SOURCE_COMPATIBLE
CLI=UNCHANGED; N>1 without prior fails closed
```

This delta is within the Root-G reserved `real_plan.py` surface, but it must not be misreported as "no interface change".

Do not infer authority to edit consumers.

## 6. FRAME-FIELD FALLBACK PRECISION

Clarify the frame projection rule.

If using:

`best_effort_timestamp -> pts -> pkt_pts`

state whether the fallback chooses the first **valid lossless integer** presentation value or refuses the frame when an earlier alias is present but malformed.

Preferred bounded rule unless repository authority says otherwise:

- inspect aliases in that order;
- accept the first value that is an exact non-boolean integer or lossless integer string;
- never coerce float/DTS;
- if none is valid, that frame contributes no authoritative presentation tick;
- if no frame yields authoritative presentation PTS, fail closed.

This avoids a malformed optional alias masking a later valid presentation alias without inventing a non-exact conversion.

## 7. RE-RUN THE MINIMUM FALSIFICATION

You do not need another broad six-cycle exercise.

Run one bounded Builder → Critic/Falsifier → Refinement pass over these corrected cases:

1. actual SearchHit with valid locator timebase → normal path;
2. injected hit missing timebase → refuses;
3. each of the three current successful fixtures, unchanged → explain exactly why it would fail after the new rule;
4. same fixtures after hypothetical contract-faithful metadata update → explain why the production rule need not weaken;
5. top-level `pts_ticks` with no frames → cannot confer endpoint authority;
6. frame presentation records present → can supply endpoint candidates;
7. revision-1 caller using old signature → source-compatible;
8. revision-2 caller → new `prior_revision` interface required;
9. current CLI N>1 without prior → fail closed;
10. no unauthorized existing test path is assumed writable.

## 8. REQUIRED OUTPUT

Return:

```
STATUS=ROOT_G_CORRECTED_DESIGN_V2_READY_FOR_OWNER_REVIEW

CURRENT_MAIN_SHA=
CURRENT_ROOT_G_SHA=
CURRENT_ROOT_D_SHA=
CURRENT_ADMIN_SHA=
ADMIN_NORMALIZATION_STATUS=
IMPLEMENTATION_AUTHORIZED=false

ACCEPTED_CORE_PRESERVED=

EXISTING_FIXTURE_IMPACT_CORRECTION=
EXACT_FIVE_FUTURE_TEST_PATHS=
PTS_TICKS_AUTHORITY_RULE=
FRAME_PRESENTATION_FALLBACK_RULE=

PRODUCED_CONTRACT_DELTAS=
G_REALPLAN_LINEAGE_INPUT_DELTA=

UPDATED_OPEN_PROBLEMS=
UPDATED_REJECTED_ALTERNATIVES=
OWNER_ADMIN_AMENDMENT_REQUIRED=

ARCHITECTURE_CLASSIFICATION=BOUNDED
OWNER_APPROVAL_REQUIRED=YES
SPEC_WRITING_AUTHORIZED=false
IMPLEMENTATION_PLAN_AUTHORIZED=false
IMPLEMENTATION_AUTHORIZED=false
```

Do not write repository files in this turn.
Do not implement.
STOP.
