# Root M Owner/Coordinator Final Review — Accepted for Root N

**Date:** 2026-09-25  
**Reviewed Root-M remote head:** `b6265e3d758b7d66937852165f7432f78b22a170`  
**Product terminal:** `ead6206a449c39ed8396220f1a6340ba56dc4f87`  
**A-prime continuation start:** `32a587a0e1e00ecedc213a4b51afb6a9629efb42`  
**Canonical main:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_M_ACCEPTED_FOR_N
ROOT_M_ACCEPTED_TERMINAL=YES
MAIN_INTEGRATION_READY=NO
```

## Independently verified repository facts

- canonical main remains exactly `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-M remote points exactly to `b6265e3d758b7d66937852165f7432f78b22a170`;
- the A-prime continuation is sixteen commits ahead of `32a587a0...` and zero behind;
- `ead6206a...` is the last source/test-changing product commit;
- the three commits after `ead6206a...` change only Root-M orchestration/handoff files;
- the continuation product delta is confined to the approved Gate-3 surfaces:
  - `src/gate3/refinement.py`;
  - `src/gate3/evidence.py`;
  - `src/gate3/qc.py`;
  - `src/gate3/receipt.py`;
  - focused `tests/gate3/**`;
- `src/vip_fvs/**`, Root-G protected product, `src/gate3/authority.py`, `src/gate3/verify.py`, schemas and shared workspace verifier remain untouched by this continuation;
- the approved A-prime design, implementation plan and continuation prompt blobs remain exactly:
  - design `1b09a5361ca4efc18654d4a22e3045d64a01177c`;
  - plan `829dce4682cf2eb4abf92ae96057f1556a305068`;
  - prompt `00d3de2c3233f76d2271dab84ae990fef70ff7fb`.

Reported test counts are Root-M execution evidence and were not independently rerun by this coordinator.

## Accepted A-prime closures

The owner-approved A-prime invariant is materially implemented.

```
AUTHORITATIVE_SUBJECT_BINDING=PASS
CANONICAL_SUBJECT_REVALIDATION=PASS
BYTE_AUTHORITY_REVALIDATION=PASS
RECEIPT_INTERVAL_IDENTITY_CROSS_BINDING=PASS
RECEIPT_SOURCE_STREAM_CROSS_BINDING=PASS
MISSING_SUBJECT_AUTHORITY_FAIL_CLOSED=PASS
```

### Canonical refinement identity

`gate3.refinement.canonical_refinement_id(...)` factors the existing binding-path refinement identity preimage without migrating the identity scheme.

The receipt-authority consumer does not trust a stored `refinement_id`; it rederives the canonical subject from the record's own identity-bearing fields.

### Neutral binding primitive

`gate3.evidence.authoritative_observation_binding(...)` is the receipt-authority entry point and enforces:

- admitted MEASURED refinement kind;
- source-content identity;
- independently recomputed evidence identity;
- canonical subject identity when required;
- sanctioned byte-bound refinement eligibility;
- exactly one matching attestation observation;
- exact interval/time-domain/tail identity;
- exact `observed_evidence_ref` equality.

The implementation is exception-total for adversarial inputs at this boundary.

QC consumes the same underlying implementation through a separate compatibility entry point that intentionally preserves the already-accepted QC alias-subject semantics.

That split is accepted because the approved design required semantic unification without regressing prior QC locks; receipt authority and QC lookup-key semantics are not identical contracts.

### Receipt claimability

`build_receipt(... authoritative_subject_record=...)` now requires authoritative subject evidence for positive M3 claimability.

Omission is fail-closed:

```
SUBJECT_AUTHORITY_NOT_BOUND
m3_would_be_claimable=False
```

while the receipt remains diagnostic rather than raising.

This closes M3-OPEN-2 at the Root-M API boundary.

### Prior closures preserved

The following remain accepted:

```
M3_R1_ATTESTATION_EVIDENCE_DIGEST=PASS
M3_R2_OBSERVED_EVIDENCE_REF=PASS
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=PASS
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=PASS
ROOT_G_COMPATIBILITY=PASS
```

The Root-G protected files remain byte-untouched in this continuation.

## Three failing VIP-FVS integration tests — accepted Root-N convergence delta

The final Root-M product reports three failures in the combined/full suites.

These are not accepted as arbitrary failures.

They are accepted only because the approved plan explicitly permitted Root M to terminate with the K-owned caller unwired **if omission is fail-closed**.

The exact failing nodes are:

- `tests/vip_fvs/integration/test_cli_acceptance.py::test_cli_run_emits_success_summary_and_artifacts[cfr_4s_shape]`;
- `tests/vip_fvs/integration/test_vertical_slice.py::test_cfr_vertical_slice_preserves_provenance_and_digest_stability`;
- `tests/vip_fvs/integration/test_vertical_slice.py::test_receipt_readback_is_independent_of_in_process_coordinator`.

The causal path is independently visible in the current code:

- `src/vip_fvs/coordinator.py` already holds the authoritative refinement as local `authoritative`;
- it passes that record into QC support records;
- it calls `build_receipt(... subject_ref=authoritative["refinement_id"], ...)` without the new `authoritative_subject_record` keyword;
- the new receipt therefore returns `SUBJECT_AUTHORITY_NOT_BOUND` and `m3_would_be_claimable=False`;
- `local_slice_passed` for the CFR path is derived from that claimability result.

Thus the failure is fail-closed, not a false positive or an unrelated regression.

The exact mandatory Root-N patch is frozen as:

```
src/vip_fvs/coordinator.py
build_receipt(...,
    authoritative_subject_record=authoritative,
)
```

No resolver, persistence redesign or new authority source is required.

## Second unwired caller — functional prototype

Fresh Root-M analysis also records:

`src/gate3/functional_prototype.py`

as another `build_receipt` caller that omits `authoritative_subject_record` while already holding the refinement as local `rec`.

This does **not** block Root-M acceptance because:

- omission is fail-closed;
- the current functional-prototype claimability path is already blocked by a pre-existing suite-completeness axis;
- no positive claimability test is silently passing through the missing authority;
- the file was outside the explicitly approved A-prime implementation surface.

However, Root N must not ignore it.

Root N shall perform a complete `build_receipt` call-site convergence audit and must choose one explicit disposition for this caller:

1. wire `authoritative_subject_record=rec` if the functional prototype is intended to remain claimability-capable; or
2. freeze/document the caller as diagnostic-only/nonclaimable.

Leaving the caller semantically ambiguous is not an acceptable N terminal state.

## M3-OPEN-3

```
M3_OPEN_3=NON_LOAD_BEARING_SHARED_IDENTITY_CONTRACT_DEBT
ROOT_M_BLOCKER=NO
ROUTE=ROOT_O_COLD_REVIEW
```

No fresh A-prime falsification established a concrete pass/claimability forgery from the attestation metadata excluded from the shared evidence projection.

The approved A-prime design explicitly prohibited bundling an attestation digest-identity migration into this closure.

Root O must re-test the classification after integration.

## Other residuals

The following remain explicit and non-blocking unless Root N/O demonstrates a causal promotion:

- pre-existing `QCReport.status` adversarial-Mapping totality gap;
- pre-existing `verify_verifier_report` sensitivity to a raising `__eq__` on `subject_ref`;
- advisory-mode note for `SUBJECT_AUTHORITY_KIND_NOT_ADMITTED`;
- M-OPEN-13/14/15;
- prior M-DELTA and M-OPEN families;
- generalized output-root/readback/revision-resume integration debt.

Root N may fix only integration-relevant items within its authorized convergence surface.

## Root-N immutable input

Root N may consume:

```
ROOT_M_TERMINAL_SHA=b6265e3d758b7d66937852165f7432f78b22a170
ROOT_M_PRODUCT_TERMINAL_SHA=ead6206a449c39ed8396220f1a6340ba56dc4f87
```

with the mandatory convergence item:

```
ROOT_N_M_RECEIPT_AUTHORITY_WIRING=PENDING_EXACT_K_CALLER_PATCH
```

and the additional functional-prototype call-site disposition above.

## Final disposition

```
ROOT_M_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
ROOT_M_ACCEPTED_FOR_N=YES
DO_NOT_MERGE_MAIN
```

This is software-architecture acceptance only. It is not protected-media authorization, production render approval, provider/model authorization, Gate promotion or empirical completion.
