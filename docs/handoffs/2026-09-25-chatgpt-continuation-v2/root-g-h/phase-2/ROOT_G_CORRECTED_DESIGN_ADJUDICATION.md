# Root G Corrected-Design Adjudication — Continuation Coordinator

**Date:** 2026-09-25  
**Reviewed report:** user-supplied `ROOT G — CORRECTED DESIGN (design-correction turn)`  
**Repository basis:** fresh GitHub verification after receiving the report  
**Disposition:** review-only; no Root-G implementation authority

```
STATUS=ROOT_G_CORRECTED_DESIGN_NEEDS_CORRECTION
ROOT_G_IMPLEMENTATION_AUTHORIZED=false
ROOT_G_SPEC_WRITING_AUTHORIZED=false
ROOT_G_PLAN_WRITING_AUTHORIZED=false
ARCHITECTURE_CLASSIFICATION=BOUNDED
```

## 1. Fresh repository verification

Verified current remote refs:

- `main=d3b477db97541d7cd2775e7c42381eb4875de519`
- Root G `=d3b477db97541d7cd2775e7c42381eb4875de519`
- Root D `=332bce40bae94a636d32e02f82b8467d8ae41645`
- bootstrap/admin `=a7778985e69604ddbe5b54830765af6adcd77d42`
- continuation handoff `=525258f00360624a7beb3bf16bf8ccaeb3fd8b13`

The admin normalization is still NOT_OBSERVED on the remote bootstrap branch at this review point.

The report's target-blob/staleness claims remain consistent with the current repository.

## 2. Accepted substantive corrections

The following Root-G corrected-design conclusions are accepted as the right direction:

1. **G-Q1:** the newly supplied decision for revision N must target N exactly; equality alone is insufficient because N>1 also needs immediate prior-plan lineage.
2. Root-D's accepted `editorial_plan.py` is the correct semantic precedent for exact new-decision revision binding + immediate-prior revision semantics.
3. The REAL path has a real lineage round-trip defect: `EditPlanRevision.to_record()` can emit `supersedes` / `derived_from_refs`, while current `real_plan.load_real_plan()` reconstructs neither.
4. **G-Q2 locator seam:** locator `SearchHit.timebase_num/timebase_den` must be validated before locator PTS can be interpreted as an exact source tick.
5. **G-Q2 endpoint role:** packet PTS must not independently become exact presentation-boundary authority.
6. **G-Q2 early cross-check:** use the already-produced authoritative Gate-3 refinement timebase before ReviewBundle publication; do not add a second container parser.
7. No nominal-FPS or float-seconds reconstruction is permitted.

These findings are compatible with current repository code and the prior coordinator synthesis.

## 3. Blocking finding G-R2-1 — existing regression fixtures contradict the new locator-timebase rule

The corrected design requires missing/malformed locator timebase to fail closed.

That rule is correct for the production contract: `SearchHit` already contains `pts`, `timebase_num`, and `timebase_den`, and the retrieval adapter preserves the real `SearchHit` objects.

However, current repository regression fixtures monkeypatch `retrieve_local_semantic` with hit-shaped `SimpleNamespace` objects that contain `pts` but omit `timebase_num/timebase_den`.

Fresh search found exactly these successful real-preparation fixture surfaces:

1. `tests/vip_fvs/integration/test_real_source_prepare.py`
2. `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
3. `tests/vip_fvs/integration/test_real_preview_cli.py`

Therefore an implementation of the report's own `SOURCE_LOCATOR_TIMEBASE_INVALID` rule would make those existing fixtures refuse before their intended assertions.

This falsifies the report's claim that the existing tests require no delta/churn under the recommended encoding.

### Correct root-cause treatment

Do **not** weaken production validation to tolerate missing locator timebase on duck-typed/fake hits. That would turn a test fixture omission into a production authority bypass.

Instead, the three existing fixtures must be updated to satisfy the actual `SearchHit` temporal contract, preferably by constructing a real `SearchHit` or at minimum supplying exact integer `timebase_num/timebase_den`.

Because current Root-G authority makes all existing `tests/vip_fvs/**` read-only and reserves only two new test paths, a higher owner/admin exact-path amendment is required before those three files may be edited.

## 4. Blocking finding G-R2-2 — the proposed `pts_ticks` exact-authority compatibility fallback must be removed

The corrected-design report recommends retaining top-level probe `pts_ticks` as an exact-boundary fixture seam when `frames` and `packets` are absent.

That is inconsistent with the higher corrected design rule:

> authoritative endpoint-candidate PTS come from frame/presentation evidence.

Production `probe_real_source` requests ffprobe `-show_frames -show_packets`; top-level `pts_ticks` is not a production ffprobe field. A synthetic injected payload must not gain REAL exact-boundary authority merely because its shape happens to omit production frame records.

The need for this compatibility fallback was driven by existing fixtures. Once the two affected successful fixtures are corrected to contain frame presentation records, there is no justified reason to retain top-level `pts_ticks` as exact REAL endpoint authority.

Required correction:

- keep `_observed_pts` unchanged if needed as a diagnostic/compatibility helper;
- the **new authoritative presentation-PTS projection must never use top-level `pts_ticks`**;
- successful generated-real fixtures that currently depend on top-level `pts_ticks` must use explicit frame presentation records instead;
- packet PTS remains corroborative/diagnostic only.

This is not a request to edit `tests/vip_fvs/unit/test_real_source_service.py`; its existing `_observed_pts` diagnostic test can remain unchanged.

## 5. Important finding G-R2-3 — `PRODUCED_CONTRACT_DELTAS=NONE` is incorrect

The corrected design proposes adding a new optional `prior_revision` input to exported:

`vip_fvs.real_plan.build_real_edit_plan(...)`

That is a backward-compatible **public interface delta**, even if all existing revision-1 callers remain source-compatible.

The root task packet explicitly names decision-to-plan revision binding as a shared contract surface. Therefore the design must record this interface change rather than claiming no public/shared-interface delta.

Recommended classification:

```
PRODUCED_CONTRACT_DELTA:
  id=G-REALPLAN-LINEAGE-INPUT-1
  type=BACKWARD_COMPATIBLE_PUBLIC_INTERFACE_EXTENSION
  surface=vip_fvs.real_plan.build_real_edit_plan
  change=optional keyword-only prior_revision input + N>1 lineage semantics
  existing_revision1_callers=SOURCE_COMPATIBLE
  cli=UNCHANGED_AND_FAILS_CLOSED_FOR_N_GT_1
```

This does not require Root G to edit `cli.py`, Gate-3, the human-decision schema, or Root D.

## 6. Minor clarification for the frame field fallback

If the new frame presentation projection uses:

`best_effort_timestamp -> pts -> pkt_pts`

the design should define fallback as the first **valid lossless integer presentation value**, not merely the first syntactically present key, unless the intended policy is to reject the entire frame when an earlier alias exists but is malformed.

No float/DTS coercion is allowed.

This is a spec-level precision issue, not a separate architecture blocker.

## 7. Required authority amendment

The prior common admin-normalization design reserved/allocated only the two new Root-G tests.

New verified evidence requires a bounded exact-path extension for these three existing regression fixtures:

- `tests/vip_fvs/integration/test_real_source_prepare.py`
- `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
- `tests/vip_fvs/integration/test_real_preview_cli.py`

The amendment must be exact-path and purpose-limited:

- permit Root G, **only after later explicit implementation authorization**, to update these fixtures solely to align fake semantic hits/probe payloads with the already-existing real `SearchHit` + frame-presentation contract;
- preserve Root D historical ownership/provenance;
- transfer no other `tests/vip_fvs/**` path;
- preserve `implementation_authorized=false` now.

Total contemplated Root-G test paths after normalization: exactly five (two new + three existing).

## 8. Final adjudication

```
G_Q1_CORE=ACCEPTED_DIRECTION
G_Q1_LINEAGE_ROUNDTRIP=ACCEPTED_DIRECTION
G_Q2_LOCATOR_PROBE=ACCEPTED_DIRECTION
G_Q2_FRAME_PACKET=ACCEPTED_DIRECTION_WITH_PTS_TICKS_CORRECTION
G_Q2_EARLY_MEASURED_TIMEBASE_CHECK=ACCEPTED_DIRECTION

BLOCKER_1=THREE_EXISTING_FIXTURE_PATHS_REQUIRE_EXACT_OWNER_NORMALIZATION
BLOCKER_2=PTS_TICKS_COMPATIBILITY_FALLBACK_MUST_NOT_CONFER_REAL_EXACT_AUTHORITY
IMPORTANT_1=PUBLIC_PRIOR_REVISION_INTERFACE_DELTA_MUST_BE_RECORDED

OWNER_APPROVAL_OF_CURRENT_REPORT=NO
NEXT_ACTION=ONE_BOUNDED_ROOT_G_DESIGN_CORRECTION_PLUS_REVISED_ADMIN_NORMALIZATION
IMPLEMENTATION_AUTHORIZED=false
```

No new portfolio and no replacement Root G are justified.
