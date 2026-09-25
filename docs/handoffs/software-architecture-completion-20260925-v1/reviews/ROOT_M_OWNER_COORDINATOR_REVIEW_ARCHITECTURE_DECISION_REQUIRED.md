# Root M Owner/Coordinator Review — Architecture Decision Required

**Date:** 2026-09-25
**Reviewed remote head:** `32a587a0e1e00ecedc213a4b51afb6a9629efb42`
**Reported product terminal:** `3f889d451c177c7bf370911218c98cc70e05e392`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_M_ARCHITECTURE_DECISION_REQUIRED
ROOT_M_ACCEPTED_TERMINAL=NO
MAIN_INTEGRATION_READY=NO
```

## Independently verified clean facts

- canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-M remote head is exactly `32a587a0e1e00ecedc213a4b51afb6a9629efb42`;
- the third continuation is eight ordinary commits ahead of `be2fdf1e9a4d293765578db5980d7a075a2ff4a6`;
- the continuation delta contains exactly the reported 24 paths;
- `3f889d45...` is the last source/test-changing commit;
- `32a587a0...` is a durable-state-only child;
- M3-R1 attestation evidence-digest recomputation is implemented at receipt and QC consumption boundaries;
- M3-R2 requires exact lowercase-hex `observed_evidence_ref` and exact equality with the independently recomputed consumed-support evidence identity;
- the previously accepted M-R1 named-byte stream binding and M-R2 endpoint-membership rederivation remain present;
- Root-G protected `src/vip_fvs/real_source_service.py` and `src/vip_fvs/real_plan.py` remain untouched;
- reported test counts remain Root-M local execution evidence; this coordinator did not rerun them.

## Accepted closures

```
M3_R1_ATTESTATION_EVIDENCE_DIGEST=PASS
M3_R2_OBSERVED_EVIDENCE_REF=PASS
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=PASS
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=PASS
ROOT_G_COMPATIBILITY=PASS
```

The third continuation also correctly closed two fresh composition gaps for which an independent counterpart was already locally available:

- QC now binds the matched observation interval to the consumed support record interval;
- receipt verification now requires the declared subject set to equal the observed subject set.

## M3-OPEN-2 — confirmed load-bearing cross-root claimability blocker

```
DISPOSITION=CONFIRMED_LOAD_BEARING_BLOCKER
ARCHITECTURE_DECISION_REQUIRED=YES
```

The current receipt seam still cannot bind an attestation observation interval to independent subject/refinement authority because `build_receipt` receives only `subject_ref`, not the subject record or an origin/refinement resolver.

Fresh falsification demonstrates a rehashed observation interval may remain:

```
receipt errors == []
m3_would_be_claimable == True
```

even when the attestation interval differs from the authoritative support/refinement interval.

QC now blocks that forgery when the consumed support record is supplied, which is an important closure, but this does **not** make the residual non-load-bearing.

### Why the final-QC argument is insufficient

Current `src/vip_fvs/coordinator.py` consumes:

`gate3_receipt["m3_would_be_claimable"]`

directly.

It uses that field to derive:

- `local_slice_passed`;
- `receipt_status`;
- `gate3_claimability_status="CLAIMABLE"`;
- whether Gate-3 M3 remains in `NOT_OBSERVED`.

The relevant logic is effectively:

```
local_slice_passed =
    gate3_receipt["m3_would_be_claimable"]
    OR local_temporal_pass
```

Therefore a receipt-side false positive is not confined to an intermediate diagnostic object. The current integrated caller can surface it as a positive claimability/success channel even when technical QC would independently block the same forged interval.

That violates Root M's declared outcomes:

- receipt/QC/provenance binding;
- coherent editorial/render/QC chain;
- fail-closed compatibility with measured Root-G temporal authority.

### Why this is not a routine bounded patch

Closing the hole requires a new independent authority input at the receipt boundary.

The current receipt API does not specify whether that authority is:

- a persisted subject/refinement record;
- an independently resolved refinement origin;
- a typed resolver that returns the authoritative interval/evidence identity;
- or a different frozen contract.

Selecting that interface changes what `build_receipt` requires from its callers and creates a cross-root integration obligation for the K-owned coordinator.

Per Superpowers methodology, this is an architectural interface decision and must not be guessed inside a remediation prompt.

## Recommended architecture direction

The recommended direction for owner approval is:

```
RECEIPT_CLAIMABILITY_REQUIRES_INDEPENDENT_SUBJECT_AUTHORITY
```

Concretely:

1. `build_receipt` receives an explicit independent subject/refinement authority input;
2. the receipt re-derives/cross-checks the attested interval against that authority before `m3_would_be_claimable` can become true;
3. absence of the independent authority is fail-closed:
   `m3_would_be_claimable=False`;
4. an honest direct Root-M synthetic test can supply the authoritative refinement record and preserve a positive claimability path;
5. the current K-owned coordinator remains read-only in Root M and therefore becomes non-claimable until Root N wires the new required authority into the caller;
6. Root N records and repairs that caller/interface convergence explicitly.

The exact representation (record vs path vs resolver) requires owner-approved design before implementation planning.

## M3-OPEN-3 — real shared-contract debt, not a current Root-M blocker

```
DISPOSITION=NON_LOAD_BEARING_SHARED_IDENTITY_CONTRACT_DEBT
ROUTE=N/O_COLD_REVIEW
```

The attestation evidence projection omits:

- `attestation_id`;
- `expected_total_tests`;
- the content of `producing_entry_point_ids`.

These fields can be rewritten without changing the attestation evidence digest.

This is a real identity-model inconsistency, but current review does not establish a load-bearing pass/claimability forgery from those fields alone:

- `expected_total_tests` is a cross-check only; persisted per-module execution records are the suite-completeness derivation authority;
- producer/verifier disjointness is independently enforced through the load-bearing verifier-entry/independence path;
- `attestation_id` is persisted as a reference label but is not the consumed support evidence identity.

Expanding `authority._ATTESTATION_EVIDENCE_FIELDS` would change every attestation evidence digest and is a shared persisted-identity contract change.

Do not perform that expansion inside a narrow Root-M continuation without a separate frozen contract decision.

O should re-test this classification cold after integration.

## Other residuals

The prior non-load-bearing dispositions remain unchanged unless the new receipt-authority design makes them causally relevant:

- M-OPEN-13 source-frame/tick-domain asymmetry;
- M-OPEN-14 measurement-record byte-source naming;
- M-OPEN-15 malformed control fail-closed robustness;
- prior M-DELTA / M-OPEN families;
- generalized output-root architecture;
- revision-resume caller integration.

## Root-M status

Root M is **not yet accepted for Root N** because M3-OPEN-2 can still surface a false receipt-side Gate-3 claimability result through the current integrated caller.

No new implementation prompt is authorized until the owner approves the receipt-authority architecture and the resulting written design/spec is reviewed.
