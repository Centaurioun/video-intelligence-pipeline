# Gate-0 Revision-8 Remediation — Six-Cycle Verification

**Checkpoint:** C  
**Subject of these author-side checks:** successor specification bytes prepared from Checkpoint B plus the
mechanical corrections recorded in this checkpoint.  
**Evidence class:** static/document/repository verification only. No runtime event is claimed.

## Cycle 1 — FACTUAL

Freshly re-derived from the specification tables:

| Quantity | Re-derived |
|---|---:|
| nodes | 12 |
| conditional nodes | 0 |
| stages | 9 |
| sub-stages | 5 |
| rank groups | 10 |
| dependency edges | 28 |
| declared non-edges | 3 |
| predicates | 29 |
| failure-code rows | 29 |
| verification checks | 21 |
| Tier-1 rows | 21 |
| load-bearing tables | 8 |

Edge rank direction, self-edge absence, duplicate ordered-pair absence and the complete equal-rank
non-edge set all verify. Predicate↔failure-code closure is one-to-one. Tier-1 coverage names every
`MACHINE_REQUIRES_TIER1` predicate under the declared P23 rule.

Immutable identities used by this remediation are resolved separately in final author verification; this
cycle does not infer them from prose.

## Cycle 2 — CONSISTENCY

- N1/P1 authority tuple references point to §7.2.
- DR-6 points to the §12.4 structural proof.
- Exact S3 surfaces include `target_safety_validation_ref`; `argv` is bound truthfully to N2 + P18a/P18b,
  not falsely to P3a/P3b.
- P6/N5/S8 uses the transient verifier-owned event-time signed application for operational `codesign`;
  B is only the durable projection/identity anchor. The stale `S8 ⟸ S9 / DERIVES_FROM` edge is removed,
  because stage order does not make S8 bytes derive from B.
- N4a→N4b continuity is named and adversarially specified without a new DAG node or sixth primitive field.
- P17/P19/P20 use arm (d) and ordinary Mode A for the exact current authority-record bytes/digest.
- P19 class cardinality = 4; P20 mode cardinality = 2.
- V-20 declares exactly `{TODO,TBD,FIXME,XXX}`; all four literal-token scans return zero outside V-20's
  own declaration row; empty-heading count = 0.
- current revision identity is `REVISION 9 — REVISION-8 REVIEW REMEDIATION SUCCESSOR`; remaining Revision-8
  mentions are historical/remediation references, not claims that failed Revision 8 is current or certified.

## Cycle 3 — CONTRACT

- P3a/P3b/P4 truth conditions remain unchanged.
- N4a exact-object measurement remains verifier-owned.
- `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` is verifier-private ephemeral control flow, not evidence,
  a predicate result, a retained field or a policy selector.
- N5 event-time operational subject is unambiguous and not caller/producer selected; I-9 encodes the
  two-surface law rather than the failed Revision-8 one-subject/B-tree model.
- Later audit hashes retained exact S8 from S13 and never claims to re-run `codesign` against B.
- exactly two P20 modes and four P19 classes remain.
- complete signed-application tracked retention remains prohibited.
- runtime policy remains a separate future pre-execution artifact; no architecture record is a runtime
  `ALLOW`.

## Cycle 4 — EXPERIMENTAL VALIDITY

This remediation executed only static/document/repository checks. It did **not** execute N4a, N4b, N5,
Generation B, live Stage B, build/sign, or a target-Mac runtime probe. No new runtime `MEASURED` evidence
is claimed. Historical fixture measurements retained in the predecessor specification remain historical
evidence; this remediation does not upgrade them. Capability rows remain unavailable where the table says
`NO`; static closure is not reported as runtime observation. `NOT_OBSERVED` remains an availability
state, not an evidence class.

## Cycle 5 — PROVENANCE / SAFETY

The successor fails closed by design on:

- N4b recomputation from S7 instead of the current N4a handle;
- replay of a prior-generation handle;
- matching-value scalar/handle injection;
- producer/build/runtime-adapter sourcing of N4a measurements;
- mutable-path/TOCTOU inability at N4a;
- caller/producer selection of the N5 operational subject;
- producer/caller canonical-path aliases and outside-root indirection;
- concrete personal username/home-prefix leakage in exact S1;
- complete-app tracked retention;
- raw-discovery retention;
- any P20 design-record exemption;
- cross-generation S9/S7 substitution;
- B self-reference;
- runtime-policy/design-authority conflation.

No provider/model activity, model download, protected/archive media, build or signing was performed.

## Cycle 6 — HANDOFF / CONVERGENCE

| Item | Status |
|---|---|
| CR-01 | `CLOSED_IN_CANDIDATE` |
| CR-02 | `CLOSED_IN_CANDIDATE` |
| CR-03 | `CLOSED_IN_CANDIDATE` |
| CR-04 | `CLOSED_IN_CANDIDATE` |
| CR-05 / AD-R8-01 | `CLOSED_IN_CANDIDATE` |
| CR-06 / AD-R8-02 | `CLOSED_IN_CANDIDATE` |
| CR-07 / AD-R8-03 | `CLOSED_IN_CANDIDATE` |
| CR-08 | `NONBLOCKING` |

No item is `NOT_CLOSED` or `REQUIRES_NEW_OWNER_DECISION` on author-side verification. This is not
independent certification.
