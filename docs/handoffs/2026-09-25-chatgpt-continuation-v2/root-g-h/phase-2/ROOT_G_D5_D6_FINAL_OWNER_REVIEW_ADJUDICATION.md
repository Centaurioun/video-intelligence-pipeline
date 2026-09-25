# Root G D5/D6 Remediation — Final Owner/Coordinator Review

**Date:** 2026-09-25
**Reviewed Root-G head:** `6b821a12bc27ebae7ffcc1641fa63fcb2a5b64ef`

```
STATUS=ROOT_G_D5_D6_REMEDIATION_NEEDS_ONE_FINAL_BOUNDED_FIX

APPROVED_PLAN_IMPLEMENTATION=REPO_VERIFIED
D6_EVIDENCE_CLASS_SEAM=CLOSED
D7_DIAGNOSTIC_RESIDUAL=ACCEPTED

ROOT_G_INTEGRATION_READY=NO
MERGE_AUTHORIZED=false
GATE_PROMOTION=NONE
```

## 1. Fresh repository verification

Independently verified on GitHub:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root G remote `=6b821a12bc27ebae7ffcc1641fa63fcb2a5b64ef`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- remediation consists of exactly three commits after `7759b686...`;
- remediation diff contains exactly the two authorized paths:
  - `src/vip_fvs/real_source_service.py`;
  - `tests/vip_fvs/unit/test_real_source_temporal_authority.py`;
- current blobs:
  - service `ec192c56a00a9fd5c36fa10cf51ac358d97cf9c1`;
  - temporal test `805bbd4a23c72501e9a3043ce9ebab50bb305153`;
- `real_plan.py` remains the reviewed `117d78eec5f01c315ba06a92e72ade8e4a917b9f`;
- approved Root-G spec/plan remain unchanged.

GitHub exposes no independent CI evidence for the DeepSeek-reported local test run. The reported 56/350/1 results are retained as reported execution evidence, not independently rerun by this coordinator.

## 2. D6 closure

The final code now requires an exact plain-string authoritative:

`evidence_class == "MEASURED"`

before artifact/bundle publication.

The compact refinement sources its class from that validated authoritative field.

Therefore the prior silent evidence-class upgrade seam is closed on this publication path.

```
D6_DISPOSITION=CLOSED
```

## 3. D7 closure

`_observed_pts` remains private diagnostic code and exact endpoint selection still routes through `_frame_presentation_pts`.

The added guard explicitly protects non-use in endpoint selection.

```
D7_DISPOSITION=ACCEPTED_RESIDUAL
```

No production removal is required.

## 4. Additional review hardening — owner ratification

The two independent reviews added stricter fail-closed behavior inside the exact two-path remediation surface:

- safe single-segment `refinement_id`;
- required evidence-digest presence before first write;
- exact-typed source revision / stream / source digest / interval predicates;
- pre-serialization before first write;
- pre-write artifact-reference length bound;
- canonical Gate-3 JSON serialization.

These are consistent with the existing fail-closed evidence-publication boundary and do not widen capability or authority.

They are accepted and ratified by this owner/coordinator review.

No rollback is required.

## 5. D-D refusal ordering owner decision

The current implementation reports the evidence-class mismatch before later scope/digest/interval defects when one injected record carries multiple faults.

This is fail-closed. No project contract requires multi-code aggregation or a particular diagnostic priority across simultaneously invalid fields.

Owner decision:

```
D_D_REFUSAL_ORDERING=ACCEPT_CURRENT_DETERMINISTIC_FIRST_FAILURE
MULTI_CODE_COLLECTOR_REQUIRED=NO
```

No further work is authorized for refusal aggregation.

## 6. Remaining blocker — normalized persisted record is not re-bound to its evidence digest

The final D5 hardening normalizes the authoritative `time_base` into a plain validated dictionary and then writes that normalized value into the persisted refinement record.

That correctly prevents bundle/artifact timebase divergence.

However the persisted record retains the producer-supplied `evidence_digest` without re-validating that digest against the **normalized record that will actually be persisted**.

This matters because Gate-3's refinement evidence projection includes `time_base`.

Downstream `real_plan._load_authoritative_refinement()` explicitly calls:

`gate3.authority.assert_evidence_digest(RECORD_KIND_REFINEMENT, record)`

and refuses on mismatch.

Therefore a hostile/custom Mapping can currently produce this sequence:

1. service normalizes its visible `time_base`;
2. service publishes artifact and ReviewBundle;
3. artifact carries an `evidence_digest` computed for a different evidence projection;
4. downstream planning refuses the artifact as evidence-digest mismatch.

That recreates the D5 class of **publishable-but-unplannable** artifact, even though artifact and bundle timebase values agree.

### Required final closure

After all evidence-bearing normalization has been applied to `refinement_record`, but before serialization or any write:

1. call the existing Gate-3 authority verifier:
   `_gate3_authority.assert_evidence_digest(_gate3_authority.RECORD_KIND_REFINEMENT, refinement_record)`;
2. require the result to be a string;
3. require it to equal the authoritative/persisted `evidence_digest`;
4. otherwise refuse with:
   `AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISMATCH`;
5. no artifact and no ReviewBundle may exist on refusal.

Do **not** recompute and replace the producer's evidence digest. A mismatch is a refusal, not normalization of authority.

The source-probe reference fields may be added before this check because they are not part of the Gate-3 refinement evidence projection; the evidence-bearing `time_base` normalization must already have occurred.

## 7. Required tests

At minimum:

### A. Normal positive guard

A normal Gate-3-consistent MEASURED refinement whose evidence digest matches its normalized evidence projection still publishes.

### B. Normalized timebase changes projection

Construct an injected record whose incoming `time_base` representation is normalized to a different evidence projection while retaining a digest for the pre-normalized projection.

Required:

- `AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISMATCH`;
- no artifact;
- no ReviewBundle.

### C. Forged digest

Otherwise valid authoritative record with an incorrect/forged 64-hex evidence digest.

Required same refusal and no publication.

### D. Missing/ill-shaped digest

Preserve existing missing-digest refusal behavior. A non-64-hex digest must also fail closed before publication.

### E. Downstream compatibility guard

For a successful normal preparation, independently load the emitted authoritative artifact and assert:

`gate3.authority.assert_evidence_digest(RECORD_KIND_REFINEMENT, artifact) == artifact["evidence_digest"] == bundle.refinement.evidence_digest`.

This is the mechanical regression guard that proves the service cannot publish an artifact the real-plan loader will later reject for evidence-digest mismatch.

## 8. Exact final remediation scope

A separate owner prompt may authorize writes only to:

1. `src/vip_fvs/real_source_service.py`;
2. `tests/vip_fvs/unit/test_real_source_temporal_authority.py`.

No other Root-G path is required.

## 9. Final disposition

```
D5_STANDARD_EXTRA_KEY_REFUSAL=CLOSED
D5_ARTIFACT_BUNDLE_TIMEBASE_DIVERGENCE=CLOSED
D5_PERSISTED_EVIDENCE_DIGEST_REBINDING=OPEN_BLOCKER

D6=CLOSED
D7=ACCEPTED_RESIDUAL
D_D=ACCEPT_CURRENT_FIRST_FAILURE

ROOT_G_INTEGRATION_READY=NO
NEXT_ACTION=ONE_FINAL_TWO_PATH_EVIDENCE_DIGEST_REVALIDATION
```
