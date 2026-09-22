# Gate-0 Revision-8 Remediation — Candidate Closure Map

**Checkpoint:** B  
**Revision identity:** `REVISION 9 — REVISION-8 REVIEW REMEDIATION SUCCESSOR`

This map records the one-to-one intended closure in the successor specification. It is author-side
remediation evidence, not independent certification.

| Convergence item | Changed normative locations | Candidate status |
|---|---|---|
| CR-01 | §4.2 N4a/N4b direct control-flow law; §8.1 same-invocation opaque single-use handle; §8.2 serialization source; Tier-1 row 5 named `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY`; V-10 closure | `CLOSED_IN_CANDIDATE` |
| CR-02 | §4.1 N1 and P1 now point to §7.2; DR-6 points to §12.4; stale-phrase scan covers identical echoes | `CLOSED_IN_CANDIDATE` |
| CR-03 | §3.1 and §7.3 exact S3 census includes `target_safety_validation_ref`; §7.4 binds envelope fields to P24 and states argv's truthful S3/S7 anchoring role; V-12 makes both joins explicit | `CLOSED_IN_CANDIDATE` |
| CR-04 | V-20 freezes `UNFILLED_WORK_MARKER_TOKENS = {TODO,TBD,FIXME,XXX}` and preserves own-row exclusion plus deterministic empty-heading rule | `CLOSED_IN_CANDIDATE` |
| CR-05 / AD-R8-01 | TABLE-EDGES removal of stale `S8 ⟸ S9 / DERIVES_FROM`; I-9 two-surface invariant; S9/N5 stage semantics; P6/P7/P8; §8.4 exact event-time subject and S13 retained audit subject; §8.6; Tier-1 rows 6, 7, 21; failure-code wording | `CLOSED_IN_CANDIDATE` |
| CR-06 / AD-R8-02 | §3.1 S1; N2; §8.1; §12.2 single `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` contract; §12.6; P25; Tier-1 row 18; failure-code wording | `CLOSED_IN_CANDIDATE` |
| CR-07 / AD-R8-03 | §9.4 arm (d) exact authority bytes/digest; §9.5 Mode A and deletion of old exemption; P17; Tier-1 rows 15/16; V-17/V-19; `EVIDENCE_NOT_RETAINED` arm-(d) closure | `CLOSED_IN_CANDIDATE` |
| CR-08 | nonblocking dated handoff snapshot; live controller was re-resolved, but global handoff is intentionally outside this candidate's writable scope | `NONBLOCKING` |

## Architecture/cardinality preservation

- no new DAG node;
- P3a/P3b/P4 truth conditions are not weakened;
- P19 remains exactly four reference classes;
- P20 remains exactly two retention modes;
- full signed-application tracked retention remains prohibited;
- payload→S8 transformation remains optional/extra/non-load-bearing;
- runtime policy remains a separate future pre-execution artifact;
- no implementation-plan or implementation-code mutation is part of this checkpoint.
