# Root G Implementation Owner Review — Post-Implementation Evidence Boundary Adjudication

**Date:** 2026-09-25
**Reviewed Root-G head:** `7759b6861b63f9afb7b4d8608dc3498557264733`

```
STATUS=ROOT_G_APPROVED_PLAN_IMPLEMENTED_WITH_BOUNDED_POST_REVIEW_REMEDIATION_REQUIRED

APPROVED_PLAN_IMPLEMENTATION_SCOPE=REPO_VERIFIED
LOCAL_TEST_EXECUTION_INDEPENDENTLY_RERUN=NOT_OBSERVED
GITHUB_CI_CHECKS=NONE

MERGE_AUTHORIZED=false
GATE_PROMOTION=NONE
```

## 1. Fresh repository verification

Independently verified against GitHub:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root G remote `=7759b6861b63f9afb7b4d8608dc3498557264733`;
- admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- Root G is exactly four implementation commits ahead of authorized start `7296248c432441acba05c0a41dc558603052f768`;
- implementation delta contains exactly the seven owner-authorized paths:
  1. `src/vip_fvs/real_source_service.py`
  2. `src/vip_fvs/real_plan.py`
  3. `tests/vip_fvs/unit/test_real_source_temporal_authority.py`
  4. `tests/vip_fvs/unit/test_real_plan_revision_binding.py`
  5. `tests/vip_fvs/integration/test_real_source_prepare.py`
  6. `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`
  7. `tests/vip_fvs/integration/test_real_preview_cli.py`.

No extra implementation path is present in the GitHub diff.

Current reviewed blobs include:

- `real_source_service.py=7a44b5bdf7ea8a843ad983f73cd3ddd985b5d2f9`
- `real_plan.py=117d78eec5f01c315ba06a92e72ade8e4a917b9f`
- `test_real_source_temporal_authority.py=6a541199510a039df9f025282372a5b034aab23e`.

GitHub exposes no CI/check run for the final Root-G commit. Therefore the DeepSeek-reported local results (29/29, 323 passed, etc.) are preserved as reported evidence but have not been independently rerun in this coordinator session.

## 2. Approved-plan implementation findings

The inspected production diff is consistent with the approved Root-G design in the reviewed areas:

- locator/probe rational timebase binding;
- frame-presentation-only exact endpoint authority;
- no packet/top-level `pts_ticks` exact endpoint authority;
- duplicate frame-presentation multiplicity preserved;
- measured timebase validated before bundle publication;
- published compact timebase taken from validated measured values;
- exact decision/revision binding;
- immediate prior-revision requirements;
- `gate3.plan.new_revision` use for N>1;
- raw sealed lineage validation before Gate-3 object construction and before plan-digest comparison;
- no Gate-3 source mutation.

No merge or Gate promotion is authorized by this review.

## 3. D5 owner decision — tighten time_base shape at the service boundary

Verified current asymmetry:

- `real_source_service._measured_timebase()` accepts a mapping containing `num` and `den` even when extra keys are present, and publishes compact `{"num","den"}`;
- the full authoritative record persisted on disk keeps the extra keys;
- `real_plan._load_authoritative_refinement()` requires exact equality between full `record["time_base"]` and compact bundle `summary["timebase"]`.

Therefore an extra-key mapping can be published but later refuses planning.

This is fail-closed, so it is not an authority escalation. It is nevertheless an avoidable producer/consumer contract inconsistency.

### Owner decision

Freeze the service input shape to exactly:

```
time_base = {"num": <positive exact int>, "den": <positive exact int>}
```

No extra key is admitted.

Reason:

- current Gate-3 producer emits exactly this shape;
- stricter service validation aligns preparation and planning;
- a future schema extension should require explicit support rather than silently becoming publishable-but-unplannable.

Expected refusal class remains:

`AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED`

for structurally invalid or non-exact mappings.

## 4. D6 — evidence-class stamping is a blocking evidence-discipline defect

Verified at canonical main, authorized start, and final Root-G head:

`prepare_real_source()` persists the full authoritative record, but the compact ReviewBundle refinement is stamped:

```
"status": "MEASURED"
"evidence_class": "MEASURED"
```

without first requiring:

`authoritative["evidence_class"] == "MEASURED"`.

The default `refine_retrieval_candidate` path is safe because Gate-3 binding eligibility itself requires `evidence_class == "MEASURED"`.

However `RealSourceRequest.refinement_adapter` is an explicit injected seam for generated-fixture tests, and the service trusts the adapter's `binding_eligible` flag. A supplied adapter can therefore return:

- `binding_eligible=True`;
- authoritative `evidence_class="EDITORIAL_INFERENCE"`;

and the service will currently publish the compact assertion as `MEASURED`.

That is a direct violation of the project rule:

**do not silently upgrade evidence strength.**

Although this defect predates Root-G implementation, it lies directly on the publication path being reviewed and must be closed before Root G can be treated as integration-ready.

### Required closure

Before writing the authoritative refinement artifact or ReviewBundle:

1. require `authoritative.get("evidence_class") == "MEASURED"`;
2. absent or any different class fails closed;
3. refuse before either the refinement artifact or `review-bundle.json` is published;
4. after validation, the compact refinement's `evidence_class` must be sourced from the authoritative record, not independently hard-coded.

Use a specific fail-closed refusal token:

`AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH`.

The compact `status="MEASURED"` may remain after the evidence class has been explicitly validated as MEASURED.

This is a bounded evidence-boundary correction, not permission to broaden the accepted evidence classes.

## 5. D7 — diagnostic _observed_pts is accepted as a residual, not a blocker

Verified:

- `_source_pts_interval()` consumes `_frame_presentation_pts()`;
- `_observed_pts()` is private and documented as diagnostic-only;
- it is not exported through `__all__`;
- packet/top-level PTS authority is not used in the exact endpoint path.

Therefore:

```
D7_DISPOSITION=ACCEPTED_RESIDUAL
REMOVE_HELPER_NOW=NO
```

To guard against regression, the bounded remediation may add a test proving endpoint selection succeeds while `_observed_pts` is monkeypatched to fail if called.

No production removal/refactor is authorized.

## 6. Exact bounded remediation scope

A separate owner prompt may authorize writes only to:

1. `src/vip_fvs/real_source_service.py`
2. `tests/vip_fvs/unit/test_real_source_temporal_authority.py`

No other Root-G path needs modification.

The remediation should use TDD and systematic debugging if the expected RED/GREEN behavior differs.

## 7. Final disposition

```
ROOT_G_APPROVED_PLAN_IMPLEMENTATION=REPO_VERIFIED
ROOT_G_INTEGRATION_READY=NO

D5=OWNER_DECISION_STRICT_EXACT_TIME_BASE_KEYS
D6=BLOCKING_BOUNDED_REMEDIATION_REQUIRED
D7=ACCEPTED_RESIDUAL_WITH_REGRESSION_GUARD_ALLOWED

TEST_RESULTS_REPORTED_BY_DEEPSEEK=RECORDED
TEST_RESULTS_INDEPENDENTLY_RERUN_BY_COORDINATOR=NO
GITHUB_CI=NONE

NEXT_ACTION=EXPLICIT_OWNER_BOUNDED_D5_D6_REMEDIATION
```
