# Root M Owner/Coordinator Review — Third Narrow Remediation Required

**Date:** 2026-09-25
**Reviewed remote head:** `be2fdf1e9a4d293765578db5980d7a075a2ff4a6`
**Product terminal reported by Root M:** `b456303aeaf1803cfabb08efc73ef5ef90e62811`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_M_THIRD_NARROW_REMEDIATION_REQUIRED
ROOT_M_ACCEPTED_TERMINAL=NO
MAIN_INTEGRATION_READY=NO
```

## Independently verified clean facts

- canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-M remote head is exactly `be2fdf1e...`;
- the continuation from `ab113cb9...` is eight ordinary commits ahead and changes exactly the reported 17 continuation paths;
- `be2fdf1e...` is a docs/orchestration-only handoff child of the reported product terminal `b456303a...`;
- M-R1 named-byte stream binding and M-R2 endpoint-membership rederivation have substantial fresh falsification and honest-positive-control evidence;
- Root-G protected `real_source_service.py` / `real_plan.py` remain untouched;
- reported test counts remain Root-M local execution evidence; this coordinator did not rerun them.

## M-R1 / M-R2 disposition

```
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=ACCEPTED
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=ACCEPTED
ROOT_G_COMPATIBILITY=ACCEPTED
```

Do not reopen these families unless the narrow provenance repair produces a regression.

## M3-R1 — attestation evidence identity is not consumed

```
SOURCE=M-OPEN-12
DISPOSITION=CONFIRMED_LOAD_BEARING_PROVENANCE_BLOCKER
```

The attestation producer writes:

```
att["evidence_digest"] =
    authority.evidence_digest(RECORD_KIND_ATTESTATION, att)
```

and `authority.verifier_attestation_evidence_projection` intentionally covers the evidence-bearing attestation projection, including:

- subject_assertion_refs;
- named_inputs / named_input_digest;
- method / configuration_digest;
- observed_result;
- agreement / independent_of_producer;
- tool_and_runtime_identity;
- observations, including observation-level evidence refs.

However, the current receipt consumption path does not call:

`authority.assert_evidence_digest(RECORD_KIND_ATTESTATION, att)`

or an equivalent independent recomputation/binding.

Root-M's own reproduction shows a missing or forged attestation `evidence_digest` still reaches acceptance.

That contradicts Root M's declared receipt/QC/provenance-binding mission and the repository principle already enforced for refinement evidence that a declared evidence digest is a CHECK, not authority.

### Additional structural hole exposed by review

At the reviewed head, `gate3.qc.may_consume_for_binding_origin` requires an observation to carry a 64-hex `observed_evidence_ref`, recomputes the support record's evidence identity, but does **not** require:

```
observation.observed_evidence_ref == recomputed_support_evidence_identity
```

Therefore a persisted attestation may carry an arbitrary 64-hex observed-evidence reference while the QC consumer independently computes a different support identity.

The current byte/stream/PTS rederivation prevents the earlier M-R1/M-R2 fail-opens, but it does not close this provenance identity mismatch.

### Required closure

For every load-bearing Gate-3 attestation consumer in the Root-M declared software chain:

1. independently recompute the attestation evidence projection digest;
2. require the persisted `evidence_digest` to be present, exact 64-hex, and equal to the recomputation;
3. refuse closed on absent/malformed/mismatched digest;
4. where an observation's `observed_evidence_ref` is used to justify a consumed support record, require it to equal that support record's independently recomputed evidence identity, not merely look like a digest;
5. do not replace these checks with caller-provided equality assertions;
6. preserve named-byte / stream / PTS remeasurement from M-R1/M-R2.

A self-rehashed forged attestation is not automatically authoritative: all existing external identity/reference bindings must continue to hold. Do not weaken artifact/run-manifest/reference closure to make this check pass.

## Residual dispositions

### M-OPEN-13

```
DISPOSITION=NON_LOAD_BEARING
ROUTE=N/O
```

The source-frame/tick-domain asymmetry is currently unreachable through an honest in-repo receipt producer, and the receipt independently refuses non-`source_pts` endpoint authority. Preserve as explicit debt.

### M-OPEN-14

```
DISPOSITION=NON_LOAD_BEARING_CONTRACT_DEBT
ROUTE=N/O
```

The persisted measurement-record shape is not currently the accepted receipt stream-identity authority; the current receipt re-measures named bytes directly. A broader persisted measurement-record redesign is not required to close M3-R1.

### M-OPEN-15

```
DISPOSITION=NON_LOAD_BEARING_FAIL_CLOSED_ROBUSTNESS_DEBT
ROUTE=N/O
```

Malformed discriminating CONTROL bytes can raise instead of returning a named refusal. This is a fail-closed robustness defect, not a fail-open/provenance claim defect, and does not reopen M-R1/M-R2. O may still promote it if whole-pipeline adversarial review shows a terminal workflow requires exception-free refusal semantics.

## Required fresh falsification

Fresh lanes that did not author the repair must attack at least:

1. missing attestation evidence_digest;
2. malformed/non-hex attestation evidence_digest;
3. correct-shape but wrong attestation evidence_digest;
4. mutate observation after persistence without updating digest;
5. mutate observation and recompute digest but break existing subject/source/attempt/run bindings;
6. arbitrary 64-hex `observed_evidence_ref` not equal to consumed support identity;
7. correct observed_evidence_ref positive control;
8. M-R1 stream forgeries;
9. M-R2 endpoint forgeries;
10. honest claimable receipt and Root-G regressions.

## Required terminal conditions

A new Root-M terminal claim is acceptable only when:

```
ROOT_M_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
ATTESTATION_EVIDENCE_DIGEST_BINDING=PASS
OBSERVED_EVIDENCE_REF_BINDING=PASS
M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=PASS
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=PASS
ROOT_G_COMPATIBILITY=PASS
PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
```

No merge to main is authorized.
