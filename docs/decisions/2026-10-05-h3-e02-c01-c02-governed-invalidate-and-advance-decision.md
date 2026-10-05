# Decision Record — H3 E02 / C01 / C02 Governed Invalidate-and-Advance

**Date:** 2026-10-05  
**Status:** ARCHITECTURAL DIRECTION APPROVED; IMPLEMENTATION NOT AUTHORIZED  
**Decision name:** B-Minimal+ / Governed Invalidate-and-Advance  
**Design spec:** docs/superpowers/specs/2026-10-05-h3-e02-c01-c02-b-minimal-plus-transition-design.md  
**Recovery branch:** snapshot/pre-h3-e02-c01-c02-b-minimal-plus-20261005  
**Recovery commit:** 7c598e82a3713290613456c9cbf411b0114ef96a

## Context

H3-E02 contains a meaningful shared real-source-service change, but the historical E02 Frozen Core did not authorize that producer transition.

At the transition base, both H3-C01 and H3-C02 are VERIFIED consumers of the old vip_fvs_real_source_service Git blob fingerprint.

The attempted E02 candidate contains new real-source-service, ReviewBundle and HumanDecision blobs, but adoption was stopped because registry advancement would invalidate current verified consumers and E02 lacked producer authority.

## Evidence reviewed

The decision incorporates:

- the durable earlier E02/C02 transition design at eca7050158b68492b8b93415c2c8f4847cb9a55a;
- an independent architecture analysis, SHA256 ac3cbf653037ea7c32c9bbfc654cee02e20745ad74724ea3a4259d3fae823a57;
- an adversarial critique of B-Atomic, SHA256 0a5bbb720216b2baa518b854e05459aff47c04fc8614f77c4780ebddeacbcf81;
- independent repository verification of C01, C02, E02, E03 and the current contract registry.

The independent analysis discovered that C01 is also a VERIFIED consumer of the historical real-source-service fingerprint. This changed the blast-radius model.

The adversarial critique established that whole-root staging, immutable source pins, candidate-tree verification, verifier-generation pinning and an explicit controller-ref CAS are required for a rigorous transition.

## Decision

Use B-Minimal+.

The transition will:

1. create a forward-only E02 Frozen Core successor;
2. create and verify a new E02 successor candidate;
3. construct a complete non-authoritative controller candidate tree containing the new registry state;
4. pin all three changed E02-produced GIT_BLOB registry sources to the exact E02 successor candidate SHA;
5. mark C01 and C02 DIRTY_BY_CONTRACT_DELTA at cutover rather than claim historical candidates remain VERIFIED;
6. keep C03 and E03 dirty;
7. verify the entire proposed controller root;
8. adopt the new controller only through an explicit authoritative-ref compare-and-swap operation;
9. qualify a new C01 Frozen Core / candidate / verification under the new registry;
10. qualify a new C02 Frozen Core / candidate / verification after C01;
11. reconcile C03 and E03 afterward.

## Why B-Minimal+ instead of B-Atomic+

B-Atomic+ can preserve continuous current VERIFIED status for C01/C02, but that requires successor consumer qualification before cutover and introduces additional bootstrap complexity.

No present operational requirement demonstrates that uninterrupted C01/C02 VERIFIED availability is necessary.

B-Minimal+ preserves the safety properties that matter:

- no retroactive authority;
- no stale VERIFIED consumer claim;
- no registry-only authoritative window;
- immutable history;
- fail-closed descendants;
- candidate-pinned provenance;
- no generic historical-consumer waiver.

Its accepted cost is a temporary period in which C01 and C02 are current DIRTY_BY_CONTRACT_DELTA while successor generations are qualified.

## Explicitly rejected

Do not:

- relabel the historical E02 candidate as an authorized producer;
- relabel historical C01/C02 candidates as verified against the new service;
- mutate historical Frozen Cores;
- use a generic consumer-compatibility waiver;
- generalize the persistent-index transition ledger for this transition;
- split the service solely to avoid reverification;
- retain mutable @main provenance for changed E02 GIT_BLOB outputs;
- publish registry, producer and consumers as separate authoritative partial states.

## Reversibility

Before authoritative cutover, the named recovery branch preserves the exact pre-transition controller state.

The recovery branch must remain immutable.

After authoritative cutover, recovery is forward-only: publish a new corrective controller generation rather than rewriting adopted history.

## Remaining gate

This decision approves the architectural direction and permits the written specification to be recorded.

It does not authorize writing-plans or implementation.

The written design spec must be reviewed by the owner next.

