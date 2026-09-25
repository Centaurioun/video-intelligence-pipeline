# Root M Final Closure Design — Canonically Revalidated Subject-Authority Binding

**Date:** 2026-09-25  
**Program:** `software-architecture-completion-20260925-v1`  
**Root:** `root-m-editorial-render-qc-software-closure`  
**Repository:** `Centaurioun/video-intelligence-pipeline`

## 1. Purpose

This design closes the remaining load-bearing Root-M receipt-side claimability defect identified after the third bounded remediation.

The defect is not endpoint-membership rederivation itself. That is already implemented.

The remaining problem is that the receipt can still accept an attestation interval that is made of real measured presentation-PTS members but is **not the interval of the authoritative refinement subject**.

That false positive is load-bearing because current integrated code consumes:

`gate3_receipt["m3_would_be_claimable"]`

to derive positive Gate-3 claimability/local-slice state.

This design therefore freezes one final architectural invariant:

> A receipt may report `m3_would_be_claimable=True` only when the attested subject interval is cross-bound to a canonically revalidated, byte-bound authoritative refinement record.

## 2. Verified current-state anchor

Current independently reviewed Root-M state:

- canonical main: `72c71b7474968fa2dc88ecf9145489226a4cc986`;
- Root-M remote head: `32a587a0e1e00ecedc213a4b51afb6a9629efb42`;
- last source/test-changing product commit: `3f889d451c177c7bf370911218c98cc70e05e392`;
- M3-R1 attestation evidence-digest recomputation: accepted;
- M3-R2 observed-evidence-ref binding: accepted;
- M-R1 named-byte stream binding: accepted;
- M-R2 endpoint-membership rederivation: accepted;
- Root-G compatibility: accepted.

The remaining load-bearing defect is M3-OPEN-2.

## 3. Problem statement

The receipt currently proves all of the following:

- the verifier attestation is structurally valid;
- the attestation refers to the expected subject reference;
- the named source bytes are re-measured;
- the measured source digest matches;
- the measured stream matches;
- attested endpoints are real presentation-PTS members of the measured named bytes;
- stream-tail endpoints are independently rederived when applicable;
- the attestation evidence digest recomputes;
- the attestation subject set is self-consistent.

However, the receipt does **not** independently prove:

```
attestation observed interval
==
authoritative refinement interval
```

Therefore an attacker may rewrite an observation from, for example:

```
authoritative refinement: (0, 120)
attestation observation:  (40, 80)
```

where 40 and 80 are both valid PTS members, rehash the attestation, and still pass the receipt seam.

QC already closes that exact composition hole when supplied the consumed authoritative support record.

The receipt currently lacks that independent authority input.

## 4. Why this is load-bearing

This is not merely an intermediate-object hygiene issue.

Current `src/vip_fvs/coordinator.py` uses receipt-side claimability directly to derive:

- `local_slice_passed`;
- `receipt_status`;
- `gate3_claimability_status="CLAIMABLE"`;
- whether M3 remains in `NOT_OBSERVED`.

Therefore a false-positive `m3_would_be_claimable=True` is itself an integrated success/claimability channel.

Final-QC refusal does not erase that separate receipt-side positive channel.

## 5. Brainstormed approaches

### 5.1 A1 — pass an authoritative refinement/support record

Pass the authoritative refinement record directly to the receipt and compare attestation interval to that record.

**Advantage:** small, aligns with existing QC pattern.

**Defect:** passing a caller-provided record is not enough. A forged record may be self-consistently rewritten and rehashed unless the receipt revalidates its own identity and byte authority.

A1 is therefore insufficient alone.

### 5.2 A2 — receipt resolves subject authority through a callback/resolver

Pass an origin/refinement resolver to `build_receipt`.

**Advantages:**
- supports future persistence layouts;
- decouples receipt from a concrete storage representation.

**Risks:**
- unnecessary abstraction for the current repository;
- resolver injection becomes a new trust boundary;
- creates TOCTOU/resolution-order questions;
- more difficult to audit and test;
- the current coordinator already has the authoritative record in memory.

Rejected for this closure.

### 5.3 A3 — receipt loads a persisted authoritative refinement artifact by path

Pass a path/digest pair and have the receipt load the subject from persistence.

**Advantages:**
- explicit durable provenance;
- attractive for later production read-back.

**Risks:**
- larger read-back/persistence contract change;
- overlaps unresolved M-OPEN-01/M-OPEN-02 family;
- unnecessary for current synthetic/integration path;
- expands scope beyond the minimal load-bearing defect.

Deferred as a possible later persistence architecture, not selected here.

### 5.4 B — make receipt claimability depend on QC PASS

Set receipt claimability from a downstream QC verdict.

Rejected because:

- receipt would no longer independently justify its own claim;
- introduces receipt→QC semantic coupling;
- creates cyclic/duplicated authority semantics;
- masks rather than closes the receipt-side provenance defect.

### 5.5 C — remove authority from `m3_would_be_claimable`

Treat the field as informational and make a later exit gate the sole claimability authority.

Rejected for current closure because:

- this changes existing public semantics broadly;
- current callers already consume the field as authority;
- requires a larger cross-root migration than the defect itself.

## 6. Selected architecture — A′

The owner selected the refined A direction:

```
A_PRIME =
CANONICALLY_REVALIDATED
BYTE_BOUND
AUTHORITATIVE_REFINEMENT
CROSS_BOUND_TO_ATTESTATION
```

The receipt receives an explicit authoritative subject/refinement record and independently revalidates that record before using it for claimability.

A supplied dictionary is not authority merely because the caller names it authoritative.

## 7. Core invariant

```
M3_WOULD_BE_CLAIMABLE
REQUIRES

ATTESTATION_VALID
AND
NAMED_BYTES_REMEASURED
AND
ENDPOINT_MEMBERSHIP_REDERIVED
AND
AUTHORITATIVE_REFINEMENT_PRESENT
AND
AUTHORITATIVE_REFINEMENT_EVIDENCE_IDENTITY_VALID
AND
AUTHORITATIVE_REFINEMENT_SUBJECT_ID_CANONICALLY_REDERIVED
AND
AUTHORITATIVE_REFINEMENT_BYTE_BINDING_REVALIDATED
AND
ATTESTATION_SUBJECT_EQUALS_AUTHORITATIVE_SUBJECT
AND
ATTESTATION_INTERVAL_EQUALS_AUTHORITATIVE_INTERVAL
AND
SOURCE_AND_STREAM_IDENTITY_MATCH
```

If any term is unavailable or false:

```
m3_would_be_claimable = False
```

## 8. Authoritative refinement input

### 8.1 Interface shape

The minimal preferred receipt interface is a single explicit record for the currently selected subject:

```python
def build_receipt(
    *,
    ...,
    subject_ref=None,
    authoritative_subject_record=None,
    ...
):
    ...
```

The exact parameter name may change during implementation planning, but the semantic contract is fixed.

Do not add a generic resolver for this closure.

### 8.2 Absence behavior

For claimability-capable receipt construction:

```
authoritative_subject_record is None
=> SUBJECT_AUTHORITY_NOT_BOUND
=> m3_would_be_claimable=False
```

This should fail closed without raising.

Older call sites that do not supply the record may still receive a diagnostic receipt, but they may not produce a positive M3 claimability result.

## 9. Canonical subject identity rederivation

A critical threat-model finding is that checking the record's declared `evidence_digest` is insufficient by itself.

The authoritative refinement producer constructs `refinement_id` from identity-bearing material including:

- `attempt_id`;
- `source_revision_id`;
- `stream_index`;
- `start_ticks`;
- `end_ticks`;
- `time_domain`;
- resolved `source_content_digest`.

The receipt must not simply trust the stored `refinement_id`.

It must independently rederive the canonical subject identity from the authoritative record using the same sanctioned algorithm/primitive.

Preferred implementation:

- factor or expose a narrow shared Gate-3 helper that computes canonical refinement subject identity from an already validated refinement record;
- use that helper in both the producer and consumer where feasible;
- do not duplicate the hash-preimage algorithm independently in receipt code.

The rederived ID must equal:

- `authoritative_subject_record["refinement_id"]`;
- caller `subject_ref`;
- the matching attestation observation's `refinement_id`.

If not, claimability is refused.

## 10. Authoritative refinement evidence identity

The authoritative subject record must independently pass the sanctioned refinement evidence identity check.

Required:

```
authority.assert_evidence_digest(
    authority.RECORD_KIND_REFINEMENT,
    authoritative_subject_record,
)
```

must not refuse.

This is necessary but not sufficient.

A self-consistent rewritten record cannot become authority merely by recomputing its digest; the canonical subject-ID check and byte-bound refinement validation below must also pass.

## 11. Byte-bound authority revalidation

The receipt must prove that the supplied authoritative refinement still qualifies as binding authority.

Use the existing sanctioned refinement predicate:

```
gate3.refinement.is_binding_eligible(authoritative_subject_record)
```

or a narrower existing primitive if implementation review proves it is the canonical consumer boundary.

This revalidation already rechecks the record against its named-byte or persisted-measurement-artifact authority.

The receipt must not replace this with a structural-only predicate.

In particular, the authoritative record must remain bound to:

- the measured source-byte digest;
- the selected stream;
- the measured PTS enumeration;
- the exact source-native interval semantics;
- the measured timebase;
- tail semantics where applicable;
- relevant DTS/reorder evidence where the frozen contract requires it.

## 12. Receipt measurement cross-binding

The receipt already independently measures the named bytes used by the verifier report.

The authoritative subject record must agree with the receipt-side named-byte measurement:

```
authoritative.source_content_digest
==
receipt measured source digest
```

and:

```
authoritative.stream_index
==
receipt measured stream index
```

with exact type discipline.

A refinement record that is binding to some other valid byte source is not authority for this receipt.

## 13. Interval identity binding

After isolating the single attestation observation for the authoritative subject, require exact identity equality for the refinement kind:

```
observation.time_domain
==
authoritative.time_domain

observation.start_ticks
==
authoritative.start_ticks

observation.end_ticks
==
authoritative.end_ticks

observation.end_is_stream_tail
==
bool(authoritative.get("end_is_stream_tail"))
```

Use exact-type discipline consistent with the current QC implementation.

No numeric coercion.

No float conversion.

No nominal FPS.

No seconds-based boundary equivalence.

For `source_pts`, compare exact ticks.

For `source_frame`, compare exact retained presentation ordinals only if/when the receipt has a complete authoritative implementation for that domain; otherwise preserve the existing fail-closed domain treatment.

## 14. Evidence-reference binding

For the selected authoritative subject, the matching observation's `observed_evidence_ref` must equal the independently recomputed refinement evidence identity of the authoritative subject record.

Do not rely only on shape or 64-character length.

The existing QC semantics should be reused/factored rather than reimplemented differently.

## 15. Separation of endpoint membership and endpoint identity

The design freezes the distinction:

```
ENDPOINT_MEMBERSHIP
!=
SUBJECT_ENDPOINT_IDENTITY
```

Question 1:

> Are 40 and 80 real presentation-PTS members of the measured stream?

Question 2:

> Are 40 and 80 the authoritative start/end for this subject?

Both must be true.

M-R2 closes question 1.

A′ closes question 2.

Neither substitutes for the other.

## 16. Shared primitive refinement

Receipt and QC now need the same semantic operation:

> Given a support/refinement record, verifier attestation, and measured source digest, does the matching observation identify the exact authoritative evidence record?

The preferred design is to factor the existing QC logic into a neutral Gate-3 consumer-binding primitive, for example conceptually:

```python
binding_identity = authoritative_observation_binding(
    record,
    attestation,
    source_content_digest=...,
)
```

that returns the recomputed evidence identity or a fail-closed non-authority result.

The exact name is not frozen here.

Constraints:

- the primitive must live in a neutral Gate-3 evidence/authority/consumer module, not create a receipt→QC dependency;
- QC continues to consume it;
- receipt consumes the same primitive;
- the existing M3-R2 semantics must not weaken;
- no second divergent interval/stream/evidence-ref implementation is allowed unless plan review proves factoring unsafe.

If safe factoring would create disproportionate churn, implementation planning may authorize receipt to call an already-neutral existing primitive directly. The design requirement is semantic unification, not refactoring for its own sake.

## 17. Coordinator / Root-N integration

Current `vip_fvs.coordinator` already possesses the authoritative refinement record and already supplies it to `QCReport.support_records`.

Therefore Root N does not need to invent or discover the subject authority.

Root N's convergence task is limited to wiring that same authoritative refinement into the new receipt input at the `build_receipt` call site.

Root M must not edit K-owned coordinator code in this closure unless a separate owner authority explicitly widens the surface.

Until Root N wires the caller, a caller that omits subject authority must remain fail-closed for M3 claimability.

This is acceptable and intentional.

## 18. Threat model

The final implementation must refuse at least the following.

### 18.1 Attestation rewrite + rehash

- change interval to different valid PTS members;
- recompute attestation digest.

Result: refused because interval differs from authoritative refinement.

### 18.2 Refinement interval rewrite + rehash

- mutate start/end;
- recompute refinement evidence digest;
- leave old `refinement_id`.

Result: refused because canonical subject ID no longer matches.

### 18.3 Refinement interval + subject ID + digest rewrite

- mutate interval;
- recompute subject ID and evidence digest.

Result: cannot impersonate the originally selected `subject_ref`; caller/attestation/authoritative subject identity no longer cross-binds.

### 18.4 Valid refinement from another byte source

Result: refused because receipt measurement source digest differs.

### 18.5 Valid refinement from another stream

Result: refused because measured stream identity differs.

### 18.6 Wrong evidence kind / MATCHED record substitution

A MATCHED support record may not be used as a refinement authority for this interval-binding contract.

Result: refused on record-kind/shape/binding predicate.

### 18.7 Missing authority

Result:

`SUBJECT_AUTHORITY_NOT_BOUND`

and claimability false.

### 18.8 Lying scalar subclasses / numeric coercion

Use exact types for subject interval identity and evidence references.

### 18.9 Authority/attestation subject-set laundering

Existing subject-set equality remains required in addition to selected-subject authority.

## 19. Positive controls

Fresh tests must preserve honest claimability for at least:

- ordinary CFR source-PTS refinement;
- VFR source-PTS refinement where the discriminating axis otherwise permits claimability;
- audio-first container with selected video stream ordinal 1;
- stream-tail refinement;
- B-frame / composition-offset case;
- duplicate presentation PTS where the refinement remains valid under existing semantics;
- rational 30000/1001 timing;
- multi-subject attestation when the selected authoritative record is exactly one covered subject.

No positive test may use hand-authored fake evidence identities where an in-repo producer exists.

## 20. M3-OPEN-3 disposition

This design does not expand the attestation evidence projection.

The following remain shared persisted-identity debt:

- `attestation_id`;
- `expected_total_tests`;
- content of `producing_entry_point_ids`.

Current disposition:

```
M3_OPEN_3 = NON_LOAD_BEARING_SHARED_IDENTITY_CONTRACT_DEBT
ROUTE = N/O_COLD_REVIEW
```

Rationale:

- `expected_total_tests` is a cross-check; per-module execution records remain suite-completeness authority;
- verifier/producer disjointness is independently enforced;
- `attestation_id` is reference metadata, not the support evidence identity.

O must re-test this classification cold.

Do not bundle an attestation digest-version migration into the A′ closure.

## 21. Existing closures that must remain unchanged

Preserve:

- M3-R1 attestation evidence-digest checks;
- M3-R2 exact observed-evidence-ref equality;
- M-R1 named-byte/stream binding;
- M-R2 endpoint-membership rederivation;
- subject-set equality;
- verifier-attempt binding;
- suite completeness derivation;
- resource evidence substance;
- discriminating VFR evidence;
- run-manifest identity/inventory checks;
- Root-G protected product behavior;
- no real/protected media execution;
- no provider/model activity;
- no Gate promotion.

## 22. Expected implementation surfaces

A later implementation plan may authorize the minimum necessary subset of:

- `src/gate3/receipt.py`;
- a neutral existing Gate-3 consumer/evidence helper module if factoring is required;
- `src/gate3/qc.py` only to consume a factored shared primitive without semantic widening;
- `src/gate3/refinement.py` only to expose/reuse canonical refinement subject-ID derivation, not to change refinement semantics;
- focused `tests/gate3/**`;
- Root-M durable state.

Read-only unless separately authorized:

- `src/vip_fvs/coordinator.py`;
- `src/vip_fvs/cli.py`;
- Root-G protected surfaces;
- other roots.

## 23. Required fresh falsification

Fresh non-author lanes must attack:

1. valid-member wrong interval + attestation rehash;
2. mutated refinement interval + evidence rehash + stale subject ID;
3. mutated refinement interval + recomputed subject ID/digest against original `subject_ref`;
4. alternate valid byte source;
5. alternate stream;
6. malformed/missing refinement digest;
7. absent authoritative subject record;
8. wrong subject record;
9. MATCHED-record substitution;
10. valid support record whose byte authority no longer resolves;
11. exact-type attacks on ticks/refs;
12. multi-subject laundering;
13. all prior M3-R1/M3-R2 forgery families;
14. honest positive controls from Section 19.

## 24. Completion semantics

Root M may be accepted for Root N only when:

```
ROOT_M_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

M3_R1_ATTESTATION_EVIDENCE_DIGEST=PASS
M3_R2_OBSERVED_EVIDENCE_REF=PASS

RECEIPT_AUTHORITATIVE_SUBJECT_INPUT=PASS
AUTHORITATIVE_REFINEMENT_EVIDENCE_IDENTITY=PASS
AUTHORITATIVE_REFINEMENT_CANONICAL_SUBJECT_ID=PASS
AUTHORITATIVE_REFINEMENT_BYTE_BINDING=PASS
RECEIPT_SUBJECT_IDENTITY_CROSS_BINDING=PASS
RECEIPT_INTERVAL_IDENTITY_CROSS_BINDING=PASS
RECEIPT_SOURCE_STREAM_CROSS_BINDING=PASS
MISSING_SUBJECT_AUTHORITY_FAIL_CLOSED=PASS

PRIOR_M_R1_STREAM_BINDING=PASS
PRIOR_M_R2_ENDPOINT_MEMBERSHIP=PASS
ROOT_G_COMPATIBILITY=PASS

PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

## 25. Reconsideration triggers

Reconsider a resolver-based architecture only if future production persistence makes direct authoritative-record delivery impossible.

Reconsider persisted-path authority only when a separate read-back contract is explicitly approved.

Reconsider deprecating `m3_would_be_claimable` only as part of a broader versioned claimability API migration.

Reconsider M3-OPEN-3 as load-bearing if O demonstrates a concrete pass/claimability forgery that does not depend on an already-blocked field.

## 26. Owner-approved design decision

The owner approved continuing with the refined A direction:

```
A_PRIME =
CANONICALLY_REVALIDATED_SUBJECT_AUTHORITY_BINDING
```

This design supersedes the earlier notion that supplying an arbitrary full refinement dictionary is sufficient authority.
