# Evidence Synthesis — E02 / C01 / C02 Shared-Contract Transition

**Purpose:** preserve the reasoning chain that led from the original blocked E02 adoption to B-Minimal+.

## Starting problem

The historical H3-E02 authority did not authorize its real-source-service change.

The attempted candidate nevertheless contained behaviorally meaningful pre-publication checks.

Direct registry advancement would leave current verified consumers on a stale historical fingerprint.

The earliest internal design therefore favored governed producer advancement plus consumer reconciliation.

## Independent analysis

External file:

    Independent architecture solution.md

Exact SHA256:

    ac3cbf653037ea7c32c9bbfc654cee02e20745ad74724ea3a4259d3fae823a57

Most important findings:

1. C01 was missed by the earlier analysis.
2. C01 is VERIFIED and consumes the same old service blob.
3. E02 requires a real successor authority rather than retroactive ratification.
4. A generic historical-consumer compatibility mechanism should not be introduced.
5. Immutable producer provenance is required.
6. Whole-state publication should be atomic.

The independent review preferred a producer successor plus C01 and C02 successors before final publication.

## Adversarial critique

External file:

    Critique of the proposed solution.md

Exact SHA256:

    0a5bbb720216b2baa518b854e05459aff47c04fc8614f77c4780ebddeacbcf81

Most important findings:

1. B-Atomic's concept was directionally sound but atomicity was underspecified.
2. A separate staged-registry subsystem is unnecessary; stage one complete Git controller tree.
3. All changed E02 GIT_BLOB registry sources must be pinned to the exact E02 successor candidate.
4. Candidate tree metadata must be verified against candidate_sha^{tree}.
5. Verifier generation must itself be pinned.
6. A pushed proposal branch is not automatically current authority.
7. A designated controller ref plus CAS is required.
8. If continuous C01/C02 VERIFIED availability is unnecessary, Invalidate-and-Advance is simpler and safer.

## Synthesis decision

The final architecture combines:

From the independent analysis:

- explicit C01 blast radius;
- E02 forward-only producer authority;
- immutable source provenance;
- historical preservation;
- no generic compatibility mechanism.

From the adversarial critique:

- whole-root staging;
- candidate-tree hardening;
- verifier-generation pinning;
- controller-ref CAS;
- Invalidate-and-Advance simplification.

## Why the independent review's pre-cutover C01/C02 qualification was not retained

It is safe, but more complex.

Its primary benefit is continuous current VERIFIED availability across the transition.

No current operational requirement establishes that benefit as necessary.

The final decision therefore accepts temporary current DIRTY states for C01 and C02 and qualifies their successors after cutover.

If a zero-gap requirement emerges, the pre-cutover qualification design must be reconsidered.

## Historical evidence preservation

Nothing in this synthesis changes the meaning of prior evidence.

In particular:

- c52b1b8089... remains historical C01 VERIFIED evidence against f90ec143...;
- 44a7d4d931... remains historical C02 VERIFIED evidence against f90ec143...;
- 68e43c3c4e... remains strong E02 candidate evidence whose adoption was blocked;
- no old candidate becomes evidence for a new fingerprint by metadata reinterpretation.

